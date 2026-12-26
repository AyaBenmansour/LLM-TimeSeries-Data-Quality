"""Development/test units and held-out events. Deterministic (seed 20261224). All variants of one reference window inherit its unit's split."""
import sys,site; sys.path.append(site.getusersitepackages())
import pandas as pd,numpy as np
M='dataset_preparation/exclusions_and_splits/'; rng=np.random.default_rng(20261224); R=[]
b=pd.read_csv(M+'bat_segments.csv'); runs=sorted(b.entity.unique()); op={r:'/'.join(r.split('/')[:2]) for r in runs}; ops=sorted(set(op.values())); dev=set(rng.choice(ops,10,replace=False))
R+=[('batch',r,'dev' if op[r] in dev else 'test','','','operating point kept together') for r in runs]
u=pd.read_csv(M+'utr_eligible_days.csv'); g=u.groupby(['entity','gain_clock_class']).day.agg(['min','max','size']).reset_index()
st=g[g.gain_clock_class=='stable'].entity.tolist(); d=set(rng.choice(st,13,replace=False))
R+=[('utrecht',e,'dev','2014-01-01','2015-12-31','stable system; dev systems use 2014-2015 only') if e in d else ('utrecht',e,'test','2016-01-01','2017-12-31','stable system; test systems use 2016-2017 only') for e in st]
for k,s in enumerate(pd.date_range('2022-04-14','2023-04-01',freq='14D')): R.append(('eye2sky','OLUOL','dev' if k%3==0 else 'test',s+pd.Timedelta(days=1),min(s+pd.Timedelta(days=14),pd.Timestamp('2023-04-01'))-pd.Timedelta(minutes=1),'14-day block; first day unused as buffer'))
R+=[('intel','all motes','dev','2004-02-29 00:00','2004-03-01 23:59','motes share a room, so split by time'),('intel','all motes','test','2004-03-03 00:00','2004-03-06 23:59','motes share a room, so split by time')]
s=pd.read_csv(M+'ssc_segments.csv',parse_dates=['start','end']); R+=[('sensorscope','all nodes','dev','2007-09-10 00:00','2007-09-20 23:59','nodes share weather, so split by time'),('sensorscope','all nodes','test','2007-09-22 00:00','2007-10-31 23:59','nodes share weather, so split by time')]
R+=[('utrecht','all','held_out_event','2015-03-20 07:30','2015-03-20 12:00','partial solar eclipse, 83 % covered: confirmed genuine event'),('eye2sky','OLUOL','held_out_event','2022-10-25 08:30','2022-10-25 12:00','partial solar eclipse, 27 % covered, under cloud: confirmed event, weak visual signature'),('eye2sky','OLUOL','held_out_event','2022-07-19 00:00','2022-07-20 23:59','regional heat, 36.8 C: confirmed by weather service')]
D=pd.DataFrame(R,columns='dataset unit split start end note'.split()); D.to_csv(M+'splits.csv',index=False); print(D.groupby(['dataset','split']).size())
for a,z in (('2007-09-10','2007-09-21'),('2007-09-22','2007-11-01')): q=s[(s.end>a)&(s.start<z)]; n=((q.end.clip(upper=pd.Timestamp(z))-q.start.clip(lower=pd.Timestamp(a))).dt.total_seconds()/86400).groupby(q.entity).sum().round(1); print('ssc node-days',a,n.to_dict())
k=u[u.entity.isin(st)]; print('utr dev days',len(k[k.entity.isin(d)&(k.day<'2016')]),'test',len(k[~k.entity.isin(d)&(k.day>='2016')]))
