# Prepared data, before any injection

> **Current pipeline (30 December 2026):** this page describes the December 25 legacy shared snapshot. For the raw-derived archive, current region indexes and verified pilot, use the [new preparation pipeline](../pipeline/README.md) and [pilot report](../reports/PHASE1_REBUILD_AND_PILOT.md). The existing snapshot and pilot segment CSVs below are retained for reproducibility, not used by the verified run.


25 December 2026. Every reading of the five datasets, with a mark that says whether it was recorded, interpolated, rejected or missing. Nothing was injected and the original files were only read.

**All 63 checks against the original files pass.** Five places need a decision or a look ([places_to_review.csv](places_to_review.csv)).

## How to use it

Run `python dataset_preparation/data_for_injection/load_segments.py` to test the files, then see the example at its top. It gives any segment with its marks and neighbours. Sources and licences: [DATA_SOURCES.md](DATA_SOURCES.md).

## What is here

| File | Content | May the LLM see it? |
|---|---|---|
| `<dataset>/values.parquet` | Times, readings, neighbouring sensors | Only windows taken from it, without file names or exact dates |
| `<dataset>/marks.parquet` | One mark per reading, same rows | **Never** |
| `utrecht/` | Utrecht for sharing: the 43 systems used by the segments, daylight only, one file per year. Same values, 163 MB instead of 1.2 GB | As above |
| `neighbours_<dataset>.csv` | Which neighbours go with which sensor, and how large a drift must be to stand out | No |
| `marks_summary_<dataset>.csv` | How many readings were marked, and why | No |
| `checks_<dataset>.csv` | Each check and its result | No |
| `windows_with_neighbours_<dataset>.csv` | Windows of 300 readings whose first neighbour is at least 80 % present | No |
| `segments_long.csv`, `segments_short.csv` | Pieces of data where defects may be injected | No |
| `segments_summary.csv` | Number of segments per defect, dataset and split | No |
| `plots/` | Three review plots per dataset | No |

| Mark | Meaning | Inject into it? | Score it? |
|---|---|---|---|
| 0 | Recorded and accepted | Yes | Yes, if we changed it |
| 1 | Interpolated by the publisher | Drift, bias and scaling pass over it | No |
| 2 | Rejected: fault code, failed check, repaired by hand, removed by the publisher, wrong clock | No, windows split here | No |
| 3 | Missing | No | No |
| 4 | Night, not used (sun below 10°, sunlight and solar power only) | No | No |
| 9 | Before the first or after the last record | No | No |

"Rejected" does not always mean wrong. In Utrecht, the publisher also removed readings that look normal, often around long gaps. We leave them out because the publisher did not accept them. Rejected readings keep their recorded value in the values file.

## What was marked

| Dataset | Recorded | Interpolated | Rejected | Missing |
|---|---|---|---|---|
| Eye2Sky, 6 sensors | 1,793,752 | 841 | 51,545, of which 41,333 are humidity stuck at 100 % | 31,298 |
| Batch, 36 runs, 18 sensors | 3,639,211 | 78,570 | 162,191, nearly all flow readings disturbed by bubbles | 0 |
| Intel, 10 motes, 4 sensors | 423,552 | 0 | 70,632: the whole of 2 March 2004, when the clocks fell behind | 94,984 records without a row |
| SensorScope temperature, 10 nodes | 78,010 | 0 | 3,343, of which 3,171 are the whole of node 9 | 903 records without a row |
| Utrecht, 175 systems, daylight | 106,989,613 | 0 | 6,248,710 | 16,704,949 |

Both batch runs with ethanol are left out: more than half of their rows were interpolated, in one run without a mark.

## What was checked

- **Values.** Every value was compared with the original file (Intel and SensorScope: every value marked as recorded). Utrecht is too large, so 800 random rows were compared (140,000 readings). No difference.
- **Times.** In order. The 46 near-duplicate SensorScope records are marked as rejected. Eye2Sky and Utrecht use UTC, Intel and SensorScope local time, batch the time of day.
- **Units.** All recorded values are physically possible. T701 reads 262 to 499 °C because it is a heating element.
- **Eye2Sky consistency.** Global sunlight equals direct plus diffuse within 0.1 W/m² (median). Temperature follows the second station with a correlation of 0.9996.
- **Window lists.** No stretch in `exclusions_and_splits/short_*` or `exclusions_and_splits/long_*` contains a rejected reading.

A check of this kind cannot show that a sensor is well calibrated.

## Neighbours

