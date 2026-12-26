"""Shortcut (leak) test with the project's own injector: can corrupted cells be found merely because they are off the sensor's decimal grid?"""
import sys,site; sys.path.append(site.getusersitepackages()); sys.path.insert(0,'defect_injection/src')
import numpy as np, pandas as pd
from tsdq import DefectInjector
S=sys.argv[1]; d=pd.read_pickle(S+'/data/eye.pkl'); x=d.loc['2022-06-10':'2022-06-12','T'].dropna(); df=pd.DataFrame({'timestamp':x.index,'sensor_id':'T','value':np.round(x.values,1),'record_id':[f'r{i}' for i in range(len(x))]}); rows=[]
for fam,sub in (('point_outlier','spike'),('point_outlier','glitch'),('burst','global'),('bias',None),('drift',None),('scaling',None),('noise',None),('flat_line','stuck'),('flat_line','saturation')):
    for f in ({'family':sub or fam},{'family':fam,'subtype':sub}):
        try:
            r=DefectInjector({'seed':23,'severity':.8,'metadata':{'T':{'resolution':0.1}},'reference_window':1440 if sub=='stuck' else 100,'plan':[f]}).inject(df); o=r.corrupted if hasattr(r,'corrupted') else r.observations(); m=o.merge(df[['record_id','value']],on='record_id',suffixes=('','_c')); ch=(m.value-m.value_c).abs()>1e-9; off=(m.value*10-(m.value*10).round()).abs()>1e-6
            rows.append((sub or fam,int(ch.sum()),round(off[ch].mean(),3),round(off[~ch].mean(),4))); break
        except Exception as e: err=repr(e)[:160]
    else: rows.append((sub or fam,0,None,err))
R=pd.DataFrame(rows,columns='defect modified_cells offgrid_share_modified offgrid_share_untouched'.split()); print(R.to_string()); R.to_csv('dataset_preparation/test_results/leak_precision.csv',index=False)
