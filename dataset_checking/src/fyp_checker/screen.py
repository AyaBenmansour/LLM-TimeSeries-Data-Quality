"""Deterministic, configuration-driven screening engine (v0.2).

Evolved from fyp_unified_checker v0.1 ``screen.py``. Principles that are enforced in code:

* No output is ever labelled "confirmed defect" or "clean". Every flag carries one of five
  categories (structural_issue, statistical_candidate, suspected_measurement_defect,
  documented_process_event, uncertain_requires_review), an evidence level (documented_evidence,
  deterministic_observation, statistical_suspicion, unverified_interpretation) and a
  reference action (exclude, hold, reserve, review, boundary, none).
* Only ``exclude`` (structurally invalid) and ``hold`` (strong but unverified artifact candidates,
  provisional) and ``reserve`` (documented process events) remove rows from reference eligibility.
  Statistical candidates are ``review`` and never remove rows.
* Statistical thresholds use a frozen calibration profile fitted on a declared partition only.
* Nothing crosses a recording gap, an independent run, or a group (building, XES stream) boundary.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from . import checks as C
from .context import Dataset
from .ingest import Loaded

CATEGORIES = ("structural_issue", "statistical_candidate", "suspected_measurement_defect",
              "documented_process_event", "uncertain_requires_review")
EVIDENCE = ("documented_evidence", "deterministic_observation", "statistical_suspicion",
            "unverified_interpretation")
ACTIONS = ("exclude", "hold", "reserve", "review", "boundary", "none", "none_context_stream")
FLAG_COLUMNS = ["flag_id", "dataset", "job", "group_id", "channel", "channels", "rule", "category",
                "evidence_level", "reference_action", "start_time", "end_time", "start_pos", "end_pos",
                "start_row_id", "end_row_id", "n_observations", "max_score", "in_calibration_partition",
                "details", "operating_state_rule_id", "operating_state_rule_evidence"]


# ----------------------------------------------------------------------------- utilities
def _seconds(ts: pd.Series, time_kind: str) -> np.ndarray:
    if time_kind == "relative_seconds":
        return pd.to_numeric(ts, errors="coerce").to_numpy(dtype=float)
    t = pd.to_datetime(ts, errors="coerce")
    out = t.to_numpy(dtype="datetime64[ns]").astype("int64").astype(float) / 1e9
    out[pd.isna(t).to_numpy()] = np.nan
    return out


def _fmt_time(v, time_kind: str) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return ""
    if time_kind == "relative_seconds":
        return f"{float(v):.0f}s"
    if pd.isna(v):
        return ""
    return pd.Timestamp(v).isoformat(sep=" ")


def select_channels(selector, channels: list[str], ds: Dataset, loaded: Loaded) -> list[str]:
    """Resolve a channel selector: list of names, or '@continuous', '@binary', '@all',
    '@role:<role>', '@group:<group>', '@kind:<kind>'; lists may mix names and selectors and may
    exclude with a leading '!'."""
    if selector is None:
        return list(channels)
    items = selector if isinstance(selector, list) else [selector]
    chosen: list[str] = []
    excluded: set[str] = set()

    def sensor(c):
        return ds.sensors.get(loaded.sensor_of.get(c, c))

    for it in items:
        neg = it.startswith("!")
        it = it[1:] if neg else it
        if it == "@all":
            hit = list(channels)
        elif it == "@continuous":
            hit = [c for c in channels if loaded.kinds.get(c) == "continuous"]
        elif it.startswith("@kind:"):
            hit = [c for c in channels if loaded.kinds.get(c) == it[6:]]
        elif it.startswith("@role:"):
            hit = [c for c in channels if sensor(c) is not None and sensor(c).role == it[6:]]
        elif it.startswith("@group:"):
            hit = [c for c in channels if sensor(c) is not None and sensor(c).group == it[7:]]
        else:
            hit = [it] if it in channels else []
        if neg:
            excluded |= set(hit)
        else:
            chosen += [h for h in hit if h not in chosen]
    return [c for c in chosen if c not in excluded]


def _dilate_within_boundaries(mask: np.ndarray, margin: int, boundary: np.ndarray) -> np.ndarray:
    """Expand hold margins within each continuous recording segment, never across a gap.

    Unlike simple convolution, short segments remain shape-correct even when
    their length is smaller than the requested margin.
    """
    m = np.asarray(mask, dtype=bool)
    if m.ndim not in (1, 2):
        raise ValueError("dilation accepts one- or two-dimensional masks")
    b = np.asarray(boundary, dtype=bool)
    if b.shape != (m.shape[0],):
        raise ValueError("boundary must have one entry per row")
    if margin < 0:
        raise ValueError("margin must be nonnegative")
    if margin == 0 or m.size == 0 or not m.any():
        return m.copy()
    is_vector = m.ndim == 1
    arr = m[:, None] if is_vector else m
    out = np.zeros_like(arr)
    starts, ends = C.runs(np.ones(len(arr), dtype=bool), b)
    for lo, hi in zip(starts, ends):
        sub = arr[lo:hi + 1]
        for col in range(sub.shape[1]):
            flagged = np.flatnonzero(sub[:, col])
            if not flagged.size:
                continue
            changes = np.zeros(len(sub) + 1, dtype=np.int64)
            np.add.at(changes, np.maximum(0, flagged - margin), 1)
            np.add.at(changes, np.minimum(len(sub), flagged + margin + 1), -1)
            out[lo:hi + 1, col] = np.cumsum(changes[:-1]) > 0
    return out[:, 0] if is_vector else out


@dataclass
class RuleMeta:
    rule: str
    category: str
    evidence_level: str
    action: str
    details: str = ""
    margin_points: int = 0

    def __post_init__(self):
        if self.category not in CATEGORIES:
            raise ValueError(f"{self.rule}: invalid category {self.category}")
        if self.evidence_level not in EVIDENCE:
            raise ValueError(f"{self.rule}: invalid evidence level {self.evidence_level}")
        if self.action not in ACTIONS:
            raise ValueError(f"{self.rule}: invalid action {self.action}")


def _meta(spec: dict, default_rule: str, category: str, evidence: str, action: str) -> RuleMeta:
    return RuleMeta(spec.get("name", default_rule), spec.get("category", category),
                    spec.get("evidence_level", evidence), spec.get("action", action),
                    spec.get("rationale", ""), int(spec.get("margin_points", 0)))


@dataclass
class GroupState:
    gid: str
    g: pd.DataFrame
    t: np.ndarray
    times: np.ndarray
    boundary: np.ndarray
    chans: list[str]
    X: np.ndarray
    calib: np.ndarray
    invalid: np.ndarray
    hold: np.ndarray
    reserved: np.ndarray
    review_stat: np.ndarray
    review_uncertain: np.ndarray
    counts: dict = field(default_factory=dict)


class Screener:
    def __init__(self, ds: Dataset, loaded: Loaded, cfg: dict, profile: dict | None,
                 events: pd.DataFrame | None, calibration_mask: np.ndarray | None = None):
        self.ds, self.L, self.cfg, self.profile = ds, loaded, cfg, profile
        self.events = events
        self.calibration_mask = calibration_mask  # aligned with df row order (row_id)
        self.flags: list[dict] = []
        self.accounting: list[dict] = []
        self.time_audit: list[dict] = []
        self.segments: list[dict] = []
        self.mv_segments: list[dict] = []
        self.resolution_regimes: list[dict] = []
        tcfg = cfg.get("time", {})
        self.nominal = tcfg.get("nominal_interval_s", ds.cadence_seconds)
        self.tol = float(tcfg.get("interval_tolerance_s", 0.0))
        self.gap_threshold = tcfg.get("gap_threshold_s")
        if self.gap_threshold is None and self.nominal:
            self.gap_threshold = float(self.nominal) + self.tol
        self.min_points = int(cfg.get("segments", {}).get("min_points", 16))

    # ------------------------------------------------------------------ flag emission
    def _emit(self, st: GroupState, mask: np.ndarray, meta: RuleMeta, channel: str,
              channels: str | None = None, score: np.ndarray | None = None, details: str | None = None,
              split: np.ndarray | None = None):
        if not mask.any():
            return
        s, e = C.runs(mask, st.boundary if split is None else split)
        rid = st.g["__row_id__"].to_numpy()
        tk = self.L.time_kind
        for a, b in zip(s, e):
            sc = None
            if score is not None:
                seg = score[a:b + 1]
                seg = seg[np.isfinite(seg)]
                sc = float(seg.max()) if seg.size else None
            self.flags.append({
                "dataset": self.ds.key, "job": self.L.job, "group_id": st.gid, "channel": channel,
                "channels": channels or channel, "rule": meta.rule, "category": meta.category,
                "evidence_level": meta.evidence_level, "reference_action": meta.action,
                "start_time": _fmt_time(st.times[a], tk), "end_time": _fmt_time(st.times[b], tk),
                "start_pos": int(a), "end_pos": int(b), "start_row_id": int(rid[a]), "end_row_id": int(rid[b]),
                "n_observations": int(b - a + 1), "max_score": sc,
                "in_calibration_partition": bool(st.calib[a:b + 1].any()),
                "details": details if details is not None else meta.details})

    def _apply(self, st: GroupState, mask2d: np.ndarray, cols: list[int], meta: RuleMeta):
        """Record the eligibility consequence of a rule on columns ``cols``."""
        m = _dilate_within_boundaries(mask2d, meta.margin_points, st.boundary) if meta.margin_points else mask2d
        if meta.action == "hold":
            st.hold[:, cols] |= m
        elif meta.action == "reserve":
            st.reserved[:, cols] |= m
        elif meta.action == "exclude":
            st.invalid[:, cols] |= m
        elif meta.action == "review":
            if meta.category == "statistical_candidate":
                st.review_stat[:, cols] |= m
            else:
                st.review_uncertain[:, cols] |= m

    # ------------------------------------------------------------------ time axis
    def _time_axis(self, gid: str, g0: pd.DataFrame):
        t0 = _seconds(g0["__ts__"], self.L.time_kind)
        ooo = np.zeros(len(g0), bool)
        if len(g0) > 1:
            ooo[1:] = (np.diff(t0) < 0) & np.isfinite(t0[1:]) & np.isfinite(t0[:-1])
        order = np.lexsort((np.arange(len(g0)), np.where(np.isfinite(t0), t0, np.inf)))
        g = g0.iloc[order].reset_index(drop=True)
        t = t0[order]
        n = len(g)
        ts_invalid = ~np.isfinite(t)
        tser = pd.Series(np.where(ts_invalid, np.nan, t))
        dup = tser.duplicated(keep=False).to_numpy() & ~ts_invalid
        delta = np.full(n, np.nan)
        if n > 1:
            delta[1:] = np.diff(t)
        gap = np.zeros(n, bool)
        irregular = np.zeros(n, bool)
        short = np.zeros(n, bool)
        missing_steps = 0
        gthr = self.gap_threshold
        gfac = self.cfg.get("time", {}).get("gap_factor_of_group_median")
        if gfac and n > 2:
            pos = delta[np.isfinite(delta) & (delta > 0)]
            gthr = float(gfac) * float(np.median(pos)) if pos.size else None
        self._group_gap_threshold = gthr
        if gthr:
            gap = np.isfinite(delta) & (delta > float(gthr))
        if self.nominal:
            nom = float(self.nominal)
            irregular = np.isfinite(delta) & (delta > nom + self.tol) & ~gap
            short = np.isfinite(delta) & (delta > 0) & (delta < nom - self.tol)
            big = np.isfinite(delta) & (delta > nom + self.tol)
            missing_steps = int(np.maximum(np.round(delta[big] / nom) - 1, 0).sum())
        boundary = np.zeros(n, bool)
        if n:
            boundary[0] = True
        boundary |= gap | ts_invalid | dup
        boundary[1:] |= dup[:-1] | (np.isfinite(delta[1:]) & (delta[1:] <= 0))
        for col in self.cfg.get("time", {}).get("extra_boundary_columns", []):
            if col in g:
                v = g[col].to_numpy()
                boundary[1:] |= v[1:] != v[:-1]
        return g, t, ts_invalid, dup, gap, irregular, short, delta, boundary, ooo, missing_steps

    # ------------------------------------------------------------------ main per-group pass
    def run_group(self, gid: str, g0: pd.DataFrame):
        first_flag_index = len(self.flags)
        (g, t, ts_invalid, dup, gap, irregular, short, delta, boundary, ooo, missing_steps) = \
            self._time_axis(gid, g0)
        chans = self.L.channels_for(gid)
        n, c = len(g), len(chans)
        X = g[chans].to_numpy(dtype=float) if c else np.zeros((n, 0))
        rid = g["__row_id__"].to_numpy()
        calib = (self.calibration_mask[rid] if self.calibration_mask is not None else np.zeros(n, bool))
        times = g["__ts__"].to_numpy()
        z = lambda: np.zeros((n, c), bool)  # noqa: E731
        st = GroupState(gid, g, t, times, boundary, chans, X, calib, z(), z(), z(), z(), z())
        TS = "__timestamp__"

        # conflicting vs identical duplicate timestamps
        conflicting = np.zeros(n, bool)
        if dup.any():
            sub = g.loc[dup, ["__ts__", *chans]].copy()
            sub["__k__"] = t[dup]
            nun = sub.groupby("__k__")[chans].nunique(dropna=False).max(axis=1) if c else None
            if nun is not None:
                bad_keys = set(nun.index[nun > 1])
                conflicting[dup] = np.isin(t[dup], list(bad_keys))
        identical = dup & ~conflicting
        tmeta = lambda r, act, d: RuleMeta(r, "structural_issue", "deterministic_observation", act, d)  # noqa: E731
        self._emit(st, ts_invalid, tmeta("invalid_timestamp", "exclude", "Unparseable/missing timestamp."), TS,
                   split=np.zeros(n, bool))
        self._emit(st, identical, tmeta("duplicate_timestamp_identical_values", "exclude",
                                         "Same timestamp repeated within group with identical values."), TS,
                   split=np.zeros(n, bool))
        self._emit(st, conflicting, tmeta("duplicate_timestamp_conflicting_values", "exclude",
                                          "Same timestamp within group with differing values."), TS,
                   split=np.zeros(n, bool))
        if gap.any():
            gm = gap.copy()
            gm[:-1] |= gap[1:]
            for i in np.flatnonzero(gap):
                pair = np.zeros(n, bool)
                pair[i - 1:i + 1] = True
                est = int(max(round(delta[i] / float(self.nominal)) - 1, 0)) if self.nominal else "n/a"
                self._emit(st, pair, tmeta("recording_gap", "boundary",
                                           f"Gap of {delta[i]:.0f}s (est. {est} missing nominal steps); "
                                           "segment boundary, endpoints not rejected."), TS, split=np.zeros(n, bool))
        self._emit(st, irregular, tmeta("irregular_interval", "none",
                                        "Interval above nominal+tolerance but below gap threshold."), TS,
                   split=np.zeros(n, bool))
        self._emit(st, short, tmeta("short_interval", "none", "Interval below nominal-tolerance."), TS,
                   split=np.zeros(n, bool))
        n_ooo = int(ooo.sum())
        self.time_audit.append({
            "group_id": gid, "n_records": n, "first_time": _fmt_time(times[0], self.L.time_kind) if n else "",
            "last_time": _fmt_time(times[-1], self.L.time_kind) if n else "",
            "n_invalid_timestamps": int(ts_invalid.sum()), "n_duplicate_timestamp_rows": int(dup.sum()),
            "n_conflicting_duplicate_rows": int(conflicting.sum()), "n_out_of_order_source_rows": n_ooo,
            "n_recording_gaps": int(gap.sum()), "n_irregular_intervals": int(irregular.sum()),
            "n_short_intervals": int(short.sum()), "estimated_missing_nominal_steps": missing_steps,
            "largest_gap_s": float(np.nanmax(delta[gap])) if gap.any() else 0.0,
            "median_interval_s": float(np.nanmedian(delta)) if n > 1 else None,
            "nominal_interval_s": self.nominal, "gap_threshold_s": self._group_gap_threshold})
        if not c:
            return

        # ---------------------------------------------------------- per-channel structural
        st.invalid |= (ts_invalid | dup)[:, None]
        type_counts = {}
        for j, ch in enumerate(chans):
            tm = self.L.type_masks.get(ch)
            fin = np.isfinite(X[:, j])
            masks = {}
            if tm is not None:
                masks = {k: v[rid] for k, v in tm.items()}
            marker = masks.get("marker", np.zeros(n, bool))
            empty = masks.get("empty", np.zeros(n, bool)) & ~fin
            bad = masks.get("bad_type", np.zeros(n, bool))
            nonfin = masks.get("nonfinite", np.zeros(n, bool))
            other = ~fin & ~marker & ~empty & ~bad & ~nonfin
            type_counts[ch] = {"marker": int(marker.sum()), "empty": int(empty.sum()), "bad_type": int(bad.sum()),
                               "nonfinite": int(nonfin.sum()), "other_missing": int(other.sum())}
            for name, m, d in (("missing_value_marker", marker, "Documented missing-value encoding."),
                               ("missing_value_empty", empty | other, "Empty/absent cell."),
                               ("invalid_data_type", bad, "Non-numeric token in numeric channel."),
                               ("nonfinite_value", nonfin, "Infinite literal.")):
                if m.any():
                    meta = RuleMeta(name, "structural_issue", "deterministic_observation", "exclude", d)
                    self._emit(st, m, meta, ch, split=np.zeros(n, bool))
            st.invalid[:, j] |= ~fin
        st.counts["type"] = type_counts

        self._discrete_states(st)
        self._constant_runs(st)
        for spec in self.cfg.get("rules", []):
            getattr(self, f"_rule_{spec['type']}")(st, spec)
        self._statistical(st)
        self._events(st)
        self._annotate_approved_operating_states(st, first_flag_index)
        self._finalize(st)

    def _annotate_approved_operating_states(self, st: GroupState, first_flag_index: int):
        """Attach evidence to matching review flags; never erase a flag or release a hold.

        This is deliberately *post-detection*. An independently approved rule
        can explain a normal operating mode, but cannot create certified-clean
        data or alter the original flag/eligibility accounting.
        """
        for rule in self.cfg.get("normal_state_rules", []):
            if not rule.get("enabled", False):
                continue
            required = ("id", "normal_when", "channels", "applies_to", "approved_by",
                        "approved_on", "evidence")
            absent = [k for k in required if not rule.get(k)]
            if rule.get("status") != "approved" or absent:
                raise ValueError(f"Normal-state rule {rule.get('id', '<unnamed>')} is not approved: {absent}")
            channels = set(select_channels(rule["channels"], st.chans, self.ds, self.L))
            if not channels:
                continue
            try:
                normal = self._eval(st, rule["normal_when"])
            except Exception as exc:
                raise ValueError(f"Cannot evaluate normal-state rule {rule['id']}: {exc}") from exc
            if normal.shape != (len(st.t),):
                raise ValueError(f"Normal-state rule {rule['id']} does not yield a row-wise mask")
            applicable = set(rule["applies_to"])
            for flag in self.flags[first_flag_index:]:
                if (flag.get("rule") not in applicable or flag.get("channel") not in channels
                        or flag.get("reference_action") != "review"):
                    continue
                a, b = flag.get("start_pos"), flag.get("end_pos")
                if a is None or b is None or not 0 <= a <= b < len(normal):
                    continue
                # Entire flagged interval must satisfy the documented state.
                if normal[a:b + 1].all():
                    flag["operating_state_rule_id"] = rule["id"]
                    flag["operating_state_rule_evidence"] = rule["evidence"]

    # ------------------------------------------------------------------ discrete states
    def _discrete_states(self, st: GroupState):
        dcfg = self.cfg.get("discrete_states", {})
        for j, ch in enumerate(st.chans):
            if self.L.kinds.get(ch) != "binary":
                continue
            allowed = np.array(dcfg.get("allowed", {}).get(ch, dcfg.get("default_allowed", [0, 1])), float)
            x = st.X[:, j]
            bad = np.isfinite(x) & ~np.isclose(x[:, None], allowed[None, :], atol=1e-9).any(axis=1)
            if bad.any():
                meta = _meta(dcfg, "unexpected_discrete_state", "suspected_measurement_defect",
                             "deterministic_observation", dcfg.get("action", "hold"))
                meta.details = f"Value outside documented states {allowed.tolist()}"
                self._emit(st, bad, meta, ch)
                self._apply(st, bad[:, None], [j], meta)

    # ------------------------------------------------------------------ constant runs
    def _constant_runs(self, st: GroupState):
        ccfg = self.cfg.get("constant_run")
        if not ccfg or not ccfg.get("enabled", True):
            return
        targets = select_channels(ccfg.get("channels", ["@continuous", "@kind:circular"]), st.chans, self.ds, self.L)
        eq = C.equal_to_previous(st.X, st.boundary)
        exempt = ccfg.get("exempt_values", {})
        legit = {}
        for ch in targets:
            j = st.chans.index(ch)
            o = {**ccfg, **ccfg.get("overrides", {}).get(ch, {})}
            if o.get("enabled", True) is False:
                continue
            min_pts, min_dur = int(o.get("min_points", 6)), float(o.get("min_duration_s", 0))
            sensor = self.ds.sensors.get(self.L.sensor_of.get(ch, ch))
            if sensor is not None and sensor.sample_and_hold_minutes:
                mult = float(o.get("sample_and_hold_multiplier", 3))
                min_dur = max(min_dur, mult * float(sensor.sample_and_hold_minutes) * 60)
            s, e = C.persistence_runs(eq[:, j], st.t, st.boundary, min_pts, min_dur)
            if not s.size:
                continue
            vals = st.X[s, j]
            ex = np.array(exempt.get(ch, exempt.get("*", [])), float)
            is_ex = np.isclose(vals[:, None], ex[None, :]).any(axis=1) if ex.size else np.zeros(len(s), bool)
            legit[ch] = int((e[is_ex] - s[is_ex] + 1).sum())
            if (~is_ex).any():
                m = C.expand_runs(len(st.t), s[~is_ex], e[~is_ex])
                meta = _meta(o, "long_exact_constant", "uncertain_requires_review", "deterministic_observation",
                             o.get("action", "review"))
                meta.details = (meta.details or "Exact persistence of one channel; operating-state review needed.") \
                    + f" [min_points={min_pts}, min_duration_s={min_dur:.0f}]"
                self._emit(st, m, meta, ch)
                self._apply(st, m[:, None], [j], meta)
        st.counts["constant_at_documented_value"] = legit

    # ------------------------------------------------------------------ configurable rules
    def _cols(self, st, spec, key="channels"):
        return select_channels(spec.get(key), st.chans, self.ds, self.L)

    def _apply_to(self, st, spec, default):
        names = select_channels(spec["apply_to"], st.chans, self.ds, self.L) if "apply_to" in spec else default
        return [st.chans.index(c) for c in names], names

    def _rule_joint_constant(self, st: GroupState, spec: dict):
        cols = self._cols(st, spec)
        if len(cols) < 2:
            return
        idx = [st.chans.index(c) for c in cols]
        eq = C.equal_to_previous(st.X[:, idx], st.boundary).all(axis=1)
        s, e = C.persistence_runs(eq, st.t, st.boundary, int(spec.get("min_points", 2)),
                                  float(spec.get("min_duration_s", 0)))
        if not s.size:
            return
        m = C.expand_runs(len(st.t), s, e)
        meta = _meta(spec, "joint_constant", "suspected_measurement_defect", "deterministic_observation", "hold")
        aidx, anames = self._apply_to(st, spec, cols)
        label = spec.get("channel_label", f"<{len(cols)} channels>")
        self._emit(st, m, meta, label, channels=";".join(cols))
        self._apply(st, np.repeat(m[:, None], len(aidx), axis=1), aidx, meta)

    def _rule_partial_joint_constant(self, st: GroupState, spec: dict):
        cols = self._cols(st, spec)
        idx = [st.chans.index(c) for c in cols]
        if len(idx) < 3:
            return
        eq = C.equal_to_previous(st.X[:, idx], st.boundary)
        frac = eq.mean(axis=1)
        cand = (frac >= float(spec["min_fraction"])) & ~eq.all(axis=1)
        s, e = C.persistence_runs(cand, st.t, st.boundary, int(spec.get("min_points", 2)),
                                  float(spec.get("min_duration_s", 0)))
        meta = _meta(spec, "partial_joint_constant", "suspected_measurement_defect", "deterministic_observation",
                     "hold")
        for a, b in zip(s, e):
            constant_cols = [k for k in range(len(idx)) if eq[a + 1:b + 1, k].all()]
            if not constant_cols:
                continue
            m = np.zeros(len(st.t), bool)
            m[a:b + 1] = True
            names = [cols[k] for k in constant_cols]
            self._emit(st, m, meta, f"<{len(names)} of {len(cols)} channels>", channels=";".join(names),
                       details=(meta.details + f" Constant: {len(names)}/{len(cols)} channels.").strip())
            self._apply(st, np.repeat(m[:, None], len(names), axis=1), [idx[k] for k in constant_cols], meta)

    def _eval(self, st: GroupState, expr: str) -> np.ndarray:
        frame = pd.DataFrame(st.X, columns=st.chans)
        res = frame.eval(expr, engine="python")
        return np.asarray(pd.Series(res).fillna(False).to_numpy(dtype=bool))

    def _rule_condition(self, st: GroupState, spec: dict):
        needed = spec.get("requires", [])
        if any(r not in st.chans for r in needed):
            return
        m = self._eval(st, spec["expr"])
        s, e = C.runs(m, st.boundary)
        if s.size:
            npts = e - s + 1
            dur = st.t[e] - st.t[s]
            ok = (npts >= int(spec.get("min_points", 1))) & (dur >= float(spec.get("min_duration_s", 0)))
            m = C.expand_runs(len(st.t), s[ok], e[ok])
        else:
            return
        meta = _meta(spec, "condition", "uncertain_requires_review", "deterministic_observation", "review")
        aidx, anames = self._apply_to(st, spec, needed)
        self._emit(st, m, meta, spec.get("channel_label", ";".join(anames)), channels=";".join(anames),
                   details=(meta.details + f" [expr: {spec['expr']}]").strip())
        if aidx:
            self._apply(st, np.repeat(m[:, None], len(aidx), axis=1), aidx, meta)

    def _rule_per_channel_condition(self, st: GroupState, spec: dict):
        """Expression in terms of ``x`` evaluated separately on every selected channel."""
        cols = self._cols(st, spec)
        meta = _meta(spec, "per_channel_condition", "uncertain_requires_review", "deterministic_observation",
                     "review")
        for ch in cols:
            j = st.chans.index(ch)
            x = st.X[:, j]
            with np.errstate(invalid="ignore"):
                m = np.asarray(eval(spec["expr"], {"np": np}, {"x": x}), bool) & np.isfinite(x)  # noqa: S307
            s, e = C.runs(m, st.boundary)
            ok = (e - s + 1) >= int(spec.get("min_points", 1))
            m = C.expand_runs(len(st.t), s[ok], e[ok])
            if m.any():
                self._emit(st, m, meta, ch, details=(meta.details + f" [x: {spec['expr']}]").strip())
                self._apply(st, m[:, None], [j], meta)

    def _rule_channel_hold(self, st: GroupState, spec: dict):
        """Whole-channel qualification hold pending contextual review (e.g. TEP xmeas_37)."""
        meta = _meta(spec, "channel_qualification_hold", "uncertain_requires_review", "unverified_interpretation",
                     "hold")
        for ch in self._cols(st, spec):
            j = st.chans.index(ch)
            m = np.isfinite(st.X[:, j])
            self._emit(st, m, meta, ch, split=np.zeros(len(st.t), bool))
            self._apply(st, m[:, None], [j], meta)

    def _rule_min_mean_max(self, st: GroupState, spec: dict):
        tol = float(spec.get("tolerance", 1e-9))
        for trip in spec["triples"]:
            if not all(x in st.chans for x in trip):
                continue
            lo, mid, hi = (st.X[:, st.chans.index(x)] for x in trip)
            ok = np.isfinite(lo) & np.isfinite(mid) & np.isfinite(hi)
            bad = ok & ((lo > mid + tol) | (mid > hi + tol) | (lo > hi + tol))
            meta = _meta(spec, "min_mean_max_order", "uncertain_requires_review", "deterministic_observation",
                         "review")
            self._emit(st, bad, meta, trip[1], channels=";".join(trip))
            self._apply(st, np.repeat(bad[:, None], 3, axis=1), [st.chans.index(x) for x in trip], meta)

    def _rule_calendar_day_repeat(self, st: GroupState, spec: dict):
        cols = self._cols(st, spec)
        if self.L.time_kind != "datetime" or not cols:
            return
        idx = [st.chans.index(c) for c in cols]
        day = pd.to_datetime(pd.Series(st.times)).dt.floor("D")
        hour_of_day = pd.to_datetime(pd.Series(st.times)).dt.hour
        frame = pd.DataFrame(st.X[:, idx])
        frame["__day__"], frame["__h__"] = day.to_numpy(), hour_of_day.to_numpy()
        expected = int(round(86400 / float(self.nominal)))
        days = {}
        for d, part in frame.groupby("__day__", sort=True):
            if len(part) == expected and part["__h__"].is_unique:
                days[d] = part.sort_values("__h__").drop(columns=["__day__", "__h__"]).to_numpy()
        keys = sorted(days)
        m = np.zeros(len(st.t), bool)
        for a, b in zip(keys[:-1], keys[1:]):
            if (b - a) == pd.Timedelta(days=1) and np.array_equal(days[a], days[b], equal_nan=False):
                m |= (day == b).to_numpy()
        meta = _meta(spec, "calendar_day_copy_of_previous_day", "suspected_measurement_defect",
                     "deterministic_observation", "hold")
        self._emit(st, m, meta, f"<{len(cols)} channels>", channels=";".join(cols))
        self._apply(st, np.repeat(m[:, None], len(idx), axis=1), idx, meta)

    def _rule_calibrated_relation(self, st: GroupState, spec: dict):
        name = spec["name"]
        y, x = spec["y"], spec["x"]
        if y not in st.chans or x not in st.chans or not self.profile:
            return
        rel = self.profile.get("relations", {}).get(name)
        if not rel or not rel.get("resid_sigma"):
            return
        where = self._eval(st, spec["where"]) if spec.get("where") else np.ones(len(st.t), bool)
        yy, xx = st.X[:, st.chans.index(y)], st.X[:, st.chans.index(x)]
        if rel.get("type") == "ratio":
            resid = yy - rel["slope"] * xx
        else:
            resid = yy - (rel["intercept"] + rel["slope"] * xx)
        score = np.abs(resid - rel.get("resid_center", 0.0)) / rel["resid_sigma"]
        m = where & np.isfinite(score) & (score > float(spec.get("k", 8)))
        s, e = C.runs(m, st.boundary)
        ok = (e - s + 1) >= int(spec.get("min_points", 1))
        m = C.expand_runs(len(st.t), s[ok], e[ok])
        meta = _meta(spec, name, "statistical_candidate", "statistical_suspicion", "review")
        meta.details = (meta.details + f" Frozen relation {rel}; k={spec.get('k', 8)}").strip()
        self._emit(st, m, meta, y, channels=f"{y};{x}", score=score)
        self._apply(st, np.repeat(m[:, None], 2, axis=1), [st.chans.index(y), st.chans.index(x)], meta)

    def _segments_of(self, st: GroupState, min_len: int):
        s, e = C.runs(np.ones(len(st.t), bool), st.boundary)
        return [(a, b) for a, b in zip(s, e) if b - a + 1 >= min_len]

    def _rule_value_resolution_regime(self, st: GroupState, spec: dict):
        """Detect switches in the numeric resolution signature of the export.

        A row is 'on grid' when at least ``row_fraction`` of its finite, selected channels are integer
        multiples of 1/``grid_denominator``. Runs of the same state lasting >= ``min_run_points`` are
        regimes; each switch between consecutive regimes becomes a segment boundary for ALL channels
        (so no candidate reference interval mixes two export regimes) and a review flag. The cause
        (upstream aggregation/definition change) is an unverified interpretation.
        """
        cols = [c for c in self._cols(st, spec) if self.L.kinds.get(c) == "continuous"]
        if not cols or len(st.t) < 2:
            return
        idx = [st.chans.index(c) for c in cols]
        X = st.X[:, idx]
        den = float(spec.get("grid_denominator", 600))
        atol = float(spec.get("atol", 1e-6))
        fin = np.isfinite(X)
        with np.errstate(invalid="ignore"):
            on = fin & np.isclose(X * den, np.round(X * den), atol=atol)
        nfin = fin.sum(axis=1)
        frac = np.where(nfin > 0, on.sum(axis=1) / np.maximum(nfin, 1), np.nan)
        state = np.where(np.isnan(frac), -1, (frac >= float(spec.get("row_fraction", 0.5))).astype(int))
        min_run = int(spec.get("min_run_points", 24))
        change = np.r_[True, state[1:] != state[:-1]]
        starts = np.flatnonzero(change)
        ends = np.r_[starts[1:] - 1, len(state) - 1]
        regimes = [(a, b, int(state[a])) for a, b in zip(starts, ends) if state[a] >= 0 and b - a + 1 >= min_run]
        meta = _meta(spec, "value_resolution_regime_change", "uncertain_requires_review",
                     "deterministic_observation", "boundary")
        self.resolution_regimes.extend(
            {"group_id": st.gid, "start": _fmt_time(st.times[a], self.L.time_kind),
             "end": _fmt_time(st.times[b], self.L.time_kind), "on_grid": bool(s), "n_points": int(b - a + 1)}
            for a, b, s in regimes)
        for (a0, b0, s0), (a1, b1, s1) in zip(regimes, regimes[1:]):
            if s0 == s1:
                continue
            m = np.zeros(len(st.t), bool)
            m[a1 - 1:a1 + 1] = True
            st.boundary[a1] = True
            lab = lambda s: f"on 1/{den:g} grid" if s else f"off 1/{den:g} grid"  # noqa: E731
            self._emit(st, m, meta, "__all_selected__", channels=f"{len(cols)} channels", split=np.zeros(len(st.t), bool),
                       details=(f"Export resolution regime switches from '{lab(s0)}' "
                                f"({_fmt_time(st.times[a0], self.L.time_kind)}..{_fmt_time(st.times[b0], self.L.time_kind)}, "
                                f"{b0 - a0 + 1} pts) to '{lab(s1)}' (from {_fmt_time(st.times[a1], self.L.time_kind)}, "
                                f"{b1 - a1 + 1} pts in first run). Segments are split here; values are not rejected. "
                                + meta.details).strip())

    def _rule_scale_shift(self, st: GroupState, spec: dict):
        cols = [c for c in self._cols(st, spec) if self.L.kinds.get(c) == "continuous"]
        if not cols:
            return
        idx = [st.chans.index(c) for c in cols]
        W = int(spec["window_points"])
        ratio_thr = float(spec.get("ratio_threshold", 1.5))
        meta = _meta(spec, "scale_or_definition_shift", "uncertain_requires_review", "deterministic_observation",
                     "hold")
        for a, b in self._segments_of(st, 2 * W):
            sub = pd.DataFrame(st.X[a:b + 1, idx])
            past = C.backward_rolling(sub, W, "median", min_periods=int(0.8 * W))
            fut = C.forward_rolling(sub, W, "median", min_periods=int(0.8 * W))
            floor = np.array([float(spec.get("abs_floor", {}).get(c, spec.get("abs_floor_default", 1e-6)))
                              if isinstance(spec.get("abs_floor"), dict) else float(spec.get("abs_floor", 1e-6))
                              for c in cols])
            ok = (np.abs(past) > floor) & (np.abs(fut) > floor) & (np.sign(past) == np.sign(fut))
            with np.errstate(divide="ignore", invalid="ignore"):
                r = np.abs(fut) / np.abs(past)
                sc = np.where(ok, np.maximum(r, 1 / r), np.nan)
            peaks = C.local_peaks(sc, ratio_thr, W)
            xs = sub.to_numpy()
            jump = np.full(xs.shape, np.nan)
            jump[1:] = np.abs(np.diff(xs, axis=0))
            for k in range(len(cols)):
                pk = np.flatnonzero(peaks[:, k])
                if not pk.size:
                    continue
                # cluster plateau duplicates (peaks closer than W/2 belong to the same change)
                clusters = np.split(pk, np.flatnonzero(np.diff(pk) > W // 2) + 1)
                for cl in clusters:
                    centre = int(cl[len(cl) // 2])
                    lo_i, hi_i = max(1, centre - W // 2), min(len(xs) - 1, centre + W // 2)
                    win = jump[lo_i:hi_i + 1, k]
                    if not np.isfinite(win).any():
                        continue
                    i = lo_i + int(np.nanargmax(win))        # largest single-step change = transition
                    m = np.zeros(len(st.t), bool)
                    m[a + i - 1:a + i + 1] = True
                    r = float(np.nanmax(sc[cl, k]))
                    self._emit(st, m, meta, cols[k], score=np.where(m, r, np.nan),
                               details=(f"Median over {W} pts before={past[centre, k]:.4g}, "
                                        f"after={fut[centre, k]:.4g} (ratio {r:.2f}); transition localised at the "
                                        f"largest step ({jump[i, k]:.4g}). Possible unit/scale/definition change; "
                                        "only the transition is held, regimes kept. " + meta.details).strip())
                    self._apply(st, m[:, None], [idx[k]], meta)

    # ------------------------------------------------------------------ statistical checks
    def _statistical(self, st: GroupState):
        scfg = self.cfg.get("statistical")
        if not scfg or not self.profile:
            return
        cols = [c for c in select_channels(scfg.get("channels", ["@continuous"]), st.chans, self.ds, self.L)
                if self.L.kinds.get(c) == "continuous" and c in self.profile.get("channels", {})]
        if not cols:
            return
        idx = [st.chans.index(c) for c in cols]
        P = self.profile["channels"]
        center = np.array([P[c]["center"] for c in cols], float)
        sigma = np.array([P[c]["robust_sigma"] or np.nan for c in cols], float)
        dsig = np.array([P[c]["diff_robust_sigma"] or np.nan for c in cols], float)
        dstd = np.array([P[c].get("diff_std") or np.nan for c in cols], float)
        # first-difference scale: robust sigma, falling back to std when MAD is 0 (quantized series)
        dscale = np.where(dsig > 0, dsig, dstd)
        rstd = np.array([P[c].get("rolling_std_median") or np.nan for c in cols], float)
        X = st.X[:, idx]
        n = len(st.t)
        sm = lambda r: RuleMeta(r, "statistical_candidate", "statistical_suspicion", "review")  # noqa: E731

        def allowed(test):
            """Optional per-test channel restriction (``channels`` selector inside the test config)."""
            if not isinstance(test, dict) or "channels" not in test:
                return np.ones(len(cols), bool)
            keep = set(select_channels(test["channels"], st.chans, self.ds, self.L))
            return np.array([c in keep for c in cols])

        def diff_scale_for(test):
            mode = (test or {}).get("diff_scale", "robust") if isinstance(test, dict) else "robust"
            if mode == "std":
                return np.where(dstd > 0, dstd, np.nan)
            if mode == "max":
                return np.fmax(dscale, dstd)
            return dscale

        def emit_cols(mask, score, rule, detail, test=None):
            mask = mask & allowed(test)[None, :]
            meta = sm(rule)
            for k, ch in enumerate(cols):
                if mask[:, k].any():
                    self._emit(st, mask[:, k], meta, ch, score=score[:, k], details=detail.format(ch=ch))
            self._apply(st, mask, idx, meta)

        g = scfg.get("global_outlier")
        if g:
            sc = np.abs(X - center) / np.where(sigma > 0, sigma, np.nan)
            emit_cols(np.isfinite(sc) & (sc > g["k"]), sc, "global_outlier",
                      f"|x-median|/robust_sigma > {g['k']} (frozen calibration)", g)
        sp = scfg.get("isolated_spike")
        if sp:
            ds_ = diff_scale_for(sp)
            m, sc = C.isolated_spikes(X, st.boundary, ds_[None, :], sp["k"], sp.get("return_ratio", 0.5))
            emit_cols(m, sc, "isolated_spike",
                      f"single-point excursion > {sp['k']} x frozen diff scale ({sp.get('diff_scale', 'robust')})", sp)
        sj = scfg.get("sudden_change")
        if sj:
            d = C.within_group_diffs(X, st.boundary)
            ds_ = diff_scale_for(sj)
            sc = np.abs(d) / np.where(ds_ > 0, ds_, np.nan)
            emit_cols(np.isfinite(sc) & (sc > sj["k"]), sc, "sudden_change",
                      f"|first difference| > {sj['k']} x frozen diff scale ({sj.get('diff_scale', 'robust')})", sj)
        lo, ls, vc, lv = (scfg.get(k) for k in ("local_outlier", "level_shift", "variance_change", "low_variability"))
        if not any((lo, ls, vc, lv)):
            return
        M = {k: np.zeros((n, len(cols)), bool) for k in ("lo", "ls", "vc", "lv")}
        S = {k: np.full((n, len(cols)), np.nan) for k in ("lo", "ls", "vc", "lv")}
        minw = min(w for w in (lo and lo["window"], ls and 2 * ls["window"], vc and 2 * vc["window"],
                               lv and lv["window"]) if w)
        for a, b in self._segments_of(st, minw):
            sub = pd.DataFrame(X[a:b + 1])
            sl = slice(a, b + 1)
            if lo and (b - a + 1) >= lo["window"]:
                W = int(lo["window"])
                med = C.rolling(sub, W, "median")
                mad = (sub - med).abs().rolling(W, center=True, min_periods=max(3, W // 2)).median().to_numpy() * C.MAD_TO_SIGMA
                floor = np.array([float(lo.get("floor", {}).get(c, 0.0)) if isinstance(lo.get("floor"), dict)
                                  else float(lo.get("floor", 0.0)) for c in cols])
                scale = np.fmax(mad, dscale[None, :])
                dev = np.abs(sub.to_numpy() - med)
                sc = dev / scale
                M["lo"][sl] = np.isfinite(sc) & (sc > lo["k"]) & (dev > floor[None, :])
                S["lo"][sl] = sc
            if ls and (b - a + 1) >= 2 * ls["window"]:
                W = int(ls["window"])
                past = C.backward_rolling(sub, W, "median", int(0.8 * W))
                fut = C.forward_rolling(sub, W, "median", int(0.8 * W))
                sc = np.abs(fut - past) / np.where(sigma > 0, sigma, np.nan)[None, :]
                M["ls"][sl] = C.local_peaks(sc, ls["k"], W)
                S["ls"][sl] = sc
            if vc and (b - a + 1) >= 2 * vc["window"]:
                W = int(vc["window"])
                p = C.backward_rolling(sub, W, "std", int(0.8 * W))
                f = C.forward_rolling(sub, W, "std", int(0.8 * W))
                floor = np.where(dscale > 0, dscale, np.nan)[None, :] * float(vc.get("min_std_in_diff_scale", 1.0))
                ok = (p > floor) & (f > floor)
                with np.errstate(divide="ignore", invalid="ignore"):
                    r = np.where(ok, np.maximum(f / p, p / f), np.nan)
                M["vc"][sl] = C.local_peaks(r, vc["ratio"], W)
                S["vc"][sl] = r
            if lv and (b - a + 1) >= lv["window"]:
                W = int(lv["window"])
                sd = C.rolling(sub, W, "std")
                thr = rstd[None, :] * float(lv["fraction"])
                m = np.isfinite(sd) & (sd > 0) & (sd < thr)
                S["lv"][sl] = sd / rstd[None, :]
                M["lv"][sl] = m
        if lo:
            emit_cols(M["lo"], S["lo"], "local_outlier",
                      f"|x-rolling median({lo['window']})| > {lo['k']} x local robust scale", lo)
        if ls:
            emit_cols(M["ls"], S["ls"], "level_shift",
                      f"median shift between adjacent {ls['window']}-pt windows > {ls['k']} x frozen robust sigma", ls)
        if vc:
            emit_cols(M["vc"], S["vc"], "variance_change",
                      f"std ratio between adjacent {vc['window']}-pt windows > {vc['ratio']}", vc)
        if lv:
            # keep only runs at least one window long
            m = M["lv"]
            for k in range(m.shape[1]):
                s, e = C.runs(m[:, k], st.boundary)
                ok = (e - s + 1) >= int(lv["window"])
                m[:, k] = C.expand_runs(n, s[ok], e[ok])
            emit_cols(m, S["lv"], "low_variability",
                      f"rolling std({lv['window']}) < {lv['fraction']} x frozen typical rolling std (not exact constant)", lv)

    # ------------------------------------------------------------------ events
    def _events(self, st: GroupState):
        ev = self.events
        if ev is None or ev.empty:
            return
        meta_default = RuleMeta("documented_process_event", "documented_process_event", "documented_evidence",
                                self.cfg.get("events", {}).get("action", "reserve"))
        for _, e in ev.iterrows():
            if str(e.get("group_id", "*")) not in ("*", st.gid):
                continue
            if self.L.time_kind == "relative_seconds":
                lo, hi = float(e["start"]), float(e["end"])
            else:
                lo = pd.Timestamp(e["start"]).value / 1e9
                hi = pd.Timestamp(e["end_inclusive"]).value / 1e9
            m = np.isfinite(st.t) & (st.t >= lo) & (st.t <= hi)
            if not m.any():
                continue
            aff = str(e.get("affected_channels", "*"))
            names = st.chans if aff == "*" else [c for c in aff.split(";") if c in st.chans]
            meta = RuleMeta(f"documented_event:{e['event_id']}", meta_default.category, meta_default.evidence_level,
                            meta_default.action, f"{e['event_type']} ({e['source']}). Process event, NOT a "
                                                 "sensor-corruption label.")
            self._emit(st, m, meta, "__process__", channels=";".join(names) if aff != "*" else "*",
                       split=np.zeros(len(st.t), bool))
            self._apply(st, np.repeat(m[:, None], len(names), axis=1), [st.chans.index(c) for c in names], meta)

    # ------------------------------------------------------------------ accounting + segments
    def _finalize(self, st: GroupState):
        n = len(st.t)
        role = self.L.group_reference_role.get(st.gid, "reference_candidate")
        not_ref = role != "reference_candidate"
        invalid = st.invalid
        hold = st.hold & ~invalid
        reserved = st.reserved & ~invalid & ~hold
        nonref = np.zeros_like(invalid) if not not_ref else (~invalid & ~hold & ~reserved)
        eligible = ~invalid & ~hold & ~reserved & ~nonref
        seg_policy = self.cfg.get("segments", {})
        min_pts = int(seg_policy.get("min_points", self.min_points))
        tk = self.L.time_kind
        rid = st.g["__row_id__"].to_numpy()
        for j, ch in enumerate(st.chans):
            s, e = C.runs(eligible[:, j], st.boundary)
            lens = e - s + 1
            keep = lens >= min_pts
            for a, b in zip(s[keep], e[keep]):
                self.segments.append({"dataset": self.ds.key, "job": self.L.job, "group_id": st.gid, "channel": ch,
                                      "start_time": _fmt_time(st.times[a], tk), "end_time": _fmt_time(st.times[b], tk),
                                      "start_pos": int(a), "end_pos": int(b), "start_row_id": int(rid[a]),
                                      "end_row_id": int(rid[b]), "n_points": int(b - a + 1),
                                      "n_statistical_review_inside": int(st.review_stat[a:b + 1, j].sum()),
                                      "n_uncertain_review_inside": int(st.review_uncertain[a:b + 1, j].sum()),
                                      "overlaps_calibration_partition": bool(st.calib[a:b + 1].any()),
                                      "qualification": "provisional_not_verified"})
            tc = st.counts["type"][ch]
            self.accounting.append({
                "dataset": self.ds.key, "job": self.L.job, "group_id": st.gid, "channel": ch,
                "kind": self.L.kinds.get(ch), "reference_role": role, "n_original": n,
                "n_invalid_timestamp_or_duplicate": int(((~np.isfinite(st.t)) | (
                    pd.Series(st.t).duplicated(keep=False).to_numpy())).sum()),
                "n_missing_marker": tc["marker"], "n_missing_empty": tc["empty"] + tc["other_missing"],
                "n_invalid_type": tc["bad_type"], "n_nonfinite": tc["nonfinite"],
                "n_invalid_total": int(invalid[:, j].sum()),
                "n_provisional_hold": int(hold[:, j].sum()),
                "n_reserved_documented_event": int(reserved[:, j].sum()),
                "n_not_reference_split": int(nonref[:, j].sum()),
                "n_statistical_review_candidates": int((st.review_stat[:, j] & ~invalid[:, j]).sum()),
                "n_uncertain_review_kept": int((st.review_uncertain[:, j] & eligible[:, j]).sum()),
                "n_constant_at_documented_value": int(st.counts.get("constant_at_documented_value", {}).get(ch, 0)),
                "n_eligible_before_min_length": int(eligible[:, j].sum()),
                "n_short_interval_excluded": int(lens[~keep].sum()),
                "n_short_intervals": int((~keep).sum()),
                "n_retained_in_segments": int(lens[keep].sum()),
                "n_segments": int(keep.sum()), "min_points": min_pts,
                "qualified_clean": False})
        for set_name, members in seg_policy.get("multivariate_sets", {}).items():
            names = select_channels(members, st.chans, self.ds, self.L)
            if not names or (isinstance(members, list) and not all(m.startswith("@") or m.startswith("!") or m in
                                                                   st.chans for m in members)):
                continue
            idx = [st.chans.index(c) for c in names]
            mv = eligible[:, idx].all(axis=1)
            s, e = C.runs(mv, st.boundary)
            lens = e - s + 1
            keep = lens >= min_pts
            for a, b in zip(s[keep], e[keep]):
                self.mv_segments.append({"dataset": self.ds.key, "job": self.L.job, "group_id": st.gid,
                                         "channel_set": set_name, "n_channels": len(names),
                                         "start_time": _fmt_time(st.times[a], tk), "end_time": _fmt_time(st.times[b], tk),
                                         "start_pos": int(a), "end_pos": int(b), "start_row_id": int(rid[a]),
                                         "end_row_id": int(rid[b]), "n_points": int(b - a + 1),
                                         "n_rows_with_statistical_review": int(st.review_stat[a:b + 1][:, idx].any(axis=1).sum()),
                                         "qualification": "provisional_not_verified"})
            self.accounting.append({"dataset": self.ds.key, "job": self.L.job, "group_id": st.gid,
                                    "channel": f"[set] {set_name}", "kind": "multivariate", "reference_role": role,
                                    "n_original": n, "n_invalid_total": int(invalid[:, idx].any(axis=1).sum()),
                                    "n_provisional_hold": int((hold[:, idx].any(axis=1) & ~invalid[:, idx].any(axis=1)).sum()),
                                    "n_reserved_documented_event": int(reserved[:, idx].any(axis=1).sum()),
                                    "n_not_reference_split": int(nonref[:, idx].any(axis=1).sum()),
                                    "n_statistical_review_candidates": int(st.review_stat[:, idx].any(axis=1).sum()),
                                    "n_eligible_before_min_length": int(mv.sum()),
                                    "n_short_interval_excluded": int(lens[~keep].sum()),
                                    "n_short_intervals": int((~keep).sum()),
                                    "n_retained_in_segments": int(lens[keep].sum()), "n_segments": int(keep.sum()),
                                    "min_points": min_pts, "qualified_clean": False,
                                    "members": ";".join(names)})

    # ------------------------------------------------------------------ driver
    def run(self):
        for flag in self.L.pre_flags:
            self.flags.append({"dataset": self.ds.key, "job": self.L.job, "channels": flag.get("channel"),
                               "start_time": flag.get("start_time", ""), "end_time": flag.get("end_time", ""),
                               **flag})
        root = self.profile
        per_class = (root or {}).get("per_class")
        for gid, g0 in self.L.df.groupby("__group__", sort=True, dropna=False):
            if per_class is not None:  # regime-specific frozen calibration: one profile per regime class
                cls = root.get("group_class", {}).get(str(gid))
                self.profile = per_class.get(cls) if cls is not None else None
            self.run_group(str(gid), g0.reset_index(drop=True))
        self.profile = root
        flags = pd.DataFrame(self.flags)
        for col in FLAG_COLUMNS:
            if col not in flags:
                flags[col] = None
        flags = flags[FLAG_COLUMNS]
        flags["flag_id"] = [f"{self.ds.key}:{self.L.job}:{i:07d}" for i in range(len(flags))]
        return flags


# ----------------------------------------------------------------------------- calibration
def fit_profile(ds: Dataset, loaded: Loaded, cfg: dict, row_mask: np.ndarray, provenance: dict) -> dict:
    """Fit robust per-channel statistics on the declared calibration partition ONLY."""
    tcfg = cfg.get("time", {})
    nominal = tcfg.get("nominal_interval_s", ds.cadence_seconds)
    gap_thr = tcfg.get("gap_threshold_s") or (float(nominal) + float(tcfg.get("interval_tolerance_s", 0)) if nominal else None)
    lv_window = int((cfg.get("statistical") or {}).get("low_variability", {}).get("window", 24))
    chans = {}
    df = loaded.df
    sel = df[row_mask[df["__row_id__"].to_numpy()]]
    per = {c: {"vals": [], "diffs": [], "rstd": []} for c in loaded.channels if loaded.kinds.get(c) == "continuous"}
    for gid, g in sel.groupby("__group__", sort=True):
        g = g.sort_values("__ts__", kind="mergesort")
        t = _seconds(g["__ts__"], loaded.time_kind)
        b = np.zeros(len(g), bool)
        if len(g):
            b[0] = True
            d = np.diff(t)
            b[1:] = ~np.isfinite(d) | (d <= 0) | ((d > gap_thr) if gap_thr else False)
        for c in loaded.channels_for(str(gid)):
            if c not in per:
                continue
            x = g[c].to_numpy(dtype=float)
            per[c]["vals"].append(x[np.isfinite(x)])
            dd = C.within_group_diffs(x, b)
            per[c]["diffs"].append(dd[np.isfinite(dd)])
            if len(x) >= lv_window:
                rs = pd.Series(x).rolling(lv_window, center=True, min_periods=lv_window).std().to_numpy()
                per[c]["rstd"].append(rs[np.isfinite(rs)])
    for c, d in per.items():
        v = np.concatenate(d["vals"]) if d["vals"] else np.empty(0)
        if v.size < 30:
            continue
        med, sig = C.robust_center_scale(v)
        dd = np.concatenate(d["diffs"]) if d["diffs"] else np.empty(0)
        dmed, dsig = C.robust_center_scale(dd) if dd.size >= 30 else (None, None)
        rs = np.concatenate(d["rstd"]) if d["rstd"] else np.empty(0)
        chans[c] = {"n_calibration": int(v.size), "center": med, "robust_sigma": sig,
                    "diff_center": dmed, "diff_robust_sigma": dsig,
                    "diff_std": float(np.std(dd)) if dd.size >= 30 else None,
                    "rolling_std_median": float(np.median(rs[rs > 0])) if (rs > 0).any() else None,
                    "q001": float(np.quantile(v, 0.001)), "q999": float(np.quantile(v, 0.999))}
    relations = {}
    for spec in cfg.get("rules", []):
        if spec["type"] != "calibrated_relation":
            continue
        y, x = spec["y"], spec["x"]
        if y not in sel or x not in sel:
            continue
        frame = sel[loaded.channels].reset_index(drop=True)
        w = frame.eval(spec["where"], engine="python").fillna(False).to_numpy(bool) if spec.get("where") \
            else np.ones(len(frame), bool)
        yy, xx = frame[y].to_numpy(float)[w], frame[x].to_numpy(float)[w]
        ok = np.isfinite(yy) & np.isfinite(xx)
        yy, xx = yy[ok], xx[ok]
        if yy.size < 50:
            continue
        if spec.get("model", "linear") == "ratio":
            slope = float(np.median(yy[xx != 0] / xx[xx != 0]))
            resid = yy - slope * xx
            rel = {"type": "ratio", "slope": slope, "intercept": 0.0}
        else:
            slope, intercept = np.polyfit(xx, yy, 1)
            resid = yy - (intercept + slope * xx)
            rel = {"type": "linear", "slope": float(slope), "intercept": float(intercept)}
        rc, rsig = C.robust_center_scale(resid)
        rel.update(resid_center=rc, resid_sigma=rsig, n_fit=int(yy.size), where=spec.get("where"))
        relations[spec["name"]] = rel
    return {"profile_schema": "tsdq-reference-profile-2", "dataset_key": ds.key,
            "context_sha256": ds.context_sha256, "provenance": provenance,
            "warning": "Fitted ONLY on the declared calibration partition; not clean ground truth.",
            "channels": chans, "relations": relations}
