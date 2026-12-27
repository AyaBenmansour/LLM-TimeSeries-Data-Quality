"""Step 2 and step 3: build the two datasets from the checked series and the human decisions.

Dataset B (original, labelled)
    The full original series. Every value gets one label per channel:
    ``allowed`` (normal), ``real_defect`` (+ its type), ``event`` (real event, e.g. a leak or a
    shutdown), ``pending`` (flag not decided yet) or ``boundary`` (a break that is not data loss,
    e.g. a non-existent DST hour). Gaps in the time axis are labelled too (between two rows).
    B is used to test the LLM on real defects. Nothing is injected in B.

Dataset A (clean + injected)
    Clean pieces of the same series: the series is cut at every real defect, pending value,
    boundary and gap, and never joined back. Events stay inside the pieces, marked so that
    nothing is injected on top of them. Pieces shorter than ``segments.min_points`` of the
    dataset's config are dropped. A is written as real data: ``A_data.parquet`` holds the clean
    values only (one column per channel, empty outside its pieces), the piece number of every
    value, and an event marker; ``A_pieces.csv`` is its table of contents. The injector reads A
    with ``load_piece`` / ``load_dataset_a`` and never needs the original files.

Step 3: approval per dataset
    ``approve`` stores a fingerprint of B's labels, A's pieces and A's data in
    ``reviews/approvals/<dataset>.json``. The data part is a hash of the table's content, not of
    the file bytes, so the same data gives the same fingerprint on every computer.
    ``load_piece`` refuses a dataset that is not approved, or that changed after the approval
    (new decisions, new data, new code).

Where the labels come from, in this order of authority:
1. the human decisions (``reviews/decisions_*.csv``; latest ``decision_date`` per item wins);
2. automatic facts: an empty / non-numeric value or a recording gap is a real defect of type
   Missing Values; a publisher-documented event is an event; a structural flag of the checker
   that nobody decided is a real defect;
3. a suspicious flag (hold / review) that nobody decided is ``pending`` (cut out of A);
   a statistical candidate that nobody decided stays ``allowed`` (that is the checker's design:
   statistical candidates are sample-checked, not removed).
A human ``boundary`` on a value overrides the automatic Missing Values label of that value.
When a value has several labels, the strongest is kept: real_defect > pending > boundary >
event > allowed (every label is still listed in B_labels.csv).
"""
from __future__ import annotations

import hashlib
import json
import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

from .context import load_catalog
from .ingest import read_job
from .pipeline import DEFAULTS, REPO, _resolved_spec, load_config
from .screen import select_channels

ALLOWED, EVENT, BOUNDARY, PENDING, DEFECT = 0, 1, 2, 3, 4
LABEL_NAMES = {ALLOWED: "allowed", EVENT: "event", BOUNDARY: "boundary", PENDING: "pending", DEFECT: "real_defect"}
CUTS = (BOUNDARY, PENDING, DEFECT)            # labels that cut the series in A
DATASETS_OUT = REPO / "results" / "datasets"
REVIEWS = REPO / "reviews"
APPROVALS = REVIEWS / "approvals"

DECISION_LABEL = {"confirmed_measurement_defect": DEFECT, "structurally_invalid": DEFECT,
                  "documented_process_event": EVENT, "observed_process_event": EVENT,
                  "boundary": BOUNDARY, "plausible_normal_operation": ALLOWED}

DEFECT_TYPES = ("Missing Values", "Flat Line", "Point Outlier", "Burst", "Noise", "Bias", "Drift", "Scaling",
                "Timestamp", "Invalid Value")
RULE_TYPE = {
    "recording_gap": "Missing Values", "missing_value_empty": "Missing Values",
    "missing_value_marker": "Missing Values", "zero_electricity_reading": "Missing Values",
    "long_exact_constant": "Flat Line", "all7_exact_freeze": "Flat Line", "all7_analog_freeze": "Flat Line",
    "lower_load_pair_constant": "Flat Line", "calendar_day_copy_of_previous_day": "Flat Line",
    "full_row_exact_repeat_forward_fill_candidate": "Flat Line", "partial_multichannel_staleness": "Flat Line",
    "low_variability": "Flat Line",
    "global_outlier": "Point Outlier", "isolated_spike": "Point Outlier", "local_outlier": "Point Outlier",
    "sudden_change": "Point Outlier",
    "level_shift": "Bias", "scale_or_definition_shift": "Scaling", "variance_change": "Noise",
    "irregular_interval": "Timestamp", "duplicate_timestamp": "Timestamp", "non_monotonic_timestamp": "Timestamp",
    "time_parse_failure": "Timestamp",
}


