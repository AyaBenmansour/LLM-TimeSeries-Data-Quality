"""Corrected context files. Starts from the existing context pack (unchanged on disk) and applies the corrections found here.
dataset_context/<ds>/llm_input_context_NO_LABELS.yaml : the only file that may reach the evaluated model.
dataset_context/<ds>/<ds>_context.yaml : team only; adds provenance, native problems, limits and eligibility."""
NM_=dict(eye='eye2sky',utr='utrecht',bat='batch',int='intel',ssc='sensorscope')
import sys,site; sys.path.append(site.getusersitepackages())
import yaml,pandas as pd,os,copy
yaml.SafeDumper.ignore_aliases=lambda *a:True
OLD='phase1_datasets/Phase1_Context_Pack/Phase1_Context_Pack/'; P='dataset_preparation/'; M=pd.read_csv(P+'defect_suitability/eligibility_matrix.csv').fillna(''); EV=pd.read_csv(P+'EVIDENCE_REGISTER.csv'); SP=pd.read_csv(P+'exclusions_and_splits/splits.csv').fillna('')
DS={'eye2sky':('eye2sky_oluol','eye'),'utrecht':('utrecht_pv','utr'),'batch':('batch_distillation','bat'),'intel':('intel_lab','int'),'sensorscope':('sensorscope','ssc')}
def fix(d,c):
    e=c['environment']; o=c['observation_times']; r=c['interpretation_rules']; ch=c['measured_channels']
    if d=='eye2sky':
        e.pop('elevation_m_above_mean_sea_level',None); e['altitude_m_above_sea_level']=21; e['sensor_height_m_above_ground']=15; e['siting']='Roof top. Temperature and humidity describe roof conditions, not a standard 2 m screen.'
        ch['DNI']['sensor']='Calculated by the logger from GHI, DHI and solar elevation; not a separate instrument'; ch['DHI']['sensor']='Same photodiode as GHI, read while the shadow band passes'
        for v in ch.values(): v['published_resolution']='0.1'
        ch['T']['nominal_accuracy']='±0.3 to 0.4 °C (datasheet)'; ch['T']['response']='about 2 minutes, so true one-minute jumps are damped'; ch['RH']['nominal_accuracy']='±2 % (10-90 %), ±4 % (0-100 %) (datasheet)'
        r+=['GHI, DNI and DHI come from one photodiode; a gain fault of that sensor would move all three.','Night values of GHI, DNI and DHI are published as exactly zero.','Relative humidity cannot exceed 100 % and may stay at that value in humid weather.']
    if d=='utrecht':
        r+=['The published quality-controlled series sets night values to zero.','Power is reported in watts with sub-watt resolution; exact repeats of non-zero values are unusual.']; o['daylight_saving']='None in the stored UTC times'
    if d=='batch':
        o['construction']='Times are rounded to whole seconds; missing seconds were filled by the publishers on a regular grid.'
        r+=['Gas bubbles in the distillate line can produce short real peaks in FT703 and FT704.','PDI701 and PDI702 are small differential pressures; their absolute zero is not certified.','Heater temperatures T702, T704 and T706 follow a controller that uses T703.']
        for v,s in (('FT703','±0.06 % of reading (nominal)'),('FT704','±0.06 % of reading (nominal)'),('PY23','±0.05 % of reading (nominal)'),('PDI701','±1 % of reading (nominal)'),('PDI702','±1 % of reading (nominal)'),('FYI702','±15 % of reading (nominal)')):
            if v in ch: ch[v]['nominal_accuracy']=s
    if d=='intel':
        o.pop('regular_interpolated_interval_seconds',None); o['nominal_interval_seconds']=30; o['interval_note']='Source page says 31 s; the epoch counter advances every 30.0 s'; o['timezone']='local civil time (Pacific), inferred from daylight'; o['timestamp_note']='Times are logging times; small irregular delays and many absent epochs are normal for this radio network.'; e['sampling']='One reading per epoch of about 30 s; many epochs are absent.'
        ch['temperature']['resolution']='0.0098 °C'; ch['light']['resolution']='128 discrete levels, multiples of 0.46; highest reportable level 1847.36'
    if d=='sensorscope':
        o['timezone']='Swiss summer time, UTC+2 for the whole period'; ch['temperature']['resolution']='0.01 °C'; ch['temperature']['nominal_accuracy']='±0.3 °C (station design)'
    c['context_version']='3.0.0'; c['usage_policy']['task_scope']='At most one data-quality defect may be present. None may be present.'; return c
