"""Step 1: prepared data. Nothing is injected, no value is invented, originals are not touched. usage: prepare_01_build.py <scratch> eye|bat|int|ssc|utr
data_for_injection/<dataset>/values.parquet : times, readings, companion sensors. Interpolated cells hold the publisher's value, rejected cells still hold the recorded value.
data_for_injection/<dataset>/marks.parquet : same rows, one code per reading. TEAM ONLY, never given to the model.
  0 recorded | 1 interpolated by the publisher | 2 rejected (fault code, failed check, changed or removed by the publisher, maintenance, wrong clock) | 3 missing | 4 night, not used (sun below 10 deg) | 9 before the first or after the last record
data_for_injection/marks_summary_<dataset>.csv : number of cells per reason. data_for_injection/neighbours_<dataset>.csv : companion sensors per target."""
import sys,site,os; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd
S,D=sys.argv[1:3]; P='dataset_preparation/'; O=P+'data_for_injection/'; NAME=dict(eye='eye2sky',bat='batch',int='intel',ssc='sensorscope',utr='utrecht')[D]; DIR='utrecht_all_systems' if D=='utr' else NAME; os.makedirs(O+DIR,exist_ok=True); MK=[]; CP=[]
def mark(st,ch,unit,m,code,why,only=None):           # first mark wins
    q=np.asarray(m)&(st[ch]==0); st[ch]=np.where(q,code,st[ch]).astype(np.uint8); MK.append((NAME,unit,ch,int(code),why,int(q.sum())))
def close(V,T): V.to_parquet(O+DIR+'/values.parquet',index=False,compression='zstd'); T.to_parquet(O+DIR+'/marks.parquet',index=False,compression='zstd'); done(); print(NAME,V.shape)
def done():
    m=pd.DataFrame(MK,columns='dataset unit channel code reason cells'.split()); m[m.cells>0].to_csv(O+f'marks_summary_{NAME}.csv',index=False); pd.DataFrame(CP,columns='dataset target_unit target_channel companion_unit companion_channel rank drift_must_exceed alone unit note'.split()).to_csv(O+f'neighbours_{NAME}.csv',index=False)
def win(z,W=300): n=len(z)//W; Z=z[:n*W].reshape(n,W); return Z[np.isfinite(Z).mean(1)>=.8]
def trend(Z):
    t=np.linspace(0,1,Z.shape[1]); M=np.isfinite(Z); m=M.sum(1); Y=np.where(M,Z,0); tm=(M*t).sum(1)/m; T=t-tm[:,None]; return np.abs(((M*T)*(Y-(Y.sum(1)/m)[:,None])).sum(1)/(M*T**2).sum(1))
def gap(x,C):                                         # trend of (target - fit on companions) that 5 % of untouched 300-sample windows exceed
    C=np.atleast_2d(C); ok=np.isfinite(x)&np.isfinite(C).all(0)
    if ok.sum()<3000: return np.nan,np.nan,0
    A=np.c_[np.ones(ok.sum()),C[:,ok].T]; b=np.linalg.lstsq(A,x[ok],rcond=None)[0]; r=np.full(len(x),np.nan); r[ok]=x[ok]-A@b; B=win(r); a=win(np.where(ok,x,np.nan))
    return (np.percentile(trend(B),95),np.percentile(trend(a),95),len(B)) if len(B)>=10 else (np.nan,np.nan,len(B))
