"""Complete-collection screening of the Smart Factory IoT-enriched event log (figshare 20130794).

Both publisher versions (cleaned / data-quality-issues) are screened file by file:

* Pass 1 (parallel, checkpointed per file): streaming lxml parse through a hashing reader. The reader also
  counts raw ``key="stream:point"`` and ``<event>`` byte patterns, an independent check that every point and
  event element was parsed. Per stream (system | observation | procedure type) and within sub-event boundaries:
  timestamp validity, duplicates (identical/conflicting), out-of-order points, empty/NaT/non-numeric values,
  invalid binary states, malformed vectors, recording gaps (> k x within-event median step), long exact
  constants, provisional reference segments. Points WITHOUT a stream:observation attribute are kept as their own
  stream (never dropped). A compact numeric cache and per-point content hashes are written for later passes.
* Pass 2 (parallel): frozen per-stream-type statistical profile fitted ONLY on the cleaned collection, then
  global-outlier and isolated-spike candidates (review only) for both versions.
* Pass 3: MainProcess.xes integrity (traces, lifecycle, SubProcessID references vs files on disk), cross-version
  pairing of subprocess files (structural main-process key, verified by point-content overlap), and record
  reconciliation.

Raw files are never modified or copied. Results go to results/screening/smart_factory_iot_full/.
"""
from __future__ import annotations

import hashlib
import json
import re
import os
import time
import traceback
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from lxml import etree

from . import checks as C

XES_NS = "http://code.deckfour.org/xes"
STREAM_NS = "https://cpee.org/datastream/datastream.xesext"
T_EVENT, T_LIST, T_TRACE = (f"{{{XES_NS}}}{t}" for t in ("event", "list", "trace"))
T_STRING, T_DATE = f"{{{XES_NS}}}string", f"{{{XES_NS}}}date"
MAIN_NS = "http://www.xes-standard.org/"


def _sa(name: str) -> str:
    return f"{{{STREAM_NS}}}{name}"


SA_SYS, SA_OBS, SA_PROC, SA_INT, SA_STYPE, SA_TS, SA_VAL = (
    _sa(n) for n in ("system", "observation", "procedure_type", "interaction_type", "system_type",
                     "timestamp", "value"))
NO_OBS = "<missing stream:observation attribute>"
SA_SPEC = _sa("observation_specification")


def code_sha256() -> str:
    h = hashlib.sha256()
    for f in ("sf_full.py", "checks.py"):
        h.update((Path(__file__).resolve().parent / f).read_bytes())
    return h.hexdigest()


# ============================================================================ reading
class HashingReader:
    """File wrapper: SHA-256 of all bytes + byte-pattern counts (independent element census)."""
    PATTERNS = {"raw_point_tags": b'key="stream:point"', "raw_event_open_tags": b"<event>",
                "raw_trace_open_tags": b"<trace>"}

    def __init__(self, f, bufsize: int = 1 << 22):
        self.f, self.bufsize = f, bufsize
        self.sha = hashlib.sha256()
        self.nbytes = 0
        self.counts = dict.fromkeys(self.PATTERNS, 0)
        self.tail = b""

    def read(self, n=-1):
        b = self.f.read(self.bufsize if (n is None or n < 0) else n)
        if b:
            self.sha.update(b)
            self.nbytes += len(b)
            s = self.tail + b
            for k, p in self.PATTERNS.items():
                self.counts[k] += s.count(p) - self.tail.count(p)
            self.tail = s[-64:]
        return b


_RE_POINT = re.compile(rb'<list key="stream:point"')
_RE_KV = re.compile(rb'<(?:string|date) key="([^"]+)" value="([^"]*)"\s*/>')
_FRAG_HEAD = (b'<r xmlns="http://code.deckfour.org/xes" '
              b'xmlns:stream="https://cpee.org/datastream/datastream.xesext">')


class _ParseState:
    def __init__(self):
        self.streams: dict[tuple, tuple[list, list, list, list]] = {}
        self.events: list[dict] = []
        self.meta = {"subprocess_id": None, "n_points_missing_timestamp_element": 0,
                     "n_points_missing_value_element": 0, "encodings": set(), "n_points_outside_events": 0,
                     "specs": {}, "xml_error": None}
        self.ev_idx = -1
        self.cur = None

    def open_event(self):
        self.ev_idx += 1
        self.cur = {"event_index": self.ev_idx, "activity": None, "resource": None, "start": None, "end": None,
                    "n_points": 0}

    def close_event(self):
        if self.cur is not None:
            self.events.append(self.cur)
        self.cur = None

    def event_attr(self, k, v):
        if k == "concept:name":
            self.cur["activity"] = v
        elif k == "org:resource":
            self.cur["resource"] = v
        elif k == "time:timestamp":
            self.cur["start"] = v
        elif k == "operation_end_time":
            self.cur["end"] = v

    def point(self, el):
        meta = self.meta
        ts = val = None
        for ch in el:
            k = ch.get("key")
            if k == "stream:timestamp":
                ts = ch.get("value")
                meta["encodings"].add("key_value")
            elif k == "stream:value":
                val = ch.get("value")
            else:
                t2 = ch.get(SA_TS)
                if t2 is not None:
                    ts = t2
                    meta["encodings"].add("namespaced_attribute")
                else:
                    v2 = ch.get(SA_VAL)
                    if v2 is not None:
                        val = v2
        key = (el.get(SA_SYS), el.get(SA_OBS) or NO_OBS, el.get(SA_PROC), el.get(SA_INT), el.get(SA_STYPE))
        s = self.streams.get(key)
        if s is None:
            s = self.streams[key] = ([], [], [], [])
            meta["specs"][key] = el.get(SA_SPEC)
        s[0].append(ts)
        s[1].append(val)
        s[2].append(self.ev_idx if self.cur is not None else -1)
        s[3].append(len(s[3]))
        if ts is None:
            meta["n_points_missing_timestamp_element"] += 1
        if val is None:
            meta["n_points_missing_value_element"] += 1
        if self.cur is not None:
            self.cur["n_points"] += 1
        else:
            meta["n_points_outside_events"] += 1


def _line_offset(path: str, line: int) -> int:
    """Byte offset of the start of 1-based ``line``."""
    off, seen = 0, 1
    with open(path, "rb") as fh:
        while seen < line:
            b = fh.read(1 << 24)
            if not b:
                return off
            i = -1
            while seen < line:
                j = b.find(b"\n", i + 1)
                if j < 0:
                    break
                i, seen = j, seen + 1
            if seen == line:
                return off + i + 1
            off += len(b)
    return off