def defect_type_of(rule: str, override: str = "") -> str:
    """Type of a real defect: the decision's defect_type if given, else from the rule's name."""
    if override and override.strip():
        return override.strip()
    if rule in RULE_TYPE:
        return RULE_TYPE[rule]
    low = rule.lower()
    if "missing" in low or "gap" in low:
        return "Missing Values"
    if "constant" in low or "freeze" in low or "stale" in low or "repeat" in low:
        return "Flat Line"
    if "timestamp" in low or "interval" in low or "time_" in low:
        return "Timestamp"
    return "Invalid Value"            # rule-based impossibility / inconsistency (e.g. min > mean)


# ----------------------------------------------------------------------------- inputs
def read_decisions(reviews: Path = REVIEWS) -> pd.DataFrame:
    """All reviewers' decisions; for each item_id the line with the latest decision_date wins."""
    rows = []
    for p in sorted(Path(reviews).glob("decisions_*.csv")):
        d = pd.read_csv(p, dtype=str, keep_default_na=False)
        if not {"item_id", "rule", "channels", "start_time", "end_time", "reviewer_decision"} <= set(d.columns):
            continue
        d["_file"] = p.name
        rows.append(d)
    if not rows:
        return pd.DataFrame(columns=["item_id", "dataset", "job", "rule", "channels", "start_time", "end_time",
                                     "reviewer_decision", "defect_type", "decision_evidence", "reviewer",
                                     "decision_date", "_file"])
    d = pd.concat(rows, ignore_index=True).fillna("")
    for c in ("defect_type", "decision_evidence", "reviewer", "decision_date", "dataset", "job"):
        if c not in d.columns:
            d[c] = ""
    d["reviewer_decision"] = d["reviewer_decision"].str.strip()
    d = d[d.reviewer_decision != ""]
    d = d.sort_values("decision_date", kind="stable").drop_duplicates("item_id", keep="last")
    return d.reset_index(drop=True)


def _has_time(v) -> bool:
    """True when a decision gives a time. An empty period is stored by pandas as NaT/NaN, not None,
    so 'is None' is not enough: an empty period means the decision covers its rule and channels at any time."""
    return v is not None and not pd.isna(v)


def _chan_list(s: str, all_channels: list[str]) -> list[str]:
    s = str(s).strip()
    if s in ("*", "", "__process__"):
        return list(all_channels)
    return [c.strip() for c in s.split(";") if c.strip() in all_channels]


class _Labels:
    """Per-channel label arrays (strongest label kept) + the list of labelled intervals."""

    def __init__(self, n: int, channels: list[str]):
        self.channels = channels
        self.code = {c: np.zeros(n, np.int8) for c in channels}
        self.kind = {c: np.full(n, "", dtype=object) for c in channels}
        self.human_boundary = {c: np.zeros(n, bool) for c in channels}
        self.auto_missing = {c: np.zeros(n, bool) for c in channels}
        self.intervals: list[dict] = []

    def put(self, chans, a: int, b: int, label: int, kind: str, record: dict, human: bool, missing=False):
        for c in chans:
            sl = slice(a, b + 1)
            if label == BOUNDARY and human:
                self.human_boundary[c][sl] = True
            if missing and not human:
                self.auto_missing[c][sl] = True
            cur = self.code[c][sl]
            stronger = label > cur
            cur[stronger] = label
            self.kind[c][sl][stronger] = kind
        self.intervals.append(record)

    def finalize(self):
        """A human boundary removes the automatic Missing Values label of the same value."""
        for c in self.channels:
            m = self.human_boundary[c] & self.auto_missing[c] & (self.code[c] == DEFECT)
            self.code[c][m] = BOUNDARY
            self.kind[c][m] = "boundary"


