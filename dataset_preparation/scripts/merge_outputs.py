"""Merge partial outputs. usage: merge_outputs.py <scratch>. Writes summary_wref.csv, utr_linear_runs.csv, exclusions_and_splits/utr_eligible_days.csv."""
import sys,site; sys.path.append(site.getusersitepackages())
import pandas as pd,glob
S=sys.argv[1]; P='dataset_preparation/'; g=lambda p:pd.concat(map(pd.read_csv,sorted(glob.glob(p))))
w=g(P+'test_results/wref_*.csv'); w['ent2']=w.entity.astype(str).str.split('|').str[-1].where(w.ds.isin(['utrecht','eye2sky']),'-'); k=['ds','ent2','ch','Wref']; c=[x for x in w.columns if x.split('_')[0] in('stuck','ramp','step','noise')]
q=w[w.windows>0].groupby(k)[c].median().round(2); q['entities']=w.groupby(k).size(); q.reset_index().to_csv(P+'test_results/summary_wref.csv',index=False)
g(S+'/data/utr/lin?.csv').to_csv(P+'test_results/utr_linear_runs.csv',index=False)
e=pd.read_csv(P+'test_results/utr_system_eligibility.csv').rename(columns={'ID':'entity'})[['entity','gain_clock_class']]; d=g(S+'/data/utr/elig?.csv').merge(e).sort_values(['entity','day']); d.to_csv(P+'exclusions_and_splits/utr_eligible_days.csv',index=False); print(len(q),len(d))
