# Analysis, results and reproduction

## Main checks

**Pairing raw and accepted files.** Eye2Sky: 497,359 of 525,600 minutes are finite, unflagged and equal on all six channels. Utrecht: 160.1 million cells are equal in both files. Of these, 123.6 million are positive and the rest are zero. No interpolation was found: straight stretches cover 0.05 % of positive cells, and none exceeds 11 minutes.

**Eye2Sky against a second station.** OLWIN stands on the same roof with different instruments.

| Channel | Difference | Reading |
|---|---|---|
| GHI | −1.3 % (months: −2.7 to +0.9 %) | Good. The seasonal pattern cannot be separated from drift with one year |
| DNI, DHI | −0.7 %, +1.4 % | Good |
| Temperature | 0.0 K every month | Good. The two sensors are different models since 13 April 2022 |
| Humidity | +6.1 %RH, rising | Not usable as a level |
| Clock | 0.02 min | Good. Artificial shifts of 1 and 5 minutes were recovered |

![Eye2Sky against the second station](figures/fig1_eye2sky_vs_reference_station.png)

The clocks of both stations use the same server. A separate test against sunrise and sunset puts the absolute clock within about 2 minutes.

**Batch: interpolation without a mark.**

![Batch problems](figures/fig4_batch_hidden_problems.png)

Left: in three of the four ethanol runs, more than half of the rows are exact midpoints of their neighbours and carry no mark. Right: PDI701 should read near zero before heating. Its reading depends on pressure, and one run starts at 5 mbar.

**Intel clocks.**

![Intel clock delay](figures/fig3_intel_clock_disturbance.png)

**SensorScope against MeteoSwiss.** Drift is corrected for temperature, wind and humidity.

![SensorScope drift](figures/fig2_sensorscope_native_drift.png)

**Utrecht clocks and gain.** Mid-generation time follows the roof direction as expected: a south-facing roof peaks 0.1 minutes from solar noon, and none of the 147 systems that could be tested is more than 9 minutes off. Relative drift is under 1 % per year with low scatter in 43 systems.

**Can the defect be seen at all?** For every sensor and window length we drew random placements and applied the protocol's own acceptance rules. We also counted how often nature produces the same shape.

![Stuck values need long windows](figures/fig5_stuck_needs_longer_windows.png)

**Does our injector leave a trace?** Yes. Eye2Sky temperature, severity 0.8, share of cells off the 0.1 grid:

| Defect | Cells changed | Off grid, changed | Off grid, untouched |
|---|---|---|---|
| Spike, glitch, global burst, bias, drift, scaling | 1 to 85 | 100 % | 0 % |
| Stuck, saturation | 587, 42 | 0 % | 0 % |
| Noise | **0**: the noise scale is zero | – | 0 % |

## How sure are the tests?

A test that finds nothing is only useful if it can find something. We planted known errors:

| Test | Planted | Recovered |
|---|---|---|
| Eye2Sky clock against OLWIN | 1; 5 min | 1.02; 5.02 min |
| Eye2Sky clock against twilight | 2; 5; 10 min | about 2; 5; 10 min |
| Utrecht gain drift | 2; 5 % per year | 2.0; 4.9 % |
| Utrecht clock step | 10.5; 60 min | 7.5; 32 min. **Only half to two thirds** |

The Utrecht step test is therefore weak. It rules out lasting steps above roughly 20 minutes, not smaller or short ones.

## Failures and limits

- **An error of ours, corrected.** Our first interpolation test on the batch data required all sensors to be collinear. FYI702 is noise in the ethanol runs and hid the problem. A researcher's check contradicted us, and a corrected test confirmed them.
- The PVGIS solar service returned unusable pages. Three weather-service files were empty.
- One early Eye2Sky clock test chose bad winter days. Its output `eye_clear_day_clock.csv` is kept but not used.
- `bat_startup_known_inputs.csv` is empty of results because its filter matched nothing. `bat_05` replaced it.
- `bat_collinearity.csv` is the flawed test. Use `bat_run_audit.csv`.
- Feasibility rates for batch sensors include the two ethanol runs that were excluded later. They are 2 of 37 runs and medians were used.
- The boiling-point check on T709 and the Intel sensor identification come from the notes and were not re-run.
- Some rates come from 600 random draws or fewer per sensor. Read them as ±4 points.
- PDF pages could not be rendered here, so some formulas were read as text only.

## Rebuild

Python 3 with pandas, numpy, scipy, pyarrow, h5py, matplotlib, PyYAML. Run from the repository root. `S` is a working folder for converted data and downloads.

| Step | Command (after `python -I dataset_preparation/scripts/`) |
|---|---|
| Convert | `utr_01_to_parquet.py`, `eye_01_provenance.py`, `bat_01_load_grid.py`, `int_01_audit.py`, `ssc_01_audit.py` |
| References | `ref_00_download.py` (weather services). OLWIN: Zenodo record 12804613, unpacked to `S/eye2sky_dl/olwin`. Batch labels: record 25055495, module 00 |
| Eye2Sky | `eye_02` to `eye_06` |
| Utrecht | `utr_02` to `utr_06` |
| Batch | `bat_04` to `bat_07` |
| Wireless sensors | `ssc_02_drift_partial.py S`, `wsn_02_verify_native_defects.py S` |
| Feasibility | `compat_run.py S <ds>`, `compat_summary.py`, `compat_wref.py S <ds>`, `leak_01_precision.py S` |
| Masks | `make_masks.py S <ds>`, `make_splits.py`, `native_06_fragmentation.py S <ds>`, `make_windows.py S <ds>` |
| Prepared data | `prepare_01_build.py S <ds>`, `prepare_02_utrecht_companions.py`, `prepare_03_check.py <ds>`, `prepare_04_plots.py <ds>` |
| Tables, contexts, figures | `make_registers.py`, `make_eligibility.py`, `make_coverage.py`, `make_context.py`, `make_figures.py S` |
| Consistency check | `validate.py` |

`<ds>` is `eye`, `utr`, `bat`, `int` or `ssc`. The first lines of each script name its exact arguments. For Utrecht, `make_masks.py S utr k 4` runs in four parts (k = 0 to 3), which are then merged with the stability class into `utr_eligible_days.csv`.

The converted data and downloads are in a temporary folder and will be lost. Everything needed for the conclusions is in `test_results/`, `exclusions_and_splits/` and `defect_suitability/`.
