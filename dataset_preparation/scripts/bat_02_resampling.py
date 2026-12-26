import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd
X=pd.read_parquet(sys.argv[1]); S=list(X.columns[1:19]); C=[c for c in S if not c.startswith('LS')]
r=X[(X.phase=='Operation')&X.normal]
one=r[r.run==r.run.unique()[5]].iloc[1000:1016]; print(one.run.iloc[0]); print(one[['Time','flag','T701','T702','T703','T709','T705','FT703','FT704','PDI701','PY23','FYI702','A_TV1']].to_string())
one=r[r.run==r.run.unique()[30]].iloc[3000:3012]; print(one.run.iloc[0]); print(one[['Time','flag','T701','T702','T703','T709','T705','FT703','FT704','PDI701','PY23','FYI702','A_TV1']].to_string())
rows=[]
for run,g in r.groupby('run',sort=False):
    v=g[C].values; d2=np.abs(v[2:]-2*v[1:-1]+v[:-2]); tol=1e-6*np.maximum(1,np.abs(v[1:-1])); col=(d2<=tol)
    moved=(np.abs(v[2:]-v[:-2])>tol)           # collinear AND actually changing: true interpolation signature
    f=g.flag.values[1:-1]; ncol=(col&moved).sum(1); nm=moved.sum(1); allc=(col.all(1))&(nm>=3)
    ongrid1=np.mean([(np.abs(v[:,i]*100-np.round(v[:,i]*100))<1e-4).mean() for i in range(1,10)])
    ident=(np.abs(np.diff(v,axis=0))<1e-12).all(1).mean()
    rows.append(dict(run=run,n=len(g),flag1=int(g.flag.sum()),allcol_f1=allc[f==1].sum(),allcol_f0=allc[f==0].sum(),share_f0=round(allc[f==0].mean(),4),ongrid2dp=round(ongrid1,3),identical_rows=round(ident,4)))
R=pd.DataFrame(rows); pd.set_option('display.width',250); print(R.to_string()); print(R[['n','flag1','allcol_f1','allcol_f0']].sum()); R.to_csv('dataset_preparation/test_results/bat_collinearity.csv',index=False)
