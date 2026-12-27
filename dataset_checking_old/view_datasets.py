"""Datasets viewer: see what datasets A and B look like now, as plots and as lists.

It is the page 'Datasets A and B' of the viewer: FYP_tools.bat (option 2),
or from this folder: streamlit run viewer.py
It reads what FYP_tools.bat (option 5) wrote in results/datasets/ and the original data.
Nothing is changed or saved.

Tabs:
  Overview       where the clean pieces (A) are, and where the real defects, events and gaps (B) are
  Dataset B      the original series, every value coloured by its label, step by step in time
  Dataset A      one clean piece at a time, with what was cut around it
  As a list      the labels of B, the pieces of A, and the data rows with their labels, as tables
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402
from plotly.subplots import make_subplots  # noqa: E402

from fyp_checker.context import load_catalog  # noqa: E402
from fyp_checker.ingest import read_job  # noqa: E402
from fyp_checker.pipeline import DEFAULTS, _resolved_spec, load_config  # noqa: E402

OUT = HERE / "results" / "datasets"
APPROVALS = HERE / "reviews" / "approvals"
NAMES = {"etth1": "ETTh1", "metropt3": "MetroPT-3", "household_electric_power": "UCI Household",
         "penmanshiel_wt08": "Penmanshiel WT08", "bdg2": "BDG2", "air_quality": "Air Quality",
         "batadal": "BATADAL", "tennessee_eastman_process": "Tennessee Eastman", "smart_factory_iot": "Smart Factory"}
WINDOWS = {"10 minutes": "10min", "1 hour": "1h", "6 hours": "6h", "1 day": "1D", "1 week": "7D",
           "1 month": "30D", "3 months": "90D", "1 year": "365D"}
DEFAULT_WINDOW = {"etth1": "1 week", "metropt3": "6 hours", "household_electric_power": "1 day",
                  "penmanshiel_wt08": "1 week", "bdg2": "1 month"}
LABEL_COLOR = {"real_defect": "#d9534f", "event": "#3a7fd5", "pending": "#f0ad4e", "boundary": "#8e44ad",
               "gap": "#7f7f7f"}
LABEL_WORDS = {"real_defect": "Real defect", "event": "Real event", "pending": "Not decided",
               "boundary": "Boundary (not a defect)", "allowed": "Normal", "gap": "Gap (no data)"}
LINE_COLORS = ["#2f5d8a", "#d08c2c", "#4a8a5a", "#7a5a9a", "#c0504d", "#2a9d8f", "#8c6d31", "#5b6abf",
               "#d36ba6", "#6c8c3c"]


def colour_of(i):
    return LINE_COLORS[i % len(LINE_COLORS)]


def stack_layout(n, row_px=210, min_px=120):
    """Height and spacing of n stacked sensor plots (works for many sensors)."""
    row = max(min_px, row_px if n <= 4 else int(row_px * 4 / n ** 0.5))
    return 80 + row * n, min(0.04, 0.25 / max(n - 1, 1))
MAX_DRAW = 6000

st.set_page_config(page_title="Datasets A and B", layout="wide")


# ---------------------------------------------------------------- loading (cached)
@st.cache_data(show_spinner=False)
def built_jobs():
    return sorted((p.parent.parent.name, p.parent.name) for p in OUT.glob("*/*/summary.json"))


@st.cache_data(show_spinner=False)
def summary(ds, job):
    return json.loads((OUT / ds / job / "summary.json").read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def b_labels(ds, job):
    b = pd.read_csv(OUT / ds / job / "B_labels.csv", dtype=str, keep_default_na=False)
    for c in ("start_row_id", "end_row_id", "n_rows"):
        b[c] = pd.to_numeric(b[c], errors="coerce").fillna(0).astype(int)
    b["From"] = pd.to_datetime(b.start_time, errors="coerce")
    b["To"] = pd.to_datetime(b.end_time, errors="coerce")
    b["kind"] = np.where(b.scope == "between_rows", "gap", b.label)
    return b


@st.cache_data(show_spinner=False)
def a_pieces(ds, job):
    p = pd.read_csv(OUT / ds / job / "A_pieces.csv", dtype={"piece_id": str, "channels": str, "name": str,
                                                             "kind": str, "group": str})
    p["From"] = pd.to_datetime(p.start_time, errors="coerce")
    p["To"] = pd.to_datetime(p.end_time, errors="coerce")
    return p


@st.cache_data(max_entries=2, show_spinner="Loading the original data (only the first time; big datasets take about a minute)...")
def values(ds, job, data_root):
    cat = load_catalog(HERE / "configs" / "contexts")
    cfg, _ = load_config(HERE / "configs" / "screening" / f"{ds}.yaml")
    spec = next(s for s in cfg["inputs"] if s["job"] == job)
    L = read_job(cat[ds], job, _resolved_spec(spec, Path(data_root)), data_root)
    df = L.df.sort_values("__row_id__", kind="stable").reset_index(drop=True)
    chans = [c for c in L.channels if c in df.columns]
    out = df[["__row_id__", "__ts__"] + chans].copy()
    out["__ts__"] = pd.to_datetime(out["__ts__"])
    return out, chans


@st.cache_data(show_spinner=False, max_entries=6)
def point_labels(ds, job, chans: tuple, types: bool = False):
    """Labels of the chosen sensors (kept as categories to save memory); types only when asked."""
    cols = ["__row_id__", "__gap_after__"] + [f"{c}__label" for c in chans]
    if types:
        cols += [f"{c}__type" for c in chans]
    pl = pd.read_parquet(OUT / ds / job / "B_point_labels.parquet", columns=cols)
    if types:
        for c in chans:
            pl[f"{c}__type"] = pl[f"{c}__type"].astype("category")
    return pl.sort_values("__row_id__").reset_index(drop=True)


def approval(ds):
    p = APPROVALS / f"{ds}.json"
    if not p.exists():
        return "Not approved yet", "orange"
    try:
        from fyp_checker.datasets import approval_status
        s = approval_status(ds)
    except Exception:  # noqa: BLE001
        s = "approved"
    return s, ("green" if s.startswith("approved by") else "red")


def touches(df, members):
    """Rows of a labels table whose sensors include one of `members` (or all sensors, '*')."""
    ms = set(members)
    return np.array([c == "*" or bool(ms & set(c.split(";"))) for c in df.channels], dtype=bool)


def runs(mask):
    m = np.asarray(mask, bool)
    if not m.any():
        return []
    d = np.diff(np.r_[0, m.astype(np.int8), 0])
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1) - 1))


def half_step(ts):
    d = ts.diff().median()
    return (d if pd.notna(d) and d > pd.Timedelta(0) else pd.Timedelta("1min")) / 2


# ---------------------------------------------------------------- choose dataset
jobs = built_jobs()
if not jobs:
    st.error("Datasets A and B are not built yet. Run FYP_tools.bat (option 1), then FYP_tools.bat (option 5).")
    st.stop()
st.title("Datasets A and B")
c1, c2 = st.columns([1.3, 3])
choices = [f"{d}/{j}" for d, j in jobs]
job = c1.selectbox("Dataset", choices, key="dataset",
                   format_func=lambda s: NAMES.get(s.split("/")[0], s.split("/")[0]) +
                   ("" if s.split("/")[1] == "full" else f"  ({s.split('/')[1]})"))
ds, jobname = job.split("/", 1)
S = summary(ds, jobname)
B = b_labels(ds, jobname)
P = a_pieces(ds, jobname)
status, color = approval(ds)
c2.markdown(f"**Approval:** :{color}[{status}]  \n"
            "**A** = clean pieces where defects will be injected (cut at every real defect, events kept but not "
            "injected).  **B** = the original series with every value labelled.")

m = st.columns(6)
m[0].metric("Rows", f"{S['rows']:,}")
m[1].metric("Sensors", S["channels"])
m[2].metric("Rows with a real defect (B)", f"{100 * S['share_rows_with_real_defect']:.2f}%")
m[3].metric("Event values (B)", f"{S['cells_by_label']['event']:,}")
m[4].metric("Gaps in time (B)", f"{S['time_gaps_labelled']}" + (f" ({100 * S['share_time_in_gaps']:.1f}% of time)"
                                                                 if S.get("share_time_in_gaps") else ""))
m[5].metric("Clean pieces (A)", f"{S['pieces']:,}", help="Per sensor and per group of sensors")
types = S.get("defect_cells_by_type") or {}
if types:
    st.caption("Real defects in B, by type (number of values): " +
               ",  ".join(f"{k} {v:,}" for k, v in sorted(types.items(), key=lambda x: -x[1])))

data_root = st.sidebar.text_input("Folder with the original data (leave empty = found automatically)", value="",
                                  key="root").strip().strip('"') or str(DEFAULTS["data_root"])

# ---------------------------------------------------------------- data for B and A
try:
    V, CH = values(ds, jobname, data_root)
except Exception as e:  # noqa: BLE001
    V, CH = None, []
    err = str(e)

tab_over, tab_b, tab_a, tab_list = st.tabs(["Overview", "Dataset B: original, labelled",
                                            "Dataset A: clean pieces", "As a list"])

# ---------------------------------------------------------------- overview
def legend_html():
    items = [("#5cb85c", "clean pieces of A (bar under each signal)"), (LABEL_COLOR["real_defect"], "real defect"),
             (LABEL_COLOR["event"], "real event"), (LABEL_COLOR["gap"], "gap in time"),
             (LABEL_COLOR["boundary"], "boundary"), (LABEL_COLOR["pending"], "not decided")]
    return " &nbsp; ".join(f"<span style='display:inline-block;width:12px;height:12px;border-radius:2px;"
                           f"background:{c};margin-right:5px;vertical-align:middle'></span>{t}" for c, t in items)


def envelope(t, v, nb=2500):
    """Whole-recording view: min and max of every bucket, so spikes and flat parts stay visible."""
    n = len(v)
    if n <= 2 * nb:
        return t, v
    idx = np.linspace(0, n, nb + 1).astype(int)[:-1]
    lo = np.fmin.reduceat(v, idx)
    hi = np.fmax.reduceat(v, idx)
    tt = t[idx]
    x = np.repeat(tt, 2)
    y = np.empty(2 * len(idx))
    y[0::2], y[1::2] = lo, hi
    return x, y


def overview_figure(sensors):
    h, sp = stack_layout(len(sensors), row_px=190, min_px=110)
    fig = make_subplots(rows=len(sensors), cols=1, shared_xaxes=True, vertical_spacing=sp)
    t = V["__ts__"].to_numpy()
    span = t[-1] - t[0]
    min_w = span * 0.0015                                  # very short labels stay visible
    gaps = B[B.kind == "gap"]
    for i, s in enumerate(sensors, start=1):
        x, y = envelope(t, V[s].to_numpy(dtype="float64"))
        if len(x) > 1:                                     # no line drawn across a long gap
            d = np.diff(x).astype("timedelta64[s]").astype(float)
            cut = np.flatnonzero(d > 20 * max(np.median(d[d > 0]) if (d > 0).any() else 1, 1))
            if len(cut):                                   # a NaN value breaks the line
                x = np.insert(x, cut + 1, x[cut])
                y = np.insert(y, cut + 1, np.nan)
        finite = y[np.isfinite(y)]
        y0, y1 = (float(finite.min()), float(finite.max())) if len(finite) else (0.0, 1.0)
        rng = (y1 - y0) or 1.0
        lo, hi = y0 - 0.16 * rng, y1 + 0.05 * rng
        # labelled periods of B as soft bands
        mk = B[(B.kind != "gap") & touches(B, [s])]
        for kind in ("event", "real_defect", "boundary", "pending"):
            g = mk[mk.kind == kind]
            if not len(g):
                continue
            xs, ys = [], []
            for a, b_ in zip(g.From, g.To):
                if b_ - a < min_w:
                    a, b_ = a - min_w / 2, b_ + min_w / 2
                xs += [a, a, b_, b_, None]
                ys += [lo, hi, hi, lo, None]
            fig.add_trace(go.Scatter(x=xs, y=ys, fill="toself", mode="none", fillcolor=LABEL_COLOR[kind],
                                     opacity=0.28, hoverinfo="skip", showlegend=False), row=i, col=1)
        if len(gaps):
            xs, ys = [], []
            for a, b_ in zip(gaps.From, gaps.To):
                xs += [a, a, b_, b_, None]
                ys += [lo, hi, hi, lo, None]
            fig.add_trace(go.Scatter(x=xs, y=ys, fill="toself", mode="none", fillcolor=LABEL_COLOR["gap"],
                                     opacity=0.35, hoverinfo="skip", showlegend=False), row=i, col=1)
        # the signal
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(width=1, color=colour_of(i - 1)), name=s,
                                 hovertemplate="%{x|%d %b %Y %H:%M}<br>%{y:.4g}<extra>" + s + "</extra>"),
                      row=i, col=1)
        # clean pieces of A as a green bar under the signal
        ps = P[(P.kind == "channel") & (P.name == s)]
        if len(ps):
            xs, ys = [], []
            for a, b_ in zip(ps.From, ps.To):
                xs += [a, b_, None]
                ys += [y0 - 0.09 * rng] * 2 + [None]
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(width=5, color="#5cb85c"),
                                     hoverinfo="skip", showlegend=False), row=i, col=1)
        fig.update_yaxes(title_text=s[:26], range=[lo, hi], row=i, col=1, title_font=dict(size=11))
    fig.update_layout(height=h, showlegend=False, margin=dict(l=10, r=10, t=10, b=10), hovermode="x unified")
    return fig


with tab_over:
    st.markdown(legend_html(), unsafe_allow_html=True)
    if V is None:
        st.error("Could not read the original data. Type its folder in the left panel. Details: " + err)
    else:
        default = CH if len(CH) <= 8 else CH[:8]
        shown = st.multiselect("Sensors (all can be chosen)", CH, default=default, key=f"ov_{ds}")
        if shown:
            st.caption("The whole recording. Each band shows what dataset B labels there; the green bar under "
                       "each signal is where dataset A keeps clean pieces (its breaks are the cuts). Zoom with "
                       "the mouse, double-click to zoom out. For every single point, use the Dataset B tab.")
            st.plotly_chart(overview_figure(shown), width="stretch")
        kept = (P[P.kind == "channel"].groupby("name").n_rows.sum() / S["rows"] * 100).round(1)
        if len(kept):
            st.caption(f"Share of each sensor's rows kept in A: from {kept.min():.1f}% to {kept.max():.1f}% "
                       f"(mean {kept.mean():.1f}%).")

# ---------------------------------------------------------------- dataset B
with tab_b:
    if V is None:
        st.error("Could not read the original data. Type its folder in the left panel. Details: " + err)
    else:
        b1, b2, b3 = st.columns([2.6, 1, 1.4])
        sens = b1.multiselect("Sensors", CH, default=CH[:1], key=f"bs_{ds}")
        wname = b2.selectbox("Window", list(WINDOWS), index=list(WINDOWS).index(DEFAULT_WINDOW.get(ds, "1 week")),
                             key=f"bw_{ds}")
        jump_kind = b3.selectbox("Jump to", ["real_defect", "event", "gap", "boundary", "pending"],
                                 format_func=lambda k: LABEL_WORDS[k], key=f"bj_{ds}")
        win = pd.Timedelta(WINDOWS[wname])
        t0, t1 = V["__ts__"].iloc[0], V["__ts__"].iloc[-1]
        key, dkey = f"bstart_{ds}", f"bd_{ds}"
        if key not in st.session_state:
            st.session_state[key] = t0
            st.session_state[dkey] = t0.date()
        targets = B[B.kind == jump_kind]
        if sens and jump_kind != "gap":
            targets = targets[touches(targets, sens)]

        def move(new):
            new = max(t0, min(new, t1 - win if t1 - win > t0 else t0))
            st.session_state[key] = new
            st.session_state[dkey] = new.date()

        def prev_mark():
            p = targets[targets.From < st.session_state[key]]
            if len(p):
                move(p.From.max() - win / 3)

        def next_mark():
            n = targets[targets.From > st.session_state[key] + win * 0.67]
            if len(n):
                move(n.From.min() - win / 3)

        n1, n2, n3, n4, n5 = st.columns([1, 1, 1.6, 1.4, 1.4])
        n1.button("◀ Back", on_click=lambda: move(st.session_state[key] - win), width="stretch", key=f"bb_{ds}")
        n2.button("Next ▶", on_click=lambda: move(st.session_state[key] + win), width="stretch", key=f"bn_{ds}")
        n3.date_input("Go to date", min_value=t0.date(), max_value=t1.date(), key=dkey,
                      on_change=lambda: st.session_state.__setitem__(key, max(t0, pd.Timestamp(st.session_state[dkey]))))
        n4.button(f"◀ Previous {LABEL_WORDS[jump_kind].lower()}", on_click=prev_mark, width="stretch", key=f"bp_{ds}")
        n5.button(f"Next {LABEL_WORDS[jump_kind].lower()} ▶", on_click=next_mark, width="stretch", key=f"bx_{ds}")
        start = st.session_state[key]
        end = start + win
        if not sens:
            st.info("Choose at least one sensor.")
        else:
            sel = (V["__ts__"] >= start) & (V["__ts__"] <= end)
            w = V[sel]
            PL = point_labels(ds, jobname, tuple(sens))
            wl = PL[sel.to_numpy()]
            st.caption(f"{start:%d %b %Y %H:%M} to {end:%d %b %Y %H:%M}  ·  {len(w):,} time steps. Background: "
                       "red real defect, blue real event, purple boundary, orange not decided, grey gap.")
            if w.empty:
                st.warning("No data in this window (a gap in the recording). Press Next ▶.")
            else:
                step = max(1, len(w) // MAX_DRAW)
                wd = w.iloc[::step]
                hs = half_step(w["__ts__"])
                h_fig, sp = stack_layout(len(sens))
                fig = make_subplots(rows=len(sens), cols=1, shared_xaxes=True, vertical_spacing=sp)
                ts = w["__ts__"].to_numpy()
                gaps = np.flatnonzero(wl["__gap_after__"].to_numpy()[:-1])
                for i, s in enumerate(sens, start=1):
                    fig.add_trace(go.Scatter(x=wd["__ts__"], y=wd[s], mode="lines+markers" if len(wd) <= 400 else "lines",
                                             line=dict(width=1.3, color=colour_of(i - 1)), marker=dict(size=4),
                                             name=s, hovertemplate="%{x|%d %b %Y %H:%M:%S}<br>%{y}<extra>" + s + "</extra>"),
                                  row=i, col=1)
                    fig.update_yaxes(title_text=s[:28], row=i, col=1)
                    lab = wl[f"{s}__label"].astype(str).to_numpy()
                    n_rect = 0
                    for kind in ("real_defect", "event", "boundary", "pending"):
                        for a, b in runs(lab == kind):
                            if n_rect > 300:
                                break
                            fig.add_vrect(x0=ts[a] - hs, x1=ts[b] + hs, fillcolor=LABEL_COLOR[kind], opacity=0.2,
                                          line_width=0, row=i, col=1)
                            n_rect += 1
                    for g in gaps[:200]:
                        fig.add_vrect(x0=ts[g], x1=ts[g + 1], fillcolor=LABEL_COLOR["gap"], opacity=0.25,
                                      line_width=0, row=i, col=1)
                fig.update_layout(height=h_fig, showlegend=False, margin=dict(l=10, r=10, t=10, b=10),
                                  hovermode="x unified")
                st.plotly_chart(fig, width="stretch")
                if step > 1:
                    st.caption(f"Many points: showing 1 of every {step}. Choose a shorter window to see every point.")
            inwin = B[(B.To >= start) & (B.From <= end)]
            inwin = inwin[touches(inwin, sens)]
            if len(inwin):
                t = inwin.sort_values("From").head(300)
                st.write(f"**Labels in this window: {len(inwin)}**")
                st.dataframe(pd.DataFrame({"Label": t.kind.map(LABEL_WORDS), "Type": t.type, "Sensors": t.channels,
                                           "From": t.start_time, "To": t.end_time, "Decision line": t.item_id,
                                           "Why": t.evidence}), hide_index=True, width="stretch")
            else:
                st.write("Nothing labelled in this window: all values here are normal.")

# ---------------------------------------------------------------- dataset A
with tab_a:
    if V is None:
        st.error("Could not read the original data. Type its folder in the left panel.")
    elif not len(P):
        st.warning("No clean piece in this dataset.")
    else:
        a1, a2, a3 = st.columns([1.2, 2, 1.2])
        kinds = {"Per sensor": "channel", "Group of sensors": "set"}
        kname = a1.radio("Pieces", [k for k, v in kinds.items() if (P.kind == v).any()], key=f"ak_{ds}")
        sub = P[P.kind == kinds[kname]]
        nm = a2.selectbox("Sensor" if kinds[kname] == "channel" else "Group", sub.name.drop_duplicates().tolist(),
                          key=f"an_{ds}")
        sub = sub[sub.name == nm].reset_index(drop=True)
        only_ev = a3.checkbox("Only pieces with an event", key=f"ae_{ds}")
        if only_ev:
            sub = sub[sub.n_event_rows > 0].reset_index(drop=True)
        if not len(sub):
            st.info("No piece matches.")
        else:
            st.caption(f"{len(sub)} pieces · median length {int(sub.n_rows.median()):,} rows · "
                       f"{int(sub.n_rows.sum()):,} rows in total ({100 * sub.n_rows.sum() / S['rows']:.1f}% of the series)")
            idx = st.slider("Piece number", 1, len(sub), 1, key=f"ai_{ds}_{nm}_{only_ev}") - 1 if len(sub) > 1 else 0
            p = sub.iloc[idx]
            members = p.channels.split(";")
            show = members if len(members) <= 8 else st.multiselect("Sensors to plot", members,
                                                                     default=members[:8], key=f"am_{ds}_{nm}")
            st.markdown(f"**{p.piece_id}** · {p.start_time} to {p.end_time} · {p.n_rows:,} rows · "
                        f"{p.n_event_rows:,} event rows (no injection there) · {p.injectable_rows:,} rows where "
                        "defects can be injected")
            ctx = st.checkbox("Show what was cut around the piece (grey)", value=True, key=f"ac_{ds}")
            rid = V["__row_id__"].to_numpy()
            a_i, b_i = int(np.searchsorted(rid, p.start_row_id)), int(np.searchsorted(rid, p.end_row_id))
            pad = max(5, (b_i - a_i) // 5) if ctx else 0
            lo, hi = max(0, a_i - pad), min(len(V) - 1, b_i + pad)
            w = V.iloc[lo:hi + 1]
            PL = point_labels(ds, jobname, tuple(members))
            ev = np.zeros(len(w), bool)
            for c in members:
                ev |= (PL[f"{c}__label"].iloc[lo:hi + 1] == "event").to_numpy(dtype=bool)
            step = max(1, len(w) // MAX_DRAW)
            if show:
                h_fig, sp = stack_layout(len(show))
                fig = make_subplots(rows=len(show), cols=1, shared_xaxes=True, vertical_spacing=sp)
                ts = w["__ts__"].to_numpy()
                inside = (w["__row_id__"] >= p.start_row_id) & (w["__row_id__"] <= p.end_row_id)
                hs = half_step(w["__ts__"])
                for i, s in enumerate(show, start=1):
                    out_part = w[s].where(~inside)
                    in_part = w[s].where(inside)
                    fig.add_trace(go.Scatter(x=w["__ts__"].iloc[::step], y=out_part.iloc[::step], mode="lines",
                                             line=dict(width=1, color="#b0b0b0"), name="cut / outside",
                                             hovertemplate="%{x|%d %b %Y %H:%M}<br>%{y}<extra>outside the piece</extra>"),
                                  row=i, col=1)
                    fig.add_trace(go.Scatter(x=w["__ts__"].iloc[::step], y=in_part.iloc[::step], mode="lines",
                                             line=dict(width=1.4, color=colour_of(i - 1)), name=s,
                                             hovertemplate="%{x|%d %b %Y %H:%M}<br>%{y}<extra>" + s + "</extra>"),
                                  row=i, col=1)
                    fig.update_yaxes(title_text=s[:28], row=i, col=1)
                    for a, b in runs(ev & inside.to_numpy())[:200]:
                        fig.add_vrect(x0=ts[a] - hs, x1=ts[b] + hs, fillcolor=LABEL_COLOR["event"], opacity=0.2,
                                      line_width=0, row=i, col=1)
                    fig.add_vline(x=pd.Timestamp(p.start_time), line_dash="dot", line_color="#5cb85c", row=i, col=1)
                    fig.add_vline(x=pd.Timestamp(p.end_time), line_dash="dot", line_color="#5cb85c", row=i, col=1)
                fig.update_layout(height=h_fig, showlegend=False, margin=dict(l=10, r=10, t=10, b=10),
                                  hovermode="x unified")
                st.plotly_chart(fig, width="stretch")
                st.caption("Coloured line = the clean piece (between the green dotted lines). Grey = outside the "
                           "piece. Blue band = real event inside the piece: it stays, but nothing is injected there.")
                if ctx:
                    before = B[(B.end_row_id < p.start_row_id) & (B.end_row_id >= p.start_row_id - pad - 1)]
                    after = B[(B.start_row_id > p.end_row_id) & (B.start_row_id <= p.end_row_id + pad + 1)]
                    near = pd.concat([before, after])
                    near = near[touches(near, members)]
                    near = near[near.kind.isin(["real_defect", "gap", "boundary", "pending"])]
                    if len(near):
                        st.write("**Why the piece stops here** (labels just before / after it):")
                        st.dataframe(pd.DataFrame({"Label": near.kind.map(LABEL_WORDS), "Type": near.type,
                                                   "Sensors": near.channels, "From": near.start_time,
                                                   "To": near.end_time}), hide_index=True, width="stretch")
                    elif lo == 0 or hi == len(V) - 1:
                        st.caption("The piece touches the start or the end of the recording.")

# ---------------------------------------------------------------- lists
with tab_list:
    what = st.radio("Show", ["B: labelled periods", "A: clean pieces", "Data rows with their labels"],
                    horizontal=True, key=f"lw_{ds}")
    if what == "B: labelled periods":
        f1, f2, f3 = st.columns(3)
        kinds = f1.multiselect("Label", sorted(B.kind.unique()), default=sorted(B.kind.unique()),
                               format_func=lambda k: LABEL_WORDS.get(k, k), key=f"lk_{ds}")
        tps = f2.multiselect("Type", sorted(B.type.unique()), key=f"lt_{ds}", placeholder="all types")
        txt = f3.text_input("Sensor contains", key=f"lc_{ds}")
        t = B[B.kind.isin(kinds)]
        if tps:
            t = t[t.type.isin(tps)]
        if txt:
            t = t[t.channels.str.contains(txt, case=False, regex=False) | (t.channels == "*")]
        st.write(f"**{len(t):,} labelled periods**")
        view = pd.DataFrame({"Label": t.kind.map(LABEL_WORDS), "Type": t.type, "Sensors": t.channels,
                             "From": t.start_time, "To": t.end_time, "Rows": t.n_rows, "Source": t.source,
                             "Decision line": t.item_id, "Decided by": t.decided_by, "Why": t.evidence})
        st.dataframe(view, hide_index=True, width="stretch", height=520)
        st.download_button("Download this list (CSV)", view.to_csv(index=False).encode("utf-8"),
                           file_name=f"{ds}_{jobname}_B_labels.csv", mime="text/csv")
    elif what == "A: clean pieces":
        f1, f2, f3 = st.columns(3)
        k = f1.multiselect("Kind", ["channel", "set"], default=["channel", "set"], key=f"pk_{ds}",
                           format_func=lambda x: "per sensor" if x == "channel" else "group of sensors")
        txt = f2.text_input("Sensor / group contains", key=f"pc_{ds}")
        minlen = f3.number_input("At least this many rows", min_value=0, value=0, step=24, key=f"pm_{ds}")
        t = P[P.kind.isin(k) & (P.n_rows >= minlen)]
        if txt:
            t = t[t.name.str.contains(txt, case=False, regex=False)]
        st.write(f"**{len(t):,} clean pieces** · {int(t.n_rows.sum()):,} rows · "
                 f"{int((t.n_event_rows > 0).sum())} contain an event")
        view = pd.DataFrame({"Piece": t.piece_id, "Kind": t.kind.map({"channel": "sensor", "set": "group"}),
                             "Sensor / group": t.name, "From": t.start_time, "To": t.end_time, "Rows": t.n_rows,
                             "Event rows": t.n_event_rows, "Rows for injection": t.injectable_rows,
                             "Sensors": t.channels})
        st.dataframe(view, hide_index=True, width="stretch", height=520)
        st.download_button("Download this list (CSV)", view.to_csv(index=False).encode("utf-8"),
                           file_name=f"{ds}_{jobname}_A_pieces.csv", mime="text/csv")
    else:
        if V is None:
            st.error("Could not read the original data. Type its folder in the left panel.")
        else:
            r1, r2, r3 = st.columns([2.4, 1.2, 1])
            sens = r1.multiselect("Sensors", CH, default=CH[:min(3, len(CH))], key=f"rs_{ds}")
            day = r2.date_input("From", value=V["__ts__"].iloc[0].date(), min_value=V["__ts__"].iloc[0].date(),
                                max_value=V["__ts__"].iloc[-1].date(), key=f"rd_{ds}")
            nrows = r3.number_input("Rows", min_value=10, max_value=5000, value=200, step=50, key=f"rn_{ds}")
            only = st.checkbox("Only rows where a chosen sensor is not normal", key=f"ro_{ds}")
            if sens:
                PL = point_labels(ds, jobname, tuple(sens), types=True)
                start_i = int(np.searchsorted(V["__ts__"].to_numpy(), np.datetime64(pd.Timestamp(day))))
                if only:
                    mask = np.zeros(len(V), bool)
                    for s in sens:
                        mask |= (PL[f"{s}__label"] != "allowed").to_numpy(dtype=bool)
                    mask[:start_i] = False
                    pos = np.flatnonzero(mask)[:int(nrows)]
                else:
                    pos = np.arange(start_i, min(len(V), start_i + int(nrows)))
                part = pd.DataFrame({"Time": V["__ts__"].to_numpy()[pos]}, index=pos)
                for s in sens:
                    part[s] = V[s].to_numpy()[pos]
                    part[f"{s} label"] = PL[f"{s}__label"].iloc[pos].astype(str).to_numpy()
                    part[f"{s} label"] = part[f"{s} label"].map(LABEL_WORDS)
                    part[f"{s} type"] = PL[f"{s}__type"].iloc[pos].astype(str).to_numpy()
                part["Gap after this row"] = PL["__gap_after__"].to_numpy()[pos]
                # which clean piece of A each row belongs to (per sensor)
                rid = V["__row_id__"].to_numpy()[part.index.to_numpy()]
                for s in sens:
                    ps = P[(P.kind == "channel") & (P.name == s)].sort_values("start_row_id")
                    k_ = np.searchsorted(ps.start_row_id.to_numpy(), rid, side="right") - 1
                    ok = (k_ >= 0) & (rid <= ps.end_row_id.to_numpy()[np.clip(k_, 0, None)] if len(ps) else False)
                    part[f"{s} piece (A)"] = np.where(ok, ps.piece_id.to_numpy()[np.clip(k_, 0, None)] if len(ps) else "",
                                                      "cut out")
                order = ["Time"] + [x for s in sens for x in (s, f"{s} label", f"{s} type", f"{s} piece (A)")] + \
                        ["Gap after this row"]
                part = part[order]

                def colour(v):
                    return {"Real defect": "background-color: #f6d5d4", "Real event": "background-color: #d6e6fa",
                            "Boundary (not a defect)": "background-color: #e8dbf0",
                            "Not decided": "background-color: #fbe7c6"}.get(v, "")
                st.write(f"**{len(part):,} rows**")
                lab_cols = [f"{s} label" for s in sens]
                styled = part                      # colours need jinja2; plain table without it
                try:
                    sty = part.style
                    styled = sty.map(colour, subset=lab_cols) if hasattr(sty, "map") else \
                        sty.applymap(colour, subset=lab_cols)
                except (ImportError, AttributeError):
                    pass
                st.dataframe(styled, hide_index=True, width="stretch", height=520)
                st.download_button("Download these rows (CSV)", part.to_csv(index=False).encode("utf-8"),
                                   file_name=f"{ds}_{jobname}_rows.csv", mime="text/csv")
