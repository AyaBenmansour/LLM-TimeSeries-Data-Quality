# Dataset preparation: which data we use for injection, and why

This folder holds the choice and preparation of the five datasets for **Phase 1**. In our project, Phase 1 means real sensor data with artificial defects that we inject ourselves. Phase 2, which is not covered here, uses data with natural defects.

| Folder | Content |
|---|---|
| [`data_for_injection/`](data_for_injection/README.md) | **The data to inject into**, with segments and a loader |
| [`exclusions_and_splits/`](exclusions_and_splits/README.md) | What was left out, unexplained places, development and test split |
| `defect_suitability/` | Which defect can be injected into which sensor |
| [`dataset_context/`](dataset_context/) | Description of each dataset, one version for us and one for the LLM |
| `test_results/`, `figures/`, `scripts/` | Results, figures and code of our tests |
| `research_notes/`, `reports/` | Literature and what each publisher checked |

**Question.** Which datasets, sensors and time ranges can we use to inject one artificial data-quality defect at a time, and then test whether an LLM finds, names, locates, sizes and repairs it?

**Answer.** All five datasets stay, but in different roles. None can be called clean. What we can defend is narrower and is enough for the experiment: *the cell we changed held the value the sensor recorded, and we know exactly how we changed it.*

**Start with [06_defect_suitability_per_dataset.md](06_defect_suitability_per_dataset.md).** It gives the current verdict per defect, by definition only.

Investigated on 24 December 2026, updated on 25 December. No large injection was run. The source files were not modified.

## Verdict per dataset

| Dataset | Role | Use it for | Do not use it for |
|---|---|---|---|
| **Eye2Sky OLUOL** (weather and sunlight, 1 min, 1 year) | **Main.** Best evidence of the five | Air temperature: almost everything, with the second station shown for drift and scaling. Sunlight: spikes, stuck, saturation, missing data, time defects; the rest under a steady sky | Humidity for drift, scaling, saturation or offset-from-start. Glitches and contextual bursts on cloudy sunlight |
| **Batch distillation** (plant, 1 s, 33 usable runs) | **Main**, after today's exclusions | Fluid and heater temperatures: spikes, glitches, bursts, offsets, saturation. Missing data | Both ethanol "normal" runs. PDI701 for offset, drift or scaling. Flow sensors in runs with bubbles. Level switches for value defects |
| **Utrecht PV** (175 roofs, 1 min, 4 years) | **Main for time defects.** Many independent units | Jitter, duplicates, stuck, spikes, global bursts. Large shifts and clock drift with neighbours shown | Missing data: about 11 % is already missing. Glitches, noise and contextual bursts under cloudy sky. Drift and scaling, except on the 43 stable systems with neighbours shown |
| **SensorScope** (mountain temperature, 2 min, 9 nodes) | **Supporting.** Adds a second climate | Spikes, glitches, bursts, offsets, missing data, time defects | Node 9. Nodes 15 and 20 for offsets, drift, scaling and bursts. Nodes 6, 18 and 19 for long defects |
| **Intel Lab** (indoor temperature and light, 30 s, 10 motes) | **Limited** | Temperature: spikes, glitches, bursts, noise, flat lines, sudden offsets on motes 22, 23 and 45 | Drift and scaling. 2 March 2004. Jitter. Light, for value defects |

![Eligibility of every defect for every variable group](figures/fig7_eligibility_map.png)

DNI has the same result as GHI. This figure and these counts come from the older matrix, which mixes in parameter values and injector limits. Of 840 variable and defect combinations, 325 are eligible, 379 conditional, 34 unverified and 102 excluded. The conditions are in [04_eligibility_and_reconstruction.md](04_eligibility_and_reconstruction.md).

## What is on GitHub and what stays local

| On GitHub (about 216 MB) | Only on our computers (ignored by git) |
|---|---|
| [`data_for_injection/`](data_for_injection/README.md): the data to use for injection, its marks, segments and [loader](data_for_injection/load_segments.py) | `phase1_datasets/`: the original datasets, 7.7 GB |
| Reports, decisions, contexts, scripts, exclusions, splits and unexplained places | `data_for_injection/utrecht_all_systems/`: all 175 Utrecht systems, 1.2 GB. GitHub gets the 43 systems we use, in `data_for_injection/utrecht/` |
| | `important_documents/`, `README_PHASE1_INVESTIGATION.md`, `phase1_investigation.zip`: working documents and an old export |
| | Most of `test_results/`, the older window lists in `exclusions_and_splits/`, `scripts/screening_checks/`, `PROGRESS.md`: working files. Some reports name them as evidence; ask us for a copy |

For injection, only `data_for_injection/` is needed: read [the rules](data_for_injection/SEGMENT_RULES.md), then use the loader. Scripts that rebuild or check the data need the original datasets and the local working files. Sources and licences: [DATA_SOURCES.md](data_for_injection/DATA_SOURCES.md).

## What changed from our earlier position