X=pd.read_csv(P+f'exclusions_and_splits/exclusions_{NAME}.csv') if D!='utr' else None
if D=='eye':
    import h5py
    e=pd.read_pickle(S+'/data/eye.pkl'); t=e.index; day=(e.SZA<80).values; V=pd.DataFrame({'time_utc':t}); T=V.copy(); bits={2:'changes too fast',4:'does not change',8:'sun tracking fault',16:'sensors disagree',32:'tilted sensor disagrees with calculation',64:'diffuse above global',128:'outside rare limits',256:'outside physical limits',512:'failed redundancy pre-check',2048:'manual flag',4096:'shading'}
    for c in 'GHI DNI DHI GTI_30_180 T RH'.split():
        f=e[c+'_flag'].fillna(0).astype(int).values; a,r=e[c].values,e[c+'_f'].values; reb=(f==1024)&np.isfinite(a); V[c]=np.where(reb,a,r); T[c]=np.uint8(0); u='OLUOL'
        if c not in('T','RH'): mark(T,c,u,~day,4,'night, not used')
        mark(T,c,u,reb,1,'interpolated by the publisher during sensor cleaning'); mark(T,c,u,np.isnan(a)&np.isnan(r),3,'nothing recorded (-999)')
        for b,n in bits.items(): mark(T,c,u,(f&b)>0,2,'publisher flag: '+n)
        mark(T,c,u,f!=0,2,'publisher flag: other'); mark(T,c,u,~(a==r),2,'changed or removed by the publisher without a flag')
        for q in X[~X.reason.str.startswith('ambiguous')].itertuples():
            if q.channel=='all' or c in q.channel.split(','): mark(T,c,u,(t>=q.start)&(t<=q.end),2,'sensor at its 100 % limit' if 'clipping' in q.reason else q.reason)
        V[c]=np.where(T[c]==1,a,r)                    # the publisher's value only where the mark says interpolated
    h=h5py.File(S+'/eye2sky_dl/olwin/data/OLWIN.flagged.nc','r'); ix=pd.to_datetime(h['time'][:],unit='s')
    for c in 'GHI DNI DHI T RH'.split(): x=h[c][:].astype(float); x=np.where((x==-999)|(h[c+'.flag'][:]!=0),np.nan,x); V[c+'_second_station']=pd.Series(x,ix).reindex(t).values
    V['sun_height_deg']=90-e.SZA.values
    for c in 'GHI DNI DHI GTI_30_180 T RH'.split():
        k='GHI' if c=='GTI_30_180' else c+'_second_station'; g,al,n=gap(np.where(T[c]==0,V[c],np.nan),np.where(T.GHI==0,V.GHI,np.nan) if k=='GHI' else V[k].values); CP.append((NAME,'OLUOL',c,'OLUOL' if k=='GHI' else 'OLWIN',k,1,round(g,2),round(al,2),{'T':'°C','RH':'%'}.get(c,'W/m²'),'weak: different angle to the sun' if k=='GHI' else 'weak: the two humidity sensors disagree' if c=='RH' else 'same sensor type, second station'))
    close(V,T)
if D=='bat':
    d=pd.read_parquet(S+'/data/batch.parquet'); d=d[(d.phase=='Operation')&d.normal&~d.run.str.contains('binary')].copy(); d['run']=d.run.str[:-4].str.replace('Operation/batch_dist_','',regex=False); C='T701 T702 T703 T704 T705 T706 T708 T709 T711 T712 FT703 FT704 PDI701 PDI702 PY23 FYI702 LS701 LS702'.split(); A=[c for c in d.columns if c.startswith('A_')]
    d=d.drop_duplicates(['run','Time']).reset_index(drop=True); s=d.sec.values; V=d[['run','Time']+C+A].rename(columns={'Time':'time_of_day'}); V.insert(2,'elapsed_s',(d.sec-d.groupby('run').sec.transform('min')).astype(int)); T=V[['run','time_of_day']].copy()
    for c in C:
        T[c]=np.uint8(0); mark(T,c,'all runs',(d.flag!=0)&d[c].notna(),1,'interpolated by the publisher'); mark(T,c,'all runs',d[c].isna(),3,'nothing recorded'); m=np.zeros(len(d),bool); z=m.copy()
        for q in X[X.channel.str.split(',').map(lambda v:c in v)].itertuples():
            r=(d.run==q.entity).values
            if 'annotated' in q.reason: m|=r if 'without full times' in q.reason else r&(s>=pd.Timedelta(q.start).total_seconds()-0)&(s<=pd.Timedelta(q.end).total_seconds())
            else: z|=r
        mark(T,c,'all runs',m,2,'flow reading disturbed, annotated by the publisher (5 s margin)'); mark(T,c,'all runs',z,2,'channel all zero or replayed from another day')
    k=pd.read_csv(P+'test_results/companions_bat.csv'); k=k[k.companion.isin(C)]
    for c in C:
        q=k[k.target==c].sort_values('gap_p95').head(2)
        for i,r in enumerate(q.itertuples(),1): CP.append((NAME,'same run',c,'same run',r.companion,i,r.gap_p95,r.alone_p95,'°C' if c[0]=='T' else 'mbar' if c[0]=='P' else 'kg/h','helps' if r.kept<.5 else 'weak'))
    close(V,T)
