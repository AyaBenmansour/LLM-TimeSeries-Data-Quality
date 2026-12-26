"""Generate defect_suitability/eligibility_matrix.csv from explicit rules + measured feasibility tables. Status meaning:
eligible = usable with the published masks and the injector's own rejection rules; conditional = usable only with the stated restriction, protocol change or companion channel;
unverified = nothing contradicts it but a needed check could not be made; excluded = do not use."""
import sys,site; sys.path.append(site.getusersitepackages())
import pandas as pd,yaml
P='dataset_preparation/'; tax=yaml.safe_load(open(P+'defect_suitability/taxonomy.yaml',encoding='utf8'))['subtypes']; IDS=[t['id'] for t in tax]
C=pd.read_csv(P+'test_results/summary_compat.csv'); C=C[~C['sub'].isin(['all'])|~C.ds.isin(['eye2sky','utrecht'])|C.ch.isin(['T','RH'])]; C=C.set_index(['ds','ch']); W=pd.read_csv(P+'test_results/summary_wref.csv'); W=W[~((W.ent2=='all')&~W.ch.isin(['T','RH']))]
E_,K_,N_,X_='eligible','conditional','unverified','excluded'
ch=dict(eye2sky=['GHI','DNI','DHI','GTI_30_180','T','RH'],utrecht=['P_AC'],batch=['T703','T705','T709','T711','T712','T701','T702','T704','T706','T708','FT703','FT704','PDI701','PDI702','PY23','FYI702','LS701','LS702'],intel=['temperature','light'],sensorscope=['temperature'])
def cls(d,c):
    if d=='eye2sky': return {'T':'T_eye','RH':'RH','GTI_30_180':'GTI'}.get(c,'RSI')
    if d=='utrecht': return 'PV'
    if d=='intel': return 'T_int' if c=='temperature' else 'LUX'
    if d=='sensorscope': return 'T_ssc'
    if c in('T703','T709'): return 'T_fluid'
    if c in('T711','T712','T705'): return 'T_head'
    if c[0]=='T': return 'T_heat'
    return {'FT703':'FT','FT704':'FT','PDI701':'PDI1','PDI702':'PDI2','PY23':'PY','FYI702':'FYI','LS701':'LS1','LS702':'LS2'}[c]
