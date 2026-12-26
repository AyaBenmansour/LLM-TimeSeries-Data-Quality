# Eye2Sky station OLUOL: declared screening, and defects known to remain

Research date: 25 Dec 2026. Dataset: station OLUOL, 1 Apr 2022 to 1 Apr 2023, 525 600 one-minute rows.

**How to read this file**
- **[S]** = a source states it. Quoted words are in quotation marks.
- **[C]** = computed for these notes from the published files (`OLUOL.zip`, `OLWIN.zip`). Not in any publication. Reproduce before quoting.
- **[D]** = my deduction.
- "No statement found" means exactly that. It does not mean the publisher did not check.

**Short names**
- **PAPER** = [Schmidt et al. 2025, Meteorol. Z. 34(1), 35-55](https://elib.dlr.de/215016/1/metz_Vol_34_No_1_p35-55_Eye2Sky_a_network_of_all_sky_imager_and_meteorological_measurement_stations_for_high_resolution_nowcasting_of_solar_irradiance_106743.pdf). Journal page numbers.
- **RECORD** = [Zenodo 12804613](https://zenodo.org/records/12804613)
- **QC-REPORT** = `QC_OLUOL.pdf`, inside `OLUOL.zip` of [RECORD](https://zenodo.org/records/12804613)
- **NC** = attributes of `OLUOL.flagged.nc` / `OLUOL.cleaned.nc`, inside the same [RECORD](https://zenodo.org/records/12804613)
- **OLWIN** = the tracker/thermopile station on the same roof, also in [RECORD](https://zenodo.org/records/12804613)
- **THESIS** = [DLR bachelor thesis 2026, calibration of Eye2Sky stations (German)](https://elib.dlr.de/224274/1/BA_Henning_Thoele_Eye2Sky.pdf). Printed page numbers. Not peer reviewed.
- **IEA24** = [IEA-PVPS Task 16 Handbook, 4th ed., 2024](https://iea-pvps.org/wp-content/uploads/2024/09/Best-Practices-Handbook-for-the-Collection-and-Use-of-Solar-Resource-Data-for-Solar-Energy-Applications-Fourth-Edition-.pdf)

---

## Main result: one row per defect family

### Takeaway
"Cleaned" means that values failing some gross tests were deleted. It does not mean "defect-free". Range errors and missing values are well screened. Spikes and stagnation were tested on T and RH only. For noise, drift, small bias, gain error and clock error, no automatic test is declared.

### Cited Findings

**Table A. What was declared**

| Defect family | (a) Test, threshold, channels | (b) Quote and location | (c) What happened to flagged values | (d) What the sources do not cover |
|---|---|---|---|---|
| **Spike / glitch** | T: more than 3 K/min. RH: more than 10 %/min. Irradiance: gradient test **"not applied"**; only range limits act there | "useful to detect unrealistic change rates or stagnation" ([PAPER](https://elib.dlr.de/215016/) §5.2.2, p. 48; limits in Table 5, p. 50). "> max. gradient ... not applied" for DHI, DNI, GHI, GTI ([QC-REPORT](https://zenodo.org/records/12804613) pp. 5-10) | T, RH: removed (2 and 3 minutes) | Explicitly not applied to irradiance. Smaller T/RH spikes pass |
| **Burst** | No statement found of a burst test. A burst is caught only if single steps break the gradient or range limits | Full list of 13 tests: [PAPER](https://elib.dlr.de/215016/) Table 4, p. 48 | n/a | No multi-point outlier test is listed |
| **Bias** | No bias test listed. Partial checks: diode 1 vs diode 2, flag if they differ by more than 10 % (GHI, DNI) or 20 % (DHI) of the clear-sky value; GTI vs model, flag above 100 W/m2 | "only large deviations between both readings are focused" ([PAPER](https://elib.dlr.de/215016/) §5.2.4, p. 48); GTI rule §5.2.6, p. 50 | **Kept** in `cleaned`, flag only | T and RH: no redundancy or reference test ("redundancy ... not applied", [QC-REPORT](https://zenodo.org/records/12804613) pp. 11-13) |
| **Drift** | No automatic test. Station comparison is visual | "station-by-station comparisons are performed visually ... automatic procedures have not been implemented yet" ([PAPER](https://elib.dlr.de/215016/) §5, p. 45) | No drift flag exists | No statement found on drift found or corrected at OLUOL |
| **Scaling / gain** | Same partial checks as bias. BSRN closure test is run but cannot see a gain error on this instrument (see Q3) | "Sensor replacement is done in case of failures or after the calibration interval" ([PAPER](https://elib.dlr.de/215016/) §5, p. 45) | Kept, flag only | Calibration constants, dates and uncertainty: not in paper or record, except the 1 Feb 2023 log entry |
| **Noise** | No statement found of a noise test on any channel | Test list: [PAPER](https://elib.dlr.de/215016/) Table 4, p. 48 | n/a | Noise level is not reported |
| **Flat line: stuck** | T: change below 0.1 K/h. RH: below 0.1 % per 2 h. Irradiance: **"not applied"** | [PAPER](https://elib.dlr.de/215016/) Table 5, p. 50; "< min. gradient ... not applied" for irradiance ([QC-REPORT](https://zenodo.org/records/12804613) pp. 5-10) | **Kept** in `cleaned` (1080 T minutes). RH: 0 flagged | Explicitly not applied to irradiance. The RH rule did not fire on 256 constant blocks (see Q1) |
| **Flat line: hard-over** | Physical limits. GHI, DHI, DNI: -4 W/m2 to the BSRN maximum. T: -40 to 60 degC. RH: 5 to 100 %. GTI: formula from Lorenz et al. 2022 | "Measurements that exceed the limits are removed in the cleaned data set" ([PAPER](https://elib.dlr.de/215016/) §5.2.9 and Table 6, p. 50) | Removed: GHI 57, DHI 82, DNI 0, GTI 137, RH 4, T 0 | Hard-over inside the limits, for example RH stuck at exactly 100 |
| **Flat line: saturation / clipping** | No statement found of a saturation test | RH upper limit is 100, so a value of 100 passes ([PAPER](https://elib.dlr.de/215016/) Table 6, p. 50) | Kept, unflagged | RH plateau at 100 % |
| **Missing values** | "missing": no value present. All channels | "often the result of sensor failures, the failure of the entire station or long-term connectivity problems" ([PAPER](https://elib.dlr.de/215016/) §5.2.1, p. 48) | Stored as missing. **No gap filling, except** cleaning minutes, which are interpolated | - |
| **Timestamp errors** | No test listed. Declared practice only: clock synchronisation | "Clock synchronization is also performed in between the central server and the devices" ([PAPER](https://elib.dlr.de/215016/) §3, p. 42) | No timestamp flag exists | Interval, accuracy and offsets found: no statement found |

**Table B. Native defects reported or found, and what this means for injection**

| Defect family | (e) Native defects | Injection without an unfair native twin? [D] |
|---|---|---|
| Spike | None reported. [C] In smooth sky only a few one-minute glitches above 50 W/m2 that OLWIN does not show: GHI 1, DNI 5, DHI 0 (largest 73). T/RH: no isolated jump above 1 K or 4 % | **T, RH: yes**, above those sizes. **Irradiance: yes only in smooth sky** and well above 70 W/m2. Under broken cloud, real ramps look the same |
| Burst | None reported | Same as spike |
| Bias | [S] 2025: OLUOL's main diode needs a factor of 1.015 to 1.038 against OLWIN ([THESIS](https://elib.dlr.de/224274/) Table 4.1, p. 32). [C] Dataset year: GHI -1.7 %; RH +6 % against OLWIN | **T: yes. Irradiance: only well above 3-4 %. RH: no** |
| Drift | [S] 2025: bias differs between half-years with no cause found ([THESIS](https://elib.dlr.de/224274/) p. 49). [C] Dataset year: GHI ratio to OLWIN moves from 0.972 (Aug) to 1.007 (Nov) | **T: yes. Irradiance: only well above 3-4 %. RH: no** (monthly difference moves between 3.2 and 7.6 % RH) |
| Scaling | [S] New calibration values loaded 1 Feb 2023 ([QC-REPORT](https://zenodo.org/records/12804613) p. 3) | Irradiance: well above 3-4 %, not across 1 Feb 2023 |
| Noise | None reported. [C] In smooth sky OLUOL is about as quiet as OLWIN in the median, up to twice as noisy at the 99.9th percentile | Yes in smooth sky or for T, if clearly above the native level. No published noise figure exists |
| Stuck | [C] RH constant at 100 % for up to 2573 min, unflagged. T constant up to 229 min on calm nights. Irradiance by day: never above 7 min | **Irradiance by day: yes. T: only if longer than about 4 h or in changing weather. RH: only below 100 %** |
| Hard-over | Gross cases were removed | Yes, except RH at 100 |
| Saturation | [C] RH at 100.0 in 41 333 minutes (7.9 %) | Irradiance: yes. **RH: no** |
| Missing | [C] One long RSI-only gap (17 999 min, to 13 Apr 2022), four gaps shared by all channels (314 to 685 min) and a few short ones | Yes. Native gaps are explicit |
| Timestamp | None reported. Grid is perfectly regular [C] | Yes for shifts of several minutes or more. Small native clock error is unknown |

### Inferences
- [D] The table supports "defect-specific" use of OLUOL. It does not support calling the series clean in general.
- [D] Exclude RH from bias, drift, scaling, stuck-at-100 and saturation tests.
- [D] Keep only cells with flag == 0, not merely cells that are finite in `cleaned`. The cleaned file still holds flagged values (Q1).

### Gaps
- Size limits in Table B come from my comparison with OLWIN. OLWIN is not error-free.

---

## Q1. What the paper, record, readme files and websites say about QC, maintenance, calibration and clocks

### Takeaway
The declared procedure has two steps: manual removal of logged faults, then 13 automatic tests. Only some flags lead to removal. Reading the files shows that the T/RH stagnation test works on fixed two-hour blocks and does not react to RH stuck at 100 %.

### Cited Findings

**What "quality controlled" and "cleaned" mean to the authors**
- [S] "Measurement data has been quality controlled. Raw data is provided along with quality flags. For users who want to use measurements directly, a 'ready-to-use' data set with cleaned data is provided." — [RECORD description](https://zenodo.org/records/12804613)
- [S] "The manual quality control refers to obvious measurement errors known to the station operator. Corresponding data is removed from the data set before additional tests are carried out" — [RECORD description](https://zenodo.org/records/12804613)
- [S] "Since not all QC-flags represent necessarily an erroneous measurement, in the proposed cleaning procedure only certain tests are considered for a removal of data points." — [PAPER](https://elib.dlr.de/215016/) §5.2, p. 46
- [S] "advanced users might ... either apply their own QC or decide on a different handling of flagged data, applied users may directly use the cleaned version" — [PAPER](https://elib.dlr.de/215016/) §5.2, p. 48
- [S] The "raw" file is not raw. Its own label is "revised raw data + quality flags" — NC attribute `qc_level`, [RECORD](https://zenodo.org/records/12804613)

**What the cleaning does with each flag** — [PAPER](https://elib.dlr.de/215016/) Table 4, p. 48; the NC attribute `l1_action` says the same

| Action in `cleaned` | Tests |
|---|---|
| Removed | missing, maximum gradient, physical limit, PU check, manual flag, shading |
| Interpolated | cleaning event |
| **Kept as measured** | minimum gradient, tracker-off, sensor redundancy, closure / GTI model, DHI > GHI, extremely rare limit |

**Which test ran on which OLUOL channel** — NC attribute `tests`, a machine-readable bit sum, in [RECORD](https://zenodo.org/records/12804613). I decoded it; it agrees with the QC-REPORT.

| Channel | `tests` | Tests applied |
|---|---|---|
| GHI | 8113 | missing, redundancy, closure, rare limit, physical limit, PU check, cleaning, manual, shading |
| DNI | 8121 | as GHI, plus tracker-off |
| DHI | 4089 | as GHI without shading, plus tracker-off and DHI > GHI |
| GTI | 7457 | missing, GTI model, physical limit, cleaning, manual, shading |
| T, RH | 2311 | missing, maximum gradient, minimum gradient, physical limit, manual |

- [S] An independent text confirms the gap for irradiance: "Die Tests maximum und minimum gradient limit werden dabei nicht auf Strahlungsdaten angewendet" (the two gradient tests are not applied to radiation data) — [THESIS](https://elib.dlr.de/224274/) §4.2.7, p. 28
- [S] Two small conflicts inside the publication: Table 4 marks the DHI > GHI test for GHI, but the QC-REPORT says "not applied"; the text (p. 51) names only GHI, DHI and DNI for cleaning events, but the file applies them to GTI too — [PAPER](https://elib.dlr.de/215016/), [QC-REPORT](https://zenodo.org/records/12804613)

**Record versions, readme, software, websites**
- [S] The Zenodo record has one version only (1.0, uploaded 1 Feb 2025, metadata changed 12 Feb 2025) — [Zenodo versions API](https://zenodo.org/api/records/12804613/versions)
- [S] QC flags are "defined at DLR Institute of Networked Energy Systems", QC version 1.0 — NC attributes, [RECORD](https://zenodo.org/records/12804613)
- I found no public code for this QC. The listing of the [DLR-SF GitHub organisation](https://github.com/DLR-SF) shows a camera anomaly tool, not an irradiance QC tool.
- The [DLR Eye2Sky page](https://dlr.de/en/ve/research-and-transfer/research-infrastructure/laboratories-infrastructures/eye2sky) and the [file server](https://eye2sky.de/data/) contain no statement on irradiance QC, calibration or cleaning.

**Maintenance and sensor cleaning**
- [S] The reference station gets "weekly cleaning"; "Other stations are visited less often" — [PAPER](https://elib.dlr.de/215016/) §5, p. 45
- [S] OLWIN, OLUOL and OLGBA are the exception to the rule that stations are cleaned only during maintenance or repair visits — [THESIS](https://elib.dlr.de/224274/) pp. 17-18. OLUOL's cleaning is called weekly on p. 51.
- [S] Longest gap between button-logged cleanings: 12 to 31 Aug 2022 — [QC-REPORT](https://zenodo.org/records/12804613) p. 4
- [S] RSI fault "always rotating": GHI, DHI and DNI removed by hand up to 13 Apr 2022 11:59 UTC — [QC-REPORT](https://zenodo.org/records/12804613) p. 3. This is the only manual removal listed for OLUOL.
- [S] 10 May 2022: "Station alignment has been changed by this. Realignment ... by aligning the RSI pyranometers only." — [QC-REPORT](https://zenodo.org/records/12804613) p. 2

**Calibration**
- [S] 1 Feb 2023, 11:00-11:10 UTC: "sent new program with new calibration values from calibration of 2021: PU: CSPS.MS.17.001.0017" — [QC-REPORT](https://zenodo.org/records/12804613) p. 3; the operator logbook assigns it to OLUOL — [THESIS](https://elib.dlr.de/224274/) Fig. D.3, p. 89
- [S] RSI units were in the past removed "in regelmäßigen Abständen von 2 Jahren" (every 2 years) and calibrated — [THESIS](https://elib.dlr.de/224274/) p. 17

**Logger clock**
- [S] A separate benchmark says loggers at its sites, which include Oldenburg, "were always synchronized via NTP" — [Blum et al. 2026](https://elib.dlr.de/224518/1/blum_2026_radiometer_benchmark.pdf) §2.3. It does not name OLUOL.

**What the files show** (all [C], from [RECORD](https://zenodo.org/records/12804613))
- Flag counts recomputed from the files match the QC-REPORT for all six channels.
- Finite values in `cleaned` that carry a flag: GHI 1307, DNI 4449, DHI 3700, GTI 966, T 1080, RH 0.
- All 9 flagged T periods are exact two-hour blocks starting at even UTC hours (for example 02:01 to 04:00). So the test runs on fixed blocks, not on a sliding window.
- Longer constant T runs that straddle two blocks escape. Example: 161 min at 0.0 degC from 10 Dec 2022 22:02 has no flag.
- RH: 256 fixed two-hour blocks are perfectly constant, all at 100.0 %. **None is flagged.** At OLWIN, 175 of 175 constant RH blocks are flagged (all below 100 %).
- Longest RH run at 100.0 %: 2573 min from 28 Nov 2022 16:00.
- GTI model flags cluster in December 2022 (371 of 695) and March 2023 (195).

### Inferences
- [D] The RH stagnation test appears to skip values of 100 %. This is the simplest reading of 0 of 256 flagged against 175 of 175 at OLWIN. The authors do not document it.
- [D] "RH flag == 0" therefore does not mean "not stuck".
- [D] The redundancy test is coarse: at 800 W/m2 clear-sky, two diodes may differ by 80 W/m2 without a flag.

### Gaps
- Calibration date and constants of the unit used before 1 Feb 2023: no statement found.
- Clock offsets, synchronisation interval: no statement found.
- Calibration or replacement history of OLUOL's CS215 and tilted LI-200R: no statement found.
- 27 Feb 2023 log entry (new pyranometer unit): the text names OLCAL, but the logbook files it under several stations including OLUOL. Unresolved.

---

## Q2. Instruments: bias, drift, noise and typical failures

### Takeaway
The irradiance photodiode is specified at up to 2 % drift per year and most units do better. The RH probe is capped at 100 %, and its maker says 100 % readings in drier conditions may point to a faulty sensor.

### Cited Findings

**Rotating shadowband irradiometer (CSPS Twin-RSI, LI-COR LI-200)**
- [S] LI-200: non-stability below 2 %/year, factory calibration error 3 % (LI-200R) or 5 % (LI-200SA), temperature response 0.15 %/K — [RSI Best Practices v2](https://elib.dlr.de/198919/1/RSI_BestPractices_v2.pdf) Table 1, p. 9
- [S] 30 recalibrations: "most of the sensing heads remain rather stable, some even within the 1 % calibration accuracy", while "some single exemplars show a notable higher drift within the range of 2 %/a". Recalibration after 2 years is recommended — [Geuder et al. 2014](https://elib.dlr.de/91766/1/1-s2.0-S1876610214007012-main.pdf) §4, p. 2336
- [S] "The DNI is calculated using the fundamental closure equation relating these three components" — [IEA24](https://iea-pvps.org/key-topics/best-practices-handbook-for-the-collection-and-use-of-solar-resource-data-for-solar-energy-applications-fourth-edition/) p. 3-22
- [S] "Even high quality datalogger clocks may drift by up to 1 second per month"; the clock is "vital for correct DNI calculation" — [RSI Best Practices v2](https://elib.dlr.de/198919/1/RSI_BestPractices_v2.pdf) §5.5, p. 19

**Temperature and humidity probe (Campbell CS215)**
- [S] T: 0.3 degC at 25 degC. RH: 2 % (10-90 %), 4 % (0-100 %). RH stability better than 1 %/year — [CS215 manual](https://s.campbellsci.com/documents/eu/manuals/cs215%20-%20324.pdf) §6
- [S] "Relative humidity (RH) from the probe is capped at 100%. If readings of 100% occur during drier conditions, it is possible that the chip, the entire sensor, or both have associated issues. Repair, maintenance, or replacement is likely needed." — [Campbell CS215 FAQ](https://campbellsci.ca/cs215)
- [S] Listed wiring-fault symptom: relative humidity "reported as 0 or as an unchanging value" — [CS215 manual](https://s.campbellsci.com/documents/eu/manuals/cs215%20-%20324.pdf) §9.1
- [S] Long condensation or freezing can shift RH, "normally ... <+3% RH", settling over days — [CS215 manual](https://s.campbellsci.com/documents/eu/manuals/cs215%20-%20324.pdf) App. C.3
- [S] The element is "often replaced annually, which is the normal interval for recalibrating similar probes" — [CS215 manual](https://s.campbellsci.com/documents/eu/manuals/cs215%20-%20324.pdf) §9.3

**The neighbour used for comparison (OLWIN) is not the same T/RH sensor**
- [S] 13 Apr 2022, 09:27-09:40 UTC: "Exchange of Combined Temp/Hum Sensor to HygroVue10 (SN E2086), mounting at new position at 1,70m above ground (before 0,50m)" — `QC_OLWIN.pdf`, maintenance log, [RECORD](https://zenodo.org/records/12804613). The same report still lists "sensor_model: CS215".
- [S] HygroVue10: RH 1.5 % (0-80 %) and 2 % (80-100 %), drift 0.5 %/year; T within 0.2 degC — [HygroVue10 manual](https://s.campbellsci.com/documents/us/manuals/hygrovue10.pdf) §6

**Comparison with OLWIN** (all [C], flag == 0 at both stations, from [RECORD](https://zenodo.org/records/12804613))
- GHI (sun more than 20 deg high): -1.7 % overall. Monthly median ratio 0.985 (Apr), 0.977 (Jun), 0.972 (Aug), 0.996 (Oct), 1.007 (Nov), 1.006 (Mar).
- T: median difference 0.0 K in every month.
- RH: median +6.1 % RH. Monthly median 3.4 (Apr), lowest 3.2 (Aug), highest 7.6 (Jan), 7.2 (Mar).
- OLUOL reads 100.0 % in 41 333 minutes. OLWIN never exceeds 97.0 %.
- One-minute roughness in smooth sky (deviation from the mean of the two neighbours):

| Channel | Minutes | OLUOL median / 99 % / 99.9 % / max | OLWIN median / 99 % / 99.9 % / max |
|---|---|---|---|
| GHI (W/m2) | 13 424 | 0.55 / 7.1 / 18.9 / 53 | 0.65 / 6.5 / 11.0 / 15 |
| DNI (W/m2) | 19 097 | 1.15 / 8.0 / 25.4 / 73 | 0.80 / 6.6 / 10.7 / 16 |
| DHI (W/m2) | 47 835 | 0.40 / 5.6 / 12.6 / 28 | 0.40 / 3.3 / 6.1 / 13 |

### Inferences
- [D] From October to March the RH gap (monthly medians 6.7 to 7.6 %) is larger than the two sensors' widest stated accuracies added together (4 % + 2 %). From April to September (3.2 to 5.6 %) it is not. Different mounting may add to it. The maker's FAQ makes a sensor fault plausible, not proven.
- [D] OLWIN's RH is not a clean substitute: it never exceeds 97.0 % and 21 000 of its minutes (4 %) carry the stagnation flag.
- [D] The T agreement is stronger evidence than before, because the two sensors are different models.

### Gaps
- No independent field study of CS215 drift was found.
- No datasheet from the Twin-RSI manufacturer with noise figures was found. The 2012 accuracy paper on the Twin-RSI is access-restricted.

---

## Q3. What the standards behind the QC detect and miss

### Takeaway
The BSRN / Long and Shi family finds gross errors. The IEA handbook says plainly that calibration issues cannot be detected by current automatic checks and that logger clock errors often go unnoticed.

### Cited Findings
- [S] "Some types of subtle errors cannot be detected by current automatic checks, such as calibration issues and cosine response errors." — [IEA24](https://iea-pvps.org/key-topics/best-practices-handbook-for-the-collection-and-use-of-solar-resource-data-for-solar-energy-applications-fourth-edition/) §4.3, p. 4-16
- [S] Soiled sensors, "temporarily erroneous calibration constants in the program code, loose electrical connections, and data logger clock errors ... are frequently not detected automatically or sometimes are not even detectable by automatic quality control screening tools" — [IEA24](https://iea-pvps.org/key-topics/best-practices-handbook-for-the-collection-and-use-of-solar-resource-data-for-solar-energy-applications-fourth-edition/) p. 3-66
- [S] "Undetected faults might, for example, include time shifts, shadows, or calibration issues." — [IEA24](https://iea-pvps.org/key-topics/best-practices-handbook-for-the-collection-and-use-of-solar-resource-data-for-solar-energy-applications-fourth-edition/) §4.4, p. 4-19
- [S] "automatic QC and assessment procedures are insufficient on their own" — [IEA24](https://iea-pvps.org/key-topics/best-practices-handbook-for-the-collection-and-use-of-solar-resource-data-for-solar-energy-applications-fourth-edition/) §4.2, p. 4-4
- [S] "automated tests cannot currently detect all sources of erroneous data" — [Forstinger et al. 2021](https://backend.orbit.dtu.dk/ws/files/284073958/swc2021_0104_Forstinger.pdf)
- [S] In the discussion of longwave limits: a "fairly broad range of allowable values between the limits can still allow data with significant error to pass" — [Long and Shi 2008](https://gml.noaa.gov/aftp/g-rad/isis/qcrad_v3/Long_TOAtmosJ.pdf), p. 30. This sentence is about longwave radiation, not GHI.
- [S] Tracker-off test: "For times when there is a cloud between the sun and the unshaded pyranometer this test does not work" — [Long and Shi 2008](https://gml.noaa.gov/aftp/g-rad/isis/qcrad_v3/Long_TOAtmosJ.pdf), PDF p. 4
- [S] The closure test applies "When the three components of irradiance are measured independently" — [PAPER](https://elib.dlr.de/215016/) §5.2.5, p. 50
- [S] The gradient limits for T and RH come from Espinar et al. 2012 and Geuder et al. 2015 — [PAPER](https://elib.dlr.de/215016/) Table 5, p. 50. Geuder et al. call automatic screening plus daily manual flagging by an expert "the securest way" — [abstract](https://elib.dlr.de/91767/)

**Per family** [D], built from the statements above and the test formulas

| Family | Detected | Missed |
|---|---|---|
| Spike, burst | Values beyond range; T/RH steps beyond the gradient limit | Irradiance spikes inside the range |
| Bias, scaling | Very large errors only | Errors of a few percent |
| Drift | Nothing direct | Practically all drift |
| Noise | Nothing direct | Practically all noise |
| Stuck | T/RH through the gradient test | Irradiance; RH at 100 % |
| Hard-over | Yes, outside the limits | Plausible-looking plateaus |
| Timestamp | Large shifts, indirectly | Small shifts |

### Inferences
- [D] At OLUOL all three components come from one diode and DNI is calculated. The closure test then checks an identity. Zero closure flags at OLUOL is not evidence of good calibration.
- [D] If a gain or bias is injected into GHI only, closure breaks and the defect becomes easy to spot. A real diode fault would move GHI, DHI and DNI together.

### Gaps
- Full text of Geuder et al. 2015 (origin of the gradient limits): open access in principle, but three hosts refused automated download.
- Espinar et al. 2012, Lorenz et al. 2022 and the SERI-QC manual: not opened.

---

## Q4. Who used Eye2Sky data, and did they report extra cleaning or problems?

### Takeaway
Two DLR studies did extra work: they recalibrated the shadowband data on site and had an expert check them. No paper I could read reports a specific defect in OLUOL's April 2022 to March 2023 data.

### Cited Findings
- [S] 2020 data, stations including OLUOL ("UOL"): all radiometric data "were quality controlled with a method described by Geuder et al. ... Automatic filters were applied to guide the expert". The calibration "was modified by a relative calibration on-site" to "improve the homogeneity of the readings from the three RSIs" — [Blum et al. 2022](https://doi.org/10.3390/rs14225685) §2.1, p. 6
- [S] Radiometer benchmark including Oldenburg: cleaned weekly; "checked semi-automatically by an expert"; on-site calibration for Oldenburg with a method that fits the last 72 hours to a thermopile pyranometer — [Blum et al. 2026](https://elib.dlr.de/224518/1/blum_2026_radiometer_benchmark.pdf) §2.3 and calibration section. OLUOL is not named.
- [S] 2025 data: OLUOL shows higher RMSE and bias than a station farther from the reference; the cause is open, possibly sensor levelling — [THESIS](https://elib.dlr.de/224274/) pp. 50-51
- [S] Four DLR theses use the network mainly for cameras and cloud height: [Scheper 2025](https://elib.dlr.de/211689/1/Scheper_Andre_Masterarbeit_4042957.pdf), [3D cloud reconstruction 2026](https://elib.dlr.de/229362/1/master_thesis_final_signature_removed.pdf), [Alkanj 2026](https://elib.dlr.de/230149/1/MasterThesis_ModarAlkanj.pdf), [Goerlitz 2025](https://elib.dlr.de/215798/). A keyword search of the first three found no report of an OLUOL irradiance, T or RH defect. Goerlitz was not searched this time.
- [S] OpenAlex lists 18 works citing the paper and 5 citing the dataset — [citing the paper](https://api.openalex.org/works?filter=cites:W4410105290), [citing the record](https://api.openalex.org/works?filter=cites:W6911799576). No title mentions fault injection, anomaly detection or imputation.

### Inferences
- [D] The network's own experts recalibrated these instruments before using them as a reference. That is good evidence that the calibration carried by RSI data is not accurate enough to test a small injected bias or gain. Whether the published file includes such a step is not stated.

### Gaps
- [Cloud type variability study 2026](https://doi.org/10.1016/j.renene.2026.125387), which cites the dataset: full text not reachable.
- The other citing papers were checked by title only.

---

## Status of the claims in the older note `01_eye2sky.md`

### Takeaway
The main QC claims hold. One claim is wrong: OLWIN is not a same-type twin for T and RH.

### Cited Findings

| Old claim | Status |
|---|---|
| Table of 13 tests, thresholds and flag counts | **Confirmed** ([PAPER](https://elib.dlr.de/215016/), [QC-REPORT](https://zenodo.org/records/12804613), recount) |
| `cleaned` keeps bits 4, 8, 16, 32, 64, 128 and interpolates cleaning minutes | **Confirmed** ([PAPER](https://elib.dlr.de/215016/) Table 4 and file attribute) |
| Finite but flagged values in `cleaned` (GHI 1307, DNI 4449, DHI 3700, GTI 966, T 1080) | **Confirmed** [C] |
| No gradient test on irradiance | **Confirmed**, now also by [THESIS](https://elib.dlr.de/224274/) p. 28 |
| New calibration values on 1 Feb 2023; ambiguous 27 Feb entry | **Confirmed**, still ambiguous |
| RH at 100 % for 41 333 min, longest 2573 min, no flag | **Confirmed**, and explained: the block test does not fire at 100 % |
| OLWIN gives "a same-type check for T and RH" | **Corrected.** HygroVue10 since 13 Apr 2022, at a new height |
| "Two sensors within 2 % each should not differ by more than 4" | **Corrected.** Specifications differ; see Q2 |
| Advice to consider OLWIN's RH instead | **Weakened.** 21 000 stagnation flags, never above 97.0 % |
| GHI bias -1.5 %, monthly ratios 0.972 to 1.008 | **Confirmed in size**: -1.7 % with a slightly different filter |
| 2-year calibration practice; NTP statement; LI-200 and CS215 specifications | **Confirmed** at source |
| Clock lag OLUOL to OLWIN below 0.07 min; one-record T/RH offset; native closure residuals | **Not re-checked** |
| Gueymard 2017, Perry et al. 2023 | **Could not check** in the older note; not tried again |

### Inferences
- [D] The one-record T/RH offset between the stations should be reread with the sensor difference in mind.

### Gaps
- None beyond those listed above.
