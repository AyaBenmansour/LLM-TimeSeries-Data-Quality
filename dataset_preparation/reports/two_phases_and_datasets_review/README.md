# Feedback on the Two Phases and Their Datasets report

**Reviewed document:** `Two_Phases_and_Datasets_Report.pdf` (17 PDF pages)  
**Review date:** 30 December 2026  
**Purpose:** Team discussion, factual corrections and methodological improvements before supervisor review.

## 1. Overall assessment

The two-phase research design is sound, and all eight proposed Phase 2 datasets correspond to genuine research resources. There is no evidence that the datasets themselves were fabricated.

However, several statements describe an older version of the checker and injector. Other statements present preliminary statistical observations, suitability hypotheses or proposed settings as established scientific facts.

This review distinguishes:

- **Correct:** supported by the repository or original publication.
- **Correction:** contradicted by the current implementation or requires a scientifically more precise formulation.
- **Verify:** not independently reproduced from the original selected files; do not treat as a confirmed statistic.
- **Discuss:** a proposed methodological decision that still needs team approval.

The Phase 1 findings were compared with the current repository, configuration and pilot artifacts. For Phase 2, the publications and publisher repositories support the existence and broad nature of the datasets. The selected raw files and counting scripts were not available in the reviewed local repository, so the precise Phase 2 counts have **not** been independently reproduced.

## 2. Corrections to Phase 1

### 2.1 Current status and pilot results (Summary and Section 8)

**Correction.** The report describes the rebuild and pilot as future work. Both have already been performed for engineering characterization.

| Dataset | Requested injections | Accepted injections |
|---|---:|---:|
| Eye2Sky (T, DHI, GHI, DNI) | 288 | 279 |
| Batch distillation (T703) | 171 | 161 |
| Utrecht (P_AC) | 144 | 143 |
| SensorScope (temperature) | 153 | 153 |
| Intel Lab (temperature) | 117 | 113 |
| **Total** | **873** | **849** |

- 65,844 observation regions and 53,140 candidate pilot blocks were rebuilt.
- 2,458 evaluation windows were generated from the accepted synthetic cases.
- All 126 accepted missingness injections matched their requested rounded counts over eligible observations.
- The pilot uses training data only, with severity levels 0.2, 0.5 and 0.8.
- No LLM evaluation, fine-tuning or benchmark-scale injection has been completed.

Accepted means an engineering-valid synthetic transformation under the current checks; it does not certify realistic physical behaviour or easy identifiability. The drift and noise examples require further review.

Evidence: [rebuild and pilot report](../PHASE1_REBUILD_AND_PILOT.md), [pilot verification summary](../../../defect_injection/results/phase1_pilot_verified/verification_summary.csv) (generated locally; may not be tracked in Git).

### 2.2 Dataset descriptions and selection (Sections 4.2–4.4)

| Claim in the report | Finding and requested correction |
|---|---|
| 33 normal Batch experiments retained | **Outdated.** 119 experiments are published, 38 normal runs were processed in the rebuild, and 36 ternary runs are eligible for the current allocation. The older 33-run selection must be described as historical. |
| Utrecht has three companion homes | **Outdated.** The initial pilot allows at most two companions. Selection must be fixed using training information, not selected in response to the injected defect. |
| Utrecht segments never exceed a day | **Outdated as a general claim.** Daylight is a pilot selection stratum; nights and expected absences remain in the rebuilt data. Distinguish archived coverage, candidate regions and daylight injection policy. |
| Intel is only usable for short defects and some biases | **Pilot policy, not an inherent limitation.** Current restrictions reflect candidate suitability and companion evidence, not impossibility. |
| Drift and scaling tested on four datasets (Table 8) | **Outdated for the current pilot.** Accepted pilot drift and scaling appear in Batch, Eye2Sky and Utrecht; SensorScope drift/scaling were deferred because adequate comparable peer coverage was not established. Intel drift/scaling were also deferred. Distinguish intended coverage from realized coverage. |
| SensorScope stations with unexplained warm readings | Retain the observations and record suspicion; do not infer a confirmed sensor defect without supporting documentation. |
| All five sources were prepared or checked by their publishers | Qualify by dataset and edition. Intel and SensorScope reference files are not certified fault-free simply because an earlier benchmark describes them as clean. |

