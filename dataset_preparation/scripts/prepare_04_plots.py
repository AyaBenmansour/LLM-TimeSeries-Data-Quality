"""Review plots of data_for_injection/ (untouched data). usage: prepare_04_plots.py eye|bat|int|ssc|utr
1_coverage : share of recorded readings. 2_windows : six RANDOM 300-sample windows (fixed seed, not hand-picked) with their neighbours. 3_marks : random places where values were marked. TEAM ONLY: plots show marks and dates.
Also counts 300-sample windows of exclusions_and_splits/long_* whose first neighbour covers at least 80 % (data_for_injection/windows_with_neighbours_<ds>.csv)."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd,pyarrow.parquet as pq,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt,matplotlib.dates as md; from matplotlib.colors import LinearSegmentedColormap
D=sys.argv[1]; NAME=dict(eye='eye2sky',bat='batch',int='intel',ssc='sensorscope',utr='utrecht')[D]; FULL=dict(eye='Eye2Sky OLUOL',bat='Batch distillation',int='Intel Lab',ssc='SensorScope',utr='Utrecht solar power')[D]; P='dataset_preparation/'; O=P+'data_for_injection/'; rs=np.random.default_rng(7)
INK,MUT,GRID,B,OR,A='#191919','#666666','#e6e6e6','#257de0','#f47230','#00b894'
plt.rcParams.update({'font.family':'Segoe UI','font.size':9.5,'text.color':INK,'axes.labelcolor':MUT,'xtick.color':MUT,'ytick.color':MUT,'axes.edgecolor':GRID,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.color':GRID,'grid.linewidth':.8,'axes.axisbelow':True,'figure.dpi':110,'axes.titlesize':9.5,'axes.titlelocation':'left'})
def save(f,n): f.savefig(O+f'plots/{NAME}_{n}.png',facecolor='white'); plt.close(f)
UN={'T':'°C','RH':'%','GHI':'W/m²','DNI':'W/m²','DHI':'W/m²','GTI_30_180':'W/m²','temperature':'°C','P_AC':'W','PY23':'mbar','PDI702':'mbar','FT703':'kg/h','FT704':'kg/h'}; unit=lambda c:UN.get(c,'°C')
CO=pd.read_csv(O+f'neighbours_{NAME}.csv'); L=pd.read_csv(P+f'exclusions_and_splits/long_{D}.csv'+('.gz' if D=='utr' else '')); L['entity']=L.entity.astype(str)
if D!='utr': V=pd.read_parquet(O+NAME+'/values.parquet'); T=pd.read_parquet(O+NAME+'/marks.parquet')
else: tm=pq.read_table(O+'utrecht_all_systems/values.parquet',columns=['time_utc'])['time_utc'].to_numpy()
short=lambda r:r.replace('ternary_','').replace('acetone+butan-1-ol+methanol','acetone mix').replace('butan-1-ol+propan-2-ol+water','water mix').replace('/operating_point_',' op').replace('/train_normal_experiment_00',' run ')
C_={}
def col(c,t='values'):
    if (c,t) not in C_: C_[c,t]=pq.read_table(O+f'{NAME}/{t}.parquet',columns=[c])[c].to_numpy()
    return C_[c,t]
def series(e,c):                                        # x, value, mark, [(label, values)]
    if D=='eye': k=CO[CO.target_channel==c].companion_channel.iloc[0]; return V.time_utc.values,V[c].values,T[c].values,[('GHI, same station' if k=='GHI' else 'second station',V[k].values)]
    if D=='bat': g=V[V.run==e]; q=CO[CO.target_channel==c]; return g.elapsed_s.values/60,g[c].values,T.loc[g.index,c].values,[(k,g[k].values) for k in q.companion_channel if k[0]==c[0]]
    if D=='utr':
        q=CO[(CO.target_unit==e)&(CO['rank']>0)].companion_unit; x=col(e).astype(float); s=lambda y:y/np.nanpercentile(y[::50][y[::50]>0],99)*np.nanpercentile(x[::50][x[::50]>0],99); return tm,x,col(e,'status'),[(k+' (scaled)',s(np.where(col(k,'status')==0,col(k).astype(float),np.nan))) for k in list(q)[:2]]
    g=V[V.node==int(e)]; return g.time_local.values,g.temperature.values,T.loc[g.index,'temperature'].values,[(f'neighbour {i}',g[f'neighbour{i}_temperature'].values) for i in(1,2)]
def start(e,x,s):
    if D=='bat': return int(np.searchsorted(V[V.run==e].time_of_day.values.astype(str),str(s)))
    return int(np.searchsorted(x,np.datetime64(str(s).rstrip('Z'))))
def tidy(a,x):
    if D!='bat': a.xaxis.set_major_locator(md.AutoDateLocator(minticks=3,maxticks=6)); a.xaxis.set_major_formatter(md.ConciseDateFormatter(a.xaxis.get_major_locator()))
    else: a.set_xlabel('minutes since the start of the run')
def draw(a,e,c,i,j,marks=False):
    x,v,s,N=series(e,c); x,v,s=x[i:j],v[i:j].astype(float),s[i:j]
    if not marks:
        if c=='T701': N=[]                             # heating element near 350 °C: its weak companions near 90 °C would flatten the plot
        for h,((n,y),k) in enumerate(zip(N,(OR,A)),1): a.plot(x,y[i:j],color=k,lw=1.3,label=f'neighbour {h}'+(', scaled to this system' if D=='utr' else ''))
        a._names=', '.join(n.replace(' (scaled)','') for n,_ in N if not n.startswith('neighbour'))
    a.plot(x,np.where(s!=3,v,np.nan) if marks else np.where(s<=1,v,np.nan),color=B,lw=1.7,label='this sensor')
    if marks:
        a.plot(x[s==1],v[s==1],'o',ms=5,color=OR,mec='white',mew=.6,label='interpolated'); a.plot(x[s==2],v[s==2],'o',ms=4,color=A,mec='white',mew=.4,label='rejected'); m=s==3; lo=np.nanmin(v) if np.isfinite(v).any() else 0; a.plot(x[m],np.full(m.sum(),lo),'|',ms=9,color=INK,label='missing')
    a.set_ylabel(unit(c)); tidy(a,x)
def leg(f,ax):
    h={}
    for a in np.ravel(ax):
        for l,n in zip(*a.get_legend_handles_labels()): h.setdefault(n,l)
    f.legend(h.values(),h.keys(),loc='outside upper right',ncol=5,frameon=False)
# 1 coverage
cm=LinearSegmentedColormap.from_list('b',['#ffffff','#cfe2f9','#7fb1ec','#257de0','#0f3f7a'])
if D=='eye': k='GHI DNI DHI GTI_30_180 T RH'.split(); w=V.time_utc.dt.to_period('W').dt.start_time; M=np.array([(T[c]==0)[T[c]!=4].groupby(w[T[c]!=4]).mean().reindex(sorted(w.unique())).values for c in k]); X=[str(x)[:10] for x in sorted(w.unique())]; Y=k; xl='week'
if D in('int','ssc'):
    n=sorted(V.node.unique()); f='4h' if D=='int' else '1D'; w=V.time_local.dt.floor(f); u=pd.date_range(w.min(),w.max(),freq=f); per=(4*3600/30.0007) if D=='int' else 720; M=np.array([(T.temperature[V.node==m]==0).groupby(w[V.node==m]).sum().reindex(u).values/per for m in n]); X=[str(x)[:16 if D=='int' else 10] for x in u]; Y=[f'{"mote" if D=="int" else "node"} {m}' for m in n]; xl='4-hour block' if D=='int' else 'day'
if D=='bat': k=[c for c in T.columns if c not in('run','time_of_day')]; g=T.groupby('run')[k].agg(lambda s:(s==0).mean()); M=g.values; Y=[short(r) for r in g.index]; X=k; xl='sensor'
if D=='utr':
    I=[c for c in pq.ParquetFile(O+'utrecht_all_systems/marks.parquet').schema.names if c.startswith('ID')]; mo=(tm.astype('datetime64[M]')-np.datetime64('2014-01')).astype(int); M=[]
    for i in range(0,175,35):
        S=pq.read_table(O+'utrecht_all_systems/marks.parquet',columns=I[i:i+35])
        for c in I[i:i+35]: s=S[c].to_numpy(); d=np.bincount(mo[(s!=4)&(s!=9)],minlength=48); M.append(np.where(d>0,np.bincount(mo[s==0],minlength=48)/np.maximum(d,1),np.nan))
    M=np.array(M); X=[str(np.datetime64('2014-01')+i) for i in range(48)]; Y=I; xl='month'
f,a=plt.subplots(figsize=(10,7.5 if len(Y)>20 else 3.8),layout='constrained'); cm.set_bad('#f1f1f1'); h=a.imshow(np.ma.masked_invalid(np.clip(M,0,1)),cmap=cm,vmin=0,vmax=1,aspect='auto',interpolation='nearest'); st=max(1,len(X)//12) if D!='bat' else 1; a.set_xticks(range(0,len(X),st),X[::st],rotation=40 if D!='utr' else 30,ha='right'); sy=max(1,len(Y)//36); a.set_yticks(range(0,len(Y),sy),Y[::sy]); a.grid(False); a.set_xlabel(xl); a.set_title(f'{FULL}: share of readings that are recorded and accepted'+(' (daylight only)' if D=='utr' else ' (sunlight sensors: daylight only)' if D=='eye' else '')+('. Grey: no data' if np.isnan(M).any() else '')); f.colorbar(h,ax=a,format=lambda v,_:f'{100*v:.0f} %',shrink=.8).outline.set_visible(False); save(f,'1_coverage')
# 2 random windows
q=L[L.n>=300]; q=q[~q.channel.isin(['PDI701','FYI702','LS701','LS702','light'])]
if D=='utr': q=q[q.entity.isin(CO[CO['rank']==1].target_unit)]; q=q[q.entity.isin(list(rs.choice(sorted(q.entity.unique()),6,replace=False)))]; ks=[(e,'P_AC') for e in sorted(q.entity.unique())]
elif D=='eye': ks=[('OLUOL',c) for c in 'T GHI DNI DHI GTI_30_180 RH'.split()]
elif D=='bat': ks=[(None,c) for c in 'T703 T704 T709 T701 PY23 FT703'.split()]
else: u=sorted(q.entity.unique(),key=int); ks=[(e,'temperature') for e in (u if len(u)<=6 else sorted(rs.choice(u,6,replace=False),key=int))]
f,ax=plt.subplots(3,2,figsize=(11,7.6),layout='constrained')
for a,(e,c) in zip(ax.flat,ks):
    g=q[(q.channel==c)&((q.entity==e) if e else True)]; r=g.sample(1,weights='n',random_state=int(rs.integers(1e6))).iloc[0]; x=series(r.entity,c)[0]; i=start(r.entity,x,r.start)+int(rs.integers(0,r.n-299)); draw(a,r.entity,c,i,i+300); a.set_title({'eye':c,'bat':f'{c}, {short(r.entity)}','utr':r.entity}.get(D,('Mote ' if D=='int' else 'Node ')+r.entity)+(f'. Neighbours in order: {a._names}' if a._names else '' if D in('int','ssc') else '. No useful neighbour to show'))
for a in list(ax.flat)[len(ks):]: a.set_visible(False)
leg(f,ax); f.suptitle(f'{FULL}: random windows of 300 readings, untouched',x=.01,ha='left',fontsize=11); save(f,'2_windows')
# 3 marks
f,ax=plt.subplots(2,2,figsize=(11,5.4),layout='constrained'); pick=[]
if D=='eye': pick=[('OLUOL',c,k) for c,k in(('GHI',1),('DNI',2),('T',2),('RH',2))]
if D=='bat': pick=[(None,'T703',1),(None,'T709',1),(None,'FT703',2),(None,'FT704',2)]
if D=='int': pick=[('22','temperature',2),('33','temperature',0),('1','temperature',2),('45','temperature',0)]
if D=='ssc': pick=[('2','temperature',2),('29','temperature',2),('9','temperature',2),('17','temperature',2)]
if D=='utr': pick=[(ks[i][0],'P_AC',k) for i,k in((0,3),(1,3),(2,2),(3,2))]
for a,(e,c,k) in zip(ax.flat,pick):
    if D=='bat': s0=T[c].values==k; b=V.run.values; rr=sorted(set(b[s0])); e=rr[int(rs.integers(len(rr)))]
    x,v,s,_=series(e,c); w=np.flatnonzero((s==k)&np.isfinite(v)) if k!=3 else np.flatnonzero(s==3)
    if k==2 and D in('utr','eye','bat'): z=np.flatnonzero(np.diff(np.r_[0,(s==k).astype(np.int8)])==1); w=z if len(z) else w
    if len(w)==0: a.set_title(f'{e}: none'); continue
    i=max(int(w[int(rs.integers(len(w)))])-100,0); draw(a,e,c,i,i+240,True); a.set_title({'eye':c,'bat':f'{c}, {short(e)}','utr':e}.get(D,('Mote ' if D=='int' else 'Node ')+str(e)+(' (many records missing: no row in the file)' if k==0 else '')))
leg(f,ax); f.suptitle(f'{FULL}: random places with marks (team only)',x=.01,ha='left',fontsize=11); save(f,'3_marks')
# windows with neighbours
R=[]
if D!='bat':
    for (e,c),g in L[L.n>=300].groupby(['entity','channel']):
        if D=='utr' and e not in set(CO[CO['rank']==1].target_unit): continue
        if c not in set(CO.target_channel): continue
        x,v,s,N=series(e,c); K=np.r_[0,np.cumsum(np.isfinite(N[0][1]))]; n=m=0
        for r in g.itertuples(): i=start(e,x,r.start)+300*np.arange(r.n//300); n+=len(i); m+=int((K[i+300]-K[i]>=240).sum())
        R.append((NAME,e,c,n,m)); C_.clear() if D=='utr' else None
    o=pd.DataFrame(R,columns='dataset unit channel windows_300 with_neighbour'.split()); o.to_csv(O+f'windows_with_neighbours_{NAME}.csv',index=False); print(NAME,o.windows_300.sum(),o.with_neighbour.sum()); print(o.to_string() if D!='utr' else o.describe().to_string())
print(NAME,'plots done')
