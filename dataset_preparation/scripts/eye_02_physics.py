"""Eye2Sky: closure independence, night zero, clock (solar symmetry vs clear-sky model), tilted/horizontal gain stability, maintenance steps."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd
d=pd.read_pickle(sys.argv[1]); V=['GHI','DNI','DHI','GTI_30_180','T','RH']
for v in V: d.loc[d[v+'_flag']!=0,v]=np.nan
mu=np.cos(np.radians(d.SZA))
r=(d.GHI-(d.DHI+d.DNI*mu)); day=(d.SZA<85)&r.notna()
print('closure residual W/m2 SZA<85 quantiles',r[day].quantile([.001,.01,.05,.5,.95,.99,.999]).round(3).to_dict(),'n',day.sum())
print(' share |res|<=0.2:',(r[day].abs()<=0.2).mean(),' <=1:',(r[day].abs()<=1).mean())
print(' by hour-type: high DNI std',r[day&(d.DNI>400)].std(),' low DNI',r[day&(d.DNI<5)].std())
n=d.SZA>100
for v in V[:4]: print('night',v,'share exactly 0: %.4f'%(d[v][n].dropna()==0).mean(),'mean',round(d[v][n].mean(),4),'max',d[v][n].max())
# --- SZA convention: recompute solar position (NOAA/Spencer-Michalsky simplified) at t-30s and t
def sza(ts,lat=53.15348,lon=8.16192):
    jd=ts.asi8/ (1e9 if ts.unit=='ns' else {'s':1,'ms':1e3,'us':1e6}[ts.unit])/86400+2440587.5; n=jd-2451545.0
    L=np.radians((280.460+0.9856474*n)%360); g=np.radians((357.528+0.9856003*n)%360)
    lam=L+np.radians(1.915*np.sin(g)+0.020*np.sin(2*g)); e=np.radians(23.439-4e-7*n)
    dec=np.arcsin(np.sin(e)*np.sin(lam)); ra=np.arctan2(np.cos(e)*np.sin(lam),np.cos(lam))
    gmst=(6.697375+0.0657098242*n+((jd+0.5)%1)*24)%24; ha=np.radians(gmst*15+lon)-ra
    return np.degrees(np.arccos(np.sin(np.radians(lat))*np.sin(dec)+np.cos(np.radians(lat))*np.cos(dec)*np.cos(ha)))
m=(d.SZA>30)&(d.SZA<85)
for off in (-60,-30,0): e=(sza(d.index+pd.Timedelta(seconds=off))-d.SZA.values)[m.values]; print('SZA(file)-computed at label%+ds: mean %.4f std %.4f deg'%(off,-e.mean(),e.std()))
# --- clock: on clear half-days, find lag maximising agreement of GHI shape with cGHI
g=d.GHI; cg=d.cGHI; out=[]
mid=pd.Series(cg.values,index=d.index)
for day,i in d.groupby(d.index.date).groups.items():
    a=g.loc[i]; b=cg.loc[i]; k=b>50
    if k.sum()<300 or a[k].notna().mean()<.98: continue
    x=a[k].interpolate().values; y=b[k].values; kt=x/y
    # clearness: smooth and steady ratio
    if np.std(np.diff(x)-np.diff(y))>2.0 or np.std(kt[60:-60])>.05: continue
    ys=pd.Series(cg.loc[i].values,index=np.arange(len(i))); tt=np.arange(len(i))[k.values]
    lags=np.arange(-10,10.01,.25); err=[]
    for L in lags:
        yy=np.interp(tt-L,ys.index,ys.values); A=np.c_[yy,np.ones_like(yy)]; co,_,_,_=np.linalg.lstsq(A[:, :1],x,rcond=None); err.append(np.std(x-A[:,:1]@co))
    out.append((day,lags[int(np.argmin(err))],float(np.mean(kt[60:-60])),min(err)))
o=pd.DataFrame(out,columns='day lag_min kt rmse'.split()); print('clear days',len(o)); print(o.to_string())
o.to_csv('dataset_preparation/test_results/eye_clear_day_clock.csv',index=False)
