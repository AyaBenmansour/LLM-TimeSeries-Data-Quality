"""Independent verification of native defects reported inside the 'clean' WSN data."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd
S=sys.argv[1]; A=pd.read_parquet(S+'/data/intel.parquet').dropna(subset=['epoch','ts']); 
# epoch schedule common to all motes: t = a + 30.0007*epoch ; robust fit on all motes together
t=(A.ts-pd.Timestamp('2004-02-28')).dt.total_seconds().values; k=A.epoch.values.astype(float); r=t-30.0007*k; med=np.median(r); lag=r-med; A['lag']=lag
bad=np.abs(lag)>60; print('rows',len(A),'|lag|>60s',bad.sum(),'max',np.abs(lag[np.abs(lag)<1e4]).max(),'epoch-misread(>1e4 s)',(np.abs(lag)>1e4).sum())
b=A[bad&(np.abs(lag)<1e4)]; print(b.groupby(b.s.dt.date).agg(n=('lag','size'),motes=('node','nunique'),first=('s','min'),last=('s','max'),med=('lag','median')).to_string())
x=A[(A.s.dt.date==pd.Timestamp('2004-03-02').date())&(np.abs(lag)<1e4)]; h=x.groupby(x.s.dt.hour).lag.agg(['median','max','min','size']); print(h.round(0).to_string())
g=A[~bad]; print('outside: lag quantiles s',g.lag.quantile([.005,.05,.5,.95,.995]).round(2).to_dict())
print('per mote rows left excluding 2 March:',A[A.s.dt.date!=pd.Timestamp('2004-03-02').date()].groupby('node').size().to_dict())
L=A[A.light>=1847.3]; print('light at cap by mote',L.groupby('node').size().to_dict())
q=pd.read_parquet(S+'/data/ssc.parquet')
for n,g in q.groupby('node'):
    m=g.temperature.values; same=np.r_[False,m[1:]==m[:-1]]; e=np.flatnonzero(np.diff(np.r_[0,same.astype(int),0])); 
    if len(e): L=e[1::2]-e[::2]; i=L.argmax(); print('ssc node',n,'longest identical run',L[i]+1,'value',m[e[::2][i]],'at',g.civ.values[e[::2][i]-1],' gaps<=10 s:',int((g.civ.diff().dt.total_seconds()<=10).sum()),' unmatched',int((~g.ok).sum()))
z=q[(q.node==15)&(q.civ>='2007-09-25 06:10')&(q.civ<='2007-09-25 06:50')]; print(z[['civ','temperature','RH','Ts','sol','ws']].iloc[4:16].to_string())
