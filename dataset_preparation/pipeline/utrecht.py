"""Stream original Utrecht CSVs, retaining nights and original values."""
from __future__ import annotations
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from .common import PREP, RAW, RECORDED, UNAVAILABLE, MISSING, OUTSIDE, dump, source_manifest


def solar_height(t,lat=52.11,lon=5.18):
    sec=t.astype('datetime64[s]').astype('int64').to_numpy() if isinstance(t,pd.Series) else t.astype('datetime64[s]').astype('int64')
    n=sec/86400+2440587.5-2451545.0
    L=np.radians((280.460+.9856474*n)%360)
    g=np.radians((357.528+.9856003*n)%360)
    lam=L+np.radians(1.915*np.sin(g)+.020*np.sin(2*g))
    e=np.radians(23.439-4e-7*n)
    dec=np.arcsin(np.sin(e)*np.sin(lam))
    ra=np.arctan2(np.cos(e)*np.sin(lam),np.cos(lam))
    ha=(np.radians(((6.697375+.0657098242*n+(sec%86400)/3600)%24)*15+lon)-ra+np.pi)%(2*np.pi)-np.pi
    return np.degrees(np.arcsin(np.sin(np.radians(lat))*np.sin(dec)+np.cos(np.radians(lat))*np.cos(dec)*np.cos(ha)))


def build_utrecht(out):
    base=RAW/'utrecht'
    raw=base/'data/unfiltered_pv_power_measurements.csv'
    filtered=base/'data/filtered_pv_power_measurements_ac.csv'
    meta_file=base/'others/metadata.csv'
    meta=pd.read_csv(meta_file,sep=';').dropna(subset=['ID']).set_index('ID')
    scope=pd.read_csv(PREP/'exclusions_and_splits/splits.csv')
    units=sorted(scope.loc[(scope.dataset=='utrecht')&(scope.unit!='all'),'unit'].unique())
    assert set(units)<=set(meta.index)
    cols=['DateTime',*units]
    start=pd.to_datetime(meta.loc[units,'begin_ts'],utc=True).dt.tz_localize(None)
    end=pd.to_datetime(meta.loc[units,'end_ts'],utc=True).dt.tz_localize(None)
    folder=out/'utrecht'; folder.mkdir(parents=True,exist_ok=True)
    writers={}; n=0; prev=None; gaps=0; counts={c:np.zeros(10,dtype=np.int64) for c in units}
    try:
        for a,b in zip(pd.read_csv(raw,usecols=cols,chunksize=70000),pd.read_csv(filtered,usecols=cols,chunksize=70000),strict=True):
            if len(a)!=len(b) or not a.DateTime.equals(b.DateTime):
                raise ValueError('Utrecht original/filtered time alignment failed')
            t=pd.to_datetime(a.DateTime,utc=True,errors='raise').dt.tz_localize(None).reset_index(drop=True)
            if not t.is_monotonic_increasing or t.duplicated().any() or prev is not None and t.iloc[0]<=prev:
                raise ValueError('Utrecht clock is not strictly increasing; cannot stream without boundary resolution')
            delta=t.diff().dt.total_seconds().to_numpy(copy=True)
            if prev is not None: delta[0]=(t.iloc[0]-prev).total_seconds()
            missing=np.maximum(np.rint(np.nan_to_num(delta,nan=60)/60)-1,0).astype(np.int64)
            gaps+=missing.sum(); prev=t.iloc[-1]
            tt=t.to_numpy()
            v={'timestamp':tt,'wall_time':tt,'source_row':np.arange(n,n+len(t)), 'period':np.zeros(len(t),dtype=np.int32),
               'duplicate_count':np.ones(len(t),dtype=np.int16),'missing_before':missing,'irregular_step':(delta!=60)&np.isfinite(delta)&(missing==0),
               'sun_height_deg':solar_height(t)}
            for c in units:
                x=a[c].to_numpy(dtype=float); y=b[c].to_numpy(dtype=float)
                m=np.where(~np.isfinite(x),MISSING,np.where(np.isfinite(y)&(x==y),RECORDED,UNAVAILABLE)).astype(np.uint8)
                m[(t<start[c])|(t>end[c])]=OUTSIDE
                counts[c]+=np.bincount(m,minlength=10)
                v[c]=x; v['m__'+c]=m
            year=t.dt.year.to_numpy()
            frame=pd.DataFrame(v)
            for y in np.unique(year):
                table=pa.Table.from_pandas(frame.loc[year==y],preserve_index=False)
                if y not in writers:
                    writers[y]=pq.ParquetWriter(folder/f'{y}.parquet',table.schema,compression='zstd',use_dictionary=False)
                writers[y].write_table(table)
            n+=len(t)
            if n%350000==0: print('Utrecht source rows',n,flush=True)
    finally:
        for w in writers.values(): w.close()
    rows=[dict(dataset='utrecht',unit=str(y),path=f'utrecht/{y}.parquet',channels=' '.join(units),source=str(raw.relative_to(RAW)),
               rows=pq.ParquetFile(folder/f'{y}.parquet').metadata.num_rows,canonical=pq.ParquetFile(folder/f'{y}.parquet').metadata.num_rows,
               unreadable=0,periods=1,duplicates=0,conflicts=0) for y in sorted(writers)]
    pd.DataFrame(rows).to_csv(out/'utrecht_index.csv',index=False)
    pd.DataFrame([dict(unit=c,**{f'mark_{i}':int(k) for i,k in enumerate(counts[c])}) for c in units]).to_csv(out/'utrecht_status.csv',index=False)
    dump(out/'utrecht_sources.json',dict(sources=source_manifest([raw,filtered,meta_file]),raw_rows=n,implicit_missing_slots=int(gaps),
                                         scope=units,period='full original clock; all day/night rows retained'))
    print('Utrecht complete',n,'rows',len(units),'systems',flush=True)
    return rows

