"""Utrecht PV: stream a multi-GB CSV into a column-chunked float64 parquet cache (lossless). usage: in.csv out.parquet"""
import sys, time, site; sys.path.append(site.getusersitepackages())
import pyarrow as pa, pyarrow.csv as pc, pyarrow.parquet as pq
src, dst = sys.argv[1:3]; t=time.time()
hdr=open(src).readline().strip().split(',')
types={h:pa.float64() for h in hdr[1:]}; types[hdr[0]]=pa.string()
r=pc.open_csv(src, read_options=pc.ReadOptions(block_size=64<<20), convert_options=pc.ConvertOptions(column_types=types))
w=None; n=0; buf=[]; m=0
def flush():
    global w,buf,m
    if not buf: return
    t_=pa.Table.from_batches(buf).combine_chunks()
    if w is None: w=pq.ParquetWriter(dst,t_.schema,compression='zstd',use_dictionary=False)
    w.write_table(t_,row_group_size=1<<22); buf=[]; m=0
for b in r:
    buf.append(b); m+=b.num_rows; n+=b.num_rows
    if m>=500000: flush()
flush(); w.close(); print(dst,n,len(hdr)-1,round(time.time()-t,1),'s')
