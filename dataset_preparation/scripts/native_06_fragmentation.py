"""If we cut the series at every suspicious place, how small do the blocks become? usage: native_06_fragmentation.py <scratch> eye|bat|int|ssc | utr k K
Reads data only. Four policies, same series:
 A gaps    : cut only where the record itself stops (missing value or time gap).
 B proven  : A + cut at cells with positive evidence of a fault or of a non-original value (flag, fault code, author repair, interpolated second, logged maintenance).
 C all     : B + cut at every unexplained point, run or step found by native_01_scan.py.
 D keep    : time order kept; a hole of up to 10 proven cells does not end a block (block lengths only, no value is changed; make_windows.py also splits at invalid cells); unexplained jumps STAY in and are only listed.
block50 = length of the block in which the median sample lies. w100/w300/w1000 = non-overlapping windows that fit.
For D, 300-sample windows: share holding at least one unexplained place, and share that still offers 100 consecutive samples at least 10 samples away from any of them."""
NM_=dict(eye='eye2sky',utr='utrecht',bat='batch',int='intel',ssc='sensorscope')
import sys,site,os; sys.path.append(site.getusersitepackages()); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd,concurrent.futures as cf; from native_01_scan import scan
P='dataset_preparation/'; H=10
def runs(c): e=np.flatnonzero(np.diff(np.r_[0,np.asarray(c).astype(np.int8),0])); return e[::2],e[1::2]
def blocks(ok,cut):                      # cut[i] = a new block starts at i
    s,e=runs(ok); c=np.flatnonzero(cut); L=[];S=[]
    for a,b in zip(s,e):
        q=c[np.searchsorted(c,a+1):np.searchsorted(c,b)]; p=np.r_[a,q,b]; S+=list(p[:-1]); L+=list(np.diff(p))
    return np.array(S,int),np.array(L,int)
