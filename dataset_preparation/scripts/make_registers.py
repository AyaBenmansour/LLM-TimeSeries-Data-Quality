"""Write defect_suitability/documented_screening.csv and EVIDENCE_REGISTER.csv."""
import csv
P='dataset_preparation/'
fam=['missing','point outlier','burst','flat line','noise','bias','scaling','drift','timestamp']
D={ # level: documented = explicit published test; partial = some channels or visual only; none = nothing found
'eye2sky':['documented: missing-value flag','partial: 3 K/min and 10 %/min limits on T and RH only; physical limits on all','partial: as point outlier','partial: minimum-change test on T and RH only, and it missed the RH plateau','none','partial: two-diode redundancy (10-20 % tolerance), weekly to monthly cleaning','partial: calibration practice, no certificate','partial: visual station comparison; paper says no automatic long-term check','partial: UTC and clock synchronisation stated, no accuracy given'],
'utrecht':['documented: missing cells set, capacity-based removal','documented: capacity and outlier filters','partial: outlier filters','documented: persistence filter, but only 21 or more equal values','none','none','partial: capacity fit cannot see a constant gain error','none','none: UTC stated, no clock statement'],
'batch':['documented: row-level interpolation flag (lost in three binary runs)','partial: expert annotation of anomalies','partial: expert annotation','none','partial: noise faults annotated in anomalous runs','partial: fluid sensors calibrated, no dates or results','partial: nominal tolerance only','partial: drift fault annotated in one anomalous run','partial: times rounded to 1 s and duplicates dropped'],
'intel':['documented: gaps visible through epoch numbers','partial: visual inspection','partial: visual inspection','partial: visual inspection','partial: visual inspection','none','none','partial: visual inspection of long faults','none'],
'sensorscope':['documented: original timestamps kept','partial: visual inspection, 51 values repaired by hand','partial: visual inspection','partial: visual inspection, one frozen run missed','partial: visual inspection','partial: pre-deployment comparison, reject below 0.98 correlation','partial: same comparison','none after deployment','partial: network time synchronisation described']}
with open(P+'defect_suitability/documented_screening.csv','w',newline='',encoding='utf8') as f:
    w=csv.writer(f); w.writerow(['dataset','family','level','detail'])
    for d,v in D.items():
        for a,x in zip(fam,v): l,_,t=x.partition(':'); w.writerow([d,a,l,t.strip() or 'nothing found in the sources read'])
