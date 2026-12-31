"""Reproducible, train-only injection feasibility pilot on rebuilt raw observations.

Run from the repo root. The output includes paired observations, private truth,
independent calibration, exact input provenance and every unsuccessful attempt.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'defect_injection/src'), str(ROOT / 'dataset_checking'), str(ROOT)]
from tsdq import DefectInjector
from tsdq.config import Request
from tsdq.result import dump_json
from dataset_preparation.pipeline.common import OUTPUT, RECORDED, RECONSTRUCTED
from dataset_preparation.pipeline.regions import PILOT_TARGETS
from defect_injection.examples.inject_prepared_segment import PLAN

CONFIG = ROOT / 'defect_injection/configs/prepared_datasets.yaml'
DEFAULT_DEST = ROOT / 'defect_injection/results/phase1_pilot_verified'
BASE = ['spike','glitch','burst_global','burst_contextual','bias','drift','scaling','noise',
        'stuck','hard_over_global','hard_over_local','saturation','missing_mcar','missing_mar',
        'missing_mnar','time_shift','time_jitter','time_progressive','time_duplicate']
CHALLENGE = ['spike','stuck','missing_mar']
PATTERNS = ['pointwise','isolated','block']
ZONE = {'eye2sky':'Europe/Berlin','utrecht':'Europe/Amsterdam','sensorscope':'Europe/Zurich'}
SEVERITIES = (.2,.5,.8)

@lru_cache(maxsize=12)
def read_columns(path, columns):
    return pd.read_parquet(path, columns=list(columns))

def values(frame, col, recorded_only=False):
    marks=frame['m__'+col].to_numpy()
    x=frame[col].to_numpy(dtype=float,copy=True)
    x[~np.isin(marks,[RECORDED] if recorded_only else [RECORDED,RECONSTRUCTED])]=np.nan
    return x, marks

class Inputs:
    def __init__(self, source):
        self.source=source
        self.index=pd.read_csv(source/'source_index.csv',dtype={'unit':str})
        self.splits=pd.read_csv(source/'splits.csv',dtype={'group':str})
        self.blocks=pd.read_csv(source/'pilot_blocks.csv',dtype={'unit':str,'group':str})
        self.blocks=self.blocks[self.blocks.split=='train']
        self.rng=np.random.default_rng(20261230)
    def source_path(self, ds, unit):
        return self.index[(self.index.dataset==ds)&(self.index.unit==unit)].iloc[0].path
    def frame(self, path, cols):
        return read_columns(self.source/path,tuple(dict.fromkeys(['timestamp','source_row','wall_time','period']+[z for c in cols for z in (c,'m__'+c)])))
    def target(self,b):
        return self.frame(b.path,[b.column]).iloc[int(b.row_start):int(b.row_stop)].copy()
    def aligned(self,b, f, spec):
        # Peer is sampled against the target timestamp, never across separate
        # groups. SensorScope peers use publisher-aligned Unix clock, with a
        # maximum 60-second tolerance and original record IDs retained.
        kind,peer,col=spec
        if kind=='local':
            d=self.frame(b.path,[col]).iloc[int(b.row_start):int(b.row_stop)]
        elif kind=='system':
            d=self.frame(b.path,[col]).iloc[int(b.row_start):int(b.row_stop)]
        else:
            path=self.source_path(b.dataset,peer)
            peerf=self.frame(path,[col])
            if b.dataset=='sensorscope':
                # Align only within the shared civil-day partition. A repeated
                # peer time has no unambiguous match, so exclude it.
                day=pd.Timestamp(b.group)
                peerf=peerf[(peerf.wall_time>=day)&(peerf.wall_time<day+pd.Timedelta(days=1))]
            peerf=peerf.drop_duplicates('timestamp',keep=False).sort_values('timestamp')
            left=f[['timestamp']].reset_index(drop=True)
            d=pd.merge_asof(left,peerf[['timestamp','source_row',col,'m__'+col]],
                on='timestamp',direction='nearest',tolerance=pd.Timedelta(seconds=60 if b.dataset=='sensorscope' else 0))
        x,marks=values(d,col,recorded_only=True)
        return x,marks,d.source_row.to_numpy()
    def specs(self,references):
        b=references[0]
        ds=b.dataset
        if ds=='eye2sky':
            return [('peer','OLWIN',b.column),('local',b.unit,'RH')]
        if ds=='batch':
            return [('local',b.unit,'T702'),('local',b.unit,'PY23')]
        if ds=='intel':
            return [('local',b.unit,'humidity'),('local',b.unit,'battery_voltage')]
        if ds=='sensorscope':
            candidates=[('peer',u,'temperature') for u in self.index[self.index.dataset==ds].unit
                        if u not in {b.unit,'9','15','20'}]
            second=('local',b.unit,'humidity')
        else:
            train=self.splits[(self.splits.dataset==ds)&(self.splits.split=='train')].group.tolist()
            candidates=[('system',u,u) for u in train if u!=b.unit]
            second=None
        targets=[(ref,self.target(ref)) for ref in references]
        y=np.concatenate([values(f,ref.column,True)[0] for ref,f in targets])
        scores=[]
        for c in candidates:
            x=np.concatenate([self.aligned(ref,f,c)[0] for ref,f in targets])
            good=np.isfinite(x)&np.isfinite(y)
            if good.sum()<max(30,.8*np.isfinite(y).sum()):continue
            if np.std(x[good])==0 or np.std(y[good])==0:continue
            corr=float(np.corrcoef(x[good],y[good])[0,1])
            if np.isfinite(corr):scores.append((corr,c))
        scores.sort(reverse=True)
        picked=[x[1] for x in scores[:1 if second else 2]]
        if second:picked.append(second)
        return picked
    def table(self,b,specs,reference=False):
        f=self.target(b); x,marks=values(f,b.column,reference)
        series=[('target',x,marks,f.source_row.to_numpy(),('local',b.unit,b.column))]
        for i,spec in enumerate(specs,1):
            a,m,source_row=self.aligned(b,f,spec)
            series.append((f'companion_{i}',a,m,source_row,spec))
        frames=[]; provenance=[]
        for i,(name,a,m,raw,spec) in enumerate(series):
            ids=np.arange(len(f))+i*len(f)
            frames.append(pd.DataFrame({'record_id':ids,'timestamp':f.timestamp.to_numpy(),
                  'sensor_id':name,'value':a,'scorable':(m==RECORDED)&np.isfinite(a)}))
            source_path=self.source_path(b.dataset,spec[1]) if spec[0]=='peer' else b.path
            provenance.append(pd.DataFrame({'record_id':ids,'source_path':source_path,
                    'source_row':raw,'source_status':m,'source_unit':spec[1],'source_channel':spec[2]}))
        return pd.concat(frames,ignore_index=True),pd.concat(provenance,ignore_index=True)
    def choose(self,ds,ch):
        blocks=self.blocks[(self.blocks.dataset==ds)&(self.blocks.channel==ch)].copy()
        blocks=blocks[(blocks.recorded_share>=.65)&(blocks.n>=100)]
        if ds=='intel': # use one of the documented bias-capable nodes
            preferred=blocks[blocks.unit.isin(['22','23','45'])]
            if len(preferred)>=8:blocks=preferred
        if ds=='sensorscope':
            preferred=blocks[blocks.unit.isin(['2','7','17','29'])]
            if len(preferred)>=8:blocks=preferred
        # Count usable >=300-recorded blocks first; choose one unit per target.
        score=blocks.assign(full=(blocks.recorded>=300).astype(int)).groupby('unit').agg(full=('full','sum'),n=('n','size'))
        if score.empty:raise RuntimeError(f'no training blocks for {ds}/{ch}')
        unit=score.sort_values(['full','n'],ascending=False).index[0]
        pool=blocks[blocks.unit==unit].sort_values('block_id').reset_index(drop=True)
        high=pool[pool.recorded>=min(300,pool.recorded.max())]
        high=high[high.recorded_share>=.8] if (high.recorded_share>=.8).any() else high
        # Draw up to six reference blocks spread across the available training
        # clock. Avoid overlapping nominal epochs (Intel) and leave at least
        # three distinct injection blocks. Selection never uses trial outcomes.
        high=high.sort_values('start').reset_index(drop=True)
        count=min(6,max(1,len(pool)-3),len(high))
        refs=[]
        for indices in np.array_split(np.arange(len(high)),count):
            for i in self.rng.permutation(indices):
                row=high.iloc[int(i)]
                if all(pd.Timestamp(row.end)<pd.Timestamp(r.start) or pd.Timestamp(row.start)>pd.Timestamp(r.end) for r in refs):
                    refs.append(row);break
        refs.sort(key=lambda r:pd.Timestamp(r.start))
        pool=pool[~pool.block_id.isin([r.block_id for r in refs])]
        return refs,pool
    def calibration(self,references,specs):
        tables=[]; provenance=[]; offset=0; prev=None
        for r in references:
            t,p=self.table(r,specs,True)
            # A NaN-only reference boundary prevents the reference smoother
            # or rate calculation from joining separate episodes. It is not
            # a measured value, is never injected and has no source row.
            if prev is not None:
                middle=prev+(pd.Timestamp(r.start)-prev)/2
                sep=pd.DataFrame({'record_id':np.arange(len(specs)+1)+offset,
                    'timestamp':middle,'sensor_id':['target']+[f'companion_{i+1}' for i in range(len(specs))],
                    'value':np.nan,'scorable':False})
                tables.append(sep)
                provenance.append(pd.DataFrame({'record_id':sep.record_id,'source_path':'',
                    'source_row':np.nan,'source_status':3,'source_unit':'','source_channel':'','block_id':'reference_boundary'}))
                offset+=len(sep)
            t['record_id']+=offset;p['record_id']+=offset
            p['block_id']=r.block_id
            tables.append(t);provenance.append(p);offset+=len(t);prev=pd.Timestamp(r.end)
        return pd.concat(tables,ignore_index=True),pd.concat(provenance,ignore_index=True)

def item_for(defect,severity,rep,block,driver):
    family,subtype,p=PLAN[defect]; p=dict(p)
    item={'family':family,'severity':severity,'params':p,'schedule':{'channels':['target'],'max_attempts':24}}
    if subtype:item['subtype']=subtype
    if defect.startswith('missing_'):
        p.update(pattern=PATTERNS[rep],rate_mode='exact_count')
        if defect=='missing_mar':p['cause_channel']=driver
        if defect=='missing_mnar':p.update(rule='soft',side='upper')
    if defect.startswith('missing_') or defect=='time_duplicate':
        item.update(duration=min(300,int(block.n)),duration_unit='samples')
    if defect=='drift':
        req=Request.resolve(DefectInjector(CONFIG).config.settings,item)
        onset=int(block.n)-int(req.duration)
        if onset<1:raise ValueError('block too short for full continuing ramp and preceding context')
        item['schedule']['onset_index']=onset
    return item

def verify(result, references, block, defect):
    assert result.episodes and not result.masks.empty
    assert result.masks.sensor_id.eq('target').all()
    clean=result.clean
    c=clean[clean.sensor_id!='target'].set_index('record_id')
    d=result.corrupted[result.corrupted.sensor_id!='target'].set_index('record_id')
    pd.testing.assert_frame_equal(c[['timestamp','value']],d.loc[c.index,['timestamp','value']],check_dtype=False)
    assert result.manifest['training_source']=='external'
    if defect not in {'bias','drift','scaling'}:
        assert result.masks.scorable.all(), 'short episode changed native/unscorable values'
    assert block.split=='train'
    for reference in references:
        assert reference.split=='train' and block.block_id!=reference.block_id
        if block.path==reference.path:
            assert block.row_stop<=reference.row_start or block.row_start>=reference.row_stop

def run_target(inputs,ds,ch,dest,suit,seed):
    references,pool=inputs.choose(ds,ch)
    reference=references[0]
    specs=inputs.specs(references)
    train,train_prov=inputs.calibration(references,specs)
    dest.mkdir(parents=True,exist_ok=False)
    gt=dest/'ground_truth'; gt.mkdir()
    train.to_parquet(gt/'calibration.parquet',index=False)
    train_prov.to_parquet(gt/'calibration_provenance.parquet',index=False)
    dump_json(gt/'target.json',{'dataset':ds,'channel':ch,'unit':reference.unit,'reference_blocks':[r.to_dict() for r in references],'companions':specs})
    variants=BASE if ch==PILOT_TARGETS[ds][0] else (CHALLENGE if ch in ('GHI','DNI') else ['spike','glitch','stuck','drift','missing_mcar','missing_mar','missing_mnar'])
    eligibility=suit[(suit.dataset==ds)&(suit.variable==ch)].set_index('defect').verdict.to_dict()
    selected=[]; excluded=[]
    for name in variants:
        if eligibility.get(name) not in ('yes','parts','context'):
            excluded.append((name,'previous suitability assessment: '+str(eligibility.get(name))))
        elif name in ('drift','scaling') and ds=='intel':
            excluded.append((name,'no independent comparable temperature companion selected'))
        elif name=='bias' and ds=='intel' and reference.unit not in ('22','23','45'):
            excluded.append((name,'documented unsuitable Intel target unit'))
        elif name in ('drift','scaling') and ds=='sensorscope' and not any(s[0]=='peer' for s in specs):
            excluded.append((name,'no eligible independent temperature companion'))
        elif name=='missing_mar' and not specs:
            excluded.append((name,'no eligible observed driver'))
        else:selected.append(name)
    rng=np.random.default_rng(seed)
    accumulated={k:[] for k in ('observations','untouched','clean','corrupted','masks','provenance')}
    episodes=[]; windows=[]; manifests=[]; attempts=[]; cases=[]
    case_no=0
    for defect in selected:
        for severity in SEVERITIES:
            used=set()
            for rep in range(3):
                case_id=f'{ds}_{ch}_{case_no:04d}'; case_no+=1
                # Prefer 300+ observations; shorter blocks are only a fallback,
                # never a reason to alter requested severity or defect semantics.
                candidates=pool[~pool.block_id.isin(used)]
                preferred=candidates[candidates.recorded>=300]
                if not preferred.empty:candidates=preferred
                candidates=candidates.iloc[rng.permutation(len(candidates))[:4]]
                outcome='unavailable'
                for attempt,(_,b) in enumerate(candidates.iterrows(),1):
                    trial_seed=int(rng.integers(0,2**31-1))
                    driver=f'companion_{len(specs)}'
                    try:
                        inp,prov=inputs.table(b,specs)
                        item=item_for(defect,severity,rep,b,driver)
                        injector=DefectInjector(CONFIG,seed=trial_seed,metadata={'target':{'timezone':ZONE.get(ds,'UTC')}})
                        result=injector.inject(inp,[item],training_df=train)
                        if not result.episodes:
                            reason='; '.join(f.reason for f in result.failures) or 'no accepted episode'
                            attempts.append(dict(case_id=case_id,block_id=b.block_id,attempt=attempt,seed=trial_seed,reason=reason))
                            continue
                        verify(result,references,b,defect)
                    except (ValueError, RuntimeError) as exc:
                        attempts.append(dict(case_id=case_id,block_id=b.block_id,attempt=attempt,seed=trial_seed,reason=str(exc)))
                        continue
                    used.add(b.block_id); outcome='success'
                    clean=result.clean
                    for key,df in [('observations',result.observations()),('untouched',clean[result.manifest['config']['output']['observation_columns']]),
                                   ('clean',clean),('corrupted',result.corrupted),('masks',result.masks),('provenance',prov)]:
                        accumulated[key].append(df.assign(case_id=case_id))
                    episodes.extend(dict(e,case_id=case_id) for e in result.episodes)
                    windows.extend(dict(w,case_id=case_id) for w in result.windows)
                    target_values=inp[inp.sensor_id=='target'].value.to_numpy()
                    coverage={}
                    for name in inp.sensor_id.unique():
                        if name=='target':continue
                        v=inp[inp.sensor_id==name].value.to_numpy()
                        coverage[name]=float((np.isfinite(v)&np.isfinite(target_values)).sum()/max(1,np.isfinite(target_values).sum()))
                    manifests.append(dict(result.manifest,case_id=case_id,block=b.to_dict(),requested=item,companion_coverage=coverage))
                    attempts.append(dict(case_id=case_id,block_id=b.block_id,attempt=attempt,seed=trial_seed,reason='accepted'))
                    break
                cases.append(dict(case_id=case_id,dataset=ds,channel=ch,unit=reference.unit,defect=defect,severity=severity,
                                  replicate=rep+1,pattern=PATTERNS[rep] if defect.startswith('missing_') else '',outcome=outcome,
                                  block_id=b.block_id if outcome=='success' else '',reference_block=';'.join(r.block_id for r in references)))
        print(ds,ch,defect,sum(x['outcome']=='success' for x in cases if x['defect']==defect),'of 9',flush=True)
    for k,tables in accumulated.items():
        if tables:
            pd.concat(tables,ignore_index=True).to_parquet((dest if k in ('observations','untouched') else gt)/(k+'.parquet'),index=False)
    for k,rows in [('episodes',episodes),('windows',windows),('manifests',manifests)]:
        dump_json(gt/(k+'.jsonl'),rows,lines=True)
    pd.DataFrame(cases).to_csv(dest/'cases.csv',index=False)
    pd.DataFrame(attempts).to_csv(gt/'attempts.csv',index=False)
    pd.DataFrame(excluded,columns=['defect','reason']).to_csv(gt/'excluded.csv',index=False)
    return cases

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=OUTPUT)
    parser.add_argument('--out',type=Path,default=DEFAULT_DEST)
    parser.add_argument('--dataset',choices=list(PILOT_TARGETS))
    cfg=parser.parse_args()
    if cfg.out.exists() and any(cfg.out.iterdir()):raise FileExistsError('choose a new output folder')
    cfg.out.mkdir(parents=True,exist_ok=True)
    inp=Inputs(cfg.source)
    suit=pd.read_csv(ROOT/'dataset_preparation/defect_suitability/suitability_by_definition.csv')
    summary=[]
    for ds,channels in PILOT_TARGETS.items():
        if cfg.dataset and ds!=cfg.dataset:continue
        for ch in channels:
            summary.extend(run_target(inp,ds,ch,cfg.out/ds/ch,suit,20261230+len(summary)))
            pd.DataFrame(summary).to_csv(cfg.out/'cases.csv',index=False)
    print(pd.DataFrame(summary).groupby(['dataset','channel','outcome']).size().to_string(),flush=True)

if __name__=='__main__':main()