def _salvage(path: str, start: int, S: _ParseState) -> dict:
    """Resynchronising parse of the bytes from ``start`` (the start of the point that broke the strict parse).

    Every ``<list key="stream:point" ...> ... </list>`` fragment is parsed on its own (wrapped in a root that
    declares the XES namespaces); a fragment that is not well-formed is counted, never guessed. Event structure
    (``<event>``, ``</event>``, event-level key/value attributes) is tracked between fragments."""
    with open(path, "rb") as fh:
        fh.seek(start)
        data = fh.read()
    n_bad, bad_examples, pos, n = 0, [], 0, len(data)
    cache = {b'<list key="stream:point"': -2, b"<event>": -2, b"</event>": -2}

    def nxt(tok):  # cached forward search (avoids rescanning to EOF for every point)
        c = cache[tok]
        if c == -1 or c >= pos:
            return c
        cache[tok] = data.find(tok, pos)
        return cache[tok]
    while pos < n:
        nxt_pt = nxt(b'<list key="stream:point"')
        nxt_ev = nxt(b"<event>")
        nxt_end = nxt(b"</event>")
        cands = [(p, k) for p, k in ((nxt_pt, "pt"), (nxt_ev, "ev"), (nxt_end, "end")) if p >= 0]
        if not cands:
            break
        p, kind = min(cands)
        if kind == "pt":
            # between the previous position and this point: event-level attributes of an open event
            if S.cur is not None:
                gap = data[pos:p]
                if b'key="stream:datastream"' not in gap and gap.strip():
                    for k, v in _RE_KV.findall(gap):
                        S.event_attr(k.decode(), v.decode())
            close = data.find(b"</list>", p)
            nxt2 = data.find(b'<list key="stream:point"', p + 10)
            if close < 0 or (0 <= nxt2 < close):  # unterminated / swallowed point
                n_bad += 1
                bad_examples.append({"byte_offset": start + p, "head": data[p:p + 160].decode("utf-8", "replace")})
                pos = nxt2 if nxt2 >= 0 else n
                continue
            frag = data[p:close + 7]
            try:
                el = etree.fromstring(_FRAG_HEAD + frag + b"</r>")[0]
                S.point(el)
            except etree.XMLSyntaxError as exc:
                n_bad += 1
                bad_examples.append({"byte_offset": start + p, "error": str(exc),
                                     "head": frag[:160].decode("utf-8", "replace")})
            pos = close + 7
        elif kind == "ev":
            S.close_event()
            S.open_event()
            pos = p + 7
            # event-level attributes up to the datastream list
            ds = data.find(b'<list key="stream:datastream"', pos)
            ee = data.find(b"</event>", pos)
            stop = min(x for x in (ds, ee, n) if x >= 0)
            for k, v in _RE_KV.findall(data[pos:stop]):
                S.event_attr(k.decode(), v.decode())
            pos = stop
        else:
            S.close_event()
            pos = p + 8
    if S.cur is not None:
        S.events.append({**S.cur, "unterminated": True})
        S.cur = None
    return {"salvage_start_byte": start, "n_unparseable_point_fragments": n_bad,
            "unparseable_examples": bad_examples[:20]}


def parse_subprocess(path: str, salvage: bool = True):
    """Stream one subprocess XES file. Returns (streams, events, trace_meta, reader).

    Strict lxml streaming parse. If the file is not well-formed, everything before the error is kept; when
    ``salvage`` is on and raw point tags remain after the error position, a resynchronising per-point parse
    (``_salvage``) continues from the broken point, so one corrupted element does not hide the rest of the file.
    Unparseable fragments are counted exactly (raw census = parsed + unparseable)."""
    S = _ParseState()
    meta = S.meta
    cur_el = None
    err_line, err_col = None, 1
    with open(path, "rb") as fh:
        r = HashingReader(fh)
        it = etree.iterparse(r, events=("start", "end"), huge_tree=True)
        while True:
            try:
                action, el = next(it)
            except StopIteration:
                break
            except etree.XMLSyntaxError as exc:  # truncated / not well-formed: keep what was parsed
                meta["xml_error"] = f"{exc}"
                err_line, err_col = exc.position if getattr(exc, "position", None) else (exc.lineno, 1)
                while r.read():  # finish SHA-256 and raw census over the whole file
                    pass
                break
            tag = el.tag
            if action == "start":
                if tag == T_EVENT:
                    S.open_event()
                    cur_el = el
                continue
            if tag == T_LIST and el.get("key") == "stream:point":
                S.point(el)
                el.clear()
                parent = el.getparent()
                if parent is not None:  # free already-processed siblings (bounded memory in huge events)
                    while el.getprevious() is not None:
                        del parent[0]
            elif tag == T_EVENT:
                S.close_event()
                cur_el = None
                el.clear()
                parent = el.getparent()
                if parent is not None:
                    while el.getprevious() is not None:
                        del parent[0]
            elif S.cur is not None and (tag == T_STRING or tag == T_DATE) and el.getparent() is cur_el:
                S.event_attr(el.get("key"), el.get("value"))
            elif tag == T_STRING and el.get("key") == "SubProcessID" and el.getparent() is not None \
                    and el.getparent().tag == T_TRACE:
                meta["subprocess_id"] = el.get("value")
    meta["parse_mode"] = "strict"
    if meta["xml_error"]:
        parsed = sum(len(v[0]) for v in S.streams.values())
        if salvage and r.counts["raw_point_tags"] > parsed and err_line:
            meta["strict_parse_before_salvage"] = {"n_points_parsed": parsed, "n_events_closed": len(S.events),
                                                   "error_line": err_line}
            # start of the point element that contains the error position (line start + column)
            off = _line_offset(path, err_line) + max(int(err_col or 1) - 1, 0)
            with open(path, "rb") as fh:
                lo = max(0, off - (1 << 20))
                fh.seek(lo)
                buf = fh.read(off - lo + 1)
            k = buf.rfind(b'<list key="stream:point"')
            if k < 0:
                k = off - lo
            meta["strict_parse_before_salvage"]["error_column"] = err_col
            meta.update(_salvage(path, lo + k, S))
            meta["parse_mode"] = "salvage"
        elif S.cur is not None:
            S.events.append({**S.cur, "unterminated": True})
    meta["encodings"] = sorted(meta["encodings"])
    return S.streams, S.events, meta, r


# ============================================================================ per-stream analysis
def _to_ns(ts_list) -> np.ndarray:
    t = pd.to_datetime(pd.Series(ts_list, dtype=object), format="ISO8601", errors="coerce")
    out = t.to_numpy(dtype="datetime64[ns]").astype("int64")
    out[pd.isna(t).to_numpy()] = np.iinfo(np.int64).min
    return out


def _fmt(ns) -> str:
    return "" if ns == np.iinfo(np.int64).min else str(pd.Timestamp(int(ns)))


NAT_NS = np.iinfo(np.int64).min


def _hash_strings(values) -> np.ndarray:
    arr = np.array(["\x00<None>" if v is None else v for v in values], dtype=object)
    return pd.util.hash_array(arr, categorize=False).astype(np.uint64)