| Earlier belief | What we found |
|---|---|
| Batch rows with interpolation flag 0 are measured | False in binary run `normal_002`: 57.9 % of its rows are midpoints, none marked. Both binary normal runs are now excluded |
| Batch "normal" means free of events | 23 of 38 normal runs carry annotated flow artefacts. The per-second label shows 0 for all of them |
| Batch run op035 must be excluded entirely | Only sensor FYI702 was replayed there. The other sensors can be used |
| Eye2Sky humidity with flag 0 is fine | It reads about 6 %RH high and sits at exactly 100 % for 41,333 minutes without a flag |
| Eye2Sky irradiance is checked by the closure relation | DNI is calculated from GHI and DHI, so closure proves nothing. A second station on the same roof does: agreement is about 1 % |
| Intel "clean" files are cleaned | They are unchanged raw data. All ten clocks fall up to 50 minutes behind on 2 March 2004 |
| SensorScope "clean" files are clean | 28 fault codes of −1.000 °C remain, 27 of them at node 9. Nodes 15 and 20 read up to 2.8 and 1.7 K high for some days. The ten nodes were chosen because they were faulty |

## Proposed changes before any injection run

These are proposals for the review. The injector has not been changed.

1. **Round injected values to the sensor's own resolution.** Our injector writes full precision. In a test on Eye2Sky temperature, every changed spike, glitch, burst, offset, drift and scaling cell was off the 0.1 grid and no untouched cell was. A model could find the defect by counting decimals.
2. **Change the noise rule.** The protocol's global scale is zero or near zero for rounded, sunlight and power signals. Scaling to the local segment, with one resolution step as the floor, fixes it for most sensors.
3. **Set the reference window per dataset.** With 100 samples a stuck temperature is invisible. See the table in [04](04_eligibility_and_reconstruction.md#windows).
4. **Keep one defect per window.** This is already decided. The protocol's older default, two or three defects in 40 % of windows, must stay off.
5. **Write the MAR and MNAR generators.** They do not exist yet.
6. **Update the batch label archive** to version 1.1.4. The local copy is older and lacks 32 events.
7. **Run every window twice**, untouched and injected. False alarms can only be judged on the untouched twin.

## What can and cannot be concluded

**Can.** Whether the model detects a known change of known size, in windows where that change is visible. Whether its repair approaches the recorded value. Whether it leaves confirmed real events alone.

**Cannot.**
- That an unmodified window has no defect. A false alarm there may be a real native problem.
- That a sensor's absolute level is right, except for Eye2Sky temperature and, within a few percent, its sunlight channels.
- That results carry over to naturally degraded sensors. The one published test we found is mixed: training on injected noise or drift alone transferred poorly to really degraded humidity sensors, gain alone nearly as well as combined faults.

## Gaps and next steps

- **Weakest defects:** drift and scaling. They need a neighbouring sensor shown (scaling in batch is the only exception). Daylight-saving errors have at most ten possible dates.
- **Extra data worth adding:** Logan River Observatory (documented real drift, with technician-corrected values) and the KIT grid-frequency set (GPS-timed). See [05](05_coverage_and_diversity.md).
- **Questions for data owners:** see [02](02_research_and_precedents.md#open-questions-for-data-owners).

## Decisions made without your input

- A stable solar system means under 1 % gain change per year, under 3 % monthly scatter and no step of 8 % or more.
- Daylight means the sun is more than 10° above the horizon.
- The whole of 2 March 2004 is dropped from Intel Lab, although the worst delay covers only part of the day.
- Splits are by operating point (batch), by system and years (Utrecht), and by time (the rest).
- A second Eye2Sky station, MeteoSwiss, KNMI and DWD records and the newer batch label file were downloaded to a temporary folder as references.

## Contents

| File | What it answers |
|---|---|
| [01_inputs_and_taxonomy.md](01_inputs_and_taxonomy.md) | Which documents govern, the full defect list, conflicts |
| [02_research_and_precedents.md](02_research_and_precedents.md) | How earlier work built references and injected defects |
| [dataset_context/](dataset_context/) | One folder per dataset: audit report, team context, label-free model context |
| [03_analysis_and_reproduction.md](03_analysis_and_reproduction.md) | Every check, its script, result and failures |
| [04_eligibility_and_reconstruction.md](04_eligibility_and_reconstruction.md) | What to inject where, windows, filled values |
| [05_coverage_and_diversity.md](05_coverage_and_diversity.md) | Taxonomy coverage, real events, extra datasets |
| [06_defect_suitability_per_dataset.md](06_defect_suitability_per_dataset.md) | **Current verdict**: coverage, declared screening, what to drop |
| [07_splitting_and_assumptions.md](07_splitting_and_assumptions.md) | Unexplained jumps are not defects: what cutting costs, the proposed rule, and what earlier authors assumed |
| [08_dataset_use_in_other_papers.md](08_dataset_use_in_other_papers.md) | Who else used Eye2Sky, Utrecht and the batch data, and for what |
| [reports/Dataset screening evidence.md](reports/Dataset%20screening%20evidence.md) | What each publisher declared, with sources |
| [defect_suitability/eligibility_matrix.csv](defect_suitability/eligibility_matrix.csv) | All 840 combinations with reasons and evidence numbers |
| [EVIDENCE_REGISTER.csv](EVIDENCE_REGISTER.csv) | Each evidence number, its source or script |
| [TEAM_DECISIONS.md](TEAM_DECISIONS.md) | **Team decisions**: decided, suggested, still open |
| [data_for_injection/](data_for_injection/README.md) | **Prepared data**: values, marks, neighbours, checks and review plots. Nothing injected |
| [exclusions_and_splits/](exclusions_and_splits/README.md) | Usable time ranges, exclusions, splits |
| `PROGRESS.md` (local only) | State of the work |
