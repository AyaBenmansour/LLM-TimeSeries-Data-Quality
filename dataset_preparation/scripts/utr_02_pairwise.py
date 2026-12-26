"""Utrecht PV: exhaustive raw-vs-filtered comparison for ALL 175 systems (process pool, one column at a time)."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd, pyarrow.parquet as pq, concurrent.futures as cf
D=sys.argv[1]; NS=60
def runs(m):
    e=np.flatnonzero(np.diff(np.r_[0,m.astype(np.int8),0])); return e[::2],e[1::2]
def job(a):
    c,b0,b1,dc,ac=a; T=np.load(D+'/t.npy')
    r=pq.read_table(D+'/raw.parquet',columns=[c])[c].to_numpy(); f=pq.read_table(D+'/fil.parquet',columns=[c])[c].to_numpy()
    p=(T>=b0)&(T<=b1); o={'ID':c,'in_period':int(p.sum()),'outside_raw_finite':int((np.isfinite(r)&~p).sum()),'outside_fil_finite':int((np.isfinite(f)&~p).sum())}
    R,F=np.isfinite(r)&p,np.isfinite(f)&p; eq=R&F&(r==f)
    ch=R&F&(r!=f)
    o.update(raw_fin=int(R.sum()),fil_fin=int(F.sum()),equal=int(eq.sum()),eq_zero=int((eq&(r==0)).sum()),eq_pos=int((eq&(r>0)).sum()),eq_neg=int((eq&(r<0)).sum()),
      changed=int(ch.sum()),ch_to0=int((ch&(f==0)).sum()),ch_neg_to0=int((ch&(f==0)&(r<0)).sum()),ch_pos_to0=int((ch&(f==0)&(r>0)).sum()),ch_other=int((ch&(f!=0)).sum()),
      filled0=int((p&~np.isfinite(r)&np.isfinite(f)&(f==0)).sum()),filled_other=int((p&~np.isfinite(r)&np.isfinite(f)&(f!=0)).sum()),deleted=int((R&~F).sum()),both_nan=int((p&~R&~F).sum()))
    x=ch&(f!=0)
    if x.any(): dd=np.abs(r[x]-f[x]); o.update(other_absdiff_med=float(np.median(dd)),other_absdiff_max=float(dd.max()))
    pos=eq&(r>5); o['eq_day_gt5W']=int(pos.sum())
    s,e=runs(eq); 
    if len(s): 
        # split at time gaps
        gap=np.r_[False,np.diff(T)!=NS]
        eq2=eq.copy(); s2,e2=[],[]
        for a_,b_ in zip(s,e):
            k=np.flatnonzero(gap[a_+1:b_])+a_+1; pts=[a_,*k,b_]; s2+=pts[:-1]; e2+=pts[1:]
        L=np.array(e2)-np.array(s2); o['longest_eq_run']=int(L.max()); 
        for w in (60,600,1440): o[f'win{w}']=int((L//w).sum())
    v=r[R]; o['raw_min']=float(v.min()); o['raw_max']=float(v.max()); o['max_over_ac']=float(np.nanmax(f[F])/ac) if F.any() else np.nan
    # resolution
    u=np.unique(np.round(np.abs(v[v>50]),3)); o['uniq']=len(u); 
    # repeated identical nonzero values in raw daytime, and in equal set
    q=np.r_[False,(r[1:]==r[:-1])&(r[1:]>20)]&R; s,e=runs(q); o['flat_runs_ge10']=int(((e-s+1)>=10).sum()); o['flat_max']=int((e-s+1).max()) if len(s) else 0
    q2=q&eq; s,e=runs(q2); o['flat_eq_runs_ge10']=int(((e-s+1)>=10).sum()); o['flat_eq_max']=int((e-s+1).max()) if len(s) else 0
    return o
if __name__=='__main__':
    m=pd.read_csv('phase1_datasets/utrecht/others/metadata.csv',sep=';').dropna(axis=1,how='all').dropna(subset=['ID'])
    import os
    if not os.path.exists(D+'/t.npy'):
        for n in ('raw','fil'):
            s=pq.read_table(D+f'/{n}.parquet',columns=['DateTime'])['DateTime'].to_pandas(); t=pd.to_datetime(s.str.slice(0,19)).values.astype('datetime64[s]').astype('int64')
            print(n,len(t),s.iloc[0],s.iloc[-1],'dups',len(t)-len(np.unique(t)),'sorted',(np.diff(t)>0).all(),'gaps!=60',int((np.diff(t)!=60).sum()),'missing min',int((np.diff(t)//60-1).sum())); np.save(D+f'/t_{n}.npy',t)
        assert (np.load(D+'/t_raw.npy')==np.load(D+'/t_fil.npy')).all(); np.save(D+'/t.npy',t)
    sec=lambda s:pd.to_datetime(s.str.slice(0,19)).values.astype('datetime64[s]').astype('int64')
    A=list(zip(m.ID,sec(m.begin_ts),sec(m.end_ts),m.estimated_dc_capacity.astype(float),m.estimated_ac_capacity.astype(float)))
    with cf.ProcessPoolExecutor(10) as ex: R=pd.DataFrame(ex.map(job,A))
    R.to_csv('dataset_preparation/test_results/utr_pairwise_all175.csv',index=False)
    n=R.select_dtypes('number'); print(len(R),n.sum().drop(['raw_min','raw_max','max_over_ac','uniq','longest_eq_run','flat_max','flat_eq_max'],errors='ignore').to_string())
    print(R[['longest_eq_run','raw_min','raw_max','max_over_ac','flat_max','flat_eq_max','flat_eq_runs_ge10','other_absdiff_med','other_absdiff_max']].describe().round(2).to_string())
