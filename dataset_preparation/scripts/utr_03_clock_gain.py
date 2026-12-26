"""Utrecht: per system-day solar timing (clock) and daily energy (gain) from equal raw=filtered cells only; compared to network median and KNMI De Bilt."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd, pyarrow.parquet as pq, concurrent.futures as cf
D=sys.argv[1]
def solar(t,lat=52.11,lon=5.18):
    n=t/86400+2440587.5-2451545.0; L=np.radians((280.460+0.9856474*n)%360); g=np.radians((357.528+0.9856003*n)%360)
    lam=L+np.radians(1.915*np.sin(g)+0.020*np.sin(2*g)); e=np.radians(23.439-4e-7*n); dec=np.arcsin(np.sin(e)*np.sin(lam)); ra=np.arctan2(np.cos(e)*np.sin(lam),np.cos(lam))
    ha=(np.radians(((6.697375+0.0657098242*n+(t%86400)/3600)%24)*15+lon)-ra+np.pi)%(2*np.pi)-np.pi
    return np.degrees(np.arccos(np.sin(np.radians(lat))*np.sin(dec)+np.cos(np.radians(lat))*np.cos(dec)*np.cos(ha))),ha*720/np.pi
def job(a):
    c,ac=a; t=np.load(D+'/t.npy'); z,ham=np.load(D+'/sun.npy')
    r=pq.read_table(D+'/raw.parquet',columns=[c])[c].to_numpy(); f=pq.read_table(D+'/fil.parquet',columns=[c])[c].to_numpy()
    n=len(t)//1440*1440; day=(t[:n]//86400).reshape(-1,1440)[:,0]
    R=r[:n].reshape(-1,1440); F=f[:n].reshape(-1,1440); Z=z[:n].reshape(-1,1440); H=ham[:n].reshape(-1,1440)
    eq=np.isfinite(R)&(R==F); lit=Z<85; cov=(eq&lit).sum(1)/np.maximum(lit.sum(1),1); ok=cov>=.99
    on=(R>0.01*ac)&eq&(Z<95); any_=on.any(1); i0=on.argmax(1); i1=1439-on[:,::-1].argmax(1); ix=np.arange(len(R))
    mid=(H[ix,i0]+H[ix,i1])/2
    en=np.where(eq,R,0).sum(1)/60/ac; q=ok&any_&((i1-i0)>240)
    # native repeated values and clipping plateau: share of minutes within 0.5% of yearly max
    return pd.DataFrame({'ID':c,'day':day[q],'mid':mid[q],'kwh_kw':en[q],'cov':cov[q],'pmax':np.nanmax(np.where(eq,R,np.nan)[q],axis=1)/ac})
if __name__=='__main__':
    t=np.load(D+'/t.npy'); np.save(D+'/sun.npy',np.array(solar(t)))
    m=pd.read_csv('phase1_datasets/utrecht/others/metadata.csv',sep=';').dropna(axis=1,how='all').dropna(subset=['ID'])
    with cf.ProcessPoolExecutor(10) as ex: X=pd.concat(ex.map(job,list(zip(m.ID,m.estimated_ac_capacity.astype(float)))))
    X['day']=pd.to_datetime(X.day*86400,unit='s'); X.to_parquet(D+'/daily.parquet'); print('system-days',len(X),'systems',X.ID.nunique(),'median days/system',X.groupby('ID').size().median())