if D in('int','ssc'):
    d=pd.read_parquet(S+f'/data/{"intel" if D=="int" else "ssc"}.parquet'); tc='s' if D=='int' else 'civ'; d=d.sort_values(['node',tc],kind='stable').reset_index(drop=True); dt=d.groupby('node')[tc].diff().dt.total_seconds(); u=NAME
    if D=='int': V=d[['node','s','temperature','light','RH','V']].rename(columns={'s':'time_local','RH':'humidity','V':'battery_voltage'}); miss=(d.groupby('node').epoch.diff()-1).fillna(0).clip(lower=0).astype(int); ch=['temperature','light','humidity','battery_voltage']; tol=31
    else: V=d[['node','civ','temperature','Ts','sol','RH','ws','wd']].rename(columns={'civ':'time_local','Ts':'surface_temperature','sol':'solar_radiation','RH':'humidity','ws':'wind_speed','wd':'wind_direction'}); miss=((dt/120).round()-1).fillna(0).clip(lower=0).astype(int); ch=['temperature']; tol=120
    V.insert(2,'records_missing_before',miss.values); T=V[['node','time_local']].copy(); MK+=[(NAME,n,'whole record',3,'record never received (no row in the file)',int(g)) for n,g in miss.groupby(d.node).sum().items()]
    for c in ch:
        T[c]=np.uint8(0)
        for n in sorted(d.node.unique()):
            w=(d.node==n).values; mark(T,c,n,w&d.duplicated(['node',tc]).values,2,'duplicate time'); mark(T,c,n,w&V[c].isna().values,3,'nothing recorded')
            if D=='int': mark(T,c,n,w&((d.s>='2004-03-02')&(d.s<'2004-03-03')).values,2,'record times up to 49 min behind (2 March 2004)')
            else:
                mark(T,c,n,w&(dt<=10).values,2,'near-duplicate record')
                for q in X[(X.entity.astype(str)==str(n))&~X.reason.str.contains('near-dup|likely native|unresolved|author repair|whole node')].itertuples(): mark(T,c,n,w&((d.civ>=q.start)&(d.civ<=q.end)).values,2,q.reason)
                mark(T,c,n,w&~d.ok.values,2,'repaired by hand by the publisher')
                if n==9: mark(T,c,n,w,2,'whole node 9: fault codes, repairs, supply voltage near 0')
    N=[n for n in sorted(d.node.unique()) if not(D=='ssc' and n==9)]; step='30s' if D=='int' else '2min'; ok=T.temperature.values==0; q=V[ok]; G=q.assign(k=q.time_local.dt.round(step)).pivot_table(index='k',columns='node',values='temperature',aggfunc='median').asfreq(step).interpolate(limit=3); L=[]
    for n in N:
        x=G[n].values; have=np.isfinite(x).sum(); r=[(gap(x,G[m].values),m) for m in N if m!=n and (np.isfinite(x)&np.isfinite(G[m].values)).sum()>=.5*have]; r=sorted([z for z in r if np.isfinite(z[0][0])],key=lambda z:(D=='ssc' and z[1] in(15,20),z[0][0]))[:2]   # nodes 15 and 20 read warm on some days: last choice
        if not r: r=[((np.nan,np.nan,0),m) for m in sorted((m for m in N if m!=n),key=lambda m:-(np.isfinite(x)&np.isfinite(G[m].values)).sum())[:2]]
        both=gap(x,np.array([G[m].values for _,m in r]))[0]; a=V[V.node==n].copy(); a['_i']=a.index
        for i,((g,al,_),m) in enumerate(r,1):
            CP.append((NAME,n,'temperature',m,'temperature',i,round(g,2),round(al,2),'°C','both together: %.2f'%both if np.isfinite(both) else 'both together: too few common windows')); b=q[q.node==m][['time_local','temperature']].sort_values('time_local'); z=pd.merge_asof(a[['time_local','_i']].sort_values('time_local'),b,on='time_local',direction='nearest',tolerance=pd.Timedelta(seconds=tol)).set_index('_i').temperature; V.loc[z.index,f'neighbour{i}_node']=m; V.loc[z.index,f'neighbour{i}_temperature']=z
    close(V,T)
