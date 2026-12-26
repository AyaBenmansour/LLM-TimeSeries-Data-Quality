"""Inject one defect into one prepared segment. Run from defect_injection/.

    python examples/inject_prepared_segment.py eye2sky drift            # one random development segment
    python examples/inject_prepared_segment.py batch missing_mar --severity 0.8 --plot out.png
    python examples/inject_prepared_segment.py eye2sky bias --strength 1 --length 0    # strong but short
    python examples/inject_prepared_segment.py eye2sky bias --duration 120             # exactly 120 readings
    python examples/inject_prepared_segment.py --check                  # every allowed defect once per dataset

--severity (0 mild to 1 strong) sets strength and length together. --strength and --length
set them separately on the same scale, and --duration gives the length in readings.

Only development segments are used unless --split test is given. Defect names are the
ones written in the `defects` column of segments_long.csv and segments_short.csv.
"""
import argparse
import functools
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "defect_injection/src"), str(ROOT / "dataset_preparation/data_for_injection")]
import load_segments as prepared  # noqa: E402
from tsdq import DefectInjector  # noqa: E402
from tsdq.config import ExperimentConfig, Request  # noqa: E402

CONFIG = ROOT / "defect_injection/configs/prepared_datasets.yaml"
LONG = {"drift", "bias", "scaling", "bias_whole_window", "scaling_whole_window"}
PLAN = {
    "spike": ("point_outlier", "spike", {}), "glitch": ("point_outlier", "glitch", {}),
    "burst_global": ("burst", "global", {}), "burst_contextual": ("burst", "contextual", {}),
    "bias": ("bias", None, {}), "drift": ("drift", None, {}), "scaling": ("scaling", None, {}),
    "bias_whole_window": ("bias", None, {}), "scaling_whole_window": ("scaling", None, {}),
    "noise": ("noise", None, {}), "stuck": ("flat_line", "stuck", {}),
    "hard_over_global": ("flat_line", "hard_over", {"range": "global"}),
    "hard_over_local": ("flat_line", "hard_over", {"range": "local"}),
    "saturation": ("flat_line", "saturation", {}),
    "missing_mcar": ("missing_values", "mcar", {}), "missing_mnar": ("missing_values", "mnar", {}),
    "missing_mar": ("missing_values", "mar", {}),
    "time_shift": ("timestamp", "fixed_shift", {}), "time_jitter": ("timestamp", "jitter", {}),
    "time_progressive": ("timestamp", "clock_drift", {}), "time_duplicate": ("timestamp", "duplicate", {}),
    "time_dst": ("timestamp", "dst_shift", {}),
}
ZONE = {"eye2sky": "Europe/Berlin", "utrecht": "Europe/Amsterdam"}


def cause_column(segment):
    """Sensor that may cause MAR gaps (page 06 of dataset_preparation)."""
    if segment.dataset == "batch":
        return "FT703" if segment.channel == "PY23" else "PY23"
    if segment.dataset == "sensorscope":
        return "wind_direction"
    if segment.dataset == "eye2sky":
        return "GHI" if segment.channel in ("T", "RH") else "RH"
    return None


def _clock(column, dataset):
    # Batch times are times of day; any fixed date turns them into real instants.
    return pd.to_datetime("2000-01-01 " + column.astype(str)) if dataset == "batch" else pd.to_datetime(column)