SM=('T_eye','T_int','T_ssc','T_fluid','T_head','T_heat'); BAT=('T_fluid','T_head','T_heat','FT','PDI1','PDI2','PY','FYI','LS1','LS2'); IRR=('RSI','GTI','PV')
LONG={'T_eye':'Wref 1440 samples (1 day) or more','T_ssc':'Wref 600 samples (20 h) or more','T_fluid':'Wref 4320 s; such windows contain interpolated seconds (longest clean stretch 1976 s), which keep their value and are never scored; first show that this is acceptable for the defect','T_heat':'Wref 4320 s; such windows contain interpolated seconds (longest clean stretch 1976 s), which keep their value and are never scored; first show that this is acceptable for the defect','T_head':'Wref 4320 s, or 1440 s for T705; interpolated seconds keep their value and are never scored; first show that this is acceptable for the defect'}
REF={'RSI':('strong','E05 E06 E07'),'GTI':('partial','E08'),'T_eye':('strong','E09 E10'),'RH':('contradicted','E11'),'PV':('partial','E20 E21 E22'),'T_fluid':('partial','E32 E33'),'T_head':('partial','E32'),'T_heat':('weak','E32'),'FT':('weak','E34 E36'),'PDI1':('contradicted','E35'),'PDI2':('weak','E35'),'PY':('partial','E33'),'FYI':('weak','E31'),'LS1':('weak','E37'),'LS2':('weak','E37'),'T_int':('partial','E40 E41'),'LUX':('contradicted','E42'),'T_ssc':('strong','E50 E51')}
def rule(k,c,s):
    r=lambda st,why,cond='',ev='':(st,why,cond,ev)
    # ---- missing values
    if s.startswith('missing'):
        if k=='LS2' and s in('missing_mar','missing_mnar'): return r(X_,'The channel never changes, so value-dependent removal is undefined.')
        if k=='LS1' and s=='missing_mnar': return r(X_,'Binary channel; no upper tail to censor.')
        if s in('missing_mar','missing_mnar'):
            return r(K_,'The reference is adequate, but the injector has no MAR or MNAR generator yet.','Implement the generator first; '+('MNAR needs at least 3 excursions above the chosen quantile in the window.' if s=='missing_mnar' else 'name the driver channel and keep it visible.')+(' Restrict to motes 22 and 45.' if k in('T_int','LUX') else ''),'E60')
        if k in('T_int','LUX'): return r(K_,'11 to 65 % of epochs are already missing, so an injected isolated gap looks like a native one.','Motes 22 and 45 only; score against the union of native and injected masks; score repair only on injected cells.','E41')
        if s=='missing_whole_channel' and k in('PV','T_ssc'): return r(K_,'Only one measured channel per device in the accepted file.','Provide at least two entities in the same window, or treat it as an entity-level outage.')
        if s=='missing_multichannel' and k in('PV','T_ssc'): return r(K_,'Needs several entities rather than several channels.','Use at least three systems or nodes in one window.')
        if k in('LS1','LS2'): return r(K_,'Detectable, but repair is trivial because the switch is almost always 1.','Use for detection and localisation, not for repair scores.','E37')
        return r(E_,'Removing a recorded value creates exact ground truth, whatever the native calibration.','Take injected cells only from the eligible segments; keep native gaps in a separate mask.')
    # ---- time defects
    if s.startswith('ts_'):
        if s=='ts_dst':
            if k in('RSI','GTI','T_eye','RH'): return r(K_,'UTC series cover two transitions (30 Oct 2022, 26 Mar 2023).','Build a local-time view first, then corrupt it. Only two independent events.','E12')
            if k=='PV': return r(K_,'UTC series cover eight transitions in 2014-2017 for each system that spans them.','Build a local-time view first, then corrupt it. Systems share the same eight dates.','E21')
            return r(X_,'No daylight-saving transition falls inside the usable period'+(' and only time of day is stored.' if k in BAT else '.'))
        if k in('T_int','LUX'):
            if s=='ts_shift': return r(K_,'Recorded times already lag the epoch grid by 0 to 33 s.','Exclude 2 March 2004; use shifts of at least 5 steps (150 s).','E43')
            return r(X_,'Native packet timing varies as much as the injected defect, so labels would be ambiguous.','','E43')
        if k in BAT:
            if s=='ts_shift': return r(K_,'The published 1 s grid was rebuilt by the authors; absolute time is not certified.','Onset inside the window, or shift one channel group against the others (needs unshifted companions).','E30')
            if s in('ts_jitter','ts_progressive'): return r(K_,'Times are stored in whole seconds; mild levels fall below that resolution.','Write sub-second times for every window, clean ones included, so that the format does not reveal the defect.' if s=='ts_jitter' else 'Accumulated offset of at least 3 s by the end of the window.','E30')
            return r(E_,'The authors removed duplicate seconds, so injected ones are unambiguous.','','E30')
        if k=='T_ssc': return r(K_ if s=='ts_duplicate' else E_,'Regular 120 s cadence; clock agrees with MeteoSwiss at 10-min resolution.' if s!='ts_duplicate' else '46 native near-duplicates exist.','Remove the native near-duplicates first (listed in the exclusions file).' if s=='ts_duplicate' else 'For whole-window shifts, use at least 10 minutes and supply MeteoSwiss as reference.' if s=='ts_shift' else '','E52')
        ev='E07 E12' if k!='PV' else 'E21 E23'
        if s=='ts_shift': return r(E_,'Onset inside the window needs only the regular native grid, which is confirmed.','For whole-window shifts use at least 5 min and supply solar geometry or a neighbour.'+(' T and RH are offset by one record against the twin station.' if k in('T_eye','RH') else ''),ev)
        return r(E_,'Regular native grid with no duplicates; clock drift is bounded well below the injected sizes.' ,'Clock error and rate change must be reported separately.' if s=='ts_progressive' else 'Synthetic only: native jitter below one minute is invisible.' if s=='ts_jitter' else '',ev)
    # ---- value defects: switches
    if k in('LS1','LS2'): return r(X_,'Binary level switch: '+('constant in every normal run.' if k=='LS2' else 'almost constant, with unexplained native zeros in 22 of 38 normal runs.'),'','E37')
    if k=='LUX':
        if s in('spike','glitch','hard_over'): return r(K_,'Only 128 native levels, and lamps cause real jumps.','Values below 1847 lux, output rounded to the sensor levels, neighbours supplied. Low priority.','E42')
        return r(X_,'Lamp switching, 7-bit steps, frequent repeats and native saturation all imitate this defect.','','E42')
    if s=='spike':
        if k in SM or k=='PY': return r(E_,'Natural isolated excursions are almost absent (0 to 1 per 1000 samples).','','E61')
        if k=='RH': return r(K_,'Upward spikes would exceed 100 %.','Downward spikes only, away from the 100 % plateau.','E11 E61')
        if k in IRR: return r(K_,'Fences lie beyond the physical maximum, so most accepted spikes are physically impossible.','Report a plain range check as baseline; do not present as a hard test.','E61')
        if k=='FT': return r(K_,'Real bubble spikes are annotated in 23 normal runs.','Only the 13 runs without annotated events.','E34')
        return r(K_,'Natural excursions occur at 0.2 to 2.7 per 1000 samples.','K of at least 5.','E61')
    if s=='glitch':
        if k in SM: return r(E_,'Accepted in 72 to 100 % of draws; natural look-alikes in at most 5.5 % of windows.','','E61')
        if k=='FYI': return r(X_,'Accepted in only 6 to 9 % of draws.','','E61')
        if k=='FT': return r(K_,'Real bubble spikes look the same.','Only the 13 runs without annotated events.','E34')
        if k in IRR: return r(K_,'Fast clouds look the same in one channel.','Daylight only; supply '+('neighbouring systems.' if k=='PV' else 'the other irradiance channels.'),'E61')
        return r(K_,'Accepted in 22 to 89 % of draws.','Report the acceptance rate.','E61')
    if s=='burst_global':
        if k in SM: return r(E_,'Accepted in every draw at high severity.','','E62')
        if k in('GTI','PV','RSI'): return r(K_ if c=='DHI' else X_,'DHI only: accepted in 90 % of daylight draws at high severity.' if c=='DHI' else 'Cloud edges are already faster than the required onset rate; 0 % of daylight draws accepted.','High severity, daylight.' if c=='DHI' else '','E62')
        if k=='RH': return r(X_,'No draw accepted at high severity.','','E62')
        return r(K_,'Accepted mainly at high severity (55 to 100 %).','Severity of at least 0.5.','E62')
    if s=='burst_contextual':
        if k in SM: return r(K_,'Accepted in 5 to 40 % of draws at low severity and 18 to 75 % at high severity.','Severity of at least 0.5; report rejected draws, because accepted windows are not a random sample.','E62')
        if k=='RH': return r(K_,'Accepted in 17 to 36 % of draws.','Severity of at least 0.5, away from the 100 % plateau.','E62')
        return r(X_,'Fewer than one draw in five is accepted'+(' (often none).' if c!='DHI' else '.'),'','E62')
    if s in('bias_whole','scaling_whole'):
        b=s=='bias_whole'
        if k=='T_eye': return r(E_ if b else K_,'The twin station agrees within about 0.5 K, far below the smallest offset (1.85 K).','Supply the OLWIN temperature.' if b else 'Supply OLWIN; window of at least one day so the gain has something to act on.','E09')
        if k=='RSI': return r(K_,'Native error against the thermopile station is about 1 to 3 %.','Supply OLWIN; corrupt GHI, DNI and DHI together for a realistic photodiode fault; injected change of at least 10 %.','E05 E06')
        if k=='GTI': return r(N_,'No independent instrument measures this plane.','','E08')
        if k=='PV': return r(K_,'Absolute gain is uncertified, but 43 systems are stable against the network.','Stable systems only; supply at least three neighbours'+('; daylight only' if b else '')+'.','E20 E22')
        if k=='T_ssc': return r(K_ if b else N_,'Nodes read 0.45 to 1.83 K above MeteoSwiss.' if b else 'Native gain against the reference is not separated from exposure effects.','K of at least 1 (about 4.8 K); supply MeteoSwiss.' if b else '','E50')
        if k=='T_fluid': return r(K_ if b else N_,'T703 and T709 agree with the other fluid sensors to about 1 K in cold starts.' if b else 'Only one-point checks exist.','K of at least 1 (about 1.8 to 2.4 K); supply the companion temperatures.' if b else '','E32 E33')
        if k in('RH','PDI1','LUX'): return r(X_,{'RH':'The channel itself reads about 6 %RH high.','PDI1':'Native zero offset of −0.5 to +0.7 mbar, as large as the signal.'}[k],'','E11' if k=='RH' else 'E35')
        return r(N_,'No independent check of absolute level'+(' or gain' if not b else '')+' could be made.')
    if s=='bias_onset' or s.startswith('drift') :
        d=s!='bias_onset'
        if k=='T_eye': return r(E_,'No native change against the twin station (monthly median difference 0.0 K).','Wref up to 600 for K below 0.5: over a full day, weather steps imitate mild levels in half the windows.','E09 E63')
        if k=='T_ssc': return r(E_ if not d else K_,'Native drift is at most 0.08 K per day; the smallest injection is 1.2 K.','' if not d else 'Nodes 2, 7, 15, 17, 20, 29; windows of at most one day.','E51 E63')
        if k in('T_fluid','T_heat'): return r(E_ if not d else K_,'Within-run steps of this size are rare for windows up to 600 s.','' if not d else 'Windows up to 600 s, or K of at least 1; the process itself drifts over an hour.','E63')
        if k=='T_int': return r(K_,'No reference instrument; only neighbouring motes and the datasheet.','K of at least 0.5; supply neighbouring motes; exclude 2 March.','E40 E63')
        if k=='T_head': return r(K_,'Very small scale (S 0.11 to 0.78 K) puts mild levels below the sensor tolerance (about 0.2 K).','Injected size of at least 0.5 K.','E32 E63')
        if k=='RH': return r(K_,'Slow native upward drift (4.7 %RH per year) is negligible within days, but clipping deforms the shape.','Values below 90 %RH; windows of at most 3 days; K of at least 0.5.','E11')
        if k in IRR: return r(K_,'Native change is small, but clouds imitate '+('a ramp of K=1 in 16 to 52 %' if d else 'a step of K=0.25 in 24 to 72 %')+' of windows.','K of at least 1 and companions supplied ('+('stable systems, neighbours' if k=='PV' else 'other irradiance channels, OLWIN')+'). Not across '+('a calibration block boundary.' if k!='PV' else 'a detected gain step.'),'E05 E63' if k!='PV' else 'E22 E63')
        if k=='FT': return r(K_,'Flow control and bubbles imitate mild levels in about half the windows.','Runs without annotated events; K of at least '+('3.' if d else '1.'),'E34 E63')
        return r(K_,'Natural '+('ramps of K=1 occur in 43 to 51 %' if d else 'steps of K=0.25 occur in 16 to 77 %')+' of 100 s windows.','K of at least '+('3.' if d else '1; Wref of at least 600 s.'),'E63')
    if s=='scaling_onset':
        if k in IRR: return r(K_,'The change is large enough in 48 to 98 % of daylight windows, but clouds change the amplitude too.','Daylight; gain of at least 1.5 or at most 0.6; companions supplied.','E64')
        if k in('T_heat','T_fluid','T_eye','T_int'): return r(K_,'In a 100-sample window the signal barely moves, so a gain change has almost no effect.','Window of at least '+('1440 samples' if k=='T_eye' else '1440 s' if k in BAT else 'one day')+'; reject windows whose change is below 0.5 S.','E64')
        if k=='RH': return r(X_,'Clipping at 100 % already distorts the native gain.','','E11')
        return r(K_,'Large enough mainly at gains near 3 or 0.25.' if k=='T_ssc' or k=='T_head' else 'Large enough, but native variance changes with the process.','Gain of at least 2 or at most 0.5'+('; Wref of at least 600.' if k=='T_ssc' else '.'),'E64')
    if s=='noise':
        if k=='T_eye': return r(K_,'0.1 K rounding gives zero local noise in about half the segments.','Segment-scaled noise with a floor of one resolution step; re-round the output.','E65')
        if k=='RH': return r(K_,'Rounding gives zero global noise scale.','As for T, and away from the 100 % plateau.','E65')
        return r(K_,'The published noise scale (whole-series residual) is zero or far too small here.' if k in IRR+('T_int',) else 'Works for part of the runs only: the achieved ratio ranges from about 1 to 4 when 3 is intended.','Replace it with segment-scaled noise and re-round the output'+('; daylight only.' if k in IRR else '.'),'E65')
    if s=='stuck':
        if k in LONG: return r(K_,'With Wref 100 the signal moves too little for a hold to be visible.','Severity of at least 0.5. '+LONG[k]+(', excluding the 1080 natural low-gradient minutes.' if k=='T_eye' else '.'),'E66')
        if k=='T_int': return r(N_,'Accepted in 2 % of draws at Wref 100 and 300; day-long windows contain native gaps and were not tested.','','E66')
        if k in IRR: return r(E_,'Daylight signal moves enough in 69 to 80 % of draws at Wref 600.','Daylight. A repeat check will find most cases, so report it as baseline.','E66')
        if k=='RH': return r(X_,'43-hour native constant runs at 100 % are unflagged.','Could be reconsidered below 90 %RH.','E11')
        return r(E_ if k in('PDI2','PY') else K_,'Accepted in about 90 % of draws from Wref 300.','' if k in('PDI2','PY') else {'FT':'Runs without annotated events.','PDI1':'Relative change only.','FYI':'Real-valued runs only (exclude op001 and op035).'}[k],'E66')
    if s=='hard_over':
        if k in SM or k=='PY': return r(E_,'The held level is outside the observed range but physically possible.','','E61')
        if k=='RH': return r(K_,'A high rail would exceed 100 %.','Low side only.','E11')
        if k in IRR: return r(K_,'The level exceeds the physical maximum in almost every daylight draw.','Report a plain range check as baseline.','E61')
        return r(K_,'Feasible, but sensor ranges are not documented.','Call it "constant outside the observed interval", not a hardware rail.','E61')
    if s.startswith('saturation'):
        if k=='RH': return r(X_,'Natively clipped at 100 % for 41,333 minutes.','','E11')
        if k=='T_int': return r(K_,'Works only when the window contains the daily peak.','One-day windows that include the peak; synthetic cap, not a hardware limit.','E67')
        soft=' Soft version: compare with the clean sensor response, not with a hard plateau.' if s.endswith('soft') else ''
        if k=='PV': return r(K_,'Some inverters clip natively.','Systems without a natural plateau near capacity; daylight.'+soft,'E67')
        if k=='FT': return r(K_,'Bubble peaks inflate the upper tail.','Runs without annotated events.'+soft,'E34')
        if k=='FYI': return r(X_ ,'Accepted in 0 to 16 % of draws.','','E67')
        return r(E_,'Any window with at least 3 samples beyond the cap works (5 to 38 % of random windows at low severity, 30 to 100 % at high).','Select such windows on purpose; synthetic cap, not a hardware limit.'+soft,'E67')
    raise KeyError((k,s))
