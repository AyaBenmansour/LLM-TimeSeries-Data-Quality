# Batch distillation plant M-202210: declared screening, calibration and cleaning, and defects left in the "normal" runs

Research date: 2026-12-25. Extends `research_notes/03_batch_distillation.md`; what was confirmed or corrected there is listed in the section "Which claims in the earlier note hold?".

**Tags.** Quotation marks = exact words of a source. **[LOCAL]** = counted by me on the project's own zip files (sensors v1.1.3, which are byte-identical to v1.1.4). **[INFERENCE]** = my reasoning. "No statement found" = I read or searched the source and it says nothing.

**Source keys**
- **P** = data paper, Scientific Data 2026: https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/ (the XML has no page numbers, so I cite section and paragraph id)
- **SI** = its Supplementary Information PDF: https://pmc-oa-opendata.s3.amazonaws.com/PMC13044305.1/41597_2026_7124_MOESM1_ESM.pdf
- **CODE** = authors' repository: https://github.com/Jarweile/batch-distillation-anomaly-detection-data
- **Z100 to Z114** = Zenodo versions 1.0.0 to 1.1.4. Latest: https://doi.org/10.5281/zenodo.25055495
- **HEIN** = Heinrichs, Dec 2026, independent user of the data: https://arxiv.org/abs/2612.01962 ; its code: https://github.com/FlorianHeinrichs/SequentialStableIntervalDetection
- **NB** = NoBOOM (NeurIPS 2025): https://papers.neurips.cc/paper_files/paper/2025/file/96f8c5e879c339dae55e6c2188b02a33-Paper-Datasets_and_Benchmarks_Track.pdf
- **CONT** = sister continuous plant, a different plant at TU Munich: https://doi.org/10.1038/s41597-026-08308-7

abm = acetone + 1-butanol + methanol; bpw = 1-butanol + 2-propanol + water; "op004 normal001" = operating_point_004/train_normal_experiment_001.

---

## 1. What exactly does "normal" / "fault-free" / "anomaly-free" mean to the authors?

### Takeaway
It means **normal process operation as judged by an expert: no perturbation induced, and nothing seen that was judged relevant**. It is not a certificate that the sensors were fault-free. Sensor faults count as anomalies in principle, but only if someone induced or noticed them.

