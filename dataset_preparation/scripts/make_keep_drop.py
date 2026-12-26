"""Keep/drop list: what to use, what to leave out, for which defects, and why. Numbers for Utrecht and batch are read from test_results/, the rest is stated with its evidence file.
Output: defect_suitability/keep_drop_list.csv"""
import sys,site,glob; sys.path.append(site.getusersitepackages())
import pandas as pd; P='dataset_preparation/'
u=pd.concat([pd.read_csv(f) for f in glob.glob(P+'test_results/utr_plateaus_*.csv')]); u['share']=u.clip_days/u.days_with_data
clip=sorted(u[u.share>.02].entity); hold=sorted(u[u.hold_windows>0].entity); st=pd.read_csv(P+'test_results/utr_system_eligibility.csv'); nst=int((st.gain_clock_class=='stable').sum())
assert len(clip)==13 and u.hold_windows.sum()==39 and nst==43,(len(clip),u.hold_windows.sum(),nst)
b=pd.read_csv(P+'test_results/native_candidates_bat.csv'); t=b[b.channel.str.fullmatch('T7..')&b.kind.isin(['point','run'])]; print('batch temperature short candidates',len(t),'largest',t.jump.abs().max(),'K'); assert t.jump.abs().max()<=.1
R=[]
def a(ds,act,what,defects,why,ev): R.append((ds,act,what,defects,why,ev))
S='research_notes/Dataset screening evidence/'
a('eye2sky','keep','Temperature, all months','all defects; drift and scaling with the second station shown','Second station agrees within 0.0 K every month; no isolated spike in 521,958 minutes','test_results/eye_olwin_monthly.csv; test_results/native_scan_eye.csv')
a('eye2sky','keep','GHI, DNI, DHI, tilted sunlight, daylight only','all except drift, scaling and offset-from-start, which need the second station shown','Almost no native defect; clouds are the look-alike','test_results/native_confirm_eye.csv')
a('eye2sky','prefer','Steady-sky windows (about 90 days)','glitch, contextual burst, noise, bias on sunlight','Clouds make the same shapes at other times','test_results/quiet_windows_eye.csv')
a('eye2sky','drop','Every value with a quality flag above 0','all','The "cleaned" file still holds 1,080 flagged temperature and 966 to 4,449 flagged sunlight values','test_results/eye_flag_effects.csv; '+S+'eye2sky_screening.md')
a('eye2sky','drop','Humidity','drift, scaling, saturation, offset or scaling from the start','Reads about 6 % high, stuck at 100 % for 41,333 minutes without a flag',S+'eye2sky_screening.md')
a('eye2sky','drop','Humidity at 95 % and above','all other value defects','Native plateau at 100 %',S+'eye2sky_screening.md')
a('eye2sky','drop','Windows across 1 Feb 2023, 11:00 UTC','bias, drift, scaling on sunlight','New calibration values were loaded',S+'eye2sky_screening.md')
a('eye2sky','drop','Calm hours where temperature does not change','stuck','10 % of minutes lie in natural constant runs of 30 min or more','test_results/native_scan_eye.csv')
a('utrecht','keep','All 175 systems, daylight, values equal in raw and filtered file','spike, global burst, hard-over, stuck above 20 min, jitter, duplicates','Constant runs above 20 min were removed by the authors; global outliers are practically absent','test_results/native_scan_utr*.csv')
a('utrecht','keep','The 43 stable systems only, neighbours shown','drift, scaling, offset or scaling from the start','No drift test by the authors','test_results/utr_system_eligibility.csv')
a('utrecht','prefer','Steady-sky windows (median about 160 days per system in a 28-system sample)','glitch, contextual burst, noise, bias','Clouds make the same shapes','test_results/quiet_windows_utr*.csv')
a('utrecht','drop','Systems clipped on more than 2 % of days: '+' '.join(clip),'saturation','Natural inverter clipping','test_results/utr_plateaus_*.csv')
a('utrecht','avoid','The 39 suspicious held windows, systems: '+' '.join(hold),'stuck, hard-over','Look like short logger freezes','test_results/utr_plateaus_*.csv')
a('utrecht','avoid','All systems','missing (MCAR, MAR, MNAR)','About 11 % of daylight minutes are already missing (median system), mostly in long outages; native gaps are kept as they are','test_results/native_missing_share.csv; test_results/native_missing_pattern_utrecht.csv')
a('batch','keep','Temperatures, operation phase, rows not interpolated, 33 normal runs','spike, glitch, bursts, bias, noise, hard-over, saturation, missing','Practically no native look-alike','test_results/native_scan_bat.csv')
a('batch','drop','Both ethanol (binary) normal runs','all','57.9 % of the rows of one run are unmarked midpoints','EVIDENCE_REGISTER.csv')
a('batch','avoid','Startup and shutdown phases','all','Never labelled; 301 s freeze of all channels in water-mixture op004; 79 duplicate seconds','test_results/ (scripts/verify_01_screening_claims.py)')
a('batch','drop','Water-mixture op001 and op035, acetone-mixture op006','stuck, noise','Stored to 0.1 K, so they are naturally flat for up to 49 min',S+'batch_distillation_screening.md')
a('batch','drop','Flow sensors in runs with annotated flow events, and in water-mixture op001 and op035','spike, glitch, bursts, hard-over, noise','Gas bubbles make real spikes','test_results/native_candidates_bat.csv')
a('batch','drop','PY23 in water-mixture op003, op014, op021 and op028','spike, bursts, bias','The process steps the pressure','test_results/native_candidates_bat.csv')
a('batch','drop','PDI701','bias, drift, scaling','Zero offset depends on pressure and is as large as the signal','test_results/bat_pdi701_cold_zero.csv')
a('batch','drop','FYI702, LS701, LS702','all value defects','Zero, emulated or synthetic flow; switches that hardly change',S+'batch_distillation_screening.md')
a('intel','keep','Temperature','spike, glitch, bursts, noise, stuck above 24 records, hard-over, saturation','One short native run in 65,583 records','test_results/native_scan_int.csv')
a('intel','keep','Temperature of motes 22, 23 and 45','bias starting inside the window','Native steps are shared by the other motes','test_results/drift_scaling_lookalikes.csv')
a('intel','avoid','Temperature, even with neighbouring motes shown','drift, scaling','A third or more of untouched windows already look drifted; no reference; offsets between motes move by up to 0.17 K per day','test_results/native_confirm_int.csv')
a('intel','drop','Light','all value defects','Lamps switch, few levels, clipped at 1847.36 on motes 34 and 45','test_results/int_audit.csv')
a('intel','drop','2 March 2004','all','Record times fall up to 49 min behind','test_results/int_audit.csv')
a('sensorscope','keep','Nodes 2, 7, 17 and 29','all major defects; drift and scaling with other nodes shown, on 7 and 17 first','Best agreement between nodes','test_results/native_confirm_ssc.csv; test_results/ssc_node_offsets_daily.csv')
a('sensorscope','drop','Node 9','all','27 leftover fault codes, 19 repaired values, supply voltage near 0',S+'intel_sensorscope_screening.md')
a('sensorscope','avoid','Nodes 15 and 20','bias, drift, scaling, bursts','Read up to 2.8 K and 1.7 K high on some days, unexplained','test_results/ssc_node_offsets_daily.csv')
a('sensorscope','drop','Node 29, 2007-09-26 14:12:03','all','Leftover fault code','exclusions_and_splits/exclusions_sensorscope.csv')
a('sensorscope','keep and list','Node 2, 2007-09-18 15:41:59; node 15, 2007-09-25 06:00 to 09:00','no defect of the same family there','A one-record jump of -1.7 K and a +6 K jump; suspicious but not proven','exclusions_and_splits/exclusions_sensorscope.csv')
a('sensorscope','drop','Nodes 2, 9 and 18','noise','More than 5 % of stretches are naturally noisy','test_results/native_scan_ssc.csv')
a('sensorscope','drop','46 near-duplicate rows','duplicate timestamps','Native duplicates','exclusions_and_splits/exclusions_sensorscope.csv')
a('sensorscope','avoid','The value -1.000 as a held value','stuck, hard-over','It is the documented fault code of this network',S+'intel_sensorscope_screening.md')
a('intel','avoid','All motes','missing (MCAR, MAR, MNAR)','13 to 65 % of the records are already missing; native gaps are kept as they are','test_results/native_missing_share.csv')
a('all','keep and list','Unexplained jumps (test_results/native_candidates_*.csv)','no defect of the same family on or next to them','No proof that they are faults, so they stay in the series; cutting at each one would split it (test_results/fragmentation_*.csv)','test_results/native_candidates_*.csv; test_results/seen_elsewhere_*.csv')
# basis = why a rule exists. Only "proven" removes data. "natural" and "unexplained" limit where one defect family may be injected.
def basis(r):
    w,act=r[2],r[1]
    if r[3].startswith('missing (MCAR'): return 'much is already missing'
    if act in('keep','prefer'): return 'usable'
    if any(k in w for k in('Unexplained','Nodes 15 and 20','Node 2, 2007','39 suspicious','Startup')): return 'unexplained'
    if any(k in w for k in('quality flag','Node 9','Node 29','2 March','near-duplicate','ethanol','FYI702','-1.000','1 Feb 2023','PDI701')) or w=='Humidity': return 'proven (fault, altered value or logged change)'
    return 'natural behaviour or sensor limit'
D=pd.DataFrame(R,columns='dataset action what defects why evidence'.split()); D.insert(2,'basis',[basis(r) for r in R]); D.loc[D.basis.str.startswith('natural'),'action']='avoid'; D.to_csv(P+'defect_suitability/keep_drop_list.csv',index=False); print(D.groupby(['basis','action']).size()); print(D[['dataset','action','basis','what']].to_string())