def analyze_stream(key, data, cfg, file_id, version):
    system, obs, proc, inter, stype = key
    ts_raw, val_raw, ev_list, pos = data
    n = len(ts_raw)
    stream_id = f"{system}|{obs}"
    sval = pd.Series(val_raw, dtype=object)
    stripped = sval.where(sval.isna(), sval.astype(str).str.strip())
    empty = (stripped.isna() | (stripped == "")).to_numpy(bool)
    nat_tok = (stripped == "NaT").fillna(False).to_numpy(bool)
    nonempty = ~empty
    is_vec = False
    if nonempty.any():
        st = stripped[nonempty].astype(str)
        is_vec = bool(st.str.startswith("[").mean() >= 0.99)
    if proc == "stream:binary":
        kind = "binary"
    elif is_vec:
        kind = "vector3"
    elif proc == "stream:continuous":
        kind = "continuous"
    elif proc == "stream:discrete":
        kind = "discrete"
    else:
        kind = "unspecified_procedure"
    # ---- values
    k_axes = 3 if kind == "vector3" else 1
    X = np.full((n, k_axes), np.nan)
    bad_type = np.zeros(n, bool)
    if kind == "vector3":
        parts = stripped.astype("string").str.strip("[]").str.split(",", expand=True)
        if parts.shape[1] >= 3:
            for a in range(3):
                X[:, a] = pd.to_numeric(parts[a], errors="coerce").to_numpy(float)
        ncomp = parts.notna().sum(axis=1).to_numpy() if parts.shape[1] else np.zeros(n)
        bad_type = nonempty & ~nat_tok & ((ncomp != 3) | ~np.isfinite(X).all(axis=1))
    elif kind in ("continuous", "unspecified_procedure", "discrete"):
        num = pd.to_numeric(stripped, errors="coerce").to_numpy(float)
        X[:, 0] = num
        if kind == "continuous":
            bad_type = nonempty & ~nat_tok & ~np.isfinite(num)
    elif kind == "binary":
        allowed = set(cfg.get("binary_allowed", ["0", "1", "true", "false"]))
        good = stripped.isin(allowed).to_numpy(bool)
        bad_type = nonempty & ~good
        X[:, 0] = np.where(stripped.isin(["1", "true", "True", "1.0"]), 1.0,
                           np.where(stripped.isin(["0", "false", "False", "0.0"]), 0.0, np.nan))
    numeric_kind = kind in ("continuous", "vector3")
    # discrete streams whose values are all numeric are treated as numeric for constancy only
    discrete_numeric = kind == "discrete" and nonempty.any() and np.isfinite(X[nonempty, 0]).all()

    # ---- time axis (sort by event, then time, then document order)
    tns = _to_ns(ts_raw)
    ev = np.asarray(ev_list, dtype=np.int64)
    valid_ts = tns != NAT_NS
    order = np.lexsort((np.asarray(pos), np.where(valid_ts, tns, np.iinfo(np.int64).max), ev))
    t_s, ev_s, X_s = tns[order], ev[order], X[order]
    empty_s, nat_s, bad_s, valid_s = empty[order], nat_tok[order], bad_type[order], valid_ts[order]
    raw_s = sval.to_numpy(object)[order]
    # out-of-order in document order, within an event
    same_ev_doc = np.r_[False, ev[1:] == ev[:-1]]
    ooo = int((same_ev_doc & valid_ts & np.r_[False, valid_ts[:-1]] & np.r_[False, tns[1:] < tns[:-1]]).sum())
    # duplicates (same timestamp within the stream)
    tser = pd.Series(np.where(valid_s, t_s, NAT_NS))
    dup = tser.duplicated(keep=False).to_numpy() & valid_s
    conflicting = np.zeros(n, bool)
    if dup.any():
        dd = pd.DataFrame({"t": t_s[dup], "v": pd.Series(raw_s[dup], dtype=object).astype(str)})
        nun = dd.groupby("t")["v"].nunique()
        bad_t = nun.index[nun > 1].to_numpy()
        conflicting[dup] = np.isin(t_s[dup], bad_t)
    identical_dup = dup & ~conflicting
    # boundaries: start, event change, invalid ts, duplicate
    boundary = np.zeros(n, bool)
    if n:
        boundary[0] = True
    boundary[1:] |= ev_s[1:] != ev_s[:-1]
    boundary |= ~valid_s | dup
    boundary[1:] |= dup[:-1] | ~valid_s[:-1]
    delta = np.full(n, np.nan)
    if n > 1:
        delta[1:] = (t_s[1:] - t_s[:-1]) / 1e9
    within = ~boundary & np.isfinite(delta)
    # per-event median positive step
    gap = np.zeros(n, bool)
    med_step_by_event = {}
    if within.any():
        dfe = pd.DataFrame({"ev": ev_s[within], "d": delta[within]})
        dfe = dfe[dfe["d"] > 0]
        g = dfe.groupby("ev")["d"].agg(["median", "size"])
        g = g[g["size"] >= int(cfg["time"].get("min_intervals_for_gap", 3))]
        med_step_by_event = g["median"].to_dict()
        thr = np.array([med_step_by_event.get(e, np.nan) for e in ev_s]) * float(cfg["time"]["gap_factor_of_event_median"])
        gap = within & np.isfinite(thr) & (delta > thr)
    # pauses at event boundaries (not gaps: hierarchical boundary)
    ev_change = np.zeros(n, bool)
    ev_change[1:] = (ev_s[1:] != ev_s[:-1]) & valid_s[1:] & valid_s[:-1]
    # value validity
    finite = np.isfinite(X_s).all(axis=1) if numeric_kind else ~(empty_s | nat_s | bad_s)
    invalid = ~valid_s | dup | empty_s | nat_s | bad_s | (~finite if numeric_kind else False)
    seg_boundary = boundary | gap
    # long exact constants (numeric kinds), within events
    const_rows = []
    const_mask = np.zeros(n, bool)
    if (numeric_kind or discrete_numeric) and n > 1:
        eqp = np.zeros(n, bool)
        eqp[1:] = (X_s[1:] == X_s[:-1]).all(axis=1) & ~seg_boundary[1:] & finite[1:] & finite[:-1]
        s_, e_ = C.runs(eqp, None)
        ccfg = cfg["constant_run"]
        for a, b in zip(s_, e_):
            a0 = a - 1  # run of equal-to-previous starts one point earlier
            npts = b - a0 + 1
            dur = (t_s[b] - t_s[a0]) / 1e9
            if npts >= int(ccfg["min_points"]) and dur >= float(ccfg["min_duration_s"]):
                const_mask[a0:b + 1] = True
                const_rows.append((a0, b, npts, dur))
    # provisional reference segments: valid points, split at boundaries and gaps
    elig = ~invalid
    s_, e_ = C.runs(elig, seg_boundary)
    lens = e_ - s_ + 1
    keep = lens >= int(cfg["segments"]["min_points"])
    base = {"file": file_id, "version": version, "stream_id": stream_id, "kind": kind}
    segs = [{**base, "event_index": int(ev_s[a]), "start_time": _fmt(t_s[a]), "end_time": _fmt(t_s[b]),
             "n_points": int(b - a + 1), "n_constant_review_inside": int(const_mask[a:b + 1].sum()),
             "qualification": "provisional_not_verified"} for a, b in zip(s_[keep], e_[keep])]
    # ---- flags (aggregated per rule x event; constants one row per run)
    flags = []

    def agg(mask, rule, category, action, evidence="deterministic_observation", detail=""):
        if not mask.any():
            return
        for e in np.unique(ev_s[mask]):
            m = mask & (ev_s == e)
            tt = t_s[m & valid_s]
            flags.append({**base, "event_index": int(e), "rule": rule, "category": category,
                          "evidence_level": evidence, "reference_action": action, "n_observations": int(m.sum()),
                          "start_time": _fmt(tt.min()) if tt.size else "", "end_time": _fmt(tt.max()) if tt.size else "",
                          "max_score": None, "details": detail})

    agg(~valid_s, "invalid_timestamp", "structural_issue", "exclude", detail="unparseable/missing stream:timestamp")
    agg(identical_dup, "duplicate_timestamp_identical_values", "structural_issue", "exclude")
    agg(conflicting, "duplicate_timestamp_conflicting_values", "structural_issue", "exclude")
    agg(empty_s, "missing_value_empty", "structural_issue", "exclude",
        detail="empty stream:value inside an existing point (missing measurement in this stream)")
    agg(nat_s, "NaT_value_token", "uncertain_requires_review", "exclude",
        detail="literal 'NaT' value; for identifier streams this can mean 'no tag present'")
    agg(bad_s, {"binary": "unexpected_binary_state", "vector3": "malformed_vector_value"}.get(kind, "invalid_data_type"),
        "structural_issue" if kind != "binary" else "suspected_measurement_defect", "exclude")
    if gap.any():
        idx = np.flatnonzero(gap)
        for e in np.unique(ev_s[idx]):
            ii = idx[ev_s[idx] == e]
            flags.append({**base, "event_index": int(e), "rule": "recording_gap", "category": "structural_issue",
                          "evidence_level": "deterministic_observation", "reference_action": "boundary",
                          "n_observations": int(2 * len(ii)), "start_time": _fmt(t_s[ii[0] - 1]),
                          "end_time": _fmt(t_s[ii[-1]]), "max_score": float(np.nanmax(delta[ii])),
                          "details": f"{len(ii)} intervals > {cfg['time']['gap_factor_of_event_median']}x within-event "
                                     f"median step ({med_step_by_event.get(int(e), float('nan')):.4g}s); max gap in max_score (s)"})
    for a, b, npts, dur in const_rows:
        flags.append({**base, "event_index": int(ev_s[a]), "rule": "long_exact_constant",
                      "category": cfg["constant_run"]["category"], "evidence_level": "deterministic_observation",
                      "reference_action": cfg["constant_run"]["action"], "n_observations": int(npts),
                      "start_time": _fmt(t_s[a]), "end_time": _fmt(t_s[b]), "max_score": float(dur),
                      "details": f"exact repeat of one value for {npts} points / {dur:.1f}s (machine idle phases can be legitimate)"})
    summary = {**base, "system": system, "observation": obs, "procedure_type": proc, "interaction_type": inter,
               "system_type": stype, "missing_observation_attribute": obs == NO_OBS,
               "n_points": n, "n_events_with_points": int(len(np.unique(ev))),
               "n_invalid_timestamp": int((~valid_ts).sum()), "n_duplicate_identical": int(identical_dup.sum()),
               "n_duplicate_conflicting": int(conflicting.sum()), "n_out_of_order": ooo,
               "n_empty_value": int(empty.sum()), "n_NaT_token": int(nat_tok.sum()), "n_bad_type": int(bad_type.sum()),
               "n_gaps": int(gap.sum()), "max_gap_s": float(np.nanmax(delta[gap])) if gap.any() else 0.0,
               "n_event_boundaries": int(ev_change.sum()), "n_constant_runs": len(const_rows),
               "n_constant_points": int(const_mask.sum()), "n_invalid_total": int(invalid.sum()),
               "n_eligible": int(elig.sum()), "n_retained_in_segments": int(lens[keep].sum()),
               "n_short_excluded": int(lens[~keep].sum()), "n_segments": int(keep.sum()),
               "first_time": _fmt(t_s[valid_s].min()) if valid_s.any() else "",
               "last_time": _fmt(t_s[valid_s].max()) if valid_s.any() else "",
               "median_step_s": float(np.nanmedian(delta[within & (delta > 0)])) if (within & (delta > 0)).any() else None,
               "n_distinct_values": int(stripped.nunique())}
    cache = None
    if numeric_kind:
        cache = {"t": t_s, "x": X_s, "ev": ev_s.astype(np.int32), "ok": (~invalid)}
    keys = (_hash_strings(ts_raw) * np.uint64(1000003)) ^ _hash_strings(val_raw) ^ \
        np.uint64(int(hashlib.md5(stream_id.encode()).hexdigest()[:15], 16))
    return summary, flags, segs, cache, keys, tns