@functools.lru_cache(maxsize=32)
def calibration(dataset, unit, channel, split):
    """Recorded values of the same series and split. S and the fences are computed on this long series."""
    time = prepared.TIME[dataset]
    column = unit if dataset == "utrecht" else channel
    years = {"dev": ("2014", "2015"), "test": ("2016", "2017")}[split] if dataset == "utrecht" else (None,)
    parts = []
    for year in years:
        v, m = prepared._table(dataset, "values", year), prepared._table(dataset, "marks", year)
        keep = (m[column] == 0).to_numpy()
        if dataset in prepared.UNIT:
            keep = keep & (v[prepared.UNIT[dataset]].astype(str) == unit).to_numpy()
        parts.append(pd.DataFrame({"timestamp": _clock(v.loc[keep, time], dataset), "value": v.loc[keep, column]}))
    out = pd.concat(parts).astype({"value": float})
    listed = pd.concat([prepared.segments(u, dataset, split=split) for u in ("long", "short")])
    listed = listed[(listed.unit == unit) & (listed.channel == channel)]
    # Eye2Sky, Intel and SensorScope hold both splits in one file: keep only days listed for this split.
    if dataset != "batch":
        days = {d for a, b in zip(pd.to_datetime(listed.start), pd.to_datetime(listed.end))
                for d in pd.date_range(a.normalize(), b.normalize())}
        out = out[out.timestamp.dt.normalize().isin(days)]
    return out.drop_duplicates("timestamp").sort_values("timestamp").assign(sensor_id="target").reset_index(drop=True)


def build(segment, defect):
    """Return clean table, calibration table and sensor metadata for one segment."""
    d = prepared.load_segment(segment)
    time = _clock(d.time, segment.dataset)
    sensors = {"target": d.value}
    sensors.update({c: d[c] for c in d if c.startswith("neighbour_")})
    if defect == "missing_mar":
        v = prepared._table(segment.dataset, "values")
        t = prepared.TIME[segment.dataset]
        if segment.dataset in prepared.UNIT:
            v = v[v[prepared.UNIT[segment.dataset]].astype(str) == segment.unit]
        cause = v.drop_duplicates(t).set_index(t)[cause_column(segment)].reindex(d.time.to_numpy())
        sensors["cause"] = pd.Series(cause.to_numpy(dtype=float))
    clean = pd.concat([pd.DataFrame({"timestamp": time, "sensor_id": name, "value": x.astype(float),
                                     "scorable": (d.mark == 0) if name == "target" else True})
                       for name, x in sensors.items()], ignore_index=True)
    own = calibration(segment.dataset, segment.unit, segment.channel, segment.split)
    training = pd.concat([own] + [clean.loc[clean.sensor_id == name, ["timestamp", "sensor_id", "value"]]
                                  for name in sensors if name != "target"], ignore_index=True)
    metadata = {"target": {"timezone": ZONE.get(segment.dataset, "Europe/Zurich")}}
    return clean, training, metadata


def inject(segment, defect, severity=0.5, seed=23, *, strength=None, length=None, duration=None, **request):
    """severity, strength and length lie in [0, 1]; duration is a number of readings."""
    family, subtype, params = PLAN[defect]
    params = {**params, **request.pop("params", {})}
    if defect == "missing_mar":
        params["cause_channel"] = "cause"
    item = {"family": family, "severity": severity, "params": params, **request}
    if subtype:
        item["subtype"] = subtype
    if strength is not None:
        item["severity_magnitude"] = strength
    if length is not None:
        item["severity_duration"] = length
    if duration is not None:
        item.update(duration=int(duration), duration_unit="samples")
    if (defect.startswith("missing_") or defect == "time_duplicate") and "duration" not in item:
        # These act over 300 readings, or over the whole segment when it is shorter.
        item.update(duration=int(min(300, segment.n)), duration_unit="samples")
    schedule = {"channels": ["target"], "max_attempts": 200, **item.get("schedule", {})}
    if defect.endswith("whole_window"):
        schedule["persistence"] = "whole_channel"
    item["schedule"] = schedule
    clean, training, metadata = build(segment, defect)
    injector = DefectInjector(CONFIG, metadata=metadata, seed=seed)
    request = Request.resolve(injector.config.settings, item)
    if defect != "drift" or request.params["end_mode"] != "continue":
        return injector.inject(clean, [item], training_df=training)
    # A drift does not repair itself. The series therefore ends where the drift is largest.
    times = clean.timestamp[clean.sensor_id == "target"].to_numpy()
    size = int(request.duration)
    if size > len(times):
        raise ValueError(f"a drift of {size} readings does not fit in a segment of {len(times)}")
    rng = np.random.default_rng(seed)
    for _ in range(50):
        end = int(rng.integers(min(size + 1, len(times)), len(times) + 1))
        schedule["onset_index"] = end - size
        result = injector.inject(clean[clean.timestamp <= times[end - 1]], [item], training_df=training)
        if result.episodes:
            break
    return result


