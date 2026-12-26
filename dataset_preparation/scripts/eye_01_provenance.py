"""Eye2Sky OLUOL: provenance. Verifies the prior counts and establishes what every flag bit did between flagged and cleaned."""
import sys,site; sys.path.append(site.getusersitepackages())
import h5py, numpy as np, pandas as pd
D,OUT=sys.argv[1:3]
c=h5py.File(D+'/OLUOL.cleaned.nc'); f=h5py.File(D+'/OLUOL.flagged.nc')
V=['GHI','DNI','DHI','GTI_30_180','T','RH']; g=lambda h,k:np.where(h[k][:]==-999,np.nan,h[k][:])
t=pd.to_datetime(c['time'][:],unit='s'); assert (c['time'][:]==f['time'][:]).all()
print('span',t[0],t[-1],len(t),'steps!=60s',int((np.diff(c['time'][:])!=60).sum()))
df=pd.DataFrame(index=t)
for v in V: df[v]=g(c,v); df[v+'_f']=g(f,v); df[v+'_flag']=f[v+'.flag'][:]; df[v+'_test']=f[v+'.test'][:]
for v in ['SZA','SAZ','cGHI','cDNI','cDHI','turbidity']: df[v]=g(c,v)
df.to_pickle(OUT)
bits={1:'missing',2:'max_grad',4:'min_grad',8:'track',16:'redund',32:'obs!=calc',64:'dhi>ghi',128:'ERL',256:'PPL',512:'pu_check',1024:'cleaning',2048:'manual',4096:'shading'}
rows=[]
for v in V:
    a,b,fl=df[v],df[v+'_f'],df[v+'_flag'].values
    print(v,'finite cleaned',a.notna().sum(),'finite flagged',b.notna().sum(),'uniq test',np.unique(df[v+'_test'])[:12])
    for bit,n in bits.items():
        m=(fl&bit)>0
        if m.any(): rows.append((v,n,int(m.sum()),int((m&a.isna()).sum()),int((m&a.notna()&b.notna()&(a==b)).sum()),int((m&a.notna()&b.notna()&(a!=b)).sum()),int((m&a.notna()&b.isna()).sum()),int((m&a.isna()&b.notna()).sum()),str(t[m].min()),str(t[m].max())))
    m=fl==0; rows.append((v,'ZERO',int(m.sum()),int((m&a.isna()).sum()),int((m&(a==b)).sum()),int((m&a.notna()&b.notna()&(a!=b)).sum()),int((m&a.notna()&b.isna()).sum()),int((m&a.isna()&b.notna()).sum()),'',''))
r=pd.DataFrame(rows,columns='ch bit n cleaned_nan equal changed filled deleted first last'.split()); pd.set_option('display.width',250); print(r.to_string())
r.to_csv('dataset_preparation/test_results/eye_flag_effects.csv',index=False)
ok=np.logical_and.reduce([(df[v+'_flag']==0)&df[v].notna()&(df[v]==df[v+'_f']) for v in V]); print('strict all6',ok.sum(),'daylight',(ok&(df.SZA<90)).sum())
# resolution
for v in V:
    x=df[v].dropna(); d=np.unique(np.round(np.abs(np.diff(np.unique(x))),6)); print(v,'n unique',x.nunique(),'smallest steps',d[:4],'min/max',x.min(),x.max(),'share equal to prev %.3f'%(x.diff()==0).mean())
