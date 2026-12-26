import sys,site,os; sys.path.append(site.getusersitepackages()); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, concurrent.futures as cf, pyarrow.parquet as pq
from compat import analyse
S,which=(sys.argv+['',''])[1:3]
def items():
    if which=='eye':
        d=pd.read_pickle(S+'/data/eye.pkl'); lim=dict(GHI=(-4,1500),DNI=(-4,1361),DHI=(-4,900),GTI_30_180=(-4,1700),T=(-40,60),RH=(0,102))
        for ch in lim:
            x=d[ch].where((d[ch+'_flag']==0)&(d[ch]==d[ch+'_f'])).values; z=np.zeros(len(x),bool); yield dict(ds='eye2sky',entity='all',ch=ch,x=x,brk=z,lim=lim[ch],res=.1)
            if ch not in('T','RH'): yield dict(ds='eye2sky',entity='day_SZA<80',ch=ch,x=np.where(d.SZA<80,x,np.nan),brk=z,lim=lim[ch],res=.1)
    if which=='utr':
        T=np.load(S+'/data/utr/t.npy'); z=np.load(S+'/data/utr/sun.npy')[0]; m=pd.read_csv('phase1_datasets/utrecht/others/metadata.csv',sep=';').set_index('ID'); st=pd.read_csv('dataset_preparation/test_results/utr_stability_by_system.csv')
        ids=st[(st.gain_pct_per_yr.abs()<1)&(st.monthly_sd<3)].ID.tolist()[::4]
        for c in ids:
            r=pq.read_table(S+'/data/utr/raw.parquet',columns=[c])[c].to_numpy(); f=pq.read_table(S+'/data/utr/fil.parquet',columns=[c])[c].to_numpy(); x=np.where(r==f,r,np.nan); br=np.zeros(len(x),bool); ac=m.estimated_ac_capacity[c]
            yield dict(ds='utrecht',entity=c+'|all',ch='P_AC',x=x,brk=br,lim=(-30,1.1*ac),res=.001); yield dict(ds='utrecht',entity=c+'|day',ch='P_AC',x=np.where(z<80,x,np.nan),brk=br,lim=(-30,1.1*ac),res=.001)
    if which=='bat':
        X=pd.read_parquet(S+'/data/batch.parquet'); X=X[(X.phase=='Operation')&X.normal&~X.run.str.contains('water/operating_point_035')]
        lim={c:(-20,700) if c in('T701',) else (-20,250) for c in X.columns if c.startswith('T7')}; lim.update(LS701=(0,1),LS702=(0,1),FT703=(-.05,100),FT704=(-.05,100),PDI701=(-50,100),PDI702=(-50,100),PY23=(0,1100),FYI702=(0,100))
        for run,g in X.groupby('run'):
            for c in lim: 
                x=g[c].where(g.flag==0).values; u=np.unique(np.round(x[np.isfinite(x)],3)); r=np.diff(u); r=r[r>5e-4]; yield dict(ds='batch',entity=run,ch=c,x=x,brk=np.zeros(len(x),bool),lim=lim[c],res=float(np.round(np.percentile(r,5),3)) if len(r) else 1.)
    if which=='int':
        A=pd.read_parquet(S+'/data/intel.parquet')
        for n,g in A.groupby('node'):
            br=(g.s.diff().dt.total_seconds()>65).values
            for c,l,r in(('temperature',(-10,60),.0098),('light',(0,1847.36),.46)): yield dict(ds='intel',entity=str(n),ch=c,x=g[c].where(g.ok).values,brk=br,lim=l,res=r)
    if which=='ssc':
        A=pd.read_parquet(S+'/data/ssc.parquet')
        for n,g in A.groupby('node'): yield dict(ds='sensorscope',entity=str(n),ch='temperature',x=g.temperature.where(g.ok).values,brk=(g.civ.diff().dt.total_seconds()>125).values,lim=(-40,50),res=.01)
if __name__=='__main__':
    with cf.ProcessPoolExecutor(5) as ex: R=pd.DataFrame(ex.map(analyse,items(),chunksize=1))
    R.to_csv(f'dataset_preparation/test_results/compat_{which}.csv',index=False); print(which,len(R))
