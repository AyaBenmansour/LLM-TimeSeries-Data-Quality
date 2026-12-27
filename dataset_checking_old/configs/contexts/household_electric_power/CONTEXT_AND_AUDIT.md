# UCI Household Power Consumption — source-grounded context and data-quality screening

**Dataset:** Individual Household Electric Power Consumption (UCI ID 235)  
**Review scope:** Phase 1 context extraction, Phase 2 context validation, Phase 3 deterministic screening, Phase 4 evidence-based contextual review (partial, no timestamped events).  
**Review date:** 2026-12-05  
**Source file:** user-provided `individual+household+electric+power+consumption.zip` (SHA-256 is in `outputs/screening_summary.json`).  
**Status:** **Qualifiable for controlled injection after review; not certified clean; no independently verified real process anomaly annotations.**

## 1. Verified dataset context

| Fact | Description | Evidence |
|---|---|---|
| Physical system | One household in Sceaux, approximately 7 km from Paris, France | UCI [1] |
| Data period | 16 Dec 2006 to 26 Nov 2010 (observed file: 2006-12-16 17:24 to 2010-11-26 21:02) | UCI [1]; data scan |
| Resolution | One row per minute | UCI [1]; data scan |
| Sampling clock | Strictly 60 seconds between all consecutive records in this uploaded file | Direct data scan |
| Licensing | CC BY 4.0 | UCI [1] |
| Primary site instrumentation | Specific meter models, installation date, sensor age and calibration are **not documented** in the retrieved dataset record | Evidence gap |
| Timezone / DST | **Not documented**. Sceaux being in France is not enough to assert `Europe/Paris` localization of these timestamps | Evidence gap |
| Ground-truth event log | None found in the primary dataset materials; no source-supported appliance switching / maintenance / outage times | Evidence gap |

### Recorded variables and real appliance context

| Column | Documented meaning | Unit reported by UCI | Relevance for screening |
|---|---|---|---|
| `Global_active_power` | Minute-averaged active power of the household | kW | Abrupt legitimate changes are possible when appliances switch |
| `Global_reactive_power` | Minute-averaged reactive power of the household | UCI says **kilowatt** | **Preserve published unit:** kVAr is conventional physically, but the UCI field does not verify that correction |
| `Voltage` | Minute-averaged electrical voltage | V | Local deviations can be screened, but not automatically called sensor spikes |
| `Global_intensity` | Minute-averaged household current | A | Approximate cross-check with power and voltage, allowing for averaging/rounding |
| `Sub_metering_1` | Kitchen group: dishwasher, oven, microwave; hot plates are gas-powered | Wh per minute | Group switching is real; zero is often normal |
| `Sub_metering_2` | Laundry room group: washer, tumble-drier, refrigerator and light | Wh per minute | Group aggregate, **not** an individual appliance measurement |
| `Sub_metering_3` | Electric water-heater and air-conditioner | Wh per minute | Real on/off cycling can generate plateaus and abrupt steps |

All appliance associations are from the UCI original metadata [1], not inferred from the numerical values. A submeter measuring a group cannot establish that a specific appliance switched at a particular timestamp.

### Electrical relations useful for review

**Remaining household energy** per recorded minute is documented by UCI [1]:

`rest_Wh = Global_active_power * 1000 / 60 - (Sub_metering_1 + Sub_metering_2 + Sub_metering_3)`.

A negative value is *suspicious*, not unconditionally defective: rounding, aggregation and unsynchronized readings may matter. The original screening config uses a **1.5 Wh exploratory tolerance**; this must be documented as a heuristic, not as a manufacturer-stated uncertainty.

**Power-current relation:** when RMS voltage/current and average active power are measured consistently over the same interval, a physical inequality applies. However, the dataset stores **separately minute-averaged** P, voltage and current, not documented synchronized waveform-derived RMS values. In particular, `mean(P) <= mean(V) * mean(I)` is **not** an exact mathematical identity; the mean of a product generally differs from the product of means. The original checker used an exploratory 0.5 A tolerance, but that is **not** a calibrated instrument uncertainty. This proposed relationship is only a qualitative review aid, not an automatic-cut rule.

**Grid voltage reference:** a historical French low-voltage framework uses nominal 230 V and a 10-minute voltage assessment basis [4]. The one-minute voltage column is not equivalent to a certified 10-minute power-quality measurement. A single 254 V reading must **not** be automatically labeled a data defect. In addition, the recording spans regulatory changes; applicability to this house/sensor was not documented.