def _atomic_write(df: pd.DataFrame, path: Path):
    tmp = path.with_suffix(path.suffix + ".tmp")
    df.to_parquet(tmp, index=False)
    os.replace(tmp, path)


def process_file(args):
    """Pass-1 worker. Returns the file summary dict (also written as JSON checkpoint)."""
    path, version, out_root, cfg, code_hash, force = args
    path = Path(path)
    fid = path.stem
    od = Path(out_root) / "_files" / version
    cd = Path(out_root) / "_cache" / version
    od.mkdir(parents=True, exist_ok=True)
    cd.mkdir(parents=True, exist_ok=True)
    chk = od / f"{fid}.summary.json"
    st = path.stat()
    if chk.exists() and not force:
        old = json.loads(chk.read_text())
        if (old.get("status") in DONE and old.get("bytes") == st.st_size and old.get("mtime_ns") == st.st_mtime_ns
                and old.get("code_sha256") == code_hash and old.get("config_sha256") == cfg["_sha"]):
            old["_skipped"] = True
            return old
    t0 = time.time()
    try:
        streams, events, meta, reader = parse_subprocess(str(path))
        parse_mode = meta.get("parse_mode", "strict")
        strict = meta.get("strict_parse_before_salvage")
        rows, flags, segs, cache_parts, key_parts, ts_parts = [], [], [], {}, [], []
        for i, (key, data) in enumerate(sorted(streams.items(), key=lambda kv: tuple(map(str, kv[0])))):
            s, f, g, c, k, tn = analyze_stream(key, data, cfg, fid, version)
            s["observation_specification"] = meta["specs"].get(key)
            rows.append(s)
            flags += f
            segs += g
            key_parts.append(k)
            ts_parts.append(tn)
            if c is not None:
                cache_parts[s["stream_id"]] = c
        ev_df = pd.DataFrame(events)
        n_points = int(sum(r["n_points"] for r in rows))
        ev_start = pd.to_datetime(ev_df["start"], format="ISO8601", errors="coerce") if len(ev_df) else pd.Series(dtype="datetime64[ns]")
        ev_end = pd.to_datetime(ev_df["end"], format="ISO8601", errors="coerce") if len(ev_df) else pd.Series(dtype="datetime64[ns]")
        summary = {
            "file": fid, "version": version, "path": str(path), "bytes": st.st_size, "mtime_ns": st.st_mtime_ns,
            "sha256": reader.sha.hexdigest(), "bytes_read": reader.nbytes, **reader.counts,
            "subprocess_id_attr": meta["subprocess_id"], "encodings": meta["encodings"],
            "n_events": len(events), "n_events_without_points": int((ev_df["n_points"] == 0).sum()) if len(ev_df) else 0,
            "n_events_invalid_start": int(ev_start.isna().sum()), "n_events_end_before_start": int((ev_end < ev_start).sum()),
            "n_points_parsed": n_points, "n_points_outside_events": meta["n_points_outside_events"],
            "n_points_missing_timestamp_element": meta["n_points_missing_timestamp_element"],
            "n_points_missing_value_element": meta["n_points_missing_value_element"],
            "n_points_missing_observation_attr": int(sum(r["n_points"] for r in rows if r["missing_observation_attribute"])),
            "n_streams": len(rows), "n_flags": len(flags), "n_segments": len(segs),
            "activities": sorted({str(e["activity"]) for e in events})[:20],
            "resources": sorted({str(e["resource"]) for e in events}),
            "first_event_start": str(ev_start.min()) if len(ev_df) else "", "last_event_end": str(ev_end.max()) if len(ev_df) else "",
            "xml_error": meta.get("xml_error"), "n_unterminated_events": int(sum(bool(e.get("unterminated")) for e in events)),
            "code_sha256": code_hash, "config_sha256": cfg["_sha"], "seconds": None,
            "parse_mode": parse_mode, "strict_parse_before_salvage": strict,
            "n_unparseable_point_fragments": meta.get("n_unparseable_point_fragments", 0),
            "unparseable_examples": meta.get("unparseable_examples"), "salvage_start_byte": meta.get("salvage_start_byte"),
            "status": ("complete" if not meta.get("xml_error") else
                       "complete_salvaged" if parse_mode == "salvage" else "complete_xml_error")}
        summary["point_census_match"] = summary["raw_point_tags"] == n_points
        summary["point_census_match_incl_unparseable"] = (summary["raw_point_tags"] ==
                                                          n_points + summary["n_unparseable_point_fragments"])
        summary["event_census_match"] = summary["raw_event_open_tags"] == len(events)
        if meta.get("xml_error"):
            flags.append({"file": fid, "version": version, "stream_id": "__file__", "kind": "file", "event_index": -1,
                          "rule": "xml_not_well_formed", "category": "structural_issue",
                          "evidence_level": "deterministic_observation", "reference_action": "boundary",
                          "n_observations": 0, "start_time": "", "end_time": "", "max_score": None,
                          "details": (f"{meta['xml_error']}; strict parse stopped after {strict['n_points_parsed']} "
                                      f"points; resynchronising per-point salvage from byte "
                                      f"{meta.get('salvage_start_byte')}: "
                                      f"{meta.get('n_unparseable_point_fragments', 0)} unparseable point fragment(s) "
                                      f"counted, all other points parsed and screened")
                          if parse_mode == "salvage" else
                          (f"{meta['xml_error']}; all elements before the error were parsed and screened; "
                           f"raw census vs parsed shows any unparsed points")})
        _atomic_write(pd.DataFrame(rows), od / f"{fid}.streams.parquet")
        _atomic_write(pd.DataFrame(flags, columns=FLAG_COLS), od / f"{fid}.flags.parquet")
        summary["n_flags"] = len(flags)
        _atomic_write(pd.DataFrame(segs, columns=SEG_COLS), od / f"{fid}.segments.parquet")
        if len(ev_df):
            _atomic_write(ev_df.assign(file=fid, version=version), od / f"{fid}.events.parquet")
        arrays = {"keys": np.concatenate(key_parts) if key_parts else np.zeros(0, np.uint64),
                  "key_t": np.concatenate(ts_parts) if ts_parts else np.zeros(0, np.int64)}
        meta_streams = []
        for j, (sid, c) in enumerate(cache_parts.items()):
            arrays[f"t{j}"], arrays[f"x{j}"], arrays[f"e{j}"], arrays[f"ok{j}"] = c["t"], c["x"], c["ev"], c["ok"]
            meta_streams.append(sid)
        tmpc = cd / f"{fid}.tmp.npz"
        np.savez(tmpc, **arrays, streams=np.array(meta_streams, dtype=object))
        os.replace(tmpc, cd / f"{fid}.npz")
        summary["seconds"] = round(time.time() - t0, 2)
        chk.write_text(json.dumps(summary, indent=1, default=str))
        return summary
    except Exception as exc:  # recorded, never hidden
        fail = {"file": fid, "version": version, "path": str(path), "bytes": st.st_size, "status": "failed",
                "error": f"{type(exc).__name__}: {exc}", "traceback": traceback.format_exc()}
        chk.write_text(json.dumps(fail, indent=1))
        return fail


