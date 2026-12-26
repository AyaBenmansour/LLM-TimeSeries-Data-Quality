"""Search the UNTOUCHED data (after masks) for native patterns that look like each major defect. usage: native_01_scan.py <scratch> eye|utr|bat|int|ssc
The limits below belong to this search, not to the injection protocol. They are fixed for all datasets:
 jump limit = 10 x local step size (robust, 61 samples) and at least 3 resolution steps.
 point : one sample leaves and comes back.   run : 2-10 samples leave and come back.
 step  : a jump after which the 30-sample median stays moved by at least half of the jump.
 noise : 30-sample block whose fast variation is at least 3 x the median of the 41 blocks around it.
 flat  : longest run of identical values.
Outputs test_results/native_scan_<ds>.csv (one row per entity and channel) and test_results/native_candidates_<ds>.csv (every point, run and step, up to 200 per row)."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd,concurrent.futures as cf,warnings; warnings.filterwarnings('ignore')
P='dataset_preparation/'; Z=10.; N=30
def scan(a):
    ds,ent,ch,x,t,brk,res=a; n=len(x); ok=np.isfinite(x); o=dict(ds=ds,entity=ent,channel=ch,n=int(ok.sum()),resolution=res); C=[]
    if ok.sum()<100: return o,C
    d=np.r_[np.nan,np.diff(x)]; d[brk]=np.nan; ad=np.abs(d)
    m=pd.Series(ad).rolling(61,center=True,min_periods=20).median().values*1.4826; lim=np.maximum(Z*m,3*res); lim[~np.isfinite(lim)]=np.inf
    v=x[ok]; q1,q3=np.percentile(v,[25,75]); LG,UG=q1-1.5*(q3-q1),q3+1.5*(q3-q1); o.update(q1=q1,q3=q3,vmin=v.min(),vmax=v.max(),share_outside_fences=np.mean((v<LG)|(v>UG)))
    J=np.flatnonzero(ad>lim); used=set(); cnt=dict(point=0,point_global=0,run=0,step=0); o['jumps']=len(J); cid=np.cumsum(brk)
    for j in J:
        if j in used or j<1: continue
        kind=None
        for L in range(1,11):
            k=j+L
            if k>=n or cid[k]!=cid[j-1] or not np.isfinite(x[j-1:k+1]).all(): break
            if abs(x[k]-x[j-1])<.3*ad[j] and np.all(np.abs(x[j:k]-x[j-1])>.5*ad[j]) and np.all(np.sign(x[j:k]-x[j-1])==np.sign(d[j])):
                kind='point' if L==1 else 'run'; used.update(range(j,k+1)); break
        if kind is None and j>=N and j+N<=n and cid[j-N]==cid[j+N-1]:
            A,B=x[j-N:j],x[j:j+N]
            if np.isfinite(A).all() and np.isfinite(B).all():
                g=np.median(B)-np.median(A)
                if np.sign(g)==np.sign(d[j]) and abs(g)>=.5*ad[j]: kind='step'; L=N
        if kind:
            glob=bool((x[j]<LG)|(x[j]>UG)); cnt[kind]+=1; cnt['point_global']+=kind=='point' and glob
            C.append((ds,ent,ch,kind,str(t[j]),L,round(float(d[j]),3),round(float(x[j-1]),3),round(float(ad[j]/max(m[j],1e-12)),1) if m[j]>0 else np.nan,glob))
    o.update({k:v for k,v in cnt.items()}); o.update({k+'_per10k':1e4*v/o['n'] for k,v in cnt.items()})
    dd=np.diff(x,2); dd[brk[2:]|brk[1:-1]]=np.nan; M=len(dd)//N
    if M>45:
        b=dd[:M*N].reshape(M,N); g=np.isfinite(b).sum(1)>=25; s=np.where(g,np.nanstd(b,axis=1),np.nan)/np.sqrt(6); base=pd.Series(s).rolling(41,center=True,min_periods=15).median().values
        base=np.maximum(base,res/np.sqrt(12)); r=s/base; o['noise_blocks']=int(np.isfinite(r).sum()); o['noise_blocks_3x_share']=float(np.mean(r[np.isfinite(r)]>=3)); o['fast_sd_median']=float(np.nanmedian(s)); o['fast_sd_over_resolution']=o['fast_sd_median']/res
    same=(d==0); e=np.flatnonzero(np.diff(np.r_[0,same.astype(int),0])); a_,b_=e[::2],e[1::2]
    L=b_-a_+1 if len(a_) else np.array([1]); i=int(np.argmax(L)); o['flat_longest']=int(L[i]); 
    if len(a_): o['flat_longest_value']=float(x[a_[i]]); o['flat_longest_start']=str(t[a_[i]-1]); 
    for k in(10,30,60): o[f'flat_share_ge{k}']=float(L[L>=k].sum()/o['n'])
    o['share_at_max']=float(np.mean(v==v.max()))
    return o,C
def eye(S):
    e=pd.read_pickle(S+'/data/eye.pkl'); g=pd.read_csv(P+'exclusions_and_splits/eye_segments.csv',parse_dates=['start','end'])
    for ch,q in g.groupby('channel'):
        k=np.zeros(len(e),bool); br=k.copy()
        for a,b in zip(e.index.get_indexer(q.start),e.index.get_indexer(q.end)): k[a:b+1]=True; br[a]=True
        x=np.where(k,e[ch],np.nan); yield 'eye2sky','OLUOL',ch,x,e.index.values,br,.1
        if ch not in('T','RH'): yield 'eye2sky','OLUOL daylight',ch,np.where(e.SZA<80,x,np.nan),e.index.values,br,.1
def bat(S):
    d=pd.read_parquet(S+'/data/batch.parquet'); d=d[(d.phase=='Operation')&d.normal]; d['r']=d.run.str[:-4].str.replace('Operation/batch_dist_','',regex=False); G=dict(tuple(d.groupby('r')))
    for (r,ch),q in pd.read_csv(P+'exclusions_and_splits/bat_segments.csv').groupby(['entity','channel']):
        g=G[r]; T=g.Time.values; ix={v:i for i,v in enumerate(T)}; k=np.zeros(len(g),bool); br=k.copy()
        for a,b in zip(q.start,q.end): k[ix[a]:ix[b]+1]=True; br[ix[a]]=True
        x=np.where(k,g[ch],np.nan); u=np.unique(np.round(x[k],3)); s=np.diff(u); s=s[s>5e-4]; yield 'batch',r,ch,x,T,br,float(np.round(np.percentile(s,5),3)) if len(s) else 1.
def wsn(S,D):
    d=pd.read_parquet(S+f'/data/{"intel" if D=="int" else "ssc"}.parquet'); tc='s' if D=='int' else 'civ'; g=pd.read_csv(P+f'exclusions_and_splits/{D}_segments.csv',parse_dates=['start','end'])
    for (n,ch),q in g.groupby(['entity','channel']):
        z=d[d.node==n].sort_values(tc).drop_duplicates(tc); 
        if D=='ssc': z=z[~(z[tc].diff().dt.total_seconds()<=10)]
        k=np.zeros(len(z),bool); br=k.copy(); T=z[tc].values
        for a,b in zip(q.start.values,q.end.values): w=(T>=a)&(T<=b); k|=w; br[np.flatnonzero(w)[0]]=True
        yield 'intel' if D=='int' else 'sensorscope',str(n),ch,np.where(k,z[ch],np.nan),T,br,{'temperature':.0098 if D=='int' else .01,'light':.46}[ch]
def utr1(a):
    S,c,T,up=a; import pyarrow.parquet as pq
    r=pq.read_table(S+'/data/utr/raw.parquet',columns=[c])[c].to_numpy(); f=pq.read_table(S+'/data/utr/fil.parquet',columns=[c])[c].to_numpy(); x=np.where((r==f)&up,r,np.nan)
    return scan(('utrecht',c,'P_AC',x,T,np.zeros(len(x),bool),1.))
if __name__=='__main__':
    S,D=sys.argv[1:3]
    with cf.ProcessPoolExecutor(3 if D=='utr' else 5) as ex:
        if D=='utr':
            T=np.load(S+'/data/utr/t.npy').astype('datetime64[s]'); up=np.load(S+'/data/utr/sun.npy')[0]<80; k,K=int(sys.argv[3]),int(sys.argv[4])
            st=sorted(pd.read_csv(P+'test_results/utr_stability_by_system.csv').ID); al=sorted(pd.read_csv(P+'exclusions_and_splits/utr_eligible_days.csv',usecols=['entity']).entity.unique()); ids=(sorted(set(al)-set(st)) if len(sys.argv)>5 else st)[k::K]; R=list(ex.map(utr1,[(S,c,T,up) for c in ids])); D=f'utr{k+100*(len(sys.argv)>5)}'
        else: R=list(ex.map(scan,dict(eye=eye,bat=bat).get(D,lambda S:wsn(S,D))(S),chunksize=2))
    cap=lambda C:C if len(C)<=200 else [C[i] for i in np.random.default_rng(1).choice(len(C),200,False)]
    pd.DataFrame([r[0] for r in R]).to_csv(P+f'test_results/native_scan_{D}.csv',index=False)
    pd.DataFrame([c for r in R for c in cap(r[1])],columns='ds entity channel kind start length jump value_before jump_over_local_step outside_global_fences'.split()).to_csv(P+f'test_results/native_candidates_{D}.csv',index=False); print(D,len(R))
