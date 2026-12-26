"""Which reference window (physical time) makes the interval defects meaningful? Sweep Wref; also tests a segment-scaled noise rule and gap-tolerant blocks."""
import sys,site,os; sys.path.append(site.getusersitepackages()); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, concurrent.futures as cf
from compat import blocks,pos
import compat_run
def fill(x,k):
    """bridge gaps of <=k samples ONLY to define windows; bridged cells stay NaN for scoring"""
    ok=np.isfinite(x); s,e=blocks(~ok); w=ok.copy()
    for a,b in zip(s,e):
        if a>0 and b<len(x) and b-a<=k: w[a:b]=True
    return w
def run(a):
    x=a['x'].astype(float); rng=np.random.default_rng(23); v=x[np.isfinite(x)]; out=[]
    if len(v)<300: return out
    q1,q3=np.percentile(v,[25,75]); S=(q3-q1)/1.349 or v.std(); P5,P95=np.percentile(v,[5,95])
    if S==0: return out
    w=fill(x,3); w[a['brk']]&=True; s,e=blocks(w); c=np.setdiff1d(np.flatnonzero(a['brk']&w),s); s,e=np.sort(np.r_[s,c]),np.sort(np.r_[e,c]); b=(s,e); xf=pd.Series(x).ffill(limit=3).values
    rs=x-pd.Series(x).rolling(7,center=True,min_periods=5).median().values
    for W in (100,300,600,1440,4320):
        o={k:a[k] for k in('ds','entity','ch')}; o['Wref']=W; o['windows']=int(((e-s)//W).sum()); 
        for nm,f in(('s0',.05),('s05',.275),('s1',.5)):
            L=max(int(f*W),3); p=pos(b,1,L,rng,600)
            if len(p): h=xf[p-1]; X=xf[p[:,None]+np.arange(L)]; o['stuck_'+nm]=np.mean((h>=P5)&(h<=P95)&(np.nanmax(np.abs(X-h[:,None]),1)>=.5*S))
        L=int(.65*W); p=pos(b,0,L+1,rng,600)
        if len(p): d=np.abs(xf[p+L]-xf[p]); [o.update({f'ramp_mimic_K{K}':np.mean(d>=K*S)}) for K in(.25,1,3)]
        L=int(.2*W); p=pos(b,L,L,rng,600)
        if len(p): d=np.abs(np.nanmedian(xf[p[:,None]+np.arange(L)],1)-np.nanmedian(xf[p[:,None]-1-np.arange(L)],1)); [o.update({f'step_mimic_K{K}':np.mean(d>=K*S)}) for K in(.25,1,3)]
        L=max(int(.3*W),20); p=pos(b,3,L+3,rng,600)
        if len(p):
            R=rs[p[:,None]+np.arange(L)]; sg=np.nanstd(R,axis=1); fl=np.maximum(sg,a['res']/np.sqrt(12)); q=3.; y=R+rng.normal(size=R.shape)*fl[:,None]*np.sqrt(q*q-1); y=np.round(y/a['res'])*a['res'] if a['res'] else y
            o['noise_segrule_ok']=np.mean((sg>0)&(np.abs(np.nanstd(y,axis=1)/np.maximum(sg,1e-9)/q-1)<.25)); o['noise_floor_used']=np.mean(sg<a['res']/np.sqrt(12))
        out.append(o)
    return out
if __name__=='__main__':
    compat_run.S,compat_run.which=sys.argv[1],sys.argv[2]
    with cf.ProcessPoolExecutor(3) as ex: R=pd.DataFrame([r for l in ex.map(run,compat_run.items()) for r in l])
    R.to_csv(f'dataset_preparation/test_results/wref_{sys.argv[2]}.csv',index=False); R['grp']=R.entity.astype(str).str.split('|').str[-1] if sys.argv[2] in('eye','utr') else ''
    pd.set_option('display.width',250,'display.max_rows',300,'display.max_columns',30); print(R.drop(columns='entity').groupby(['ds','grp','ch','Wref']).median(numeric_only=True).round(2).to_string())
