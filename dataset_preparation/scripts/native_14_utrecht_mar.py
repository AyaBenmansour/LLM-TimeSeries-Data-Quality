"""Utrecht gaps: does sun height explain them (MAR), or does the power level still matter at equal sun height (hint of MNAR)? usage: native_14_utrecht_mar.py <scratch>. Reads data only.
The missing power itself is unknown, so the median of the other sampled systems at the same minute (each divided by its own 99th percentile) stands in for it. 35 systems. Long = part of an outage above 60 daylight minutes."""
import sys,site,warnings; sys.path.append(site.getusersitepackages()); warnings.filterwarnings('ignore')
import numpy as np,pandas as pd,pyarrow.parquet as pq
S=sys.argv[1]+'/data/'; z=np.load(S+'utr/sun.npy',mmap_mode='r')[0]; k=np.flatnonzero(z<80); sun=90-np.asarray(z[k])
ids=sorted(pd.read_csv('dataset_preparation/exclusions_and_splits/utr_eligible_days.csv',usecols=['entity']).entity.unique())[::5]; T=pq.ParquetFile(S+'utr/raw.parquet').read(ids)
X=np.array([T[c].to_numpy().astype(np.float32)[k] for c in ids]); X/=np.nanpercentile(X,99,axis=1)[:,None]; B=np.digitize(sun,[20,30,40,50]); R=[]
sub=np.arange(len(k))%5==0; med=np.full(len(k),np.nan,np.float32); med[sub]=np.nanmedian(X[:,sub],axis=0); cnt=np.isfinite(X[:,sub]).sum(0); q=sub.copy(); q[sub]=cnt>=8
third=np.full(len(k),-1)
for b in range(5):
    i=np.flatnonzero(q&(B==b)); third[i]=np.digitize(med[i],np.quantile(med[i],[1/3,2/3]))
for c,x in zip(ids,X):
    m=np.isnan(x); f=np.flatnonzero(~m); u=q.copy(); u[:f[0]]=False; u[f[-1]+1:]=False
    e=np.flatnonzero(np.diff(np.r_[0,m.astype(np.int8),0])); L=np.zeros(len(m),bool)
    for a,b in zip(e[::2],e[1::2]):
        if b-a>60: L[a:b]=True
    for n,g in(('all',m),('short',m&~L),('long',L)):
        for b in range(5):
            for t in range(3):
                w=u&(B==b)&(third==t)
                if w.sum()>200: R.append((c,n,'10-20 20-30 30-40 40-50 >50'.split()[b],['low','middle','high'][t],g[w].mean()))
o=pd.DataFrame(R,columns='system gaps sun_height power_of_others missing_share'.split()); o.to_csv('dataset_preparation/test_results/utr_missing_by_sun_and_power.csv',index=False)
for n in('all','short','long'): print(n); print((100*o[o.gaps==n].groupby(['sun_height','power_of_others']).missing_share.median().unstack()[['low','middle','high']]).round(1).to_string())
p=o[o.gaps=='all'].pivot_table(index=['system','sun_height'],columns='power_of_others',values='missing_share'); r=(p.low-p.high).groupby('system').mean(); print('systems with more gaps at low power, same sun height:',(r>0).sum(),'of',len(r))
s=o[o.gaps=='all'].groupby(['system','sun_height']).missing_share.mean().unstack(); print('systems with more gaps at 10-20 than above 50 deg:',(s['10-20']>s['>50']).sum(),'of',len(s))
