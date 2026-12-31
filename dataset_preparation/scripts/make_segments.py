"""List of segments = long pieces of good data into which defects may later be injected (protocol 3.5: long series first, windows second). Nothing is injected. usage: make_segments.py eye|bat|int|ssc|utr | join
Source: exclusions_and_splits/long_* (drift, bias, scaling; at least 300 readings) and exclusions_and_splits/short_* (all other defects; at least 100), cut at the borders of exclusions_and_splits/splits.csv, held-out events removed.
Output: data_for_injection/segments_long.csv, segments_short.csv, segments_summary.csv. TEAM ONLY."""
import sys,site,glob; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd,pyarrow.parquet as pq
D=sys.argv[1]; P='dataset_preparation/'; O=P+'data_for_injection/'; PILOT='--pilot' in sys.argv[2:]; PREFIX='pilot_' if PILOT else ''
LONG=['bias','bias_whole_window','drift','scaling','scaling_whole_window']; COL='use segment_id dataset unit channel split start end n missing_share interpolated neighbour_share unexplained_points unexplained_runs unexplained_steps defects'.split()
if D=='join':
    files=sorted(glob.glob(O+'_'+PREFIX+'seg_*.parquet'))
    if PILOT and len(files)!=5: raise ValueError('generate all five pilot datasets before joining')
    A=pd.concat([pd.read_parquet(f) for f in files]); S=[]
    for u,g in A.groupby('use'):
        g.drop(columns='use').to_csv(O+f'{PREFIX}segments_{u}.csv',index=False)
        for d in sorted({x for v in g.defects.unique() for x in v.split()}): h=g[g.defects.str.split().map(lambda v:d in v)]; S+=[(u,d,ds,sp,len(k),k.unit.nunique(),int(k.n.sum()),int((k.n//(300 if u=='long' else 100)).sum())) for (ds,sp),k in h.groupby(['dataset','split'])]
    s=pd.DataFrame(S,columns='list defect dataset split segments units readings windows_that_fit'.split()); s.to_csv(O+PREFIX+'segments_summary.csv',index=False); print(A.groupby(['use','dataset','split']).agg(segments=('n','size'),units=('unit','nunique'),readings=('n','sum'),median_n=('n','median'),longest=('n','max')).to_string()); print(s.pivot_table(index=['list','defect'],columns=['dataset','split'],values='segments',aggfunc='sum').fillna(0).astype(int).to_string()); sys.exit()
NAME=dict(eye='eye2sky',bat='batch',int='intel',ssc='sensorscope',utr='utrecht')[D]; V=pd.read_csv(P+'defect_suitability/suitability_by_definition.csv'); V=V[(V.dataset==NAME)&V.verdict.isin(['yes','parts','context'])]; OK=V.groupby('variable').defect.apply(set).to_dict(); SP=pd.read_csv(P+'exclusions_and_splits/'+('pilot_splits.csv' if PILOT else 'splits.csv')); SP=SP[SP.dataset==NAME].copy();
if PILOT: SP.loc[SP.use=='untouched_event_control','split']='held_out_event'
CO=pd.read_csv(O+f'neighbours_{NAME}.csv'); CO['target_unit']=CO.target_unit.astype(str)
X=pd.read_csv(glob.glob(P+f'exclusions_and_splits/unexplained_places_{NAME}.csv*')[0]); X['entity']=X.entity.astype(str); clip=set('ID009 ID050 ID064 ID069 ID077 ID084 ID090 ID104 ID109 ID111 ID127 ID149 ID164'.split()); BUR={'burst_global','burst_contextual'}; HO={'hard_over_global','hard_over_local'}
def allowed(u,c):                                       # unit rules of defect_suitability/keep_drop_list.csv and companion_sensors.csv
    a=set(OK.get(c,()))
    if D=='eye' and c=='GTI_30_180': a-={'drift','scaling'}
    if D=='utr' and u in clip: a-={'saturation'}
    if D=='bat':
        if c in('T701','T705','T711','T712','PY23','PDI702','FT703','FT704'): a-={'drift'}
        if c in('PY23','PDI702','FT703','FT704'): a-={'scaling'}
        w='water' in u; op=u.split('operating_point_')[1][:3]
        if (w and op in('001','035')) or (not w and op=='006'): a-={'stuck','noise'}
        if c[:2]=='FT' and ((w and op in('001','035')) or BAD.get(u,0)>0): a-={'spike','glitch','noise'}|BUR|HO
        if c=='PY23' and w and op in('003','014','021','028'): a-={'spike','bias'}|BUR
        if c in('FYI702','LS701','LS702'): a=set()
    if D=='int':
        a-={'drift','scaling'}
        if u not in('22','23','45'): a-={'bias'}
    if D=='ssc':
        if u in('15','20'): a-={'bias','bias_whole_window','drift','scaling','scaling_whole_window'}|BUR
        if u in('6','18','19'): a-=set(LONG)
        if u in('2','18'): a-={'noise'}
    return a
if D!='utr': W=pd.read_parquet(O+NAME+'/values.parquet'); T=pd.read_parquet(O+NAME+'/marks.parquet')
else: tm=pq.read_table(O+'utrecht_all_systems/values.parquet',columns=['time_utc'])['time_utc'].to_numpy().astype('datetime64[ms]')
BAD=(T.assign(b=T.FT703==2).groupby('run').b.sum().to_dict()) if D=='bat' else {}
ST={}
def st(c):
    if c not in ST: ST[c]=pq.read_table(O+'utrecht_all_systems/marks.parquet',columns=[c])[c].to_numpy()
    return ST[c]
IX=W.groupby('run').indices if D=='bat' else {str(k):v for k,v in W.groupby('node').indices.items()} if D in('int','ssc') else {}
def get(u,c):                                           # times, codes, neighbour present, records lost before each reading
    if D=='eye': k=CO[CO.target_channel==c].companion_channel; return W.time_utc.values.astype('datetime64[ms]'),T[c].values,np.isfinite(W[k.iloc[0]].values) if len(k) else np.zeros(len(W),bool),None
    if D=='bat': i=IX[u]; k=(CO.target_channel==c).any(); return W.time_of_day.values[i].astype(str),T[c].values[i],np.full(len(i),k),None
    if D=='utr':
        k=CO[(CO.target_unit==u)&(CO['rank']>0)].sort_values('rank').companion_unit
        if PILOT:
            role=SP[(SP.unit==u)&(SP.split!='held_out_event')].split.iloc[0]
            k=k[k.isin(SP[SP.split==role].unit)]
        available=(st(k.iloc[0])==0) if len(k) else np.zeros(len(tm),bool)
        return tm,st(u),available,None
    i=IX[u]
    if D=='ssc': i=i[T.temperature.values[i]!=2]
    return W.time_local.values[i].astype('datetime64[ms]'),T[c].values[i],np.isfinite(W.neighbour1_temperature.values[i]),W.records_missing_before.values[i]
def parts(u):                                           # (split, from, to) for one unit
    if D=='bat': return [(r.split,None,None) for r in SP[SP.unit==u].itertuples()]
    q=SP[(SP.split!='held_out_event')&((SP.unit==u) if D in('utr','eye') else True)]; f=lambda s,e:np.datetime64(pd.Timestamp(s) if not e or len(s)>10 else pd.Timestamp(s+' 23:59:59'),'ms'); return [(r.split,f(r.start,0),f(r.end,1)) for r in q.itertuples()]
def held(t):
    m=np.zeros(len(t),bool)
    if D in('eye','utr'):
        for r in SP[SP.split=='held_out_event'].itertuples(): m|=(t>=np.datetime64(pd.Timestamp(r.start),'ms'))&(t<=np.datetime64(pd.Timestamp(r.end),'ms'))
    return m
R=[]
for use,mn in(('long',300),('short',100)):
    L=pd.read_csv(glob.glob(P+f'exclusions_and_splits/{use}_{D}.csv*')[0]); L['entity']=L.entity.astype(str); L=L[L.n>=mn]
    if D=='utr': L=L[L.entity.isin(SP.unit)]
    for (u,c),g in L.groupby(['entity','channel']):
        a=allowed(u,c); a={d for d in a if (d in LONG)==(use=='long')}; pr=parts(u)
        if not a or not pr: continue
        t,s,nb,lost=get(u,c); h=held(t) if D!='bat' else np.zeros(len(t),bool); hc=np.r_[0,np.cumsum(h)]; cs=lambda m:np.r_[0,np.cumsum(m)]; C3,C1,CN=cs(s==3),cs(s==1),cs(nb); CL=cs(lost) if lost is not None else None; key=(lambda z:z.astype(str).values) if D=='bat' else (lambda z:pd.to_datetime(z).values.astype('datetime64[ms]')); I=np.searchsorted(t,key(g.start)); J=np.searchsorted(t,key(g.end))+1
        x=X[(X.entity==u)&(X.channel==c)]; xi={k:np.sort(np.searchsorted(t,x[x.kind==k].start.str[:8].values.astype(str) if D=='bat' else key(x[x.kind==k].start))) for k in('point','run','step')}
        for sp,lo,hi in pr:
            lo_,hi_=(0,len(t)) if lo is None else (np.searchsorted(t,lo),np.searchsorted(t,hi,'right'))
            for i,j in zip(np.maximum(I,lo_),np.minimum(J,hi_)):
                if j-i<mn: continue
                B=[(i,j)]
                if hc[j]>hc[i]:
                    # Remove each held-out interval without throwing away the data between two events.
                    edges=i+np.flatnonzero(np.diff(np.r_[False,~h[i:j],False]))
                    B=list(zip(edges[::2],edges[1::2]))
                for p,q in B:
                    if q-p<mn: continue
                    n=q-p; ns=(CN[q]-CN[p])/n; m=(CL[q]-CL[p+1]) if CL is not None else C3[q]-C3[p]; ms=m/(n+m) if CL is not None else m/n; e={d for d in a if not(d in('drift','scaling','bias_whole_window','scaling_whole_window') and ns<.8 and not(D=='bat' and d=='scaling'))}
                    if not e: continue
                    R.append((use,'',NAME,u,c,sp,str(t[p])[:19],str(t[q-1])[:19],int(n),round(float(ms),4),int(C1[q]-C1[p]),round(float(ns),3),*(int(np.searchsorted(v,q)-np.searchsorted(v,p)) for v in xi.values()),' '.join(sorted(e))))
        if D=='utr' and use=='short' : ST.pop(u,None)
R=pd.DataFrame(R,columns=COL); R['segment_id']=[f'{D}_{u[0]}{i:06d}' for i,u in enumerate(R.use)]; R.to_parquet(O+f'_{PREFIX}seg_{D}.parquet'); print(NAME,len(R))
