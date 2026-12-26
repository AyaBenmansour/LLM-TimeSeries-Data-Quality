import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt,matplotlib.dates as md
from matplotlib.colors import ListedColormap,LinearSegmentedColormap
S=sys.argv[1]; P='dataset_preparation/'; R=P+'test_results/'; F=P+'figures/'
INK,MUT,GRID='#191919','#666666','#e6e6e6'; B,O,A='#257de0','#f47230','#00b894'
plt.rcParams.update({'font.family':'Segoe UI','font.size':10,'text.color':INK,'axes.labelcolor':MUT,'xtick.color':MUT,'ytick.color':MUT,'axes.edgecolor':GRID,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.color':GRID,'grid.linewidth':.8,'axes.axisbelow':True,'figure.dpi':130,'axes.titlesize':11,'axes.titlelocation':'left','axes.titleweight':'bold','lines.linewidth':2,'legend.frameon':False})
def save(f,n): f.savefig(F+n,bbox_inches='tight',facecolor='white'); plt.close(f)
def f1():
    m=pd.read_csv(R+'eye_olwin_monthly.csv'); f,a=plt.subplots(1,2,figsize=(10,3.6),layout='constrained'); 
    g=m[m.channel=='GHI']; a[0].plot(pd.PeriodIndex(g.month,freq='M').to_timestamp(),100*(g.value-1),'-o',color=B,ms=6); a[0].axhline(0,color=MUT,lw=1); a[0].set_ylim(-10,10); a[0].set_ylabel('difference to reference, %'); a[0].set_title('Irradiance (GHI) stays within 3 %')
    r=m[m.channel=='RH']; a[1].plot(pd.PeriodIndex(r.month,freq='M').to_timestamp(),r.value,'-o',color=O,ms=6); a[1].axhline(0,color=MUT,lw=1); a[1].set_ylim(-10,10); a[1].set_ylabel('difference to reference, %RH'); a[1].set_title('Relative humidity reads high, and increasingly so')
    for x in a: x.xaxis.set_major_locator(md.MonthLocator(interval=3)); x.xaxis.set_major_formatter(md.DateFormatter('%b %Y'))
    save(f,'fig1_eye2sky_vs_reference_station.png')
def f2():
    d=pd.read_csv(R+'ssc_drift_partial.csv').sort_values('drift_adj'); d=d[d.nights>=11]; f,a=plt.subplots(figsize=(7.5,3.4),layout='constrained'); y=np.arange(len(d)); a.axvline(0,color=MUT,lw=1); a.hlines(y,d.drift_adj-1.96*d.se_adj,d.drift_adj+1.96*d.se_adj,color=B); a.plot(d.drift_adj,y,'o',color=B,ms=8); a.set_yticks(y,[f'node {int(n)}  ({int(k)} nights)' for n,k in zip(d.node,d.nights)]); a.set_xlabel('change against MeteoSwiss, K per day (weather-adjusted, 95 % interval)'); a.set_title('Node 15 drifts by itself; nodes 7 and 17 do not'); a.grid(axis='y',visible=False); save(f,'fig2_sensorscope_native_drift.png')
def f3():
    d=pd.read_parquet(S+'/data/intel.parquet'); d=d[(d.s>='2004-02-29')&(d.s<'2004-03-07')]; base=d.s-pd.to_timedelta(30.0007*d.epoch,unit='s'); t0=base.quantile(.02); lag=(base-t0).dt.total_seconds()/60; k=lag.abs()<70; g=lag[k].groupby(d.s[k].dt.floor('10min')).max(); f,a=plt.subplots(figsize=(9,3.2),layout='constrained'); a.fill_between(g.index,0,g.values,color=O,alpha=.25,lw=0); a.plot(g.index,g.values,color=O); a.set_ylabel('largest delay, minutes'); a.set_title('Intel Lab: every clock falls behind on 2 March 2004'); a.xaxis.set_major_formatter(md.DateFormatter('%d %b')); a.set_ylim(0); save(f,'fig3_intel_clock_disturbance.png'); print('f3 max',g.max())
def f4():
    b=pd.read_csv(R+'bat_run_audit.csv'); p=pd.read_csv(R+'bat_pdi701_cold_zero.csv'); f,a=plt.subplots(1,2,figsize=(10,3.6),layout='constrained')
    q=b[b.run.str.contains('binary')]; y=np.arange(4)[::-1]; n=['op001 anomalous 1','op001 anomalous 2','op002 normal 1','op002 normal 2']; a[0].barh(y+.19,100*q.flagged,.34,color=B,label='marked as interpolated'); a[0].barh(y-.19,100*q.unfl_midpoint_round,.34,color=O,label='interpolated but not marked'); a[0].set_yticks(y,n); a[0].set_xlabel('share of rows, %'); a[0].set_xlim(0,80); a[0].legend(loc='upper right',fontsize=8.5); a[0].set_title('Binary runs hide interpolation'); a[0].grid(axis='y',visible=False)
    a[1].axhline(0,color=MUT,lw=1); a[1].plot(p.PY23,p.PDI701,'o',color=B,ms=8,mec='white',mew=1.2); a[1].set_xlabel('system pressure PY23, mbar'); a[1].set_ylabel('PDI701 before heating, mbar'); a[1].set_title('PDI701 has no stable zero'); save(f,'fig4_batch_hidden_problems.png')
def f5():
    w=pd.read_csv(R+'summary_wref.csv'); sel=[('sensorscope','temperature','-','SensorScope temperature'),('eye2sky','T','all','Eye2Sky temperature'),('eye2sky','GHI','day_SZA<80','Eye2Sky GHI, daylight'),('utrecht','P_AC','day','Utrecht power, daylight'),('batch','T703','-','Batch T703'),('batch','T709','-','Batch T709'),('batch','T711','-','Batch T711'),('batch','PY23','-','Batch PY23')]; X=[100,300,600,1440,4320]; M=np.array([[(lambda q:q.stuck_s05.iloc[0] if len(q) else np.nan)(w[(w.ds==d)&(w.ch==c)&(w.ent2==e)&(w.Wref==x)]) for x in X] for d,c,e,_ in sel]); cm=LinearSegmentedColormap.from_list('b',['#f1f6fd',B,'#0d3b78']); cm.set_bad('#f3f3f3')
    f,a=plt.subplots(figsize=(7.5,4),layout='constrained'); a.imshow(M,cmap=cm,vmin=0,vmax=1,aspect='auto'); a.set_xticks(range(5),X); a.set_yticks(range(len(sel)),[s[3] for s in sel]); a.grid(False); a.set_xlabel('reference window, samples'); a.set_title('Share of random placements where a stuck value would be visible')
    for i in range(M.shape[0]):
        for j in range(5): a.text(j,i,'not tested' if np.isnan(M[i,j]) else f'{100*M[i,j]:.0f} %',ha='center',va='center',fontsize=8.5,color=MUT if np.isnan(M[i,j]) else 'white' if M[i,j]>.4 else INK)
    for s in a.spines.values(): s.set_visible(False)
    a.set_xticks(np.arange(-.5,5),minor=True); a.set_yticks(np.arange(-.5,len(sel)),minor=True); a.grid(which='minor',color='white',lw=2); a.tick_params(which='both',length=0); save(f,'fig5_stuck_needs_longer_windows.png')
def f6():
    a0=pd.read_csv(R+'event_eclipse_utrecht.csv'); a0['t']=pd.to_datetime(a0.t); f,a=plt.subplots(2,1,figsize=(8,4.6),sharex=True,layout='constrained'); a[0].plot(a0.t,100*a0.pv_med,color=B); a[0].set_ylabel('% of capacity'); a[0].set_title('Median output of 59 Utrecht systems, 20 March 2015'); a[1].plot(a0.t,100*a0.obsc,color=O); a[1].set_ylabel('% covered'); a[1].set_title('Share of the sun covered (computed)'); a[1].set_xlabel('UTC'); a[1].xaxis.set_major_formatter(md.DateFormatter('%H:%M')); save(f,'fig6_real_event_eclipse.png')
def f7():
    m=pd.read_csv(P+'defect_suitability/eligibility_matrix.csv'); order=list(dict.fromkeys(m.defect)); cols=[('eye2sky','GHI','GHI'),('eye2sky','DHI','DHI'),('eye2sky','GTI_30_180','GTI'),('eye2sky','T','T'),('eye2sky','RH','RH'),('utrecht','P_AC','power'),('batch','T703','T703, T709'),('batch','T711','T705, T711, T712'),('batch','T701','heaters (5)'),('batch','FT703','FT703, FT704'),('batch','PDI701','PDI701'),('batch','PDI702','PDI702'),('batch','PY23','PY23'),('batch','FYI702','FYI702'),('batch','LS701','LS701'),('batch','LS702','LS702'),('intel','temperature','temperature'),('intel','light','light'),('sensorscope','temperature','temperature')]
    code={'eligible':0,'conditional':1,'unverified':2,'excluded':3}; col=['#1f6fcb','#a9ccf5','#f3d9a4','#ededed']; sym=['●','◐','?','–']; K=m.set_index(['dataset','variable','defect']).status; M=np.array([[code[K[(d,c,x)]] for d,c,_ in cols] for x in order])
    f,a=plt.subplots(figsize=(11,9.5),layout='constrained'); a.imshow(M,cmap=ListedColormap(col),vmin=-.5,vmax=3.5,aspect='auto'); a.grid(False)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]): a.text(j,i,sym[M[i,j]],ha='center',va='center',fontsize=9,color='white' if M[i,j]==0 else INK,family='Segoe UI Symbol')
    a.set_yticks(range(len(order)),[o.replace('_',' ') for o in order]); a.set_xticks(range(len(cols)),[c[2] for c in cols],rotation=50,ha='left'); a.xaxis.tick_top(); a.tick_params(which='both',length=0)
    a.set_xticks(np.arange(-.5,len(cols)),minor=True); a.set_yticks(np.arange(-.5,len(order)),minor=True); a.grid(which='minor',color='white',lw=1.5)
    for s in a.spines.values(): s.set_visible(False)
    b=0
    for d,n in (('eye2sky','Eye2Sky'),('utrecht','Utrecht'),('batch','Batch distillation'),('intel','Intel Lab'),('sensorscope','SensorScope')):
        k=sum(c[0]==d for c in cols); a.text(b+k/2-.5,len(order)-.1,n if d!='sensorscope' else 'Sensor-\nScope',ha='center',va='top',fontweight='bold',fontsize=9); b+=k; 
        if b<len(cols): a.axvline(b-.5,color=INK,lw=1)
    h=[plt.Rectangle((0,0),1,1,color=c) for c in col]; f.legend(h,[f'{s}  {n}' for s,n in zip(sym,code)],loc='outside lower center',ncol=4,prop={'family':['Segoe UI','Segoe UI Symbol']}); save(f,'fig7_eligibility_map.png')
for k in (sys.argv[2:] or '1234567'): globals()['f'+k]()
