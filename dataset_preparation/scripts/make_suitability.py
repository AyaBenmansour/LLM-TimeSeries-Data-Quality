"""Suitability of each sensor for each defect, by DEFINITION and FORMULA only. No severity value, no injector feature and no acceptance rate enters the verdict.
Definitions: PDF taxonomy, with the team's flat-line definition of 25 Dec 2026 (stuck = normal value held; hard-over = outlier held, local or global; saturation = limit reached).
Inputs: test_results/native_*.csv, test_results/quiet_windows_*.csv, test_results/utr_plateaus_*.csv, defect_suitability/declared_screening.csv. Output: defect_suitability/suitability_by_definition.csv and coverage tables."""
import sys,site,glob; sys.path.append(site.getusersitepackages())
import pandas as pd,numpy as np
P='dataset_preparation/'; Y,G,C,N,U='yes','parts','context','no','unknown'
V=[('eye2sky',c,k,t) for c,k,t in(('GHI','IRR','sunlight'),('DNI','IRR','sunlight'),('DHI','DHI','sunlight'),('GTI_30_180','IRR','sunlight'),('T','TEYE','temperature'),('RH','RH','humidity'))]+[('utrecht','P_AC','PV','power')]+[('batch',c,'TB','temperature') for c in 'T701 T702 T703 T704 T705 T706 T708 T709 T711 T712'.split()]+[('batch','FT703','FT','flow'),('batch','FT704','FT','flow'),('batch','PDI701','PD1','pressure'),('batch','PDI702','PR','pressure'),('batch','PY23','PR','pressure'),('batch','FYI702','FYI','flow'),('batch','LS701','LS','switch'),('batch','LS702','LS','switch'),('intel','temperature','TINT','temperature'),('intel','light','LUX','light'),('sensorscope','temperature','TSSC','temperature')]
F=dict(spike='spike/glitch',glitch='spike/glitch',burst_global='burst',burst_contextual='burst',bias='bias',drift='drift',scaling='scaling',noise='noise',stuck='flat line',hard_over_global='flat line',hard_over_local='flat line',saturation='saturation',bias_whole_window='bias',scaling_whole_window='scaling',missing_mcar='missing',missing_mar='missing',missing_mnar='missing',time_shift='timestamp',time_jitter='timestamp',time_progressive='timestamp',time_duplicate='timestamp',time_dst='timestamp')
FAST=('spike','glitch','burst_global','burst_contextual','hard_over_global','hard_over_local')
def rule(ds,ch,k,d):
    if d.startswith('missing') and ds in('intel','utrecht'): return N,{'intel':'Already 13 to 65 % missing.','utrecht':'Already about 11 % of daylight minutes missing (median system).'}[ds]+' Rule of 25 December 2026: no missingness is injected where much is already missing.',''
    if d=='missing_mar': return C,'Needs another recorded variable that drives the gaps.','Show the driver: '+{'eye2sky':'temperature, humidity or sunlight','utrecht':'a neighbouring system or sun height (only one channel per system)','batch':'another plant sensor','intel':'battery voltage, humidity or light','sensorscope':'humidity, wind or solar panel channels'}[ds]+'.'
    if d=='missing_mnar': return (N,'The channel hardly ever changes, so its value cannot drive gaps.','') if k=='LS' else (C,'The cause is the missing value itself; it cannot be proven from the series alone.','Give the clue in the prompt, for example a sensor limit.')
    if d=='missing_mcar': return Y,'Removing a recorded value gives exact truth. Any pattern works: isolated, block, recurring, periodic, end.',''
    if d.startswith('time_'):
        if d=='time_dst': return (C,'Needs a stated local time zone.','Build a local-time copy first.') if ds in('eye2sky','utrecht') else (N,'No daylight-saving change in the period used.','')
        if ds=='intel': return (G,'Record times lag up to 33 s; on 2 March up to 49 min.','Drop 2 March 2004; errors well above 33 s.') if d!='time_jitter' else (N,'Native times already jitter.','')
        if ds=='batch': return (Y,'Duplicates were removed in the Operation phase.','') if d=='time_duplicate' else (G,'Times were rounded to 1 s by the authors.','Errors of several seconds; Operation phase only.')
        if ds=='sensorscope' and d=='time_duplicate': return G,'46 native near-duplicates.','Drop them first (exclusions file).'
        if ds=='utrecht': return (C if d in('time_shift','time_progressive') else Y),'No clock statement by the authors. Our solar-noon check finds no lasting error above about 20 min.','Shifts of well over 20 min, or a start inside the window.'
        return Y,'Regular native time grid.'+(' Clock agrees with the second station.' if ds=='eye2sky' else ' Clock agrees with the weather service at 10-min level.'),''
    if k=='LS': return N,'On/off switch that almost never changes.',''
    if k=='FYI': return N,'The channel is all zero in one run, emulated from another day in one, and looks synthetic in the binary runs.',''
    if k=='LUX': return N,'Lamps switch on and off, few levels, and the sensor saturates: all of these imitate defects.',''
    if d=='bias_whole_window' or d=='scaling_whole_window':
        b=d[0]=='b'
        if k in('IRR','DHI') and ch!='GTI_30_180' or k=='PV' or k=='TEYE' or(b and(k=='TSSC' or ch in('T703','T709'))): return C,'Present from the first sample, so only a reference can show it.',{'IRR':'Show the second station; error well above 3 to 4 %.','DHI':'Show the second station; error well above 3 to 4 %.','PV':'Show neighbouring systems; 43 stable systems only.','TEYE':'Show the second station.','TSSC':'Show MeteoSwiss; error well above the native 0.5 to 1.8 K.','TB':'Show the other fluid temperatures.'}[k]
        return (N,'The native reading is itself off.','') if k in('RH','PD1') else (U,'No independent instrument to confirm the level or gain.','')
    if k=='RH':
        if d in('drift','scaling','saturation'): return N,{'drift':'Reads 6 % high and moves against the second station.','scaling':'Clipping at 100 % already distorts the gain.','saturation':'Already clipped at 100 % for 41,333 minutes, unflagged.'}[d],''
        return G,'Usable away from the native plateau at 100 %.','Values below 95 %; never trust "unflagged" as "not stuck".'
    if k in('IRR','DHI','PV'):
        W='steady-sky windows in test_results/quiet_windows (about 90 days in Eye2Sky, 160 days per Utrecht system)'; O='show the other sunlight channels' if k!='PV' else 'show neighbouring systems'
        if d in('spike','burst_global','hard_over_global'): return Y,'Almost no native value leaves the global range in daylight.','Daylight. A simple range check also finds these, so report it as baseline.'
        if d=='hard_over_local': return Y,'A constant reading in daylight is not natural.','Daylight.'
        if d in('glitch','burst_contextual','noise'):
            if k=='DHI' and d!='noise': return Y,'Few native look-alikes: 20 in 164,801 daylight minutes.','Daylight; drop the listed candidates.'
            return G,('Clouds make the same shapes: '+('99 to 100 % of GHI candidates also appear at the second station.' if ch=='GHI' else 'of the DNI candidates, 67 to 72 % of short ones also appear at the second station (40 % by chance), so some may be sensor effects.' if ch=='DNI' else 'no second station measures this channel to confirm it.') if k!='PV' else 'Clouds make the same shapes about 35 times per 10,000 minutes.'),W.capitalize()+'; or '+O+'.'
        if d=='bias': return G,'Clouds also move the level suddenly.',W.capitalize()+'; or '+O+'.'
        if d=='drift': return C,('No automatic drift test by the authors; ratio to the second station moves by 3 to 4 %.' if k!='PV' else 'No drift test by the authors.'),('Show the second station; not across 1 Feb 2023.' if k!='PV' else '43 stable systems, neighbours shown.')
        if d=='scaling': return C,'Weather changes the amplitude too.',O.capitalize()+('; not across 1 Feb 2023.' if k!='PV' else '; 43 stable systems.')
        if d=='stuck': return Y,('Longest native constant run in daylight is 5 to 7 min.' if ch!='DNI' and k!='PV' else 'DNI is naturally 0 under cloud.' if ch=='DNI' else 'Authors removed runs of 21 or more equal values; 39 suspicious 20-min windows remain in 175 systems.'),'Daylight'+('; hold a value above 0.' if ch=='DNI' else '; hold longer than 20 min.' if k=='PV' else '.')
        if d=='saturation': return (Y,'No native plateau.','Daylight; the limit is simulated.') if k!='PV' else (G,'71 systems show natural inverter clipping.','Drop the 13 systems clipped on more than 2 % of days, and clipped days elsewhere.')
    if k=='FT':
        if d in('drift','scaling'): return C,'Reflux is controlled, so flow changes are normal.','Show pump and valve signals.'
        return G,'Bubbles cause real spikes; 23 of 38 normal runs carry annotated flow events.','Runs without annotated events; also drop ternary op001 and op035, acetone op006.'
    if k=='PD1':
        if d in('bias','drift','scaling'): return N,'Native zero offset depends on pressure and is as large as the signal.',''
        if d in FAST or d in('noise','stuck','saturation'): return Y,'No native look-alike above the search limit.','Judge relative changes only.'
    if k=='PR':
        if d in('spike','glitch','burst_global','burst_contextual','hard_over_global','hard_over_local','noise','stuck','saturation'): return Y,'No or few native look-alikes above the search limit.'+(' The search is weak here: small ones may remain.' if ch=='PY23' else ''),'Drop ternary op003, op014 and op028 (pressure is stepped by the process).' if ch=='PY23' else 'Drop ternary op014.'
        if d=='bias': return G,'The process itself steps the pressure in a few runs.','Drop ternary op014, op021 and op028.'
        return C,'The process changes pressure on purpose.','Show the set-point or the other pressure.'
    if k=='TSSC' and d.startswith('burst'): return G,'7 short native runs in 80,187 records; nodes 15 and 20 read up to 2.8 K and 1.7 K high for some days.','Nodes 2, 7, 17 and 29 first; drop the listed candidates.'
    if d in FAST:
        return Y,{'TEYE':'No isolated spike in 521,958 minutes; 2 small short runs, both also at the second station.','TB':'No native spike or burst above 0.1 K in 33 normal runs.','TINT':'No spike and one short run in 65,583 records.','TSSC':'One likely real glitch and 7 short runs in 80,187 records.'}[k],{'TSSC':'Drop node 9, the leftover fault codes and the listed candidates.','TINT':'Drop the listed candidate.'}.get(k,'')
    if d=='bias': return {'TEYE':(Y,'All 86 native steps are weather: the second station shows them too.','Drop the listed steps, or show the second station.'),'TB':(Y,'At most 9 native steps per sensor over 33 runs.','Drop the listed steps.'),'TSSC':(G,'21 native steps in 80,187 records. Node 15 reads 2.8 K high on 27 and 28 September and node 20 about 1.7 K, unexplained.','Nodes 2, 7, 17 and 29, offsets clearly above 1.5 K; drop the listed steps.'),'TINT':(G,'The native steps are shared by the other motes, so they are room events. None of 114 untouched windows of 300 records on motes 22, 23 and 45 holds an abrupt lasting change of 2 S.','Motes 22, 23 and 45; keep away from the listed steps.')}[k]
    if d=='drift': return {'TEYE':(C,'Alone, 60 % of untouched 5-hour windows already show a trend of 2 S or more; next to the second station, 0.2 % do.','Show the second station.'),'TB':(C,'No drift check by the authors; the process itself warms up slowly.','Show the other temperatures of the same run.'),'TSSC':(C,'Alone, over half of untouched 10-hour windows already show a trend of 2 S or more. Native drift of 0.06 to 0.08 K per day at nodes 2, 15 and 20; none measurable at 7 and 17.','Nodes 7 and 17 first; end value well above the 1 to 2 K day-to-day difference between nodes. Not node 15 or 20.'),'TINT':(C,'Offsets to the other motes move by up to 0.17 K per day; place and drift cannot be separated.','Show neighbouring motes.')}[k]
    if d=='scaling': return {'TEYE':(C,'Alone, the amplitude between two halves of a 5-hour window naturally changes by up to a factor 5; next to the second station, 1.35.','Show the second station; windows where the temperature moves.'),'TB':(G,'Temperatures barely move in steady operation.','Stretches where the temperature moves.'),'TSSC':(C,'Amplitude changes naturally by a factor 5 to 6 between two halves of a 10-hour window. Daily cycle follows MeteoSwiss, but the native gain already varies from about 0.9 to 1.2.','Change clearly larger than 20 %, starting inside the window; nodes 2, 7, 17 and 29.'),'TINT':(C,'Daily swing differs between places by a factor of 0.5 to 1.9.','Show neighbouring motes; long windows of motes 22, 23 and 45.')}[k]
    if d=='noise': return {'TEYE':(Y,'Native noise is below the 0.1 K recording step; almost no noisy blocks (0.02 %).','Added noise must exceed the step; the PDF gives no rule when natural noise is 0.'),'TB':(Y,'Practically no noisy blocks.','Drop the three runs stored to 0.1 K (ternary op001, op035; acetone op006).'),'TSSC':(G,'Sun and wind make some hours noisy.','Drop nodes 2, 9 and 18, where more than 5 % of blocks are noisy.'),'TINT':(Y,'1 to 3 % noisy blocks.','')}[k]
    if d=='stuck': return {'TEYE':(G,'10 % of minutes lie in natural constant runs of 30 min or more; the longest unflagged one lasts 161 min at 0.0 K.','Daytime or changing weather; the second station must move.'),'TB':(G,'Steady operation is naturally flat.','Stretches where the temperature moves; drop the three runs stored to 0.1 K (flat up to 49 min).'),'TSSC':(Y,'Longest native constant run is 17 records.','Drop node 9. Never hold the value -1.000: it is a native fault code.'),'TINT':(Y,'Longest native constant run is 24 records.','Hold longer than 24 records.')}[k]
    if d=='saturation': return Y,'No native plateau at the top of the range.','The limit is simulated; choose windows that reach it.'
    raise KeyError((ds,ch,k,d))