DONE = ("complete", "complete_xml_error", "complete_salvaged")
FLAG_COLS = ["file", "version", "stream_id", "kind", "event_index", "rule", "category", "evidence_level",
             "reference_action", "n_observations", "start_time", "end_time", "max_score", "details"]
SEG_COLS = ["file", "version", "stream_id", "kind", "event_index", "start_time", "end_time", "n_points",
            "n_constant_review_inside", "qualification"]


# ============================================================================ pass 2: statistics
def _type_key(stream_id: str, axis: int, k: int) -> str:
    return stream_id if k == 1 else f"{stream_id}#{'xyz'[axis]}"


def fit_profiles(out_root: Path, cfg: dict, files: list[str]) -> dict:
    """Frozen per stream-type profile from the CLEANED collection only (deterministic every-k-th subsample)."""
    totals: dict[str, int] = {}
    streams_tbl = pd.concat([pd.read_parquet(out_root / "_files" / "cleaned" / f"{f}.streams.parquet",
                                             columns=["stream_id", "kind", "n_points"]) for f in files], ignore_index=True)
    for (sid, kind), n in streams_tbl.groupby(["stream_id", "kind"])["n_points"].sum().items():
        if kind in ("continuous", "vector3"):
            totals[sid] = int(n)
    cap = int(cfg["statistical"].get("calibration_sample_per_type", 2_000_000))
    step = {sid: max(1, int(np.ceil(n / cap))) for sid, n in totals.items()}
    vals: dict[str, list] = {}
    diffs: dict[str, list] = {}
    for f in files:
        z = np.load(out_root / "_cache" / "cleaned" / f"{f}.npz", allow_pickle=True)
        for j, sid in enumerate(z["streams"]):
            x, e, ok = z[f"x{j}"], z[f"e{j}"], z[f"ok{j}"]
            k = x.shape[1]
            same = np.r_[False, e[1:] == e[:-1]] & ok & np.r_[False, ok[:-1]]
            for a in range(k):
                tk = _type_key(sid, a, k)
                v = x[ok, a][:: step.get(sid, 1)]
                d = np.diff(x[:, a])[same[1:]][:: step.get(sid, 1)]
                vals.setdefault(tk, []).append(v)
                diffs.setdefault(tk, []).append(d)
    prof = {}
    for tk in vals:
        v = np.concatenate(vals[tk])
        d = np.concatenate(diffs[tk]) if diffs[tk] else np.zeros(0)
        if v.size < 20:
            continue
        med = float(np.median(v))
        mad = float(np.median(np.abs(v - med))) * C.MAD_TO_SIGMA
        dmad = float(np.median(np.abs(d - np.median(d)))) * C.MAD_TO_SIGMA if d.size else 0.0
        prof[tk] = {"n_sample": int(v.size), "center": med, "robust_sigma": mad, "diff_robust_sigma": dmad,
                    "diff_std": float(np.std(d)) if d.size else 0.0}
    return prof


