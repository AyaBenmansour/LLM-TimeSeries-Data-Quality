"""Allocate indivisible groups, estimate gap budgets on train data, and locate regions."""
from __future__ import annotations
from pathlib import Path
from functools import lru_cache
import numpy as np
import pandas as pd

from tsdq.pilot import assign_splits
from .common import PREP, RAW, OUTPUT, INTERVAL, RECORDED, RECONSTRUCTED, dump

SOLAR={'GHI','DNI','DHI','GTI_30_180','P_AC'}
PILOT_TARGETS={'eye2sky':['T','DHI','GHI','DNI'],'batch':['T703'],'intel':['temperature'],
               'sensorscope':['temperature'],'utrecht':['P_AC']}
EVENTS={'eye2sky':[('2022-07-19','2022-07-21','regional heat'),('2022-10-25 08:30','2022-10-25 12:01','partial eclipse (cloud-obscured)')],
        'utrecht':[('2015-03-20 07:30','2015-03-20 12:01','partial eclipse')],
        'intel':[('2004-03-02','2004-03-03','recorded clock disturbance')]}


def group_keys(ds,unit,frame):
    if ds=='batch':
        return np.full(len(frame),unit.rsplit('/',1)[0],dtype=object)
    if ds=='utrecht':
        return np.full(len(frame),unit,dtype=object)
    date=frame.wall_time.dt.normalize()
    if ds=='eye2sky':
        start=pd.Timestamp('2022-04-01')
        return (start+pd.to_timedelta(((date-start).dt.days//14)*14,unit='D')).dt.strftime('%Y-%m-%d').to_numpy()
    return date.dt.strftime('%Y-%m-%d').to_numpy()


def event_mask(ds,frame):
    m=np.zeros(len(frame),bool)
    for a,b,_ in EVENTS.get(ds,[]):
        m|=(frame.wall_time.ge(a)&frame.wall_time.lt(b)).to_numpy()
    return m


def source_files(out):
    cols=['dataset','unit','path','channels']
    return pd.concat([pd.read_csv(out/'source_index.csv',dtype={'unit':str})[cols],
                      pd.read_csv(out/'utrecht_index.csv',dtype={'unit':str})[cols]],ignore_index=True)


def get_alloc(out):
    all_sources=source_files(out)
    groups={d:set() for d in INTERVAL}
    forced={d:set() for d in INTERVAL}
    for r in all_sources.itertuples():
        ds,unit=r.dataset,r.unit
        if ds=='utrecht':
            groups[ds].update(r.channels.split())
        elif ds=='batch':
            if unit.startswith('ternary'): groups[ds].add(unit.rsplit('/',1)[0])
        elif ds=='eye2sky' and unit!='OLUOL':
            continue
        else:
            f=pd.read_parquet(out/r.path,columns=['wall_time','m__'+PILOT_TARGETS[ds][0]])
            good=f['m__'+PILOT_TARGETS[ds][0]].eq(RECORDED).to_numpy(copy=True)
            good &= ~event_mask(ds,f)
            if ds=='sensorscope' and unit=='9': continue
            groups[ds].update(group_keys(ds,unit,f)[good])
            if ds=='eye2sky':
                forced[ds].update(group_keys(ds,unit,f)[event_mask(ds,f)])
    forced['utrecht'].update({'ID009','ID128'})
    roles={}
    for ds,g in groups.items():
        roles[ds]=assign_splits(g,forced_test=forced[ds],chronological=ds in ('eye2sky','intel','sensorscope'))
    pd.DataFrame([dict(dataset=ds,group=k,split=v,forced_test=k in forced[ds]) for ds,rr in roles.items() for k,v in rr.items()]).to_csv(out/'splits.csv',index=False)
    return roles


def groups_for(ds,unit,frame,roles):
    keys=group_keys(ds,unit,frame)
    role=pd.Series(keys).map(roles[ds]).fillna('excluded').to_numpy(copy=True)
    role[event_mask(ds,frame)]='held_out_event'
    if ds=='sensorscope' and unit=='9': role[:]='excluded'
    if ds=='eye2sky' and unit!='OLUOL':
        # Companion station inherits exactly the same temporal partition.
        pass
    return keys,role


def runs(keys,roles,period):
    cuts=np.r_[0,np.flatnonzero((keys[1:]!=keys[:-1])|(roles[1:]!=roles[:-1])|(period[1:]!=period[:-1]))+1,len(keys)]
    return zip(cuts[:-1],cuts[1:])


def target_fields(out):
    """Yield all genuinely rebuilt target channels, with chronological row index."""
    for r in source_files(out).itertuples():
        if r.dataset=='utrecht':
            for c in r.channels.split():
                f=pd.read_parquet(out/r.path,columns=['timestamp','wall_time','source_row','period','missing_before','sun_height_deg',c,'m__'+c])
                yield r.dataset,c,r.path,'P_AC',c,f
        elif r.dataset=='eye2sky' and r.unit=='OLWIN':
            continue
        else:
            f=pd.read_parquet(out/r.path)
            for c in r.channels.split():
                if c.startswith('A_'): continue  # operational context, not a selected target variable
                yield r.dataset,r.unit,r.path,c,c,f


def gap_lengths(t,status,lo,hi,step):
    good=np.flatnonzero(np.isin(status[lo:hi],[RECORDED,RECONSTRUCTED]))+lo
    if len(good)<2:return np.array([],dtype=int)
    return np.maximum(np.rint(np.diff(t[good])/1e9/step)-1,0).astype(int)


def pilot_gap_budgets(out,roles):
    # Primary channel only, all training sources. For Utrecht use primary P_AC
    # across training systems. No test values determine a threshold.
    gap={d:[] for d in INTERVAL}
    for ds,u,path,ch,c,f in target_fields(out):
        if ch!=PILOT_TARGETS[ds][0]:continue
        k,role=groups_for(ds,u,f,roles); m=f['m__'+c].to_numpy()
        t=f.timestamp.to_numpy().astype('datetime64[ns]').astype('int64')
        for a,b in runs(k,role,f.period.to_numpy()):
            if role[a]=='train':
                x=gap_lengths(t,m,a,b,INTERVAL[ds]); gap[ds].append(x[x>0])
    rows=[]
    for ds,parts in gap.items():
        x=np.concatenate(parts) if parts else np.array([],dtype=int)
        q=np.quantile(x,[.5,.95,.99]) if len(x) else [0,0,0]
        # Conservative pilot guardrails: retain all holes up to 30 nominal
        # periods, cap at 120. These are policy choices, not physical laws.
        limit=int(np.clip(np.ceil(q[1]),30,120))
        rows.append(dict(dataset=ds,positive_train_gaps=len(x),p50=q[0],p95=q[1],p99=q[2],max_gap=limit,
                         gap_minutes=limit*INTERVAL[ds]/60))
    pd.DataFrame(rows).to_csv(out/'gap_policy.csv',index=False)
    return {r['dataset']:r['max_gap'] for r in rows}


def region_rows(out,roles,budgets):
    regions=[]; blocks=[]; controls=[]
    for ds,u,path,ch,c,f in target_fields(out):
        k,role=groups_for(ds,u,f,roles)
        status=f['m__'+c].to_numpy()
        t=f.timestamp.to_numpy().astype('datetime64[ns]').astype('int64')
        period=f.period.to_numpy()
        rec=(status==RECORDED)
        solar=ch in SOLAR
        daylight=(f.sun_height_deg.to_numpy()>10) if solar else np.ones(len(f),bool)
        if ds=='utrecht':
            # Event control only if the system is in the test group.
            is_test=roles[ds].get(u)=='test'
        else:
            is_test=True
        for a,b in runs(k,role,period):
            if role[a]=='held_out_event':
                if is_test and ch in PILOT_TARGETS[ds] and rec[a:b].any():
                    controls.append(dict(dataset=ds,unit=u,channel=ch,path=path,row_start=a,row_stop=b,
                                         group=k[a],observed=int(rec[a:b].sum()),event=next((name for start,end,name in EVENTS[ds] if pd.Timestamp(start)<=f.wall_time.iloc[a]<pd.Timestamp(end)), 'documented event')))
                continue
            if role[a] not in ('train','validation','test'):continue
            good=np.flatnonzero(np.isin(status[a:b],[RECORDED,RECONSTRUCTED]))+a
            if not len(good):continue
            lost=np.maximum(np.rint(np.diff(t[good])/1e9/INTERVAL[ds])-1,0)
            cuts=np.r_[0,np.flatnonzero(lost>budgets[ds])+1,len(good)]
            # Regions remain independent of 300-reading evaluation windows.
            for p,q in zip(cuts[:-1],cuts[1:]):
                lo,hi=int(good[p]),int(good[q-1]+1)
                count=q-p
                if count<1:continue
                region=dict(dataset=ds,unit=u,channel=ch,column=c,path=path,group=k[a],split=role[a],period=int(period[a]),
                      row_start=lo,row_stop=hi,n=hi-lo,available=int(count),recorded=int(rec[lo:hi].sum()),
                      start=f.timestamp.iloc[lo],end=f.timestamp.iloc[hi-1],missing_slots=int(f.missing_before.iloc[lo+1:hi].sum()))
                region['region_id']=f'r{len(regions):08d}'; regions.append(region)
                if ch not in PILOT_TARGETS[ds]:continue
                # Bounded pilot scenarios defined *before* injection. Daylight
                # solar scenarios are explicitly a separate stratum; nights
                # remain in the original region/archive as genuine context.
                if solar:
                    day=f.wall_time.iloc[lo:hi].dt.normalize().to_numpy()
                    dd=daylight[lo:hi]
                    cuts2=np.r_[0,np.flatnonzero((dd[1:]!=dd[:-1])|(day[1:]!=day[:-1]))+1,hi-lo]
                    intervals=[(lo+i,lo+j) for i,j in zip(cuts2[:-1],cuts2[1:]) if dd[i]]
                else:
                    intervals=[(lo,hi)]
                width=min(24*3600,900*INTERVAL[ds])*10**9
                for i,j in intervals:
                    ids=(t[i:j]-t[i])//width
                    edges=np.r_[0,np.flatnonzero(np.diff(ids))+1,j-i]
                    for x,y in zip(edges[:-1],edges[1:]):
                        left,right=i+x,i+y
                        nobs=int(rec[left:right].sum())
                        if right-left<100 or nobs<100:continue
                        blocks.append(dict(**{z:region[z] for z in ('dataset','unit','channel','column','path','group','split','period','region_id')},
                                           block_id=f'b{len(blocks):08d}',row_start=int(left),row_stop=int(right),
                                           n=int(right-left),recorded=nobs,recorded_share=nobs/(right-left),
                                           start=f.timestamp.iloc[left],end=f.timestamp.iloc[right-1]))
    pd.DataFrame(regions).to_parquet(out/'regions.parquet',index=False)
    pd.DataFrame(blocks).to_csv(out/'pilot_blocks.csv',index=False)
    controls=pd.DataFrame(controls)
    controls.to_csv(out/'event_controls.csv',index=False)
    print('Regions',len(regions),'pilot blocks',len(blocks),'event controls',len(controls),flush=True)
    b=pd.DataFrame(blocks)
    print(b.groupby(['dataset','split']).size().unstack(fill_value=0).to_string(),flush=True)
    return b


def build_regions(out=OUTPUT):
    roles=get_alloc(out)
    budgets=pilot_gap_budgets(out,roles)
    return region_rows(out,roles,budgets)