# ----------------------------------------------------------------------------- step 2
def annotate_job(key: str, job: str, *, data_root=None, contexts=None, configs=None, screening=None,
                 reviews=REVIEWS, log=print) -> dict:
    """Label the whole series of one dataset job (dataset B) and cut its clean pieces (dataset A)."""
    contexts = Path(contexts or DEFAULTS["contexts"])
    configs = Path(configs or DEFAULTS["configs"])
    data_root = Path(data_root or DEFAULTS["data_root"])
    screening = Path(screening or DEFAULTS["output"])
    res_dir = screening / key / job
    flags_path = res_dir / "candidate_flags.csv"
    if not flags_path.exists():
        raise FileNotFoundError(f"{key}/{job}: not checked yet (run the checker first)")
    ds = load_catalog(contexts)[key]
    cfg, _ = load_config(configs / f"{key}.yaml")
    spec = next(s for s in cfg["inputs"] if s["job"] == job)
    L = read_job(ds, job, {**_resolved_spec(spec, data_root), "_contexts_root": str(contexts)}, data_root)
    df = L.df.sort_values("__row_id__", kind="stable").reset_index(drop=True)
    chans = [c for c in L.channels if c in df.columns]
    n = len(df)
    rid = df["__row_id__"].to_numpy()
    ts = df["__ts__"]
    relative = L.time_kind == "relative_seconds"
    tnum = ts.to_numpy(dtype="float64") if relative else pd.to_datetime(ts).to_numpy()
    groups = df["__group__"].astype(str).to_numpy()
    lab = _Labels(n, chans)
    # events cover all channels (a machine state), unless the config says the channels are
    # independent units (segments.event_scope: channels), e.g. separate buildings
    event_scope = str(cfg.get("segments", {}).get("event_scope", "all"))
    gap_after = np.zeros(n, bool)                       # cut between row i and i+1
    gap_labels: list[dict] = []

    def pos(row_id) -> int:
        return int(np.searchsorted(rid, int(row_id)))

    def tparse(v):
        if v in ("", None) or (isinstance(v, float) and np.isnan(v)):
            return None
        return float(v) if relative else np.datetime64(pd.Timestamp(v))

    def tstr(i: int) -> str:
        v = ts.iloc[i]
        return str(v) if relative else pd.Timestamp(v).isoformat(sep=" ")

    def rec(label, kind, chans_, a, b, source, item="", evidence="", by=""):
        return {"label": LABEL_NAMES[label], "type": kind, "channels": ";".join(chans_) if len(chans_) < len(chans)
                else "*", "start_time": tstr(a), "end_time": tstr(b), "start_row_id": int(rid[a]),
                "end_row_id": int(rid[b]), "n_rows": int(b - a + 1), "scope": "values", "source": source,
                "item_id": item, "decided_by": by, "evidence": evidence}

    flags = pd.read_csv(flags_path, dtype=str, keep_default_na=False)
    dec = read_decisions(reviews)
    dec = dec[(dec.dataset == key) & (dec.job.isin([job, "*", ""]))].copy()
    dec["tstart"] = [tparse(v) for v in dec.start_time]
    dec["tend"] = [tparse(v) for v in dec.end_time]
    flags["tstart"] = [tparse(v) for v in flags.start_time]

    # --- which decision covers each flag (same rule, channel inside, flag start inside the period)
    cover = _cover(flags, dec, chans)

    covered_dec = set(int(x) for x in cover if x >= 0)
    stats = {"flags": len(flags), "flags_decided": int((cover >= 0).sum()), "flags_pending": 0,
             "flags_statistical_kept": 0, "flags_automatic": 0}

    # --- flags -> labels
    for i, f in enumerate(flags.itertuples(index=False)):
        a, b = pos(f.start_row_id), pos(f.end_row_id)
        timestamp_flag = f.channels == "__timestamp__" or f.channel == "__timestamp__"
        if cover[i] >= 0:
            d = dec.loc[cover[i]]
            label = DECISION_LABEL.get(d.reviewer_decision, PENDING)
            source, item, ev, by = f"decision: {d._file}", d.item_id, d.decision_evidence, d.reviewer
            if label in (EVENT, BOUNDARY):
                continue                                   # events / boundaries use the decision's own period
        else:
            item, ev, by = "", f.details if hasattr(f, "details") else "", ""
            if f.category == "documented_process_event":
                label, source = EVENT, "automatic: publisher-documented event"
            elif f.category == "structural_issue":
                if f.reference_action == "none":
                    continue                              # informational (e.g. small irregular interval)
                label, source = DEFECT, "automatic: structural flag"
                stats["flags_automatic"] += 1
            elif f.category == "statistical_candidate":
                stats["flags_statistical_kept"] += 1
                continue
            else:
                label, source = PENDING, "automatic: suspicious flag not decided yet"
                stats["flags_pending"] += 1
        if label == ALLOWED:
            continue
        kind = defect_type_of(f.rule, dec.loc[cover[i]].defect_type if cover[i] >= 0 else "") \
            if label == DEFECT else (f.rule if label == EVENT else "not decided")
        if timestamp_flag:
            if label in (DEFECT, PENDING) and b > a:
                gap_after[a] = True
                gap_labels.append({"label": LABEL_NAMES[label], "type": kind, "channels": "*",
                                   "start_time": tstr(a), "end_time": tstr(b), "start_row_id": int(rid[a]),
                                   "end_row_id": int(rid[b]), "n_rows": 0, "scope": "between_rows",
                                   "source": source, "item_id": item, "decided_by": by, "evidence": ev})
            continue
        fch = _chan_list(f.channels, chans)
        lab.put(fch, a, b, label, kind, rec(label, kind, fch, a, b, source, item, ev, by), human=cover[i] >= 0,
                missing=kind == "Missing Values")

    # --- decisions with their own period: events, boundaries, and defects that cover no flag
    for j, d in dec.iterrows():
        label = DECISION_LABEL.get(d.reviewer_decision)
        if label is None or label == ALLOWED or not _has_time(d.tstart):
            continue
        if label == DEFECT and j in covered_dec:
            continue
        lo, hi = (d.tstart, d.tend if _has_time(d.tend) else d.tstart)
        sel = np.where((tnum >= lo) & (tnum <= hi))[0]
        if not len(sel):
            continue
        dch = _chan_list(d.channels, chans)
        if label == EVENT and event_scope == "all":
            dch = list(chans)          # an event is a state of the whole machine: all its sensors
        kind = defect_type_of(d.rule, d.defect_type) if label == DEFECT else \
            (d.item_id if label == EVENT else "boundary")
        # split the period at group changes so a label never spans two recordings
        cuts = np.where(np.diff(sel) != 1)[0]
        for part in np.split(sel, cuts + 1):
            a, b = int(part[0]), int(part[-1])
            lab.put(dch, a, b, label, kind, rec(label, kind, dch, a, b, f"decision: {d._file}", d.item_id,
                                                 d.decision_evidence, d.reviewer), human=True)

    # --- automatic: every empty / non-numeric value is a real defect (Missing Values)
    for c in chans:
        miss = ~np.isfinite(df[c].to_numpy(dtype="float64"))
        if miss.any():
            s, e = _runs(miss)
            for a, b in zip(s, e):
                lab.put([c], int(a), int(b), DEFECT, "Missing Values",
                        rec(DEFECT, "Missing Values", [c], int(a), int(b), "automatic: empty or non-numeric value"),
                        human=False, missing=True)
    lab.finalize()

    # --- recording boundaries: a change of group (independent recording) always cuts
    gap_after[:-1] |= groups[1:] != groups[:-1]

    # --- outputs: B
    out = DATASETS_OUT / key / job
    out.mkdir(parents=True, exist_ok=True)
    intervals = pd.DataFrame(lab.intervals + gap_labels)
    if len(intervals):
        intervals = intervals.sort_values(["start_row_id", "end_row_id", "label", "channels"], kind="stable")
        intervals.insert(0, "label_id", [f"{key}:{job}:L{i:06d}" for i in range(len(intervals))])
        intervals.insert(1, "dataset", key)
        intervals.insert(2, "job", job)
    else:
        intervals = pd.DataFrame(columns=["label_id", "dataset", "job", "label", "type", "channels", "start_time",
                                          "end_time", "start_row_id", "end_row_id", "n_rows", "scope", "source",
                                          "item_id", "decided_by", "evidence"])
    intervals.to_csv(out / "B_labels.csv", index=False)
    point = pd.DataFrame({"__row_id__": rid, "__ts__": ts.to_numpy(), "__group__": groups,
                          "__gap_after__": gap_after})
    cats = [LABEL_NAMES[k] for k in sorted(LABEL_NAMES)]     # code k <-> category k
    extra = {}
    for c in chans:
        extra[f"{c}__label"] = pd.Categorical.from_codes(lab.code[c].astype(np.int8), categories=cats)
        extra[f"{c}__type"] = pd.Series(lab.kind[c], dtype="string").to_numpy()
    point = pd.concat([point, pd.DataFrame(extra)], axis=1)
    point.columns = [str(c) for c in point.columns]
    point.to_parquet(out / "B_point_labels.parquet", index=False)

    # --- outputs: A (clean pieces)
    min_pts = int(cfg.get("segments", {}).get("min_points", 24))
    pieces = []
    sets = {f"channel:{c}": [c] for c in chans}
    for name, members in (cfg.get("segments", {}).get("multivariate_sets") or {}).items():
        names = select_channels(members, chans, ds, L)
        if len(names) > 1:
            sets[f"set:{name}"] = names
    for set_name, members in sets.items():
        blocked = np.zeros(n, bool)
        event = np.zeros(n, bool)
        for c in members:
            blocked |= np.isin(lab.code[c], CUTS)
            event |= lab.code[c] == EVENT
        s, e = _runs(~blocked, gap_after)
        for a, b in zip(s, e):
            if b - a + 1 < min_pts:
                continue
            ev = event[a:b + 1]
            pieces.append({"piece_id": "", "kind": set_name.split(":")[0], "name": set_name.split(":", 1)[1],
                           "channels": ";".join(members), "n_channels": len(members),
                           "group": groups[a], "start_time": tstr(a), "end_time": tstr(b),
                           "start_row_id": int(rid[a]), "end_row_id": int(rid[b]), "n_rows": int(b - a + 1),
                           "n_event_rows": int(ev.sum()), "injectable_rows": int((~ev).sum())})
    pieces = pd.DataFrame(pieces, columns=["piece_id", "kind", "name", "channels", "n_channels", "group",
                                           "start_time", "end_time", "start_row_id", "end_row_id", "n_rows",
                                           "n_event_rows", "injectable_rows"])
    pieces["piece_id"] = [f"{key}:{job}:P{i:05d}" for i in range(len(pieces))]
    pieces.to_csv(out / "A_pieces.csv", index=False)
    a_rows = _write_a_data(out, df, chans, rid, ts, groups, lab, pieces)

    # --- summary
    summ = {"dataset": key, "job": job, "rows": n, "channels": len(chans), "cells": n * len(chans),
            "time_gaps_labelled": int(len(gap_labels)), **stats,
            "cells_by_label": {LABEL_NAMES[k]: int(sum((lab.code[c] == k).sum() for c in chans)) for k in LABEL_NAMES},
            "rows_with_real_defect": int(np.any([lab.code[c] == DEFECT for c in chans], axis=0).sum()),
            "defect_cells_by_type": _type_counts(lab, chans),
            "pieces": int(len(pieces)), "min_points": min_pts, "A_data_rows": a_rows,
            "rows_in_channel_pieces_mean_share": float(np.mean([
                pieces.loc[pieces.name == c, "n_rows"].sum() / n for c in chans])) if n else 0.0,
            "built": dt.datetime.now().isoformat(timespec="seconds")}
    summ["share_rows_with_real_defect"] = summ["rows_with_real_defect"] / n if n else 0.0
    if not relative and n > 1 and gap_labels:
        gs = sum((pd.Timestamp(g["end_time"]) - pd.Timestamp(g["start_time"])).total_seconds() for g in gap_labels)
        span = (pd.Timestamp(tstr(n - 1)) - pd.Timestamp(tstr(0))).total_seconds()
        summ["gap_seconds"] = gs
        summ["share_time_in_gaps"] = gs / span if span else 0.0
    (out / "summary.json").write_text(json.dumps(summ, indent=2), encoding="utf-8")
    log(f"[{key}/{job}] B: {len(intervals)} labels ({summ['cells_by_label']['real_defect']} defect cells, "
        f"{summ['cells_by_label']['event']} event cells, {summ['cells_by_label']['pending']} pending, "
        f"{len(gap_labels)} gaps) | A: {len(pieces)} pieces")
    return summ