N='research_notes/'; S='scripts/'; R='test_results/'
E=[('E01','protocol','Taxonomy v1 defines nine families; its mixed windows are overridden by the later team decision of one defect per window.','source','important_documents/Taxonomy_and_Injection_Protocol.pdf; README_PHASE1_INVESTIGATION.md',''),
('E02','all','450 source files hashed before the work; archives match the earlier audit.','measured',R+'input_sha256.txt',''),
('E03','eye2sky','497,359 minutes are finite, unflagged and equal in both files on all six channels.','measured',S+'eye_01_provenance.py; '+S+'make_masks.py',R+'eye_flag_effects.csv'),
('E04','eye2sky','The "cleaned" file keeps suspicious values and interpolates 279 cleaning minutes per irradiance channel.','source+measured',N+'01_eye2sky.md; '+S+'eye_01_provenance.py',R+'eye_flag_effects.csv'),
('E05','eye2sky','Against the thermopile station OLWIN on the same roof: GHI −1.3 %, DNI −0.7 %, DHI +1.4 % (median daily ratio); GHI monthly medians 0.973 to 1.009.','measured',S+'eye_06_olwin_reference.py',R+'eye_olwin_monthly.csv'),
('E06','eye2sky','DNI is computed from GHI and DHI by one photodiode logger, so closure is not independent evidence.','source+measured',N+'01_eye2sky.md; '+S+'eye_02_physics.py',''),
('E07','eye2sky','GHI clock lag against OLWIN: median 0.02 min over 293 days; injected 1 and 5 min shifts recovered as 1.02 and 5.02.','measured',S+'eye_06_olwin_reference.py',''),
('E08','eye2sky','Tilted channel: overcast ratio to GHI shows no trend (−0.2 %/yr, 95 % interval −2.3 to 2.1); no instrument in the same plane exists.','measured',S+'eye_02_physics.py',R+'eye_overcast_gti_ghi_ratio.csv'),
('E09','eye2sky','T against the twin sensor: monthly median difference 0.0 K; 95 % of minutes between −0.2 and +0.5 K.','measured',S+'eye_06_olwin_reference.py',R+'eye_olwin_monthly.csv'),
('E10','eye2sky','T against two weather-service stations: +0.04 and +0.11 K, trends of opposite sign.','measured',S+'eye_04_dwd.py',''),
('E11','eye2sky','RH reads +6.1 %RH against the twin, rising 4.7 per year; exactly 100 % for 41,333 unflagged minutes, longest run 2,573 min, while the twin reads 92 to 96 %.','measured',S+'eye_06_olwin_reference.py',R+'eye_olwin_monthly.csv'),
('E12','eye2sky','Twilight geometry puts the clock within about 2 min of UTC; positive controls of 2, 5 and 10 min recovered.','measured',S+'eye_03_twilight_clock.py; '+S+'eye_05_pvgis_controls.py',R+'eye_twilight_clock.csv'),
('E20','utrecht','160.1 M cells are identical in raw and filtered files; 123.6 M are positive. The filter never interpolates or corrects.','measured',S+'utr_02_pairwise.py',R+'utr_pairwise_all175.csv'),
('E21','utrecht','Mid-generation time follows panel azimuth: a south-facing system peaks 0.1 min from solar noon (147 systems, residual sd 2.7 min, largest 8.6).','measured',S+'utr_05_abs_clock_controls.py',''),
('E22','utrecht','43 of 175 systems are stable: gain change under 1 %/yr, monthly scatter under 3 %, no step of 8 % or more. Injected drifts of 2 and 5 %/yr were recovered as 2.0 and 4.9.','measured',S+'utr_04_stability.py; '+S+'utr_05_abs_clock_controls.py',R+'utr_system_eligibility.csv'),
('E23','utrecht','No clock step found; the test recovers about half to two thirds of an injected step (60 min gave 32), so only lasting steps above roughly 20 min are ruled out.','measured',S+'utr_05_abs_clock_controls.py',R+'utr_stability_by_system.csv'),
('E24','utrecht','Hidden linear stretches: 0.05 % of accepted positive cells, longest 11 minutes.','measured',S+'utr_06_linear_runs.py',R+'utr_linear_runs.csv'),
('E30','batch','The authors rounded times to 1 s, dropped duplicate seconds and filled gaps linearly.','source',N+'03_batch_distillation.md',''),
('E31','batch','FYI702 is all zero in one normal run, replayed in op035 and consistent with random numbers in the binary runs.','source+measured',S+'bat_06_verify_claims.py',R+'bat_run_audit.csv'),
('E32','batch','Cold isothermal starts (103 runs): fluid sensors agree within 0.1 to 0.4 K on average, spread 0.2 to 0.9 K.','measured',S+'bat_05_startup_offsets.py',''),
('E33','batch','At the end of two runs T709 lies 0.1 to 0.3 K from the boiling point of 1-butanol at the PY23 pressure.','researcher, not re-run',N+'03_batch_distillation.md',''),
('E34','batch','23 of 38 "normal" runs carry annotated flow artefacts (leaking valve, uneven pump), invisible in the per-second label.','source+measured',S+'bat_07_events_v114.py','exclusions_and_splits/batch_events_v1.1.4_PRIVATE.csv'),
('E35','batch','PDI701 zero offset with a cold column runs from −0.50 mbar at 300 mbar to +0.59 at 700 mbar, as large as its signal.','measured',S+'bat_06_verify_claims.py',R+'bat_pdi701_cold_zero.csv'),
('E36','batch','No redundant instrument exists for FT703, FT704 or PY23.','source',N+'03_batch_distillation.md',''),
('E37','batch','LS701 drops to 0 for 171 samples in 22 of 38 normal runs; LS702 is constant.','measured',S+'bat_06_verify_claims.py',''),
('E38','batch','57.9 % of rows in binary normal_002 are midpoints of their neighbours although the flag says measured. An earlier check of ours missed this.','measured',S+'bat_06_verify_claims.py',R+'bat_run_audit.csv'),
('E40','intel','Temperature codes match a Sensirion SHT11-type sensor (±0.4 K, drift under 0.04 K per year); inferred, not documented.','researcher, not re-run',N+'04_intel_sensorscope.md',''),
('E41','intel','The clean files are unaltered raw data (zero changed values) with 11 to 65 % of epochs missing.','measured',S+'int_01_audit.py',R+'int_audit.csv'),
('E42','intel','Light has 128 levels and saturates at 1847.36 lux in 1,385 rows of mote 34 and 70 of mote 45.','measured',S+'wsn_02_verify_native_defects.py',''),
('E43','intel','On 2 March 2004 all ten clocks lag by up to 49 min (2,583 rows over 60 s). Elsewhere the lag is −3.5 to 33 s.','measured',S+'wsn_02_verify_native_defects.py',''),
('E50','sensorscope','Night-time offsets against MeteoSwiss GSB: +0.45 to +1.83 K.','measured',S+'ssc_01_audit.py',R+'ssc_audit.csv'),
('E51','sensorscope','Weather-adjusted drift against MeteoSwiss: node 15 +0.082, node 20 +0.073, node 2 +0.059 K per day; nodes 7 and 17 none.','measured',S+'ssc_02_drift_partial.py',R+'ssc_drift_partial.csv'),
('E52','sensorscope','Cadence 120 s, no lag at 10-min resolution, 46 near-duplicate records.','measured',S+'ssc_01_audit.py; '+S+'wsn_02_verify_native_defects.py',R+'ssc_audit.csv'),
('E53','sensorscope','Node 9 holds exactly −1.000 for 26 samples on 18 Sept 2007 inside the "clean" file.','measured',S+'wsn_02_verify_native_defects.py',''),
('E54','intel;sensorscope','The benchmark authors state their clean data are "still not entirely guaranteed to be free of all faulty readings"; their injected "bias" is a frozen constant and their "drift" a noisy step.','source',N+'04_intel_sensorscope.md',''),
('E60','protocol','The project injector has no MAR or MNAR generator.','source','defect_injection documentation (data_time.md)',''),
('E61','all','Spike, glitch and hard-over feasibility and natural look-alikes per channel.','measured',S+'compat_run.py',R+'summary_compat.csv'),
('E62','all','Burst acceptance per channel.','measured',S+'compat_run.py',R+'summary_compat.csv'),
('E63','all','Natural steps and ramps of the injected size, by window length.','measured',S+'compat_wref.py',R+'summary_wref.csv'),
('E64','all','Share of windows where a gain change is large enough to matter.','measured',S+'compat_run.py',R+'summary_compat.csv'),
('E65','all','Noise ratio reached by the published rule against segment-scaled noise.','measured',S+'compat_run.py; '+S+'compat_wref.py',R+'summary_compat.csv'),
('E66','all','Stuck-value acceptance by window length.','measured',S+'compat_wref.py',R+'summary_wref.csv'),
('E67','all','Saturation acceptance and natural plateaus.','measured',S+'compat_run.py',R+'summary_compat.csv'),
('E70','protocol','The project injector leaves full floating-point precision: every changed spike, glitch, burst, bias, drift and scaling cell was off the 0.1 grid, no untouched cell was.','measured',S+'leak_01_precision.py',R+'leak_precision.csv'), ('E71','all','No isolated or short native look-alike above the search limit for Eye2Sky and batch temperatures beyond the listed candidates; counts per sensor.','measured',S+'native_01_scan.py',R+'native_scan_eye.csv; '+R+'native_scan_bat.csv'),
 ('E72','eye2sky','GHI candidates 99 to 100 % and all temperature candidates also seen at the second station.','measured',S+'native_03_confirm.py',R+'native_confirm_eye.csv'),
 ('E73','all','Sensitivity of the native-defect search on planted jumps.','measured',S+'native_02_controls.py',R+'native_scan_controls.csv'),
 ('E74','utrecht','71 systems show natural clipping, 13 on more than 2 % of days; 39 suspicious held windows.','measured',S+'native_05_utr_plateaus.py',R+'utr_plateaus_0.csv'),
 ('E75','sensorscope','Nodes 15 and 20 read up to 2.8 and 1.7 K above the median of nodes 2, 7, 17 and 29 between 26 and 29 September 2007.','measured',S+'ssc_03_node_offsets.py',R+'ssc_node_offsets_daily.csv'),
 ('E76','sensorscope','The ten stations were selected because of their faults (Nguyen et al. 2013).','source','research_notes/Dataset screening evidence/intel_sensorscope_screening.md','')]
with open(P+'EVIDENCE_REGISTER.csv','w',newline='',encoding='utf-8-sig') as f: w=csv.writer(f); w.writerow('id dataset finding basis source_or_script result_file'.split()); w.writerows(E)