### Cited Findings
- **An anomaly is defined by what the sensors show.** Perturbations "disrupt normal operation, leading to sensor readings that deviate from expected behavior. Any such observable deviation recorded by the sensors is called an anomaly here." — [P, Anomalies, Par26](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- **Sensor faults are inside the definition.** One of three perturbation categories is "(ii) compromising sensor data, e.g., by noise or drift". Anomalies can also be "unexpected sensor deviations without an identifiable cause". — [P, Par26 and Par38](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- **Labels come from one person's judgement.** Data were "evaluated after the end of the experiment by one of the authors, who was also experienced in operating the plant, and flagged the points based on their experience and judgement". Metadata came from "careful visual inspection of the corresponding sensor readings". — [P, Par34 and Par42](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- **Two known event types are deliberately not labelled.** The label notebook says "the leaking of small air bubbles into the destillate pipe is ignored and not seen as an anomaly". It drops rows described as "Minor air leakage HV004 and HV005" and "Negligible controller anomaly". — [CODE, `Process_00_Timeseries_Label_Anomaly_Metadata.ipynb`](https://github.com/Jarweile/batch-distillation-anomaly-detection-data)
- **"Normal" runs carry annotated events.** In v1.1.4, 23 of 38 `train_normal` YAML files contain events commented "This event was assessed as negligible and treated as normal; optional for anomalous set inclusion." The sensor named is FT704 in 22 runs, FT703 in 20 and T701 in 1. No fluid temperature, pressure or level sensor is named in a normal run. [LOCAL count] — [Z114, module 00](https://doi.org/10.5281/zenodo.25055495)
- **Labels cover only part of a run:** "anomaly labels and metadata are available only for the operation phase." — [P, Data Overview, Par50](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- **"Anomaly-free" appears without a sensor check.** For the technical validation, "All training data sets were normalized and anomaly-free". The section reports detector scores only. — [P, Technical Validation, Par54](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- **Cleaning is left to the user:** "users should examine sampling intervals, units, and potential missing values. Standard preprocessing steps […] may be required". Anomaly timing is "approximate and based on best engineering judgment". — [P, Usage Notes, Par57–58](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- **The companion benchmark uses the same process-level meaning:** label "0 (normal) or 1 (anomalous)"; "Fault-free sequences are used for training". — [NB §3.3](https://papers.neurips.cc/paper_files/paper/2025/file/96f8c5e879c339dae55e6c2188b02a33-Paper-Datasets_and_Benchmarks_Track.pdf)

### Inferences
- **[INFERENCE]** Defensible wording: "runs without an induced perturbation and without an event the authors judged relevant". "Clean sensors" is not defensible.
- **[INFERENCE]** Annotations were still changing on 2026-12-16 (32 events added), so absence of an annotation is weak evidence of absence of a defect.
- **[INFERENCE]** Startup and Shutdown cannot be called "normal" at all, because nobody labelled them.

### Gaps
- No statement found on a second annotator, agreement scores, or numerical criteria for "negligible".

---

## 2. Defect-by-defect: what was declared as screened, and what remains?

### Takeaway
**Only missing seconds and duplicate timestamps were handled by a declared, reproducible step.** For the other seven families I found no declared automatic check. The only screens are visual expert annotation of the Operation phase and calibration by method. Native defects exist in normal runs for spikes, flat lines, missing data and timestamps; there is strong indirect evidence of bias on PDI701.

I searched the paper, SI, repository README, sensor notebook and all Zenodo changelogs for: outlier, spike, glitch, drift, saturat*, stuck, flatline, bias, offset, recalib*, clock, plausib*. In the paper, "drift" occurs once (as an induced fault). None of the others occurs in any of these texts.

### Cited Findings

**Main table**

| Defect | (a) Screened? Step and sensors | (b) Quote and location | (c) Action | (d) Not covered | (e) Native defects reported or found |
|---|---|---|---|---|---|
| **Spike / glitch** | No automatic step. Expert annotation, Operation only | Notebook: small air bubbles are "ignored and not seen as an anomaly" ([CODE, Process_00](https://github.com/Jarweile/batch-distillation-anomaly-detection-data)) | Values kept. 15 normal runs annotated "Spikes in the mass-flow signal", label stays 0 ([Z114](https://doi.org/10.5281/zenodo.25055495)) | Temperatures, pressures, LS701; Startup and Shutdown | **FT703/FT704, normal runs:** documented. Cause: "gas bubbles passing through the sensor" ([Werner et al. §4.4.3](https://arxiv.org/pdf/2604.09166)). One FT704 spike in an anomalous run. LS701 1 s dropouts in 22 normal runs [earlier LOCAL count, not re-run] |
| **Burst** | No step or separate category found | – | – | All sensors | Bubble spikes on FT recur over long windows (e.g. abm op004 normal001, 10:25:31–11:38:53, HV004/HV005) ([Z114](https://doi.org/10.5281/zenodo.25055495)) |
| **Bias** | Calibration only, no in-run or between-run check. T703, T705, T709, T711, T712 against a reference thermometer; FT703/704, PY23 and PDI by manufacturer; heater sensors assumed | "we did not receive any related documents and therefore assume the standard measurement uncertainty"; PDI: "the authors could obtain no further information" ([SI p. 5](https://pmc-oa-opendata.s3.amazonaws.com/PMC13044305.1/41597_2026_7124_MOESM1_ESM.pdf)) | None | Dates, residuals, recalibration, zero checks; FYI702 and level switches | T703 "Compromised fluid temperature reading (too high)" when the vessel runs dry, 3 anomalous runs ([Z114](https://doi.org/10.5281/zenodo.25055495)). PDI701 offset: see inference below |
| **Drift** | No step found | Appears only as an induced fault (P, Par26) | – | All sensors | Induced only: +0.02 °C/s on T703, bpw op008 anomalous 002. None reported in normal runs |
| **Scaling / gain** | Manufacturer calibration only (FT, PY23, PDI) | As for bias | None | In-situ span check, redundancy | None reported |
| **Noise** | No filter or noise screen found | Repository noise code: N(0, 3) on five temperatures, N(0, 0.5) on both PDI ([CODE, `process_control.py`](https://github.com/Jarweile/batch-distillation-anomaly-detection-data)) | Values kept | All sensors | Induced: bpw op009/002, op015/001, op016/001 (anomalous). "Jumpy pump" output annotated on FT703/FT704 in normal runs |
| **Flat line** (stuck, hard-over, saturation) | No check found. NoBOOM lists "flatline" as an induced mode; I found no such event in the v1.1.4 metadata | [NB, App. B.1 and Table 3](https://papers.neurips.cc/paper_files/paper/2025/file/96f8c5e879c339dae55e6c2188b02a33-Paper-Datasets_and_Benchmarks_Track.pdf) | None | All sensors | LS701 "stayed unresponsive", op004/002 and op030/001 (anomalous). **Normal runs [LOCAL]:** all channels frozen for 301 s; FYI702 all zero; long plateaus (details below) |
| **Missing values** | **Yes, all sensors and actuators.** Resample to 1 s | "Missing data points […] due to scarce timing issues in the PCS (relevant for about one percent of the data), were interpolated linearly" ([P, Par45](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)) | **Interpolated**, flagged per row in `Data_interpolated` (module 03, since v1.0.2) | A NaN inside an existing row is filled without a flag. No length limit on gaps | Straight-line outages up to 2273 s in normal runs (below). Two "Data acquisition interruption" events (anomalous) |
| **Timestamp errors** | **Partly.** Rounding to 1 s, duplicates dropped, gaps filled | `dt.round('1s')`, `drop_duplicates(subset=["Time"])`, `data.index.duplicated(keep='first')` ([CODE, Process_01](https://github.com/Jarweile/batch-distillation-anomaly-detection-data)) | Duplicates **removed**, not flagged | Clock synchronisation; continuity between phase files; date and time zone | Operation times corrected for bpw op018 normal001 (v1.0.1) and binary op002 normal002 (v1.1.1) ([Z101](https://zenodo.org/records/17600038), [Z111](https://zenodo.org/records/20411905)). 79 duplicate seconds remain [LOCAL] |

**Processing steps, in order** — [CODE, `Process_01_Timeseries_Sensors.ipynb`](https://github.com/Jarweile/batch-distillation-anomaly-detection-data)
1. Runs marked "Fail" or "No Distillation" in the lab journal are skipped. This is the only run-level exclusion I found, and it concerns the process.
2. Round times to 1 s and drop duplicates.
3. Split into Startup, Operation and Shutdown, automatically or by hand.
4. `resample("1s").interpolate(limit_direction="forward")`; rows that existed get quality 1, new rows 2 (recoded to 0/1).
5. Binary channels are floored after interpolation.

**Other declared checks (process or safety, not data quality)**
- Leak test before each experiment: passed if the rise was "below 0.5 mbar per hour". — [P, Par22](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- Safety shut-downs on LS701, FYI702, column pressure difference and heater temperature. — [SI p. 4](https://pmc-oa-opendata.s3.amazonaws.com/PMC13044305.1/41597_2026_7124_MOESM1_ESM.pdf)
- The README recommends keeping vendor live plots open for "real-time monitoring and sanity checks". This is advice, not a recorded check. — [CODE, README](https://github.com/Jarweile/batch-distillation-anomaly-detection-data)
- Emulated cooling-water data in 13 runs, including normal bpw op035: the control program "did not track the actual data for FIY703. Data from 2023_10_10 […] was used to emulate the sensor data". Recorded in `settings.csv`, not in the paper. — [Z113, module 06](https://zenodo.org/records/22250958)

### Inferences

**New native defects in normal runs [LOCAL].** I found no mention of any of these in the sources read.

| Finding | Where | Flagged? |
|---|---|---|
| **All channels frozen for 301 s**, every value identical | bpw op004 normal001, Startup, 15:50:11–15:55:11 | Only 34 of 301 rows |
| Straight-line fills of 259, 347, 463, 597 and 2273 s | Startup of bpw op004, op014, op001, op017, op018 (normal001) | Yes |
| Straight-line fills of 382 s and 588 s | Startup of bpw op035, op022 (normal001) | Yes |
| First row has all ten temperatures = 1.0, next row about 20–23 | binary op002 normal002, Startup | Not checked individually |
| Duplicate timestamps: 63 in Startup, 16 in Shutdown, **0 in Operation**; the repeated rows have identical values | 63 runs for Startup, normal and anomalous | No |
| FT704 = 0.0 for the last 1337 s of Operation | abm op006 normal001 | 1.3 % of rows. Could be real zero reflux |

**Plateaus in the coarse 0.1 °C runs [LOCAL].** Longest constant value in Operation, unflagged, while other channels keep changing:

| Run | T703 | T705 | T709 | T711 | T712 |
|---|---|---|---|---|---|
| bpw op035 normal001 | 139 s | **2931 s** | 146 s | 491 s | 351 s |
| bpw op001 normal001 | under 120 s | **628 s** | 151 s | 262 s | 351 s |
| abm op006 normal001 | under 120 s | 260 s | under 120 s | under 120 s | under 120 s |

- **[INFERENCE]** These look like rounding of a stable temperature, not a stuck sensor. They are still indistinguishable from an injected stuck fault on that channel.
- In the finer-resolution normal runs, no fluid temperature stays constant for more than 120 s in Operation, except binary op002 normal002 (T709 148 s, T711 134 s), where the earlier note found unflagged interpolation.

**PDI701 bias has a plausible hardware explanation [INFERENCE].**
- The earlier note measured a cold-column offset of about −0.5 to +0.6 mbar that changes with system pressure.
- SI Table S2 (read on the page image) gives BD Sensors DMD 831 for PDI701/PDI702. That model uses "2 piezoresistive stainless steel sensors", and its smallest nominal range is 1 bar, adjustable to 0–0.1 bar. Thermal error is ±1.5 % of full scale. — [DMD 831 data sheet](https://www.insatechmarine.com/media/jy2c5ihx/gs_dmd831_bdsensors_e.pdf)
- 1.5 % of 1 bar is 15 mbar, against a signal below about 1.5 mbar. An offset of 0.5 mbar is well within specification.
- The published uncertainty treats ±1 % as a share of the *reading* (about 0.005 mbar at 0.5 mbar), which is far too small. **Do not inject bias or drift on PDI701.**

**Fairness verdict per defect [INFERENCE]**, for Operation rows with flag = 0 in normal runs:

| Defect | Fluid T, PY23 | FT703/FT704 | PDI701 | FYI702, LS701 |
|---|---|---|---|---|
| Spike, burst | Acceptable; screen first, since the publisher did not | **Unfair**: known unlabelled native spikes | Screen first | LS701 unfair |
| Bias, scaling | Only well above tolerance; report as "not certified" | Weak at low flow (section 3) | **Unfair** | Unfair |
| Drift | Within-run only; no publisher evidence either way | Weak | Unfair | Unfair |
| Noise | Acceptable, relative to measured native scatter | Weak: "jumpy pump" | Acceptable with care | Unfair |
| Flat line | Fine-resolution runs only; exclude the three coarse runs | Unfair where flow is legitimately 0 | Screen first | Unfair |
| Missing | Fair: native gaps are flagged | Same | Same | Same |
| Timestamp | Fair relative to the published grid (no duplicates in Operation) | Same | Same | Same |

- The binary runs should stay excluded for every defect.

### Gaps
- No source explains the 301 s freeze, the 1.0 first row, or the remaining duplicates. Only the authors can confirm.
- I did not search normal Operation data for temperature or pressure spikes. That needs the project's own screening step.

---

## 3. Which sensors are used, and what do data sheets and standards say?

### Takeaway
The fluid Pt100s and PY23 have credible, small tolerances. The published figures for the mass-flow and differential-pressure sensors are much more optimistic than the manufacturers' formulas at this plant's operating values.

### Cited Findings

| Channel | Model | Paper (Table 3) | Data sheet or standard |
|---|---|---|---|
| T703, T705, T709, T711, T712 | Pt100 "class 1/3" | ±0.1 K | IEC 60751:2022, Table 2: class AA ±(0.1 + 0.0017·\|t\|) °C ([IEC sample](https://cdn.standards.iteh.ai/samples/102478/eb22a33147f842f7a71ab9db245d92ba/IEC-60751-2022.pdf)) |
| T701, T702, T704, T706, T708 | Pt100 class A | ±0.95 K | Class A ±(0.15 + 0.002·\|t\|) °C; valid −100 to +450 °C wire-wound, −30 to +300 °C film ([same](https://cdn.standards.iteh.ai/samples/102478/eb22a33147f842f7a71ab9db245d92ba/IEC-60751-2022.pdf)) |
| FT703, FT704 | Bronkhorst mini CORI-FLOW M14 | ±0.06 % | Liquid ±0.2 % of reading, zero stability < ±6 g/h, nominal 10 kg/h ([M14 data sheet](https://products.bronkhorst.com/media/q1pbk0gs/3157-m14-zh-datasheet.pdf)) |
| PY23 | MKS Baratron 600 series | ±0.05 % | 622D/623H/626D: 0.25 % of reading; zero 0.005 % of full scale per °C; span 0.04 % of reading per °C ([MKS 600 series](https://www.mks.com/mam/celum/celum_assets/mks/resources/600SeriesAnalog-DS.pdf?3)). Exact model not stated by the authors |
| PDI701, PDI702 | BD Sensors DMD 831 | ±1 % | ±1 % BFSL accuracy; thermal error ±1.5 % of full scale; smallest nominal range 1 bar ([DMD 831](https://www.insatechmarine.com/media/jy2c5ihx/gs_dmd831_bdsensors_e.pdf)) |
| FYI702 | Gems RotorFlow RFO | ±15 % | ±15 % for some port and range options; output about 15 to 225 Hz ([Gems via Farnell](https://www.farnell.com/datasheets/236299.pdf)) |
| LS701, LS702 | Omron E3H2-DS30B4M-M1 | n.a. | Diffuse-reflective optical switch, 300 mm range ([Omron](https://industrial.omron.co.uk/en/products/E3H2-DS30B4M-M1)) |

- Models are from [SI Table S2, p. 3](https://pmc-oa-opendata.s3.amazonaws.com/PMC13044305.1/41597_2026_7124_MOESM1_ESM.pdf), read on the page image.
- **Flow error formula:** "Total error = accuracy reading ± [(zero stab./flow)x100]". The worked example for an M14 at 10 kg/h gives 0.2 % + 0.06 %. — [Bronkhorst manual 9.32.050, p. 14](https://products.bronkhorst.com/media/fltf5ids/932050-manual-mini-cori-flow.pdf)
- **Known flow failure:** "Gas bubbles might collect in sensor!" The troubleshooting table lists "Gas bubbles in tube (of liquid meter)", remedy "Purge to get rid of gas bubbles". — [same manual, §2.5.5 and §6.3](https://products.bronkhorst.com/media/fltf5ids/932050-manual-mini-cori-flow.pdf)
- **Pressure zero must be checked:** MKS advises zeroing at installation and monitoring the zero routinely (seen in a search summary of MKS pages, not on a page I opened). — [MKS Baratron](https://www.mks.com/n/baratron-capacitance-manometers)

### Inferences
- **[INFERENCE] The paper's ±0.06 % for FT703/FT704 is probably only the zero-stability term at 10 kg/h.** It equals 6 g/h ÷ 10 kg/h exactly. This plant runs at 0.04–0.90 kg/h (median FT703 per normal run [LOCAL]), where the manual's formula gives:

| Flow (kg/h) | 0.04 | 0.1 | 0.2 | 0.5 | 0.9 |
|---|---|---|---|---|---|
| Expected error (% of reading) | about 15 | 6.2 | 3.2 | 1.4 | 0.9 |

- **[INFERENCE]** Use these values, not ±0.06 %, as the minimum meaningful bias or gain on flow channels.
- **[INFERENCE]** Fluid Pt100 class tolerance at 50–108 °C is ±0.19 to ±0.28 °C. The reference calibration may do better, but no residuals are published.
- **[INFERENCE]** T701 reaches 499 °C in normal Operation data [LOCAL], above the 450 °C upper limit of class A validity, so its stated tolerance does not apply there.
- **[INFERENCE]** An optical level switch can be confused by foam, droplets or films, which fits the LS701 dropouts. No source says so.

### Gaps
- IEC 60751 stability and hysteresis tests (clauses 6.4–6.5) are in the paid text; only the free sample was read. No drift-per-year figure found for these Pt100s.
- Measuring ranges and output scaling set by the authors for PY23 and PDI701/702 are not stated in the sources read, so saturation limits remain unknown.

---

## 4. Did later papers, benchmarks or issue trackers report problems or extra cleaning?

### Takeaway
**Yes, one independent user did.** Heinrichs (December 2026) excluded 19 of 119 runs for data-quality or start-up reasons. I reproduced 17 of them from the published rule. Other users applied little or no cleaning.

### Cited Findings
- **Exclusion rule in the paper:** "After excluding experiments with gaps or interpolated outages of the recording and two experiments without such a jump, 100 experiments remain." — [HEIN §3.2, p. 28](https://arxiv.org/pdf/2612.01962)
- **Exact criteria in the code comments:** excluded if Startup and Operation "are not contiguous or contain gaps of more than 1 min, or if T705 is linearly interpolated over more than 2 min, which indicates an outage of the recording". Also: "the first recorded value can be erroneous", and "Recordings with a resolution of 0.1 K are kept". — [HEIN code, `data_application_distillation.py`](https://github.com/FlorianHeinrichs/SequentialStableIntervalDetection)
- **Early operation starts:** by that author's own stability criterion, operators "start prematurely in 15 of the 100 experiments", so early Operation may not be settled. — [HEIN §3.2, p. 29](https://arxiv.org/pdf/2612.01962)
- **UTOPYA** (91 bpw runs): windows of 120 s, each run normalised to its first 300 s; Savitzky–Golay smoothing is used to separate signal from "sensor noise" in evaluation. I found no removal of bad data described. — [arXiv 2605.18188, §4.1](https://arxiv.org/pdf/2605.18188)
- **NoBOOM:** "Sensor readings are provided in raw form, with all modifications and processing steps documented in the accompanying work"; Startup and Shutdown excluded. — [NB §3.1.1](https://papers.neurips.cc/paper_files/paper/2025/file/96f8c5e879c339dae55e6c2188b02a33-Paper-Datasets_and_Benchmarks_Track.pdf)
- **Simulation companion:** sensor noise and drift events were left out because the model cannot represent them. — [Werner et al.](https://arxiv.org/pdf/2604.09166)
- **Saturn** uses 16 sensors of this dataset for sensor-type identification; no data problem reported in the sections I read. — [arXiv 2612.23735](https://arxiv.org/pdf/2612.23735)
- **Issue tracker:** the authors' repository has no issues, open or closed, and two commits (both 2026-02-23). — [GitHub](https://github.com/Jarweile/batch-distillation-anomaly-detection-data/issues)

### Inferences
- **My re-implementation of Heinrichs' rule flags 17 runs [LOCAL]**, which with the two "no jump" runs gives exactly 100 remaining.
  - **5 normal runs:** bpw op001, op004, op014, op017, op018 (all normal001). All five outages are in Startup.
  - **12 anomalous runs:** abm op007/001; bpw op001/006, op001/011, op002/001, op004/001, op004/002, op006/001, op009/001, op011/002, op014/002, op021/001, op026/002.
  - Three of these have phase files that do not join: op001/011 (903 s gap), op026/002 (6115 s), op021/001 (Operation starts 16,935 s *before* Startup ends).
- **[INFERENCE]** If the project uses Operation only, these outages do not disqualify the five normal runs. If it joins phases, it should apply the same rule and can cite it as a precedent.
- **[INFERENCE]** The binary normal002 first row (all temperatures 1.0) may be the "erroneous first value" the code comment refers to.

### Gaps
- Not readable: https://doi.org/10.1016/j.chemolab.2026.105909 (closed access) and https://doi.org/10.1016/j.ces.2026.125216 (HTTP 403). The second has the same topic as UTOPYA and may be its journal version.
- The Kaggle discussion page of NoBOOM loads by script; I could not read its content.

---

## 5. How do comparable chemical-process benchmarks define "normal" and treat sensor faults?

### Takeaway
"Normal" is a process or operating-condition label everywhere I looked. The sister plant is the most explicit, and it openly includes measurement spikes in "normal".

### Cited Findings

| Benchmark | What "normal" means | Sensor faults and cleaning |
|---|---|---|
| **CONT**, real continuous plant (TU Munich) | "practical steady-state operation, apart from routine disturbances, measurement variability, and changes caused by controller actions" | "Sensor drift and failure were monitored, and affected instruments were corrected or replaced". Scale spikes are "expected normal behavior", kept in the data but excluded from summary statistics ([Technical Validation](https://doi.org/10.1038/s41597-026-08308-7)) |
| **Tennessee Eastman** (Rieth et al. version) | "fault 0 (i.e. normal operating conditions)" ([record](https://doi.org/10.7910/DVN/6C3JR1)) | Simulated, so clean apart from added noise: "Gaussian noise is present in every output signal" ([arXiv 2202.07058](https://arxiv.org/pdf/2202.07058)) |
| **PRONTO**, real multiphase flow rig (Cranfield) | "normal data was collected with a continuous, stable flow regime" | Faults are leakage, blockage and similar process malfunctions. Some high-frequency channels "either contain zero values or false readings" and users are told to ignore them ([technical report, pp. 9 and 18–19](https://zenodo.org/records/1341583)) |
| **NoBOOM industrial set** (BASF) | "longest segments of stable operation" as a "potential normal-data subset" | Anomalies include "sensor faults and process disturbances", labelled afterwards by plant experts ([NB §3.2](https://papers.neurips.cc/paper_files/paper/2025/file/96f8c5e879c339dae55e6c2188b02a33-Paper-Datasets_and_Benchmarks_Track.pdf)) |

### Inferences
- **[INFERENCE]** The drift-monitoring sentence belongs to the continuous plant only. **It must not be cited for the batch plant**, whose paper and SI contain no equivalent.
- **[INFERENCE]** Treating "normal" as a process label and doing one's own sensor screening is consistent with how the field publishes these data.

### Gaps
- Downs and Vogel (1993) was not opened. The noise statement comes from a later paper.

---

## 6. Which claims in the earlier note hold?

### Takeaway
The main claims hold. Three need correction: plateau length in coarse runs, duplicates in the published files, and the PDI701 and FT uncertainty figures.

### Cited Findings

**Confirmed against the primary source**
- 23 of 38 normal runs carry "negligible" events — [Z114](https://doi.org/10.5281/zenodo.25055495)
- v1.1.4 counts: 266 events, 151 confirmed (47 negligible), 115 other (24 negligible), 15 runs without annotation — [Z114 changelog](https://doi.org/10.5281/zenodo.25055495)
- Local sensor file equals v1.1.3/v1.1.4 (MD5 `ecf2ee25…`); local label file is the older v1.1.1–1.1.3 version (`636dcb81…`) — [Z114](https://doi.org/10.5281/zenodo.25055495)
- Calibration wording — [SI p. 5](https://pmc-oa-opendata.s3.amazonaws.com/PMC13044305.1/41597_2026_7124_MOESM1_ESM.pdf)
- Processing pipeline, uncertainty formulas, noise and drift code — [CODE](https://github.com/Jarweile/batch-distillation-anomaly-detection-data)
- Emulated FYI702 note in 13 runs; recipe-step "sudden drops in the control outputs" in 17 runs — [Z113, module 06](https://zenodo.org/records/22250958)
- Paper Table 7 gives 40 normal and 79 anomalous runs; the release has 38 and 81 — [P, Table 7](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)
- Two temperature resolutions; an independent user also saw the 0.1 K recordings — [HEIN code](https://github.com/FlorianHeinrichs/SequentialStableIntervalDetection)

**Corrected**
- "Coarse runs plateau up to 138 s" is true for T703 only. T705 reaches 2931 s, T711 491 s, T712 351 s. [LOCAL]
- "Duplicate rows were removed before release, so the published grid cannot show whether they occurred": true for Operation, but 79 duplicate seconds remain in Startup and Shutdown. [LOCAL]
- "The stated ±1 % does not cover [the PDI701 offset]. The mechanism is unknown": ±1 % of *reading* does not cover it, but the instrument's full-scale specification does — [DMD 831](https://www.insatechmarine.com/media/jy2c5ihx/gs_dmd831_bdsensors_e.pdf)
- "I found no independent data-quality audit": Heinrichs' exclusion rule is now a partial one — [HEIN](https://arxiv.org/abs/2612.01962)

**Not re-tested**
- PDI701 cold-column offsets, LS701 dropout counts, synthetic-looking FYI702 and unflagged midpoints in the binary runs, FYI702 replay matching, boiling-point check, reflux-ratio check.

### Inferences
- **[INFERENCE]** Safest channels for a fair evaluation: T703, T705, T709, T711, T712 and PY23, Operation phase, flag = 0, fine-resolution normal runs, excluding the binary runs. They still need the project's own spike and plateau screening, because the publisher declares none.

### Gaps
- Questions for the authors: the 301 s freeze in bpw op004 normal001; why duplicates remain in Startup and Shutdown; the configured range of PDI701/PDI702; the origin of ±0.06 % for FT703/FT704; calibration dates.
- Local counts come from exploratory scripts outside the project (`<temporary folder>/batch_screen_scripts`). Re-run them in the project pipeline before quoting them in the thesis.