def _cover(flags: pd.DataFrame, dec: pd.DataFrame, chans) -> np.ndarray:
    """For each flag, the index (in dec) of the decision that covers it, or -1.

    A decision covers a flag with the same rule, whose channel is inside the decision's channels
    and whose start lies inside the decision's period (an empty period = any time). dec must be
    sorted by decision_date and have tstart/tend; flags must have tstart. Last match = latest wins."""
    by_rule = {r: g for r, g in dec.groupby("rule")}
    cover = np.full(len(flags), -1)
    for i, f in enumerate(flags.itertuples(index=False)):
        g = by_rule.get(f.rule)
        if g is None:
            continue
        fch = set(_chan_list(f.channels, chans)) if f.channels not in ("__timestamp__",) else {"__timestamp__"}
        for j, d in zip(g.index, g.itertuples(index=False)):
            dch = d.channels.strip()
            dset = {c.strip() for c in dch.split(";")}
            if dch not in ("*", "") and dset != {c.strip() for c in f.channels.split(";")} \
                    and f.channel not in dset and not fch <= dset:
                continue
            if _has_time(d.tstart) and not (d.tstart <= f.tstart <= d.tend):
                continue
            cover[i] = j
    return cover


def flag_decisions(key: str, job: str, *, screening=None, reviews=REVIEWS, channels=None) -> pd.DataFrame:
    """Every flag of one dataset job with what happens to it and why, using exactly the rules of the
    build (step 2). Added columns:

    outcome      real_defect / event / boundary / normal / pending / info
    decision     the reviewer's decision word, or "automatic"
    evidence     the reason written with the decision (or the automatic reason)
    item_id      the decision line in the decisions file ("" when automatic)
    decided_by   the reviewer ("" when automatic)
    source       the decisions file, or which automatic rule applied"""
    screening = Path(screening or DEFAULTS["output"])
    flags = pd.read_csv(screening / key / job / "candidate_flags.csv", dtype=str, keep_default_na=False)
    if channels is None:
        bp = DATASETS_OUT / key / job / "B_point_labels.parquet"
        if bp.exists():
            import pyarrow.parquet as pq
            channels = [c[:-7] for c in pq.read_schema(bp).names if c.endswith("__label")]
        else:
            channels = sorted({c for c in flags.channel if c and not c.startswith("__")})
    starts = pd.to_numeric(flags.start_time, errors="coerce")
    relative = len(flags) > 0 and starts.notna().all()

    def tparse(v):
        if v in ("", None) or (isinstance(v, float) and np.isnan(v)):
            return None
        return float(v) if relative else np.datetime64(pd.Timestamp(v))

    dec = read_decisions(reviews)
    dec = dec[(dec.dataset == key) & (dec.job.isin([job, "*", ""]))].copy()
    dec["tstart"] = [tparse(v) for v in dec.start_time]
    dec["tend"] = [tparse(v) for v in dec.end_time]
    flags["tstart"] = [tparse(v) for v in flags.start_time]
    cover = _cover(flags, dec, channels)
    word = {DEFECT: "real_defect", EVENT: "event", BOUNDARY: "boundary", ALLOWED: "normal", PENDING: "pending"}
    out = {k: [] for k in ("outcome", "decision", "evidence", "item_id", "decided_by", "source")}
    for i, f in enumerate(flags.itertuples(index=False)):
        if cover[i] >= 0:
            d = dec.loc[cover[i]]
            row = (word.get(DECISION_LABEL.get(d.reviewer_decision, PENDING)), d.reviewer_decision,
                   d.decision_evidence, d.item_id, d.reviewer, d._file)
        elif f.category == "documented_process_event":
            row = ("event", "automatic", "Event documented by the publisher.", "", "", "automatic: documented event")
        elif f.category == "structural_issue":
            if f.reference_action == "none":
                row = ("info", "automatic", "Information only (for example a small irregular interval).", "", "",
                       "automatic: informational")
            else:
                row = ("real_defect", "automatic", "Structural problem (empty value, bad timestamp...): a real "
                       "defect unless a reviewer decides otherwise.", "", "", "automatic: structural flag")
        elif f.category == "statistical_candidate":
            row = ("normal", "automatic", "Statistical flag not reviewed one by one: rare is not wrong, so it "
                   "stays normal.", "", "", "automatic: statistical flag")
        else:
            row = ("pending", "not decided", "Suspicious flag not decided yet.", "", "", "not decided")
        for k, v in zip(out, row):
            out[k].append(v)
    flags = flags.drop(columns=["tstart"])
    for k, v in out.items():
        flags[k] = v
    # what dataset B finally says at the flag's first value (a stronger label or a boundary can win)
    flags["label_in_B"] = ""
    bp = DATASETS_OUT / key / job / "B_point_labels.parquet"
    if bp.exists() and len(flags):
        cols = [f"{c}__label" for c in set(flags.channel) if c in channels]
        if cols:
            b = pd.read_parquet(bp, columns=["__row_id__"] + cols)
            rid = b["__row_id__"].to_numpy()
            pos = np.searchsorted(rid, pd.to_numeric(flags.start_row_id, errors="coerce").fillna(-1).astype("int64"))
            pos = np.clip(pos, 0, len(rid) - 1)
            arr = {c: b[c].astype(str).to_numpy() for c in cols}
            flags["label_in_B"] = [arr[f"{ch}__label"][p] if f"{ch}__label" in arr else ""
                                   for ch, p in zip(flags.channel, pos)]
    return flags