def stats_file(args):
    fid, version, out_root, prof, cfg, code_hash, force = args
    od = Path(out_root) / "_files" / version
    outp = od / f"{fid}.stats.parquet"
    if outp.exists() and not force:
        return {"file": fid, "version": version, "status": "skipped"}
    z = np.load(Path(out_root) / "_cache" / version / f"{fid}.npz", allow_pickle=True)
    rows = []
    g = cfg["statistical"]["global_outlier"]
    sp = cfg["statistical"]["isolated_spike"]
    for j, sid in enumerate(z["streams"]):
        t, x, e, ok = z[f"t{j}"], z[f"x{j}"], z[f"e{j}"], z[f"ok{j}"]
        k = x.shape[1]
        boundary = np.r_[True, e[1:] != e[:-1]] | ~ok
        for a in range(k):
            tk = _type_key(sid, a, k)
            p = prof.get(tk)
            if not p:
                continue
            xa = np.where(ok, x[:, a], np.nan)
            out = []
            if p["robust_sigma"] > 0:
                sc = np.abs(xa - p["center"]) / p["robust_sigma"]
                out.append(("global_outlier", np.isfinite(sc) & (sc > g["k"]), sc))
            ds = max(p["diff_robust_sigma"], p["diff_std"]) if sp.get("diff_scale") == "max" else p["diff_robust_sigma"]
            if ds > 0:
                m, sc = C.isolated_spikes(xa, boundary, np.array(ds), sp["k"], sp.get("return_ratio", 0.5))
                out.append(("isolated_spike", m, sc))
            for rule, m, sc in out:
                if not m.any():
                    continue
                for ev in np.unique(e[m]):
                    mm = m & (e == ev)
                    rows.append({"file": fid, "version": version, "stream_id": tk, "kind": "continuous" if k == 1 else "vector3",
                                 "event_index": int(ev), "rule": rule, "category": "statistical_candidate",
                                 "evidence_level": "statistical_suspicion", "reference_action": "review",
                                 "n_observations": int(mm.sum()), "start_time": _fmt(t[mm].min()), "end_time": _fmt(t[mm].max()),
                                 "max_score": float(np.nanmax(sc[mm])), "details": f"frozen cleaned-collection profile; k={g['k'] if rule == 'global_outlier' else sp['k']}"})
    _atomic_write(pd.DataFrame(rows, columns=FLAG_COLS), outp)
    return {"file": fid, "version": version, "status": "complete", "n": len(rows)}


# ============================================================================ pass 3: main process + pairing
def parse_main(path: Path) -> tuple[pd.DataFrame, dict]:
    rows = []
    trace = None
    n_traces = 0
    with open(path, "rb") as fh:
        r = HashingReader(fh)
        for action, el in etree.iterparse(r, events=("start", "end"), huge_tree=True):
            tag = etree.QName(el).localname
            if action == "start":
                if tag == "trace":
                    trace = {"trace": None}
                    n_traces += 1
                continue
            if tag == "event":
                d = {"trace": trace["trace"] if trace else None}
                for ch in el:
                    k = ch.get("key")
                    if k is not None and ch.get("value") is not None:
                        d[k] = ch.get("value")
                rows.append(d)
                el.clear()
            elif tag == "string" and el.get("key") == "concept:name" and el.getparent() is not None \
                    and etree.QName(el.getparent()).localname == "trace" and trace is not None:
                trace["trace"] = el.get("value")
            elif tag == "trace":
                el.clear()
    meta = {"sha256": r.sha.hexdigest(), "bytes": r.nbytes, "n_traces": n_traces, **r.counts}
    return pd.DataFrame(rows), meta


def collection_files(root: Path, cfg: dict, version: str) -> list[Path]:
    d = root / cfg["collections"][version]["dir"]
    return sorted(p for p in d.iterdir() if p.suffix == ".xes" and p.name != cfg["main_process_file"])


def run(data_root: Path, out_root: Path, cfg_path: Path, workers: int | None = None, force: bool = False,
        passes=("1", "2", "3"), limit: int | None = None, log=print) -> dict:
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    cfg["_sha"] = hashlib.sha256(cfg_path.read_bytes()).hexdigest()
    out_root.mkdir(parents=True, exist_ok=True)
    code_hash = code_sha256()
    workers = workers or int(cfg.get("execution", {}).get("workers", 4))
    files = {v: collection_files(data_root, cfg, v) for v in ("cleaned", "issues")}
    if limit:
        files = {v: f[:limit] for v, f in files.items()}
    status = {}
    ctx = get_context("spawn")
    if "1" in passes:
        jobs = [(str(p), v, str(out_root), cfg, code_hash, force) for v in files for p in files[v]]
        jobs.sort(key=lambda j: -Path(j[0]).stat().st_size)  # largest first: better load balance
        log(f"[sf-full] pass 1: {len(jobs)} subprocess files, {workers} workers")
        t0, done, skipped, failed, nbytes = time.time(), 0, 0, 0, 0
        with ctx.Pool(workers, maxtasksperchild=50) as pool:
            for res in pool.imap_unordered(process_file, jobs, chunksize=1):
                done += 1
                skipped += bool(res.get("_skipped"))
                failed += res.get("status") == "failed"
                nbytes += res.get("bytes", 0)
                if done % 250 == 0 or done == len(jobs):
                    log(f"[sf-full] pass 1: {done}/{len(jobs)} files ({skipped} up to date, {failed} failed), "
                        f"{nbytes / 1e9:.1f} GB, {time.time() - t0:.0f}s")
        status["pass1"] = {"files": len(jobs), "failed": failed, "skipped_up_to_date": skipped}
    summaries = _load_summaries(out_root, files)
    ok = {v: [s["file"] for s in summaries if s["version"] == v and s.get("status") in DONE] for v in files}
    if "2" in passes:
        prof_path = out_root / "_calibration" / "frozen_profile.json"
        prof_path.parent.mkdir(exist_ok=True)
        prov = {"partition": "entire cleaned collection (reference_candidate)", "n_files": len(ok["cleaned"]),
                "code_sha256": code_hash, "config_sha256": cfg["_sha"],
                "cleaned_sha256": hashlib.sha256("".join(sorted(s["sha256"] for s in summaries
                                                                if s["version"] == "cleaned" and s.get("status") in DONE)).encode()).hexdigest()}
        reuse = prof_path.exists() and not force and json.loads(prof_path.read_text()).get("provenance") == prov
        if reuse:
            prof = json.loads(prof_path.read_text())["profiles"]
        else:
            log("[sf-full] pass 2: fitting frozen profile on the cleaned collection")
            prof = fit_profiles(out_root, cfg, ok["cleaned"])
            prof_path.write_text(json.dumps({"provenance": prov, "profiles": prof}, indent=1))
            force_stats = True
        force_stats = force or not reuse
        sj = [(f, v, str(out_root), prof, cfg, code_hash, force_stats) for v in ok for f in ok[v]]
        with ctx.Pool(workers) as pool:
            res = list(pool.imap_unordered(stats_file, sj, chunksize=4))
        status["pass2"] = {"files": len(res), "profiles": len(prof)}
        log(f"[sf-full] pass 2: statistics for {len(res)} files ({len(prof)} stream-type profiles)")
    if "3" in passes:
        status["pass3"] = aggregate(data_root, out_root, cfg, files, summaries, log)
    (out_root / "run_status.json").write_text(json.dumps({"status": status, "code_sha256": code_hash,
                                                         "config_sha256": cfg["_sha"],
                                                         "run_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
                                                        indent=2, default=str))
    return status


def _load_summaries(out_root: Path, files: dict) -> list[dict]:
    out = []
    for v, fl in files.items():
        for p in fl:
            chk = out_root / "_files" / v / f"{p.stem}.summary.json"
            out.append(json.loads(chk.read_text()) if chk.exists() else
                       {"file": p.stem, "version": v, "path": str(p), "bytes": p.stat().st_size, "status": "not_processed"})
    return out


def _concat(paths, columns=None) -> pd.DataFrame:
    parts = [pd.read_parquet(p, columns=columns) for p in paths if p.exists()]
    parts = [p for p in parts if len(p)]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=columns)


