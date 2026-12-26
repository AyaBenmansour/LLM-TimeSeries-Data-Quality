"""Is the node-vs-MeteoSwiss trend sensor drift or weather regime? Regress night differences on reference T, wind, RH and time; plus pairwise node differences on common nights."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd
S=sys.argv[1]; pd.set_option('display.width',240)
M=pd.read_csv(S+'/ref/ms/gsb_2000s.csv',sep=';',usecols=['reference_timestamp','tre200s0','ure200s0','fkl010z0','gre000z0']); M['t']=pd.to_datetime(M.reference_timestamp,format='%d.%m.%Y %H:%M'); M=M[(M.t>='2007-09-10')&(M.t<'2007-10-10')].set_index('t').drop(columns='reference_timestamp')
A=pd.read_parquet(S+'/data/ssc.parquet'); A=A[A.ok]; out=[];P={}
for n,g in A.groupby('node'):
    x=g.set_index('utc').temperature; k=x.groupby((x.index-pd.Timedelta(seconds=1)).ceil('10min')).agg(['mean','size']); k=k[k['size']>=4]['mean']; P[n]=k
    j=pd.concat([k.rename('a'),M],axis=1,join='inner').dropna(); j=j[(j.index.hour>=20)|(j.index.hour<4)]; j['d']=j.a-j.tre200s0; day=(j.index-j.index[0]).total_seconds()/86400
    def ols(Xm,y,grp):
        b=np.linalg.lstsq(Xm,y,rcond=None)[0]; e=y-Xm@b; XtX=np.linalg.inv(Xm.T@Xm); me=sum(np.outer(Xm[grp==q].T@e[grp==q],Xm[grp==q].T@e[grp==q]) for q in np.unique(grp)); G=len(np.unique(grp)); V=XtX@me@XtX*G/(G-1); return b,np.sqrt(np.diag(V))
    gr=np.floor(day-.4); one=np.ones(len(j)); b1,s1=ols(np.c_[one,day],j.d.values,gr); X=np.c_[one,day,j.tre200s0-j.tre200s0.mean(),np.log(j.fkl010z0+.2),j.ure200s0/100]; b2,s2=ols(X,j.d.values,gr)
    out.append(dict(node=n,n=len(j),nights=len(np.unique(gr)),drift_raw=b1[1],se=s1[1],drift_adj=b2[1],se_adj=s2[1],per_K=b2[2],wind=b2[3],resid=np.std(j.d.values-X@b2)))
R=pd.DataFrame(out).round(3); print(R.to_string()); R.to_csv('dataset_preparation/test_results/ssc_drift_partial.csv',index=False)
P=pd.DataFrame(P); P=P[(P.index.hour>=20)|(P.index.hour<4)]; N=[2,7,15,17,20]; rows=[]
for i,a in enumerate(N):
    for b in N[i+1:]:
        d=(P[a]-P[b]).dropna(); d=d.groupby((d.index-pd.Timedelta(hours=12)).date).median()
        if len(d)>5: q=np.polyfit(np.arange(len(d)),d.values,1); se=np.std(d.values-np.polyval(q,np.arange(len(d))))/np.sqrt(((np.arange(len(d))-len(d)/2)**2).sum()); rows.append((a,b,len(d),round(d.median(),2),round(q[0],3),round(se,3)))
print(pd.DataFrame(rows,columns='a b nights med_diff slope_K_day se'.split()).to_string())
