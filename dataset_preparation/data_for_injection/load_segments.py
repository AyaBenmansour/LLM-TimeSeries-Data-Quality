"""Read the prepared data. Needs pandas and pyarrow.

    import sys; sys.path.append('dataset_preparation/data_for_injection')
    from load_segments import segments, load_segment
    s = segments('long', dataset='eye2sky', defect='drift', split='dev')
    d = load_segment(s.iloc[0])

load_segment returns one row per reading:
    time          time of the reading (batch: time of day)
    value         the reading; missing readings are NaN
    mark          0 recorded, 1 interpolated, 3 missing. PRIVATE: never show it to the LLM
    neighbour_1.. neighbouring sensors at the same time (NaN where absent)
Change only `value`. Drift, bias and scaling apply to marks 0 and 1, but only mark 0 is scored."""
import os, functools
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
TIME = {'eye2sky': 'time_utc', 'utrecht': 'time_utc', 'batch': 'time_of_day', 'intel': 'time_local', 'sensorscope': 'time_local'}
UNIT = {'batch': 'run', 'intel': 'node', 'sensorscope': 'node'}


@functools.lru_cache(maxsize=4)
def _list(use, pilot=False):
    prefix = 'pilot_' if pilot else ''
    return pd.read_csv(os.path.join(HERE, f'{prefix}segments_{use}.csv'), dtype={'unit': str})


def segments(use, dataset=None, defect=None, split=None, *, pilot=False):
    """use: 'long' (drift, bias, scaling) or 'short' (all other defects)."""
    s = _list(use, pilot)
    if dataset: s = s[s.dataset == dataset]
    if split: s = s[s.split == split]
    if defect: s = s[s.defects.str.split().map(lambda d: defect in d)]
    return s.reset_index(drop=True)


@functools.lru_cache(maxsize=8)
def _table(dataset, kind, year=None):
    f = f'utrecht/{kind}_{year}.parquet' if dataset == 'utrecht' else f'{dataset}/{kind}.parquet'
    return pd.read_parquet(os.path.join(HERE, f))


@functools.lru_cache(maxsize=8)
def _neighbours(dataset):
    return pd.read_csv(os.path.join(HERE, f'neighbours_{dataset}.csv'), dtype={'target_unit': str})


def load_segment(s, *, pilot=False):
    ds, year = s.dataset, s.start[:4] if s.dataset == 'utrecht' else None
    v, m, tc = _table(ds, 'values', year), _table(ds, 'marks', year), TIME[ds]
    col = s.unit if ds == 'utrecht' else s.channel
    a, b = (s.start, s.end) if ds == 'batch' else (pd.Timestamp(s.start), pd.Timestamp(s.end))
    if ds in UNIT:
        keep = ((v[UNIT[ds]].astype(str) == s.unit) & (v[tc] >= a) & (v[tc] <= b)).values
        if ds == 'sensorscope': keep = keep & (m[col] != 2).values      # near-duplicate records
        rows = np.flatnonzero(keep)
    else:
        rows = np.arange(v[tc].searchsorted(a), v[tc].searchsorted(b, side='right'))
    v, m = v.iloc[rows], m.iloc[rows]
    d = pd.DataFrame({'time': v[tc].values, 'value': v[col].values.astype(float), 'mark': m[col].values})
    d.loc[d.mark.isin([2, 3]), 'value'] = np.nan  # unavailable, never transform a known invalid sentinel
    if ds in ('intel', 'sensorscope'):
        for i in (1, 2): d[f'neighbour_{i}'] = v[f'neighbour{i}_temperature'].values
    else:
        c = _neighbours(ds)
        c = c[(c.target_unit == s.unit) if ds == 'utrecht' else (c.target_channel == s.channel)]
        c = c[c['rank'] > 0].sort_values('rank')
        if pilot and ds == 'utrecht':
            allocations = pd.read_csv(os.path.join(HERE,'../exclusions_and_splits/pilot_splits.csv'))
            peers = allocations[(allocations.dataset == ds) & (allocations.split == s.split) &
                                (allocations.use == 'synthetic_candidate')].unit
            c = c[c.companion_unit.isin(peers)]
        for i, r in enumerate(c.head(2).itertuples(), 1):
            n = r.companion_unit if ds == 'utrecht' else r.companion_channel
            x = v[n].values.astype(float)
            if n in m: x = np.where(m[n].isin([0, 1]), x, np.nan)
            d[f'neighbour_{i}'] = x
    if len(d) != s.n: raise ValueError(f'{s.segment_id}: expected {s.n} readings, found {len(d)}')
    return d


if __name__ == '__main__':                       # quick test: a few random segments of each dataset
    for use in ('long', 'short'):
        for ds in TIME:
            for _, s in segments(use, ds).sample(4, random_state=0).iterrows():
                d = load_segment(s); assert set(d.mark) <= ({0, 1, 3} if use == 'long' else {0}), s.segment_id
            print('ok', use, ds, list(d.columns[3:]))
