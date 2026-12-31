"""Light, non-destructive screening in source order. No evaluation windows."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .checks import _is_one_of, _to_number, find_bad_values
from .runs import find_runs
from .clock import clock_periods, nominal_gaps, same_observations
from .checker import (ALL_CHANNELS, PROBLEM_COLUMNS, SEGMENT_COLUMNS,
                      Report, _count, _describe, _make_table, _split_groups)


def check_regions(table, settings):
    problems, segments = [], []
    policy = settings.segments
    usable = dict.fromkeys([ALL_CHANNELS, *settings.channels], 0)
    for group_name, group in _split_groups(table, settings):
        time = group[settings.time.name]
        n = len(group)
        if not n:
            continue

        def record(channel, reason, first, last, lost=0, rows=None):
            first, last = np.asarray(first, dtype=int), np.asarray(last, dtype=int)
            if len(first):
                problems.append(_make_table(time, first, last, group=group_name, channel=channel,
                                            problem=reason, rows=last-first+1 if rows is None else rows,
                                            lost_records=lost))

        def report_mask(channel, reason, mask):
            spans = np.asarray(list(find_runs(mask)), dtype=int).reshape(-1, 2)
            record(channel, reason, spans[:, 0], spans[:, 1])

        valid_time = time.notna().to_numpy()
        backwards = (time.diff() < pd.Timedelta(0)).to_numpy(dtype=bool)
        # An unreadable time is a boundary too. Never reorder or discard a reset period.
        back_rows = np.flatnonzero(backwards)
        record("time", "out_of_order", back_rows-1, back_rows, rows=1)
        report_mask("time", "invalid_timestamp", ~valid_time)

        masks = {}
        for name, limits in settings.channels.items():
            flags = group[limits.flag] if limits.flag else None
            raw = group[name]
            found = find_bad_values(raw, limits, [*settings.missing_codes, *limits.missing_codes], flags)
            if not limits.constraint_source:
                # Unsourced limits are screening hints, never authoritative exclusions.
                found["outside_unverified_range"] = found.pop("impossible_value")
            else:
                found["outside_declared_range"] = found.pop("impossible_value")
            found["ambiguous_code"] = _is_one_of(raw, _to_number(raw), limits.ambiguous_codes).to_numpy(dtype=bool)
            for reason, mask in found.items():
                report_mask(name, reason, mask)
            masks[name] = found

        for period, rows, starts, ends in clock_periods(time):
            canonical = rows[starts]
            repeated = ends-starts > 1
            record("time", "duplicate_timestamp", rows[starts[repeated]], rows[ends[repeated]-1])
            lost, irregular = nominal_gaps(time.iloc[canonical], settings.time.interval, settings.time.tolerance)
            for reason, mask in (("gap", lost > 0), ("irregular_step", irregular)):
                ii = np.flatnonzero(mask)
                record("time", reason, canonical[ii-1], canonical[ii], lost=lost[ii], rows=1)
            places = np.cumsum(1+lost)-1
            unavailable, native_missing = {}, {}
            for name, found in masks.items():
                raw = group[name]
                limits = settings.channels[name]
                missing = found["missing"][canonical].copy()
                invalid = np.logical_or.reduce([mask[canonical] for reason, mask in found.items()
                                                if reason not in {"missing", "ambiguous_code", "outside_unverified_range"}])
                for k in np.flatnonzero(repeated):
                    rr = rows[starts[k]:ends[k]]
                    same = same_observations(raw.iloc[rr])
                    if limits.flag:
                        same &= same_observations(group[limits.flag].iloc[rr])
                    if same:
                        record(name, "duplicate_redundant", [rr[1]], [rr[-1]])
                    else:
                        invalid[k] = True
                        missing[k] = False
                        record(name, "duplicate_conflict", [rr[0]], [rr[-1]])
                native_missing[name] = missing
                unavailable[name] = missing | invalid
                usable[name] += int((~unavailable[name]).sum())
            unavailable[ALL_CHANNELS] = np.logical_or.reduce(list(unavailable.values()))
            native_missing[ALL_CHANNELS] = np.logical_or.reduce(list(native_missing.values()))
            usable[ALL_CHANNELS] += int((~unavailable[ALL_CHANNELS]).sum())
            for name in [ALL_CHANNELS] if settings.channels_together else settings.channels:
                bad = unavailable[name]
                good = np.flatnonzero(~bad)
                if not len(good):
                    continue
                cuts = np.zeros(len(good), dtype=bool)
                if policy.max_gap is not None:
                    cuts[1:] |= np.diff(places[good])-1 > policy.max_gap
                if policy.split_irregular:
                    cuts[1:] |= np.diff(np.cumsum(irregular)[good]) > 0
                for a,b in find_runs(np.ones(len(good), dtype=bool), cuts):
                    if b-a+1 < policy.min_observations:
                        continue
                    lo,hi = good[a],good[b]
                    count = b-a+1
                    holes = int(places[hi]-places[lo]+1-count)
                    missing = int(native_missing[name][lo:hi+1].sum()+lost[lo+1:hi+1].sum())
                    segments.append(_describe(time, canonical[lo], rows[ends[hi]-1],
                                              segment=len(segments), group=group_name, channel=name,
                                              period=period, readings=count, missing=missing,
                                              unusable=holes-missing, nominal_slots=count+holes))
    problems = pd.concat(problems, ignore_index=True) if problems else pd.DataFrame(columns=PROBLEM_COLUMNS)
    segments = pd.DataFrame(segments, columns=[*SEGMENT_COLUMNS, "period", "unusable", "nominal_slots"])
    summary = dict(rows=len(table), usable_rows=usable.pop(ALL_CHANNELS), usable_rows_by_channel=usable,
                   lost_records=int(problems.lost_records.sum()),
                   segments=len(segments), readings_in_segments=int(segments["readings"].sum()),
                   missing_in_segments=int(segments["missing"].sum()), problems=_count(problems),
                   problems_by_channel={str(c): _count(p) for c,p in problems.groupby("channel",sort=False)},
                   mode="regions", warnings=["Screening is not proof of defect-free data. Ambiguous codes and unsourced ranges are reported, not classified."])
    if settings.time.numeric_scale != 1:
        summary["warnings"].append("Scaled numeric clock is a relative sequence coordinate, not a verified wall-clock timestamp.")
    if segments.empty:
        summary["warnings"].append("no segment is found: review problems.csv and the region settings")
    return Report(problems, segments, summary)
