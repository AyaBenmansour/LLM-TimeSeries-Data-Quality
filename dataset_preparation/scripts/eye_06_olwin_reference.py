"""Independent same-roof check: OLUOL (photodiode RSI) against OLWIN (tracker + thermopiles, same Zenodo record 12804613)."""
import sys,site; sys.path.append(site.getusersitepackages())
import h5py,numpy as np,pandas as pd
S=sys.argv[1]; B=S+'/eye2sky_dl/'
def load(st):
    f=h5py.File(f'{B}{st}/data/{st.upper()}.flagged.nc','r'); d={k:np.where(f[k][:]==-999,np.nan,f[k][:]) for k in f if f[k].shape==(525600,) and k!='time'}
    return pd.DataFrame(d,index=pd.to_datetime(f['time'][:],unit='s'))
u,w=load('oluol'),load('olwin'); out=[]
def ts(y,t):
    from scipy.stats import theilslopes; q=theilslopes(y,t); return q[0],q[2],q[3]
for v,mn in(('GHI',200),('DNI',200),('DHI',50)):
    ok=(u[v+'.flag']==0)&(w[v+'.flag']==0)&(u.SZA<70)&(w[v]>mn); a=u[v][ok].resample('D').sum(); b=w[v][ok].resample('D').sum(); n=ok[ok].resample('D').count(); r=(a/b)[n>=120]; m=r.groupby(r.index.to_period('M')).median(); s=ts(100*r.values/r.median(),(r.index-r.index[0]).days/365.25)
    print(v,'days',len(r),'median ratio %.4f'%r.median(),'monthly',m.round(3).tolist(),'slope %%/yr %.2f [%.2f,%.2f]'%s)
    for d0 in('2022-05-10','2022-08-15','2022-11-01','2023-02-01','2023-02-27'):
        p,q=r[:d0].iloc[:-1].tail(20),r[d0:].iloc[1:21]; 
        if len(p)>8 and len(q)>8:
            bs=[np.median(np.random.default_rng(i).choice(q,len(q)))-np.median(np.random.default_rng(i+999).choice(p,len(p))) for i in range(500)]; print('   step at',d0,'%.2f %% [%.2f,%.2f]'%tuple(100*np.array([q.median()-p.median(),*np.percentile(bs,[2.5,97.5])])))
    out+= [dict(channel=v,month=str(k),value=x) for k,x in m.items()]
for v in('T','RH'):
    ok=(u[v+'.flag']==0)&(w[v+'.flag']==0); d=(u[v]-w[v])[ok]; m=d.groupby(d.index.to_period('M')).median(); dd=d.resample('D').median().dropna(); s=ts(dd.values,(dd.index-dd.index[0]).days/365.25); print(v,'diff median %.2f p2.5 %.2f p97.5 %.2f'%tuple(d.quantile([.5,.025,.975])),'monthly',m.round(2).tolist(),'slope/yr %.2f [%.2f,%.2f]'%s); out+=[dict(channel=v,month=str(k),value=x) for k,x in m.items()]
c=u.RH>=99.95; print('RH=100 minutes',int(c.sum()),'longest',int(c.groupby((c!=c.shift()).cumsum()).sum().max()),'flagged',int((u['RH.flag'][c]!=0).sum()),'OLWIN RH then',w.RH[c].quantile([.05,.5,.95]).round(1).tolist(),'T<-4 & RH=100:',int((c&(u['T']<-4)).sum()),'OLWIN max',np.nanmax(w.RH))
g=np.nan_to_num(u.GHI.where(u['GHI.flag']==0)); 
def lag(shift=0):
    L=[]
    for d,i in u.groupby(u.index.date).groups.items():
        a,b=u.GHI[i],w.GHI[i]; k=(u.SZA[i]<80)&(u['GHI.flag'][i]==0)&(w['GHI.flag'][i]==0)
        if k.sum()<300: continue
        a=a[k].values;b=b[k].values; b=b[::1]; 
        if shift: a=np.roll(a,shift)
        x=np.diff(a);y=np.diff(b); cc=[np.corrcoef(x[10:-10],np.roll(y,j)[10:-10])[0,1] for j in range(-8,9)]; j=int(np.argmax(cc)); 
        if cc[j]<.6 or j in(0,16): continue
        p=.5*(cc[j-1]-cc[j+1])/(cc[j-1]-2*cc[j]+cc[j+1]); L.append(j-8+p)
    return np.array(L)
for sh in(0,1,5): l=lag(sh); print(f'clock lag GHI, injected shift {sh}: n={len(l)} median {np.median(l):.3f} min max|dev| {np.abs(l-np.median(l)).max():.3f}')
for v in('T','RH'):
    x,y=u[v].diff(),w[v].diff(); cc={j:round(x.corr(y.shift(j)),3) for j in(-2,-1,0,1,2)}; print(v,'lag corr',cc)
pd.DataFrame(out).to_csv('dataset_preparation/test_results/eye_olwin_monthly.csv',index=False)
