"""Signal viewer: look at any sensor of any checked dataset, step by step in time.

It is the page 'Signals, flags and decisions' of the viewer: FYP_tools.bat (option 2),
or from this folder: streamlit run viewer.py
Choose a dataset, one or more sensors and a window size, then move with "Back" / "Next".
Red bands = places the checker flagged. Hover over the line to see the exact time and value.
Nothing is changed or saved.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402
from plotly.subplots import make_subplots  # noqa: E402

from fyp_checker.context import load_catalog  # noqa: E402
from fyp_checker.ingest import read_job  # noqa: E402
from fyp_checker.pipeline import DEFAULTS, _resolved_spec, load_config  # noqa: E402
from fyp_checker.datasets import flag_decisions  # noqa: E402
import json  # noqa: E402

RESULTS = HERE / "results" / "screening"
REVIEWS = HERE / "reviews"
NAMES = {"etth1": "ETTh1", "metropt3": "MetroPT-3", "household_electric_power": "UCI Household",
         "penmanshiel_wt08": "Penmanshiel WT08", "bdg2": "BDG2"}
WINDOWS = {"10 minutes": "10min", "1 hour": "1h", "6 hours": "6h", "1 day": "1D", "1 week": "7D",
           "1 month": "30D", "3 months": "90D"}
DEFAULT_WINDOW = {"etth1": "1 week", "metropt3": "1 hour", "household_electric_power": "6 hours",
                  "penmanshiel_wt08": "1 week", "bdg2": "1 week"}
DECISION_WORDS = {"confirmed_measurement_defect": "Taken out (defect)", "structurally_invalid": "Taken out (invalid)",
                  "plausible_normal_operation": "Kept (normal)", "documented_process_event": "Kept apart (real event)", "observed_process_event": "Kept apart (real event, seen in the data)", "boundary": "Break, not a defect (cut in A)",
                  "uncertain_requires_human_review": "Not decided"}
PLAIN = {
    "missing_value_empty": "Empty value", "missing_value_marker": "Missing-value code", "global_outlier": "Very rare value",
    "local_outlier": "Unusual compared to neighbours", "isolated_spike": "Single spike", "sudden_change": "Sudden jump",
    "level_shift": "Level change", "variance_change": "Change in how much it moves", "low_variability": "Almost flat",
    "long_exact_constant": "Same value repeated", "all7_exact_freeze": "All sensors frozen",
    "all7_analog_freeze": "All sensors frozen", "lower_load_pair_constant": "Two loads stuck",
    "six_loads_simultaneously_zero": "All loads at 0", "zero_electricity_reading": "Zero reading",
    "voltage_above_253V_one_minute": "Voltage above 253 V", "submeter_energy_exceeds_total": "Sub-meters above total",
    "full_row_exact_repeat_forward_fill_candidate": "Copied hour", "partial_multichannel_staleness": "Many sensors not updating",
    "negative_rotational_speed": "Negative speed", "wind_sensor_disagreement_gt_2ms": "Wind sensors disagree",
    "low_power_in_strong_wind_operating_mode": "Turbine stopped in strong wind",
    "min_mean_max_order_linear_channels": "Average outside min/max", "generator_to_rotor_speed_ratio": "Speed ratio odd",
    "scale_or_definition_shift": "Scale change", "tp3_reservoirs_disagreement_gt_0_05bar": "Pressure sensors differ",
    "loaded_intake_with_motor_off": "Compressor does not restart", "recording_gap": "Recording gap",
}
COLORS = ["#2f5d8a", "#d08c2c", "#4a8a5a", "#7a5a9a", "#c0504d", "#2a9d8f", "#8c6d31", "#5b6abf",
          "#d36ba6", "#6c8c3c"]
MAX_DRAW = 6000  # points drawn per sensor; above this the window is thinned (zoom/shorter window for every point)

st.set_page_config(page_title="Signal viewer", layout="wide")


def candidate_roots(dataset, job):
    """Where the original data may be, without any fixed path:
    1) the project's data folder <repo>/data/original_datasets (or FYP_DATA_ROOT), the same one the checker uses,
    2) the folders of the files the checker read in that run (run_manifest.json), in case the data was elsewhere."""
    roots = [Path(DEFAULTS["data_root"])]
    man = RESULTS / dataset / job / "run_manifest.json"
    try:
        for f in json.loads(man.read_text(encoding="utf-8")).get("input_files", []):
            p = Path(f["path"])
            roots += [p.parents[i] for i in range(1, min(6, len(p.parents)))]
    except Exception:  # noqa: BLE001
        pass
    out = []
    for r in roots:
        if r not in out and r.exists():
            out.append(r)
    return out


@st.cache_data(show_spinner="Loading the data (only the first time, big datasets take about a minute)...")
def load(dataset, job, data_root):
    cat = load_catalog(HERE / "configs" / "contexts")
    cfg, _ = load_config(HERE / "configs" / "screening" / f"{dataset}.yaml")
    spec = next(s for s in cfg["inputs"] if s["job"] == job)
    L = read_job(cat[dataset], job, _resolved_spec(spec, Path(data_root)), data_root)
    df = L.df
    chans = [c for c in L.channels if c in df.columns]
    out = df[["__ts__"] + chans].copy()
    out["__ts__"] = pd.to_datetime(out["__ts__"])
    return out.sort_values("__ts__").reset_index(drop=True), chans


@st.cache_data(show_spinner=False)
def flags(dataset, job, _stamp=None):
    """The checker's flags, each with its decision and the reason, exactly as the build of datasets A and B
    applies them (fyp_checker.datasets.flag_decisions). Falls back to the plain flags if that fails."""
    try:
        f = flag_decisions(dataset, job)
    except Exception:  # noqa: BLE001
        p = RESULTS / dataset / job / "candidate_flags.csv"
        f = pd.read_csv(p, dtype=str, keep_default_na=False)
        for c in ("outcome", "decision", "evidence", "item_id", "decided_by", "source", "label_in_B"):
            f[c] = ""
    f = f[["channel", "channels", "rule", "reference_action", "start_time", "end_time", "outcome", "decision",
           "evidence", "item_id", "decided_by", "label_in_B"]].copy()
    f["start_time"] = pd.to_datetime(f.start_time, errors="coerce")
    f["end_time"] = pd.to_datetime(f.end_time, errors="coerce")
    return f.dropna(subset=["start_time"])


def _stamp(dataset, job):
    """Changes when the flags, a decisions file or the built datasets change (refreshes the cache)."""
    ps = [RESULTS / dataset / job / "candidate_flags.csv", HERE / "results" / "datasets" / dataset / job / "summary.json",
          *REVIEWS.glob("decisions_*.csv")]
    return tuple((str(p), p.stat().st_mtime_ns) for p in ps if p.exists())


AUTO_WORDS = {"real_defect": "Taken out automatically (defect)", "event": "Kept apart (real event, documented)",
              "normal": "Kept (normal, not reviewed one by one)", "info": "Information only", "pending": "Not decided",
              "boundary": "Break, not a defect (cut in A)"}
B_WORDS = {"allowed": "normal", "real_defect": "real defect", "event": "real event", "boundary": "break (cut in A)",
           "pending": "not decided"}


def decision_words(r):
    if r.decision in DECISION_WORDS:
        return DECISION_WORDS[r.decision]
    if r.outcome:
        return AUTO_WORDS.get(r.outcome, r.outcome)
    return "Taken out automatically" if r.reference_action == "exclude" else "Not decided"


# ---------------------------------------------------------------- choices
jobs = sorted((p.parent.parent.name, p.parent.name) for p in RESULTS.glob("*/*/candidate_flags.csv"))
if not jobs:
    st.error("No checked dataset found. Run FYP_tools.bat (option 1) first.")
    st.stop()

st.title("Signal viewer")
c1, c2, c3 = st.columns([1.2, 2.6, 1])
label = {j: NAMES.get(j[0], j[0]) for j in jobs}
job = c1.selectbox("Dataset", jobs, format_func=lambda j: label[j], key="job")
dataset, jobname = job
own = st.sidebar.text_input("Folder with the original data (leave empty = found automatically)", value="", key="root",
                            help="Only needed if the data was moved after running the checker. "
                                 "Same folder as the checker's --data-root.").strip().strip('"')
tries = [Path(own)] if own else candidate_roots(dataset, jobname)
df = chans = None
errors = []
for root in tries:
    try:
        df, chans = load(dataset, jobname, str(root))
        st.sidebar.caption(f"Data read from: {root}")
        break
    except Exception as e:  # noqa: BLE001
        errors.append(f"{root}: {e}")
if df is None:
    st.error("Could not find the original data of this dataset. Type its folder in the left panel "
             "(the same folder you gave the checker with --data-root).")
    with st.expander("Details"):
        st.write("\n\n".join(errors) or "No candidate folder exists.")
    st.stop()
if df.empty or not chans:
    st.warning("This dataset has no numeric sensors to plot.")
    st.stop()
sensors = c2.multiselect("Sensors", chans, default=chans[:1], key=f"s_{dataset}")
win_name = c3.selectbox("Window", list(WINDOWS), index=list(WINDOWS).index(DEFAULT_WINDOW.get(dataset, "1 day")),
                        key=f"w_{dataset}")
win = pd.Timedelta(WINDOWS[win_name])
t0, t1 = df["__ts__"].iloc[0], df["__ts__"].iloc[-1]

F = flags(dataset, jobname, _stamp(dataset, jobname))
Fs = F[F.channel.isin(sensors) | F.channels.fillna("").apply(lambda s: any(x in [c.strip() for c in s.split(";")] for x in sensors)).astype(bool)]
key, dkey = f"start_{dataset}", f"d_{dataset}"
if key not in st.session_state:
    st.session_state[key] = t0
    st.session_state[dkey] = t0.date()


def move(new):
    new = max(t0, min(new, t1 - win if t1 - win > t0 else t0))
    st.session_state[key] = new
    st.session_state[dkey] = new.date()


def back():
    move(st.session_state[key] - win)


def forward():
    move(st.session_state[key] + win)


def prev_flag():
    p = Fs[Fs.start_time < st.session_state[key]]
    if len(p):
        move(p.start_time.max() - win / 3)


def next_flag():
    n = Fs[Fs.start_time > st.session_state[key] + win]
    if len(n):
        move(n.start_time.min() - win / 3)


def go_date():
    st.session_state[key] = max(t0, pd.Timestamp(st.session_state[dkey]))


n1, n2, n3, n4, n5 = st.columns([1, 1, 1.6, 1.4, 1.4])
n1.button("◀ Back", on_click=back, width="stretch")
n2.button("Next ▶", on_click=forward, width="stretch")
n3.date_input("Go to date", min_value=t0.date(), max_value=t1.date(), key=dkey, on_change=go_date)
n4.button("◀ Previous flag", on_click=prev_flag, width="stretch")
n5.button("Next flag ▶", on_click=next_flag, width="stretch")
start = st.session_state[key]
end = start + win

# ---------------------------------------------------------------- plot
w = df[(df["__ts__"] >= start) & (df["__ts__"] <= end)]
st.caption(f"{label[job]}  ·  {start:%d %b %Y %H:%M}  to  {end:%d %b %Y %H:%M}  ·  {len(w):,} time steps in this window. "
           "Red = flagged by the checker. Hover over the line to see the exact time and value.")
if not sensors:
    st.info("Choose at least one sensor.")
    st.stop()
if w.empty:
    st.warning("No data in this window (a gap in the recording). Press Next ▶ or choose another date.")
    st.stop()
step = max(1, len(w) // MAX_DRAW)
wd = w.iloc[::step]
if step > 1:
    st.caption(f"Many points here: showing 1 of every {step}. Choose a shorter window to see every time step.")

n_s = len(sensors)
row_px = 210 if n_s <= 4 else max(120, int(210 * 4 / n_s ** 0.5))
fig = make_subplots(rows=n_s, cols=1, shared_xaxes=True, vertical_spacing=min(0.04, 0.25 / max(n_s - 1, 1)))
inwin = Fs[(Fs.end_time >= start) & (Fs.start_time <= end)]
for i, s in enumerate(sensors, start=1):
    mode = "lines+markers" if len(wd) <= 400 else "lines"
    fig.add_trace(go.Scatter(x=wd["__ts__"], y=wd[s], mode=mode, name=s, line=dict(width=1.3, color=COLORS[(i - 1) % len(COLORS)]),
                             marker=dict(size=4), hovertemplate="%{x|%d %b %Y %H:%M:%S}<br>%{y}<extra>" + s + "</extra>"),
                  row=i, col=1)
    fig.update_yaxes(title_text=s[:28], row=i, col=1)
    fs = inwin[(inwin.channel == s) | inwin.channels.fillna("").apply(lambda x: s in [c.strip() for c in x.split(";")]).astype(bool)]
    spans = []
    for a, b in sorted(zip(fs.start_time, fs.end_time)):
        if spans and a <= spans[-1][1]:
            spans[-1][1] = max(spans[-1][1], b)
        else:
            spans.append([a, b])
    for a, b in spans[:300]:
        if a == b:
            half = (w["__ts__"].diff().median() or pd.Timedelta("1min")) / 2
            a, b = a - half, b + half
        fig.add_vrect(x0=a, x1=b, fillcolor="#e03b3b", opacity=0.18, line_width=0, row=i, col=1)
fig.update_layout(height=80 + row_px * n_s, showlegend=False, margin=dict(l=10, r=10, t=10, b=10),
                  hovermode="x unified")
st.plotly_chart(fig, width="stretch")

# ---------------------------------------------------------------- flags in this window
if len(inwin):
    t = inwin.sort_values("start_time").head(200).copy()
    t["Decision"] = [decision_words(r) for r in t.itertuples()]
    t["In dataset B"] = [B_WORDS.get(x, x) for x in t.label_in_B]
    t["rule"] = [PLAIN.get(r, r.replace("documented_event:", "Real event: ").replace("_", " ")) for r in t.rule]
    t["Decided by"] = [f"{b} ({i})" if i else "automatic" for b, i in zip(t.decided_by, t.item_id)]
    t = t.rename(columns={"start_time": "From", "end_time": "To", "channel": "Sensor", "rule": "Why flagged",
                          "evidence": "Why this decision"})
    st.write(f"**Flagged in this window: {len(inwin)}**")
    st.caption("Why this decision = the reason written with the decision in the decisions file. "
               "In dataset B = the label the value finally has (a stronger label can win).")
    st.dataframe(t[["From", "To", "Sensor", "Why flagged", "Decision", "Why this decision", "In dataset B",
                    "Decided by"]], hide_index=True, width="stretch",
                 column_config={"Why this decision": st.column_config.TextColumn(width="large")})
else:
    st.write("Nothing flagged in this window.")
