"""Generate a proposed three-way allocation from the available Phase 1 group catalogue.

Does not replace the existing prepared snapshots. The event rows are untampered
controls and are never eligible for synthetic injection or calibration. Ratios
refer to indivisible groups, not exactly to readings.
Run: python dataset_preparation/scripts/plan_pilot_splits.py
"""
from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "defect_injection/src"))
from tsdq.pilot import assign_splits

P = ROOT / "dataset_preparation"
SOURCE = P / "exclusions_and_splits/splits.csv"
OUT = P / "exclusions_and_splits/pilot_splits.csv"


def build(splits):
    events = splits[splits.split == "held_out_event"].copy()
    ordinary = splits[splits.split != "held_out_event"].copy()
    all_rows = []
    for dataset, rows in ordinary.groupby("dataset", sort=True):
        rows = rows.copy()
        if dataset == "batch":
            rows["group"] = rows.unit.str.rsplit("/", n=1).str[0]
        elif dataset == "utrecht":
            rows = rows[rows.unit != "ID001"].copy()  # no readings in its listed test period
            rows["group"] = rows.unit
            rows["note"] = "existing eligible period; entire system kept together"
        elif dataset == "eye2sky":
            rows["group"] = rows.start
        else:
            # All contemporaneous nodes share the group; keep the existing
            # excluded intervals excluded. Day groups give Intel six parts.
            # The catalogue can extend beyond the prepared recordings (notably
            # SensorScope). Empty calendar days must not consume a split.
            clock = pd.read_parquet(P / "data_for_injection" / dataset / "values.parquet",
                                    columns=["time_local"]).time_local
            actual_days = set(clock.dt.normalize())
            expanded = []
            for r in rows.itertuples():
                for day in pd.date_range(pd.Timestamp(r.start).normalize(), pd.Timestamp(r.end).normalize()):
                    if day not in actual_days:
                        continue
                    expanded.append(dict(dataset=dataset, unit=r.unit,
                                         start=max(day,pd.Timestamp(r.start)).isoformat(" "),
                                         end=min(day+pd.Timedelta(days=1)-pd.Timedelta(seconds=1),
                                                 pd.Timestamp(r.end)).isoformat(" "),
                                         group=str(day.date()), note="all simultaneous nodes kept together"))
            rows = pd.DataFrame(expanded)
        forced = set()
        if dataset == "eye2sky":
            for r in events[events.dataset == dataset].itertuples():
                touches = (pd.to_datetime(rows.start) <= pd.Timestamp(r.end)) & (pd.to_datetime(rows.end) >= pd.Timestamp(r.start))
                forced.update(rows.loc[touches,"group"])
        roles = assign_splits(rows.group, forced_test=forced,
                              chronological=dataset in ("eye2sky","intel","sensorscope"))
        rows["split"] = rows.group.map(roles)
        rows["use"] = "synthetic_candidate"
        all_rows.append(rows)
    allocated = pd.concat(all_rows, ignore_index=True)
    controls = []
    candidates = []
    for r in allocated.to_dict("records"):
        if r["dataset"] == "batch":
            candidates.append(r)
            continue
        start = pd.Timestamp(r["start"])
        end = pd.Timestamp(r["end"])
        if len(str(r["end"])) == 10:
            end += pd.Timedelta(days=1)-pd.Timedelta(seconds=1)
        intervals = [(start,end)]
        for e in events[events.dataset == r["dataset"]].to_dict("records"):
            lo, hi = pd.Timestamp(e["start"]), pd.Timestamp(e["end"])
            if hi < start or lo > end:
                continue
            if r["split"] == "test":
                # Utrecht control uses *only* held-out systems whose available
                # source period covers the eclipse; no training system is reused.
                controls.append({**r, "start": str(max(start,lo)), "end": str(min(end,hi)),
                                 "use": "untouched_event_control", "note": e["note"]})
            intervals = [(a,b) for x,y in intervals for a,b in
                         ([(x,y)] if hi < x or lo > y else
                          [(x,min(y,lo-pd.Timedelta(seconds=1))),
                           (max(x,hi+pd.Timedelta(seconds=1)),y)]) if a <= b]
        candidates.extend({**r, "start": str(a), "end": str(b)} for a,b in intervals)
    # Confirm there is recorded eclipse evidence in each assigned Utrecht
    # system. Retain the carve-out even when no control can be scored.
    utr = [c for c in controls if c["dataset"] == "utrecht"]
    if utr:
        unit_cols = sorted({c["unit"] for c in utr})
        marks = pd.read_parquet(P / "data_for_injection/utrecht/marks_2015.parquet",
                                columns=["time_utc", *unit_cols])
        controls = [c for c in controls if c["dataset"] != "utrecht" or
                    marks.loc[marks.time_utc.between(c["start"], c["end"]), c["unit"]].eq(0).any()]
    result = pd.DataFrame([*candidates,*controls])
    return result[["dataset","unit","group","split","start","end","use","note"]]


if __name__ == "__main__":
    result = build(pd.read_csv(SOURCE))
    result.to_csv(OUT,index=False)
    print(result[result.use.eq("synthetic_candidate")].groupby(["dataset","split"]).group.nunique().unstack(fill_value=0))
    print("Held-out event controls:", len(result[result.use.eq("untouched_event_control")]))
    print("Wrote", OUT.relative_to(ROOT))
