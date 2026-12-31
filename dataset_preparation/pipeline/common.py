"""Common source-order normalization and status codes."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd

from fyp_checker.clock import clock_periods, nominal_gaps, conflicting_duplicates

RECORDED, RECONSTRUCTED, UNAVAILABLE, MISSING, OUTSIDE = 0,1,2,3,9
ROOT=Path(__file__).resolve().parents[2]
RAW=ROOT/'phase1_datasets'
PREP=ROOT/'dataset_preparation'
OUTPUT=PREP/'data_for_injection/rebuilt'
INTERVAL={'batch':1,'eye2sky':60,'intel':30,'sensorscope':120,'utrecht':60}


def available(values):
    return np.where(np.isfinite(values),RECORDED,MISSING).astype('uint8')


def canonicalize(frame, channels, interval, tolerance=0):
    """Canonical rows are a derived view; originals are not edited.

    Status 2 never asserts a physical fault: unavailable for reference/injection.
    Source row IDs, wall clock, period and count of duplicate originals retained.
    """
    if frame.empty:
        return frame.copy(),dict(rows=0,canonical=0,unreadable=0,periods=0,duplicates=0,conflicts=0)
    out=[]; conflicts=0; duplicates=0
    for period,rows,starts,ends in clock_periods(frame.timestamp):
        canonical=rows[starts]
        part=frame.iloc[canonical].copy()
        part['period']=period
        part['duplicate_count']=ends-starts
        duplicates+=int((ends-starts-1).sum())
        part['missing_before'],part['irregular_step']=nominal_gaps(part.timestamp,pd.Timedelta(seconds=interval),pd.Timedelta(seconds=tolerance))
        for c in channels:
            status='m__'+c
            conflict=conflicting_duplicates(frame[c],frame[status],rows,starts,ends)
            if len(conflict):
                part.loc[part.index[conflict],status]=UNAVAILABLE
                conflicts+=len(conflict)
        out.append(part)
    result=pd.concat(out,ignore_index=True) if out else frame.iloc[:0].copy()
    return result,dict(rows=len(frame),canonical=len(result),unreadable=int(frame.timestamp.isna().sum()),periods=len(out),
                       duplicates=duplicates,conflicts=conflicts)


def write_unit(out,dataset,unit,frame,channels,stats,src):
    folder=out/dataset
    folder.mkdir(parents=True,exist_ok=True)
    # ASCII stable name, no path controlled by a ZIP member.
    key=hashlib.sha256(unit.encode()).hexdigest()[:16]
    name=f'{key}.parquet'
    frame.to_parquet(folder/name,index=False,compression='zstd')
    return dict(dataset=dataset,unit=unit,path=f'{dataset}/{name}',channels=' '.join(channels),
                source=str(src),**stats)


def source_manifest(paths):
    return [dict(path=str(p.relative_to(ROOT)),size=p.stat().st_size,mtime_ns=p.stat().st_mtime_ns) for p in sorted(set(paths))]


def dump(path,obj):
    path.write_text(json.dumps(obj,indent=2,default=str)+'\n',encoding='utf8')


def write_source_hashes(out):
    """Fingerprint the exact source snapshots; reject a changed source."""
    inputs=json.loads((out/'sources.json').read_text(encoding='utf8'))
    inputs+=json.loads((out/'utrecht_sources.json').read_text(encoding='utf8'))['sources']
    inputs+=source_manifest([PREP/'exclusions_and_splits/exclusions_batch.csv',
                             PREP/'exclusions_and_splits/splits.csv'])
    fingerprints=[]
    for row in inputs:
        p=ROOT/row['path']
        before=p.stat()
        if before.st_size!=row['size'] or before.st_mtime_ns!=row['mtime_ns']:
            raise ValueError(f'Source changed since preparation: {p}')
        with p.open('rb') as f:
            digest=hashlib.file_digest(f,'sha256').hexdigest()
        after=p.stat()
        if before.st_size!=after.st_size or before.st_mtime_ns!=after.st_mtime_ns:
            raise ValueError(f'Source changed while hashing: {p}')
        fingerprints.append(dict(row,sha256=digest))
    dump(out/'source_sha256.json',fingerprints)
    return fingerprints
