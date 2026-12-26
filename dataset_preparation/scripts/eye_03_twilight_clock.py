"""Clock check that needs no clear sky: solar zenith at which irradiance crosses a small threshold, morning vs evening.
A clock error of d minutes makes the two crossings asymmetric by 2*d*|dSZA/dt|. Monthly medians bound offset and drift."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd
d=pd.read_pickle(sys.argv[1]); res=[]
for ch,thr in (('GHI',2),('GHI',5),('GTI_30_180',2),('GTI_30_180',5)):
    x=d[ch].where(d[ch+'_flag']==0)
    noon=d.SAZ<180
    for day,g in d.groupby(d.index.date):
        xx=x.loc[g.index]; z=g.SZA; am=noon.loc[g.index]
        o={}
        for h,m in (('am',am),('pm',~am)):
            q=(z>80)&(z<98)&m; 
            if xx[q].notna().mean()<.99: break
            y=xx[q].values; zz=z[q].values; k=np.where((y[:-1]<thr)&(y[1:]>=thr))[0] if h=='am' else np.where((y[:-1]>=thr)&(y[1:]<thr))[0]
            if len(k)!=1: break
            k=k[0]; f=(thr-y[k])/(y[k+1]-y[k]); o[h]=zz[k]+f*(zz[k+1]-zz[k]); o['r']=abs(np.gradient(zz)[k])
        if 'am' in o and 'pm' in o: res.append((ch,thr,pd.Timestamp(day),(o['pm']-o['am'])/(2*o['r'])))
r=pd.DataFrame(res,columns='ch thr day clock_min'.split())
# sign: recorded clock ahead(+) => am crossing seen at later label => smaller SZA(am); pm larger label => larger SZA(pm) => positive
g=r.groupby(['ch','thr',r.day.dt.to_period('M')]).clock_min.agg(['count','median',lambda s:1.253*s.std()/np.sqrt(len(s))]); g.columns=['n','median','se']
print(g.unstack([0,1]).round(2).to_string()); 
for k,s in r.groupby(['ch','thr']):
    t=(s.day-s.day.min()).dt.days; from scipy.stats import theilslopes
    sl=theilslopes(s.clock_min,t); print(k,'n',len(s),'median %.2f min'%s.clock_min.median(),'IQR %.2f'%(s.clock_min.quantile(.75)-s.clock_min.quantile(.25)),'slope min/yr %.2f [%.2f,%.2f]'%tuple(365*v for v in (sl[0],sl[2],sl[3])))
r.to_csv('dataset_preparation/test_results/eye_twilight_clock.csv',index=False)