The [current rebuild report](../PHASE1_REBUILD_AND_PILOT.md) is authoritative for current pilot scope. The older [suitability study](../../06_defect_suitability_per_dataset.md) is useful historical evidence, not necessarily current policy.

### 2.3 Eye2Sky humidity and temperature

**Correction.** The humidity difference is approximately **+6 percentage points of relative humidity** between OLUOL and OLWIN, not a proven absolute 6% calibration error.

The earlier analysis reported:

- 41,333 minutes at exactly 100% RH, distributed across 279 runs.
- Longest continuous plateau: 2,573 minutes.
- A median OLUOL–OLWIN difference of +6 percentage points.

These observations suggest possible clipping or bias; neither station alone establishes the physical truth. Preserve them as suspicious patterns unless independently documented.

Similarly, temperature agreement around 0.1 °C must not be described as absolute measurement accuracy. Agreement, manufacturer specifications and absolute accuracy are different concepts.

Evidence: [Eye2Sky investigation](../../research_notes/01_eye2sky.md).

### 2.4 Timing, gaps and expected absence

**Correction.** A missing observation is not always a defect. An intentional shutdown, night-time recording policy, pre-installation period or planned maintenance can result in expected absence. A genuine event or operational absence must be distinguished from unexpected missingness and unknown causes.

The current checker/preparation approach preserves raw sources, reports irregular sampling, starts new clock periods for unresolved reversals, canonicalizes identical copies and protects conflicting measurements rather than automatically discarding every affected channel. Minor gaps do not automatically require a split.

For Intel, explain the epoch counter as a nominal sampling coordinate within an appropriate recording period (30 seconds per step), not a guaranteed accurate absolute wall-clock timestamp. The 2 March disturbance is excluded from pilot injection and preserved for structural audit.

Dataset-specific maximum-gap thresholds used in the rebuild are pilot settings, not scientifically validated cutoffs. Keep segmentation independent of evaluation window length.

## 3. Corrections to the injection methodology (Sections 4.5–4.8)

### 3.1 Statistical reference and leakage

**Correction.** The current pilot does not calculate all statistical fences using the whole series. It uses six non-overlapping calibration blocks distributed across training time for each target.

The default robust scale is:

`S = (Q3 - Q1) / 1.349`

Contextual defects can also depend on local characteristics. The current local neighborhood size is a pilot setting, not a scientifically justified universal choice. The final scale, duration and local neighborhood should be reviewed per dataset and channel without fitting reference statistics on final test observations.

Evidence: [pilot report](../PHASE1_REBUILD_AND_PILOT.md), [reference implementation](../../../defect_injection/src/tsdq/reference.py).

### 3.2 Glitch eligibility

**Team direction to retain.** A short contextual glitch should start from an original recorded value that is inside both the local and global statistical intervals; after injection, the value should leave the local interval but remain inside the global interval.

This is an injection eligibility rule, not a native-fault annotation. Its implementation is still identified as pending in [TEAM_DECISIONS](../../TEAM_DECISIONS.md).

### 3.3 Burst versus noise — remove the artificial duration distinction

**Aya explicitly rejects the current rule.**

The current preset uses a 20-reading boundary: burst supports must be shorter than the configured noise minimum, and noise supports must contain at least 20 readings. This was an artificial method of reducing overlap between defect classes; it is not a physical distinction.

**Requested correction:** remove the universal burst/noise duration separation in the final injection methodology. Do not require a burst to have fewer readings than a noise episode merely to make classification easier.

Proposed distinction for team review:

