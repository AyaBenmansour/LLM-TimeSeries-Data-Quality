"""SensorScope: daily median of each node minus the median of nodes 2, 7, 17 and 29. Shows the warm days of nodes 15 and 20. usage: ssc_03_node_offsets.py <scratch>"""
import sys,site; sys.path.append(site.getusersitepackages())
import pandas as pd
B=pd.read_parquet(sys.argv[1]+'/data/ssc.parquet'); B=B[B.ok].reset_index(drop=True); B['h']=B.civ.dt.floor('10min')
W=B.pivot_table(index='h',columns='node',values='temperature',aggfunc='median'); d=W.index.date; R=W.sub(W[[2,7,17,29]].median(axis=1),axis=0)
R.groupby(d).median().where(W.groupby(d).count()>70).round(2).to_csv('dataset_preparation/test_results/ssc_node_offsets_daily.csv',index_label='day')