scan=pd.concat([pd.read_csv(f) for f in glob.glob(P+'test_results/native_scan_*.csv') if 'controls' not in f]); scan=scan[~((scan.ds=='eye2sky')&~scan.channel.isin(['T','RH'])&(scan.entity=='OLUOL'))]
def facts(ds,ch,d):
    q=scan[(scan.ds==ds)&(scan.channel==ch)]; n=q.n.sum()
    if not n: return ''
    f=F[d]
    if f=='spike/glitch' : return f'{int(q.point.sum())} isolated points in {int(n)} samples ({int(q.point_global.sum())} outside global range)'
    if f=='burst': return f'{int(q.run.sum())} short runs in {int(n)} samples'
    if d=='bias': return f'{int(q.step.sum())} lasting steps in {int(n)} samples'
    if f=='noise': return f'median share of noisy blocks {q.noise_blocks_3x_share.median():.3f}'
    if d=='stuck': return f'longest constant run {int(q.flat_longest.max())} samples'
    return ''
try: S_=pd.read_csv(P+'defect_suitability/declared_screening.csv').set_index(['dataset','family'])
except FileNotFoundError: S_=None
R=[]
for ds,ch,k,t in V:
    for d in F:
        v,w,keep=rule(ds,ch,k,d); q=S_.loc[(ds if ds!='eye2sky' else 'eye2sky_weather' if ch in('T','RH') else 'eye2sky_sun',F[d])] if S_ is not None else None
        R.append(dict(dataset=ds,variable=ch,sensor_type=t,defect=d,family=F[d],verdict=v,reason=w,keep_or_drop=keep,native_lookalikes=facts(ds,ch,d),declared_screening=q.level if q is not None else '',declared_detail=q.detail if q is not None else ''))
R=pd.DataFrame(R); R.to_csv(P+'defect_suitability/suitability_by_definition.csv',index=False); print(R.groupby('verdict').size().to_dict(),len(R))
O={Y:0,G:1,C:2,U:3,N:4}; B=R.assign(o=R.verdict.map(O)).sort_values('o').groupby(['defect','dataset']).verdict.first().unstack().loc[list(F)]; T=R.assign(o=R.verdict.map(O)).sort_values('o').groupby(['defect','sensor_type']).verdict.first().unstack().loc[list(F)]
for n,z in(('dataset',B),('sensor_type',T)): z.to_csv(P+f'defect_suitability/suitability_coverage_by_{n}.csv')
c=R[R.verdict.isin([Y,G])]; print(B.to_string()); print(T.to_string()); print(R[R.verdict.isin([Y,G])].groupby('defect').agg(datasets=('dataset','nunique'),sensor_types=('sensor_type','nunique'),variables=('variable','size')).reindex(list(F)).to_string())