def stat(L,pre):
    if not len(L): return {f'{pre}_{k}':0 for k in('n','blocks','block50','max','w100','w300','w1000')}
    l=np.sort(L)[::-1]; return {f'{pre}_n':int(l.sum()),f'{pre}_blocks':len(l),f'{pre}_block50':int(l[np.searchsorted(np.cumsum(l),l.sum()/2)]),f'{pre}_max':int(l[0]),**{f'{pre}_w{w}':int((l//w).sum()) for w in(100,300,1000)}}
def one(a):
    ds,ent,ch,x,t,brk,bad,res=a; fin=np.isfinite(x); ok=fin&~bad; y=np.where(ok,x,np.nan); sb=brk.copy(); o,C=scan((ds,ent,ch,y,t,sb,res)); ix={str(v):i for i,v in enumerate(t)}; sus=np.zeros(len(x),bool); cut=brk.copy()
    for c in C:
        i=ix[c[4]]
        if c[3]=='step': cut[i]=True; sus[i]=True
        else: sus[i:i+c[5]]=True
    r=dict(ds=ds,entity=ent,channel=ch,unexplained=len(C)); r.update(stat(blocks(fin,brk)[1],'A')); r.update(stat(blocks(ok,brk)[1],'B'))
    pt=np.zeros(len(x),bool)
    for c in C:
        if c[3]!='step': pt[ix[c[4]]:ix[c[4]]+c[5]]=True
    r.update(stat(blocks(ok&~pt,cut)[1],'C'))
    k=ok.copy(); s,e=runs(~ok); cb=np.cumsum(brk)
    for i,j in zip(s,e):
        if i>0 and j<len(x) and j-i<=H and cb[i-1]==cb[j]: k[i:j]=True
    S,L=blocks(k,brk); r.update(stat(L,'D')); tot=w=f=miss=0; near=np.convolve(sus,np.ones(2*10+1),'same')>0
    for s_,l in zip(S,L):
        for i in range(s_,s_+l-299,300):
            tot+=1; w+=sus[i:i+300].any(); a_,b_=runs(~near[i:i+300]); f+=len(a_)>0 and (b_-a_).max()>=100; miss+=(~ok[i:i+300]).sum()
    r.update(D_w300_with_unexplained=int(w),D_w300_free100=int(f),D_missing_share=miss/max(300*tot,1)); return r,[(ds,ent,ch,c[3],c[4],c[5],c[6]) for c in C]
def eye(S):
    e=pd.read_pickle(S+'/data/eye.pkl'); t=e.index; X=pd.read_csv(P+'exclusions_and_splits/exclusions_eye2sky.csv'); X=X[~X.reason.str.startswith('ambiguous')]
    for ch in('GHI','DNI','DHI','GTI_30_180','T','RH'):
        bad=~((e[ch+'_flag']==0)&np.isfinite(e[ch+'_f'])&(e[ch]==e[ch+'_f'])).values
        for q in X.itertuples():
            if q.channel=='all' or ch in q.channel.split(','): bad|=np.asarray((t>=q.start)&(t<=q.end))
        x=e[ch].values.astype(float); sun=ch not in('T','RH')
        if sun: x=np.where(e.SZA<80,x,np.nan)
        yield 'eye2sky','OLUOL',ch,x,t.values,np.zeros(len(t),bool),bad,.1
def bat(S):
    d=pd.read_parquet(S+'/data/batch.parquet'); d=d[(d.phase=='Operation')&d.normal]; d['r']=d.run.str[:-4].str.replace('Operation/batch_dist_','',regex=False); X=pd.read_csv(P+'exclusions_and_splits/exclusions_batch.csv')
    for r,g in d.groupby('r'):
        if 'binary' in r: continue
        s=g.sec.values; brk=np.r_[True,np.diff(s)!=1]; keep=~g.Time.duplicated().values
        for ch in 'T701 T702 T703 T704 T705 T706 T708 T709 T711 T712 FT703 FT704 PDI702 PY23'.split():
            x=g[ch].values.astype(float); bad=g.flag.values!=0
            if ch[:2]=='FT':
                for q in X[(X.entity==r)&X.channel.str.contains(ch)].itertuples():
                    try: bad=bad|((s>=pd.Timedelta(q.start).total_seconds())&(s<=pd.Timedelta(q.end).total_seconds()))
                    except Exception: bad=np.ones(len(s),bool)
            u=np.unique(np.round(x[np.isfinite(x)&~bad],3)); v=np.diff(u); v=v[v>5e-4]; yield 'batch',r,ch,x[keep],g.Time.values[keep],brk[keep],bad[keep],float(np.round(np.percentile(v,5),3)) if len(v) else 1.
def wsn(S,D):
    d=pd.read_parquet(S+f'/data/{"intel" if D=="int" else "ssc"}.parquet'); tc='s' if D=='int' else 'civ'; X=pd.read_csv(P+f'exclusions_and_splits/exclusions_{NM_[D]}.csv')
    for n,g in d.groupby('node'):
        g=g.sort_values(tc).drop_duplicates(tc); dt=g[tc].diff().dt.total_seconds()
        if D=='ssc': g=g[~(dt<=10)]; dt=g[tc].diff().dt.total_seconds()
        brk=(dt.fillna(1e9)>(150 if D=='int' else 300)).values; t=g[tc]
        if D=='int': bad=((t>='2004-03-02')&(t<'2004-03-03')).values
        else:
            bad=~g.ok.values; q0=X[(X.entity.astype(str)==str(n))&~X.reason.str.contains('near-dup|likely native|unresolved')]
            for q in q0.itertuples(): bad|=((t>=pd.Timestamp(q.start))&(t<=pd.Timestamp(q.end))).values
        yield 'intel' if D=='int' else 'sensorscope',str(n),'temperature',g.temperature.values,t.values,brk,bad,.0098 if D=='int' else .01
def utr(a):
    S,c=a; import pyarrow.parquet as pq
    T=np.load(S+'/data/utr/t.npy').astype('datetime64[s]'); up=np.load(S+'/data/utr/sun.npy',mmap_mode='r')[0]<80
    r=pq.read_table(S+'/data/utr/raw.parquet',columns=[c])[c].to_numpy().astype(float); f=pq.read_table(S+'/data/utr/fil.parquet',columns=[c])[c].to_numpy(); return one(('utrecht',c,'P_AC',np.where(up,r,np.nan),T,np.zeros(len(r),bool),~(r==f),1.))
if __name__=='__main__':
    S,D=sys.argv[1:3]
    if D=='utr':
        k,K=int(sys.argv[3]),int(sys.argv[4]); ids=sorted(pd.read_csv(P+'exclusions_and_splits/utr_eligible_days.csv',usecols=['entity']).entity.unique())[k::K]; D=f'utr{k}'
        with cf.ProcessPoolExecutor(3) as ex: R=list(ex.map(utr,[(S,c) for c in ids]))
    else:
        with cf.ProcessPoolExecutor(3) as ex: R=list(ex.map(one,dict(eye=eye,bat=bat).get(D,lambda S:wsn(S,D))(S),chunksize=1))
    pd.DataFrame([r[0] for r in R]).to_csv(P+f'test_results/fragmentation_{D}.csv',index=False)
    pd.DataFrame([c for r in R for c in r[1]],columns='ds entity channel kind start length jump'.split()).to_parquet(S+f'/data/cand_{D}.parquet'); print(D,len(R))
