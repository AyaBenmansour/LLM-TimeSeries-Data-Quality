"""Build injection-eligibility segments (NOT defects). usage: make_masks.py <scratch> eye|utr|bat|int|ssc
Segment = maximal stretch in which every listed sample is an unaltered recorded value on its native grid and no exclusion applies.
Outputs exclusions_and_splits/<ds>_segments.csv (channel/entity, start, end, n) and exclusions_and_splits/exclusions_<dataset>.csv."""
NM_=dict(eye='eye2sky',utr='utrecht',bat='batch',int='intel',ssc='sensorscope')
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd
S,D=sys.argv[1:3]; O='dataset_preparation/exclusions_and_splits/'
def runs(ok): x=np.flatnonzero(np.diff(np.r_[0,np.asarray(ok).astype(int),0])); return x[::2],x[1::2]-1
def exc(rows): pd.DataFrame(rows,columns='entity channel start end reason blocks_injection allowed_as_context'.split()).to_csv(O+'exclusions_'+NM_[D]+'.csv',index=False)
def out(rows,cols): r=pd.DataFrame(rows,columns=cols); r.to_csv(O+D+'_segments.csv',index=False); print(D,len(r),'segments; samples',int(r.n.sum())); print(r.groupby('channel').n.agg(['count','sum','max']))
if D=='eye':
    e=pd.read_pickle(S+'/data/eye.pkl'); t=e.index; V=['GHI','DNI','DHI','GTI_30_180','T','RH']; cuts=pd.to_datetime(['2022-04-13 12:00','2022-05-10 00:00','2023-02-01 11:00','2023-02-27 09:00']); X=[]; R=[]; good={}
    for v in V:
        g=np.isfinite(e[v])&(e[v+'_flag']==0)&np.isfinite(e[v+'_f'])&(e[v]==e[v+'_f']); good[v]=g.values
    print('all six',int(np.logical_and.reduce(list(good.values())).sum()))
    X+=[('OLUOL','GHI,DNI,DHI','2022-04-01 00:00','2022-04-13 11:59','RSI always rotating; manual flag; drive replaced',1,0),('OLUOL','all','2022-05-10 00:00','2022-05-10 23:59','station realigned and shut down',1,0),('OLUOL','GHI,DNI,DHI','2023-02-01 10:00','2023-02-01 12:00','new logger program with new calibration values',1,0),('OLUOL','GHI,DNI,DHI','2023-02-27 09:00','2023-02-27 11:00','ambiguous log entry: possible pyranometer unit change',1,0)]
    m={v:np.zeros(len(t),bool) for v in V}
    for _,ch,a,b,*_r in X:
        for v in (V if ch=='all' else ch.split(',')): m[v]|=(t>=a)&(t<=b)
    for v in V:
        g=good[v]&~m[v]
        if v=='RH':
            pl=(e.RH>=99.95).values; g&=~pl
            for a,b in zip(*runs(pl)): X.append(('OLUOL','RH',t[a],t[b],'native clipping at 100 %RH (reference twin reads 92-96)',1,1))
        br=np.zeros(len(t),int); 
        if v not in('T','RH'):
            for c in cuts: br+=(t>=c)
        for k in np.unique(br):
            for a,b in zip(*runs(g&(br==k))):
                if b-a>=99: R.append(('OLUOL',v,t[a],t[b],b-a+1,int(k),round(float((e.SZA.values[a:b+1]<80).mean()),2)))
    exc(X); out(R,'entity channel start end n calibration_block daylight_share'.split())
if D=='bat':
    d=pd.read_parquet(S+'/data/batch.parquet'); d=d[(d.phase=='Operation')&d.normal]; d['run']=d.run.str[:-4]; ev=pd.read_csv(O+'batch_events_v1.1.4_PRIVATE.csv'); ev=ev[ev.normal_run]; V='T701 T702 T703 T704 T706 T708 T709 T711 T712 T705 FT703 FT704 PDI701 PDI702 PY23 FYI702 LS701 LS702'.split(); X=[];R=[]; sec=lambda s:pd.to_timedelta(s).dt.total_seconds()
    for run,g in d.groupby('run',sort=False):
        short=run.replace('Operation/batch_dist_','')
        if 'binary' in run: X.append((short,'all',g.Time.iloc[0],g.Time.iloc[-1],'about 58 % of rows interpolated, unflagged in normal_002; FYI702 looks synthetic',1,0)); continue
        dead=('operating_point_001/' in run and g.FYI702.std()==0) or 'operating_point_035/' in run
        if dead: X.append((short,'FYI702',g.Time.iloc[0],g.Time.iloc[-1],'channel all zero or replayed from another day',1,0))
        s=g.sec.values; gap=np.r_[False,np.diff(s)!=1]; e=ev[ev.run==run]; bad=np.zeros(len(g),bool)
        for b,c in e[['begin','end']].itertuples(index=False):
            if c in('nan','None') or b in('nan','None'): bad[:]=True; X.append((short,'FT703,FT704',b,c,'annotated flow artefact without full times',1,1)); continue
            q=(s>=pd.Timedelta(b).total_seconds()-5)&(s<=pd.Timedelta(c).total_seconds()+5); bad|=q; X.append((short,'FT703,FT704',b,c,'annotated flow artefact or negligible event (5 s margin)',1,1))
        for v in V:
            if v=='FYI702' and dead: continue
            ok=(g.flag.values==0)&np.isfinite(g[v].values)
            if v.startswith('FT'): ok&=~bad
            ok[0]=False; k=np.cumsum(gap)
            for j in np.unique(k):
                for a,b in zip(*runs(ok&(k==j))):
                    if b-a>=99: R.append((short,v,g.Time.iloc[a],g.Time.iloc[b],b-a+1))
    exc(X); out(R,'entity channel start end n'.split())
