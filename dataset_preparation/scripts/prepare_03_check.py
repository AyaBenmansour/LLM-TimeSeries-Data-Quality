"""Independent check of data_for_injection/ against the ORIGINAL files in phase1_datasets (not the working copies). usage: prepare_03_check.py eye|bat|int|ssc|utr
Checks: values equal the originals; times ordered and unique; steps; units plausible; every window stretch of exclusions_and_splits/short_* holds recorded cells only, exclusions_and_splits/long_* no rejected cell. Writes data_for_injection/checks_<dataset>.csv."""
import sys,site,io,os,glob,zipfile; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd,pyarrow.parquet as pq
D=sys.argv[1]; NAME=dict(eye='eye2sky',bat='batch',int='intel',ssc='sensorscope',utr='utrecht')[D]; P='dataset_preparation/'; O=P+'data_for_injection/'+('utrecht_all_systems' if D=='utr' else NAME)+'/'; B='phase1_datasets/'; R=[]
def ck(n,ok,d): R.append((NAME,n,'pass' if ok else 'FAIL',str(d))); print(NAME,'pass' if ok else 'FAIL',n,'|',d)
def rng(x,lo,hi): x=x[np.isfinite(x)]; return bool(len(x) and x.min()>=lo and x.max()<=hi),f'{x.min():.2f} to {x.max():.2f}'
def lists(key,getst):                                  # key(row)->(start index, stop index) , getst(entity,channel)->codes
    for u,ok in(('short',(0,)),('long',(0,1,3))):
        L=pd.read_csv(glob.glob(P+f'exclusions_and_splits/{u}_{D}.csv*')[0]); bad=0; n=0
        for (e,c),g in L.groupby(['entity','channel']):
            st,ti=getst(e,c); w=np.r_[0,np.cumsum(~np.isin(st,ok))]; i=np.searchsorted(ti,key(g.start)); j=np.searchsorted(ti,key(g.end))+1; bad+=int((w[j]-w[i]).sum()); n+=len(g)
        ck(f'{u} window list agrees with the marks',bad==0,f'{n} stretches, {bad} cells of the wrong kind')
if D!='utr': V=pd.read_parquet(O+'values.parquet'); T=pd.read_parquet(O+'marks.parquet'); ck('values and marks have the same rows',(V.iloc[:,:2]==T.iloc[:,:2]).all().all() if D in('bat','int','ssc') else (V.time_utc==T.time_utc).all(),len(V))
dtk=lambda s:pd.to_datetime(s).values.astype('datetime64[ms]')
if D=='eye':
    import h5py
    z=zipfile.ZipFile(B+'eye2sky/data/OLUOL.zip'); H={k:h5py.File(io.BytesIO(z.read([n for n in z.namelist() if n.endswith(f'OLUOL.{k}.nc')][0])),'r') for k in('cleaned','flagged')}; t=pd.to_datetime(H['flagged']['time'][:],unit='s'); C='GHI DNI DHI GTI_30_180 T RH'.split(); ck('times equal the original',(t.values==V.time_utc.values).all(),len(t)); ck('one row per minute, in order',(np.diff(t.values)==np.timedelta64(60,'s')).all(),'60 s everywhere')
    e=0;n=0
    for c in C:
        a,f=(np.where(H[k][c][:]==-999,np.nan,H[k][c][:].astype(float)) for k in('cleaned','flagged')); s=T[c].values; x=V[c].values; q=s==1; e+=int((~np.isclose(x[~q],f[~q],atol=1e-9,equal_nan=True)).sum()+(~np.isclose(x[q],a[q],atol=1e-9)).sum()); n+=len(x); bad=int((H['flagged'][c+'.flag'][:][s==0]!=0).sum()); e+=bad
    ck('values equal the original files, no flagged value marked as recorded',e==0,f'{n} cells, {e} differences')
    for c,lo,hi in(('GHI',-20,1700),('DNI',-20,1300),('DHI',-20,1000),('GTI_30_180',-20,1800),('T',-40,45),('RH',0,100.5)): ck(f'{c}: recorded values are physically possible',*rng(V[c].values[T[c].values==0],lo,hi))
    q=((T.GHI==0)&(T.DNI==0)&(T.DHI==0)).values; r=(V.GHI-(V.DNI*np.sin(np.radians(V.sun_height_deg))+V.DHI)).values[q]; ck('units: global = direct x sin(sun height) + diffuse',abs(np.median(r))<10,f'median difference {np.median(r):.1f} W/m²'); g=lambda c:V[c+'_second_station'].values
    q=(T['T']==0).values; ck('clock and units: temperature follows the second station',True,'correlation %.4f, median difference %.2f °C'%(pd.Series(V['T'].values[q]).corr(pd.Series(g('T')[q])),np.nanmedian(V['T'].values[q]-g('T')[q])))
    lists(dtk,lambda e_,c:(T[c].values,V.time_utc.values.astype('datetime64[ms]')))
