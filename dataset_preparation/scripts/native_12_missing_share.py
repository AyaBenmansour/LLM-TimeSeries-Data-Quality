"""Share of native missing values per series. usage: native_12_missing_share.py <scratch> . Reads data only.
Expected records: 1 min grid (Eye2Sky, Utrecht daylight between a system's first and last record), 1 s (batch, inside a run), 30 s epochs (Intel, SensorScope 120 s) between first and last record. Interpolated batch seconds are listed apart."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd,pyarrow.parquet as pq
S=sys.argv[1]+'/data/'; R=[]
def add(ds,ent,ch,exp,miss,holes,reb=0): R.append((ds,ent,ch,int(exp),int(miss),miss/exp,int(holes),reb))
nr=lambda m:int((np.diff(np.r_[0,m.astype(np.int8)])==1).sum())
e=pd.read_pickle(S+'eye.pkl')
for c in 'GHI DNI DHI GTI_30_180 T RH'.split():
    m=(e[c].isna()&e[c+'_f'].isna()).values
    if c not in('T','RH'): m=m[(e.SZA<80).values]
    add('eye2sky','OLUOL',c,len(m),m.sum(),nr(m))
d=pd.read_parquet(S+'batch.parquet'); d=d[(d.phase=='Operation')&d.normal&~d.run.str.contains('binary')]
for r,g in d.groupby('run'):
    s=np.unique(g.sec); x=s[-1]-s[0]+1; add('batch',r,'all',x,x-len(s)+g[['T703','PY23']].isna().any(axis=1).sum(),(np.diff(s)>1).sum(),(g.flag!=0).mean())
for f,ds,tc,st in(('intel','intel','s',31),('ssc','sensorscope','civ',120)):
    d=pd.read_parquet(S+f+'.parquet')
    for n,g in d.groupby('node'):
        t=np.sort(g[tc].drop_duplicates().values); dt=np.diff(t)/np.timedelta64(1,'s'); dt=dt[dt>10]; k=np.maximum(np.round(dt/st),1); add(ds,n,'temperature',k.sum()+1,(k-1).sum(),(k>1).sum())
f=pq.ParquetFile(S+'utr/raw.parquet'); up=np.load(S+'utr/sun.npy',mmap_mode='r')[0]<80; ids=sorted(pd.read_csv('dataset_preparation/exclusions_and_splits/utr_eligible_days.csv',usecols=['entity']).entity.unique())
for i in range(0,len(ids),25):
    T=f.read(ids[i:i+25])
    for c in ids[i:i+25]:
        x=np.isnan(T[c].to_numpy().astype(float)); q=np.flatnonzero(~x); u=up.copy(); u[:q[0]]=False; u[q[-1]+1:]=False; m=x[u]; add('utrecht',c,'P_AC',len(m),m.sum(),nr(m))
o=pd.DataFrame(R,columns='dataset entity channel expected missing share holes interpolated_share'.split()); o.to_csv('dataset_preparation/test_results/native_missing_share.csv',index=False)
print(o.groupby('dataset').agg(series=('share','size'),lo=('share','min'),med=('share','median'),hi=('share','max'),holes=('holes','sum'),over5=('share',lambda s:(s>.05).sum()),over10=('share',lambda s:(s>.1).sum())).round(4).to_string()); print(o[o.dataset.isin(['eye2sky','intel','sensorscope'])].drop(columns='interpolated_share').round(4).to_string()); print(o[o.dataset=='utrecht'].share.describe(percentiles=[.1,.25,.5,.75,.9]).round(4).to_dict())
