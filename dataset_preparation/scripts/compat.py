"""Small isolated compatibility check (NOT a benchmark): applies the protocol's formulas (Taxonomy_and_Injection_Protocol, sections 3-4) at random
eligible positions and reports, per channel: acceptance rate, physically impossible share, material/no-op share and NATURAL MIMIC rate
(how often untouched reference data shows an effect at least as large). Wref=100 samples, as in defect_injection/configs/presets/pdf_v1.yaml."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd, concurrent.futures as cf, warnings; warnings.filterwarnings('ignore')
W=100; M=1500
def blocks(ok):
    e=np.flatnonzero(np.diff(np.r_[0,ok.astype(np.int8),0])); return e[::2],e[1::2]
def pos(b,need_before,need_after,rng,m=M):
    s,e=b; lo=s+need_before; hi=e-need_after; k=hi>lo; lo,hi=lo[k],hi[k]
    if len(lo)==0: return np.array([],int)
    n=hi-lo; c=np.cumsum(n); u=rng.integers(0,c[-1],m); i=np.searchsorted(c,u,'right'); return lo[i]+u-(c[i]-n[i])
def iqr(a,ax=None): q=np.nanpercentile(a,[25,75],axis=ax); return q[1]-q[0]
def analyse(a):
    """a: dict(ds,entity,ch,x,brk,lim,res); x values, brk True where a new contiguous block starts, NaN = not eligible"""
    x=a['x'].astype(float); rng=np.random.default_rng(23); lo_p,hi_p=a['lim']; res=a['res']; ok=np.isfinite(x)
    s,e=blocks(ok); c=np.flatnonzero(a['brk']); 
    p_=np.setdiff1d(c[ok[c]],s); s,e=np.sort(np.r_[s,p_]),np.sort(np.r_[e,p_])   # split blocks at declared time breaks
    b=(s,e); v=x[ok]; o={k:a[k] for k in('ds','entity','ch')}; o['n']=len(v); o['res']=res
    if len(v)<300: return o
    Q1,Q3=np.percentile(v,[25,75]); I=Q3-Q1; mode='iqr'; S=I/1.349; LG,UG=Q1-1.5*I,Q3+1.5*I
    if I==0: S=v.std(); LG,UG=v.min(),v.max(); mode='std_fallback'
    o.update(S=S,scale=mode,LG=LG,UG=UG,med=np.median(v),out_fence_native=np.mean((v<LG)|(v>UG)))
    L_=e-s; o['longest_block']=int(L_.max()); o['n_win100']=int((L_//W).sum())
    if S==0: o['note']='constant channel'; return o
    dif=np.diff(x); same=np.ones(len(dif),bool); same[c[c>0]-1]=False; dv=np.abs(dif[np.isfinite(dif)&same]); vst=np.percentile(dv,99); o['v99']=vst; o['eq_prev']=np.mean(dv==0)
    imp=lambda y:(y<lo_p)|(y>hi_p)
    # spike / hard-over
    p=pos(b,1,1,rng); x0=x[p]; ins=(x0>=LG)&(x0<=UG)
    for sv,K in((0,3.),(1,7.5)):
        up,dn=x0+K*S,x0-K*S; pu,pd_=ins&(up>UG),ins&(dn<LG); o[f'spike_up_s{sv}']=pu.mean(); o[f'spike_dn_s{sv}']=pd_.mean()
        o[f'spike_ok_plaus_s{sv}']=((pu&~imp(up))|(pd_&~imp(dn))).mean(); o[f'hardover_impossible_s{sv}']=(((pu)&imp(up))|((pd_)&imp(dn))).mean()
    # native isolated outliers (mimic): single point leaving & returning beyond fence
    f=(x<LG)|(x>UG); o['mimic_isolated_outside_per1000']=1000*np.mean(f[1:-1]&~f[:-2]&~f[2:]&np.isfinite(x[:-2])&np.isfinite(x[2:]))
    # glitch & contextual burst
    p=pos(b,8,9,rng)
    if len(p):
        nb=x[p[:,None]+np.r_[-8:0,1:9]]; q1,q3=np.percentile(nb,[25,75],axis=1); il=q3-q1; Sl=il/1.349; o['local_iqr_zero']=np.mean(il==0)
        for sv,K in((0,3.),(1,6.)):
            r=np.zeros(len(p),bool)
            for sg in(1,-1): y=x[p]+sg*K*Sl; r|=(il>0)&((y<q1-1.5*il)|(y>q3+1.5*il))&(y>=LG)&(y<=UG)&~imp(y)
            o[f'glitch_ok_s{sv}']=r.mean()
        x0=x[p]; o['mimic_glitch']=np.mean((il>0)&((x0<q1-1.5*il)|(x0>q3+1.5*il)))
        o['glitch_size_over_res_s0']=np.median(3*Sl)/res if res else np.nan
    n=5; p=pos(b,9,n+9,rng)
    if len(p):
        g=np.array([1/3,2/3,1,2/3,1/3]); X=x[p[:,None]+np.arange(n)]; prev=x[p-1]; nb=x[p[:,None]+np.r_[-8:0,n:n+8]]; q1,q3=np.percentile(nb,[25,75],axis=1); il=q3-q1; Sl=il/1.349
        for sv,K in((0,3.),(1,6.)):
            rg=np.zeros(len(p),bool); rc=rg.copy()
            for sg in(1,-1):
                Y=X+sg*K*S*g; rg|=(np.abs(Y[:,0]-prev)>vst)&((Y<LG)|(Y>UG)).any(1)&~imp(Y).any(1)
                Y=X+sg*K*Sl[:,None]*g; rc|=(il>0)&(np.abs(Y[:,0]-prev)>vst)&((Y>=LG)&(Y<=UG)).all(1)&((Y<(q1-1.5*il)[:,None])|(Y>(q3+1.5*il)[:,None])).any(1)&~imp(Y).any(1)
            o[f'burstG_ok_s{sv}']=rg.mean(); o[f'burstC_ok_s{sv}']=rc.mean()
    # bias: natural level change between adjacent 20-sample medians >= K S
    for nm,L in(('L20',20),('L100',50)):
        p=pos(b,L,L,rng)
        if len(p): d=np.abs(np.median(x[p[:,None]+np.arange(L)],1)-np.median(x[p[:,None]-1-np.arange(L)],1)); o[f'mimic_level_{nm}_s0']=np.mean(d>=.25*S); o[f'mimic_level_{nm}_s05']=np.mean(d>=1.625*S); o[f'mimic_level_{nm}_s1']=np.mean(d>=3*S)
    # drift: natural net change over L=65
    p=pos(b,0,66,rng)
    if len(p): d=np.abs(x[p+65]-x[p]); o['mimic_ramp_s0']=np.mean(d>=.25*S); o['mimic_ramp_s05']=np.mean(d>=1.625*S); o['mimic_ramp_s1']=np.mean(d>=3*S)
    # scaling L=30
    p=pos(b,0,30,rng)
    if len(p):
        X=x[p[:,None]+np.arange(30)]; dev=np.abs(X-X.mean(1,keepdims=True)).max(1); o['scal_noop']=np.mean(dev<=res)
        o['scal_mat_up_s0']=np.mean(.25*dev>=max(.05*S,res)); o['scal_mat_dn_s1']=np.mean(.75*dev>=max(.05*S,res)); o['scal_mat_up_s1']=np.mean(2*dev>=max(.05*S,res))
    # noise
    r_=pd.Series(x).rolling(7,center=True,min_periods=7).median().values; rs=x-r_; rr=rs[np.isfinite(rs)]; Sr=iqr(rr)/1.349 if len(rr)>50 else 0.0; o['S_res']=Sr; o['S_res_std']=rr.std() if len(rr) else np.nan
    p=pos(b,3,43,rng)
    if len(p):
        sg=np.nanstd(rs[p[:,None]+np.arange(30)],axis=1); o['noise_seg_zero']=np.mean(sg==0)
        if Sr>0: 
            for sv,q in((0,1.5),(1,3.)): qh=np.sqrt(1+Sr**2*(q*q-1)/np.maximum(sg,1e-12)**2); o[f'noise_q_med_s{sv}']=np.median(qh); o[f'noise_q_in25pct_s{sv}']=np.mean(np.abs(qh/q-1)<.25)
        p=pos(b,33,34,rng)
        if len(p): a1=np.nanstd(rs[p[:,None]+np.arange(30)],axis=1); a0=np.nanstd(rs[p[:,None]-1-np.arange(30)],axis=1); o['mimic_noise_q3']=np.mean((a1>=3*a0)&(a1>0))
    # stuck
    P5,P95=np.percentile(v,[5,95])
    for sv,L in((0,5),('05',28),(1,50)):
        p=pos(b,1,L,rng)
        if len(p): h=x[p-1]; X=x[p[:,None]+np.arange(L)]; o[f'stuck_ok_L{L}']=np.mean((h>=P5)&(h<=P95)&(np.abs(X-h[:,None]).max(1)>=.5*S)); o[f'stuck_natural_const_L{L}']=np.mean((X==h[:,None]).all(1))
    # saturation: windows of W holding >=3 consecutive above cap
    p=pos(b,0,W,rng)
    if len(p):
        X=x[p[:,None]+np.arange(W)]
        for sv,q in((0,.95),(1,.70)): cap=np.quantile(v,q); m=X>cap; o[f'sat_ok_s{sv}']=np.mean((m[:,2:]&m[:,1:-1]&m[:,:-2]).any(1)); o[f'sat_effect_overS_s{sv}']=np.median((v[v>cap]-cap))/S if (v>cap).any() else 0
        o['mimic_plateau_at_max']=np.mean(v==v.max())
        # fixed shift by 6 steps: rms change relative to one-step rms
        d6=np.sqrt(np.mean((X[:,6:]-X[:,:-6])**2,1)); o['shift6_effect_overS']=np.median(d6)/S; o['shift6_invisible']=np.mean(d6<=res)
    # MNAR blocks: number of separate excursions above Q(1-r) for r=.3
    m=x>np.quantile(v,.7); a_,b_=blocks(m); o['mnar_excursions']=len(a_)
    return o
