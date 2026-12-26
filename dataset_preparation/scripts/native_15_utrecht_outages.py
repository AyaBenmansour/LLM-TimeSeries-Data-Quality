"""Why are Utrecht gaps more common at low sun? usage: native_15_utrecht_outages.py <scratch>. Reads data only. 35 systems, daylight (sun above 10 deg), each between its first and last record.
Fleet outage = minute at which at least 80 % of the active sampled systems are missing. Same-day test: missing share at low (10-20 deg) and high sun (above 40) on the same day, only days that have both."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd,pyarrow.parquet as pq
S=sys.argv[1]+'/data/'; z=np.load(S+'utr/sun.npy',mmap_mode='r')[0]; k=np.flatnonzero(z<80); sun=90-np.asarray(z[k]); t=pd.DatetimeIndex(np.load(S+'utr/t.npy').astype('datetime64[s]')[k])
ids=sorted(pd.read_csv('dataset_preparation/exclusions_and_splits/utr_eligible_days.csv',usecols=['entity']).entity.unique())[::5]; T=pq.ParquetFile(S+'utr/raw.parquet').read(ids)
M=np.array([np.isnan(T[c].to_numpy().astype(np.float32)[k]) for c in ids]); A=np.zeros_like(M)
for i,m in enumerate(M): f=np.flatnonzero(~m); A[i,f[0]:f[-1]+1]=True
M&=A; n=A.sum(0); s=np.where(n>0,M.sum(0)/np.maximum(n,1),0); F=(s>=.8)&(n>=8); print('active systems per minute, median',np.median(n),'| share of minutes with fleet outage',round(F.mean(),4)); print('share of missing cells inside fleet outages',round(M[:,F].sum()/M.sum(),3),'| missing share overall',round(M.sum()/A.sum(),4),'| without fleet outages',round(M[:,~F].sum()/A[:,~F].sum(),4))
lo,hi=sun<20,sun>40; g=lambda q:(M[:,q].sum(1)/np.maximum(A[:,q].sum(1),1)); 
for n_,q in(('all',np.ones(len(sun),bool)),('without fleet outages',~F)): print(n_,'median missing at low sun',round(np.median(g(q&lo)),4),'high sun',round(np.median(g(q&hi)),4))
d=t.normalize().values; du,di=np.unique(d,return_inverse=True); R=[]
for i in range(len(ids)):
    c=lambda q:(np.bincount(di[q],M[i][q],len(du)),np.bincount(di[q],minlength=len(du))); a,na=c(A[i]&lo); b,nb=c(A[i]&hi); w=(na>20)&(nb>20); R.append((ids[i],int(w.sum()),(a[w]/na[w]).mean(),(b[w]/nb[w]).mean()))
o=pd.DataFrame(R,columns='system days low_sun high_sun'.split()); o.to_csv('dataset_preparation/test_results/utr_missing_same_day_sun.csv',index=False); print('same day: median low',round(o.low_sun.median(),4),'high',round(o.high_sun.median(),4),'| systems with more at low sun',(o.low_sun>o.high_sun).sum(),'of',len(o))
p=pd.DataFrame(dict(ym=t.to_period('M').astype(str),y=t.year,mo=t.month,m=M.sum(0),a=A.sum(0),f=F)); q=p.groupby(['y','mo'])[['m','a']].sum(); print((q.m/q.a).unstack().round(2).to_string())
r=np.flatnonzero(np.diff(np.r_[0,F.astype(np.int8),0])); L=sorted(((r[2*j+1]-r[2*j],str(t[r[2*j]]),str(t[r[2*j+1]-1])) for j in range(len(r)//2)),reverse=True); print(len(L),L[:8])
