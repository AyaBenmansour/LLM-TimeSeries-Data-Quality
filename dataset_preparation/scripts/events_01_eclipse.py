"""Confirmed genuine physical events (astronomically certain): partial solar eclipses 2015-03-20 (Utrecht) and 2022-10-25 (Oldenburg)."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd, pyarrow.parquet as pq
S=sys.argv[1]
def sunmoon(t,lat,lon):
    n=t/86400+2440587.5-2451545.0; T=n/36525; r=np.radians
    L=(280.460+0.9856474*n)%360; g=r((357.528+0.9856003*n)%360); ls=r(L+1.915*np.sin(g)+.020*np.sin(2*g)); e=r(23.439-4e-7*n); Rs=1.00014-.01671*np.cos(g)
    # truncated Meeus lunar position
    Lp=218.3164477+481267.88123421*T; D=r(297.8501921+445267.1114034*T); M=r(357.5291092+35999.0502909*T); Mp=r(134.9633964+477198.8675055*T); F=r(93.2720950+483202.0175233*T)
    lo=6.288774*np.sin(Mp)+1.274027*np.sin(2*D-Mp)+.658314*np.sin(2*D)+.213618*np.sin(2*Mp)-.185116*np.sin(M)-.114332*np.sin(2*F)+.058793*np.sin(2*D-2*Mp)+.057066*np.sin(2*D-M-Mp)+.053322*np.sin(2*D+Mp)+.045758*np.sin(2*D-M)-.040923*np.sin(M-Mp)-.034720*np.sin(D)-.030383*np.sin(M+Mp)
    la=5.128122*np.sin(F)+.280602*np.sin(Mp+F)+.277693*np.sin(Mp-F)+.173237*np.sin(2*D-F)+.055413*np.sin(2*D-Mp+F)+.046271*np.sin(2*D-Mp-F)+.032573*np.sin(2*D+F)
    dk=385000.56-20905.355*np.cos(Mp)-3699.111*np.cos(2*D-Mp)-2955.968*np.cos(2*D)-569.925*np.cos(2*Mp)
    dT=69/86400; lo=lo+481267.88/36525*dT   # TT-UT
    lst=r((280.46061837+360.98564736629*n+lon)%360); la_=r(lat)
    def vec(l,b,d): x=d*np.cos(b)*np.cos(l); y=d*np.cos(b)*np.sin(l); z=d*np.sin(b); return np.array([x,y*np.cos(e)-z*np.sin(e),y*np.sin(e)+z*np.cos(e)])
    ob=6378.14*np.array([np.cos(la_)*np.cos(lst),np.cos(la_)*np.sin(lst),np.sin(la_)*.9933+0*lst])
    m=vec(r(Lp+lo),r(la),dk)-ob; s=vec(ls,0*ls,Rs*149597870.7)-ob; dm=np.linalg.norm(m,axis=0); ds=np.linalg.norm(s,axis=0); sep=np.arccos((m*s).sum(0)/dm/ds); rm=np.arcsin(1737.4/dm); rs=np.arcsin(696000/ds)
    mag=np.clip((rs+rm-sep)/(2*rs),0,None); a=np.clip((sep**2+rs**2-rm**2)/(2*sep*rs),-1,1); b=np.clip((sep**2+rm**2-rs**2)/(2*sep*rm),-1,1)
    ar=np.where(mag>0,(rs**2*np.arccos(a)+rm**2*np.arccos(b)-.5*np.sqrt(np.clip((-sep+rs+rm)*(sep+rs-rm)*(sep-rs+rm)*(sep+rs+rm),0,None)))/(np.pi*rs**2),0); return mag,ar
# Oldenburg
d=pd.read_pickle(S+'/data/eye.pkl'); x=d.loc['2022-10-25 08:30':'2022-10-25 12:00']; t=(x.index-pd.Timestamp(0)).total_seconds().values-30; mg,ob=sunmoon(t,53.15348,8.16192); on=mg>0
print('Oldenburg 2022-10-25: contacts',x.index[on][0],x.index[on][-1],'max mag %.2f obsc %.2f at %s'%(mg.max(),ob.max(),x.index[mg.argmax()]),'flags in window nonzero:',{c:int((x.loc[on,c+'_flag']!=0).sum()) for c in('GHI','DNI','DHI')}); kc=(x.GHI/x.cGHI); print('GHI/clear-sky: before %.2f, during max %.2f, after %.2f; corr(kc,1-obsc)=%.2f'%(kc[~on][:20].median(),kc.values[abs(mg-mg.max())<.02].mean(),kc[~on][-20:].median(),np.corrcoef(kc.values[on],1-ob[on])[0,1]))
print('max T',d['T'].max(),d['T'].idxmax())
# Utrecht
T=np.load(S+'/data/utr/t.npy'); i=np.flatnonzero((T>=1426836600)&(T<=1426852800)); mg,ob=sunmoon(T[i],52.09,5.12); on=mg>0; ts=pd.to_datetime(T[i],unit='s'); print('Utrecht 2015-03-20 contacts',ts[on][0],ts[on][-1],'max obsc %.2f at %s'%(ob.max(),ts[mg.argmax()]))
m=pd.read_csv('phase1_datasets/utrecht/others/metadata.csv',sep=';').set_index('ID'); ids=list(m.index[:175]); R=np.array([pq.read_table(S+'/data/utr/raw.parquet',columns=[c],use_threads=False)[c].to_numpy()[i]/m.estimated_ac_capacity[c] for c in ids[::3]]); F=np.array([pq.read_table(S+'/data/utr/fil.parquet',columns=[c],use_threads=False)[c].to_numpy()[i] for c in ids[::3]])
med=np.nanmedian(R,0); base=lambda s:np.nanmedian(med[s]); print('systems',len(R),'median PV/AC cap before %.3f, at max eclipse %.3f, after %.3f'%(base(slice(0,30)),base(abs(mg-mg.max())<.02),base(slice(-30,None))),'corr with 1-obsc %.2f'%np.corrcoef(med[on],1-ob[on])[0,1]); print('share of eclipse cells kept unchanged by QC: %.3f'%np.nanmean(np.where(np.isfinite(R[:,on]),np.isfinite(F[:,on]),np.nan)))
pd.DataFrame({'t':ts,'obsc':ob,'pv_med':med}).to_csv('dataset_preparation/test_results/event_eclipse_utrecht.csv',index=False); pd.DataFrame({'t':x.index,'GHI':x.GHI.values,'cGHI':x.cGHI.values,'T':x['T'].values}).to_csv('dataset_preparation/test_results/event_eclipse_oldenburg.csv',index=False)
