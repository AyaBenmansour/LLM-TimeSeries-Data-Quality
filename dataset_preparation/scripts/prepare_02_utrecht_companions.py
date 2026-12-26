"""Three companion systems for each of the 43 stable Utrecht systems, chosen inside the period of the target's own split. usage: prepare_02_utrecht_companions.py
Only accepted daylight readings, scaled by each system's 99.5th percentile. Choice: highest correlation among systems sharing at least half of the target's readings (every 7th minute). drift_must_exceed = trend that 5 % of untouched 300-minute windows exceed after fitting the three companions, in % of peak."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd,pyarrow.parquet as pq,concurrent.futures as cf
P='dataset_preparation/'; O=P+'data_for_injection/'
def win(z,W=300): n=len(z)//W; Z=z[:n*W].reshape(n,W); return Z[np.isfinite(Z).mean(1)>=.8]
def trend(Z):
    t=np.linspace(0,1,Z.shape[1]); M=np.isfinite(Z); m=M.sum(1); Y=np.where(M,Z,0); tm=(M*t).sum(1)/m; T=t-tm[:,None]; return np.abs(((M*T)*(Y-(Y.sum(1)/m)[:,None])).sum(1)/(M*T**2).sum(1))
if __name__=='__main__':
    sp=pd.read_csv(P+'exclusions_and_splits/splits.csv'); sp=sp[(sp.dataset=='utrecht')&(sp.unit!='all')]; I=sorted(sp.unit); t=pq.read_table(O+'utrecht_all_systems/values.parquet',columns=['time_utc']).to_pandas().time_utc.values; day=pq.read_table(O+'utrecht_all_systems/values.parquet',columns=['sun_height_deg'])['sun_height_deg'].to_numpy()>10; R=[]
    k=np.flatnonzero(day); t=t[k]; A=np.empty((len(I),len(k)),np.float32)
    for j in range(0,len(I),11):
        v=pq.read_table(O+'utrecht_all_systems/values.parquet',columns=I[j:j+11]); s=pq.read_table(O+'utrecht_all_systems/marks.parquet',columns=I[j:j+11])
        for i,c in enumerate(I[j:j+11],j): x=np.where(s[c].to_numpy()[k]==0,v[c].to_numpy().astype(float)[k],np.nan); A[i]=x/np.nanpercentile(x,99.5)
    for split,g in sp.groupby('split'):
        w=(t>=np.datetime64(g.start.iloc[0]))&(t<=np.datetime64(g.end.iloc[0]+'T23:59')); B=A[:,w]; Z=B[:,::7]; F=np.isfinite(Z)
        for u in sorted(g.unit):
            i=I.index(u); c=[]
            for j in range(len(I)):
                q=F[i]&F[j]
                if j!=i and q.sum()>=.5*F[i].sum() and q.sum()>1000: c.append((np.corrcoef(Z[i][q],Z[j][q])[0,1],j))
            c=sorted(c,reverse=True)[:3]
            if not c: R.append(('utrecht',u,'P_AC','','',0,np.nan,np.nan,'% of peak',split+': no companion with enough common readings')); continue
            C=B[[j for _,j in c]]; x=B[i]; q=np.isfinite(x)&np.isfinite(C).all(0); L=np.c_[np.ones(q.sum()),C[:,q].T]; b=np.linalg.lstsq(L,x[q],rcond=None)[0]; r=np.full(len(x),np.nan); r[q]=x[q]-L@b; a=win(np.where(q,x,np.nan)); r=win(r)
            for n,(cc,j) in enumerate(c,1): R.append(('utrecht',u,'P_AC',I[j],'P_AC',n,round(100*np.percentile(trend(r),95),1) if len(r)>9 else np.nan,round(100*np.percentile(trend(a),95),1) if len(a)>9 else np.nan,'% of peak',f'{split}: correlation {cc:.3f}; value for the three together'))
    o=pd.DataFrame(R,columns='dataset target_unit target_channel companion_unit companion_channel rank drift_must_exceed alone unit note'.split()); o.to_csv(O+'neighbours_utrecht.csv',index=False); print(o[o['rank']<=1].to_string())