LIM={'eye2sky':['RH reads about 6 %RH high and is clipped at 100 % (41,333 unflagged minutes)','no independent instrument for the tilted plane','calibration state may change on 13 April 2022, 10 May 2022, 1 February 2023 and 27 February 2023','the file called cleaned keeps suspicious values and interpolated cleaning minutes'],
'utrecht':['absolute power gain is not certified','only 43 of 175 systems pass the stability screen','quality control removed long constant runs and values above capacity, so those defects are easy to spot','clock steps shorter than about a month, or below roughly 20 min, are not ruled out'],
'batch':['both binary normal runs excluded: about 58 % interpolated rows','FYI702 excluded in op001 and op035','flow artefacts annotated in 23 of 38 normal runs','PDI701 zero offset depends on pressure','LS701 shows native one-second zeros','no absolute time, no calibration dates'],
'intel':['11 to 65 % of epochs missing','2 March 2004 excluded: clocks up to 50 min late','light saturates and has 128 levels','no calibration record'],
'sensorscope':['nodes read 0.45 to 1.83 K above the pass reference','nodes 15 and 2 drift by 0.06 to 0.08 K per day (node 20 probably)','node 9 frozen at −1.000 on 18 September 2007','nodes 6, 9, 18, 19 cover only 4 to 6 days']}
PROV={'eye2sky':'Reference cells are finite, flag 0 and equal in the flagged and cleaned files.','utrecht':'Reference cells are equal in the raw and filtered files, inside daylight (sun above 10 degrees).','batch':'Reference rows have interpolation flag 0, belong to normal Operation, and lie outside annotated flow artefacts for FT703 and FT704.','intel':'Reference rows are original records of the author-selected week; the interpolated grid is not used.','sensorscope':'Reference rows match the raw station file; hand-repaired values are removed.'}
for d,(f,k) in DS.items():
    os.makedirs(P+'dataset_context/'+f,exist_ok=True); c=fix(d,yaml.safe_load(open(OLD+f+'/llm_input_context_NO_LABELS.yaml',encoding='utf8')))
    def strip(x):
        if isinstance(x,dict): return {a:strip(b) for a,b in x.items() if a not in('evidence','context_evidence')}
        return [strip(i) for i in x] if isinstance(x,list) else x
    w=lambda p,o,h:open(p,'w',encoding='utf8').write(h+yaml.safe_dump(o,sort_keys=False,allow_unicode=True,width=110))
    w(P+f'dataset_context/{f}/llm_input_context_NO_LABELS.yaml',strip(c),'# Static context for the evaluated model. Contains no labels, dates of problems, masks or statistics of the reference.\n')
    m=M[M.dataset==d]; full=copy.deepcopy(strip(c)); full.update(visibility='TEAM ONLY. Never give this file to the evaluated model.',audit_date='2026-12-24',reference_definition='Recorded values accepted for relative injection. The injected change is exact; the physical truth is not known.',provenance_rule=PROV[d],known_limits=LIM[d],
      masks=dict(eligible=f'../../exclusions_and_splits/{k}_'+('eligible_days.csv' if d=='utrecht' else 'segments.csv'),exclusions=None if d=='utrecht' else f'../../exclusions_and_splits/exclusions_'+NM_[k]+f'.csv',policy='../../exclusions_and_splits/README.md'),
      reconstruction_policy=dict(as_context='allowed only if marked as filled',as_scoring_truth='never'),
      splits=dict(file='../../exclusions_and_splits/splits.csv',units=SP[SP.dataset==d].groupby('split').size().to_dict()),
      eligibility={v:{s:g[g.status==s].defect.tolist() for s in('eligible','conditional','unverified','excluded') if (g.status==s).any()} for v,g in m.groupby('variable',sort=False)},
      evidence={r.id:r.finding for r in EV.itertuples() if d in r.dataset or r.dataset=='all'})
    w(P+f'dataset_context/{f}/{f}_context.yaml',full,'# TEAM ONLY: contains audit findings. The model sees only llm_input_context_NO_LABELS.yaml.\n')
print(open(P+'dataset_context/eye2sky_oluol/llm_input_context_NO_LABELS.yaml',encoding='utf8').read()[:1500])
