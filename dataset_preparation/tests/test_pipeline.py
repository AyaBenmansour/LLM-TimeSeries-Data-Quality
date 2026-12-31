"""Raw preparation rules: duplicate policy, gaps, clock reset and allocation."""
import numpy as np
import pandas as pd

from dataset_preparation.pipeline.common import canonicalize, RECORDED, UNAVAILABLE
from dataset_preparation.pipeline.regions import groups_for, group_keys, gap_lengths

def test_clock_and_duplicate_provenance():
    f=pd.DataFrame({'timestamp':pd.Timestamp('2004-01-01')+pd.to_timedelta([0,30,30,60,60,120,0,30],unit='s'),
        'source_row':np.arange(8),'temperature':[1,2,2,3,4,5,6,7],'humidity':[10,11,11,12,12,15,16,17]})
    f['wall_time']=f.timestamp
    for c in ['temperature','humidity']: f['m__'+c]=RECORDED
    o,s=canonicalize(f,['temperature','humidity'],30)
    assert o.source_row.tolist()==[0,1,3,5,6,7]
    assert o.period.tolist()==[0,0,0,0,1,1]
    assert o['m__temperature'].tolist()==[0,0,UNAVAILABLE,0,0,0]
    assert o['m__humidity'].eq(0).all()
    assert o.missing_before.tolist()==[0,0,0,1,0,0]
    assert s['duplicates']==2 and s['conflicts']==1

def test_batch_runs_share_operating_point():
    f=pd.DataFrame({'wall_time':pd.date_range('2000-01-01',periods=2,freq='s')})
    names=['ternary/x/run_1','ternary/x/run_2']
    assert all(group_keys('batch',u,f).tolist()==['ternary/x']*2 for u in names)

def test_event_not_eligible_for_train():
    f=pd.DataFrame({'wall_time':pd.to_datetime(['2022-07-18','2022-07-19','2022-07-21'])})
    keys=group_keys('eye2sky','OLUOL',f)
    _,role=groups_for('eye2sky','OLUOL',f,{'eye2sky':dict.fromkeys(keys,'train')})
    assert role.tolist()==['train','held_out_event','train']

def test_native_missing_slots_not_small_irregularity():
    t=(pd.Timestamp('2000-01-01')+pd.to_timedelta([0,30,45,120],unit='s')).to_numpy().astype('datetime64[ns]').astype('int64')
    assert gap_lengths(t,np.array([0,0,2,0]),0,4,30).tolist()==[0,2]
