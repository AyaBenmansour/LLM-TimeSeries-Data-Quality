"""SensorScope GSB: raw-clean match, civil vs epoch clock, sampling, and independent comparison with MeteoSwiss GSB 10-min air temperature (2 m)."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd
from scipy.stats import theilslopes
S=sys.argv[1]; B='phase1_datasets/sensorscope/data/'; pd.set_option('display.width',240,'display.max_columns',40); N=[2,6,7,9,15,17,18,19,20,29]
h=pd.read_csv(S+'/ref/ms/gsb_2000s.csv',sep=';',nrows=2); print(list(h.columns)); 
M=pd.read_csv(S+'/ref/ms/gsb_2000s.csv',sep=';',usecols=['reference_timestamp','tre200s0','gre000z0','ure200s0','fkl010z0'] if {'gre000z0','ure200s0','fkl010z0'}<=set(h.columns) else ['reference_timestamp','tre200s0']); M['t']=pd.to_datetime(M.reference_timestamp,format='%d.%m.%Y %H:%M'); M=M[(M.t>='2007-08-25')&(M.t<'2007-11-10')].set_index('t'); print(M.describe().round(2).to_string())
C='id Y M D h m s ep T Ts sol RH soil wm rain ws wd'.split(); rows=[];A=[]
for n in N:
    r=pd.read_csv(B+f'raw/stbernard-meteo-{n}.txt',sep=r'\s+',header=None,names=C,dtype=str,on_bad_lines='skip').apply(pd.to_numeric,errors='coerce'); r=r[r.Y.notna()&r.ep.notna()]; r['civ']=pd.to_datetime(dict(year=r.Y,month=r.M,day=r.D,hour=r.h,minute=r.m,second=r.s)); r['utc']=pd.to_datetime(r.ep,unit='s'); off=((r.civ-r.utc).dt.total_seconds()/3600)
    c=pd.read_csv(B+f'not-interpolated/motes_clean/stbernard-meteo-{n}_clean_formatted.txt',quotechar="'"); c['civ']=pd.to_datetime(c.timestamp)
    w=r[(r.civ>=c.civ.min())&(r.civ<=c.civ.max())]; u=w[~w.civ.duplicated(keep=False)]; m=c[~c.civ.duplicated(keep=False)].merge(u,on='civ',how='left'); ok=(m.temperature-m['T']).abs()<1e-6
    rem=w[~w.civ.isin(c.civ)]; g=m.civ.diff().dt.total_seconds().dropna()
    x=m[ok].set_index('utc').temperature; k=x.groupby((x.index-pd.Timedelta(seconds=1)).ceil('10min')).agg(['mean','size']); k=k[k['size']>=4]['mean']
    def cmp(lag): j=pd.concat([k.rename('a'),M.tre200s0.rename('b').shift(freq=pd.Timedelta(minutes=lag))],axis=1,join='inner').dropna(); return j
    L=np.arange(-240,241,10); cc=[np.corrcoef(cmp(l).diff().dropna().T.values)[0,1] for l in L]; best=int(L[int(np.argmax(cc))])
    j=cmp(0); d=j.a-j.b; hr=j.index.hour; nt=(hr>=20)|(hr<4); dn=d[nt].groupby(d[nt].index.date).median(); sl=theilslopes(dn.values,np.arange(len(dn))) if len(dn)>4 else (np.nan,)*4
    gain=np.polyfit(j.b[nt],j.a[nt],1) if nt.sum()>10 else (np.nan,np.nan)
    rows.append(dict(node=n,clean=len(c),match=int(ok.sum()),raw_in=len(w),removed=len(rem),start=str(c.civ.min())[:16],end=str(c.civ.max())[:16],civ_minus_utc=str(dict(off[(r.civ>=c.civ.min())&(r.civ<=c.civ.max())].round(2).value_counts().head(3))),gap_med=g.median(),gap_iqr=g.quantile(.75)-g.quantile(.25),gap_max_h=round(g.max()/3600,2),best_lag_min=best,cc=round(max(cc),2),cc0=round(cc[list(L).index(0)],2),off_night=round(d[nt].median(),2),off_day=round(d[~nt].median(),2),night_mad=round(1.4826*(d[nt]-d[nt].median()).abs().median(),2),night_gain=round(gain[0],3),drift_K_per_day=round(sl[0],4),lo=round(sl[2],4),hi=round(sl[3],4),nights=len(dn),eqT=round((c.temperature.diff()==0).mean(),3)))
    m['node']=n;m['ok']=ok;A.append(m[['node','civ','utc','temperature','ok','Ts','sol','RH','ws','wd']])
R=pd.DataFrame(rows); print(R.to_string()); print(R[['clean','match','removed']].sum().to_dict()); R.to_csv('dataset_preparation/test_results/ssc_audit.csv',index=False); A=pd.concat(A); A.to_parquet(S+'/data/ssc.parquet')
print('T step',np.unique(np.round(np.diff(np.sort(A.temperature.unique())),4))[:4],'range',A.temperature.min(),A.temperature.max())
