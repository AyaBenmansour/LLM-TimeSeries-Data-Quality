"""Are the unexplained jumps seen by another sensor at the same time? usage: native_07_seen_elsewhere.py <scratch> bat|int|ssc|utr   (Eye2Sky: native_03_confirm.py)
int, ssc, bat: another node (or another sensor of the same run) changes by at least 30 % of the jump (bat: 5 x its own usual step) within the window. The plant moves all the time, so for bat this test cannot tell (chance is as high as the real result). Chance level = same test at shifted times.
utr: another system has its own unexplained jump within 30 minutes. Chance level = same clock time one day later. Lonely = none of at least 20 other systems with data."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd,glob
S,D=sys.argv[1:3]; P='dataset_preparation/'; R=[]
if D in('int','ssc'):
    tc,W,step=('s','2min','30s') if D=='int' else ('civ','6min','2min'); d=pd.read_parquet(S+f'/data/{"intel" if D=="int" else "ssc"}.parquet'); d=d[d.temperature.notna()]
    if D=='ssc': d=d[d.ok]
    G=d.pivot_table(index=d[tc].dt.round(step),columns='node',values='temperature',aggfunc='median'); C=pd.read_parquet(S+f'/data/cand_{D}.parquet'); C['t']=pd.to_datetime(C.start)
    if D=='int': G=G[(G.index<'2004-03-02')|(G.index>='2004-03-03')]
    def seen(c,off):
        t=c.t+off; w=pd.Timedelta(W); g=G[(G.index>=t-w)&(G.index<=t+w)].drop(columns=int(c.entity),errors='ignore'); g=g.loc[:,g.notna().sum()>=3]
        if g.shape[1]<2: return np.nan
        s=np.sign(c.jump); v=[(s*(a.dropna().values[1:]-np.minimum.accumulate(s*a.dropna().values)[:-1]*s)).max() for _,a in g.items()]; return np.mean(np.array(v)>=.3*abs(c.jump))
    for kind,q in C.groupby('kind'):
        a=pd.Series([seen(c,pd.Timedelta(0)) for c in q.itertuples()],dtype=float); b=pd.Series([seen(c,pd.Timedelta(k)) for c in q.itertuples() for k in('-3h','-1h','1h','3h')],dtype=float)
        R.append(dict(ds=D,kind=kind,candidates=len(q),checked=int(a.notna().sum()),seen_by_any=round((a.dropna()>0).mean(),2),chance_any=round((b.dropna()>0).mean(),2),median_share_of_others=round(a.median(),2),chance_share=round(b.median(),2)))
if D=='bat':
    d=pd.read_parquet(S+'/data/batch.parquet'); d=d[(d.phase=='Operation')&d.normal]; d['r']=d.run.str[:-4].str.replace('Operation/batch_dist_','',regex=False); V='T701 T702 T703 T704 T705 T706 T708 T709 T711 T712 FT703 FT704 PDI702 PY23'.split()
    C=pd.read_parquet(S+'/data/cand_bat.parquet'); O=[]
    for r,q in C.groupby('entity'):
        g=d[(d.r==r)&~d[d.r==r].Time.duplicated().reindex(d.index,fill_value=False)]; X=g[V].reset_index(drop=True); m10=(X-X.shift(10)).abs(); u=m10.median()*1.4826; ix={v:i for i,v in enumerate(g.Time.values)}; J=m10>5*np.maximum(u,X.std()*.02)
        for c in q.itertuples():
            i=ix[c.start]; row=dict(channel=c.channel,kind=c.kind)
            for nm,off in(('real',0),('ch1',-900),('ch2',900)):
                k=i+off
                if 30<k<len(X)-30: w=J.iloc[k-20:k+31]; row[nm+'_sensor']=bool(w[[v for v in V if v!=c.channel]].any().any())
            O.append(row)
    O=pd.DataFrame(O); O['g']=O.channel.map(lambda c:'temperature' if c[0]=='T' else 'flow' if c[0]=='F' else c)
    for (g,k),q in O.groupby(['g','kind']): R.append(dict(ds=D,group=g,kind=k,candidates=len(q),**{c:round(q[c].astype(float).mean(),2) for c in q.columns if c.split('_')[0] in('real','ch1','ch2')}))
if D=='utr':
    C=pd.concat(pd.read_parquet(f) for f in glob.glob(S+'/data/cand_utr*.parquet')).drop_duplicates(['entity','kind','start']); e=pd.read_csv(P+'exclusions_and_splits/utr_eligible_days.csv',usecols=['entity','day']); t0=np.datetime64('2014-01-01'); C['m']=((pd.to_datetime(C.start).values-t0)/np.timedelta64(1,'m')).astype(int)
    ids=sorted(C.entity.unique()); N=C.m.max()+3000; cov=np.zeros(N,np.int16); own={}
    for i in ids:
        z=np.zeros(N+1,np.int32); m=C.m[C.entity==i].values; np.add.at(z,np.maximum(m-30,0),1); np.add.at(z,np.minimum(m+31,N),-1); w=np.cumsum(z)[:N]>0; own[i]=w; cov+=w
    day=pd.to_datetime(e.day).values; dn=((day-t0)/np.timedelta64(1,'D')).astype(int); nd=np.bincount(dn[dn>=0],minlength=N//1440+3); ed={i:set(q) for i,q in pd.Series(dn).groupby(e.entity)}
    for kind,q in C.groupby('kind'):
        res={}
        for nm,off in(('now',0),('next_day',1440)):
            m=q.m.values+off; ok=m<N; m=m[ok]; ent=q.entity.values[ok]; dd=m//1440; o=np.array([own[a][b] for a,b in zip(ent,m)]); others=cov[m]-o; av=nd[dd]-np.array([d_ in ed.get(a,()) for a,d_ in zip(ent,dd)]); g=av>=20; res[nm]=(others[g]/av[g],others[g]); 
        R.append(dict(ds=D,kind=kind,candidates=len(q),checked=len(res['now'][0]),median_share_of_others=round(np.median(res['now'][0]),3),next_day=round(np.median(res['next_day'][0]),3),lonely=round(np.mean(res['now'][1]==0),4),lonely_next_day=round(np.mean(res['next_day'][1]==0),4)))
R=pd.DataFrame(R); R.to_csv(P+f'test_results/seen_elsewhere_{D}.csv',index=False); print(R.to_string())
