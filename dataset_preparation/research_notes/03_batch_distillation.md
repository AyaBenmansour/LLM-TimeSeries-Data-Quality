# Batch distillation plant M-202210 (Arweiler et al., Scientific Data 2026)

Research date: 2026-12-24.

**Evidence tags**
- **[STATED]**: a source says it.
- **[LOCAL]**: I measured it on the project's own zip files (v1.1.3 sensors). These are exploratory checks; re-run them before quoting in the thesis.
- **[DEDUCED]**: my reasoning, not in any source.

**Source keys** (each links to the item actually read)
- **P** = main paper, open-access full text, PMC13044305: https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/ (DOI https://doi.org/10.1038/s41597-026-07124-3)
- **SI** = Supplementary Information PDF: https://pmc-oa-opendata.s3.amazonaws.com/PMC13044305.1/41597_2026_7124_MOESM1_ESM.pdf ; **SI-T5** = Table S5 xlsx: https://pmc-oa-opendata.s3.amazonaws.com/PMC13044305.1/41597_2026_7124_MOESM3_ESM.xlsx
- **Z114** = Zenodo v1.1.4 (2026-12-16): https://doi.org/10.5281/zenodo.25055495 ; **Z113** = v1.1.3: https://zenodo.org/records/22250958 ; **Z111** = v1.1.1: https://zenodo.org/records/20411905 ; **Z102** = v1.0.2: https://zenodo.org/records/18771181 ; **Z101** = v1.0.1: https://zenodo.org/records/17600038
- **CODE** = authors' repository: https://github.com/Jarweile/batch-distillation-anomaly-detection-data (files named in each citation)
- **SIM** = Werner et al., simulation companion: https://arxiv.org/pdf/2604.09166 (journal: https://doi.org/10.1016/j.compchemeng.2026.109827)
- **NB** = NoBOOM, NeurIPS 2025: https://papers.neurips.cc/paper_files/paper/2025/file/96f8c5e879c339dae55e6c2188b02a33-Paper-Datasets_and_Benchmarks_Track.pdf
- **CONT** = sister continuous-plant data paper: https://doi.org/10.1038/s41597-026-08308-7

---

## 0. What must change in the project's current position

### Takeaway
"Normal" in this dataset means "no anomaly judged relevant by an expert", not "clean sensors". 23 of the 38 normal runs carry annotated events in v1.1.4, and two normal runs contain fabricated or untracked cooling-water data beyond the one already quarantined.

### Cited Findings
- **Local label files are out of date.** By MD5, local 01, 02, 03, 06 and 07 equal v1.1.3 and v1.1.4. Local 00 (labels/metadata, MD5 `636dcb81…4704e2c`) is the v1.1.1–1.1.3 file; v1.1.4 is `9f83fcd6…a4db7c6e`. [LOCAL] against checksums at [Z114](https://doi.org/10.5281/zenodo.25055495) and [Z113](https://zenodo.org/records/22250958)
- v1.1.4 changed 78 of 238 metadata files and 19 of 119 label series. It added 32 events and removed one, mostly "background conditions": air ingress at sample valves, jumpy pump output, reboiler dry-out. Annotated events rose from 235 to 266; experiments with no annotation fell from 19 to 15. [STATED] — [Z114 changelog](https://doi.org/10.5281/zenodo.25055495)
- **Annotated "normal" runs.** 23 of 38 `train_normal` YAML files contain events, all with the comment "assessed as negligible and treated as normal; optional for anomalous set inclusion". Their label CSVs are 0 throughout, so filtering on label = 0 does not remove them. [LOCAL, v1.1.4 module 00] — [Z114](https://doi.org/10.5281/zenodo.25055495)
- **Emulated cooling water.** 13 runs (12 anomalous op001 runs and normal op035) carry the note that the control program "did not track the actual data for FIY703. Data from 2023_10_10 … was used to emulate the sensor data". [STATED in `settings.csv`, module 06] — [Z113](https://zenodo.org/records/22250958)

### Inferences
- **The FIY703/FYI702 question can be closed.** In those 13 runs FYI702 is one replayed sequence: 11 match op035 sample for sample, and anomalous 006 and 011 match exactly after a shift of 1417 s and 1096 s. The emulated channel is FYI702. [LOCAL + DEDUCED] The other channels are not implicated by the note.
- **Normal op001/normal001: FYI702 is exactly 0** in all three phases, as in anomalous op001/013. Nothing documents this. It is a dead or untracked channel. [LOCAL]
- **The four ethanol + 2-propanol runs look synthetic on FYI702.** Mean 7.00, SD 0.49–0.50, lag-1 autocorrelation about 0, near-zero skew and excess kurtosis, and every value unique. Real runs are quantised (11–250 distinct values, mostly negative lag-1 autocorrelation). This matches N(7, 0.5) random numbers. No source says so: ask the authors. [LOCAL + DEDUCED]
- **Unflagged interpolation.** In binary normal002 the flag is 0 everywhere, yet 57.9 % of rows are exact midpoints of their neighbours on 15 channels at once. The two anomalous binary runs show 57.9 % and 56.1 %. Binary normal001 flags 57.7 %. The interpolation flag was probably lost for three of the four binary runs. In all other runs the unflagged-midpoint share is at most 0.06 %. [LOCAL + DEDUCED]

**Recommended tiers for the 38 normal runs [DEDUCED]**

| Tier | Runs | Reason |
|---|---|---|
| Exclude | binary op002 normal001, normal002 | About 58 % interpolated rows (unflagged in 002); FYI702 looks synthetic |
| Exclude FYI702 only | bpw op001 normal001; op035 normal001 | FYI702 all zero; FYI702 replayed. Whole-run quarantine is stricter than the evidence requires |
| A: no annotated event | abm op006; bpw op001, 013, 016, 020, 024, 025, 028, 029, 031 (×2), 034, 035 | 13 runs, subject to the FYI702 exclusions above |
| B: exclude FT703/FT704 | bpw op003, 004, 010, 015, 017, 018, 019, 021 | "Jumpy pump" annotated over most of the run |
| C: exclude FT703/FT704, at least in listed windows | abm op002, 003, 004, 007, 009, 010, 012; bpw op007, 014 (×2), 022, 026, 027, 030, 033 | "Spikes in the mass-flow signal" from air ingress |

abm = acetone + 1-butanol + methanol; bpw = 1-butanol + 2-propanol + water.

### Gaps
- No source explains the binary-run anomalies or the op001 zeros. Only the authors can confirm.

---

## 1. Sensors, calibration, logging and preprocessing

### Takeaway
Calibration is documented by method and traceability, but without dates, results or recalibration intervals. The published series are not raw: timestamps were rounded to 1 s, duplicate seconds dropped, gaps filled linearly and flagged per row.

### Cited Findings

**Sensors and uncertainty** — [P, Tables 2–3](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/); models from [SI Table S2, p. 3](https://pmc-oa-opendata.s3.amazonaws.com/PMC13044305.1/41597_2026_7124_MOESM1_ESM.pdf); calibration from [SI p. 5](https://pmc-oa-opendata.s3.amazonaws.com/PMC13044305.1/41597_2026_7124_MOESM1_ESM.pdf). All [STATED].

| Channels | Principle | Uncertainty (Table 3) | Calibration |
|---|---|---|---|
| T703, T705, T709, T711, T712 (fluid) | Pt100 class 1/3 | ±0.1 K | By reference calibration: Isotech MicroK-100 bridge + Rosemount 162CE standard platinum thermometer |
| T701, T702, T704, T706, T708 (heating elements) | Pt100 class A | ±0.95 K | By manufacturer; "did not receive any related documents and therefore assume the standard measurement uncertainty" |
| FT703, FT704 | Coriolis (Bronkhorst mini CORI-FLOW) | ±0.06 % | By manufacturer, by comparison, traceable to VSL (Dutch metrology institute) |
| PY23 | Capacitance manometer (MKS Baratron) | ±0.05 % | By manufacturer, ISO/IEC 17025, traceable to NIST |
| PDI701, PDI702 | Piezoresistive | ±1 % | By manufacturer; "the authors could obtain no further information" |
| FYI702 | Paddlewheel | ±15 % | None described |
| LS701, LS702 | Diffuse-reflective photoelectric switch | n.a. | None described |

- The rows of SI Table S2 are shifted in PDF text extraction, so check supplier-to-label pairs on the page image. [LOCAL]
- "The actual measurement uncertainty may depend on the measured value." [STATED] — [P, Table 3 caption](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)

**Acquisition**
- The control system is Python in itom 4.2.2, communicating by OPC UA through the vendor software IluLab. Data are read and stored every second. [STATED] — [P, Process Control](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- LabVIEW is not the sensor logger. It appears only for the NMR sampling pump P201 ("inhouse program - LabView 2013"). [STATED in `settings.csv`, op035] — [Z113](https://zenodo.org/records/22250958)
- Each loop reads the channels one after another, takes a single `datetime.now()` stamp at the end, then sleeps for the rest of the second. If the loop exceeds 1 s there is no catch-up. No filtering or averaging of logged values appears in the code. — [CODE, `src/process_control/process_control.py`, `update_sensor_value`](https://github.com/Jarweile/batch-distillation-anomaly-detection-data)

**Preprocessing** — [CODE, `Process_01_Timeseries_Sensors.ipynb`](https://github.com/Jarweile/batch-distillation-anomaly-detection-data)
1. `Time.dt.round('1s')`, then `drop_duplicates(subset=["Time"])`.
2. Split into Startup / Operation / Shutdown. Start of Operation is set automatically (both flows > 0.01 for more than 50 rows) or by hand.
3. Duplicate index removed (keep first), then `resample("1s").interpolate()`.
4. Quality code 1 = measured, 2 = interpolated, later recoded to 0/1 as `Data_interpolated`.
5. Binary channels are floored after interpolation.
- Heater channels are converted from % to W. H002 is written from the operating-point setting, not logged. — same notebook
- Missing points came from "scarce timing issues in the PCS (relevant for about one percent of the data)" and "were interpolated linearly". [STATED] — [P, Data Record](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- The flag column was added in v1.0.2, "indicating whether each time point … is interpolated from surrounding recorded values". [STATED] — [Z102](https://zenodo.org/records/18771181)

**Synchronisation**
- NMR is one spectrum per minute, linearly interpolated to 1 s, with the tubing delay computed from volume and pump rate. [STATED] — [SI p. 7](https://pmc-oa-opendata.s3.amazonaws.com/PMC13044305.1/41597_2026_7124_MOESM1_ESM.pdf)
- NMR alignment had to be corrected in v1.0.1, and recorded operation times were corrected for bpw op018 normal001 (v1.0.1) and binary op002 normal002 (v1.1.1). [STATED] — [Z101](https://zenodo.org/records/17600038), [Z111](https://zenodo.org/records/20411905)
- v1.1.3 corrected a formatting error in binary op002 normal002. [STATED] — [Z113](https://zenodo.org/records/22250958)

### Inferences
- **Flagged share [LOCAL]:** Operation 2.68 %, Startup 5.84 %, Shutdown 31.7 %, all phases 8.2 %. This is above the paper's "about one percent".
- **Gap structure in Operation [LOCAL]:** 15,563 gaps; 95 % are 1 s; the longest is 563 s (bpw op004 anomalous 002).
- **High flagged share in normal runs [LOCAL]:** bpw op007 11.1 %, op010 10.4 %, op004 8.4 %, op027 4.2 %.
- **Two acquisition generations [LOCAL]:** temperature steps are 0.1 °C in early runs (normal: abm op006, bpw op001, op035) and about 0.021 °C later. No source mentions this. It changes what a natural plateau looks like: longest constant T703 is 15–138 s in the three 0.1 °C normal runs and 7–22 s in the later ones.
- **Row-level flag [DEDUCED]:** the flag marks a missing row, not a missing channel. A NaN inside an existing row would be filled without a flag.
- **The time grid is constructed [DEDUCED].** Native jitter, sub-second offsets and duplicate rows were removed before release, so the published grid cannot show whether they occurred.

### Gaps
- No calibration dates, certificates, residuals or recalibration interval for any sensor.
- No measuring ranges or saturation limits in the sources read; manufacturer data sheets are needed.
- No statement on computer clock synchronisation (NTP).

---

## 2. The "sensor uncertainties" files

### Takeaway
They are nominal tolerances computed from the reading by formula. They are not measured errors and give no evidence that a given run was accurate.

### Cited Findings
From [CODE, `Process_03_Timeseries_Sensor_Uncertainties.ipynb`](https://github.com/Jarweile/batch-distillation-anomaly-detection-data):
- Pt100 class 1/3: ±(0.10 + 0.0017·|T|) °C
- Pt100 class A: ±(0.15 + 0.002·|T|) °C
- Other sensors: (percentage from the equipment record) × |reading|
- Sensors with no value: 0

### Inferences
- The files follow these formulas: ratios of 0.0006 (FT), 0.01 (PDI), 0.0005 (PY23) and 0.15 (FYI702). [LOCAL]
- For fluid temperatures the tolerance is about ±0.18 to ±0.28 °C over 50–108 °C, larger than the ±0.1 K in Table 3, which is the 0 °C value. The ±0.95 K for heaters corresponds to about 400 °C. [DEDUCED]
- A zero for LS701/LS702 means "no estimate", not "exact". [DEDUCED]
- A percentage-of-reading model gives almost no uncertainty near zero, so it understates zero-offset error on PDI701. [DEDUCED]
- Use these values as a **minimum meaningful size** for injected bias, never as a cleanliness certificate. [DEDUCED]

### Gaps
- No coverage factor (k = 1 or 2) or distribution is stated.

---

## 3. Definition of normal and anomalous; anomaly classes

### Takeaway
Labels come from known perturbation times plus one expert's visual judgement. Most anomalies are real process events. A small, well-documented group are sensor faults, including noise and drift added in software by the authors.

### Cited Findings

**Definition and labels**
- An anomaly is "any such observable deviation recorded by the sensors" from expected behaviour. [STATED] — [P, Anomalies](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- Onset and end of visible effects were set after the run by one author "based on their experience and judgement"; boundaries are "approximate". [STATED] — [P, Anomalies; Usage Notes](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- Label codes: 0 none; 1 cause present, no effect; 2 cause and effect; 3 recovery. Labels exist only for Operation. — [CODE, `Process_00…ipynb`](https://github.com/Jarweile/batch-distillation-anomaly-detection-data); [P, Data Overview](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- The labelling notebook states that small air bubbles leaking into the distillate pipe are "ignored and not seen as an anomaly", and drops events described as "Negligible controller anomaly". — [CODE, `Process_00…ipynb`](https://github.com/Jarweile/batch-distillation-anomaly-detection-data)
- Before each experiment a leak test had to show less than 0.5 mbar/h rise from 10 mbar. [STATED] — [P, General Procedure](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- Three categories of perturbation: actuator setpoint changes; "compromising sensor data, e.g., by noise or drift"; addition or removal of substances. [STATED] — [P, Table 5](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- Run counts differ: the paper lists 40 normal and 79 anomalous runs (Table 7); the current release has 38 and 81. — [P, Table 7](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/) vs [Z114](https://doi.org/10.5281/zenodo.25055495) [LOCAL count]

**Sensor or measurement events (candidates for real defects)** — v1.1.4 metadata, [Z114](https://doi.org/10.5281/zenodo.25055495)

| Event | Run (bpw unless noted) | Window | Use |
|---|---|---|---|
| Added noise on T703, T709, T711, T712, T705, PDI701, PDI702 | op009 anomalous 002 | 11:45:29–11:55:44 | Real-data noise defect |
| Same | op015 anomalous 001 (3 events) | 15:55:44–15:59:47; 16:12:11–16:20:47; 16:44:42–16:49:45 | Same |
| Same | op016 anomalous 001 (3 events) | 10:59:09–11:04:30; 11:12:15–11:21:33; 11:31:07–11:46:04 | Same |
| Ramp of 0.02 °C/s on T703 | op008 anomalous 002 | 09:26:22–09:47:24 | Real-data drift defect |
| Same ramp plus heater/pump/setpoint changes | op008 anomalous 002 | 09:20:13–09:24:54 | Mixed; avoid as a pure drift example |
| Data acquisition interruption | abm op011 anomalous 001; op004 anomalous 002 | 12:58:23–13:00:49; 13:48:56–14:12:24 | Real missing block, already interpolated |
| "Spike in mass flow sensor signal" (FT704) | op009 anomalous 002 | 11:56:59–11:57:19 | Real spike, cause not given |
| LS701 briefly switches to 0, trips all actuators | op014 anomalous 002 (2 events) | 14:48:47–15:09:05; 15:41:18–15:59:57 | Real false reading with real process consequences |
| LS701 "stayed unresponsive" while the vessel ran low | op004 anomalous 002; op030 anomalous 001 | 15:14:39–15:46:11; 17:20:00–17:34:24 | Real stuck switch |
| T703 "compromised … (too high)" because the vessel is nearly dry | op004/002, op013/001, op030/001 (anomalous) | see YAML | Reading no longer represents the liquid |

(Windows run from cause to end of recovery, so the defect itself may be shorter.)

- NoBOOM, which reuses this plant's data, also lists "flatline" among compromised sensor outputs. [STATED] — [NB, App. B, Table 3](https://papers.neurips.cc/paper_files/paper/2025/file/96f8c5e879c339dae55e6c2188b02a33-Paper-Datasets_and_Benchmarks_Track.pdf). I found no flatline event in the Zenodo metadata.

**Process events (candidates for "genuine anomaly, not a data defect")** — same metadata
- Pressure setpoint steps of 200–250 mbar
- Main heater H701 up, down or off; heating rod H002 +50 or +100 W; jacket heaters off or +10 to +20 °C
- Reflux ratio changes; reflux or distillate pump off
- Cooling loss (thermostat TCU1 off) or colder coolant
- Nitrogen injection at 5–50 NL/h; air ingress into the reflux line
- Foaming agent (5–7 mL detergent)
- Sample withdrawal from reboiler or reflux line
- Condensed distillate recirculated into the column
- Reboiler running dry; heater cut-out at 450 °C
- Control-loop events: jumpy heaters, pressure overshoot, limit cycles

### Inferences
- **Best negative examples [DEDUCED]:** pressure steps, heat steps and cooling loss, because several channels respond together in a physically consistent way. The paper's Fig. 5 case is bpw op002 anomalous 003 (500 to 700 mbar).
- **Hard cases [DEDUCED]:** FT703/FT704 spikes from bubbles. The bubble is real, but the reading does not represent liquid flow. Treat as "measurement artefact with physical cause", not as clean data or as a pure process event.
- **The authors' sensor faults were closed-loop.** T703 drives H702, H704 and H706 ([P, Table 4](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)). During the T703 ramp, T702 rose from 58.6 to 66.8 °C while T709 stayed near 48.3 °C. [LOCAL] Offline injection does not reproduce this and should be described as open-loop.
- **LS701 glitches exist in normal runs.** 22 of 38 normal runs contain LS701 = 0 blips, nearly all 1 s long and unflagged, up to 29 in one run (op033). [LOCAL] No source reports these for normal runs. Do not use LS701 as a glitch-free reference.

### Gaps
- No inter-annotator agreement: one expert labelled the data.
- Startup and Shutdown have no labels, so "normal" cannot be claimed there.

---

## 4. Known data problems

### Takeaway
The authors document several problems, but in changelogs, code and per-run settings rather than in the paper.

### Cited Findings
- **Gas bubbles:** "Spikes seen in the experimental distillate mass flow are attributed to gas bubbles passing through the sensor." [STATED] — [SIM §4.4.3](https://arxiv.org/pdf/2604.09166)
- **Improperly sealed sample valve** is the recorded cause of "Spikes in the mass-flow signal" on FT703/FT704, including in 15 normal runs. [STATED per run; count LOCAL] — [Z114](https://doi.org/10.5281/zenodo.25055495)
- **Recipe changes:** 17 runs note that the "process control system leads to sudden drops in the control outputs when changing between recipe steps". Normal runs affected: bpw op022, 024, 025, 028, 029. [STATED in `settings.csv`] — [Z113](https://zenodo.org/records/22250958)
- **Emulated FYI702:** 13 runs (see section 0).
- **Plant version:** all 119 `settings.csv` files say "Batch Distillation Plant V1". [LOCAL] Setups vary "only slightly – mainly when sensors or minor components are changed". [STATED] — [P, Dataset Structure](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- **Safety interlocks** can change the process: heaters stop if LS701 reads dry for more than 10 s, if cooling-water flow is too low for more than 10 s, or if column pressure drop is too high; the plant shuts down if the control connection is lost for more than 30 s. [STATED] — [SI p. 4](https://pmc-oa-opendata.s3.amazonaws.com/PMC13044305.1/41597_2026_7124_MOESM1_ESM.pdf)

### Inferences
- **PDI701 has a pressure-dependent zero offset.** This is the strongest evidence of native bias. [LOCAL + DEDUCED]
  - Test: median of the first 30 s of Startup, before the column is hot, in 105 runs. With no vapour flow the pressure drop should be close to zero.

| System pressure (mbar) | ~200 | ~300 | ~400 | ~500 | ~600 | ~700 |
|---|---|---|---|---|---|---|
| PDI701, cold column (median, mbar) | −0.46 | −0.52 | −0.09 | 0.33 | 0.46 | 0.59 |
| PDI701, operation (median, mbar) | −0.04 | −0.19 | 0.25 | 0.60 | 0.75 | 0.84 |

  - The offset is as large as the signal. The median increase from cold column to operation is only 0.30 mbar.
  - A negative pressure drop during boiling is not physical, so negative normal values reflect the offset.
  - The stated ±1 % does not cover this. The mechanism is unknown.
- **Setpoint metadata contain errors. [LOCAL]**
  - Supplementary Table S5 does not match the dataset for bpw op015–017. It lists 750, 300 and 500 mbar; `settings.csv` and measured PY23 give 500, 750 and 300. Runs were renumbered in v1.0.1, which may be the reason.
  - For op035, `settings.csv` says 500 mbar but PY23 reads 800. Table S5 has a second "op034" row at 800 mbar that fits op035.
  - Do not flag PY23 in op035 as biased on the basis of `settings.csv`.
- The code's trip limits (124 °C fluid, 300 °C jackets, 500 °C T701, 10 mbar PDI701; [CODE, `process_control.py`](https://github.com/Jarweile/batch-distillation-anomaly-detection-data)) are safety thresholds in one code version, not sensor ranges. Do not use them as saturation limits.

### Gaps
- Which runs had sensors replaced is not stated in the files I read.

---

## 5. Metadata ontology and cause fields

### Takeaway
The YAML gives an explicit cause for "ConfirmedAnomaly" events and none for "Anomaly" events. That split is directly usable for separating sensor faults from process faults.

### Cited Findings
- `Anomaly` = unexpected deviation without identifiable cause; `ConfirmedAnomaly` = linked to a known perturbation. [STATED] — [P, Metadata of Anomalies](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- The scheme follows failure mode and effects analysis, building on the Folio, SSN and SOSA ontologies. [STATED] — same section
- Categories: transient, recurrent, permanent. [STATED] — same section
- v1.1.4 has 151 ConfirmedAnomaly (47 negligible) and 115 Anomaly events (24 negligible). [STATED] — [Z114](https://doi.org/10.5281/zenodo.25055495)

| Field | Tells you |
|---|---|
| `Perturbation` | Root cause in plain text |
| `PerturbationMode.label` | Failure mode, e.g. "Compromised sensor output (noise)" |
| `PerturbationMode.happenedAt.System.id` | Faulty component |
| `…hasLocalEffect…madeBySensor.Sensor.id` | Channel showing the effect |
| `hasBeginning`, `hasEnd` | Single time or list of times |
| `comment` | "Negligible, treated as normal" marker |

### Inferences
- Filter sensor faults with `PerturbationMode.label` starting "Compromised sensor output". Add the "Data acquisition interruption" and "Spike in mass flow sensor signal" observations by hand. [DEDUCED]
- Parsing: values are free text, times can be lists, and one event is repeated once per affected component. Count unique ids per file, not entries. [LOCAL]

### Gaps
- No controlled vocabulary, so string matching must be checked by eye.

---

## 6. Physical relationships for cross-checks

### Takeaway
Pressure–temperature consistency is the strongest independent check and supports the fluid thermometers. The reflux ratio and pressure-drop checks are weak here.

### Cited Findings
- Reflux ratio R = FT704 / FT703; their sum is approximately total condensate because the V002 level is held constant. [STATED] — [P, Eq. 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- T709 is similar to T703 throughout a run; column temperatures rise when water is nearly depleted; nearly pure 1-butanol remains at the end (op028 normal001). [STATED] — [P, Examples](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- About 12 theoretical stages; column inner diameter 30 mm. [STATED] — [P, Overview](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- Experimental pressure drops used in the simulations: 64–93 Pa at 500–700 mbar and 78–231 W net heat. [STATED] — [SIM Table 1](https://arxiv.org/pdf/2604.09166)
- Model heat losses: 0 W in column stages, 2 W at the head. [STATED, assumed] — [SIM §3.4.1](https://arxiv.org/pdf/2604.09166)
- 1-Butanol Antoine constants (295.8–391.0 K; log10 P[bar] = A − B/(T[K]+C)): A = 4.54607, B = 1351.555, C = −93.34. — [NIST WebBook](https://webbook.nist.gov/cgi/cbook.cgi?ID=C71363&Mask=4&Type=ANTOINE&Plot=on)
- Set reflux ratio, pressure and heat for every operating point. [STATED] But see the mismatch in section 4: prefer each run's `settings.csv`. — [SI-T5](https://pmc-oa-opendata.s3.amazonaws.com/PMC13044305.1/41597_2026_7124_MOESM3_ESM.xlsx)

### Inferences

**Boiling-point check at end of run (nearly pure 1-butanol) [LOCAL + DEDUCED]**

| Run | PY23 (mbar) | NIST saturation T (°C) | T709 | T703 |
|---|---|---|---|---|
| bpw op028 normal001 | 698.1 | 107.62 | 107.32 (−0.30) | 108.06 (+0.44) |
| bpw op031 normal001 | 698.0 | 107.62 | 107.55 (−0.07) | 108.54 (+0.92) |

- T709 agrees within about its tolerance (±0.28 °C) at this temperature. This jointly supports T709 and PY23 in two runs, assuming the residue is pure.
- T703 sits higher. Superheating near the heaters, or partial exposure as the level falls, could explain it, so this is not proof of sensor bias.

**Normal-run medians [LOCAL]**

| Quantity | Typical value | Note |
|---|---|---|
| Temperature order | T703 > T709 > T711 ≳ T712 ≈ T705 | Exceptions: T709 > T703 in abm op003; T705 is often 0.2–0.3 °C above T712 |
| PY23 | Within 2.5 mbar of the `settings.csv` setpoint in 36 of 38 runs | op033: 495 vs 500 mbar. op035: 800 vs 500, a metadata error (see section 4) |
| FT703, FT704 | 0.04–0.90 and 0–1.1 kg/h | Spikes up to 4 kg/h |
| FYI702 | 2.9–7.1 s⁻¹ | Excluding op001 |

- **Reflux ratio is not a tight check.** Measured (median of 60 s rolling ratios) vs set in each run's `settings.csv`: op018 6.0 vs 6; op013 1.0 vs 1; op016 2.35 vs 3; op015 2.6 vs 3; op010 0.7 vs 1; op020 4.7 vs 10. Most normal runs read below the set ratio. Near-zero FT703, bubbles, control error or flow-sensor error could each contribute; the data alone do not separate them.
- **Energy balance** can test flow scale only roughly, because heat loss and jacket contributions are poorly known.
- **No redundancy** exists for FT703, FT704 or PY23, so a gain error there would be hard to detect.

### Gaps
- The mixture model (NRTL parameters in SI Table S4) was not used to check mid-run temperatures. It would also need NMR or GC composition data, which are not downloaded locally.

---

## 7. Downstream work

### Takeaway
I found no independent data-quality audit of this dataset.

### Cited Findings
- **Technical validation in the paper** is model-based only: detectors trained on op001–003 normal runs (1000 steps each) scored far worse than on Tennessee Eastman data. The training data are called "anomaly-free"; no sensor check is reported. [STATED] — [P, Technical Validation](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- **SIM** simulated 115 runs and excluded sensor noise and drift events as outside the model. [STATED] — [SIM](https://arxiv.org/pdf/2604.09166). It covers 46 of 151 confirmed events, "contrary to the numbers stated" in the article. [STATED] — [Z114, events note](https://doi.org/10.5281/zenodo.25055495)
- **NoBOOM** says the readings are "provided in raw form" with processing documented in the data paper. [STATED] — [NB §3.1.1](https://papers.neurips.cc/paper_files/paper/2025/file/96f8c5e879c339dae55e6c2188b02a33-Paper-Datasets_and_Benchmarks_Track.pdf)
- **CONT (continuous plant)** explicitly states that "sensor drift and failure were monitored, and affected instruments were corrected or replaced", and that scale spikes are "expected normal behavior". [STATED] — [CONT, Technical Validation](https://doi.org/10.1038/s41597-026-08308-7). The batch paper makes no such drift-monitoring statement.

### Inferences
- The op001–003 normal runs used as "anomaly-free" include op003, which v1.1.4 now annotates for jumpy pump output, and op001, whose FYI702 is all zero. [LOCAL + DEDUCED]
- "Raw form" in NoBOOM should be read with the pipeline in section 1. [DEDUCED]

### Gaps
- Two citing articles were identified but not read: https://doi.org/10.1016/j.chemolab.2026.105909 (closed access) and https://doi.org/10.1016/j.ces.2026.125216 (open access, not opened).

---

## 8. Precedents for injecting sensor faults

### Takeaway
The best precedent is the dataset's own authors, whose code gives exact formulas. Published process studies use the same forms with widely varying sizes, and usually take simulated data as clean by construction.

### Cited Findings

| Source | Process | Fault | Magnitude |
|---|---|---|---|
| Dataset authors: [CODE, `process_control.py`, SENSOR_ANOMALY_1](https://github.com/Jarweile/batch-distillation-anomaly-detection-data) | This plant | Noise: x + N(0, σ) each second | σ = 3 °C on T703, T709, T711, T712, T705; σ = 0.5 mbar on PDI701, PDI702 |
| Same, SENSOR_ANOMALY_2 | This plant | Drift: x + 0.02·n (n = loop count) | 0.02 °C per second on T703 |
| [Kini et al. 2024](https://doi.org/10.3390/chemengineering8030045) | Simulated 32-plate column (Aspen) | Bias / drift / intermittent | 7 % on a temperature; slope 0.01; 8 % of total variation |
| [Zhang et al. 2021, Table 3](https://doi.org/10.3390/s21030822) | Tennessee Eastman | Drift / jitter / step | Drift ratio 0.1325; +50 % in three windows; step at sample 300 |
| [Same, Table 5](https://doi.org/10.3390/s21030822) | Acid gas absorption | Drift / stuck | From sample 250; size not given |

- Definitions: bias = constant added value; drift = autocorrelated term with constant forcing; precision degradation = added random noise; complete failure = constant or unrelated output. [STATED] — [US5680409 (Qin, Dunia, Hayes), Background](https://patents.google.com/patent/US5680409)
- The standard Tennessee Eastman fault list (1–21) contains process steps, random variation, reaction drift and sticking valves, plus five unknowns; no fault is described as a sensor fault. — [Zhang et al. 2021, Table 1](https://doi.org/10.3390/s21030822)
- **How reference data were judged clean:** Kini et al. simulate fault-free data; I found no validation step described in the part of the page I read. — [Kini et al. 2024, §3.1](https://doi.org/10.3390/chemengineering8030045)
- **Industrial relevance:** misleading measurements rank 8th among causes of tower malfunction, with 64 of 900 cases. Sub-causes: incorrect measurement 17, level fooled by froth 12, plugged tap 9, wrong location 9, missing instrument 9, incorrect calibration 5, incorrect installation 4. [STATED] — [Kister 2002, Tables 1 and 13](https://skoge.folk.ntnu.no/prost/proceedings/distillation02/dokument/pl1.pdf)

### Inferences
- **The authors' faults are visible in the data [LOCAL]:**
  - Drift: T703 rose 10.54 °C in 518 s, i.e. 0.0203 °C/s, matching the formula.
  - Noise in op009: SD about 2.8–3.1 °C and 0.47–0.51 mbar, matching the code.
  - Noise in op016 (third event): SD about 1.0 °C and 0.2 mbar. The amplitude was lower than in the released code, so do not assume σ = 3 for every event.
- These faults are large: σ = 3 °C is roughly 200 times the native second-to-second scatter (0.01–0.03 °C). A realistic severity ladder should also include much smaller levels. [DEDUCED]
- These segments allow a **realism test**: compare the project's injected noise and drift with the authors' real ones. [DEDUCED]

### Gaps
- Downs & Vogel (1993) and Kister's book were not accessed. Distillation sensor-fault papers found but not read: https://doi.org/10.1109/access.2023.3276717 and https://doi.org/10.1016/b978-0-444-63428-3.50353-2

---

## 9. Defect-by-defect suitability of normal runs

### Takeaway
Using Operation rows with `Data_interpolated` = 0, the fluid temperatures and PY23 are defensible for short additive defects. Flow channels are unsafe for spikes, PDI701 is unsafe for bias, and timing defects can only be defined relative to the constructed grid.

### Cited Findings
Evidence is in sections 0–8. This table is a recommendation. All entries are [DEDUCED].

| Defect | Verdict | Channels and conditions | Why |
|---|---|---|---|
| Spike, glitch | Conditional yes | Fluid temperatures, PY23. FT703/FT704 only in tier A runs, after inspection. Not LS701 | Native FT spikes documented; LS701 blips seen |
| Burst | Conditional yes | Fluid temperatures, PY23 | Bubble spikes on FT come in clusters |
| Noise | Yes | Fluid temperatures, PY23 | Native scatter is measurable; authors' own precedent. Treat 0.1 °C and 0.021 °C runs separately |
| Bias | Conditional | T703, T705, T709, T711, T712, PY23, with injected size well above tolerance. **Not PDI701** | Traceable calibration, but undated; PDI701 has a native offset |
| Drift | Conditional, within-run only | Fluid temperatures | Runs are short and the process itself changes; absence of slow drift between runs is undocumented |
| Scaling / gain | Weak | PY23 and T709 best supported | No redundancy for flow; one-point check only |
| Stuck | Conditional yes | Fluid temperatures, PY23 in 0.021 °C runs, with duration well above native plateaus (22 s for T703). Not LS702 or FYI702 | LS702 is legitimately constant; coarse runs plateau up to 138 s |
| Hard-over, saturation | Conditional | Needs data-sheet ranges first | Ranges not documented in sources read |
| Missing (MCAR/MAR/MNAR) | Yes | Any native channel on flag = 0 rows, except the binary runs | Original gaps are flagged; keep flag = 1 cells apart, never as truth and never turned into new gaps |
| Timestamp shift | Yes, relative to grid | One channel or channel group shifted against the others | Shared timestamp per row; absolute time not certified |
| Jitter | Synthetic only | State that native jitter was removed | Rounded to 1 s and resampled |
| Progressive clock offset | Weak | Relative offset only; short runs limit size | No clock synchronisation evidence |
| Duplicates | Yes | Any | Duplicate seconds explicitly removed |
| DST errors | No | – | Time of day only, no date or time zone; runs last 1–8 h |

### Inferences
- Strongest defensible sentence for the thesis: "Reference rows are recorded (non-interpolated) values from runs the authors classed as normal, on channels with documented calibration and no annotated event; they are not certified error-free."
- Adopt v1.1.4 metadata before fixing any reference mask.
- Keep the injected-fault runs (bpw op008/002, op009/002, op015/001, op016/001) as an external real-defect test set.

### Gaps
- Questions for the authors: (1) origin of FYI702 in the binary runs; (2) FYI702 = 0 in op001 normal001; (3) missing interpolation flags in three binary runs; (4) cause of the PDI701 offset; (5) calibration dates; (6) noise amplitude per event; (7) dates of the change from 0.1 to 0.021 °C resolution; (8) correct pressure setpoint for op035.

---

## 10. Access log

### Takeaway
All core sources were read in full text or in the relevant sections, through open repositories.

### Cited Findings
- nature.com and static-content.springer.com returned HTTP 503. The paper was read through Europe PMC and the supplement through the PMC open-data bucket listed above.
- Supplement Tables S1 and S5 were read; Figure S6 (modality availability) was not inspected.
- arXiv v2 of the paper was downloaded and searched, not compared line by line with the journal text: https://arxiv.org/abs/2510.18075
- Kini et al. and US5680409 were read through a page-summary tool that covered only the first 100,000 characters; the patent's equations did not render. Check the PDFs before quoting.

### Inferences
- None.

### Gaps
- Image, audio, NMR and GC archives were not downloaded because of size.
- Local checks used exploratory scripts kept outside the project; they should be reproduced in the project's own pipeline.
