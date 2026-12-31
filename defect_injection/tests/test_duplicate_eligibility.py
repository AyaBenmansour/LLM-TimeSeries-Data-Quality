"""Regression for fractional duplicate support with pre-existing missing/rebuilt rows."""
import numpy as np
import pandas as pd
from tsdq import DefectInjector

def test_fractional_duplicates_only_copy_observed_rows():
    n=300
    x=np.arange(n,dtype=float)
    x[::11]=np.nan
    recorded=np.isfinite(x)
    recorded[::7]=False
    f=pd.DataFrame({'timestamp':np.arange(n),'sensor_id':'target','value':x,'scorable':recorded})
    train=pd.DataFrame({'timestamp':np.arange(-n,0),'sensor_id':'target','value':np.arange(n,dtype=float),'scorable':True})
    cfg={'adapter':{'scorable_col':'scorable'}}
    injector=DefectInjector(cfg,seed=17)
    item={'family':'timestamp','subtype':'duplicate','severity':.5,'duration':300,'duration_unit':'samples',
          'params':{'enabled':True,'fraction':.1},'schedule':{'channels':['target']}}
    r=injector.inject(f,[item],training_df=train)
    assert len(r.episodes)==1 and r.masks.scorable.all()
    expected=int(np.floor(recorded.sum()*.1+.5))
    assert len(r.masks)==expected
    assert len(r.corrupted)==len(f)+expected
    assert r.clean.value.isna().sum()==np.isnan(x).sum()
    assert r.masks.clean_value.notna().all()
    assert r.episodes[0]['channel_details']['target']['parameters']['eligible_source_count']==recorded.sum()
