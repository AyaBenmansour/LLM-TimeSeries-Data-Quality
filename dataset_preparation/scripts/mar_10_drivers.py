"""Which recorded variable can serve as the cause of MAR gaps? usage: mar_10_drivers.py <scratch>
Windows of 300 samples of untouched data. r_abs = median |correlation| between driver and target inside a window (high = MAR would look like MNAR, because the driver copies the target).
usable = share of windows where the driver takes at least 5 different values and |correlation| < 0.5."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd,warnings; warnings.filterwarnings('ignore'); S=sys.argv[1]; R=[]
def go(ds,t,d,parts,W=300):
    r=[];u=[];lv=[]
    for x,z in parts:
        for i in range(0,len(x)-W+1,W):
            a,b=x[i:i+W],z[i:i+W]; k=np.isfinite(a)&np.isfinite(b)
            if k.sum()<.8*W or a[k].std()==0: continue
            n=len(np.unique(np.round(b[k],4))); c=abs(np.corrcoef(a[k],b[k])[0,1]) if b[k].std()>0 else np.nan; lv.append(n); r.append(c); u.append(n>=5 and c<.5)
    if len(u)>=8: R.append(dict(dataset=ds,target=t,driver=d,windows=len(u),median_levels=int(np.median(lv)),r_abs=round(float(np.nanmedian(r)),2),usable=round(float(np.mean(u)),2)))
d=pd.read_parquet(S+'/data/intel.parquet'); d=d[(d.s>='2004-03-03')&d.temperature.notna()]
for v in('V','RH','light'): go('intel','temperature',v,[(g.sort_values('s').temperature.values,g.sort_values('s')[v].values) for n,g in d[d.node.isin([22,23,45])].groupby('node')])
for n,g in d[d.node.isin([22,23,45])].groupby('node'): print('intel mote',n,'voltage min/median/max',g.V.min().round(3),g.V.median().round(3),g.V.max().round(3))
d=pd.read_parquet(S+'/data/ssc.parquet'); d=d[d.ok]
for v in('RH','ws','wd','sol','Ts'): go('sensorscope','temperature',v,[(g.sort_values('civ').temperature.values,g.sort_values('civ')[v].values) for n,g in d[d.node.isin([2,7,17,29])].groupby('node')])
e=pd.read_pickle(S+'/data/eye.pkl'); print('eye columns',[c for c in e.columns if '_' not in c])
c=lambda v:np.where(e[v+'_flag']==0,e[v],np.nan)
for t,v in(('T','RH'),('T','GHI'),('GHI','T'),('GHI','RH')): go('eye2sky',t,v,[(np.where(e.SZA<80,c(t),np.nan) if 'GHI' in(t,v) else c(t),c(v))])
b=pd.read_parquet(S+'/data/batch.parquet'); b=b[(b.phase=='Operation')&b.normal&~b.run.str.contains('binary')&(b.flag==0)]; G=[g for _,g in b.groupby('run')]
for t in('T703','T704','T709'):
    for v in('PY23','PDI702','FT703','FT704','A_H701','A_P701','FYI702'): go('batch',t,v,[(g[t].values,g[v].values) for g in G])
R=pd.DataFrame(R); R.to_csv('dataset_preparation/test_results/mar_drivers.csv',index=False); print(R.to_string())
