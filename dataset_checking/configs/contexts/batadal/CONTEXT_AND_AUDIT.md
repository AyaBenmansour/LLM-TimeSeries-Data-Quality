# BATADAL / C-Town: contextual research and screening audit

## Research decision

**Keep BATADAL**, primarily its one-year **attack-free Training Dataset 1** (`BATADAL_dataset03.csv`) for controlled data-quality defect injection. Reserve Training Dataset 2 and the published test set for a **separate cyberattack/process-anomaly challenge**, not for clean reference injection. This dataset is simulated, not field-collected.

The goal is to avoid equating (i) legitimate but rare hydraulic behaviour, (ii) attack-induced physical changes, (iii) deliberately falsified/replayed telemetry, and (iv) ordinary data-quality corruption. These may overlap, but their labels are not interchangeable.

## Exact files inspected

| User-supplied file | Role | Observations | Original measurement channels | Timestamp range (day-first; 1-hour step) | ATT_FLAG |
|---|---|---:|---:|---|---|
| `BATADAL_dataset03.csv` | Training Dataset 1: attack-free simulated baseline | **8,761** | 43 | 2014-01-06 00:00 to 2015-01-06 00:00 | All `0` |
| `BATADAL_dataset04.csv` | Training Dataset 2: partly disclosed attacks | **4,177** | 43 | 2016-07-04 00:00 to 2016-12-25 00:00 | 219 rows `1`; 3,958 rows `-999` |
| `BATADAL_test_dataset.zip` | Test dataset: events published separately | **2,089** | 43 | 2017-01-04 00:00 to 2017-04-01 00:00 | Column absent |
| `CTOWN.INP` | EPANET physical network/control reference | — | — | Model hydraulic timestep 15 minutes | Not a telemetry file |

`-999` means undisclosed/unlabeled for this partial-release benchmark, **not confirmed normal**. All three time series parse unambiguously with `%d/%m/%y %H`, and each is an uninterrupted hourly sequence. There are no missing numeric cells in the uploaded versions.

**File fidelity:** input SHA256 values and code SHA256 are written to `outputs/source_fingerprints.json`. No original source file was modified.

## Specific physical and operational context (not generic guesses)