**Normal appliance changes:** general NILM literature [5] describes abrupt power transitions when devices switch on and off. This supports the alternative explanation that a *power step* may be genuine. It does **not** provide source-backed timestamps for the actual household.

## 2. What the uploaded file actually contains

| Deterministic finding | Result | Interpretation |
|---|---:|---|
| Observations | 2,075,259 | Matches UCI [1] |
| Timestamp first → last | 2006-12-16 17:24 → 2010-11-26 21:02 | Naive/unlocalized timestamps |
| Invalid/duplicated timestamps | 0 / 0 | No timestamp-level missing rows identified |
| Non-60-second consecutive intervals | 0 | Strict minute cadence, as stored |
| Missing-value rows | 25,979 (1.251844%) | **Confirmed missing measurements**, cause unknown |
| Distinct missing-value intervals | 71 | Existing real missingness retained in flags, not hidden |
| All-seven-channel exact freeze | **1 interval, 400 minutes**, 2008-10-06 10:09–16:48 | Strong **candidate** logger/data freeze, not independently confirmed |
| Voltage two-pass robust local-deviation candidates | 162 points in 111 intervals | Statistical flags only; can be legitimate supply changes |
| Submeter energy remainder below −1.5 Wh | 10 rows | Physical-accounting **candidates**, not ground truth |
| Voltage >253 V (one-minute samples) | 57 points in 24 intervals | Engineering-context review; NOT a hard defect threshold |
| 10-min rolling voltage mean >253 V | 4 **overlapping rolling windows** | Not 4 independent power-quality events; cannot prove legal violation |
| Approximate P/V/current check under 0.5 A tolerance | 0 candidates | Supports general internal consistency under this *chosen* tolerance |

**Crucial parsing detail:** in the uploaded file, all seven measurement fields are missing together in those 25,979 rows. The first six numeric fields contain `?`; `Sub_metering_3` is empty. A correct parser must normalize **both** to missing data. The timestamps themselves remain present.

**Longest missing interval:** 2010-08-17 21:02 to 2010-08-22 21:27 (7,226 minutes). Another large interval from 2007-04-28 to 2007-04-30 corresponds to the original UCI description's missingness example.

**Exact freeze values:** 2008-10-06 10:09 to 16:48, every minute: `P=0.360 kW`, `Q=0.078` in published units, `V=241.18 V`, `I=1.6 A`, and submeters `(0, 0, 1) Wh`. All seven figures repeat exactly for 400 minutes. Context cannot currently explain this with a legitimate operational event, so a recording freeze is plausible but should remain **provisional**.

## 3. Decisions after contextual verification

| Finding | Initial context-based disposition | What would confirm/refute it? |
|---|---|---|
| Explicit missing measurements | Observed data-quality **missingness**. Exclude these records from clean-injection reference; preserve the original holes for real-missingness evaluation. | The missing values are directly verifiable in the file; acquisition cause remains unknown. |
| Full-row exact freeze | **Likely measurement/acquisition defect**; provisionally exclude, do not call confirmed sensor hardware failure. | Device logging, archive processing or maintenance history if obtainable. |
| Sudden active-power steps / appliance on-off | **Potential legitimate physical events**; never blanket-exclude solely by amplitude. | Confirmed appliance-state logs or consistency with meter groups; no event labels currently available. |
| Voltage local deviations / >253 V | **Uncertain:** possibly real supply variability, measurement issue, or averaging artefact. No automatic defect label. | Meter accuracy/specification, raw electrical traces, known grid events, suitably matched voltage-quality criteria. |
| Negative computed `rest_Wh` | **Uncertain mathematical inconsistency**; candidate for review rather than validated defect. | Synchronization, precision, metering calibration and aggregation conventions. |
| Zero or repeated submeters | Usually **plausible legitimate off-state / resolution effect**; do not automatically call flat-line defect. | Specific device state and meter resolution; manufacturer information not available. |

### Why Phase 4 is still partial

I could ground **general** appliance and supply behaviour in credible sources, and could verify **what happened numerically**. But this dataset does **not** provide a timestamped household appliance, outage, maintenance or device-fault event log. Therefore I cannot responsibly mark a particular 2008/2009 power jump as a **confirmed valid event**, nor label any candidate as a **confirmed process anomaly**. `outputs/documented_process_events.csv` is intentionally empty.

