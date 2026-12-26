"""Do reconstructed values change what a long defect looks like? usage: native_11_reconstruction_effect.py <scratch>
Test on stretches that are fully recorded: hide cells in the native pattern, rebuild them by linear interpolation as the publisher did, compare with the recorded values.
Batch: single seconds, every 75th / 10th / 2nd. Eye2Sky sunlight: holes of the native cleaning lengths, one per 300-minute daylight window.
Reported per 300-sample window: change of mean, change of fitted trend over the window, change of point-to-point roughness, error at the rebuilt cells. Reads data only."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd
S=sys.argv[1]; P='dataset_preparation/test_results/'; N=300; rng=np.random.default_rng(0); tt=np.arange(N)-(N-1)/2
def runs(c): e=np.flatnonzero(np.diff(np.r_[0,np.asarray(c).astype(np.int8),0])); return e[::2],e[1::2]
def cmp(x,h):
    y=x.copy(); i=np.arange(N); y[h]=np.interp(i[h],i[~h],x[~h]); tr=lambda z:(tt@z)/(tt@tt)*N; r=lambda z:np.std(np.diff(z))
    return abs(y.mean()-x.mean()),abs(tr(y)-tr(x)),r(y)/r(x) if r(x)>0 else np.nan,np.abs(y-x)[h].max()
R=[]
d=pd.read_parquet(S+'/data/batch.parquet'); d=d[(d.phase=='Operation')&d.normal&~d.run.str.contains('binary')]
z=d.groupby('run').flag.agg(lambda f:(f!=0).mean()); z.rename('interpolated_share').reset_index().to_csv(P+'bat_interpolated_share_by_run.csv',index=False); print(z.describe(percentiles=[.1,.5,.9]).round(4).to_dict()); print(z[z>.05].round(3).to_dict())
W=[]
for r,g in d.groupby('run'):
    s=g.sec.values; ok=(g.flag.values==0)&np.r_[False,np.diff(s)==1]
    for a,b in zip(*runs(ok)):
        for i in range(a,b-N+1,N): W.append(g.iloc[i:i+N])
print('batch windows',len(W),'runs',len({w.run.iloc[0] for w in W}))
for ch in 'T701 T702 T703 T704 T705 T706 T708 T709 T711 T712 FT703 FT704 PDI702 PY23'.split():
    for k in (75,10,2):
        h=np.zeros(N,bool); h[k//2+1:N-1:k]=True; q=np.array([cmp(w[ch].values.astype(float),h) for w in W if np.isfinite(w[ch]).all()])
        R.append(('batch',ch,f'1 in {k}',len(q),*np.percentile(q[:,0],[50,99]),*np.percentile(q[:,1],[50,99]),*np.nanpercentile(q[:,2],[5,50]),*np.percentile(q[:,3],[50,99])))
e=pd.read_pickle(S+'/data/eye.pkl')
for ch in ('GHI','DNI','DHI','GTI_30_180'):
    a,b=runs((e[ch+'_flag'].fillna(0).astype(int).values&1024)>0); L=b-a; ok=((e[ch+'_flag']==0)&np.isfinite(e[ch])&(e.SZA<80)).values; x=e[ch].values.astype(float); q=[]
    for s,t in zip(*runs(ok)):
        for i in range(s,t-N+1,N):
            l=int(rng.choice(L)); p=int(rng.integers(20,N-20-l)); h=np.zeros(N,bool); h[p:p+l]=True; q.append(cmp(x[i:i+N],h))
    q=np.array(q); R.append(('eye2sky',ch,f'one hole, {L.min()}-{L.max()} min (median {int(np.median(L))}, {len(L)} native holes)',len(q),*np.percentile(q[:,0],[50,99]),*np.percentile(q[:,1],[50,99]),*np.nanpercentile(q[:,2],[5,50]),*np.percentile(q[:,3],[50,99])))
o=pd.DataFrame(R,columns='dataset channel pattern windows mean_change_p50 mean_change_p99 trend_change_p50 trend_change_p99 roughness_ratio_p5 roughness_ratio_p50 worst_cell_error_p50 worst_cell_error_p99'.split()); o.to_csv(P+'reconstruction_effect.csv',index=False); print(o.round(4).to_string())
