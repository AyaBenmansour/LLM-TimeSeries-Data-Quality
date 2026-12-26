"""Utrecht for sharing: only the 43 systems with a split (targets and neighbours of all segments), daylight rows only, one file per year. Lossless. usage: prepare_05_utrecht_for_sharing.py 2014|2015|2016|2017 | check
data_for_injection/utrecht/values_<year>.parquet and marks_<year>.parquet. The full files (175 systems, day and night, 1.2 GB) stay on the computer that built them."""
import sys,site,os; sys.path.append(site.getusersitepackages())
import pyarrow as pa,pyarrow.parquet as pq,numpy as np,pandas as pd
A=sys.argv[1]; P='dataset_preparation/'; O=P+'data_for_injection/utrecht_all_systems/'; N=P+'data_for_injection/utrecht/'; os.makedirs(N,exist_ok=True)
sp=pd.read_csv(P+'exclusions_and_splits/splits.csv'); I=sorted(sp[(sp.dataset=='utrecht')&(sp.unit!='all')].unit)
if A!='check':
    h=pq.read_table(O+'values.parquet',columns=['time_utc','sun_height_deg']); y=h['time_utc'].to_numpy().astype('datetime64[Y]').astype(int)+1970; m=pa.array((y==int(A))&(h['sun_height_deg'].to_numpy()>=9.99))
    pq.write_table(pq.read_table(O+'values.parquet',columns=['time_utc','sun_height_deg']+I).filter(m),N+f'values_{A}.parquet',compression='zstd',compression_level=9,use_dictionary=False); pq.write_table(pq.read_table(O+'marks.parquet',columns=['time_utc']+I).filter(m),N+f'marks_{A}.parquet',compression='zstd',compression_level=9); print(A,*(round(os.path.getsize(N+f'{k}_{A}.parquet')/1e6,1) for k in('values','status')),'MB'); sys.exit()
bad=0; g=pd.concat([pd.read_csv(P+f'data_for_injection/segments_{u}.csv',usecols=['dataset','unit','start','end','n']) for u in('long','short')]); g=g[g.dataset=='utrecht']; g['a']=pd.to_datetime(g.start); g['b']=pd.to_datetime(g.end); t=[pq.read_table(N+f'values_{y}.parquet',columns=['time_utc'])['time_utc'].to_numpy() for y in range(2014,2018)]; t=np.concatenate(t).astype('datetime64[ms]'); i=np.searchsorted(t,g.a.values.astype('datetime64[ms]')); j=np.searchsorted(t,g.b.values.astype('datetime64[ms]'))
print('segments complete in the small files:',bool((j-i+1==g.n.values).all()),len(g)); full=pq.read_table(O+'values.parquet',columns=['time_utc'])['time_utc'].to_numpy().astype('datetime64[ms]'); k=np.searchsorted(full,t); e=0
for c in I:
    a=np.concatenate([pq.read_table(N+f'values_{y}.parquet',columns=[c])[c].to_numpy() for y in range(2014,2018)]); b=pq.read_table(O+'values.parquet',columns=[c])[c].to_numpy()[k]; s=np.concatenate([pq.read_table(N+f'marks_{y}.parquet',columns=[c])[c].to_numpy() for y in range(2014,2018)]); r=pq.read_table(O+'marks.parquet',columns=[c])[c].to_numpy()[k]; e+=int((~((a==b)|(np.isnan(a.astype(float))&np.isnan(b.astype(float))))).sum()+(s!=r).sum())
print('cells different from the full files:',e)