- **Burst:** a transient, localized disturbance with a coherent error profile or clustered excursions, typically with a discernible onset and recovery (or a separately declared non-recovery variant).
- **Noise:** increased residual variability relative to the expected signal, represented by stochastic perturbations; the intended effect is increased fluctuation rather than a specific coherent excursion.
- Their durations may overlap. A seven-reading disturbance represents approximately seven seconds in Batch but fourteen minutes in SensorScope; evaluate physical duration and signal dynamics per dataset/channel.
- Some realizations may be inherently ambiguous. Do not manufacture artificially separable classes or present a statistical eligibility check as proof of the physical cause.
- Any minimum sample count needed to estimate a residual scale is a numerical feasibility requirement, not a taxonomy definition.

Relevant current settings: `noise_min_samples: 20` for global/contextual bursts and `min_samples: 20` for noise in [pdf_v1.yaml](../../../defect_injection/configs/presets/pdf_v1.yaml). Review the generator and validation tests as well before changing the implementation.

**Status:** rejection of the universal boundary is recorded here. The proposed replacement definition, dataset-specific settings and code changes remain to be implemented and validated; this feedback file does not modify the injector.

### 3.4 Long defects and existing imperfect measurements

The report must consistently state the following agreed distinction:

- Short defects must not be injected on reconstructed/interpolated observations.
- Long defects may traverse and modify interpolated values and may span native missingness or other existing defects, when scientifically suitable.
- An absent numerical value remains absent; long support does not mean inventing a value for that gap.
- A changed interpolated measurement is not a measured ground-truth recovery target.
- Native and synthetic defects must be distinguishable in private provenance.

Long defects must not be categorically rejected just because their support contains imperfections. Real failures can coexist. Synthetic overlap between different newly injected defects is a separate experiment; the first pilot uses one injection per individual copy.

### 3.5 Saturation, noise and drift realism

| Topic | Correction or improvement |
|---|---|
| Saturation | Distinguish documented hardware-limit clipping from synthetic quantile-based clipping. The latter must not be described as an actual manufacturer limit. |
| Noise | The generator targets increased residual noise scale, not simply increased total signal variability. Natural trends should not dominate the noise baseline. |
| Drift | The current linear additive drift can dominate a nearly flat native signal, producing steep straight lines. Batch offsets in the pilot ranged approximately 13.5–41.3 °C over 131–257 seconds. These are engineering-valid transformations, not demonstrated realistic sensor drift rates. |
| Severity | Call the 0–1 parameter normalized injection severity. It is not a calibrated measure of application impact or actual physical failure severity. Review magnitude and duration independently later. |
| Companion sensors | They may reduce ambiguity, especially for drift, bias and scaling; they are not a universal requirement for detecting drift. Historical behaviour, process constraints and known events can also help. |

### 3.6 Missingness mechanisms

**Correction.** The report's MCAR/MAR/MNAR examples are accessible but incomplete. In formal terms, MCAR does not depend on observed or unobserved values; MAR assumes that missingness is independent of unobserved values conditional on observed data; MNAR allows dependence on unobserved values even after conditioning on observed data.

The injected mechanism is known from the generator, but the observed masked series does not in general uniquely identify the mechanism. Consequently:

- Preserve expected absence separately from unexpected missingness.
- Do not label unknown native gaps MCAR by default.
- Use known synthetic mechanisms, or native mechanisms supported by external evidence, for mechanism classification.
- Provide companion information consistently across all mechanisms to avoid revealing the injection label through input format.
- Report uncertainty and distinguish intended mechanism from realized missingness rate/pattern.
- Hardware limits are possible contextual examples, not mandatory MNAR triggers.

## 4. Phase 2 dataset verification (Sections 5–6)

All eight candidates correspond to real published research resources. The following notes distinguish confirmed source descriptions from unverified local statistics.