This does **not** disqualify the dataset for controlled defect-injection experiments. It only limits the scientific strength of a **real-event anomaly-versus-defect ground-truth benchmark** drawn from these recordings alone.

The reproducible source-to-flag mapping for this review is in `outputs/contextual_decisions.csv` (generated by `verify_context.py`). All source-linked decisions remain conservative: **zero verified timestamp-specific legitimate events and zero verified timestamp-specific physical process anomalies**.

## 4. Provisional reference segmentation — NOT frozen clean data

Two non-destructive segment lists are supplied:

1. **Structural candidate (`outputs/candidate_segments_structural.csv`)**: excludes missing records and the 400-minute full-record freeze plus five-record margins, keeping all segment lengths. **2,048,170** points across **71** segments remain candidate reference data (98.695% of all rows). These are not certified defect-free.
2. **Conservative review-pending candidate (`outputs/candidate_segments_conservative.csv`)**: additionally excludes every as-yet-unreviewed voltage, energy and contextual candidate, plus five-record margins. **2,046,558** points across **203** segments remain (98.617%). This is intentionally conservative; it does **not** mean these candidates were proven wrong.

**Seven-day minimum caution:** if a fixed 7-day threshold were imposed, only **2,006,250** points in structural segments and **1,586,012** points in conservative segments would remain. This discards a large amount of potentially useful short-duration data. The code **does not drop shorter segments**: it only reports whether they meet an *illustrative* 7-day length, so eligibility can be adjusted per defect family and window size.

This screening procedure is a new deterministic **pilot**, not a reproduction of the original `dqcheck` result table; different counts should not be interpreted as contradictions without matching check definitions, margins, and segment rules.

## 5. Implications for our FYP

**Recommended role:** retain the dataset as an **injection dataset candidate** and a **context-aware false-positive challenge** for normal household appliance changes. It offers long duration, seven related measurement channels and an official accounting identity.

**Good evaluation hypotheses:**
- Check whether an LLM detects deliberately injected missingness, spikes in voltage, short bursts, stuck readings, drift/bias/scaling/noise and timestamps after selecting sufficient-length, reviewed segments.
- Challenge the LLM with **plausible real power transitions** without telling it those are defects.
- Compare (A) time series only, (B) series plus documented sensor units/appliance grouping, and (C) series plus engineering context. Do **not** expose the target label, data-quality checker flags or exact injection schedule to the evaluated LLM.
- Keep **known injected defects** distinct from **rule-derived candidate real defects**; evaluate each under its own ground-truth protocol.

**Do not claim:** that all retained segments are truly clean, that a voltage exceedance is definitely a sensor problem, that sensor hardware age is known, or that this dataset supplies validated real process-anomaly ground truth.

## 6. Source list and applicability

[1] **UCI original dataset record** (primary / exact): https://archive.ics.uci.edu/dataset/235/individual+household+electric+power+consumption  
[2] **Official dataset DOI** (primary / exact): https://doi.org/10.24432/C58K54  
[3] **IEEE PES data-sharing catalogue** (secondary / exact): https://ieee-pes-data-sharing.org/datasets/detail/87188369-753a-4ee5-b6cc-ec3c7764b84e  
[4] **France, 24 December 2007 electricity-quality decree** (government / general historical national context, **not** a dataset-specific event log): https://www.legifrance.gouv.fr/loda/id/JORFTEXT000017755016/  
[5] **NILM survey** (peer-reviewed / general domain context, **not** a description of the specific home's events): https://pmc.ncbi.nlm.nih.gov/articles/PMC3571813/  
[6] **UCI dataset metadata mirror** (original attributes): https://github.com/uci-ml-repo/ucimlrepo-data/blob/master/datasets/235.json

Numerical findings from the uploaded archive are reproducible using `screen_household.py` and the configuration constants recorded in `outputs/screening_summary.json`. No LLM-generated interpretation has been promoted to verified per-timestamp ground truth.

**Final context inspection:** The exact timestamp boundaries were verified from the uploaded file (not published at that precision on the UCI webpage). The six `?` markers plus an empty submeter field were also directly verified; the UCI page describes missing data more generically as blank fields.