def aggregate(data_root: Path, out_root: Path, cfg: dict, files: dict, summaries: list[dict], log) -> dict:
    inv = pd.DataFrame(summaries)
    inv.drop(columns=[c for c in ("traceback", "activities", "_skipped") if c in inv], errors="ignore").to_csv(
        out_root / "file_inventory.csv", index=False)
    comp = inv[inv["status"].isin(DONE)]
    fdir = lambda v: out_root / "_files" / v  # noqa: E731
    streams = _concat([fdir(r.version) / f"{r.file}.streams.parquet" for r in comp.itertuples()])
    streams.to_parquet(out_root / "stream_summary.parquet", index=False)
    flags = _concat([fdir(r.version) / f"{r.file}.flags.parquet" for r in comp.itertuples()] +
                    [fdir(r.version) / f"{r.file}.stats.parquet" for r in comp.itertuples()])
    flags.to_parquet(out_root / "candidate_flags.parquet", index=False)
    segs = _concat([fdir(r.version) / f"{r.file}.segments.parquet" for r in comp.itertuples()])
    segs.to_parquet(out_root / "candidate_reference_segments.parquet", index=False)
    events = _concat([fdir(r.version) / f"{r.file}.events.parquet" for r in comp.itertuples()])
    events.to_parquet(out_root / "subprocess_events.parquet", index=False)
    # ---- per stream type summary
    if len(streams):
        num = [c for c in streams.columns if c.startswith("n_") and c != "n_distinct_values"]
        st_type = streams.groupby(["version", "stream_id", "kind", "procedure_type"], dropna=False)[num].sum().reset_index()
        st_type["n_files"] = streams.groupby(["version", "stream_id", "kind", "procedure_type"], dropna=False).size().values
        st_type.to_csv(out_root / "stream_type_summary.csv", index=False)
    # ---- main process
    main = {}
    refs = {}
    for v in ("cleaned", "issues"):
        mp = data_root / cfg["collections"][v]["dir"] / cfg["main_process_file"]
        mdf, meta = parse_main(mp)
        mdf.to_parquet(out_root / f"main_process_events_{v}.parquet", index=False)
        sub_ids = mdf["SubProcessID"].dropna() if "SubProcessID" in mdf else pd.Series(dtype=object)
        on_disk = {p.stem for p in files[v]}
        referenced = set(sub_ids)
        ts = pd.to_datetime(mdf.get("time:timestamp"), format="ISO8601", errors="coerce")
        te = pd.to_datetime(mdf.get("operation_end_time"), format="ISO8601", errors="coerce")
        main[v] = {**meta, "n_events": len(mdf), "n_events_parsed_vs_raw_match": len(mdf) == meta["raw_event_open_tags"],
                   "lifecycle_transition_counts": mdf.get("lifecycle:transition", pd.Series(dtype=str)).value_counts().to_dict(),
                   "lifecycle_state_counts": mdf.get("lifecycle:state", pd.Series(dtype=str)).value_counts().to_dict(),
                   "n_subprocess_references": int(sub_ids.size), "n_unique_subprocess_references": len(referenced),
                   "n_duplicate_subprocess_references": int(sub_ids.size - len(referenced)),
                   "n_referenced_files_missing_on_disk": len(referenced - on_disk),
                   "referenced_missing_examples": sorted(referenced - on_disk)[:10],
                   "n_files_on_disk_not_referenced": len(on_disk - referenced),
                   "unreferenced_examples": sorted(on_disk - referenced)[:10],
                   "n_invalid_event_timestamps": int(ts.isna().sum()) if ts is not None else None,
                   "n_end_before_start": int((te < ts).sum()) if ts is not None else None,
                   "n_cases": int(mdf["case"].nunique()) if "case" in mdf else None}
        refs[v] = mdf
    (out_root / "main_process_summary.json").write_text(json.dumps(main, indent=1, default=str))
    # ---- cross-version pairing: structural key from the main process, verified by point content
    pairs = pair_versions(out_root, refs, files, comp)
    pairs.to_csv(out_root / "version_pairing.csv", index=False)
    # ---- coverage reconciliation
    rec = []
    for v in ("cleaned", "issues"):
        iv = inv[inv["version"] == v]
        cv = comp[comp["version"] == v]
        sv = streams[streams["version"] == v] if len(streams) else streams
        rec.append({
            "version": v, "files_expected_zip_listing": None, "files_on_disk": len(files[v]) + 1,
            "subprocess_files_processed": int(len(cv)), "subprocess_files_failed": int((iv["status"] == "failed").sum()),
            "subprocess_files_with_xml_error": int(iv["status"].isin(["complete_xml_error", "complete_salvaged"]).sum()),
            "subprocess_files_salvaged_parse": int((iv["status"] == "complete_salvaged").sum()),
            "points_unparseable_fragments": int(cv["n_unparseable_point_fragments"].sum())
            if "n_unparseable_point_fragments" in cv else 0,
            "subprocess_files_not_processed": int((iv["status"] == "not_processed").sum()),
            "bytes_on_disk": int(iv["bytes"].sum()), "bytes_hashed": int(cv["bytes_read"].sum()),
            "raw_point_tags": int(cv["raw_point_tags"].sum()), "points_parsed": int(cv["n_points_parsed"].sum()),
            "points_in_stream_summaries": int(sv["n_points"].sum()) if len(sv) else 0,
            "points_missing_observation_attr": int(cv["n_points_missing_observation_attr"].sum()),
            "points_missing_timestamp_element": int(cv["n_points_missing_timestamp_element"].sum()),
            "points_missing_value_element": int(cv["n_points_missing_value_element"].sum()),
            "points_invalid_timestamp": int(sv["n_invalid_timestamp"].sum()) if len(sv) else 0,
            "points_empty_value": int(sv["n_empty_value"].sum()) if len(sv) else 0,
            "points_eligible": int(sv["n_eligible"].sum()) if len(sv) else 0,
            "raw_event_tags": int(cv["raw_event_open_tags"].sum()), "events_parsed": int(cv["n_events"].sum()),
            "events_without_points": int(cv["n_events_without_points"].sum()),
            "files_point_census_mismatch": int((~cv["point_census_match"].astype(bool)).sum()),
            "files_event_census_mismatch": int((~cv["event_census_match"].astype(bool)).sum()),
            "main_process_traces": main[v]["n_traces"], "main_process_events": main[v]["n_events"]})
    recdf = pd.DataFrame(rec)
    recdf.to_csv(out_root / "coverage_reconciliation.csv", index=False)
    log(f"[sf-full] pass 3: aggregated {len(comp)} files; pairs {len(pairs)}")
    return {"files_complete": int(len(comp)), "pairs": int(len(pairs))}


def _main_index(mdf: pd.DataFrame) -> pd.DataFrame:
    """SubProcessID -> (case, activity, resource, k-th occurrence of that activity/resource in the case)."""
    d = mdf.dropna(subset=["SubProcessID"]).copy()
    for c in ("case", "concept:name", "org:resource", "time:timestamp"):
        if c not in d:
            d[c] = None
    d = d.sort_values(["case", "time:timestamp"], kind="stable")
    d["occ"] = d.groupby(["case", "concept:name", "org:resource"]).cumcount()
    d["skey"] = d[["case", "concept:name", "org:resource", "occ"]].astype(str).agg("|".join, axis=1)
    return d.set_index("SubProcessID")[["case", "concept:name", "org:resource", "occ", "skey"]]


