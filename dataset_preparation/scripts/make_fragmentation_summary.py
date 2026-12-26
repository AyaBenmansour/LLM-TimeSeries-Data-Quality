"""One table from test_results/fragmentation_*.csv (see native_06_fragmentation.py). Output: test_results/fragmentation_summary.csv"""
import sys,site,glob; sys.path.append(site.getusersitepackages())
import pandas as pd; P='dataset_preparation/test_results/'
r=pd.concat([pd.read_csv(f) for f in glob.glob(P+'fragmentation_*.csv') if 'summary' not in f]).drop_duplicates(['ds','entity','channel'])
m=pd.read_csv('dataset_preparation/exclusions_and_splits/bat_segments.csv').entity.unique(); r=r[(r.ds!='batch')|r.entity.isin(m)]        # the 33 runs of the masks
def grp(q): 
    if q.ds=='eye2sky': return {'T':'temperature','RH':'humidity'}.get(q.channel,'sunlight')
    return 'temperature' if q.channel[:2]=='T7' else 'flow' if q.channel[:2]=='FT' else 'pressure' if q.ds=='batch' else q.channel
r['sensor']=r.apply(grp,axis=1); R=[]
for (d,s),q in r.groupby(['ds','sensor']):
    if d=='sensorscope': q=q[q.entity.astype(str)!='9']
    o=dict(dataset=d,sensor=s,series=len(q),samples=int(q.B_n.sum()),unexplained=int(q.unexplained.sum()))
    o['one_per_samples']=round(o['samples']/max(o['unexplained'],1))
    for p in 'ABCD': o[p+'_blocks']=int(q[p+'_blocks'].sum()); o[p+'_block50']=int(q[p+'_block50'].median()); o[p+'_w100']=int(q[p+'_w100'].sum()); o[p+'_w300']=int(q[p+'_w300'].sum())
    o['C_vs_B_w100']=round(o['C_w100']/o['B_w100'],2); o['C_vs_B_w300']=round(o['C_w300']/o['B_w300'],2); o['D_vs_B_w300']=round(o['D_w300']/o['B_w300'],2); o['D_with_unexplained']=round(q.D_w300_with_unexplained.sum()/o['D_w300'],2); o['D_free100']=round(q.D_w300_free100.sum()/o['D_w300'],2); R.append(o)
R=pd.DataFrame(R); R.to_csv(P+'fragmentation_summary.csv',index=False); print(R.T.to_string())
