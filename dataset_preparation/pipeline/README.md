# Rebuilt Phase 1 preparation

The active pipeline reads the original local datasets and produces a separate
derived archive. It does not change the raw source, the December 25 shared
snapshots, or the legacy segment indexes.

Run from repository root:

```powershell
python dataset_preparation/scripts/rebuild_phase1.py
python defect_injection/scripts/run_phase1_pilot.py
python defect_injection/scripts/verify_phase1_pilot.py
```

The rebuild requires a new or empty output directory. Use `--out` to choose
another directory, or `--regions-only` to regenerate indexes from an already
rebuilt archive. The injection and verification scripts accept `--source` and
`--out`. The injector refuses an existing nonempty results directory.

## Architecture

- `raw_adapters.py`: original timestamp, original row identifiers, publisher
  versions, flags, sensor/actuator context, station companion.
- `utrecht.py`: chunked original/filtered CSV alignment for the 43 selected
  systems, including nights and before/after installation values.
- `common.py`: shared source-order clock logic from the checker, canonical
  duplicate policy, availability states, output and source fingerprints.
- `regions.py`: indivisible group allocation, training-only gap policy,
  held-out event controls and independent bounded pilot blocks.

## Derived data

`data_for_injection/rebuilt/` is generated locally, not committed:

| File | Role |
|---|---|
| `<dataset>/*.parquet` | Canonical source records; raw/flag fields where supplied |
| `source_index.csv`, `utrecht_index.csv` | Maps source units and selected channels to files |
| `sources.json`, `utrecht_sources.json`, `source_sha256.json` | Scope, source size/time and content fingerprints |
| `splits.csv` | Train/validation/test allocation by independent source group |
| `gap_policy.csv` | Training-only positive gap counts and proposed thresholds |
| `regions.parquet` | Per-channel regions retaining internal gaps; not LLM windows |
| `pilot_blocks.csv` | Separate bounded injection support, at most 900 nominal observation slots or 24 hours |
| `event_controls.csv` | Documented event intervals and the Intel clock-disturbance audit stratum |
| `utrecht_status.csv` | Per-system source status counts |

Column `m__<channel>`: 0 recorded and accepted for reference; 1 publisher
reconstruction; 2 unavailable for reference (not automatically defective);
3 missing; 9 outside the documented recording period. A finite value with
status 2 remains in the archive but is represented as unavailable in the
pilot model view. Status 1 is available to bias/drift/scaling but cannot be
scored as a known physical original. Night is not a rejection status.
Native unknowns are not synthetic labels.

`timestamp` is the normalized coordinate; `wall_time` retains the source
civil/recorded time. Intel's coordinate is epoch × 30 seconds, not an absolute
1970 measurement date. `period` distinguishes clock resets. Duplicate
conflicts are per channel and are not combined by averaging. The canonical
view retains a representative source row and multiplicity; the original
source retains all copies.

The scope is the five Phase 1 dataset selections, not an expansion to all
stations, systems, operating conditions and collection weeks. See the
[pilot results report](../reports/PHASE1_REBUILD_AND_PILOT.md) for measured
results and limitations.