| Dataset | Neighbours | Good enough for drift? |
|---|---|---|
| Eye2Sky | Same sensor at the second station | Yes for temperature, GHI, DNI, DHI. Weak for tilted sunlight and humidity |
| Batch | Two other temperatures of the same run | Yes for T702, T703, T704, T706, T708; medium for T709. Weak for all others |
| Utrecht | Three systems that follow it best, for the 43 stable systems | Only for drifts above 8 to 39 % of peak power, depending on the system. ID001 has none |
| Intel | Two other motes | Only for large drifts; weak for mote 45 |
| SensorScope | Two other nodes. Nodes 15 and 20 are avoided because they read warm on some days | Only for drifts of about 1 to 3 °C or more |

Neighbours are often absent. Of the windows of 300 readings in the long list, the first neighbour is present in 4,733 of 4,796 (Eye2Sky), 119 of 138 (Intel), 167 of 233 (SensorScope) and 56,919 of 64,624 (Utrecht, the 42 stable systems with neighbours). In batch, all sensors are recorded together.

## Segments

**Rules per dataset: [SEGMENT_RULES.md](SEGMENT_RULES.md).** A segment is a long piece of good data where a defect may be injected later. It is **not** the window shown to the LLM: windows are cut afterwards, in any way we like.

| Dataset | For drift, bias, scaling: development / test | For all other defects: development / test |
|---|---|---|
| Eye2Sky | 396 / 701 | 651 / 1,190 |
| Batch | 142 / 315 | 6,418 / 11,096 |
| Utrecht, 42 systems | 7,005 / 12,878 | 9,879 / 14,365 |
| Intel | 7 / 15, bias only | 54 / 107 |
| SensorScope | 3 / 19 | 8 / 40 |

- **Length.** At least 300 readings in the first list and 100 in the second. The longest has 20,489.
- **Split.** Segments are cut at the borders between development and test, and never overlap within a list. The two lists cover the same data, so one place must not be used twice.
- **Held-out events** (eclipses, the July 2022 heat) are removed.
- **`defects`** names what may be injected in each segment. It follows the verdict table and the rules per sensor. Drift needs a neighbour present for at least 80 % of the segment.
- **Still to respect when placing a defect:** a calm sky for noise, glitches, contextual bursts and bias on sunlight and solar power; no defect on a listed unexplained place of the same family. Each segment gives the number of such places.
- **Weak spot.** Drift has no development segment in SensorScope: no chosen neighbour was recording yet. Drift is developed on Eye2Sky, batch and Utrecht, and SensorScope can only be used to test it.

The list was checked separately and everything passes (`scripts/check_segments.py`): splits, overlaps, lengths, held-out events and marks. For Utrecht, the marks were read again for 10 systems.

## Plots to review

The windows were drawn at random, not chosen by hand.

| Dataset | Share recorded | Random windows with neighbours | Marked places |
|---|---|---|---|
| Eye2Sky | [plot](plots/eye2sky_1_coverage.png) | [plot](plots/eye2sky_2_windows.png) | [plot](plots/eye2sky_3_marks.png) |
| Batch | [plot](plots/batch_1_coverage.png) | [plot](plots/batch_2_windows.png) | [plot](plots/batch_3_marks.png) |
| Intel | [plot](plots/intel_1_coverage.png) | [plot](plots/intel_2_windows.png) | [plot](plots/intel_3_marks.png) |
| SensorScope | [plot](plots/sensorscope_1_coverage.png) | [plot](plots/sensorscope_2_windows.png) | [plot](plots/sensorscope_3_marks.png) |
| Utrecht | [plot](plots/utrecht_1_coverage.png) | [plot](plots/utrecht_2_windows.png) | [plot](plots/utrecht_3_marks.png) |

## To decide before injecting

1. **Utrecht, windows full of holes.** 81 % of the long windows have no gap, but 8 % have more than 10 % missing, almost all in 2016 (sample of 30 systems). We suggest allowing at most 5 % missing.
2. **Utrecht ID001.** It was assigned to the 2016 to 2017 test period, but it stopped recording in November 2015. Move it to development or drop it. For now it has no segment.
3. **SensorScope nodes 15 and 29.** Three jumps look suspicious but are not proven faults. They stay in and are listed.

## Rebuild

`scripts/prepare_01_build.py`, `prepare_02_utrecht_companions.py`, `prepare_03_check.py`, `prepare_04_plots.py`, `make_segments.py`, `check_segments.py`. The build reads working copies made from the originals; the check reads the originals. The full Utrecht files (`utrecht_all_systems/`, 1.2 GB) stay on the computer that built them and are not pushed; `prepare_05_utrecht_for_sharing.py` makes the small version.
