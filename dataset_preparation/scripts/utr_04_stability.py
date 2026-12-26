import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd
from scipy.stats import theilslopes
D,K=sys.argv[1:3]; X=pd.read_parquet(D+'/daily.parquet'); X=X[X.kwh_kw>.3]; pd.set_option('display.width',220)
W=X.pivot(index='day',columns='ID',values='mid'); W=W.sub(W.median(axis=1),axis=0); M=W.resample('MS').median().where(W.resample('MS').count()>=8)
# remove per-system seasonal shape (orientation): same calendar month mean across years
A=M-M.groupby(M.index.month).transform('median'); a=A.stack(); print('clock residual vs own calendar-month median, minutes: MAD-sd %.2f, 99%% |.|=%.1f, max %.1f; n=%d'%(1.4826*a.abs().median(),a.abs().quantile(.99),a.abs().max(),len(a)))
big=a[a.abs()>15].reset_index(); big.columns=['month','ID','min']; print('system-months with >15 min shift:',len(big),'systems',big.ID.nunique()); print(big.sort_values(['ID','month']).head(40).to_string())
sl=[]
for c in A: 
    s=A[c].dropna()
    if len(s)>=18: q=theilslopes(s.values,(s.index-s.index[0]).days/365.25); sl.append((c,q[0],q[2],q[3]))
sl=pd.DataFrame(sl,columns='ID clock_min_per_yr lo hi'.split()); print('clock slope min/yr quantiles',sl.clock_min_per_yr.quantile([.01,.05,.5,.95,.99]).round(2).to_dict(),'n',len(sl))
E_=X.pivot(index='day',columns='ID',values='kwh_kw'); med=E_.median(axis=1); g=E_[(med>2)].div(med[med>2],axis=0); G=np.log(g.resample('MS').median().where(g.resample('MS').count()>=6)); G=G-G.groupby(G.index.month).transform('median')
gs=[]
for c in G:
    s=G[c].dropna()
    if len(s)>=18:
        q=theilslopes(100*s.values,(s.index-s.index[0]).days/365.25); r=s.rolling(3).median(); gs.append((c,q[0],q[2],q[3],100*s.std(),100*(s.max()-s.min())))
gs=pd.DataFrame(gs,columns='ID gain_pct_per_yr lo hi monthly_sd range'.split()); print('relative gain slope %/yr quantiles',gs.gain_pct_per_yr.quantile([.05,.25,.5,.75,.95]).round(2).to_dict(),'n',len(gs)); print('monthly residual sd % quantiles',gs.monthly_sd.quantile([.05,.5,.95]).round(2).to_dict())
st=gs[(gs.gain_pct_per_yr.abs()<1)&(gs.monthly_sd<3)]; print('systems stable <1%/yr and <3% monthly sd relative to network:',len(st)); 
O=gs.merge(sl,on='ID',how='outer',suffixes=('_gain','_clock')); O.to_csv('dataset_preparation/test_results/utr_stability_by_system.csv',index=False); big.to_csv('dataset_preparation/test_results/utr_clock_jumps.csv',index=False)
k=pd.read_csv(K,comment='#',header=None,names='stn d h Q T SQ'.split(),skipinitialspace=True); k=k.apply(pd.to_numeric,errors='coerce'); k['day']=pd.to_datetime(k.d.astype('Int64').astype(str),errors='coerce'); q=k.groupby('day').Q.sum()*1e4/3.6e6
j=pd.concat([med.rename('pv'),q.rename('ghi')],axis=1).dropna(); y=(j.pv/j.ghi)[(j.ghi>2)]; yy=y.groupby([y.index.month,y.index.year]).median().unstack(); print('network PV / KNMI GHI ratio by month(rows) & year'); print(yy.round(3)); print('yearly mean Apr-Sep',yy.loc[4:9].mean().round(4).to_dict()); print('daily corr',j.corr().iloc[0,1].round(4))
