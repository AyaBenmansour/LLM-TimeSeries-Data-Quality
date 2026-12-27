# Smart Factory: verified sample-pair comparison and context notes

**Scope.** Five XES subprocess pairs provided in `pairs.zip`, associated with the `WF_101_0` workflow. This report does **not** screen the full 1+ GB dataset and does **not** certify that any version is defect-free.

## Verification table

| Machine activity | Curated (`cleaned`) observations | Original (`issues`) observations | Present only in curated |
|---|---:|---:|---:|
| `/hbw/unload` | 4,892 | 4,856 | 36 |
| `/vgr/pick_up_and_transport` | 3,296 | 3,264 | 32 |
| `/ov/burn` | 1,257 | 1,233 | 24 |
| `/mm/mill` | 8,637 | 7,856 | 781 |
| `/sm/sort` | 13,460 | 12,936 | 524 |
| **Total** | **31,542** | **30,145** | **1,397** |

All 30,145 records in the original version match curated-version records on subprocess event index, device URI, observation URI, interaction type, timestamp, and value. The 1,397 additional curated records all lie at the **beginning of the first subevent** (the first ~0.405–0.421 s of the task). No shared point has a corrected numeric value in these samples. This proves paired equivalence in this subset, **not** that the entire publisher's cleaning procedure only trims/restores initial timestamps.

## Machine and sensor context

- **hbw_2 — /hbw/unload:** unloading a empty bucket from slot 0. 28 streams; 0 three-component vibration streams; start discrepancy 0.406 s.
- **vgr_2 — /vgr/pick_up_and_transport:** picking up and transporting the workpiece from the high_bay_warehouse to the dm_2_sink. 16 streams; 0 three-component vibration streams; start discrepancy 0.405 s.
- **ov_1 — /ov/burn:** burning the workpiece of size regular and thickness thinfor 10 seconds. 11 streams; 0 three-component vibration streams; start discrepancy 0.407 s.
- **mm_1 — /mm/mill:** transporting the workpiece from the initial to the mill, milling it and transporting it to the initial afterwards. 16 streams; 2 three-component vibration streams; start discrepancy 0.406 s.
- **sm_1 — /sm/sort:** sorting the workpiece which is located at initial without using the nfc reader into the predefined ejection location none. 19 streams; 2 three-component vibration streams; start discrepancy 0.421 s.

Observed sensor families include crane positions and targets, motor actuator speeds, optical/light barriers, position switches, compressor power and pressure, oven and machine temperature, color sensor reflections, NFC state/UID data, and vector vibration streams from ADXL345 accelerometers. These labels derive from the XES sensor and observation URIs. A URI is **not** by itself evidence of physical units, calibration, or valid operational bounds. Sensor types and manufacturer-model mappings require ontology review.

## Sampling and eligibility caveats

- Within the selected samples, common scalar/binary channels have typical intervals near **0.203 s**, selected temperature/pressure channels near **0.101–0.103 s**, and some vibration channels near **0.0007–0.00156 s**. These are empirical medians, not globally guaranteed fixed rates.
- Vibration values are **3-component string arrays** such as `[0.5494, -0.0785, 10.0454]`; parse and retain their three axes, not as a single numeric scalar.
- NFC/ID and other discrete streams have different event-driven timing and must not be treated as regular numeric signals. Missing/blank observation specification is recorded but **not yet diagnosed**.
- Physical machine operation includes motion, pressure transitions, motor switching, color detection, and oven heating; a sudden change can be a legitimate **process event**, not a measurement defect.
- Do not concatenate event logs from different machine tasks. Between-task inactivity is not automatically sensor missingness.

## Exploratory structural screening of the curated sample

Across **422 event-specific sensor streams**, the parser found **0 invalid timestamps**, **0 duplicated per-event sensor timestamps**, **0 invalid binary states**, and **0 malformed three-axis vector readings**. It also found:

- **30 empty values** in an untyped/unspecified color-related observation under sorting (`SM_1`). These are not automatically a defect; the stream indicates an observation specification of `[color]`, and the event semantics must be checked.
- **46 `NaT` values** in NFC identification streams. An absent identifier can be normal when no tag is present; these are *review candidates*, not automatically missing sensor data.
- **663 long inter-observation intervals**, by a deliberately broad >5× within-event median-step rule, across 12 vibration stream/event combinations. These may reflect buffering, nonuniform sampling, or genuinely missing measurements. The nominal acquisition policy was **not** independently established, so no defect label is assigned.

This exploratory screen is **not** a verified clean-segment qualification and makes **no claim** that these event groups are clean. It identifies exactly which details require activity-aware checks.

## Stage status and scientific decision

1. **Context extraction:** Complete for these five activities and their recorded sensor/actuator identities. Official README and BPMN source relationships checked; external ontology linked, entity-specific bounds still pending.
2. **Context validation:** Recorded facts source-backed, but device units/physical ranges/maintenance histories remain unknown.
3. **Structural comparison:** Verified all five supplied pairs and all 31,542 curated points. **A unified full-dataset cleanliness screen has not been executed here.**
4. **Contextual adjudication:** All observed cross-version differences are missing-prefix samples in the original version. Their causal origin is not proven, and neither version is certified clean.

**Recommendation:** Retain Smart Factory as a **complementary context-dependent and short-duration injection dataset**, after conservative per-task and per-sensor qualification. Prioritize scalar motion, pressure, and temperature channels for simpler experiments, and three-axis vibration channels for well-defined glitch/burst experiments. Keep machine-operation and control metadata separate from ground-truth defect labels.

## Evidence

- Uploaded publisher README and XES files; `WF_101.bpmn` for workflow tasks.
- [Original dataset DOI](https://doi.org/10.6084/m9.figshare.20130794).
- [Official FTOnto ontology repository](https://gitlab.rlp.net/iot-lab-uni-trier/ftonto).
- [DataStream XES specification](https://doi.org/10.3390/fi15030109).

## Reproduce

1. Put the uploaded `pairs.zip` and `smart_factory_five_pairs_to_upload.csv` beside `smart_factory_pair_compare.py`.
2. Install `lxml` and run `python smart_factory_pair_compare.py --zip pairs.zip --pairs smart_factory_five_pairs_to_upload.csv --out results`.
3. Inspect `comparison_summary.json`, `sensor_pair_comparison.csv`, and `sensor_profiles.csv`.

**Important:** Original and cleaned versions use different XML encodings of sensor timestamps/values (`key`/`value` versus namespaced attributes). The supplied parser handles both. Do not parse one format only.
