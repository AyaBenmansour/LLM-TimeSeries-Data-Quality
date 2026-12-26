"""Independent check: unflagged midpoint rows, FYI702 replay/zero/synthetic, resolution generation, PDI701 zero offset vs pressure."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd
d=pd.read_parquet(sys.argv[1]); C='T701 T702 T703 T704 T706 T708 T709 T711 T712 T705 FT703 FT704 PDI701 PDI702 PY23'.split(); rows=[]
o=d[d.phase=='Operation']
for run,g in o.groupby('run',sort=False):
    v=g[C].values; f=g.flag.values; e=np.abs(v[1:-1]-(v[2:]+v[:-2])/2); mv=np.abs(v[2:]-v[:-2])>1e-9
    out={}
    for t in(1e-6,.00051):
        ok=(e<=t); hit=(ok.sum(1)>=14)&(mv.sum(1)>=4); out[t]=(hit&(f[1:-1]==0)).mean()
    y=g.FYI702.dropna(); step=lambda c:np.median(np.diff(np.unique(np.round(g[c].dropna(),5)))) if g[c].nunique()>1 else np.nan
    rows.append(dict(run=run.replace('Operation/batch_dist_','')[:-4],normal=g.normal.iloc[0],n=len(g),flagged=round(f.mean(),4),unfl_midpoint_exact=round(out[1e-6],4),unfl_midpoint_round=round(out[.00051],4),fy_med=round(y.median(),2),fy_sd=round(y.std(),3),fy_nuniq_share=round(y.nunique()/len(y),3),fy_ac1=round(y.autocorr(1),2) if y.std()>0 else np.nan,T703_step=step('T703')))
R=pd.DataFrame(rows); pd.set_option('display.width',260); pd.set_option('display.max_colwidth',90)
print(R[(R.unfl_midpoint_round>.01)|(R.fy_sd==0)|(R.fy_nuniq_share>.9)|R.run.str.contains('binary')].to_string()); print('others max unflagged midpoint',R[~R.run.str.contains('binary')][['unfl_midpoint_exact','unfl_midpoint_round']].max().to_dict())
print(R[R.normal].groupby(R.T703_step.round(3)).size()); R.to_csv('dataset_preparation/test_results/bat_run_audit.csv',index=False)
s=d[d.phase=='Startup']; a=s.groupby('run',sort=False).apply(lambda g:g.iloc[1:31][['PDI701','PY23','T711']].median()); a['p']=(a.PY23/100).round()*100; print(a.groupby('p').PDI701.agg(['median','count','std']).round(2)); a.to_csv('dataset_preparation/test_results/bat_pdi701_cold_zero.csv')
q=o[o.normal].groupby('run',sort=False).LS701.apply(lambda x:(x==0).sum()); print('LS701 zero rows',int(q.sum()),'runs',int((q>0).sum()))
