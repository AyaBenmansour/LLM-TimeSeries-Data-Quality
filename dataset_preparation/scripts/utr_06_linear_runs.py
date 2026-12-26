"""Search accepted Utrecht cells for hidden linear interpolation / holds: runs of >=5 samples with |second difference|<=0.05 W."""
import sys,site; sys.path.append(site.getusersitepackages())
import numpy as np,pandas as pd,pyarrow.parquet as pq
D=sys.argv[1]; k,K=int(sys.argv[2]),int(sys.argv[3]); f=pq.ParquetFile(D+'/raw.parquet'); g=pq.ParquetFile(D+'/fil.parquet'); C=[c for c in f.schema.names if c.startswith('ID')][k::K]; R=[]
for c in C:
    a=f.read([c]).column(0).to_numpy().astype(float); b=g.read([c]).column(0).to_numpy().astype(float); ok=(a==b)&(a>5); d=np.abs(np.diff(a,2))<=.05; d&=ok[2:]&ok[1:-1]&ok[:-2]; x=np.flatnonzero(np.diff(np.r_[0,d.astype(int),0])); L=x[1::2]-x[::2]+2; R.append((c,int(ok.sum()),int((L>=5).sum()),int(L[L>=5].sum()),int(L.max()) if len(L) else 0))
pd.DataFrame(R,columns='ID accepted runs_ge5 cells longest'.split()).to_csv(f'{D}/lin{k}.csv',index=False)
