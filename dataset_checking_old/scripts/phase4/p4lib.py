"""Phase 4 helpers: read-only access to screening outputs and source data, window evidence and plots.

Kept outside the ``fyp_checker`` package on purpose: the screening code hash (and therefore the provenance of
every historical screening output) must not change. Everything here only reads.
"""
from __future__ import annotations

import glob
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
SCREEN = ROOT / "results" / "screening"
P4 = ROOT / "results" / "phase4"
CONFIGS = ROOT / "configs" / "screening"
CONTEXTS = ROOT / "configs" / "contexts"
from fyp_checker.pipeline import DATA_ROOT as DATA  # noqa: E402


def read_csv_safe(path, **kw) -> pd.DataFrame:
    try:
        return pd.read_csv(path, **kw)
    except (pd.errors.EmptyDataError, FileNotFoundError):
        return pd.DataFrame()


def queue_files() -> list[Path]:
    return sorted(Path(p) for p in glob.glob(str(SCREEN / "*" / "*" / "contextual_review_queue.csv")))


def load_queues() -> pd.DataFrame:
    parts = []
    for f in queue_files():
        q = read_csv_safe(f)
        if len(q):
            q["_queue_file"] = str(f.relative_to(ROOT)).replace("\\", "/")
            parts.append(q)
    return pd.concat(parts, ignore_index=True)


def job_dir(dataset: str, job: str) -> Path:
    return SCREEN / dataset / job


def job_flags(dataset: str, job: str) -> pd.DataFrame:
    return read_csv_safe(job_dir(dataset, job) / "candidate_flags.csv", low_memory=False)


def job_spec(dataset: str, job: str) -> dict:
    cfg = yaml.safe_load((CONFIGS / f"{dataset}.yaml").read_text(encoding="utf-8"))
    for s in cfg["inputs"]:
        if s["job"] == job:
            return s
    raise KeyError(job)


@lru_cache(maxsize=1)
def catalog():
    from fyp_checker.context import load_catalog
    return load_catalog(CONTEXTS)


def load_job(dataset: str, job: str):
    """Load a job exactly as screening did (same adapter, same regime segmentation)."""
    from fyp_checker.ingest import read_job
    from fyp_checker.pipeline import assign_regime_segments
    spec = job_spec(dataset, job)
    L = read_job(catalog()[dataset], job, {**spec, "_contexts_root": str(CONTEXTS)}, DATA)
    if spec.get("regime_segments"):
        assign_regime_segments(L, spec["regime_segments"])
    return L


