"""Do native gaps look random? usage: native_13_missing_pattern.py <scratch>. Reads data only.
Utrecht: every 5th system, daylight, between first and last record. Intel: 10 motes, 31 s epochs.
clustering = P(missing | previous missing) / P(missing); 1 = independent. shared = P(missing | another unit missing) / P(missing)."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd,pyarrow.parquet as pq
S=sys.argv[1]+'/data/'; up=np.load(S+'utr/sun.npy',mmap_mode='r')[0]; day_ok=up<80; T=np.load(S+'utr/t.npy').astype('datetime64[s]')
ids=sorted(pd.read_csv('dataset_preparation/exclusions_and_splits/utr_eligible_days.csv',usecols=['entity']).entity.unique())[::5]; X=pq.ParquetFile(S+'utr/raw.parquet').read(ids); M={};L=[];D=[];R=[]
dn=(T.astype('datetime64[D]')-T[0].astype('datetime64[D]')).astype(int)
for c in ids:
    m=np.isnan(X[c].to_numpy().astype(float)); q=np.flatnonzero(~m); u=day_ok.copy(); u[:q[0]]=False; u[q[-1]+1:]=False; M[c]=np.where(u,m,np.nan); z=m[u]
    e=np.flatnonzero(np.diff(np.r_[0,z.astype(np.int8),0])); l=e[1::2]-e[::2]; L.append(l); n=np.bincount(dn[u],minlength=dn[-1]+1); k=np.bincount(dn[u],m[u],minlength=dn[-1]+1); s=k[n>0]/n[n>0]; D.append(s)
    hi=np.mean(m[u&(up<50)]); lo=np.mean(m[u&(up>=70)]); R.append((c,z.mean(),(z[1:]&z[:-1]).sum()/z[:-1].sum()/z.mean(),hi,lo,(s>.99).mean(),(s<.02).mean(),k[(k/np.maximum(n,1))>.99].sum()/k.sum()))
o=pd.DataFrame(R,columns='system share clustering share_high_sun share_low_sun days_fully_missing days_under_2pct missing_in_full_days'.split()); print(o.drop(columns='system').describe(percentiles=[.5]).round(3).to_string())
l=np.concatenate(L); print('holes: share by length 1,2-10,11-60,>60 (count | of missing minutes)',[(round(((l>=a)&(l<=b)).mean(),3),round(l[(l>=a)&(l<=b)].sum()/l.sum(),3)) for a,b in((1,1),(2,10),(11,60),(61,10**9))])
W=np.array([M[c][::7] for c in ids]); f=[]
for i in range(len(ids)):
    j=(i+1)%len(ids); a,b=W[i],W[j]; k=np.isfinite(a)&np.isfinite(b); a,b=a[k]>0,b[k]>0; f.append((a&b).sum()/b.sum()/a.mean())
print('Utrecht shared between two systems, ratio median',np.median(f).round(2)); yr=pd.DatetimeIndex(T).year; print({int(y):round(float(np.nanmean(np.array([np.nanmean(M[c][yr==y]) if np.isfinite(M[c][yr==y]).any() else np.nan for c in ids]))),3) for y in np.unique(yr)})
d=pd.read_parquet(S+'intel.parquet'); t0=d.s.min(); G=[]; Q={}
for n,g in d.groupby('node'):
    i=np.unique(((g.s-t0).dt.total_seconds()/31).round().astype(int)); m=np.ones(i[-1]-i[0]+1,bool); m[i-i[0]]=False; e=np.flatnonzero(np.diff(np.r_[0,m.astype(np.int8),0])); l=e[1::2]-e[::2]; Q[n]=(i[0],m); G.append((n,m.mean(),(m[1:]&m[:-1]).sum()/m[:-1].sum()/m.mean(),(l==1).mean(),l.max()))
print(pd.DataFrame(G,columns='mote share clustering single_holes longest'.split()).round(2).to_string()); o.to_csv('dataset_preparation/test_results/native_missing_pattern_utrecht.csv',index=False)
