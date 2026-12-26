"""How much of each sensor is free of native look-alikes? usage: native_04_quiet_windows.py <scratch> eye|bat|int|ssc | utr k K
Non-overlapping windows of 100 and 300 consecutive accepted samples (batch: interpolated seconds may split runs, so counts are of unbroken windows).
quiet  = no point, run or step candidate of native_01_scan.py inside.
smooth = quiet and, for irradiance and PV power, fast variation below 0.5 % of the window median and median above 5 % of the channel's 99th percentile (clear or steady sky).
unit   = day (Eye2Sky, Utrecht, Intel, SensorScope) or run (batch)."""
import sys,site,os; sys.path.append(site.getusersitepackages()); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd,concurrent.futures as cf; from native_01_scan import scan,eye,bat,wsn
P='dataset_preparation/'
def q(a):
    ds,ent,ch,x,t,brk,res=a; _,C=scan(a); n=len(x); bad=np.zeros(n,bool)
    if C:
        ix={str(v):i for i,v in enumerate(t)}
        for c in C: bad[ix[c[4]]:ix[c[4]]+(1 if c[3]=='step' else c[5]+1)]=True
    ok=np.isfinite(x); cid=np.cumsum(brk); key=np.where(ok,cid,-1); e=np.r_[0,np.flatnonzero(np.diff(key))+1,n]; sky=ch in('GHI','DNI','DHI','GTI_30_180','P_AC'); p99=np.nanpercentile(x,99) if ok.any() else np.nan; o=dict(ds=ds,entity=ent,channel=ch,samples=int(ok.sum()))
    for W in(100,300):
        tot=qu=sm=0; U=set()
        for a_,b_ in zip(e[:-1],e[1:]):
            if key[a_]<0: continue
            for i in range(a_,b_-W+1,W):
                tot+=1
                if bad[i:i+W].any(): continue
                qu+=1; w=x[i:i+W]; good=True
                if sky: md=np.median(w); good=md>.05*p99 and np.std(np.diff(w,2))/6**.5<.005*md
                if good: sm+=1; U.add(ent if ds=='batch' else str(t[i])[:10])
        o.update({f'windows{W}':tot,f'quiet{W}':qu,f'smooth{W}':sm,f'units{W}':len(U)})
    return o
def one(a):
    S,c,T,up=a; import pyarrow.parquet as pq
    r=pq.read_table(S+'/data/utr/raw.parquet',columns=[c])[c].to_numpy(); f=pq.read_table(S+'/data/utr/fil.parquet',columns=[c])[c].to_numpy(); return q(('utrecht',c,'P_AC',np.where((r==f)&up,r,np.nan),T,np.zeros(len(r),bool),1.))
if __name__=='__main__':
    S,D=sys.argv[1:3]
    with cf.ProcessPoolExecutor(3) as ex:
        if D=='utr':
            k,K=int(sys.argv[3]),int(sys.argv[4]); T=np.load(S+'/data/utr/t.npy').astype('datetime64[s]'); up=np.load(S+'/data/utr/sun.npy')[0]<80; ids=sorted(pd.read_csv(P+'exclusions_and_splits/utr_eligible_days.csv',usecols=['entity']).entity.unique())[k::K]; R=list(ex.map(one,[(S,c,T,up) for c in ids])); D=f'utr{k}'
        else: R=list(ex.map(q,(a for a in dict(eye=eye,bat=bat).get(D,lambda S:wsn(S,D))(S) if not(a[0]=='eye2sky' and a[2] not in('T','RH') and 'day' not in a[1])),chunksize=2))
    pd.DataFrame(R).to_csv(P+f'test_results/quiet_windows_{D}.csv',index=False); print(D,len(R))