Source `CTOWN.INP` contains **388 junctions, 429 pipes, seven tanks, 11 pumps, four valves (one instrumented actuated valve V2), one reservoir, and 20 simple control rules**. The published telemetry includes seven tank water-level channels, 12 flow channels, 12 binary pump/valve-status channels and 12 selected pressure-head channels. Flows are **litres per second**, while tank levels and junction pressure heads are **metres**; do not treat pressure as psi or bar. [Official data page](https://www.batadal.net/data.html) / [FAQ](https://www.batadal.net/faq.html).

Relevant control relationships extracted **directly from the uploaded `.INP`**:

| Physical component | Linked observed channels | Documented rule / contextual implication |
|---|---|---|
| Tank T1 / Pumps PU1, PU2 | `L_T1`, `S_PU1/2`, `F_PU1/2` | PU1 turns on below **4 m** and off above **6.3 m**; PU2 on below **1 m** and off above **4.5 m** |
| Tank T2 / Valve V2 | `L_T2`, `S_V2`, `F_V2`, `P_J14`, `P_J422` | V2 opens below **0.5 m**, closes above **5.5 m**; V2 connects junction J14 to J422 |
| Tank T3 / Pumps PU4, PU5 | `L_T3`, `S_PU4/5`, `F_PU4/5` | PU4 on below **3 m**, off above **5.3 m**; PU5 on below **1 m**, off above **3.5 m** |
| Tank T4 / Pumps PU6, PU7 | `L_T4`, `S_PU6/7`, `F_PU6/7` | PU6 on below **2 m**, off above **3.5 m**; PU7 on below **3 m**, off above **4.5 m** |
| Tank T5 / Pump PU8 | `L_T5`, `S_PU8`, `F_PU8` | PU8 on below **1.5 m**, off above **4 m** |
| Tank T7 / Pumps PU10, PU11 | `L_T7`, `S_PU10/11`, `F_PU10/11` | PU10 on below **2.5 m**, off above **4.8 m**; PU11 on below **1 m**, off above **3 m** |

**Interpretation precautions:** these are intended state-dependent control thresholds, **not direct upper/lower defect intervals**. Hysteresis, previous state, report timing, and attack modifications all matter. Tank bounds are found in `batadal_context.yaml` with direct file provenance. `S_PU6=0` and `F_PU6=0` over long periods is legitimate; a low-activity pump should not be labeled stuck. Many observations show `L_T6` exactly at its configured maximum **5.5 m** (4,573/8,761 baseline hours); this is not sufficient evidence of sensor clipping or flatlining.

**External-source caveat, essential:** the official BATADAL FAQ explicitly states the uploaded `.INP` has **different demand patterns** from those used to generate the published SCADA datasets. It can establish topology and control logic; **running it anew cannot reconstruct exact true measurements**. The official FAQ also clarifies that V2 was mistakenly labeled V1 in one challenge diagram, but is the actual recorded actuated valve.

## Deterministic screening executed on the complete uploaded files

| Check | Training Dataset 1 (normal reference) | Training Dataset 2 | Test |
|---|---:|---:|---:|
| Rows | 8,761 | 4,177 | 2,089 |
| Missing numeric measurements | **0** | **0** | **0** |
| Duplicate timestamps | **0** | **0** | **0** |
| Missing hourly timestamp rows | **0** | **0** | **0** |
| Nonbinary pump/valve status | **0** | **0** | **0** |
| Flow while pump/valve status says OFF | **0** | **0** | **0** |
| Zero flow while status says ON | **0** | **0** | **6 channel-hours** (V2) |
| Tank level outside `.INP` min/max (0.05 m tolerance) | **0** | **0** | **0** |
| Negative reported pump/valve flows | **0** | **1 channel-hour** (PU7) | **0** |
| Candidate local statistical spikes (review only, over all 19 level/pressure channels) | **522** | **323** | **161** |

The isolated-spike numbers are **NOT defect counts**; the same heuristic produces many candidates in the officially attack-free reference, including **467 in `P_J415`**, where large pressure variations are normal for the simulated process. We deliberately do **not** exclude such points automatically. This is a useful demonstration of why context-aware screening is needed, and why hardcoded outlier logic is not a proxy for sensor-error ground truth.

**Training Dataset 1 qualification:** all 8,761 recorded hours pass *structural screening*, yielding **one uninterrupted candidate multivariate reference segment**. This is **not mathematically certified defect-free**, but the simulated attack-free provenance plus deterministic structural checks make it a suitable first-choice injection reference. It is eligible for 3-point spikes and longer 24 h, 72 h, or 168 h windows. Keep the 522 review-only flags accessible, but don't censor otherwise valid process dynamics just because of them. There is no seven-day *universal* minimum: minimum length should depend on the injected defect.

## Contextual verification against published attacks (separate evaluation)

There are **seven attack intervals totaling 492 inclusive hours** in Training Dataset 2 and **seven totaling 407 inclusive hours** in the test set. The officially published Training Dataset 2 labels disclose precisely **219 attack hours**, confirmed by direct comparison with the uploaded `ATT_FLAG` values. **No disclosed `1` occurs outside the published intervals**, and all seven per-attack labeled-hour counts match the official table exactly.

Two high-value findings: **a negative `F_PU7` at 2016-12-08 01:00 falls inside attack #6**, which reduced PU7 speed and used replay concealment; **six `S_V2=1, F_V2≈0` observations in the test data fall inside attack #9**, which falsified `L_T2` and forced valve V2 open. These are *attack-associated telemetry/process observations*, not enough to conclude spontaneous sensor defects. Without true underlying values, exact SCADA falsification cannot be localized for every timestep.

The official attack intervals are in **`held_out_evaluation/official_attack_intervals.csv`**. They must be **excluded from the LLM's contextual prompt** if evaluating anomaly-versus-defect recognition. Use only `llm_input_context_NO_LABELS.yaml` (or an even narrower ablation) as model-safe context. The attack labels are benchmark *evaluation references*, not contextual facts available to the evaluated model.

## Uncertainties and limitations

1. **No real physical sensor metadata:** This is a simulation. Manufacturer, sensor age, calibration history and maintenance records for physically installed instruments are not supported.
2. **No exact normal simulator replay:** the `.INP` demand patterns do not reproduce the distributed benchmark.
3. **Cyberattack vs data-quality defect:** Some attacks explicitly falsify signals or replay old measurements; others alter pump/valve actuation and produce genuine hydraulic anomalies. A cyberattack flag is not a generic measurement-defect label.
4. **No proof all statistical candidates are faults:** baseline normal simulation generates frequent statistical flags; per-channel graphical review and domain evidence remain important.
5. **Not a field dataset:** report BATADAL's results separately from real sensor corpora.
6. **No trained LLM or downstream LLM evaluation has been conducted in this package.** Steps 1–3 are completed; step 4 is partially supported through official attack-context matching, and ambiguous numerical flags remain unresolved.

## Sources and applicability

- [BATADAL official datasets](https://www.batadal.net/data.html): split descriptions, sampling and units, model file, and publications.
- [BATADAL official FAQ](https://www.batadal.net/faq.html): critical model-demand limitation; V2 labeling issue; attack context; measurement units.
- [Official Training Dataset 2 attack table](https://www.batadal.net/images/Attacks_TrainingDataset2.png): 7 attack dates, mechanisms, concealed signals and labeled hours.
- [Official Test Dataset attack table](https://www.batadal.net/images/Attacks_TestDataset.png): 7 test attack dates, mechanisms and concealment.
- [Original BATADAL paper](https://doi.org/10.1061/(ASCE)WR.1943-5452.0000969): challenge and simulated infrastructure.
- [U.S. EPA EPANET](https://www.epa.gov/water-research/epanet): background on EPANET network models and controls.
- **User-uploaded `CTOWN.INP`:** exact model's 7 tank bounds, pipe/pump/valve connectivity, and 20 control thresholds. These are model-specific and more applicable than generic water-network rules.
- **User-uploaded three BATADAL telemetry files:** exact dataset sizes, sampling intervals, missingness, status-flow coherence, and labels.

Each extracted field in `batadal_context.yaml` has evidence references; the companion `source_registry.json` resolves their URLs or uploaded-file provenance.
