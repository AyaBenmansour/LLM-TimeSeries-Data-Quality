import sys,site; sys.path.append(site.getusersitepackages())
import zipfile,glob,yaml,pandas as pd
z=zipfile.ZipFile(glob.glob(sys.argv[1]+'/00_*.zip')[0]); R=[]
def lab(x):
    if x is None: return None
    if isinstance(x,dict): return x.get('label') or x.get('id') or str({k:lab(v) for k,v in x.items()})[:120]
    return x
for n in z.namelist():
    if not n.endswith('.yaml'): continue
    y=yaml.safe_load(z.read(n)) or {}
    for a in (y.get('anomalies') or []):
        ob=((a.get('wasOriginatedBy') or {}).get('Observation') or {})
        R.append(dict(run='/'.join(n.split('/')[-4:]),id=a.get('id'),beg=str(a.get('hasBeginning')),end=str(a.get('hasEnd')),cat=lab(a.get('hasCategory')),pert=lab(a.get('Perturbation')),mode=lab(a.get('PerturbationMode')),rec=lab(a.get('hasRecoveryAction')),obs=ob.get('label'),sensor=str((((ob.get('madeBySensor') or {}).get('Sensor')) or {}).get('id') if isinstance((ob.get('madeBySensor') or {}).get('Sensor'),dict) else ob.get('madeBySensor')),keys=','.join(a.keys())))
r=pd.DataFrame(R); r.to_csv('dataset_preparation/test_results/bat_anomaly_catalogue.csv',index=False); pd.set_option('display.width',250,'display.max_rows',400,'display.max_colwidth',90)
u=r.drop_duplicates('id'); print('normal files with anomalies:',r[r.run.str.contains('train_normal')].run.nunique()); print('anomalies',len(u),'runs',u.run.nunique()); print(u.cat.value_counts(dropna=False)); print(u.pert.value_counts(dropna=False).head(60)); print(u['mode'].value_counts(dropna=False).head(60)); print(r.obs.value_counts().head(60)); print(r.sensor.value_counts().head(30))
