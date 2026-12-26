import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd
X=pd.read_parquet(sys.argv[1]); g=X[X.phase=='Startup']; f=g.groupby('run').head(5).groupby('run')[list(X.columns[1:19])].median(); print('placeholder starts (all =1.0):',int((f[['T703','T705','PY23']]==1).all(axis=1).sum())); f=f[f.PY23>10]
A=['T711','T712','T705','T703','T709']; c=f[(f[['T711','T712','T705']].max(axis=1)-f[['T711','T712','T705']].min(axis=1)<2)&(f.T711<30)]; print('cold starts',len(c),'of',len(f))
for a,b in(('T711','T712'),('T711','T705'),('T712','T705'),('T703','T711'),('T702','T704'),('T704','T706')): d=c[a]-c[b]; print(f'{a}-{b}: median {d.median():+.2f} K, robust sd {1.4826*(d-d.median()).abs().median():.2f} K, 5-95% [{d.quantile(.05):+.2f},{d.quantile(.95):+.2f}]')
for z in('FT703','FT704','PDI701'): print(z,'at cold start: median %.3f, 5-95%% [%.3f,%.3f], negatives %d'%(c[z].median(),c[z].quantile(.05),c[z].quantile(.95),(f[z]<0).sum()))
O=X[(X.phase=='Operation')&X.normal]; q=O.groupby('run').agg(FT3=('FT703','mean'),FT4=('FT704','mean'),PY=('PY23','median'),PYsd=('PY23','std')); print('reflux ratio FT704/FT703 per run:',(q.FT4/q.FT3).describe().round(2).to_dict()); print('negative FT cells',int((O[['FT703','FT704']]<0).sum().sum()),'exact zero share',(O[['FT703','FT704']]==0).mean().round(3).to_dict())
fl=O.flag.values; e=np.flatnonzero(np.diff(np.r_[0,(fl==1).astype(int),0])); L=e[1::2]-e[::2]; print('flagged run lengths: 1s %d, 2s %d, 3-5s %d, >5s %d, max %d'%((L==1).sum(),(L==2).sum(),((L>2)&(L<6)).sum(),(L>5).sum(),L.max()))
for r,gg in O.groupby('run'):
    pass
u=O[O.LS701==0]; print('LS701=0 seconds in normal operation',len(u),'episodes median length',u.groupby('run').size().median(), 'runs',u.run.nunique())
