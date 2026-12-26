"""How often does UNTOUCHED data already look like a drift, a scaling or a bias that starts inside the window? usage: native_08_drift_scaling_lookalikes.py <scratch>
Windows without overlap, at least 80 % of samples present. S = median standard deviation of the windows of that series.
drift   : least-squares trend over the window, first to last sample, is at least 2 S.
scaling : after removing the trend, one half varies at least 2 times as much as the other.
bias    : the 30-sample medians on both sides of some point differ by at least 2 S AND most (>= 80 %) of that change happens within 2 samples (abrupt).
"alone" = the series; "with neighbour" = series minus neighbour, same S. The limits 2 S and 2 times are examples for this check, not protocol values.
Limit-free numbers: drift_p95 = trend (sensor units) that only 5 % of untouched windows exceed; gain_p95 = change of amplitude between the two halves (factor) that only 5 % exceed; with neighbour = the neighbour's own change is divided out."""
import sys,site,os; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd; S=sys.argv[1]; P='dataset_preparation/'
def feats(x,ref,W,name):
    n=len(x)//W; X=x[:n*W].reshape(n,W); D=(x-ref)[:n*W].reshape(n,W); ok=(np.isfinite(X).mean(1)>=.8)&(np.isfinite(D).mean(1)>=.8); X,D=X[ok],D[ok]
    if len(X)<8: return None
    s=np.median(np.nanstd(X,axis=1)); o=dict(series=name,window=W,windows=len(X),S=round(float(s),3))
    for nm,Z in(('alone',X),('with_neighbour',D)):
        t=np.linspace(0,1,W); M=np.isfinite(Z); m=M.sum(1); Y=np.where(M,Z,0); tm=(M*t).sum(1)/m; ym=Y.sum(1)/m; b=((M*(t-tm[:,None]))*(Y-ym[:,None])).sum(1)/((M*(t-tm[:,None])**2).sum(1)); o['drift_'+nm]=np.mean(np.abs(b)>=2*s); o['drift_p95_'+nm]=np.percentile(np.abs(b),95)
        R=Z-(ym[:,None]+b[:,None]*(t-tm[:,None])); a,c=np.nanstd(R[:,:W//2],axis=1),np.nanstd(R[:,W//2:],axis=1); q=np.maximum(a,c)/np.maximum(np.minimum(a,c),1e-9); o['scaling_'+nm]=np.mean(q>=2)
        hit=0
        for z in Z:
            c1=pd.Series(z).rolling(30,min_periods=20).median().values; bef=c1[29:-31]; aft=c1[60:]; k=min(len(bef),len(aft)); d=aft[:k]-bef[:k]; j=np.arange(29,29+k); st=np.abs(z[np.minimum(j+2,W-1)]-z[j]); hit+=bool(np.any((np.abs(d)>=2*s)&(st>=.8*np.abs(d))))
        o['bias_'+nm]=hit/len(Z)
    h=lambda Z:np.nanstd(Z[:,W//2:],axis=1)/np.maximum(np.nanstd(Z[:,:W//2],axis=1),1e-9)
    g=np.abs(np.log(np.maximum(h(X),1e-9))); N=(X-D); w=np.abs(np.log(np.maximum(h(X),1e-9)/np.maximum(h(N),1e-9))); o['gain_p95_alone']=np.exp(np.nanpercentile(g,95)); o['gain_p95_with_neighbour']=np.exp(np.nanpercentile(w,95)); return o
R=[]
import h5py; e=pd.read_pickle(S+'/data/eye.pkl'); f=h5py.File(S+'/eye2sky_dl/olwin/data/OLWIN.flagged.nc','r'); ix=pd.to_datetime(f['time'][:],unit='s')
for ch in('T','GHI'):
    x=np.where(e[ch+'_flag']==0,e[ch],np.nan); r=pd.Series(np.where(f[ch][:]==-999,np.nan,f[ch][:]),ix).reindex(e.index).values
    if ch=='GHI': x=np.where(e.SZA<80,x,np.nan)
    for W in((300,4320) if ch=='T' else (300,)): R.append(feats(x,r,W,'Eye2Sky '+ch))
import pyarrow.parquet as pq; st=pd.read_csv(P+'test_results/utr_system_eligibility.csv'); c0=[c for c in st.columns if st[c].astype(str).str.startswith('ID').all()][0]; ids=list(st[st.gain_clock_class=='stable'][c0])[:16]; up=np.load(S+'/data/utr/sun.npy',mmap_mode='r')[0]<80; A=[]
T=pq.read_table(S+'/data/utr/raw.parquet',columns=ids); F=pq.read_table(S+'/data/utr/fil.parquet',columns=ids)
for c in ids: r,fl=T[c].to_numpy().astype(float),F[c].to_numpy().astype(float); A.append(np.where((r==fl)&up,r,np.nan)/np.nanpercentile(r,99.5))
A=np.array(A)[:,:1000000]; Q=[]
for i in range(6): Q.append(feats(A[i],np.nanmedian(np.delete(A,i,0),axis=0),300,'Utrecht P_AC '+ids[i]))
R+=Q
for D,tc,step,nodes in(('ssc','civ','2min',(2,7,17,29)),('intel','s','30s',(22,23,45))):
    d=pd.read_parquet(S+f'/data/{D}.parquet'); d=d[d.temperature.notna()]
    if D=='ssc': d=d[d.ok]
    G=d.pivot_table(index=d[tc].dt.round(step),columns='node',values='temperature',aggfunc='median').asfreq(step)
    if D=='intel': G=G[G.index>='2004-03-03'].interpolate(limit=3)
    for n in nodes:
        ref=G.drop(columns=n).median(axis=1).values
        for W in((300,2160) if D=='ssc' else (300,)): R.append(feats(G[n].values,ref,W,f'{D} {n}'))
b=pd.read_parquet(S+'/data/batch.parquet',columns=['run','phase','normal','flag','T703','T709','T711','T712']); b=b[(b.phase=='Operation')&b.normal&~b.run.str.contains('binary')]
for u,v in(('T703','T709'),('T711','T712')):
    q=[]
    for _,g in b.groupby('run'):
        k=len(g)//300*300; q.append(np.where(g.flag.values[:k,None]==0,g[[u,v]].values[:k],np.nan))
    q=np.vstack(q); R.append(feats(q[:,0],q[:,1],300,f'batch {u} vs {v}'))
R=pd.DataFrame([r for r in R if r]); 
for c in R.columns[4:]: R[c]=R[c].round(3)
R.to_csv(P+'test_results/drift_scaling_lookalikes.csv',index=False); print(R.to_string())
