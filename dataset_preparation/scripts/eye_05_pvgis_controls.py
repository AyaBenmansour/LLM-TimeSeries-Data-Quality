"""PVGIS-SARAH3 satellite GHI as second reference; positive controls for the twilight clock test and the DWD temperature test."""
import sys,site,json; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd
from scipy.stats import theilslopes
S=sys.argv[1]; d=pd.read_pickle(S+'/data/eye.pkl')
try:
    h=pd.DataFrame(json.load(open(S+'/ref/pvgis_ol.json'))['outputs']['hourly']); h['t']=pd.to_datetime(h.time,format='%Y%m%d:%H%M'); print('pvgis rows',len(h),h.t.min(),h.t.max(),list(h.columns)); G=(h['Gb(i)']+h['Gd(i)']+h['Gr(i)']).groupby(h.t.dt.date).sum(); g=d.GHI.where(d.GHI_flag==0); q=g.groupby(g.index.date).agg(['sum','count']); q=q[q['count']>=1435]['sum']/60; j=pd.concat([q.rename('a'),G.rename('b')],axis=1,join='inner').dropna(); j=j[j.b>1000]; r=np.log(j.a/j.b); i=pd.to_datetime(r.index); s=theilslopes(100*r.values,(i-i[0]).days/365.25); print('Eye GHI/PVGIS daily ratio median %.3f n=%d; trend %%/yr %.1f [%.1f,%.1f]'%(np.exp(r.median()),len(r),s[0],s[2],s[3])); print(np.exp(r.groupby(i.to_period('M')).median()).round(3).to_dict())
except Exception as e: print('PVGIS unusable:',repr(e)[:150])
# positive controls: twilight method on shifted stamps
def tw(x,thr=2):
    o=[]
    for day,g in d.groupby(d.index.date):
        y0=x.loc[g.index].values; z=g.SZA.values; am=g.SAZ.values<180; e=[]
        for m,up in((am,1),(~am,0)):
            q=(z>80)&(z<98)&m; y=y0[q]; zz=z[q]
            if len(y)<50 or np.isnan(y).any(): break
            k=np.flatnonzero((y[:-1]<thr)&(y[1:]>=thr) if up else (y[:-1]>=thr)&(y[1:]<thr))
            if len(k)!=1: break
            k=k[0]; e.append(zz[k]+(thr-y[k])/(y[k+1]-y[k])*(zz[k+1]-zz[k])); r_=abs(np.gradient(zz)[k])
        if len(e)==2: o.append((pd.Timestamp(day),(e[1]-e[0])/(2*r_)))
    return pd.Series(dict(o))
g=d.GHI.where(d.GHI_flag==0); b=tw(g)
for k in(0,2,5,10): c=tw(g.shift(k)); print(f'control: clock shifted by {k} min -> estimate {c.median():.2f} min (n={len(c)})')
n=np.arange(len(g)); idx=np.clip((n-(n*20/len(n))).round().astype(int),0,None); c=tw(pd.Series(g.values[idx],index=g.index)); s=theilslopes(c.values,(c.index-c.index[0]).days/365.25); print('control: progressive offset 20 min/yr -> slope %.1f [%.1f,%.1f]'%(s[0],s[2],s[3]))
