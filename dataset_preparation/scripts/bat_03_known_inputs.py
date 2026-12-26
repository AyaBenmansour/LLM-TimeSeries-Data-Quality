"""Known-input checks: cold isothermal column + zero flow at start of Startup; binary switches; oddities in two runs."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd
X=pd.read_parquet(sys.argv[1]); pd.set_option('display.width',260); pd.set_option('display.max_columns',40)
Tc=['T703','T709','T711','T712','T705','T702','T704','T706','T708','T701']; Z=['FT703','FT704','PDI701','PDI702','PY23','FYI702']
key=X.run.str.split('/',n=1).str[1]; X['exp']=key
o=[]
for e,g in X[X.phase=='Startup'].groupby('exp',sort=False):
    h=g[(g[['A_H701','A_H702','A_H704','A_H706','A_H708']].abs().sum(axis=1)<1e-9)]
    # leading contiguous unheated block
    n0=int((np.r_[g[['A_H701','A_H702','A_H704','A_H706','A_H708']].abs().sum(axis=1).values>1e-9,True]).argmax())
    b=g.iloc[:max(min(n0,300),1)]; m=b[Tc+Z].median(); s=b['T703'].max()-b['T703'].min()
    o.append(dict(exp=e,normal=g.normal.iloc[0],n_unheated=n0,**m.round(3).to_dict(),drift703=round(s,2)))
O=pd.DataFrame(o); O.to_csv('dataset_preparation/test_results/bat_startup_known_inputs.csv',index=False)
fl=['T703','T709','T711','T712','T705']; O['ref']=O[fl].median(axis=1); O['spread']=O[fl].max(axis=1)-O[fl].min(axis=1)
print('startup runs',len(O),' with >=30 s unheated',(O.n_unheated>=30).sum()); C=O[(O.n_unheated>=30)&(O.spread<1.5)&(O.ref<30)]
print('cold & near-isothermal (spread of 5 fluid Pt100 <1.5K, <30C):',len(C)); 
for c in Tc: d=C[c]-C.ref; print(f'  {c}: offset vs median of fluid Pt100: median {d.median():+.2f} K, MAD-sd {1.4826*(d-d.median()).abs().median():.2f}, range [{d.min():+.2f},{d.max():+.2f}]')
U=O[O.n_unheated>=30]
for c in Z: print(f'  {c} before heating: median {U[c].median():.3f}, 5-95% [{U[c].quantile(.05):.3f},{U[c].quantile(.95):.3f}]')
P=X[(X.phase=='Startup')&(X.A_P702.fillna(1)==0)]; print('FT703 when distillate pump P702 command=0 (startup):',P.FT703.describe(percentiles=[.05,.5,.95]).round(4).to_dict())
P=X[(X.phase=='Startup')&(X.A_P701.fillna(1)==0)]; print('FT704 when reflux pump P701 command=0 (startup):',P.FT704.describe(percentiles=[.05,.5,.95]).round(4).to_dict())
for c in ('LS701','LS702'):
    t=X.groupby(['phase','normal','run'])[c].agg(lambda s:int((s.diff().abs()>0).sum())); v=X.groupby(['phase','normal'])[c].agg(['min','max','mean']); print(c,'runs with >=1 transition',(t>0).groupby(level=[0,1]).sum().to_dict(),'total transitions',t.groupby(level=[0,1]).sum().to_dict()); print(v)
    nonbin=X[~X[c].isin([0,1])&X[c].notna()]; print('  non-binary values',len(nonbin),'of which flagged interpolated',int((nonbin.flag==1).sum()))
N=[c for c in X.columns[1:19] if X[c].isna().any()]; print('NaN cells',X[N].isna().sum().to_dict(), X[X[N].isna().any(axis=1)].run.unique())
b=X[X.run.str.contains('propan-2-ol/operating_point_002/train_normal_experiment_001')&(X.phase=='Operation')]; print(b[['Time','flag','T701','T703','FT703','PY23','FYI702']].iloc[:9])
b=X[X.run.str.contains('water/operating_point_035/train_normal_experiment_001')&(X.phase=='Operation')]; i=np.flatnonzero(b.flag.values==1)[:4]; print(b[['Time','flag','T701','T703','FT703','PY23','FYI702']].iloc[sorted({k+j for k in i for j in(-1,0,1)})])
