# Scripts

> **Active raw rebuild:** `python dataset_preparation/scripts/rebuild_phase1.py`. See [pipeline documentation](../pipeline/README.md). The original `prepare_*`, `make_segments.py` and `plan_pilot_splits.py` produce legacy diagnostic snapshots/indexes, not the current verified pilot.


Run every script from the project root. Most need the original datasets, which stay local.

| Name starts with | What it does |
|---|---|
| `eye_`, `utr_`, `bat_`, `int_`, `ssc_` | Tests one dataset: Eye2Sky, Utrecht, batch distillation, Intel, SensorScope |
| `wsn_` | Tests Intel and SensorScope together |
| `native_` | Looks for defects, jumps and gaps already in the data |
| `mar_`, `events_`, `leak_`, `ref_`, `verify_` | Causes of gaps, solar eclipses, injected values that are too easy to spot, weather-station downloads, re-check of claims |
| `compat` | Tries the defect formulas on small samples |
| `make_` | Writes a list, table, figure or context file |
| `prepare_` | Builds and checks `data_for_injection/` |
| `check_segments.py`, `validate.py` | Final checks |

The short codes `eye`, `utr`, `bat`, `int` and `ssc` are also the arguments of these scripts.
