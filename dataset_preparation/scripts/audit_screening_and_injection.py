"""Reproduce the review's core counts without changing any input data.

Run from repository root: python dataset_preparation/scripts/audit_screening_and_injection.py
Jump groups are screening signals, not labels.
"""
from pathlib import Path
from zipfile import ZipFile
import numpy as np
import pandas as pd

P = Path("dataset_preparation/data_for_injection")
RAW = Path("phase1_datasets")


def table(dataset):
    return (pd.read_parquet(P/dataset/"values.parquet"),
            pd.read_parquet(P/dataset/"marks.parquet"))


def audit():
    total = np.zeros(6, dtype=int)
    for f in sorted((RAW/"intel/data/raw").glob("Node*.txt")):
        a = pd.read_csv(f, sep=r"\s+", names="date clock epoch node temp humidity light voltage".split(),
                        on_bad_lines="skip", dtype=str)
        epoch = pd.to_numeric(a.epoch, errors="coerce")
        date = pd.to_datetime(a.date, errors="coerce")
        week = date.ge("2004-02-29") & date.lt("2004-03-07")
        kept = week & ~date.eq("2004-03-02")
        total += [len(a), epoch.diff().lt(0).sum(), week.sum(), epoch[week].diff().lt(0).sum(),
                  kept.sum(), epoch[kept].diff().lt(0).sum()]
    print("Intel: all rows/backward, week rows/backward, excluded Mar 2 rows/backward:", total.tolist())
    v,m = table("intel")
    g = v.groupby("node")
    num = sum(int(x.light.eq(x.light.shift()).sum()) for _,x in g)
    den = sum(len(x)-1 for _,x in g)
    print("Intel light identical adjacent rows:",num,den,num/den)

    v,m = table("sensorscope")
    print("SensorScope prepared -1, by mark:",m.loc[v.temperature.eq(-1),"temperature"].value_counts().to_dict())
    x = v.temperature.where(m.temperature.eq(0))
    k = x.eq(-1)
    near = x.groupby(v.node).shift(1).sub(-1).abs().le(1) & x.groupby(v.node).shift(-1).sub(-1).abs().le(1)
    print("Accepted -1 with adjacent accepted values within 1 C:",int((near&k).sum()),int(k.sum()))
    raw_n = raw_minus = 0
    for f in (RAW/"sensorscope/data/raw").glob("stbernard-meteo-*.txt"):
        if f.stem.endswith("-def"):
            continue
        a = pd.read_csv(f,sep=r"\s+",header=None,usecols=[8],on_bad_lines="skip")
        raw_n += len(a); raw_minus += int(pd.to_numeric(a[8],errors="coerce").eq(-1).sum())
    print("SensorScope raw -1 count/rows:",raw_minus,raw_n)

    files = duplicates = 0
    for f in (RAW/"batch_distillation_plant/data").glob("01_*.zip"):
        with ZipFile(f) as archive:
            for member in archive.namelist():
                if member.lower().endswith(".csv"):
                    a = pd.read_csv(archive.open(member), usecols=["Time"])
                    files += 1; duplicates += int(a.Time.duplicated().any())
    print("Batch files with repeated Time / all sensor CSVs:",duplicates,files)
    v,m = table("batch")
    for allowed in ([0],[0,1]):
        pieces = runs = 0
        for _,g in m.groupby("run"):
            good = g.T703.isin(allowed).to_numpy()
            borders = np.flatnonzero(np.diff(np.r_[False,good,False]))
            n = int(sum(borders[1::2]-borders[::2]>=300))
            pieces += n; runs += bool(n)
        print("T703 marks",allowed,"pieces",pieces,"runs",runs)
    print("Repeated operating points:",v.run.drop_duplicates().str.rsplit("/",n=1).str[0].value_counts().loc[lambda x:x>1].to_dict())

    v,m=table("eye2sky")
    good = np.flatnonzero(m["T"].isin([0,1])&v["T"].notna())
    print("Eye2Sky temperature regions at max_gap=120 (before split boundaries):",1+int((np.diff(good)-1>120).sum()))
    for c in ("GHI","DNI","DHI","T"):
        x=v[c].where(m[c]==0).to_numpy(float)
        d=np.abs(np.r_[np.nan,np.diff(x)])
        limit=np.maximum(10*1.4826*pd.Series(d).rolling(61,center=True,min_periods=20).median().to_numpy(), .3)
        j=d>limit
        edges=np.flatnonzero(np.diff(np.r_[False,np.isfinite(x),False]))
        total=bad=0
        for a,b in zip(edges[::2],edges[1::2]):
            for i in range(a,b-299,300):
                total+=1; bad+=bool(j[i:i+300].any())
        print("Eye2Sky any threshold jump, consecutive accepted groups:",c,bad,total,100*bad/total)
    q=pd.read_csv("dataset_preparation/test_results/quiet_windows_eye.csv")
    for r in q[q.channel.isin(["GHI","DNI","DHI","T"])].itertuples():
        print("Prior classified point/run/step patterns:",r.channel,r.windows300-r.quiet300,r.windows300,
              100*(r.windows300-r.quiet300)/r.windows300)


if __name__ == "__main__":
    audit()
