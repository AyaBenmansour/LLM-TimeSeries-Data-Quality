"""What each publisher DECLARED to have screened, per defect family. Source: research_notes/Dataset screening evidence/*.md (primary sources, links there).
level: documented = a test or step that targets this defect is declared for the data; partial = only gross cases, only part of the data, or only by eye; none = no statement found.
Output: defect_suitability/declared_screening.csv"""
import csv
D,P,N='documented','partial','none'
A={
'eye2sky_weather':('eye2sky_screening.md',[
 ('spike/glitch',D,'Values changing by more than 3 K/min or 10 %RH/min were removed (Schmidt et al. 2025, Table 5). Smaller spikes pass.'),
 ('burst',N,'No burst test in the list of 13 tests.'),
 ('bias',N,'Redundancy test "not applied" to temperature and humidity (QC report).'),
 ('drift',N,'"automatic procedures have not been implemented yet"; station comparison is visual (Schmidt et al. 2025, sec. 5).'),
 ('scaling',N,'No statement on calibration of this sensor.'),
 ('noise',N,'No noise test listed.'),
 ('flat line',P,'Tested on fixed 2-hour blocks and flagged, but flagged values stay in the "cleaned" file. Humidity stuck at 100 % is not flagged.'),
 ('saturation',N,'No test; humidity of exactly 100 % passes the upper limit.'),
 ('missing',D,'Marked as missing and left empty.'),
 ('timestamp',N,'Clock synchronisation is mentioned as practice; no test.')]),
'eye2sky_sun':('eye2sky_screening.md',[
 ('spike/glitch',P,'Rate-of-change test "not applied" to sunlight (QC report); only physical limits act.'),
 ('burst',N,'No burst test in the list of 13 tests.'),
 ('bias',P,'"only large deviations between both readings are focused": two diodes must differ by more than 10 to 20 %. Flagged, not removed.'),
 ('drift',N,'"automatic procedures have not been implemented yet" (Schmidt et al. 2025, sec. 5).'),
 ('scaling',P,'Same coarse comparison as bias; new calibration values loaded on 1 Feb 2023.'),
 ('noise',N,'No noise test listed.'),
 ('flat line',N,'Stagnation test "not applied" to sunlight (QC report).'),
 ('saturation',N,'No statement found.'),
 ('missing',D,'Marked as missing; only sensor-cleaning minutes are interpolated.'),
 ('timestamp',N,'Clock synchronisation is mentioned as practice; no test.')]),
'utrecht':('utrecht_screening.md',[
 ('spike/glitch',P,'Negatives and values above 1.025 x the AC limit or 1.4 x clear sky were set to NaN. Spikes inside the limits were not searched.'),
 ('burst',P,'Only whole days with extreme fluctuation were removed (0.05 % of values).'),
 ('bias',N,'No statement found.'),
 ('drift',N,'The words drift, degradation and soiling do not occur in the paper.'),
 ('scaling',P,'Days whose energy differs from the fleet by more than 0.25 were removed; a constant gain error is not visible to this rule.'),
 ('noise',N,'The word noise does not occur in the paper.'),
 ('flat line',D,'Constant or linear runs of 21 or more minutes were set to NaN. Shorter ones stay.'),
 ('saturation',P,'Inverter clipping is recognised and kept, without a flag.'),
 ('missing',D,'Left empty; days with under half of the minutes were removed. Night gaps were set to 0.'),
 ('timestamp',N,'No statement on clock, duplicates or daylight saving.')]),
'batch':('batch_distillation_screening.md',[
 ('spike/glitch',P,'By eye, operation phase only. Small air bubbles are "ignored and not seen as an anomaly".'),
 ('burst',N,'No statement found.'),
 ('bias',P,'Calibration before use for five fluid temperatures; no check in or between runs, no dates or residuals.'),
 ('drift',N,'Drift appears only as an induced fault.'),
 ('scaling',P,'Manufacturer calibration only.'),
 ('noise',N,'No noise screen found.'),
 ('flat line',N,'No check found.'),
 ('saturation',N,'No check found.'),
 ('missing',D,'About 1 % of rows interpolated linearly and marked per row.'),
 ('timestamp',P,'Rounded to 1 s, duplicates dropped. 79 duplicates remain in startup and shutdown.')]),
'intel':('intel_sensorscope_screening.md',[
 ('spike/glitch',P,'By eye; "short-duration faults are manually removed". In our ten files no value was changed.'),
 ('burst',P,'By eye, as "malfunction".'),
 ('bias',P,'By eye on one plot; no reference or neighbour comparison.'),
 ('drift',P,'"first week was free of long-duration faults": by eye, large faults only.'),
 ('scaling',N,'No statement found.'),
 ('noise',P,'By eye, as "malfunction".'),
 ('flat line',P,'By eye, long faults only.'),
 ('saturation',N,'Clipped light values were left in.'),
 ('missing',P,'Known and left in; linear fill without a flag in the other file version.'),
 ('timestamp',N,'No statement found.')]),
'sensorscope':('intel_sensorscope_screening.md',[
 ('spike/glitch',P,'Automatic range check by the owners; short faults repaired by hand by de Bruijn et al. "subtler spikes" are missed.'),
 ('burst',P,'By eye, as "malfunction".'),
 ('bias',P,'Before deployment only: sensors with correlation below 0.98 discarded. An offset does not lower correlation.'),
 ('drift',P,'By eye: each series is cut at the first long fault. Slow drift is not covered.'),
 ('scaling',N,'The correlation test cannot see a gain error.'),
 ('noise',P,'By eye, as "malfunction".'),
 ('flat line',P,'By eye and script; 28 values of the fault code -1.000 were left in.'),
 ('saturation',N,'No statement found.'),
 ('missing',P,'Known and left in; no cause per gap.'),
 ('timestamp',P,'Hourly clock synchronisation by the network; 46 near-duplicate rows remain.')])}
with open('dataset_preparation/defect_suitability/declared_screening.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['dataset','family','level','detail','note'])
    for k,(n,r) in A.items():
        assert len(r)==10,k
        for q in r: w.writerow([k,*q,'research_notes/Dataset screening evidence/'+n])
print('rows',sum(len(r) for _,r in A.values()))