def _set_col(name: str) -> str:
    return f"__set_{name}__piece"


def _write_a_data(out: Path, df: pd.DataFrame, chans, rid, ts, groups, lab: _Labels, pieces: pd.DataFrame) -> int:
    """Write dataset A as real data (A_data.parquet): only rows that belong to a clean piece.

    Columns: __row_id__, __ts__, __group__; per channel <c> (its value inside one of its channel
    pieces, empty elsewhere), <c>__piece (piece number, -1 outside) and <c>__event (a real event:
    do not inject there); per group of channels __set_<name>__piece."""
    n = len(rid)
    piece_no = {c: np.full(n, -1, np.int32) for c in chans}
    set_no: dict[str, np.ndarray] = {}
    for i, p in enumerate(pieces.itertuples(index=False)):
        a, b = int(np.searchsorted(rid, p.start_row_id)), int(np.searchsorted(rid, p.end_row_id))
        if p.kind == "channel":
            piece_no[p.name][a:b + 1] = i
        else:
            set_no.setdefault(p.name, np.full(n, -1, np.int32))[a:b + 1] = i
    keep = np.zeros(n, bool)
    for arr in list(piece_no.values()) + list(set_no.values()):
        keep |= arr >= 0
    cols = {"__row_id__": rid[keep], "__ts__": ts.to_numpy()[keep], "__group__": groups[keep]}
    for c in chans:
        inside = piece_no[c] >= 0
        v = pd.to_numeric(df[c], errors="coerce").to_numpy(dtype="float64")
        cols[c] = np.where(inside, v, np.nan)[keep]
        cols[f"{c}__piece"] = piece_no[c][keep]
        cols[f"{c}__event"] = ((lab.code[c] == EVENT) & inside)[keep]
    for name, arr in set_no.items():
        cols[_set_col(name)] = arr[keep]
    a = pd.DataFrame(cols)
    a.columns = [str(c) for c in a.columns]
    a.to_parquet(out / "A_data.parquet", index=False)
    return int(keep.sum())


