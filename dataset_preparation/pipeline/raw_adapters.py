"""Raw adapters for the four smaller Phase 1 datasets.

No learned anomaly labels. Retain raw readings; m__ columns express only
reference availability and publisher reconstruction/provenance restrictions.
"""
from __future__ import annotations
from zipfile import ZipFile
from pathlib import Path
import io
import numpy as np
import pandas as pd
import h5py
from .common import (RAW, PREP, RECORDED, RECONSTRUCTED, UNAVAILABLE, MISSING,
                     available, canonicalize, write_unit, dump, source_manifest)

BATCH_CHANNELS='T701 T702 T703 T704 T705 T706 T708 T709 T711 T712 FT703 FT704 PDI701 PDI702 PY23 FYI702 LS701 LS702'.split()
EYE_CHANNELS='GHI DNI DHI GTI_30_180 T RH'.split()
INTEL_CHANNELS='temperature light humidity battery_voltage'.split()
SSC_CHANNELS='temperature surface_temperature solar_radiation humidity soil_moisture water_mark rain wind_speed wind_direction'.split()


def _save(out,ds,unit,frame,channels,source,interval,tolerance=0):
    data,stats=canonicalize(frame,channels,interval,tolerance)
    r=write_unit(out,ds,unit,data,channels,stats,source)
    print(ds,unit,stats,flush=True)
    return r


def eye(out):
    rows=[]; files=[]
    for unit in ('OLUOL','OLWIN'):
        src=RAW/'eye2sky/data'/f'{unit}.zip'; files.append(src)
        with ZipFile(src) as arc:
            with h5py.File(io.BytesIO(arc.read(f'data/{unit}.flagged.nc')),'r') as raw, h5py.File(io.BytesIO(arc.read(f'data/{unit}.cleaned.nc')),'r') as clean:
                t=pd.to_datetime(raw['time'][:],unit='s')
                if not np.array_equal(raw['time'][:],clean['time'][:]):
                    raise ValueError(f'{unit} publisher versions not aligned')
                frame=pd.DataFrame(dict(timestamp=t,wall_time=t,source_row=np.arange(len(t)),sun_height_deg=90-clean['SZA'][:]))
                channels=[c for c in EYE_CHANNELS if c in raw and c in clean]
                for c in channels:
                    x=raw[c][:].astype(float); y=clean[c][:].astype(float)
                    x[x==-999]=np.nan; y[y==-999]=np.nan
                    flag=raw[c+'.flag'][:].astype(np.int64)
                    m=np.where(~np.isfinite(x),MISSING,np.where((flag==0)&np.isfinite(y)&(x==y),RECORDED,UNAVAILABLE)).astype('uint8')
                    reb=(flag==1024)&np.isfinite(y)
                    m[reb]=RECONSTRUCTED
                    frame[c]=np.where(reb,y,x)
                    frame['raw__'+c]=x
                    frame['q__'+c]=flag
                    frame['m__'+c]=m
                rows.append(_save(out,'eye2sky',unit,frame,channels,src.relative_to(RAW),60))
    return rows,files


def batch(out):
    base=RAW/'batch_distillation_plant/data'
    files=[next(base.glob(f'{i}_*.zip')) for i in ('01','02','03','00')]
    exclusions=pd.read_csv(PREP/'exclusions_and_splits/exclusions_batch.csv')
    rows=[]
    with ZipFile(files[0]) as sensor,ZipFile(files[1]) as actuator,ZipFile(files[2]) as uncertainty,ZipFile(files[3]) as labels:
        maps=[{'/'.join(n.split('/')[-4:]):n for n in z.namelist() if n.endswith('.csv')} for z in (sensor,actuator,uncertainty,labels)]
        for rel,member in sorted(maps[0].items()):
            if not rel.startswith('Operation/') or 'train_normal' not in rel: continue
            raw=pd.read_csv(sensor.open(member),dtype={'Time':str})
            u=pd.read_csv(uncertainty.open(maps[2][rel]),dtype={'Time':str})
            a=pd.read_csv(actuator.open(maps[1][rel]),dtype={'Time':str})
            if not raw.Time.equals(u.Time) or not raw.Time.equals(a.Time):
                raise ValueError(f'Batch sensor/flag/actuator source alignment failed: {rel}')
            run=rel.removeprefix('Operation/batch_dist_').removesuffix('.csv')
            time=pd.Timestamp('2000-01-01')+pd.to_timedelta(raw.Time,errors='coerce')
            frame=pd.DataFrame(dict(timestamp=time,wall_time=time,source_row=np.arange(len(raw)),publisher_interpolated=u.Data_interpolated))
            channels=[*BATCH_CHANNELS,*['A_'+c for c in a if c!='Time']]
            publisher_event=np.zeros(len(frame),dtype=bool)
            if rel in maps[3]:
                lab=pd.read_csv(labels.open(maps[3][rel]),dtype={'Time':str})
                if lab.Time.equals(raw.Time):
                    publisher_event=lab.iloc[:,1].fillna(0).ne(0).to_numpy()
            frame['publisher_event']=publisher_event
            for c in channels:
                x=pd.to_numeric(a[c[2:]] if c.startswith('A_') else raw[c],errors='coerce').to_numpy(dtype=float)
                m=available(x)
                if not c.startswith('A_'):
                    m[np.isfinite(x)&u.Data_interpolated.ne(0).to_numpy()]=RECONSTRUCTED
                    # Provenance-labelled flow artefacts, not unconfirmed statistical anomalies.
                    for q in exclusions[(exclusions.entity==run)&exclusions.reason.str.contains('annotated by the publisher|annotated',case=False,na=False)].itertuples():
                        if c not in q.channel.split(',') and q.channel!='all': continue
                        if pd.isna(q.start) or pd.isna(q.end):
                            continue
                        lo=pd.to_timedelta(q.start,errors='coerce'); hi=pd.to_timedelta(q.end,errors='coerce')
                        if pd.notna(lo) and pd.notna(hi):
                            k=time.between(pd.Timestamp('2000-01-01')+lo,pd.Timestamp('2000-01-01')+hi).to_numpy()
                            m[k&np.isfinite(x)]=UNAVAILABLE
                frame[c]=x; frame['m__'+c]=m
            rows.append(_save(out,'batch',run,frame,channels,f'{files[0].name}:{member}',1))
    return rows,files


