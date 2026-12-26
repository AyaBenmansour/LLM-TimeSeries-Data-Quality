"""Eye2Sky T and GHI against DWD stations 01503 (Friesoythe) and 00044 (Grossenkneten): offset, gain, drift, lag."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np, pandas as pd, glob, os
from scipy.stats import theilslopes
S=sys.argv[1]; d=pd.read_pickle(S+'/data/eye.pkl'); V=['GHI','GTI_30_180','T','RH']
for v in V: d.loc[d[v+'_flag']!=0,v]=np.nan
e=d[V+['SZA']].groupby((d.index).ceil('10min')).mean(); c=d[V].groupby(d.index.ceil('10min')).count(); e=e.where(c.reindex(columns=e.columns,fill_value=10)>=9)
for st in ('01503','00044'):
    for kind,col,ch in (('TU','TT_10','T'),('TU','RF_10','RH'),('SOLAR','GS_10','GHI')):
        f=glob.glob(S+f'/ref/dwd/10minutenwerte_{kind}_{st}_*.zip')
        if not f or os.path.getsize(f[0])<5000: print(st,ch,'reference not available'); continue
        w=pd.read_csv(f[0],sep=';',skipinitialspace=True); w.columns=[x.strip() for x in w.columns]; w['t']=pd.to_datetime(w.MESS_DATUM.astype(str),format='%Y%m%d%H%M'); w=w[(w.t>='2022-03-31')&(w.t<'2023-04-02')].set_index('t')[col].astype(float).replace(-999,np.nan)
        if ch=='GHI': w=w*1e4/600
        # DWD 10-min label: end (TU) / verify by lag scan
        L=list(range(-60,61,10)); cc=[]
        for l in L: j=pd.concat([e[ch],w.shift(freq=pd.Timedelta(minutes=l))],axis=1,join='inner').dropna(); j.columns=['a','b']; jj=j.diff().dropna(); cc.append(np.corrcoef(jj.a,jj.b)[0,1])
        b=L[int(np.argmax(cc))]; j=pd.concat([e[ch],w.shift(freq=pd.Timedelta(minutes=b)),d.SZA.reindex(e.index)],axis=1,join='inner').dropna(); j.columns=['a','b','z']
        if ch=='GHI':
            D=j.groupby(j.index.date)[['a','b']].agg(['sum','size']); D=D[(D[('a','size')]>=143)]; r=np.log(D[('a','sum')]/D[('b','sum')])[D[('b','sum')]/6>800]; r.index=pd.to_datetime(r.index); m=np.exp(r.groupby(r.index.to_period('M')).median()); s=theilslopes(100*r.values,(r.index-r.index[0]).days/365.25)
            print(st,ch,'best lag',b,'days',len(r),'median ratio %.3f'%np.exp(r.median()),'trend %%/yr %.1f [%.1f,%.1f]'%(s[0],s[2],s[3])); print(m.round(3).to_dict()); pre=r[(r.index<'2023-02-01')&(r.index>='2022-11-15')]; post=r[r.index>'2023-02-01']; print('  around 2023-02-01 logger update: before %.3f (n%d) after %.3f (n%d)'%(np.exp(pre.median()),len(pre),np.exp(post.median()),len(post)))
        else:
            x=j.a-j.b; nt=j.z>95; dd=x.groupby(x.index.date).median(); dd.index=pd.to_datetime(dd.index); s=theilslopes(dd.values,(dd.index-dd.index[0]).days/365.25); g=np.polyfit(j.b,j.a,1); m=dd.groupby(dd.index.to_period('M')).median()
            print(st,ch,'best lag',b,'offset median %.2f day %.2f night %.2f'%(x.median(),x[~nt].median(),x[nt].median()),'daily MAD-sd %.2f'%(1.4826*(dd-dd.median()).abs().median()),'gain %.3f'%g[0],'trend/yr %.2f [%.2f,%.2f]'%(s[0],s[2],s[3])); print('  monthly',m.round(2).to_dict())
# internal: tilted vs horizontal sensor (independent LI-200R vs RSI LI-200), overcast skies where both see isotropic diffuse; step at 2022-05-10, 2023-02-01
q=d[(d.SZA<75)&(d.DNI<2)&(d.DNI_flag==0)&(d.GHI>30)]; r=np.log(q.GTI_30_180/q.GHI).dropna(); dd=r.groupby(r.index.date).agg(['median','size']); dd=dd[dd['size']>=60]['median']; dd.index=pd.to_datetime(dd.index); m=dd.groupby(dd.index.to_period('M')).agg(['median','std','size']); print('overcast ln(GTI/GHI): monthly'); print(m.round(4).to_string()); s=theilslopes(100*dd.values,(dd.index-dd.index[0]).days/365.25); print('trend %%/yr %.2f [%.2f,%.2f] daily MAD-sd %.2f%%'%(s[0],s[2],s[3],148.26*(dd-dd.median()).abs().median()))
for ev in ('2022-05-10','2023-02-01'): a=dd[(dd.index<ev)][-20:]; b=dd[dd.index>ev][:20]; print(ev,'step in ln ratio %%: %.2f +- %.2f'%(100*(b.median()-a.median()),100*1.253*np.sqrt(a.var()/len(a)+b.var()/len(b))),len(a),len(b))
dd.to_csv('dataset_preparation/test_results/eye_overcast_gti_ghi_ratio.csv')