_HASH_CACHE: dict[tuple, str] = {}


def _content_hash(path: Path) -> str:
    """Hash of a parquet table's content (column names + values), independent of the parquet writer."""
    st = path.stat()
    k = (str(path), st.st_mtime_ns, st.st_size)
    if k not in _HASH_CACHE:
        d = pd.read_parquet(path)
        h = hashlib.sha256("|".join(map(str, d.columns)).encode())
        h.update(pd.util.hash_pandas_object(d, index=False).to_numpy().tobytes())
        _HASH_CACHE[k] = h.hexdigest()
    return _HASH_CACHE[k]


def _type_counts(lab: _Labels, chans) -> dict:
    out: dict[str, int] = {}
    for c in chans:
        m = lab.code[c] == DEFECT
        for k, v in pd.Series(lab.kind[c][m]).value_counts().items():
            out[k] = out.get(k, 0) + int(v)
    return out


def _runs(mask: np.ndarray, cut_after: np.ndarray | None = None):
    """Start/end (inclusive) of the runs of True, also split after every cut_after[i]."""
    m = np.asarray(mask, bool)
    if not m.any():
        return np.array([], int), np.array([], int)
    starts = m & np.r_[True, ~m[:-1]]
    ends = m & np.r_[~m[1:], True]
    if cut_after is not None:
        ca = np.asarray(cut_after, bool)
        starts |= m & np.r_[False, ca[:-1]]
        ends |= m & ca
    return np.flatnonzero(starts), np.flatnonzero(ends)


