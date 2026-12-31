"""Pilot planning utilities. Group allocation precedes injection and windowing."""
from __future__ import annotations

import math
import numpy as np
import pandas as pd

SEVERITIES = (.2, .5, .8)
REPLICATES = 3
WINDOW_LENGTH = 300
PILOT_LONG_FRACTION = .15  # experimental corpus-level coverage ceiling, not physical law


def assign_splits(groups, *, forced_test=(), ratios=(.70, .15, .15), seed=20261229, chronological=False):
    """Indivisible groups; exact ratios need not be achievable for small datasets.

    Forced test groups may exceed the target share. Never split a group or
    silently move a held-out event into development to meet a ratio.
    """
    groups = sorted(set(groups))
    forced = set(forced_test)
    if not forced <= set(groups):
        raise ValueError("forced groups must exist")
    if len(groups) < 3 or len(ratios) != 3 or min(ratios) <= 0 or not math.isclose(sum(ratios), 1):
        raise ValueError("need at least three groups and three positive ratios summing to one")
    n = len(groups)
    # Round by largest remainder, then guarantee each set at least one group.
    target = np.asarray(ratios)*n
    counts = np.floor(target).astype(int)
    for k in np.argsort(-(target-counts), kind="stable")[:n-int(counts.sum())]:
        counts[k] += 1
    for k in np.flatnonzero(counts == 0):
        donor = int(np.argmax(counts))
        counts[donor] -= 1
        counts[k] += 1
    while counts[2] < len(forced):
        donor = int(np.argmax(counts[:2]))
        if counts[donor] <= 1:
            raise ValueError("forced test groups leave insufficient development groups")
        counts[donor] -= 1
        counts[2] += 1
    remaining = [g for g in groups if g not in forced]
    if not chronological:
        np.random.default_rng(seed).shuffle(remaining)
    return {**dict.fromkeys(remaining[:counts[0]], "train"),
            **dict.fromkeys(remaining[counts[0]:counts[0]+counts[1]], "validation"),
            **dict.fromkeys(remaining[counts[0]+counts[1]:], "test"),
            **dict.fromkeys(forced, "test")}


def observation_blocks(timestamps, hours=24):
    """Partition a region BEFORE placing defects. No merging or overlaps."""
    t = pd.DatetimeIndex(timestamps)
    if not np.isfinite(hours) or hours <= 0 or t.hasnans or not t.is_monotonic_increasing or t.has_duplicates:
        raise ValueError("need a positive block duration and a strictly increasing clock")
    if not len(t):
        return []
    # Anchor at the first source observation; blocks are independent scenarios,
    # not evidence that a physical fault is repaired at the boundary.
    block_id = (t-t[0]) // pd.Timedelta(hours=hours)
    edges = np.r_[0, np.flatnonzero(np.diff(block_id))+1, len(t)]
    return [(int(a), int(b)) for a,b in zip(edges[:-1], edges[1:])]


def long_episode_budget(n_records, duration, max_fraction=PILOT_LONG_FRACTION):
    """Maximum complete non-overlapping episodes at a given actual support length."""
    if type(n_records) is not int or n_records < 0 or type(duration) is not int or duration < 1:
        raise ValueError("invalid record count or duration")
    if not np.isfinite(max_fraction) or not 0 <= max_fraction <= 1:
        raise ValueError("max_fraction must be in [0,1]")
    return math.floor(n_records * max_fraction) // duration


def validate_training_reference(training, allocation, dataset):
    """Verify declared source-group membership and, where meaningful, time ranges.

    This checks metadata consistency, not the authenticity of the supplied values.
    Batch runs have relative time-of-day axes, so source group is mandatory but
    cannot be validated by comparing their artificial calendar times.
    """
    if not {"source_group", "split", "timestamp"} <= set(training.columns) or not training.split.eq("train").all():
        raise ValueError("pilot reference must declare source_group and split=train for every row")
    allowed = allocation[(allocation.dataset==dataset)&(allocation.split=="train")&
                         (allocation.use=="synthetic_candidate")]
    for group, rows in training.groupby(training.source_group.astype(str), sort=False):
        ranges = allowed[allowed.group.astype(str)==group]
        if ranges.empty:
            raise ValueError("training reference contains a non-training source group")
        if dataset == "batch":
            continue
        times = pd.to_datetime(rows.timestamp)
        valid = pd.Series(False,index=rows.index)
        for r in ranges.itertuples():
            valid |= times.between(pd.Timestamp(r.start), pd.Timestamp(r.end))
        if not valid.all():
            raise ValueError("training reference contains times outside its declared training group")