if D in('int','ssc'):
    d=pd.read_parquet(S+f'/data/{"intel" if D=="int" else "ssc"}.parquet'); X=[];R=[]; tc='s' if D=='int' else 'civ'; step=30 if D=='int' else 120; mx={'int':150,'ssc':300}[D]
    if D=='int':
        X.append(('all','all','2004-03-02 00:00:00','2004-03-02 23:59:59','network-wide timestamp disturbance (lag up to about 50 min)',1,0)); d['bad']=(d.s>='2004-03-02')&(d.s<'2004-03-03')
    else:
        d['bad']=~d.ok
        for n,a,b,w in((9,'2007-09-18 20:32','2007-09-18 21:26','native frozen run, 26 values of -1.000'),(9,'2007-09-19 05:24','2007-09-19 05:28','isolated -1.000 sentinel'),(2,'2007-09-17 21:00','2007-09-17 23:20','repaired values and doubtful excursion'),(29,'2007-09-30 19:46','2007-09-30 20:00','repair artefact: +1.0 K per step'),(15,'2007-09-25 06:00','2007-09-25 09:00','unresolved +6 K jump'),(29,'2007-09-26 14:12','2007-09-26 14:13','leftover fault code -1.000; neighbours in time read 0.1 to 0.2'),(2,'2007-09-18 15:41','2007-09-18 15:42','likely native glitch of -1.7 K, one record'),(9,'2007-09-10 00:00','2007-10-20 00:00','whole node: 27 fault codes, 19 repairs, supply voltage near 0')): X.append((n,'temperature',a,b,w,1,0)); d.loc[(d.node==n)&(d.civ>=a)&(d.civ<=b),'bad']=True
        for n,g in d[~d.ok].groupby('node'): X+= [(n,'temperature',c,c,'value differs from raw file (author repair)',1,0) for c in g.civ]
    for n,g in d.groupby('node'):
        g=g.sort_values(tc).drop_duplicates(tc); dt=g[tc].diff().dt.total_seconds().fillna(1e9).values
        near=(dt<=10) if D=='ssc' else np.zeros(len(g),bool)
        if near.any(): X+=[(n,'all',x,x,'near-duplicate record; keep first',1,0) for x in g[tc][near]]; g=g[~near]; dt=g[tc].diff().dt.total_seconds().fillna(1e9).values
        chs=['temperature','light'] if D=='int' else ['temperature']
        for v in chs:
            ok=np.isfinite(g[v].values)&~g.bad.values
            if v=='light': ok&=(g.light.values<1847)
            k=np.cumsum(dt>mx)
            for j in np.unique(k):
                for a,b in zip(*runs(ok&(k==j))):
                    if b-a>=99: R.append((n,v,g[tc].iloc[a],g[tc].iloc[b],b-a+1,round((g[tc].iloc[b]-g[tc].iloc[a]).total_seconds()/3600,2),round(1-(b-a)*step/(g[tc].iloc[b]-g[tc].iloc[a]).total_seconds(),3)))
        if D=='int': c=g[g.light>=1847]; X+=[(n,'light',a,a,'native saturation at 1847.36 lux',1,1) for a in c.s] if len(c)<100 else [(n,'light',c.s.min(),c.s.max(),f'{len(c)} natively saturated rows (light>=1847.36); mask by value',1,1)]
    exc(X); out(R,'entity channel start end n hours missing_grid_share'.split())
if D=='utr':
    import pyarrow.parquet as pq; P=S+'/data/utr/'; f,g=pq.ParquetFile(P+'raw.parquet'),pq.ParquetFile(P+'fil.parquet'); t=pd.DatetimeIndex(np.load(P+'t.npy').astype('datetime64[s]')); sun=np.load(P+'sun.npy'); k,K=int(sys.argv[3]),int(sys.argv[4]); day=(t.normalize()-t[0].normalize()).days.values; up=sun[0]<80; n0=np.bincount(day,up); R=[]
    for c in [c for c in f.schema.names if c.startswith('ID')][k::K]:
        a=f.read([c]).column(0).to_numpy().astype(float); b=g.read([c]).column(0).to_numpy().astype(float); ok=(a==b)&np.isfinite(a); s=np.bincount(day,ok&up,minlength=len(n0))/np.maximum(n0,1); p=np.bincount(day,ok&up&(a>0),minlength=len(n0)); q=np.flatnonzero((s>=.98)&(n0>=200)); R+=[(c,str((t[0].normalize()+pd.Timedelta(days=int(i))).date()),int(n0[i]),round(s[i],4),int(p[i])) for i in q]
    pd.DataFrame(R,columns='entity day daylight_minutes accepted_share positive_minutes'.split()).to_csv(f'{P}/elig{k}.csv',index=False)