def checked_jobs(screening=None) -> list[tuple[str, str]]:
    root = Path(screening or DEFAULTS["output"])
    return sorted((p.parent.parent.name, p.parent.name) for p in root.glob("*/*/candidate_flags.csv"))


def build_all(datasets=None, log=print, **kw) -> dict:
    res = {}
    jobs = [j for j in checked_jobs(kw.get("screening")) if not datasets or j[0] in datasets]
    if not jobs:
        log("No checked dataset found: run the checker first (FYP_tools.bat, option 1).")
    for key, job in jobs:
        try:
            res[f"{key}/{job}"] = annotate_job(key, job, log=log, **kw)
        except Exception as ex:  # noqa: BLE001
            res[f"{key}/{job}"] = {"error": repr(ex)}
            log(f"[{key}/{job}] FAILED: {ex!r}")
    rows = [{"dataset_job": k, **{x: v.get(x) for x in ("rows", "channels", "share_rows_with_real_defect",
                                                        "pieces", "flags_pending", "error")}}
            for k, v in res.items()]
    DATASETS_OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(DATASETS_OUT / "SUMMARY.csv", index=False)
    pend = {k: v["flags_pending"] for k, v in res.items() if v.get("flags_pending")}
    if pend:
        log(f"Not decided yet (cut out of A, 'pending' in B): {pend}. Decide them (FYP_tools.bat, option 4).")
    return res