def plot(result, segment, defect, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    clean = result.clean[result.clean.sensor_id == "target"]
    bad = result.corrupted[result.corrupted.sensor_id == "target"].sort_values("timestamp")
    fig, ax = plt.subplots(figsize=(10, 3.2), layout="constrained")
    ax.plot(clean.timestamp, clean.value, color="#9a9a9a", lw=1, label="recorded")
    ax.plot(bad.timestamp, bad.value, color="#c2410c", lw=1, label="after injection")
    for e in result.episodes:
        ax.axvspan(e["onset"] and pd.Timestamp(e["onset"]), pd.Timestamp(e["end"]), color="#c2410c", alpha=.1)
    ax.set_title(f"{segment.dataset} {segment.channel}: {defect}", loc="left")
    ax.legend(frameon=False, ncols=2)
    fig.savefig(path, dpi=120)
    plt.close(fig)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("dataset", nargs="?", choices=list(prepared.TIME))
    a.add_argument("defect", nargs="?", choices=list(PLAN))
    a.add_argument("--severity", type=float, default=.5)
    a.add_argument("--strength", type=float, help="0 to 1; default: the severity")
    a.add_argument("--length", type=float, help="0 to 1; default: the severity")
    a.add_argument("--duration", type=int, help="exact length in readings")
    a.add_argument("--seed", type=int, default=23)
    a.add_argument("--split", choices=("dev", "test"), default="dev")
    a.add_argument("--segment", help="segment_id; default: a random allowed one")
    a.add_argument("--plot", type=Path)
    a.add_argument("--out", type=Path, help="new folder for observations and ground truth")
    a.add_argument("--check", action="store_true")
    o = a.parse_args()
    if o.check:
        return check(o)
    if not o.dataset or not o.defect:
        a.error("give a dataset and a defect, or --check")
    s = prepared.segments("long" if o.defect in LONG else "short", o.dataset, o.defect, o.split)
    if o.segment:
        s = s[s.segment_id == o.segment]
    if s.empty:
        a.error(f"no {o.split} segment of {o.dataset} allows {o.defect}")
    s = s.sample(1, random_state=o.seed).iloc[0]
    r = inject(s, o.defect, o.severity, o.seed, strength=o.strength, length=o.length, duration=o.duration)
    print(s.segment_id, s.unit, s.channel, "->", f"{len(r.episodes)} episode(s), {len(r.masks)} readings changed",
          [f.reason for f in r.failures] or "")
    if o.plot and r.episodes:
        plot(r, s, o.defect, o.plot)
    if o.out:
        r.write(o.out)
    return 0 if r.episodes else 2


def check(o, tries=6):
    """Small trial on development data: not a benchmark run, and nothing is written."""
    failed = 0
    for dataset in ([o.dataset] if o.dataset else prepared.TIME):
        for defect in PLAN:
            s = prepared.segments("long" if defect in LONG else "short", dataset, defect, o.split)
            if s.empty:
                continue
            s = s.sample(min(tries, len(s)), random_state=o.seed)
            why, good = [], 0
            for k, (_, row) in enumerate(s.iterrows()):
                r = inject(row, defect, o.severity, o.seed + k)
                good += bool(r.episodes)
                why += [f.reason for f in r.failures]
            failed += not good
            print(f"{dataset:12s} {defect:22s} {good}/{len(s)}", ", ".join(sorted(set(why))), flush=True)
    return 2 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
