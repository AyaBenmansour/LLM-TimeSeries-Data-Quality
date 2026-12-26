"""Independent check of data_for_injection/segments_*.csv. usage: check_segments.py"""
import sys,site; sys.path.append(site.getusersitepackages())
import pandas as pd,numpy as np,pyarrow.parquet as pq
O='dataset_preparation/data_for_injection/'; F={u:pd.read_csv(O+f'segments_{u}.csv',dtype={'unit':str}) for u in('long','short')}; S=pd.read_csv('dataset_preparation/exclusions_and_splits/splits.csv'); rng=np.random.default_rng(3); bad=0
def ck(n,ok,d=''):
    global bad; bad+=not ok; print('pass' if ok else 'FAIL',n,d)
for u,g in F.items():
    ck(f'{u}: ids unique, minimum length',g.segment_id.is_unique and g.n.min()>=(300 if u=='long' else 100),len(g)); k=g.sort_values(['dataset','unit','channel','start']); p=k.groupby(['dataset','unit','channel']).end.shift(); ck(f'{u}: segments of one sensor never overlap',not (k.start<=p).fillna(False).any())
    b=g[g.dataset!='batch']; x=0; h=0
    for (d,s),q in b.groupby(['dataset','split']):
        w=S[(S.dataset==d)&(S.split==s)]; a=pd.to_datetime(q.start); e=pd.to_datetime(q.end); ok=np.zeros(len(q),bool)
        for r in w.itertuples(): z=pd.Timestamp(r.end) if len(r.end)>10 else pd.Timestamp(r.end+' 23:59:59'); ok|=((a>=pd.Timestamp(r.start))&(e<=z+pd.Timedelta(minutes=1))&((q.unit==r.unit) if d in('utrecht',) else True)).values
        x+=int((~ok).sum())
        for r in S[(S.dataset==d)&(S.split=='held_out_event')].itertuples(): h+=int(((a<=pd.Timestamp(r.end))&(e>=pd.Timestamp(r.start))).sum())
    ck(f'{u}: every segment lies inside its own split',x==0,x); ck(f'{u}: no held-out event inside',h==0,h); m=g[g.dataset=='batch'].merge(S[S.dataset=='batch'][['unit','split']],on='unit',suffixes=('','_s')); ck(f'{u}: batch runs keep their split',(m.split==m.split_s).all(),len(m))
    c=0; n=0; ok=(0,) if u=='short' else (0,1,3)
    for d in('eye2sky','batch','intel','sensorscope','utrecht'):
        q=g[g.dataset==d]
        if d=='utrecht': q=q[q.unit.isin(rng.choice(sorted(q.unit.unique()),10,replace=False))]; T=pq.read_table(O+'utrecht_all_systems/marks.parquet',columns=['time_utc']+sorted(q.unit.unique())).to_pandas()
        else: T=pd.read_parquet(O+d+'/marks.parquet')
        tc={'eye2sky':'time_utc','utrecht':'time_utc','batch':'time_of_day'}.get(d,'time_local'); uc={'batch':'run','intel':'node','sensorscope':'node'}.get(d)
        for (un,ch),r in q.groupby(['unit','channel']):
            Z=T[T[uc].astype(str)==un] if uc else T
            if d=='sensorscope': Z=Z[Z.temperature!=2]
            v=Z[un if d=='utrecht' else ch].values; t=Z[tc].values.astype(str) if d=='batch' else Z[tc].values.astype('datetime64[ms]'); f=(lambda s:s.values.astype(str)) if d=='batch' else (lambda s:pd.to_datetime(s).values.astype('datetime64[ms]')); w=np.r_[0,np.cumsum(~np.isin(v,ok))]; i=np.searchsorted(t,f(r.start)); j=np.searchsorted(t,f(r.end))+1; c+=int((w[j]-w[i]).sum())+int((j-i!=r.n.values).sum()); n+=len(r)
    ck(f'{u}: only allowed marks inside, lengths correct',c==0,f'{n} segments read again'); q=g[g.defects.str.contains('drift')]
    if len(q): ck('drift only where the neighbour is present',(q.neighbour_share>=.8).all(),len(q))
    print(u,'neighbour present in 80 % or more:',{d:f'{(z.neighbour_share>=.8).mean():.0%}' for d,z in g.groupby('dataset')},'| more than 5 % missing:',{d:f'{(z.missing_share>.05).mean():.0%}' for d,z in g.groupby('dataset')})
print('failed',bad)
