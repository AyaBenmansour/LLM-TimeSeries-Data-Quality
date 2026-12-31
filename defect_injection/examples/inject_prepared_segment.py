"""Inject one defect into one prepared segment. Run from defect_injection/.

    python examples/inject_prepared_segment.py eye2sky drift            # one random development segment
    python examples/inject_prepared_segment.py batch missing_mar --severity 0.8 --plot out.png
    python examples/inject_prepared_segment.py eye2sky bias --strength 1 --length 0    # strong but short
    python examples/inject_prepared_segment.py eye2sky bias --duration 120             # exactly 120 readings
    python examples/inject_prepared_segment.py --check                  # every allowed defect once per dataset

--severity (0 mild to 1 strong) sets strength and length together. --strength and --length
set them separately on the same scale, and --duration gives the length in readings.

Development segments are diagnostic examples, not benchmark training/test sets.
Test requires a separate training reference. Defect names are the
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
from tsdq.pilot import observation_blocks, validate_training_reference
from tsdq.missingness import PATTERNS, RATE_MODES  # noqa: E402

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


@functools.lru_cache(maxsize=40)
def _sensorscope_raw(node):
    """Context columns have no prepared marks: verify provenance against original records."""
    path = ROOT / "phase1_datasets/sensorscope/data/raw" / f"stbernard-meteo-{node}.txt"
    if not path.is_file():
        raise ValueError(f"original SensorScope file required to verify unmarked MAR drivers: {path.name}")
    names = "id Y M D h m s ep temperature Ts sol RH soil wm rain ws wd".split()
    raw = pd.read_csv(path, sep=r"\s+", header=None, names=names, dtype=str, on_bad_lines="skip")
    raw = raw.apply(pd.to_numeric, errors="coerce")
    raw["time_local"] = pd.to_datetime(dict(year=raw.Y, month=raw.M, day=raw.D,
                                             hour=raw.h, minute=raw.m, second=raw.s), errors="coerce")
    return raw.dropna(subset=["time_local"]).drop_duplicates("time_local", keep=False).set_index("time_local")


def _driver_marks(segment, v, m, column):
    if column in m:
        return m.loc[v.index, column].to_numpy()
    if segment.dataset != "sensorscope":
        raise ValueError(f"no prepared quality marks for MAR driver {column!r}")
    fields = {"surface_temperature": "Ts", "solar_radiation": "sol", "humidity": "RH",
              "wind_speed": "ws", "wind_direction": "wd"}
    if column not in fields:
        raise ValueError(f"no verified original SensorScope context column for {column!r}")
    raw = _sensorscope_raw(segment.unit)[fields[column]].reindex(v.time_local).to_numpy(dtype=float)
    value = v[column].to_numpy(dtype=float)
    # Accept only exact-time original observations, with a small numerical tolerance,
    # at target records that the prepared checker accepted. This verifies provenance,
    # not calibration or physical driver causality.
    observed = np.isfinite(raw) & np.isfinite(value) & np.isclose(raw, value, rtol=0, atol=1e-6)
    observed &= m.loc[v.index, "temperature"].eq(0).to_numpy()
    return np.where(observed, 0, 2)


@functools.lru_cache(maxsize=32)
def calibration(dataset, unit, channel, split, pilot=False):
    """Development-only diagnostic reference. Never learn fences from the test split."""
    if split not in ("dev", "train"):
        raise ValueError("held-out examples require a separately prepared training reference")
    time = prepared.TIME[dataset]
    column = unit if dataset == "utrecht" else channel
    years = (("2014","2015","2016","2017") if pilot else ("2014","2015")) if dataset == "utrecht" else (None,)
    parts = []
    for year in years:
        v, m = prepared._table(dataset, "values", year), prepared._table(dataset, "marks", year)
        keep = (m[column] == 0).to_numpy()
        if dataset in prepared.UNIT:
            keep = keep & (v[prepared.UNIT[dataset]].astype(str) == unit).to_numpy()
        parts.append(pd.DataFrame({"timestamp": _clock(v.loc[keep, time], dataset), "value": v.loc[keep, column]}))
    out = pd.concat(parts).astype({"value": float})
    listed = pd.concat([prepared.segments(u, dataset, split=split, pilot=pilot) for u in ("long", "short")])
    listed = listed[(listed.unit == unit) & (listed.channel == channel)]
    # Eye2Sky, Intel and SensorScope hold both splits in one file: keep only days listed for this split.
    if dataset != "batch":
        # Keep exactly the listed intervals, not whole days (which may contain
        # reserved genuine events). Merge with a difference array for efficiency.
        out = out.sort_values("timestamp")
        t = out.timestamp.to_numpy()
        edges = np.zeros(len(out)+1, dtype=np.int64)
        np.add.at(edges, np.searchsorted(t, pd.to_datetime(listed.start)), 1)
        np.add.at(edges, np.searchsorted(t, pd.to_datetime(listed.end), side="right"), -1)
        out = out[np.cumsum(edges[:-1]) > 0]
    return out.drop_duplicates("timestamp").sort_values("timestamp").assign(sensor_id="target").reset_index(drop=True)


def build(segment, defect, *, driver_column=None, training_reference=None, pilot=False):
    """Return clean table, calibration table and sensor metadata for one segment."""
    if segment.split not in ("dev","train") and training_reference is None:
        raise ValueError("test/validation requires an external, training-only reference")
    d = prepared.load_segment(segment, pilot=pilot)
    time = _clock(d.time, segment.dataset)
    sensors = {"target": d.value}
    sensors.update({c: d[c] for c in d if c.startswith("neighbour_")})
    scorable = {"target": d.mark == 0}
    if defect == "missing_mar":
        v = prepared._table(segment.dataset, "values")
        m = prepared._table(segment.dataset, "marks")
        t = prepared.TIME[segment.dataset]
        column = driver_column or cause_column(segment)
        if column is None or column == segment.channel or column not in v:
            raise ValueError("choose a distinct, measured MAR driver column from the prepared dataset")
        # Values and marks have identical row order. Keep the published value as
        # context, but never use a rejected, rebuilt or absent driver as evidence.
        if segment.dataset in prepared.UNIT:
            v = v[v[prepared.UNIT[segment.dataset]].astype(str) == segment.unit]
        v = v.assign(_driver_mark=_driver_marks(segment, v, m, column))
        cause = v.drop_duplicates(t).set_index(t)[[column, "_driver_mark"]].reindex(d.time.to_numpy())
        sensors["cause"] = pd.Series(cause[column].to_numpy(dtype=float))
        scorable["cause"] = pd.Series(cause["_driver_mark"].eq(0).to_numpy())
    clean = pd.concat([pd.DataFrame({"timestamp": time, "sensor_id": name, "value": x.astype(float),
                                     "scorable": scorable.get(name, True)})
                       for name, x in sensors.items()], ignore_index=True)
    if training_reference is None:
        own = calibration(segment.dataset, segment.unit, segment.channel, segment.split, pilot)
        training = pd.concat([own] + [clean.loc[clean.sensor_id == name, ["timestamp", "sensor_id", "value"]]
                                      for name in sensors if name != "target"], ignore_index=True)
    else:
        training = training_reference.copy()
        if segment.split not in ("dev", "train"):
            # Prevent exact test rows from being used as the reference. Source
            # group provenance must additionally be validated by the pilot manifest.
            if not {"timestamp", "sensor_id", "value"} <= set(training.columns):
                raise ValueError("training reference needs timestamp, sensor_id and value")
            training["timestamp"] = pd.to_datetime(training.timestamp)
            if pilot:
                # Batch time-of-day and separate Utrecht systems can share
                # timestamp/value pairs. Verify declared source groups instead.
                allocation = pd.read_csv(ROOT/"dataset_preparation/exclusions_and_splits/pilot_splits.csv")
                validate_training_reference(training, allocation, segment.dataset)
            elif segment.dataset not in ("batch", "utrecht") and training.timestamp.isin(clean.timestamp).any():
                raise ValueError("external reference overlaps held-out time coordinates")
    metadata = {"target": {"timezone": ZONE.get(segment.dataset, "Europe/Zurich")}}
    return clean, training, metadata


def inject(segment, defect, severity=0.5, seed=23, *, strength=None, length=None, duration=None, driver_column=None, block_hours=24, training_reference=None, pilot=False, **request):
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
    clean, training, metadata = build(segment, defect, driver_column=driver_column, training_reference=training_reference, pilot=pilot)
    injector = DefectInjector(CONFIG, metadata=metadata, seed=seed)
    request = Request.resolve(injector.config.settings, item)
    if defect != "drift" or request.params["end_mode"] != "continue":
        return injector.inject(clean, [item], training_df=training)
    # Choose an independent observation block before placement. A continuing
    # drift ends at its already-defined observation boundary, not a fake repair.
    times = clean.timestamp[clean.sensor_id == "target"].to_numpy()
    size = int(request.duration)
    blocks = [(a,b) for a,b in observation_blocks(times, hours=block_hours) if b-a >= size+1]
    if not blocks:
        raise ValueError(f"no pre-defined block contains a {size}-reading ramp plus preceding context")
    rng = np.random.default_rng(seed)
    for k in rng.permutation(len(blocks)):
        lo, end = blocks[k]
        schedule["onset_index"] = end - lo - size
        block = clean[(clean.timestamp >= times[lo]) & (clean.timestamp <= times[end-1])]
        result = injector.inject(block, [item], training_df=training)
        result.manifest["observation_block"] = {"source_segment": str(segment.segment_id),
                                               "start": str(times[lo]), "end": str(times[end-1]),
                                               "boundary": "predefined observation block; no repair inferred",
                                               "hours": block_hours}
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
    a.add_argument("--pattern", choices=PATTERNS, help="temporal pattern for missing_mcar/mar/mnar")
    a.add_argument("--rate-mode", choices=RATE_MODES, help="exact_count, expected_rate, or auto (default)")
    a.add_argument("--target-fraction", type=float, help="desired fraction of eligible target readings to mask")
    a.add_argument("--rate-tolerance", type=float, help="optional absolute tolerance for expected-rate sampling")
    a.add_argument("--driver-column", help="explicit observed driver for the missing_mar example")
    a.add_argument("--mnar-side", choices=("upper", "lower", "extreme"), help="soft MNAR dependency")
    a.add_argument("--seed", type=int, default=23)
    a.add_argument("--pilot", action="store_true", help="use separate three-way pilot segment lists")
    a.add_argument("--split", choices=("dev", "train", "validation", "test"), default=None)
    a.add_argument("--target-channel", help="user-selected target channel")
    a.add_argument("--target-unit", help="user-selected node, station, system or run")
    a.add_argument("--block-hours", type=float, default=24, help="independent bounded drift example, selected before placement")
    a.add_argument("--training-reference", type=Path, help="separate training-only CSV or Parquet; required for test")
    a.add_argument("--segment", help="segment_id; default: a random allowed one")
    a.add_argument("--plot", type=Path)
    a.add_argument("--out", type=Path, help="new folder for observations and ground truth")
    a.add_argument("--check", action="store_true")
    o = a.parse_args()
    o.split = o.split or ("train" if o.pilot else "dev")
    if o.split in ("train","validation") and not o.pilot or o.pilot and o.split=="dev":
        a.error("train/validation require --pilot; dev is only the legacy diagnostic")
    if o.split in ("test","validation") and not o.training_reference:
        a.error("held-out split requires --training-reference; do not fit on evaluation data")
    o.training = (pd.read_parquet(o.training_reference) if o.training_reference.suffix == ".parquet"
                  else pd.read_csv(o.training_reference)) if o.training_reference else None
    if o.check:
        return check(o)
    if not o.dataset or not o.defect:
        a.error("give a dataset and a defect, or --check")
    if (o.pattern or o.rate_mode or o.target_fraction is not None or o.rate_tolerance is not None) and not o.defect.startswith("missing_"):
        a.error("--pattern, --rate-mode, --target-fraction and --rate-tolerance are only for missingness mechanisms")
    if o.driver_column and o.defect != "missing_mar":
        a.error("--driver-column requires missing_mar")
    if o.mnar_side and o.defect != "missing_mnar":
        a.error("--mnar-side requires missing_mnar")
    s = prepared.segments("long" if o.defect in LONG else "short", o.dataset, o.defect, o.split, pilot=o.pilot)
    if o.target_channel:
        s = s[s.channel == o.target_channel]
    elif o.pilot and o.dataset == "eye2sky":
        s = s[s.channel.isin(["T", "DHI"])]
    if o.target_unit:
        s = s[s.unit == o.target_unit]
    if o.segment:
        s = s[s.segment_id == o.segment]
    if s.empty:
        a.error(f"no {o.split} segment of {o.dataset} allows {o.defect}")
    s = s.sample(1, random_state=o.seed).iloc[0]
    params = {}
    if o.pattern:
        params["pattern"] = o.pattern
    if o.mnar_side:
        params["side"] = o.mnar_side
    for name in ("rate_mode", "target_fraction", "rate_tolerance"):
        value = getattr(o, name)
        if value is not None:
            params[name] = value
    r = inject(s, o.defect, o.severity, o.seed, strength=o.strength, length=o.length, duration=o.duration,
               driver_column=o.driver_column, params=params, block_hours=o.block_hours, training_reference=o.training, pilot=o.pilot)
    print(s.segment_id, s.unit, s.channel, "->", f"{len(r.episodes)} episode(s), {len(r.masks)} readings changed",
          [f.reason for f in r.failures] or "")
    if o.defect.startswith("missing_") and r.episodes:
        detail = r.episodes[0]["channel_details"]["target"]
        d, p = detail["achieved"], detail["parameters"]
        print(f"{p['rate_mode']}: requested {p['target_fraction']:.2%}; achieved {d['missing_fraction_eligible']:.2%} "
              f"({d['missing_count']}/{d['eligible_count']} eligible readings; rounded target {d['target_missing_count']})")
    if o.plot and r.episodes:
        plot(r, s, o.defect, o.plot)
    if o.out:
        r.write(o.out)
    return 0 if r.episodes else 2


def check(o, tries=6):
    """Small trial on development data: not a benchmark run, and nothing is written."""
    failed = 0
    if o.pilot:
        tries = 3
    for dataset in ([o.dataset] if o.dataset else prepared.TIME):
        for defect in PLAN:
            s = prepared.segments("long" if defect in LONG else "short", dataset, defect, o.split, pilot=o.pilot)
            if o.target_channel:
                s = s[s.channel==o.target_channel]
            elif o.pilot and dataset=="eye2sky":
                s = s[s.channel.isin(["T","DHI"])]
            if o.target_unit:
                s = s[s.unit==o.target_unit]
            if s.empty:
                continue
            s = s.sample(min(tries, len(s)), random_state=o.seed)
            why, good = [], 0
            for k, (_, row) in enumerate(s.iterrows()):
                r = inject(row, defect, o.severity, o.seed + k, block_hours=o.block_hours, training_reference=o.training, pilot=o.pilot)
                good += bool(r.episodes)
                why += [f.reason for f in r.failures]
            failed += not good
            print(f"{dataset:12s} {defect:22s} {good}/{len(s)}", ", ".join(sorted(set(why))), flush=True)
    return 2 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