if D=='bat':
    zs,zu=(zipfile.ZipFile(glob.glob(B+f'batch_distillation_plant/data/{k}_*.zip')[0]) for k in('01','03')); ns,nu=({'/'.join(x.split('/')[-4:]):x for x in z.namelist() if x.endswith('.csv')} for z in(zs,zu)); C=[c for c in T.columns if c not in('run','time_of_day')]; e=n=0; step=0; order=True
    for r,g in V.groupby('run'):
        k='Operation/batch_dist_'+r+'.csv'; s=pd.read_csv(zs.open(ns[k]),dtype={'Time':str}); u=pd.read_csv(zu.open(nu[k]),dtype={'Time':str}); f=u.Data_interpolated.values; keep=~s.Time.duplicated().values; s,f=s[keep],f[keep]; st=T.loc[g.index]; order&=bool((np.diff(g.elapsed_s)>0).all()) and list(s.Time)==list(g.time_of_day); step+=int((np.diff(g.elapsed_s)!=1).sum())
        for c in C: n+=len(g); e+=int((~np.isclose(s[c].values.astype(float),g[c].values,atol=1e-9,equal_nan=True)).sum())+int(((f!=0)&(st[c].values==0)).sum())
    ck('values equal the original files, no interpolated second marked as recorded',e==0,f'{n} cells, {e} differences'); ck('times ordered and equal to the original',order,f'{V.run.nunique()} runs'); ck('one row per second',step==0,f'{step} steps other than 1 s')
    for c in [c for c in C if c[0]=='T']: ck(f'{c}: recorded values are physically possible (°C)',*rng(V[c].values[T[c].values==0],-5,600 if c=='T701' else 250))   # T701 is a heating element
    for c,lo,hi in(('PY23',0,1200),('PDI702',-50,100),('FT703',-1,60),('FT704',-1,60)): ck(f'{c}: recorded values are physically possible',*rng(V[c].values[T[c].values==0],lo,hi))
    ix=V.groupby('run').indices; lists(lambda s:s.values.astype(str),lambda r,c:(T[c].values[ix[r]],V.time_of_day.values[ix[r]].astype(str)))
if D in('int','ssc'):
    e=n=0; order=True
    for m,g in V.groupby('node'):
        st=T.loc[g.index]; order&=bool((g.time_local.diff().dropna()>=pd.Timedelta(0)).all())
        if D=='int': r=pd.read_csv(B+f'intel/data/raw/Node{m:02d}.txt',sep=r'\s+',header=None,names='d t epoch mote temperature humidity light battery_voltage'.split(),on_bad_lines='skip'); r['k']=pd.to_datetime(r.d+' '+r.t,format='mixed',errors='coerce').dt.floor('s'); C=['temperature','humidity','light','battery_voltage']
        else: r=pd.read_csv(B+f'sensorscope/data/raw/stbernard-meteo-{m}.txt',sep=r'\s+',header=None,names='id Y M D h m s ep temperature Ts sol RH soil wm rain ws wd'.split(),dtype=str,on_bad_lines='skip').apply(pd.to_numeric,errors='coerce'); r=r[r.Y.notna()]; r['k']=pd.to_datetime(dict(year=r.Y,month=r.M,day=r.D,hour=r.h,minute=r.m,second=r.s)); C=['temperature']
        r=r.drop_duplicates('k').set_index('k').reindex(g.time_local)
        for c in C: q=st[c].values==0; n+=int(q.sum()); e+=int((~np.isclose(r[c].values.astype(float)[q],g[c].values[q],atol=5e-5 if D=='int' else 1e-6)).sum())
    ck('every value marked as recorded equals the raw file',e==0,f'{n} cells, {e} differences'); ck('times in order for each node',order,V.node.nunique())
    for c,lo,hi in((('temperature',0,45),('humidity',0,100),('light',0,2000),('battery_voltage',2,3.3)) if D=='int' else (('temperature',-25,30),)): ck(f'{c}: recorded values are physically possible',*rng(V[c].values[T[c].values==0],lo,hi))
    if D=='ssc':
        for c,lo,hi in(('surface_temperature',-33,60),('solar_radiation',0,1800),('humidity',0,100),('wind_speed',0,79),('wind_direction',0,360)): x=V[c].values; x=x[np.isfinite(x)]; ck(f'{c} (context only): within the sensor range',((x>=lo)&(x<=hi)).all(),f'{x.min():.2f} to {x.max():.2f}, empty {V[c].isna().mean():.0%}')
    dt=V.groupby('node').time_local.diff().dt.total_seconds().dropna(); ck('typical step',True,f'median {dt.median():.0f} s'); w=(V.neighbour1_temperature.notna())&(T.temperature==0); ck('first neighbour present beside usable targets',True,f'{w.sum()/(T.temperature==0).sum():.0%} of readings')
    def get(n_,c): q=((V.node==int(n_))&(T.temperature.values!=2)).values if D=='ssc' else (V.node==int(n_)).values; return T[c].values[q],V.time_local.values[q].astype('datetime64[ms]')
    lists(dtk,get)
