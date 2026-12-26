"""Intel Lab: raw-clean matching, what cleaning removed, epoch schedule (expected sampling), gaps, resolution, light saturation, time zone, neighbour agreement."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd, glob
B='phase1_datasets/intel/data/'; pd.set_option('display.width',240,'display.max_columns',40); N=[1,4,6,19,22,23,29,33,34,45]; rows=[]; A=[]
for n in N:
    r=pd.read_csv(B+f'raw/Node{n:02d}.txt',sep=r'\s+',header=None,names='d t epoch mote T RH L V'.split(),on_bad_lines='skip'); r['ts']=pd.to_datetime(r.d+' '+r.t,format='mixed',errors='coerce'); r['s']=r.ts.dt.floor('s'); 
    c=pd.read_csv(B+f'not-interpolated/clean/Node{n:02d}_clean.txt',quotechar="'",skipinitialspace=True); c.columns=[x.strip() for x in c.columns]; c['s']=pd.to_datetime(c.timestamp)
    i=pd.read_csv(B+f'interpolated/clean/Node{n:02d}_interpolated.txt',quotechar="'",skipinitialspace=True); i['s']=pd.to_datetime(i.timestamp)
    lo,hi=c.s.min(),c.s.max(); w=r[(r.s>=lo)&(r.s<=hi)].copy(); u=w[~w.s.duplicated(keep=False)]; cu=c[~c.s.duplicated(keep=False)]
    m=cu.merge(u,on='s',how='left',suffixes=('','_r')); ex=((m.temperature-m['T']).abs()<5e-5)&((m.light-m.L).abs()<5e-3)
    rem=w[~w.s.isin(c.s)]
    e=u.dropna(subset=['epoch']).sort_values('s'); f=(e.epoch>0)&(e.epoch<65536); e=e[f]; x=(e.ts-e.ts.iloc[0]).dt.total_seconds().values; k=e.epoch.values.astype(float)
    # robust linear fit time = a + P*epoch
    P,a=np.polyfit(k,x,1); 
    for _ in range(6): rs=x-(a+P*k); g=np.abs(rs-np.median(rs))<np.maximum(5*1.4826*np.median(np.abs(rs-np.median(rs))),1); P,a=np.polyfit(k[g],x[g],1)
    rs=x-(a+P*k); de=np.diff(k); q=u.merge(cu[['s']],on='s').sort_values('ts'); gap=q.ts.diff().dt.total_seconds().dropna()
    exp=int(k.max()-k.min()+1)
    rows.append(dict(node=n,clean=len(c),dup_extra=int(c.s.duplicated().sum()),matched=int(ex.sum()),raw_in_week=len(w),removed=len(rem),rem_nanT=int(rem['T'].isna().sum()),rem_T_med=rem['T'].median(),interp=len(i),period=round(P,4),resid_med_s=round(np.median(np.abs(rs)),2),resid_p99=round(np.quantile(np.abs(rs),.99),1),resid_max=round(np.abs(rs).max(),1),expected=exp,recv_pct=round(100*len(np.unique(k))/exp,1),gap_med=round(gap.median(),2),gap_iqr=round(gap.quantile(.75)-gap.quantile(.25),2),gap_p95=round(gap.quantile(.95),1),gap_max_h=round(gap.max()/3600,2),V0=round(w.V.iloc[:200].median(),2),V1=round(w.V.iloc[-200:].median(),2),Lmax=c.light.max(),nL=c.light.nunique(),nT=c.temperature.nunique(),eqT=round((c.temperature.diff()==0).mean(),3),eqL=round((c.light.diff()==0).mean(),3)))
    m['node']=n; m['ok']=ex; A.append(m[['node','s','ts','epoch','temperature','light','RH','V','ok']])
R=pd.DataFrame(rows); print(R.to_string()); print(R[['clean','matched','removed','raw_in_week']].sum().to_dict()); R.to_csv('dataset_preparation/test_results/int_audit.csv',index=False)
A=pd.concat(A); A.to_parquet(sys.argv[1]+'/intel.parquet'); A=A[A.ok]
print('light levels: smallest unique',np.sort(A.light.unique())[:12],' largest',np.sort(A.light.unique())[-6:],'count at max',(A.light==A.light.max()).sum())
print('temp step',np.unique(np.round(np.diff(np.sort(A.temperature.unique())),4))[:5])
P=A.pivot_table(index=A.s.dt.floor('10min'),columns='node',values='temperature',aggfunc='median'); print('10-min T correlation'); print(P.corr().round(2).to_string()); 
d=P.sub(P.median(axis=1),axis=0); dd=d.groupby(d.index.date).median(); print('daily median offset to 10-mote median (K)'); print(dd.round(2).to_string())
H=A.groupby(['node',A.s.dt.hour]).light.median().unstack(0); print('median light by hour of recorded clock'); print(H.round(0).to_string())
