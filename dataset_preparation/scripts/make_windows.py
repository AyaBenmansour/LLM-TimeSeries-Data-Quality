"""Stretches from which windows may be drawn, following the reconstruction policy of README_PHASE1_INVESTIGATION.md. No recorded or rebuilt value is ever turned into a gap.
usage: make_windows.py <scratch> eye|bat|int|ssc | utr k K | utrjoin.  Needs the candidate lists written by native_06_fragmentation.py.
Every cell is one of: recorded | rebuilt (interpolated by the publisher, isolated or few minutes) | native gap (nothing recorded) | rejected (fault code, failed flag, changed or hand-repaired value, maintenance).
exclusions_and_splits/short_<ds>.csv : split around everything that is not recorded. For spike, glitch, burst, noise, flat lines, missing, timestamps.
exclusions_and_splits/long_<ds>.csv  : chronology kept. Rebuilt cells keep their value, native gaps stay gaps, holes of up to 10 cells do not split; rejected cells always split. For drift, bias, scaling.
exclusions_and_splits/unexplained_places_<dataset>.csv : unexplained places left in. All files are for the team only, never shown to the model. Blocks have at least 100 samples."""
NM_=dict(eye='eye2sky',utr='utrecht',bat='batch',int='intel',ssc='sensorscope')
import sys,site,os,glob; sys.path.append(site.getusersitepackages()); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd,concurrent.futures as cf; import native_06_fragmentation as F
P='dataset_preparation/exclusions_and_splits/'; COL='use entity channel start end n rebuilt native_gap'.split()
def seg(ent,ch,x,t,brk,bad,reb,gap):
    ok=np.isfinite(x)&~bad; rej=~ok&~reb&~gap; k=ok.copy(); cb=np.cumsum(brk); cr=np.r_[0,np.cumsum(rej)]; R=[]
    for i,j in zip(*F.runs(~ok)):
        if i>0 and j<len(x) and j-i<=F.H and cb[i-1]==cb[j] and cr[j]==cr[i]: k[i:j]=True
    a,b=(np.r_[0,np.cumsum(m)] for m in(reb&~ok,gap&~ok&~reb))
    for u,m in(('short',ok),('long',k)): R+=[(u,ent,ch,str(t[s])[:19],str(t[s+l-1])[:19],int(l),int(a[s+l]-a[s]),int(b[s+l]-b[s])) for s,l in zip(*F.blocks(m,brk)) if l>=100]
    return R
def cells(S,D):
    if D=='eye': e=pd.read_pickle(S+'/data/eye.pkl')
    if D=='bat': d=pd.read_parquet(S+'/data/batch.parquet'); d=d[(d.phase=='Operation')&d.normal]; d['r']=d.run.str[:-4].str.replace('Operation/batch_dist_','',regex=False); fl={r:(g.flag.values!=0)[~g.Time.duplicated().values] for r,g in d.groupby('r')}
    for ds,ent,ch,x,t,brk,bad,res in dict(eye=F.eye,bat=F.bat).get(D,lambda S:F.wsn(S,D))(S):
        reb=np.zeros(len(x),bool); gap=np.isnan(x)
        if D=='eye': reb=(e[ch+'_flag'].fillna(0).astype(int)==1024).values&np.isfinite(x); gap=np.isnan(e[ch].values)&np.isnan(e[ch+'_f'].values)
        if D=='bat': reb=fl[ent]&np.isfinite(x)
        yield ent,ch,x,t,brk,bad,reb,gap
def utr(a):
    S,c=a; import pyarrow.parquet as pq
    T=np.load(S+'/data/utr/t.npy').astype('datetime64[s]'); up=np.load(S+'/data/utr/sun.npy',mmap_mode='r')[0]<80; r=pq.read_table(S+'/data/utr/raw.parquet',columns=[c])[c].to_numpy().astype(float); f=pq.read_table(S+'/data/utr/fil.parquet',columns=[c])[c].to_numpy()
    return seg(c,'P_AC',np.where(up,r,np.nan),T,np.zeros(len(r),bool),~(r==f),np.zeros(len(r),bool),np.isnan(r)&up)
if __name__=='__main__':
    S,D=sys.argv[1:3]
    if D=='utr':
        k,K=int(sys.argv[3]),int(sys.argv[4]); ids=sorted(pd.read_csv(P+'utr_eligible_days.csv',usecols=['entity']).entity.unique())[k::K]
        with cf.ProcessPoolExecutor(3) as ex: R=[s for q in ex.map(utr,[(S,c) for c in ids]) for s in q]
        pd.DataFrame(R,columns=COL).to_parquet(S+f'/data/win{k}.parquet'); print(D,k,len(ids),len(R)); sys.exit()
    if D=='utrjoin': G=pd.concat(pd.read_parquet(f) for f in glob.glob(S+'/data/win?.parquet')).sort_values(['entity','start']); C=pd.concat(pd.read_parquet(f) for f in glob.glob(S+'/data/cand_utr*.parquet')).drop_duplicates(['entity','kind','start']); D,z='utr','.gz'
    else: G=pd.DataFrame([s for a in cells(S,D) for s in seg(*a)],columns=COL); C=pd.read_parquet(S+f'/data/cand_{D}.parquet'); z=''
    C.drop(columns='ds').to_csv(P+f'unexplained_places_{NM_[D]}.csv{z}',index=False)
    for u,g in G.groupby('use'): g.drop(columns='use').to_csv(P+f'{u}_{D}.csv{z}',index=False); print(D,u,'stretches',len(g),'samples',g.n.sum(),'rebuilt',g.rebuilt.sum(),'native gap',g.native_gap.sum(),'entities',g.entity.nunique(),*(f'w{w} {(g.n//w).sum()}' for w in(100,300,1000)))
