"""Re-check on the files the main claims of the screening notes. usage: verify_01_screening_claims.py <scratch>"""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd,h5py
S=sys.argv[1]
def runs(c): e=np.flatnonzero(np.diff(np.r_[0,np.asarray(c).astype(int),0])); return e[::2],e[1::2]-e[::2]
d=pd.read_parquet(S+'/data/batch.parquet'); O=d[(d.phase=='Operation')&d.normal]
print('BATCH longest constant run in normal Operation, interpolated seconds INCLUDED'); R=[]
for r,g in O.groupby('run'):
    for c in('T703','T705','T709','T711','T712','T706','PY23'):
        x=g[c].values; s,L=runs(np.r_[False,np.diff(x)==0]); i=np.argmax(L) if len(L) else 0; R.append((r[-75:-4],c,int(L[i]+1) if len(L) else 1, float(x[s[i]]) if len(L) else np.nan, float(np.min(np.diff(np.unique(np.round(x,4)))) if len(np.unique(x))>1 else 0)))
R=pd.DataFrame(R,columns='run ch longest value minstep'.split()); print(R.sort_values('longest',ascending=False).head(10).to_string())
T=[c for c in d.columns if c.startswith('T7')]
n=d[d.normal]; k=n[(n[T]==1).all(axis=1)]; print('rows with all temperatures = 1.0 in normal files:',k[['run','Time','phase']].to_string())
q=d[d.run.str.contains('butan-1-ol\\+propan-2-ol\\+water/operating_point_004')&d.normal&(d.phase=='Startup')]
for r,g in q.groupby('run'):
    s,L=runs(np.r_[False,(np.diff(g[T].values,axis=0)==0).all(axis=1)]); i=np.argmax(L); print('all temperatures frozen:',r[-40:],'samples',L[i]+1,'from',g.Time.iloc[s[i]-1],'flagged rows inside',int(g.flag.iloc[s[i]:s[i]+L[i]].sum()))
u=d[d.normal]; print('duplicate times by phase:',u.groupby('phase').apply(lambda z:int(z.duplicated(['run','Time']).sum())).to_dict(),'(normal);',d.groupby('phase').apply(lambda z:int(z.duplicated(['run','Time']).sum())).to_dict(),'(all)')
print('\nEYE2SKY')
def load(st): 
    f=h5py.File(f'{S}/eye2sky_dl/{st}/data/{st.upper()}.flagged.nc','r'); return f,pd.to_datetime(f['time'][:],unit='s')
for st in('oluol','olwin'):
    f,t=load(st); 
    for v in('T','RH'):
        x=np.where(f[v][:]==-999,np.nan,f[v][:]); fl=f[v+'.flag'][:]; b=len(x)//120; X=x[:b*120].reshape(b,120); F=fl[:b*120].reshape(b,120); c=(X==X[:,:1]).all(1); print(st,v,'constant 2 h blocks',int(c.sum()),'of these with a flag',int((c&(F!=0).any(1)).sum()),'| at 100 %:',int((c&(X[:,0]>=99.95)).sum()),'| longest run',max(runs(np.r_[False,np.diff(x)==0])[1])+1,'| longest unflagged',max(runs(np.r_[False,(np.diff(x)==0)&(fl[1:]==0)&(fl[:-1]==0)])[1])+1,'max',np.nanmax(x))
u=pd.read_pickle(S+'/data/eye.pkl'); print('cleaned file still holds flagged values:',{v:int((np.isfinite(u[v+'_f'])&(u[v+'_flag']!=0)).sum()) for v in('GHI','DNI','DHI','GTI_30_180','T','RH')})
f,t=load('olwin'); print({k:(v.decode() if isinstance(v,bytes) else str(v))[:120] for k,v in f['T'].attrs.items() if k.lower() in('sensor','instrument','long_name','comment','height','units','type')}, list(f['T'].attrs)[:20])