def _publisher(path):
    c=pd.read_csv(path,quotechar="'",skipinitialspace=True)
    c.columns=c.columns.str.strip()
    c['wall_time']=pd.to_datetime(c.timestamp,errors='coerce')
    return c


def _accepted(raw,clean,c,tol):
    """Exact time and value match to the non-interpolated publisher file.

    Duplicates are compared by the common resolver later; a conflict in the
    publisher table is never used to certify a measurement.
    """
    q=clean[['wall_time',c]].drop_duplicates()
    q=q[~q.wall_time.duplicated(keep=False)].set_index('wall_time')[c]
    expected=q.reindex(raw.wall_time).to_numpy(dtype=float)
    return np.isfinite(expected)&np.isclose(raw[c].to_numpy(dtype=float),expected,rtol=0,atol=tol)


def intel(out):
    rows=[]; files=[]; base=RAW/'intel/data'
    for p in sorted((base/'raw').glob('Node*.txt')):
        n=int(p.stem[4:]); cp=base/'not-interpolated/clean'/f'Node{n:02d}_clean.txt'; files.extend([p,cp])
        r=pd.read_csv(p,sep=r'\s+',names='date clock epoch mote temperature humidity light battery_voltage'.split(),dtype=str,on_bad_lines='skip')
        wall=pd.to_datetime(r.date+' '+r.clock,format='mixed',errors='coerce').dt.floor('s')
        r['wall_time']=wall; r['source_row']=np.arange(len(r))
        c=_publisher(cp)
        r=r.loc[wall.between(c.wall_time.min(),c.wall_time.max())].copy()
        for k in ['epoch',*INTEL_CHANNELS]: r[k]=pd.to_numeric(r[k],errors='coerce')
        # Epoch is a nominal measurement-sequence coordinate. Preserve actual
        # source civil timestamp separately; no sorting and no epoch reset repair.
        r['timestamp']=pd.to_datetime(r.epoch*30,unit='s',errors='coerce')
        frame=r[['timestamp','wall_time','source_row','epoch',*INTEL_CHANNELS]].copy()
        for k in INTEL_CHANNELS:
            m=available(frame[k])
            if k in ('temperature','light'):
                ok=_accepted(frame,c,k,5e-5 if k=='temperature' else 5e-3)
                m[(m==RECORDED)&~ok]=UNAVAILABLE
            frame['m__'+k]=m
        frame['clock_disturbance']=frame.wall_time.dt.normalize().eq(pd.Timestamp('2004-03-02'))
        rows.append(_save(out,'intel',str(n),frame.reset_index(drop=True),INTEL_CHANNELS,p.relative_to(RAW),30))
    return rows,files


def sensorscope(out):
    rows=[]; files=[]; base=RAW/'sensorscope/data'
    for cp in sorted((base/'not-interpolated/motes_clean').glob('*_clean_formatted.txt')):
        n=int(cp.name.split('-')[2].split('_')[0]); p=base/'raw'/f'stbernard-meteo-{n}.txt'; files.extend([p,cp])
        names=['id','Y','M','D','h','m','s','ep',*SSC_CHANNELS]
        r=pd.read_csv(p,sep=r'\s+',names=names,dtype=str,on_bad_lines='skip').apply(pd.to_numeric,errors='coerce')
        r['source_row']=np.arange(len(r))
        r['wall_time']=pd.to_datetime(dict(year=r.Y,month=r.M,day=r.D,hour=r.h,minute=r.m,second=r.s),errors='coerce')
        c=_publisher(cp)
        r=r.loc[r.wall_time.between(c.wall_time.min(),c.wall_time.max())].copy()
        r['timestamp']=pd.to_datetime(r.ep,unit='s',errors='coerce')
        frame=r[['timestamp','wall_time','source_row',*SSC_CHANNELS]].copy()
        for k in SSC_CHANNELS:
            m=available(frame[k])
            if k=='temperature':
                ok=_accepted(frame,c,k,1e-6)
                m[(m==RECORDED)&~ok]=UNAVAILABLE
                # Ambiguous -1: retain the observation; reject for injection
                # only if the original and publisher record do not agree.
                frame['ambiguous_temperature_code']=frame[k].eq(-1)
            frame['m__'+k]=m
        rows.append(_save(out,'sensorscope',str(n),frame.reset_index(drop=True),SSC_CHANNELS,p.relative_to(RAW),120,5))
    return rows,files


def build_small(out):
    all_rows=[]; all_files=[]
    for func in (eye,batch,intel,sensorscope):
        rows,files=func(out); all_rows.extend(rows); all_files.extend(files)
    pd.DataFrame(all_rows).to_csv(out/'source_index.csv',index=False)
    dump(out/'sources.json',source_manifest(all_files))
    return all_rows