# ----------------------------------------------------------------------------- step 3
def fingerprint(key: str) -> tuple[str, list[str]]:
    jobs = sorted(p for p in (DATASETS_OUT / key).glob("*") if p.is_dir())
    if not jobs:
        raise FileNotFoundError(f"{key}: datasets not built yet (run FYP_tools.bat, option 5)")
    h = hashlib.sha256()
    for j in jobs:
        if not (j / "A_data.parquet").exists():
            raise FileNotFoundError(f"{key}/{j.name}: dataset A data missing (run FYP_tools.bat (option 5) again)")
        for f in ("B_labels.csv", "A_pieces.csv"):
            h.update(f"{j.name}/{f}".encode())
            h.update((j / f).read_bytes())
        h.update(f"{j.name}/A_data.parquet".encode())
        h.update(_content_hash(j / "A_data.parquet").encode())
    return h.hexdigest(), [j.name for j in jobs]


def approve(key: str, reviewer: str, note: str = "", log=print) -> dict:
    fp, jobs = fingerprint(key)
    summ = {j: json.loads((DATASETS_OUT / key / j / "summary.json").read_text(encoding="utf-8")) for j in jobs}
    pending = {j: s.get("flags_pending", 0) for j, s in summ.items() if s.get("flags_pending")}
    if pending:
        raise ValueError(f"{key}: {pending} flags are not decided yet; decide them before approving.")
    APPROVALS.mkdir(parents=True, exist_ok=True)
    rec = {"dataset": key, "jobs": jobs, "approved_by": reviewer,
           "approved_on": dt.datetime.now().isoformat(timespec="seconds"), "note": note, "fingerprint": fp,
           "counts": {j: {"rows": s["rows"], "pieces": s["pieces"], "cells_by_label": s["cells_by_label"]}
                      for j, s in summ.items()}}
    (APPROVALS / f"{key}.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    log(f"{key}: approved by {reviewer} (fingerprint {fp[:12]}...)")
    return rec


def approval_status(key: str) -> str:
    p = APPROVALS / f"{key}.json"
    if not p.exists():
        return "not approved"
    try:
        fp, _ = fingerprint(key)
    except FileNotFoundError:
        return "approved, but not built on this computer"
    rec = json.loads(p.read_text(encoding="utf-8"))
    if rec["fingerprint"] != fp:
        return "CHANGED since approval (approve again after checking)"
    return f"approved by {rec['approved_by']} on {rec['approved_on'][:10]}"


def status(log=print) -> dict:
    keys = sorted({k for k, _ in checked_jobs()} | {p.stem for p in APPROVALS.glob("*.json")})
    out = {k: approval_status(k) for k in keys}
    for k, v in out.items():
        log(f"{k:<28} {v}")
    return out


def _require_approved(key: str) -> None:
    st = approval_status(key)
    if not st.startswith("approved by"):
        raise PermissionError(f"{key}: {st}. Approve the dataset first (FYP_tools.bat, option 6).")


def load_piece(piece_id: str, *, require_approval=True, **_ignored) -> pd.DataFrame:
    """Values of one clean piece of dataset A, for the injector (read from A_data.parquet).

    Columns: __row_id__, __ts__, the piece's channels, and __event__ (True on rows of a real event:
    do not inject there). Refuses a dataset that is not approved or changed since its approval."""
    key, job, num = piece_id.split(":")
    if require_approval:
        _require_approved(key)
    d = DATASETS_OUT / key / job
    pieces = pd.read_csv(d / "A_pieces.csv", dtype={"piece_id": str, "name": str, "channels": str})
    p = pieces[pieces.piece_id == piece_id].iloc[0]
    chans = p.channels.split(";")
    col = f"{chans[0]}__piece" if p.kind == "channel" else _set_col(p["name"])
    i = int(num.lstrip("P"))
    x = pd.read_parquet(d / "A_data.parquet", columns=["__row_id__", "__ts__", col] + chans
                        + [f"{c}__event" for c in chans], filters=[(col, "==", i)])
    x = x.sort_values("__row_id__", kind="stable").reset_index(drop=True)
    if len(x) != p.n_rows or x[chans].isna().any().any():
        raise ValueError(f"{piece_id}: A_data.parquet does not match A_pieces.csv (rebuild with FYP_tools.bat, option 5)")
    out = x[["__row_id__", "__ts__"] + chans].copy()
    out["__event__"] = x[[f"{c}__event" for c in chans]].any(axis=1).to_numpy()
    return out


def load_dataset_a(key: str, job: str, *, require_approval=True) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The whole dataset A of one dataset job: (A_data table, A_pieces table)."""
    if require_approval:
        _require_approved(key)
    d = DATASETS_OUT / key / job
    return (pd.read_parquet(d / "A_data.parquet"),
            pd.read_csv(d / "A_pieces.csv", dtype={"piece_id": str, "name": str, "channels": str}))