def to_axis(v, time_kind: str):
    """Convert a flag/queue time token to the job's time axis value."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    if time_kind == "datetime":
        return pd.Timestamp(v)
    s = str(v)
    return float(s[:-1]) if s.endswith("s") else float(s)


def axis_series(L) -> pd.Series:
    ts = L.df["__ts__"]
    if L.time_kind == "datetime":
        return pd.to_datetime(ts)
    return pd.to_numeric(ts.astype(str).str.rstrip("s"), errors="coerce")


def robust_scale(x: np.ndarray) -> float:
    x = x[np.isfinite(x)]
    if len(x) < 3:
        return np.nan
    mad = np.median(np.abs(x - np.median(x))) * 1.4826
    if mad > 0:
        return float(mad)
    sd = float(np.std(x))
    return sd if sd > 0 else np.nan


class JobView:
    """Group-aware positional windows around flagged intervals."""

    def __init__(self, L):
        self.L = L
        self.ax = axis_series(L).to_numpy()
        self.grp = L.df["__group__"].astype(str).to_numpy()
        self.idx = {g: np.flatnonzero(self.grp == g) for g in pd.unique(self.grp)}
        self._corr = {}

    def positions(self, group: str, t0, t1) -> tuple[np.ndarray, np.ndarray]:
        """Return (group row positions, boolean mask of rows inside [t0, t1])."""
        pos = self.idx.get(str(group))
        if pos is None:
            return np.array([], int), np.array([], bool)
        a = self.ax[pos]
        inside = (a >= t0) & (a <= t1)
        return pos, inside

    def window(self, group: str, t0, t1, pad_factor: int = 3, min_pad: int = 24):
        pos, inside = self.positions(group, t0, t1)
        if not inside.any():
            return None
        i0, i1 = np.flatnonzero(inside)[[0, -1]]
        n = i1 - i0 + 1
        pad = max(pad_factor * n, min_pad)
        pre = pos[max(0, i0 - pad):i0]
        dur = pos[i0:i1 + 1]
        post = pos[i1 + 1:i1 + 1 + pad]
        return pre, dur, post

    def values(self, ch: str, rows: np.ndarray) -> np.ndarray:
        return pd.to_numeric(self.L.df[ch].iloc[rows], errors="coerce").to_numpy(dtype=float)

    def partners(self, group: str, ch: str, candidates: list[str], k: int = 3, min_abs: float = 0.6):
        key = (group, ch)
        if key not in self._corr:
            pos = self.idx.get(str(group), np.array([], int))
            if len(pos) > 50_000:
                pos = pos[:: max(1, len(pos) // 50_000)]
            base = pd.to_numeric(self.L.df[ch].iloc[pos], errors="coerce")
            out = []
            for c in candidates:
                if c == ch or c not in self.L.df.columns:
                    continue
                other = pd.to_numeric(self.L.df[c].iloc[pos], errors="coerce")
                m = base.notna() & other.notna()
                if m.sum() < 30 or base[m].nunique() < 3 or other[m].nunique() < 3:
                    continue
                r = base[m].rank().corr(other[m].rank())
                if np.isfinite(r) and abs(r) >= min_abs:
                    out.append((c, float(r)))
            out.sort(key=lambda t: -abs(t[1]))
            self._corr[key] = out[:k]
        return self._corr[key]


def window_stats(view: JobView, ch: str, w) -> dict:
    pre, dur, post = w
    vp, vd, vq = view.values(ch, pre), view.values(ch, dur), view.values(ch, post)
    ctx = np.r_[vp, vq]
    sc = robust_scale(ctx)
    med_ctx = np.nanmedian(ctx) if np.isfinite(ctx).any() else np.nan
    med_d = np.nanmedian(vd) if np.isfinite(vd).any() else np.nan
    sd_ctx = np.nanstd(ctx) if np.isfinite(ctx).sum() > 2 else np.nan
    sd_d = np.nanstd(vd) if np.isfinite(vd).sum() > 2 else np.nan
    return {
        "n_pre": int(len(vp)), "n_during": int(len(vd)), "n_post": int(len(vq)),
        "median_pre": _f(np.nanmedian(vp)) if np.isfinite(vp).any() else None,
        "median_during": _f(med_d), "median_post": _f(np.nanmedian(vq)) if np.isfinite(vq).any() else None,
        "min_during": _f(np.nanmin(vd)) if np.isfinite(vd).any() else None,
        "max_during": _f(np.nanmax(vd)) if np.isfinite(vd).any() else None,
        "robust_z_during": _f((med_d - med_ctx) / sc) if np.isfinite(sc) and sc > 0 else None,
        "max_abs_robust_z_during": _f(np.nanmax(np.abs(vd - med_ctx)) / sc)
        if np.isfinite(sc) and sc > 0 and np.isfinite(vd).any() else None,
        "log_std_ratio": _f(np.log((sd_d + 1e-12) / (sd_ctx + 1e-12))) if np.isfinite(sd_d) and np.isfinite(sd_ctx) else None,
        "post_vs_pre_shift_z": _f((np.nanmedian(vq) - np.nanmedian(vp)) / sc)
        if np.isfinite(sc) and sc > 0 and np.isfinite(vp).any() and np.isfinite(vq).any() else None,
        "n_unique_during": int(len(np.unique(vd[np.isfinite(vd)]))),
    }


def _f(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return round(x, 6) if np.isfinite(x) else None


def plot_window(view: JobView, group: str, t0, t1, channels: list[str], path: Path, title: str,
                pad_factor: int = 3, min_pad: int = 24, max_channels: int = 6):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    w = view.window(group, t0, t1, pad_factor, min_pad)
    if w is None:
        return None
    rows = np.r_[w[0], w[1], w[2]]
    chs = [c for c in channels if c in view.L.df.columns][:max_channels]
    if not chs:
        return None
    fig, axes = plt.subplots(len(chs), 1, figsize=(9, 1.6 * len(chs) + 0.6), sharex=True, squeeze=False)
    x = view.ax[rows]
    for a, c in zip(axes[:, 0], chs):
        a.plot(x, view.values(c, rows), lw=0.8, color="#3b5b92")
        a.axvspan(view.ax[w[1][0]], view.ax[w[1][-1]], color="#d95f02", alpha=0.18, lw=0)
        a.set_ylabel(c[:28], fontsize=7)
        a.tick_params(labelsize=7)
    axes[0, 0].set_title(title[:120], fontsize=8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=80)
    plt.close(fig)
    return str(path.relative_to(ROOT)).replace("\\", "/")


def jdump(o) -> str:
    return json.dumps(o, default=lambda v: v.item() if hasattr(v, "item") else str(v), separators=(",", ":"))
