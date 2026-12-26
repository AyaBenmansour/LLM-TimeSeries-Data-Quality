"""Batch distillation: load all runs, verify prior counts, and test the completeness of Data_interpolated using the native decimal grid."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd, glob, zipfile, concurrent.futures as cf
D,OUT=sys.argv[1:3]
Z={}
def rd(n,rel):
    if n not in Z: z=zipfile.ZipFile(glob.glob(D+f'/{n}_*.zip')[0]); Z[n]=(z,{'/'.join(x.split('/')[-4:]):x for x in z.namelist() if x.endswith('.csv')})
    z,m=Z[n]; return pd.read_csv(z.open(m[rel]),dtype={'Time':str}) if rel in m else None
def load(rel):
    s=rd('01',rel); o=lambda n:rd(n,rel)
    u=o('03'); a=o('02'); l=o('00')
    info={'run':rel,'n':len(s),'n_unc':len(u),'n_act':len(a),'n_lab':-1 if l is None else len(l),'time_eq':len(u)==len(s) and (u.Time==s.Time).all() and len(a)==len(s) and (a.Time==s.Time).all()}
    s['flag']=u['Data_interpolated'].values if len(u)==len(s) else -1
    for c in a.columns[1:]: s['A_'+c]=a[c].values if len(a)==len(s) else np.nan
    if l is not None:
        l=l.dropna(how='all'); info['n_lab_nonblank']=len(l); s['label']=l.iloc[:len(s),1].values if len(l)>=len(s) else np.nan; info['lab_time_eq']=(l.Time.values[:len(s)]==s.Time.values).all() if len(l)>=len(s) else False
    s['run']=rel; return info,s
if __name__=='__main__':
    rd('01','x'); P=sorted(Z['01'][1])
    with cf.ProcessPoolExecutor(10) as ex: R=list(ex.map(load,P,chunksize=8))
    I=pd.DataFrame([r[0] for r in R]); X=pd.concat([r[1] for r in R],ignore_index=True)
    t=pd.to_timedelta(X.Time); X['sec']=t.dt.total_seconds(); X['phase']=X.run.str.split('/').str[0]; X['normal']=X.run.str.contains('train_normal')
    X.to_parquet(OUT); I.to_csv('dataset_preparation/test_results/bat_runs_alignment.csv',index=False)
    print(len(I),'runs; time mismatch',(~I.time_eq).sum(),'label mismatch',(I.lab_time_eq==False).sum())
    print(X.groupby(['phase','normal']).agg(runs=('run','nunique'),rows=('Time','size'),flag1=('flag','sum'),label1=('label','sum')))
    S=[c for c in X.columns[1:19]]; print('nan cells',X[S].isna().sum().sum()); g=X.groupby('run').sec.diff(); print('step counts',g.value_counts().head(8).to_dict())
    rows=[]
    ON=(X.phase=='Operation')&X.normal
    for c in S:
        o={'ch':c}
        for nm,m in (('f0',ON&(X.flag==0)),('f1',ON&(X.flag==1))):
            v=X.loc[m,c].dropna().values
            for dec in (0,1,2,3): o[f'{nm}_on{dec}dp']=round(float((np.abs(v*10**dec-np.round(v*10**dec))<1e-6*10**dec).mean()),4)
        rows.append(o)
    G=pd.DataFrame(rows); pd.set_option('display.width',250); print(G.to_string()); G.to_csv('dataset_preparation/test_results/bat_grid_vs_flag.csv',index=False)