if D=='utr':
    import pyarrow as pa,pyarrow.parquet as pq
    fr,ff=pq.ParquetFile(S+'/data/utr/raw.parquet'),pq.ParquetFile(S+'/data/utr/fil.parquet'); I=[c for c in fr.schema.names if c.startswith('ID')]; t=np.load(S+'/data/utr/t.npy'); z=np.load(S+'/data/utr/sun.npy',mmap_mode='r')[0]; n=len(t); off=np.r_[np.arange(0,n,400000),n]; G=len(off)-1
    def part(p,lo,hi):                                # rows lo..hi, whatever the file's own blocks are
        q=0; L=[]
        for i in range(p.num_row_groups):
            m=p.metadata.row_group(i).num_rows
            if q<hi and q+m>lo: a=max(lo-q,0); L.append(p.read_row_group(i,columns=I).slice(a,min(hi-q,m)-a))
            q+=m
        r=pa.concat_tables(L); assert r.num_rows==hi-lo; return r
    fl={}; cnt={}
    for g in range(G):
        a=part(fr,off[g],off[g+1])
        for c in I:
            q=np.flatnonzero(np.isfinite(a[c].to_numpy().astype(float)))
            if len(q): fl[c]=(fl[c][0] if c in fl else off[g]+q[0],off[g]+q[-1])
    ts=pa.array(t.astype('datetime64[s]').astype('datetime64[ms]')); wv=ws=None
    for g in range(G):
        a,b=part(fr,off[g],off[g+1]),part(ff,off[g],off[g+1]); s=slice(off[g],off[g+1]); night=np.asarray(z[s])>=80; idx=np.arange(off[g],off[g+1]); va=[ts[off[g]:off[g+1]],pa.array(np.round(90-np.asarray(z[s]),2))]; sa=[ts[off[g]:off[g+1]]]
        for c in I:
            x,y=a[c].to_numpy().astype(float),b[c].to_numpy().astype(float); st=np.zeros(len(x),np.uint8); m0=(idx<fl[c][0])|(idx>fl[c][1])
            for code,why,m in((9,'before the first or after the last record',m0),(4,'night, not used',night),(3,'nothing recorded',np.isnan(x)),(2,'removed by the publisher',np.isnan(y)),(2,'negative reading replaced by 0 by the publisher',(x<0)&(y==0)),(2,'changed by the publisher',x!=y)):
                q=m&(st==0); st[q]=code; cnt[(c,code,why)]=cnt.get((c,code,why),0)+int(q.sum())
            va.append(pa.array(x,from_pandas=True)); sa.append(pa.array(st))
        tv=pa.table(va,names=['time_utc','sun_height_deg']+I); t_=pa.table(sa,names=['time_utc']+I)
        if wv is None: wv=pq.ParquetWriter(O+DIR+'/values.parquet',tv.schema,compression='zstd',use_dictionary=False); ws=pq.ParquetWriter(O+DIR+'/marks.parquet',t_.schema,compression='zstd')
        wv.write_table(tv); ws.write_table(t_)
    wv.close(); ws.close(); MK+=[(NAME,c,'P_AC',code,why,k) for (c,code,why),k in cnt.items()]; done(); print(NAME,n,len(I))
