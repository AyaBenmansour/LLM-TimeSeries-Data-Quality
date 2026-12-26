"""Positive control for native_01_scan.py: plant known defects in real, masked series and count how many the scan finds. usage: native_02_controls.py <scratch>"""
import sys,site,os; sys.path.append(site.getusersitepackages()); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd; from native_01_scan import scan,eye,wsn,bat
S=sys.argv[1]; rng=np.random.default_rng(5); out=[]
src=[]
for a in eye(S):
    if a[2]=='T': src.append(a[:3]+(a[3][100000:160000],a[4][100000:160000],a[5][100000:160000],a[6]))
    if a[2]=='GHI' and 'day' in a[1]: src.append(a[:3]+(a[3][100000:160000],a[4][100000:160000],a[5][100000:160000],a[6]))
src+=[a for a in wsn(S,'ssc')][:5]+[a for a in wsn(S,'int') if a[2]=='temperature' and a[1] in('22','45')]
b=[a for a in bat(S) if a[2] in('T703','T709','PY23') and np.isfinite(a[3]).sum()>3000]; src+=b[:6]
for a in src:
    x=a[3]; ok=np.isfinite(x); q=np.subtract(*np.percentile(x[ok],[75,25]))/1.349; e=np.flatnonzero(np.diff(np.r_[0,ok.astype(int),0])); base,_=scan(a); r=dict(ds=a[0],entity=a[1],channel=a[2],scale=q)
    seg=[(s,t) for s,t in zip(e[::2],e[1::2]) if t-s>=80 and not a[5][s+1:t].any()]
    pos=[]
    for s,t in seg: pos+=list(range(s+35,t-35,90))
    if len(pos)<10: continue
    pos=np.array(pos); pos=rng.permutation(pos)[:60]
    for kind,L in(('point',1),('run',5),('step',None)):
        for K in(1,3):
            y=x.copy()
            for i,p in enumerate(pos):
                sg=1 if i%2 else -1
                if L: y[p:p+L]+=sg*K*q
            if L is None:   # steps: alternate up/down so that level stays bounded
                y=x.copy(); 
                for i,p in enumerate(np.sort(pos)): y[p:]+= (1 if i%2 else -1)*K*q
            _,C=scan(a[:3]+(y,)+a[4:]); f={c[4] for c in C if c[3]==kind}; r[f'{kind}_K{K}']=round(np.mean([str(a[4][p]) in f for p in pos]),2)
    y=x.copy(); 
    out.append(r)
o=pd.DataFrame(out); o.to_csv('dataset_preparation/test_results/native_scan_controls.csv',index=False); print(o.to_string())