| Dataset | Supported by original sources | Must verify or correct |
|---|---|---|
| PyHydroQC | Aquatic sensor data reviewed, corrected and labelled by technicians. | Distinguish six sites from variables. Reproduce 7.1M values, 4,608/3,072 labelled errors, 464 empty values, 203 labelled-but-unchanged values and percentages of unlabelled changes. Investigate technician-corrected measurements for mitigation, not only detection. |
| oddwater | Research on real water-quality technical outliers; publisher vocabulary includes spikes, offsets, persistent values, variability, drift, clusters and missingness. | Reproduce 57 events and the 21 mapped to our taxonomy. Map actual labelled examples, not merely possible publisher categories. |
| Wastewater | Two years of real plant measurements, two-minute sampling. | Verify automatic flag semantics and the 24,238 periods / approximately 5% figure. Count periods and measurements separately. Evaluate agreement with automatic flags, not expert-confirmed defect detection. Stable measurements may be appropriate. |
| Bremen (AssureSense) | Real sensors aged or deliberately damaged by heat, with healthy references and tolerance-based labels. | Verify exact selected sensors, label meaning, timing and availability of healthy companions. Physical degradation is distinct from post-recording mathematical injection. |
| Smart Factory | Real recorded factory logs with externally injected missing values, missing sensors and time shifts. | Do not declare 300 of 316 time-shift cases absent solely from the first observed timestamp. Directly compare paired original/corrupted recordings and metadata. Reproduce the 16 selected cases and 104 missing values. |
| Berkeley Lab | External building fault benchmark with documented outdoor temperature biases of ±1, ±2 and ±4 °C. | Identify exact simulated subset; the broader publication also includes facility measurements. Verify 162 faulty and 27 normal days. Mixed-air temperature is comparable to outdoor temperature only under appropriate operating conditions. |
| Continuous distillation | 28 experiments, approximately 630 hours, detailed metadata including process and sensor anomalies; both induced and naturally occurring anomalies exist. | Reproduce 37 problems, 11 sensor and 26 process problems, and 11 proposed normal experiments from the metadata. Distinguish sensor faults from genuine process abnormality. |
| GPS walking | Real trajectory errors manually labelled against routes and maps, with repair evaluation. | Verify 10,754 positions and 236 corrected points from data. Human-estimated corrections are reference values, not guaranteed exact positions. Treat as supplementary cross-domain mitigation evidence. |

### 4.1 Phase 2 label quality is not uniform

External labelling and naturally occurring faults are not synonymous.

Recommended reporting strata (not additional phases):

| Stratum | Examples | What performance means |
|---|---|---|
| Technician/researcher annotated measurements | PyHydroQC, oddwater, GPS | Agreement with external annotations/reference corrections. |
| Physical sensor degradation | Bremen | Detection of actual degraded sensors in controlled or observed settings. |
| Industrial process/sensor anomaly metadata | Continuous distillation | Differentiation of genuine process behaviour and sensor data-quality defects. |
| Automatic monitoring flags | Wastewater | Agreement with operational quality-control rules, with possible label noise. |
| External synthetic/simulated faults | Smart Factory, selected Berkeley Lab data | Generalization beyond our own injection generator, not proof of naturally occurring defect detection. |

Report these strata separately before any aggregated score. Only evaluate taxonomy subtype or severity when the external evidence supports that label. Do not invent missing labels. An unlabelled unchanged observation is an operational negative in some benchmark protocols, not proof that it is defect-free.

### 4.2 Independence of Phase 2

**Discuss; recommendation: do not use Phase 2 normal subsets for Phase 1 development initially.**

Section 5.3 proposes adding defects to normal parts of Berkeley Lab and continuous distillation. Our existing Phase 1 sources already provide diversity. Keeping all Phase 2 recordings external avoids weakening the evaluation's independence through shared system characteristics, acquisition or calibration context.

If a later experiment deliberately uses such subsets, document it as a different evaluation design rather than the primary independent Phase 2 benchmark.

### 4.3 Additional points