TASK={'eligible':'detect;classify;localise;quantify;mitigate','conditional':'detect;classify;localise;quantify*;mitigate*','unverified':'none until checked','excluded':'none'}
SEG={'eye2sky':'eye','utrecht':'utr','batch':'bat','intel':'int','sensorscope':'ssc'}; doc=pd.read_csv(P+'defect_suitability/documented_screening.csv').set_index(['dataset','family']); fam={t['id']:t['family'] for t in tax}; R=[]
for d,cs in ch.items():
    for c in cs:
        k=cls(d,c); m=C.loc[(d,c)] if (d,c) in C.index else None; m=m.iloc[0] if isinstance(m,pd.DataFrame) else m
        for t in tax:
            s=t['id']; st,why,cond,ev=rule(k,c,s); f=''
            if m is not None:
                g=lambda x:'' if pd.isna(m[x]) else f'{m[x]:.2f}'
                f={'spike':lambda:f"plausible share s0/s1 {g('spike_ok_plaus_s0')}/{g('spike_ok_plaus_s1')}",'glitch':lambda:f"accepted s0/s1 {g('glitch_ok_s0')}/{g('glitch_ok_s1')}",'burst_global':lambda:f"accepted s0/s1 {g('burstG_ok_s0')}/{g('burstG_ok_s1')}",'burst_contextual':lambda:f"accepted s0/s1 {g('burstC_ok_s0')}/{g('burstC_ok_s1')}",'scaling_onset':lambda:f"material s0/s1 {g('scal_mat_up_s0')}/{g('scal_mat_up_s1')}",'noise':lambda:f"noise ratio reached at target 3: {g('noise_q_med_s1') or 'none added'}",'saturation_hard':lambda:f"accepted s0/s1 {g('sat_ok_s0')}/{g('sat_ok_s1')}"}.get(s,lambda:'')()
            w=W[(W.ds==d)&(W.ch==c)]
            if s=='stuck' and len(w): f='accepted at s=0.5 by Wref: '+', '.join(f'{int(a)}:{b:.2f}' for a,b in zip(w.Wref,w.stuck_s05))
            if s=='bias_onset' and len(w): f='natural K=0.25 / K=1 steps by Wref: '+', '.join(f'{int(a)}:{x:.2f}/{y:.2f}' for a,x,y in zip(w.Wref,w['step_mimic_K0.25'],w.step_mimic_K1))
            if s.startswith('drift') and len(w): f='natural K=1 ramps by Wref: '+', '.join(f'{int(a)}:{x:.2f}' for a,x in zip(w.Wref,w.ramp_mimic_K1))
            R.append(dict(dataset=d,variable=c,variable_group=k,defect=s,family=t['family'],code=t['code'],core=t['core'],status=st,documented_screening=doc.level.get((d,t['family']),'none'),independent_reference=REF[k][0],measured_feasibility=f,reason=why,conditions=cond,tasks=TASK[st],evidence=' '.join(dict.fromkeys((ev+' '+REF[k][1]).split())),window_source=f'exclusions_and_splits/{SEG[d]}_'+('eligible_days' if d=='utrecht' else 'segments')+'.csv' if st in(E_,K_) else ''))
M=pd.DataFrame(R); M.to_csv(P+'defect_suitability/eligibility_matrix.csv',index=False,encoding='utf-8-sig'); print(len(M),M.status.value_counts().to_dict()); print(pd.crosstab(M.dataset,M.status)); print(M.pivot_table(index='defect',columns=['dataset'],values='status',aggfunc=lambda s:''.join(s.str[0])).reindex(IDS).to_string())
