"""Which companion sensor should be shown for drift, bias and scaling? usage: native_09_companions.py <scratch> eye|utr|bat|wsn
Untouched data, windows of 300 samples (Eye2Sky T also 3 days). For each target and candidate: fit target = a + b*companion on the whole series (batch: per run), take the residual.
gap_p95 = trend of the residual over the window that only 5 % of windows exceed, in sensor units: a drift must be larger to stand out. alone_p95 = same without companion.
kept = gap_p95/alone_p95 (small = helpful companion). level_sd = standard deviation of the window means of the residual: a whole-window bias must be clearly larger."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd; S,D=sys.argv[1:3]; P='dataset_preparation/'
def win(z,W): n=len(z)//W; Z=z[:n*W].reshape(n,W); return Z[np.isfinite(Z).mean(1)>=.8]
def trend(Z):
    t=np.linspace(0,1,Z.shape[1]); M=np.isfinite(Z); m=M.sum(1); Y=np.where(M,Z,0); tm=(M*t).sum(1)/m; T=t-tm[:,None]; return np.abs(((M*T)*(Y-(Y.sum(1)/m)[:,None])).sum(1)/(M*T**2).sum(1))
def fit(x,C):
    C=np.atleast_2d(C); ok=np.isfinite(x)&np.isfinite(C).all(0)
    if ok.sum()<200: return np.full(len(x),np.nan)
    A=np.c_[np.ones(ok.sum()),C[:,ok].T]; b=np.linalg.lstsq(A,x[ok],rcond=None)[0]; r=np.full(len(x),np.nan); r[ok]=x[ok]-A@b; return r
R=[]
def add(t,c,kind,parts,W=300):          # parts = list of (x, companions) pieces fitted separately
    A=[];B=[]
    for x,C in parts:
        r=fit(x,C); both=np.where(np.isfinite(r),x,np.nan); A.append(win(both,W)); B.append(win(r,W))
    A,B=np.vstack(A),np.vstack(B)
    if len(B)<20: return
    a,b=np.percentile(trend(A),95),np.percentile(trend(B),95); R.append(dict(dataset=D,target=t,companion=c,kind=kind,window=W,windows=len(B),alone_p95=round(a,3),gap_p95=round(b,3),kept=round(b/a,3),level_sd=round(float(np.std(np.nanmean(B,axis=1))),3)))
if D=='eye':
    import h5py; e=pd.read_pickle(S+'/data/eye.pkl'); f=h5py.File(S+'/eye2sky_dl/olwin/data/OLWIN.flagged.nc','r'); ix=pd.to_datetime(f['time'][:],unit='s'); up=(e.SZA<80).values
    X={v:np.where(e[v+'_flag']==0,e[v],np.nan) for v in('GHI','DNI','DHI','GTI_30_180','T','RH')}; N={v:pd.Series(np.where(f[v][:]==-999,np.nan,f[v][:]),ix).reindex(e.index).values for v in('GHI','DNI','DHI','T','RH')}
    for v in('GHI','DNI','DHI','GTI_30_180'): X[v]=np.where(up,X[v],np.nan)
    cz=np.cos(np.radians(e.SZA.values))
    for v in N: add(v,'same sensor, 2nd station','neighbour',[(X[v],N[v])])
    add('T','same sensor, 2nd station','neighbour',[(X['T'],N['T'])],4320); add('T','RH','related',[(X['T'],X['RH'])]); add('T','GHI','related',[(X['T'],X['GHI'])]); add('RH','T','related',[(X['RH'],X['T'])])
    add('GHI','DNI and DHI (GHI = DNI cos z + DHI)','related',[(X['GHI'],X['DNI']*cz+X['DHI'])]); add('GTI_30_180','GHI','related',[(X['GTI_30_180'],X['GHI'])]); add('GHI','GTI_30_180','related',[(X['GHI'],X['GTI_30_180'])]); add('GTI_30_180','GHI, DNI, DHI','related',[(X['GTI_30_180'],np.array([X['GHI'],X['DNI'],X['DHI']]))])
if D=='utr':
    import pyarrow.parquet as pq; st=pd.read_csv(P+'test_results/utr_system_eligibility.csv'); c0=[c for c in st.columns if st[c].astype(str).str.startswith('ID').all()][0]; ids=list(st[st.gain_clock_class=='stable'][c0])[:24]; up=np.load(S+'/data/utr/sun.npy',mmap_mode='r')[0]<80; T=pq.read_table(S+'/data/utr/raw.parquet',columns=ids); F=pq.read_table(S+'/data/utr/fil.parquet',columns=ids); A=[]
    for c in ids: r,g=T[c].to_numpy().astype(float),F[c].to_numpy().astype(float); A.append((np.where((r==g)&up,r,np.nan)/np.nanpercentile(r,99.5))[:1000000])
    A=np.array(A)
    for i in range(6):
        o=np.delete(A,i,0); s=np.array([pd.Series(A[i][::7]).corr(pd.Series(q[::7])) for q in o]); k=np.argsort(-s); add(ids[i],'best single system','neighbour',[(A[i],o[k[0]])]); add(ids[i],'3 best systems','neighbour',[(A[i],o[k[:3]])]); add(ids[i],'median of 23 systems','neighbour',[(A[i],np.nanmedian(o,axis=0))])
if D=='bat':
    V='T701 T702 T703 T704 T705 T706 T708 T709 T711 T712 PDI702 PY23 FT703 FT704'.split(); b=pd.read_parquet(S+'/data/batch.parquet',columns=['run','phase','normal','flag','A_H701','A_P701']+V); b=b[(b.phase=='Operation')&b.normal&~b.run.str.contains('binary')]; G=[np.where(g.flag.values[:,None]==0,g[V+['A_H701','A_P701']].values.astype(float),np.nan).T for _,g in b.groupby('run')]; U=V+['A_H701','A_P701']
    for i,v in enumerate(V):
        for j,c in enumerate(U):
            if i!=j: add(v,c,'neighbour' if v[0]==c[0]=='T' else 'related',[(g[i],g[j]) for g in G])
if D=='wsn':
    for K,tc,step,nodes in(('ssc','civ','2min',(2,7,17,29)),('intel','s','30s',(22,23,45))):
        d=pd.read_parquet(S+f'/data/{K}.parquet'); d=d[d.temperature.notna()]; d=d[d.ok] if K=='ssc' else d[d.s>='2004-03-03']; d['k']=d[tc].dt.round(step); pv=lambda c:d.pivot_table(index='k',columns='node',values=c,aggfunc='median').asfreq(step).interpolate(limit=3); G=pv('temperature'); H=pv('RH'); Z=pv('Ts') if K=='ssc' else None
        for n in nodes:
            x=G[n].values
            for m in G.columns:
                if m!=n: add(f'{K} {n}',f'node {m}','neighbour',[(x,G[m].reindex(G.index).values)])
            add(f'{K} {n}','median of other nodes','neighbour',[(x,G.drop(columns=n).median(axis=1).values)]); add(f'{K} {n}','own humidity','related',[(x,H[n].values)])
            if Z is not None: add(f'{K} {n}','own surface temperature','related',[(x,Z[n].values)])
R=pd.DataFrame(R); R.to_csv(P+f'test_results/companions_{D}.csv',index=False); print(R.sort_values(['target','window','kept']).groupby(['target','window']).head(8 if D=='eye' else 3).to_string())