- The claim that GPS is the only dataset with corrected reference values needs revision: PyHydroQC provides technician corrections that may also support mitigation.
- Small subtype counts are not sufficient for stable performance estimates. Report the numerator/denominator and uncertainty, not unsupported generalization.
- Office heating exclusion: the original publication describes partial expert annotation with several fault categories. The alleged fan-state/label equivalence in the selected local file needs reproducible rows and a cross-tabulation before concluding that the benchmark's labels merely repeat fan state. Excluding the dataset pending verification is reasonable.
- The LEAD1.0 example of approximately 100 person-hours for annotating 1,413 energy-meter series is supported by the original paper. It illustrates annotation cost, not that all types of anomaly annotations are equally reliable.

## 5. Evaluation decisions still to discuss

1. **Scoring tasks:** define separately detection, localization, subtype classification, normalized severity estimation, preservation of genuine events and mitigation.
2. **Untouched versus injected data:** compare predictions on identical source coordinates. A report on the untouched copy is not automatically a false alarm; it may be a native defect or a genuine event.
3. **Context:** show the same available companions and relevant operational facts across classes. Do not hide dates categorically if seasonality, DST or documented events matter. Hide private labels and injection metadata.
4. **Split and windowing:** retain group-wise approximate 70/15/15 as the current pilot policy, with operating point/site/time grouping as appropriate. Keep blind 300-reading windows as a baseline, not an immutable final choice.
5. **Injection realism:** review per-channel amplitude, duration, residual noise, drift and flatline feasibility before full generation; do not assume an engineering acceptance check certifies physical realism.
6. **Phase 2 scoring:** freeze the Phase 1 method and predefine Phase 2 selections, label mappings, scoring units, handling of ambiguous annotations and metrics before evaluation. Distinguish exploratory dataset inspection from tuning on test outcomes.

## 6. Recommended next actions

- [ ] Update the report's Phase 1 status and numerical coverage using the verified current artifacts.
- [ ] Correct statistical-reference, companion, saturation, missingness and severity descriptions.
- [ ] Remove the artificial burst/noise duration distinction from the final design; review and test the generator before the next pilot.
- [ ] Obtain the selected Phase 2 raw files, exact versions and analysis scripts from the team member who investigated them.
- [ ] Reproduce every Phase 2 numerical claim, with the exact file, channel, observation/event counting unit and filter documented.
- [ ] Validate mappings to our nine defect families, including genuine events and unknown cases.
- [ ] Separate evaluation strata according to label provenance.
- [ ] Resolve outstanding injection realism issues and agree on the scoring protocol before full-scale injection.

## 7. Original sources used in the review

- [Eye2Sky dataset](https://zenodo.org/records/12804613)
- [Batch distillation publication](https://doi.org/10.1038/s41597-026-07124-3)
- [Utrecht PV dataset](https://zenodo.org/records/10953360)
- [PyHydroQC publication](https://doi.org/10.1016/j.envsoft.2022.105364) and [package repository](https://github.com/AmberSJones/PyHydroQC)
- [Leigh et al., water-quality anomaly detection](https://arxiv.org/abs/1810.13076) and [Talagala et al., technical outliers](https://doi.org/10.1029/2019WR024906)
- [Wastewater dataset, v4](https://doi.org/10.17632/xmbxhscgpr.4)
- [Bremen sensor data publisher repository](https://github.com/ComNets-Bremen/ComNets-Real-Sensor-Data)
- [Smart Factory publication](https://doi.org/10.3390/iot6040063) and [dataset](https://doi.org/10.5281/zenodo.15487019)
- [Berkeley Lab building fault benchmark](https://doi.org/10.1038/s41597-020-0398-6)
- [Continuous distillation publication](https://doi.org/10.1038/s41597-026-08308-7) and [dataset](https://doi.org/10.5281/zenodo.17628963)
- [GPS trajectory cleaning publication](https://arxiv.org/abs/2411.01214)
- [Office heating dataset publication](https://doi.org/10.1016/j.dib.2024.110956)
- [LEAD1.0 publication](https://doi.org/10.1145/3538637.3539761)

**Conclusion:** keep the overall two-phase design. Revise the outdated implementation descriptions and avoid treating unverified counts, suspicious patterns or weak external quality flags as unquestionable ground truth. This is a feedback document, not an approved replacement protocol or a change to the checker/injector.
