"""Utrecht: near-constant stretches that exact-equality filters miss. usage: native_05_utr_plateaus.py <scratch> k K
Accepted daylight cells only. A 20-minute window counts when all 20 values exist and max-min is small against the system's 99.9th percentile (P):
 clip  : range < 0.5 % of P and median > 85 % of P   -> looks like inverter clipping
 hold  : range < 0.05 % of P and median between 5 and 85 % of P -> looks like a held reading (steady sky seldom does this)"""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd,concurrent.futures as cf; P='dataset_preparation/'
def one(a):
    S,c=a; import pyarrow.parquet as pq
    r=pq.read_table(S+'/data/utr/raw.parquet',columns=[c])[c].to_numpy(); f=pq.read_table(S+'/data/utr/fil.parquet',columns=[c])[c].to_numpy(); up=np.load(S+'/data/utr/sun.npy',mmap_mode='r')[0]<80
    x=pd.Series(np.where((r==f)&up,r,np.nan)); p=np.nanpercentile(x,99.9); R=x.rolling(20,min_periods=20); g=(R.max()-R.min()).values/p; m=R.median().values/p; t=np.load(S+'/data/utr/t.npy',mmap_mode='r').astype('datetime64[s]'); day=t.astype('datetime64[D]')
    c1=(g<.005)&(m>.85); c2=(g<.0005)&(m>.05)&(m<=.85); lv=m[c1]
    return dict(entity=c,P999=round(p,1),days_with_data=len(np.unique(day[x.notna().values])),clip_days=len(np.unique(day[c1])),clip_level_sd=round(float(np.std(lv)),4) if c1.any() else np.nan,hold_windows=int(c2.sum()),hold_days=len(np.unique(day[c2])))
if __name__=='__main__':
    S,k,K=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); ids=sorted(pd.read_csv(P+'exclusions_and_splits/utr_eligible_days.csv',usecols=['entity']).entity.unique())[k::K]
    with cf.ProcessPoolExecutor(4) as ex: pd.DataFrame(ex.map(one,[(S,c) for c in ids])).to_csv(P+f'test_results/utr_plateaus_{k}.csv',index=False)