def pair_versions(out_root: Path, refs: dict, files: dict, comp: pd.DataFrame,
                  sample_mod: int = 32, small_file_points: int = 3200, min_overlap: float = 0.5,
                  max_second_ratio: float = 0.2) -> pd.DataFrame:
    """Pair cleaned/issues subprocess files.

    Primary rule (content): files share sensor points (identical stream, raw timestamp string and raw value).
    A deterministic hash sample (key mod 32 == 0; all keys for files < 3,200 points) builds an inverted index.
    An issues file is matched to a cleaned file when they are each other's best candidate, the shared sample
    covers >= 50% of the issues sample, and the runner-up has < 20% of the best count. Exact point counts are
    then computed on the full key sets. Fallback (structural, NOT content-verified): for files left unmatched,
    the main-process key (case, activity, resource, k-th occurrence) when it is unique in both versions.
    Everything else is reported as unmatched or ambiguous. UUIDs are never used for matching.
    """
    have = {v: comp.loc[comp["version"] == v, "file"].tolist() for v in ("cleaned", "issues")}
    samp = {}
    sizes = {}
    for v in have:
        parts = []
        for f in have[v]:
            k = np.load(out_root / "_cache" / v / f"{f}.npz", allow_pickle=True)["keys"]
            sizes[(v, f)] = int(k.size)
            ks = k if k.size < small_file_points else k[(k % np.uint64(sample_mod)) == 0]
            ks = np.unique(ks)
            parts.append(pd.DataFrame({"key": ks, f"file_{v}": f}))
        samp[v] = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["key", f"file_{v}"])
    j = samp["cleaned"].merge(samp["issues"], on="key")
    cnt = j.groupby(["file_cleaned", "file_issues"]).size().rename("shared_sample").reset_index()
    n_iss = samp["issues"].groupby("file_issues").size()
    best_i = cnt.sort_values("shared_sample", ascending=False).groupby("file_issues").head(2)
    best_c = cnt.sort_values("shared_sample", ascending=False).groupby("file_cleaned").head(1)
    rows, used_c, used_i = [], set(), set()
    for fi, grp in best_i.groupby("file_issues"):
        grp = grp.sort_values("shared_sample", ascending=False)
        top = grp.iloc[0]
        second = int(grp.iloc[1]["shared_sample"]) if len(grp) > 1 else 0
        mutual = best_c.set_index("file_cleaned").loc[top["file_cleaned"], "file_issues"] == fi
        cover = top["shared_sample"] / n_iss.get(fi, np.nan)
        ok = bool(mutual and cover >= min_overlap and second < max_second_ratio * top["shared_sample"])
        rows.append({"cleaned_file": top["file_cleaned"] if ok else None, "issues_file": fi,
                     "candidate_cleaned_file": top["file_cleaned"], "shared_sample": int(top["shared_sample"]),
                     "issues_sample": int(n_iss.get(fi, 0)), "second_best_shared_sample": second,
                     "mutual_best": bool(mutual), "sample_coverage_of_issues": float(cover),
                     "match_basis": "content" if ok else "ambiguous_content"})
        if ok:
            used_c.add(top["file_cleaned"])
            used_i.add(fi)
    out = pd.DataFrame(rows, columns=["cleaned_file", "issues_file", "candidate_cleaned_file", "shared_sample",
                                      "issues_sample", "second_best_shared_sample", "mutual_best",
                                      "sample_coverage_of_issues", "match_basis"])
    for c in ("cleaned_points", "issues_points", "shared_points", "cleaned_only_points", "issues_only_points",
              "cleaned_only_before_first_issues_point"):
        out[c] = np.nan
    # exact counts for content matches
    for idx, r in out[out["match_basis"] == "content"].iterrows():
        kc = np.load(out_root / "_cache" / "cleaned" / f"{r.cleaned_file}.npz", allow_pickle=True)
        ki = np.load(out_root / "_cache" / "issues" / f"{r.issues_file}.npz", allow_pickle=True)
        kck, kik = kc["keys"], ki["keys"]
        in_c = np.isin(kik, kck)
        in_i = np.isin(kck, kik)
        tco = kc["key_t"][~in_i]
        tco = tco[tco != NAT_NS]
        tfirst_i = ki["key_t"][ki["key_t"] != NAT_NS].min() if (ki["key_t"] != NAT_NS).any() else NAT_NS
        out.loc[idx, ["cleaned_points", "issues_points", "shared_points", "cleaned_only_points", "issues_only_points"]] = [
            kck.size, kik.size, int(in_c.sum()), int((~in_i).sum()), int((~in_c).sum())]
        out.loc[idx, "cleaned_only_before_first_issues_point"] = int((tco < tfirst_i).sum()) if tco.size else 0
    # structural fallback for the rest
    mi = {v: _main_index(refs[v]) for v in refs}
    left_c = [f for f in mi["cleaned"].index if f not in used_c]
    left_i = [f for f in mi["issues"].index if f not in used_i]
    sc = mi["cleaned"].loc[[f for f in left_c if f in mi["cleaned"].index], "skey"]
    si = mi["issues"].loc[[f for f in left_i if f in mi["issues"].index], "skey"]
    sc_u = sc[~sc.duplicated(keep=False)]
    si_u = si[~si.duplicated(keep=False)]
    fb = pd.DataFrame({"cleaned_file": sc_u.index, "skey": sc_u.values}).merge(
        pd.DataFrame({"issues_file": si_u.index, "skey": si_u.values}), on="skey")
    fb_rows = []
    for r in fb.itertuples():
        fb_rows.append({"cleaned_file": r.cleaned_file, "issues_file": r.issues_file, "match_basis": "structural_fallback",
                        "cleaned_points": sizes.get(("cleaned", r.cleaned_file)), "issues_points": sizes.get(("issues", r.issues_file))})
        used_c.add(r.cleaned_file)
        used_i.add(r.issues_file)
    out = out[~((out["match_basis"] == "ambiguous_content") & out["issues_file"].isin(used_i))]
    out = pd.concat([out, pd.DataFrame(fb_rows)], ignore_index=True)
    un_c = [f for f in mi["cleaned"].index if f not in used_c]
    un_i = [f for f in mi["issues"].index if f not in used_i and f not in set(out["issues_file"])]
    out = pd.concat([out, pd.DataFrame({"cleaned_file": un_c, "match_basis": "unmatched_cleaned"}),
                     pd.DataFrame({"issues_file": un_i, "match_basis": "unmatched_issues"})], ignore_index=True)
    # structural agreement of content matches (validation of the rule)
    def skey(v, f):
        return mi[v]["skey"].get(f) if isinstance(f, str) and f in mi[v].index else None
    out["main_key_cleaned"] = [skey("cleaned", f) for f in out["cleaned_file"]]
    out["main_key_issues"] = [skey("issues", f) for f in out["issues_file"]]
    ca = lambda k: k.rsplit("|", 1)[0]  # noqa: E731  (case|activity|resource)
    out["same_case_activity_resource"] = [None if not (isinstance(a, str) and isinstance(b, str)) else ca(a) == ca(b)
                                          for a, b in zip(out["main_key_cleaned"], out["main_key_issues"])]
    return out
