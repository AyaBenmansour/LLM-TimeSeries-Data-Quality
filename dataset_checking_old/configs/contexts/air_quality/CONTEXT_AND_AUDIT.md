# UCI Air Quality (Dataset 360) — context and screening audit

**Scope:** Official [UCI Air Quality](https://archive.ics.uci.edu/dataset/360/air+quality), DOI [10.24432/C59K5F](https://doi.org/10.24432/C59K5F). Prepared for the FYP on time-series data-quality detection and mitigation. This is **not yet a review of Aya's derived/modified version**. No complete raw AirQualityUCI.csv/.xlsx was supplied in this turn; the official download endpoint could not be fetched into the analysis container. Consequently, no claimed counts of real-file flags, missingness, cut percentages, or retained stretches appear below.

## A. Documented facts (dataset-specific)

- Five low-cost **metal-oxide chemical sensor responses**, five pollutant **reference concentration series**, and three environmental covariates (`T`, `RH`, `AH`). Hourly *averages* from a deployed roadside monitoring platform in an Italian urban area. [UCI-360](https://archive.ics.uci.edu/dataset/360/air+quality)
- UCI documents missing code `-200` and explicitly mentions cross-sensitivity and sensor/concept drift. The official description says March 2004 to February 2005 and `9358` observations; some secondary codebooks instead show April 2005. **The source-file start/end, actual row count, and hour continuity must be computed locally, not guessed from the webpage.** [UCI-360](https://archive.ics.uci.edu/dataset/360/air+quality)
- The `(GT)` fields are pollutant concentration measurements reported by UCI as coming from a co-located **certified analyzer**. They provide better external context for calibration than the five MOX responses, but are **not certified defect-free at every individual timestamp**. [UCI-360](https://archive.ics.uci.edu/dataset/360/air+quality)
- `PT08.S5(O3)` is **O3-targeted**, but there is **no `O3(GT)` field** in the UCI source; do not invent one. [UCI-360](https://archive.ics.uci.edu/dataset/360/air+quality)
- `T` is temperature (°C), `RH` is relative humidity (%), and `AH` is absolute humidity. UCI does **not clearly state the AH unit** in the public description. The exact model, age, calibration schedule, site coordinates, timezone, daylight-saving timestamp handling, and individual event logs remain **unknown**.
- License notice on the UCI webpage is **internally inconsistent**: its license block gives **CC BY 4.0**, while dataset information says research-only and excludes commercial use. Confirm terms before redistributing modified measurements. [UCI-360](https://archive.ics.uci.edu/dataset/360/air+quality)

## B. Scientific context — relevant, but not timestamp-specific proof

1. The [original sensor-calibration study](https://www.sciencedirect.com/science/article/pii/S0925400507007691) documents an on-field calibration approach for benzene estimation. Source-derived claim: a conventional/reference measurement and a low-cost sensor response have **different meaning and units**. A PT08 reading need not equal the named pollutant concentration.
2. A related [CO, NO2 and NOx calibration paper](https://www.sciencedirect.com/science/article/pii/S092540050900673X) discusses mapping multi-sensor responses to pollutant concentration. This is background for evaluating *changes in calibration relationships*, not a fault-label file.
3. The [metal-oxide sensor sensitivity review](https://pmc.ncbi.nlm.nih.gov/articles/PMC3264469/) and [temperature/humidity drift study](https://pmc.ncbi.nlm.nih.gov/articles/PMC9101743/) explain that sensor response can be influenced by temperature, humidity and other gases. These are **general mechanisms**; they do **not** establish that a particular timestamp contains a defect.
4. A genuine roadside pollution episode may cause unusually high concentrations and simultaneous changes across several channels; this is a **plausible hypothesis**, not an observed labelled event in UCI.

## C. Recommended per-channel evaluation uses

| Channel group | Recommended use | What to avoid |
|---|---|---|
| `(GT)` reference concentrations | Detect missing values; review implausible values; provide pollutant context for sensor responses | Treat `GT` as absolute proof of zero data defects, or compare it directly to PT08 response numbers |
| `PT08.S1`–`PT08.S5` | Explore relative calibration stability, missingness, flat runs, contextual inconsistency and injected defects | Arbitrary numeric physical bounds; label natural sensor drift as a verified defect without calibration evidence |
| `T`, `RH`, `AH` | Contextual covariates for MOX response; detect missingness and statistically unusual weather changes | Treat statistical outliers as definite sensor failures; assume undocumented AH unit |
| All 13 channels | Per-channel candidate clean intervals; multivariate intersection across required channels | Drop complete rows whenever a single independent reference field is missing |

**Recommended defect families:** Missing values, short and sustained bias/scale changes, drift, flat-line, irregular timestamps, spikes/glitches, and contextual inconsistencies. Hourly averages are less suitable for characterising very brief spikes and high-frequency bursts than datasets with millisecond sampling. High pollutant readings are **not** ground-truth data defects.

## D. Differences from the very first `dqcheck/configs/air_quality.yaml`

| Original assumption | Decision for this version |
|---|---|
| `timezone: Europe/Rome` | **Remove:** UCI does not verify timezone or DST encoding. Preserve naive timestamps; flag unusual intervals for review. |
| `CO(GT): max 20`, `NOx(GT): max 2000` and analogous ceilings | **Remove:** not established by data documentation. Do not automatically cut legitimately high pollution. |
| `PT08 max 3000` | **Remove:** sensor-response units/scale are not documented as such a physical limit. |
| `AH unit: g/m3`, `AH max 3` | **Do not assert:** official AH unit/scale are unclear in the public description. |
| `clipping: auto: true` | **Disable:** repeated extrema alone are not proof of clipping. |
| All windows at least 7 days | **Replace with configurable minimum** (24 points in pilot); individual injection families should set own minimum requirements. |
| `real_defects.csv` as truth | Output `screening_flags.csv` + unresolved `contextual_review_queue.csv`, not verified labels. |
| Automatic classification using a datasheet | Require time-specific evidence for any event or defect decision; facts about sensor type alone are insufficient. |

## E. Verification workflow (four stages)

1. **Extract context:** Completed from official metadata and relevant peer-reviewed literature; stored with source URLs and applicability levels in `air_quality_context.yaml`.
2. **Validate context:** The schema distinguishes authoritative dataset facts, general scientific knowledge, and unknown details. Manual check of source links remains desirable; no time-indexed event labels have been invented.
3. **Screen raw values:** `screen_air_quality.py` is implemented and passes synthetic regression tests; **not executed on the complete official data in this environment** due the download limitation. Output is only candidate reference segments and suspicious flags.
4. **Contextual verification:** No raw-data flags are yet available to adjudicate. No timestamp-specific confirmed events, anomaly labels, or sensor-fault labels have been created. `contextual_review_queue.csv` is generated upon screening, and needs independent evidence/review.

## F. Decision and methodological cautions

**Keep UCI Air Quality as a core context-rich environmental sensor candidate**, particularly for missingness, sensor-versus-reference calibration relationships, humidity/temperature-related contextual effects, and data-quality false alarms during natural pollution variability. **Do not presume it is clean** and **do not classify unsupervised flags as verified defects**.

When obtaining the actual files, inspect both the CSV and its official XLSX version for formatting/row discrepancies, report raw hashes, determine actual timestamp coverage, quantify missingness by channel, identify genuine per-channel candidate segments, then review contextual flags. If an Aya-specific derived dataset is supplied, repeat the audit on those exact bytes and document how it differs from the official source.

**Final context inspection:** The label-free static file now also records the officially documented `-200` missing-value encoding. This is parsing metadata only; no per-timestamp defect or event labels were added. A full-file empirical audit remains pending because the actual Air Quality data were not supplied.
