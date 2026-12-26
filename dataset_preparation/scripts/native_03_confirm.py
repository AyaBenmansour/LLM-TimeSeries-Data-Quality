"""Are the native candidates real events or sensor errors? Uses other sensors. usage: native_03_confirm.py <scratch> eye|int|ssc
eye: does the second station OLWIN jump the same way within 1 minute (chance level: same test 1 day later)?
int: each mote against the median of the others: daily offset slope (drift) and daily amplitude ratio (gain).
ssc: each node against MeteoSwiss GSB: daily amplitude ratio; short candidates against the other nodes."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd; from scipy.stats import theilslopes
S,D=sys.argv[1:3]; P='dataset_preparation/'; pd.set_option('display.width',200)
if D=='eye':
    import h5py; f=h5py.File(S+'/eye2sky_dl/olwin/data/OLWIN.flagged.nc','r'); ix=pd.to_datetime(f['time'][:],unit='s'); u=pd.read_pickle(S+'/data/eye.pkl')
    from native_01_scan import scan,eye
    R=[]
    for a in eye(S):
        if a[2]=='GTI_30_180' or (a[2] not in('T','RH') and 'day' not in a[1]): continue
        w=pd.Series(np.where(f[a[2]][:]==-999,np.nan,f[a[2]][:]),ix).reindex(pd.DatetimeIndex(a[4])).values; _,C=scan(a); T=pd.DatetimeIndex(a[4])
        for kind in('point','run','step'):
            c=[(T.get_loc(pd.Timestamp(q[4])),q[6]) for q in C if q[3]==kind]
            def conf(off):
                h=[]
                for i,j in c:
                    i+=off
                    if i<3 or i+3>=len(w) or not np.isfinite(w[i-2:i+3]).all(): continue
                    s=w[i-2:i+3]; best=max((s[k+m]-s[k])*np.sign(j) for m in(1,2) for k in range(5-m)); h.append(best>=.3*abs(j))
                return round(np.mean(h),2) if h else np.nan,len(h)
            r,n=conf(0); r0,_=conf(1440); R.append(dict(channel=a[2],kind=kind,candidates=len(c),checked=n,seen_at_OLWIN=r,chance=r0))
    R=pd.DataFrame(R)
if D=='int':
    d=pd.read_parquet(S+'/data/intel.parquet'); d=d[(d.s<'2004-03-02')|(d.s>='2004-03-03')]; p=d.assign(h=d.s.dt.floor('10min')).pivot_table(index='h',columns='node',values='temperature',aggfunc='median'); R=[]
    for n in p:
        o=p.drop(columns=n); ref=o.median(axis=1)[o.notna().sum(axis=1)>=5]; q=pd.concat([p[n].rename('x'),ref.rename('r')],axis=1).dropna(); q['day']=q.index.date; q['d']=q.x-q.r; k=[]
        for day,g in q.groupby('day'):
            if len(g)<48: continue
            b=np.polyfit(g.r,g.x,1)[0] if g.r.std()>.3 else np.nan; ngt=g[g.index.hour<6]; k.append((day,g.d.median(),ngt.d.median() if len(ngt)>10 else np.nan,b))
        k=pd.DataFrame(k,columns='day d night gain'.split()); m=k.d.dropna(); g=k.night.dropna(); R.append(dict(node=n,days=len(k),offset_K=round(m.median(),2),offset_day_sd=round(m.std(),2),slope_K_day=round(theilslopes(m,range(len(m)))[0],3) if len(m)>2 else np.nan,night_slope_K_day=round(theilslopes(g,range(len(g)))[0],3) if len(g)>2 else np.nan,gain=round(k.gain.median(),2),gain_min=round(k.gain.min(),2),gain_max=round(k.gain.max(),2)))
    R=pd.DataFrame(R)
if D=='ssc':
    M=pd.read_csv(S+'/ref/ms/gsb_2000s.csv',sep=';',usecols=['reference_timestamp','tre200s0']); M['t']=pd.to_datetime(M.reference_timestamp,format='%d.%m.%Y %H:%M'); r=M[(M.t>='2007-09-10')&(M.t<'2007-10-10')].set_index('t').tre200s0; A=pd.read_parquet(S+'/data/ssc.parquet'); A=A[A.ok]; R=[]
    for n,g in A.groupby('node'):
        k=g.set_index('utc').temperature.resample('10min').mean(); j=pd.concat([k.rename('x'),r.rename('r')],axis=1).dropna(); b=[]
        for day,q in j.groupby(j.index.date):
            if len(q)>120 and q.r.std()>.7: b.append(np.polyfit(q.r,q.x,1)[0])
        R.append(dict(node=n,days=len(b),daily_gain_median=round(np.median(b),2) if b else np.nan,gain_p10=round(np.quantile(b,.1),2) if b else np.nan,gain_p90=round(np.quantile(b,.9),2) if b else np.nan))
    c=pd.read_csv(P+'test_results/native_candidates_ssc.csv',parse_dates=['start']); c=c[c.kind!='step']
    for q in c.itertuples():
        g=A[A.node==q.entity].set_index('civ').temperature; s=g[(g.index>=q.start-pd.Timedelta('8min'))&(g.index<=q.start+pd.Timedelta(minutes=2*q.length+8))]; oth=[]
        for n,h in A[A.node!=q.entity].groupby('node'):
            h=h.set_index('civ').temperature; z=h[(h.index>=q.start-pd.Timedelta('10min'))&(h.index<=q.start+pd.Timedelta('10min'))]
            if len(z)>5: oth.append(round(float((z.max()-z.min())),2))
        print(q.entity,q.kind,q.start,'jump',q.jump,'| values',s.round(2).tolist()[:16],'| range at other nodes',oth)
    R=pd.DataFrame(R)
print(R.to_string()); R.to_csv(P+f'test_results/native_confirm_{D}.csv',index=False)