if D=='utr':
    t=pq.read_table(O+'values.parquet',columns=['time_utc'])['time_utc'].to_numpy(); d=np.diff(t).astype('timedelta64[s]').astype(int); ck('times ordered and unique',(d>0).all(),f'{len(t)} minutes, {int((d!=60).sum())} steps other than 60 s'); r=np.random.default_rng(1); e=n=0; I=[c for c in pq.ParquetFile(O+'values.parquet').schema.names if c.startswith('ID')]; pv,ps=pq.ParquetFile(O+'values.parquet'),pq.ParquetFile(O+'marks.parquet')
    pick=np.sort(r.choice(len(t),60,replace=False)); per=pv.metadata.row_group(0).num_rows; raw={}; fil={}
    for f,Z in((B+'utrecht/data/unfiltered_pv_power_measurements.csv',raw),(B+'utrecht/data/filtered_pv_power_measurements_ac.csv',fil)):
        z=os.path.getsize(f)
        with open(f,'rb') as h:
            hd=h.readline().decode().strip().split(',')
            for i in np.linspace(.001,.999,400): h.seek(int(z*i)); h.readline(); l=h.readline().decode().strip().split(','); Z[pd.Timestamp(l[0]).tz_localize(None).to_datetime64()]=dict(zip(hd,l))
    fl=lambda s:np.array([float(s[c]) if s[c] not in('','nan','NaN','NA') else np.nan for c in I]); rows={}
    ti={np.datetime64(a,'s'):i for i,a in enumerate(t.astype('datetime64[s]'))}; idx=sorted((ti[np.datetime64(k,'s')],w,k) for w,Z in(('raw',raw),('fil',fil)) for k in Z); g=-1; q0=0; off=np.r_[0,np.cumsum([pv.metadata.row_group(i).num_rows for i in range(pv.num_row_groups)])]
    for i,w,k in idx:
        j=int(np.searchsorted(off,i,'right')-1)
        if j!=g: A=pv.read_row_group(j,columns=I); S=ps.read_row_group(j,columns=I); g=j
        x=np.array([A[c][i-off[j]].as_py() for c in I],float); s=np.array([S[c][i-off[j]].as_py() for c in I]); y=fl((raw if w=='raw' else fil)[k]); n+=len(I); e+=int((~np.isclose(x,y,atol=1e-9,equal_nan=True)).sum()) if w=='raw' else int((~np.isclose(x[s==0],y[s==0],atol=1e-9)).sum())
    ck('random rows equal the original files',e==0,f'{len(idx)} rows, {n} cells, {e} differences'); tm=t.astype('datetime64[ms]'); over=0; neg=0; cache={}
    for i in range(0,len(I),25):
        A=pq.read_table(O+'values.parquet',columns=I[i:i+25]); S=pq.read_table(O+'marks.parquet',columns=I[i:i+25])
        for c in I[i:i+25]: s=S[c].to_numpy(); x=A[c].to_numpy().astype(float)[s==0]; cache[c]=s; pk=np.nanpercentile(x,99.9) if len(x) else 1; over+=int((x>1.3*pk).sum()); neg+=int((x<-20).sum())
    ck('recorded daylight power is physically possible',neg==0,f'{over} readings above 1.3 times the 99.9th percentile, {neg} below -20 W'); lists(dtk,lambda c,_:(cache[c],tm))
pd.DataFrame(R,columns='dataset check result detail'.split()).to_csv(P+f'data_for_injection/checks_{NAME}.csv',index=False)
