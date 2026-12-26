# Eye2Sky station OLUOL: evidence on how far its observations can serve as a reference

How to read the labels
- **[S]** = a source states it (link and page/section given).
- **[C]** = computed for these notes from the published files. Not in any publication. Reproduce before quoting.
- **[D]** = deduced from [S] and/or [C].
- Page numbers of the network paper are journal pages (35-55). Thesis pages are printed pages.

Short names for the sources used most
- **PAPER** = Schmidt et al. 2025, Meteorol. Z. 34(1), 35-55, doi 10.1127/metz/2025/1245, [PDF](https://elib.dlr.de/215016/1/metz_Vol_34_No_1_p35-55_Eye2Sky_a_network_of_all_sky_imager_and_meteorological_measurement_stations_for_high_resolution_nowcasting_of_solar_irradiance_106743.pdf)
- **RECORD** = [Zenodo 12804613](https://zenodo.org/records/12804613) (v1.0). `OLUOL.zip` holds `QC_OLUOL.pdf` (**QC-REPORT**) and the two NetCDF files. The local `OLUOL.zip` has the same MD5 as the record (6dc44428...) [C].
- **THESIS** = DLR bachelor thesis 2026 on a calibration algorithm for the Eye2Sky radiation stations (German), [elib.dlr.de/224274](https://elib.dlr.de/224274/1/BA_Henning_Thoele_Eye2Sky.pdf). Student thesis, not peer reviewed, but it uses the operator's logbook and reproduces extracts.
- **RSI-BP** = Wilbert et al. 2023, Best Practices for RSI v2.0, [elib.dlr.de/198919](https://elib.dlr.de/198919/1/RSI_BestPractices_v2.pdf)
- **GEUDER14** = Geuder et al. 2014, Energy Procedia 49, 2330-2339, [elib.dlr.de/91766](https://elib.dlr.de/91766/1/1-s2.0-S1876610214007012-main.pdf)
- **BLUM26** = Blum et al. 2026, Solar Energy 314, 114687, [PDF](https://elib.dlr.de/224518/1/blum_2026_radiometer_benchmark.pdf)

---

## Bottom line per defect type

### Takeaway
OLUOL is well documented and well suited to defects that are large compared with a few percent, or that are structural (missing, duplicates, hard-over, large time shifts). It is **not** certified free of small bias, gain error or slow drift. The RH channel shows strong evidence of a native positive bias and of clipping at 100 %. A pyranometer/logger-program change on 1 Feb 2023 falls inside the dataset.

### Cited Findings
The evidence for each row is cited in the sections below. "Standing" is a deduction [D], not a source statement.

| Defect | GHI / DNI / DHI | GTI | T | RH |
|---|---|---|---|---|
| Missing values (MCAR/MAR/MNAR) | **Good.** Native gaps are explicit and few (long blocks) | Good | Good | Good |
| Spike / glitch | **Conditional.** No gradient test was applied. Real cloud ramps look like spikes. Usable if amplitude leaves the physical/ERL range or the OLWIN twin confirms the reference | Same | **Good.** Max-gradient test applied (3 K/min) | Good away from 100 % (10 %/min) |
| Burst / noise | **Conditional.** No noise test exists. DHI/DNI are built from about one band sweep per 30 s | Conditional | Good, resolution 0.1 | Conditional |
| Bias (offset) | **Conditional.** Reference uncertain by roughly 1-3 % | **Weak**: ±3 % typical, ±5 % max factory calibration; no published comparison | Good above about 0.5 K (second station; a different sensor model since 13 April 2022) | **Not defensible as absolute reference** |
| Scale / gain | **Conditional**, only for gains clearly above the 1-3 % native level. Avoid windows across 1 Feb 2023 | Weak | Good for clear changes | Not defensible |
| Drift | **Conditional.** Native apparent drift vs OLWIN is about 2-3 % over the year | Weak | Good (no monthly trend against twin) | **Not defensible**: native drift seen |
| Stuck | **Conditional**: daylight only. No stagnation test on irradiance | Same | Good; exclude the 1080 flagged minutes | **Exclude 100 % plateaus** (longest 2573 min) |
| Hard-over | **Good.** Physical-limit test removes such values | Good | Good | Good at the low end; 100 % is not free |
| Saturation (clipping) | **Good.** Max GHI 1256 W/m2 against 3000 W/m2 linear range | Good | Good | **Native clipping present at 100 %** |
| Timestamp shift | **Good at 1 min or more** relative to OLWIN; absolute check about 1-2 min | Good via GHI | **Caution**: exactly 1 record offset between OLUOL and OLWIN | Same caution |
| Progressive clock offset | **Good**: no relative clock drift seen in any month | same logger | same | same |
| Jitter | **Good as a structural defect**: grid is exactly regular, so native sub-minute jitter is unknown but invisible | Good | Good | Good |
| Duplicates | **Good** (unique regular timestamps) | Good | Good | Good |
| DST errors | **Good** (UTC stated; solar geometry agrees) | Good | Good | Good |

### Inferences
- [D] Any claim should be worded as "defect-specific operational reference", never as "true clean signal".
- [D] The strongest available upgrade is free: file `OLWIN.zip` of the same Zenodo record. It is a tracker station on the same roof with thermopile instruments. It gives an independent check for GHI, DNI, DHI and a check for T and RH. (Corrected 25 Dec 2026: OLWIN has had a different sensor model, HygroVue10, since 13 April 2022.)

### Gaps
- No certificate for the OLUOL pyranometer unit or its CS215 was found.

---

## Q1. What the network paper, record and QC report say

### Takeaway
Sensors, QC tests and maintenance are documented in detail. Calibration interval, calibration uncertainty and the clock protocol are **not** quantified in the paper; only the thesis gives a two-year practice. "Cleaned" is not "all flagged data removed", and it contains interpolated values.

### Cited Findings

**Sensors and siting**
- [S] OLUOL: CSP Services Twin RSI for GHI/DHI/DNI, LI-COR 200 at 30 deg/180 deg for GTI, Campbell CS215 for T and RH. OLWIN on the same site: EKO MS-80 (GHI, DHI), EKO MS-56 (DNI) on a tracker. PAPER Table 2, p. 41.
- [S] The files name LI-200 for GHI/DHI/DNI and LI-200R for GTI. QC-REPORT pp. 5-9; NetCDF attributes `sensor_model`.
- [S] T and RH do not follow WMO siting rules (roof, not 2 m above ground). The authors say both are "therefore ... probably biased" but reflect roof-top conditions. PAPER pp. 40-41.
- [S] Sources disagree on geometry labels: Table 1 gives altitude 21 m and height above ground 15 m (PAPER p. 39); QC-REPORT p. 1 gives "Height: 15".

**Acquisition, averaging, time**
- [S] Measurements are sampled every second, then stored as 1-min averages. All timestamps are UTC. PAPER §4.1, p. 42.
- [S] Label: `left_closed/right_open/label_right`, i.e. the stamp marks the end of the averaging minute. QC-REPORT p. 5 and NetCDF attribute `interval_type`.
- [S] Loggers are Campbell CR1000X (CR6 at OLWIN). "Clock synchronization is also performed in between the central server and the devices." PAPER §3, p. 42. **No protocol, interval or accuracy is given.**
- [S] A separate benchmark that includes Oldenburg says the loggers "were always synchronized via NTP", with 1 s sampling of GHI and one DHI value per 30 s for the Oldenburg RSI. BLUM26 §2.3 and Table 3. It does not say that this RSI is OLUOL.

**Calibration**
- [S] The paper says only that sensors are replaced on failure "or after the calibration interval" (p. 45) and that OLWIN has a calibration stand for RSI pyranometer units (p. 39). No interval length, no uncertainty.
- [S] In the past the RSI units were removed and calibrated at regular intervals of 2 years by CSP Services or DLR Solar Research. THESIS §3.1, p. 17.
- [S] RSI values carry the "RSI formula" correction (QC-REPORT pp. 5-7). No equivalent statement exists for GTI.
- [S] **1 Feb 2023, 11:00-11:10 UTC**: "sent new program with new calibration values from calibration of 2021: PU: CSPS.MS.17.001.0017". QC-REPORT p. 3. The operator logbook assigns this entry to OLUOL (THESIS Fig. D.3, p. 89) and the thesis lists "01.02.2023: Installation RSI" for OLUOL (Table 3.2, p. 19).
- [S] The 15 Jul 2022 entry on a new pyranometer unit names OLCAL, not OLUOL. QC-REPORT p. 2.
- [S] **Ambiguous entry, 27 Feb 2023, 09:00-11:00 UTC**: "OLCAL, new pyranometer unit: 17.001.0009 ... new program". QC-REPORT p. 3. The wording points to OLCAL, but the logbook files it under several stations including OLUOL (THESIS Fig. D.3, p. 89). The thesis table lists no second OLUOL change on that date (Table 3.2, p. 19).

**Maintenance and cleaning**
- [S] The reference station is cleaned weekly; other stations "less often". PAPER p. 45. OLUOL shares the roof with OLWIN, and the log lists joint cleanings. QC-REPORT pp. 2-5.
- [S] Longest interval between logged button events in summer 2022: 12 Aug to 31 Aug (19 days). QC-REPORT p. 4.
- [S] RSI failure "always rotating": GHI/DHI/DNI manually removed until 13 Apr 2022 11:59 UTC; drive unit replaced that day. QC-REPORT pp. 2-3.
- [S] 10 May 2022: shutdown, clamps insulated, station alignment changed, and realigned "by aligning the RSI pyranometers only". QC-REPORT p. 2.

**QC tests** (PAPER §5.2 and Tables 4-6, pp. 46-51; counts from QC-REPORT pp. 5-13)

| Bit value | Test | Rule | Applied at OLUOL to | Flagged minutes |
|---|---|---|---|---|
| 1 | Missing | no value | all | GHI 19679, DNI 19706, DHI 19679, GTI/T/RH 1779 |
| 2 | Max gradient | T 3 K/min; RH 10 %/min | T, RH only | T 2, RH 3 |
| 4 | Min gradient | T 0.1 K/h; RH 0.1 %/2 h | T, RH only | T 1080, RH 0 |
| 8 | Tracker off | GHI/clear-sky > 0.85 and DHI/GHI > 0.85 | DHI, DNI | 419 each |
| 16 | Redundancy (diode 1 vs 2) | difference / clear-sky value > 10 % (GHI, DNI), > 20 % (DHI) | GHI, DNI, DHI | 933, 3796, 2977 |
| 32 | Closure / GTI model | BSRN closure; GTI: abs(measured - modelled) > 100 W/m2 (updated Perez model) | GHI, DNI, DHI, GTI | 0, 0, 0, 695 |
| 64 | DHI > GHI | BSRN diffuse ratio | DHI | 0 |
| 128 | Extremely rare limit | BSRN | GHI, DNI, DHI | 110, 1, 127 |
| 256 | Physical limit | BSRN; lower limit -4 W/m2; T -40..60; RH 5..100 | all | GHI 57, DNI 0, DHI 82, GTI 137, RH 4, T 0 |
| 512 | PU check | raw diode signal < -50 W/m2 | RSI | DNI 402, others 0 |
| 1024 | Cleaning button | event logged | irradiance | 279 each |
| 2048 | Manual flag | operator logbook | all | 17999 RSI; 0 others |
| 4096 | Shading | sun below manual horizon line | GHI, DNI, GTI | 0 |

- [S] Only the "northern" diode is used for further processing; the second is a check for large deviations. PAPER §5.2.4, p. 48. The thesis calls it `ghi.1` (p. 20). The second diode is not published.
- [S] The gradient tests are marked "not applied" for all irradiance channels. QC-REPORT pp. 5-10.
- [S] Paper slip: the worked example gives 4096 + 32 = 5028 (p. 46). The correct sum is 4128.

**What the two files contain**
- [S] Flow: raw → manual QC → "revised data" → automatic QC → `flagged` → flagged values replaced by NaN → `cleaned`. RECORD, QC_Flowchart.png.
- [S] `flagged` is therefore "revised raw data + quality flags" (NetCDF attribute `qc_level`): manually rejected and PU-check values are already gone.
- [S] `cleaned` removes only bits 1, 2, 256, 512, 2048, 4096. It **keeps** bits 4, 8, 16, 32, 64, 128. For bit 1024 it **interpolates**. PAPER Table 4, p. 48; NetCDF attribute `l1_action`.
- [C] In `cleaned`, finite values that carry a non-zero flag: GHI 1307, DNI 4449, DHI 3700, GTI 966, T 1080, RH 0. All 279 cleaning minutes per irradiance channel are finite (interpolated).

**Stated limits**
- [S] Station-by-station comparison is only visual so far; automatic long-term checks are "not ... implemented yet". PAPER p. 45.
- [S] Different sun-position and clear-sky models change QC results "to some extent". PAPER p. 48.
- [S] Data problems in the logbook "cannot be detected reliably by automatic quality control". PAPER §5.2.12, p. 51.
- [S] An ERL flag "does not automatically indicate an erroneous measurement". PAPER §5.2.8, p. 50.

### Inferences
- [D] Use cells that are finite, flag == 0 and equal in both files. `cleaned` alone would admit interpolated and suspicious minutes.
- [D] The redundancy test is coarse. At a clear-sky GHI of 800 W/m2 the two diodes may differ by 80 W/m2 with no flag. It cannot certify the absence of small gain error.
- [D] The February 2023 change means at least two calibration states in one file. Do not place a drift, bias or gain window across 1 Feb 2023 11:00 UTC, nor across 13 Apr or 10 May 2022. Treat 27 Feb 2023 the same way until the operator clarifies the entry.
- [D] If the 2021 calibration date applies to the unit installed in 2023, the calibration was already over a year old at the start of use.

### Gaps
- Calibration date and constants for the unit used from 13 Apr 2022 to 1 Feb 2023: not published.
- Whether the values before 1 Feb 2023 were considered wrong by the operator: not stated.
- Clock check history (offsets found, corrections): not published.

---

## Q2. RSI physics and errors

### Takeaway
DNI is calculated from GHI and DHI by the logger, all from one photodiode. Closure is therefore an identity, not evidence of quality. Typical corrected RSI uncertainty is 2.5-4 % (GHI) and 3-9 % (DNI), 1 sigma, and sensor drift is mostly at or below about 1 % per year with 2 % per year as the specified bound.

### Cited Findings
- [S] GHI is read directly. DHI comes from the minimum of the shadow sweep plus a shoulder correction. "DNI is calculated using GHI, DHI and the solar elevation angle", using the logger's own clock and coordinates. RSI-BP §2, p. 7.
- [S] DHI and DNI are determined only once or a few times per minute; GHI can be sampled every second. RSI-BP pp. 7-8.
- [S] "All" RSI components rest on the same physical sensor. THESIS p. 51.
- [S] LI-200 specs: non-stability < ±2 %/year, non-linearity ±1 % up to 3000 W/m2, temperature response ±0.15 %/K, directional response < ±5 %, manufacturer calibration ±5 % (LI-200SA) or ±3 % (LI-200R). RSI-BP Table 1, p. 9 (values read from extracted text; the row order was scrambled, so I matched them to the LI-COR data below).
- [S] LI-200R: calibration ±3 % typical, ±5 % max; linearity ±1 % to 3000 W/m2; response < 1 s; ±0.15 %/degC max; cosine corrected to 82 deg; recalibrate every 2 years. [LI-COR manual](https://novalynx.com/manuals/240-LI-200R_Manual_15210.pdf), PDF pp. 35, 43. Stability < ±2 % per year: [Campbell LI200R brochure](https://s.campbellsci.com/documents/eu/product-brochures/b_li200r.pdf).
- [S] Main systematic errors: limited spectral range (0.4-1.2 um) and temperature. RSI-BP p. 8. A "cat-ear" angular error of the order of 10 % appears at low sun and is corrected below 20 deg sun height. RSI-BP p. 34.
- [S] Corrected uncertainty: GHI 2.5-4 %, DNI 3-9 % (1 sigma, 10-min). The lower end needs calibration conditions like the measurement conditions and sunny sites. RSI-BP §8, p. 41.
- [S] Drift, 30 recalibrations: most sensors stable, some within 1 %; a few near 2 % per year; one 3.4 % in one year. Recalibration after 2 years is recommended. GEUDER14 §4.1, pp. 2336-2337, and summary p. 2338.
- [S] Earlier report on 29 devices: most change about 1 % or less, inside calibration accuracy; "no exact quantitative statement of the drift per year can be deduced". [RSI Best Practices v1](https://forum.iea-shc.org/Data/Sites/1/publications/INSRSI_IEA-Task46B1_BestPractices-RSI_150819.pdf) §7.3, pp. 45-46.
- [S] Residuals of corrected RSI at 10 min: GHI 7-10 W/m2, DNI 10-15 W/m2, DHI 5-8 W/m2 RMSD. GEUDER14 p. 2332. Without RSI calibration, errors "up to 8 % and more". GEUDER14 p. 2339.
- [S] A calibration factor derived from one single day varies from below -6 % to above +2 %; one month brings it to about ±1 %. GEUDER14 pp. 2337-2338. Seasonal calibration fluctuation is "small but noticeable". [Jessen et al. 2016](https://amt.copernicus.org/articles/9/1601/2016/), abstract.
- [S] Cleaning should be frequent enough that soiling never costs more than 1-2 %. RSI-BP §5.3, p. 18.
- [S] Levelling error should stay below 0.1 deg. RSI-BP §5.4, p. 19.

### Inferences
- [C] OLUOL closure residual GHI - DHI - DNI·cos(SZA), SZA < 80 deg, GHI > 50: median 0.2 W/m2, 5-95 % range -2.3 to +6.6. OLWIN, with three separate sensors: median 5.4, range 1.1 to 21.0. The tiny OLUOL residual is what an algebraic identity gives. The zero count of closure flags at OLUOL proves nothing about calibration.
- [D] A gain error on the diode moves GHI, DHI and DNI together. An injected gain on GHI alone breaks closure and becomes easy to detect, which is unlike a real RSI gain fault. For realism, inject on all three.
- [D] Upper range: the maximum recorded GHI (1256.4) and GTI (1459.8 W/m2, QC-REPORT pp. 9-10) lie far below 3000 W/m2. No native sensor saturation is expected.

### Gaps
- Full text of Geuder et al. 2012 (Twin RSI accuracy) is access-restricted at DLR.
- No soiling-loss figure specific to Oldenburg was found.

---

## Q3. CS215 temperature and humidity sensor

### Takeaway
T is ±0.3-0.4 degC in the usual range. RH is ±2 % (10-90 %) or ±4 % (0-100 %) with under 1 %/year drift, but condensation or freezing can shift it by up to about +3 %. OLUOL's RH exceeds all of these against its twin.

### Cited Findings
All from the [CS215 manual, rev. 4/18](https://s.campbellsci.com/documents/eu/manuals/cs215%20-%20324.pdf).
- [S] T: ±0.3 degC at 25 degC; ±0.4 over 5-40; ±0.9 over -40 to 70. Response 120 s (63 %, 1 m/s). §6.1, p. 4.
- [S] RH: ±2 % (10-90 %), ±4 % (0-100 %) at 25 degC; hysteresis < 1 %; temperature effect within ±2 % (-20 to 60 degC); long-term stability better than ±1 %/year; response < 10 s below 85 % RH. §6.2, p. 5.
- [S] Drift "less than 1 % per year when used in 'clean' environments"; the element is "often replaced annually". §9.3, p. 12.
- [S] Prolonged condensation or freezing may temporarily alter calibration, "normally" by < +3 % RH, settling over several days. App. C.3, p. C-2.
- [S] RH refers to saturation over liquid water. Below freezing the normal maximum output is therefore about 95 % at -5 degC and 91 % at -10 degC. App. C.4, p. C-2.
- [S] Output resolution 0.03 % RH: [Campbell product page](https://campbellsci.com/cs215-l) (seen through a search summary only). The files store one decimal (`least_significant_digit = 1`).
- [S] OLWIN's T/RH sensor was exchanged on 13 Apr 2022, 12:27-12:39 UTC. `QC_OLWIN.pdf` in `OLWIN.zip`, RECORD. No such exchange is logged for OLUOL.

### Inferences
- [C] T, OLUOL minus OLWIN: mean +0.03 K, monthly means between -0.02 and +0.08 K, 95 % of minutes within 0.4 K. No trend.
- [C] RH, OLUOL minus OLWIN: median +6.0 % RH. For OLWIN RH of 60-90 %, the monthly median rises from about 4.6 (Apr 2022) to 7.7 (Jan 2023). Two sensors within ±2 % each should not differ by more than 4.
- [C] OLUOL reads exactly 100.0 % for 41333 minutes (7.9 % of the year), 279 runs, longest 2573 min from 28 Nov 2022 16:00. OLWIN then reads 92-96 % (5-95 % range) and never exceeds 97 %.
- [C] OLUOL also reads 100 % at air temperatures below -4 degC (99th percentile = 100), where the manual's own table implies about 95-96 % at most. OLWIN stays at 93 % or below there.
- [D] The simplest reading is that the OLUOL RH element reads high and the value is clipped at 100. A micro-siting difference cannot be excluded, but it does not explain 100 % RH below -4 degC.
- [D] The RH plateau was not caught: the minimum-gradient test (0.1 % per 2 h) shows 0 RH flags despite a 43 h constant run. **"RH flag == 0" does not mean "not stuck/saturated".**
- [D] The T sensor's 120 s time constant means real one-minute T spikes are strongly damped. Large single-sample T jumps are a defensible artificial defect.
- [C] The 1080 T minutes flagged for low gradient sit on 8 calm days (24, 26 Sep; 14 Oct; 17, 29 Nov; 24 Dec 2022; 10, 31 Mar 2023, with one flagged minute on 1 Apr). They look like natural near-constant temperature. They stay in `cleaned`.

### Gaps
- Radiation-shield type and ventilation at OLUOL are not documented.
- An absolute referee for RH (for example a nearby weather-service station) was not checked.

---

## Q4. Comparison with independent references

### Takeaway
No publication reports OLUOL's error for April 2022 to April 2023. Published evidence for the station (2025) shows its main diode reading 1.5-3.8 % low against OLWIN, varying by season without explanation. My comparison for the dataset year gives -1.5 % for GHI overall, with months from about -2.8 % to +1.3 %.

### Cited Findings
- [S] 2025, clear-sky, high sun, against OLWIN: correction factor for OLUOL diode 1 = 1.0145 (30 days before 1 Jul), 1.0348 (60 d), 1.0384 (90 d), 1.0376 (first half), 1.0350 (all year), each with SD 0.013-0.020. Diode 2 = 1.0012 to 1.0079. A factor above 1 means the station reads too low. THESIS Tables 4.1-4.2 and text, p. 32.
- [S] The periods differ by more than 2 %, called "considerable". THESIS pp. 32-33.
- [S] All-sky GHI bias magnitude averaged over 5 W/m2 in the first half of 2025 and was very small in the second half. No cause was found in the logbook; possibly the sensor is not perfectly level. THESIS pp. 49, 51.
- [S] A calibration derived before July **worsened** OLUOL's second-half bias. THESIS p. 46.
- [S] Other stations: OLCLO about 10 % low after years of poor cleaning (pp. 32, 41, 50); OLDON's new unit drifted back to the old deviation in a few months, attributed to soiling or early sensitivity change (p. 42).
- [S] A gain error stayed in the network for months: an OLWIN silicon pyranometer ran with constant 51.8 instead of 48.2 from Aug 2025 to 5 Mar 2026. THESIS Fig. D.2, p. 88. (Not a channel of this dataset.)
- [S] RSI benchmark at four sites including Oldenburg, after on-site calibration, 1-min: DNI rRMSD 3.0-8.6 %; DHI rRMSD 4.8-7.6 %, DHI relative bias -1.7 to 3.1 %. BLUM26 §5.1, pp. 10-11.
- [S] With only a GHI-based calibration, 10-min: DHI bias -3.8 to 2.1 %, DNI bias -1.8 to 1.7 %. BLUM26 §5.2, p. 11. These are ranges over sites; the Oldenburg bars are only in the figures.
- [S] For their Oldenburg study, Blum et al. adjusted the RSI calibration on site "to improve the homogeneity" of three RSIs. [Blum et al. 2022](https://doi.org/10.3390/rs14225685), §2.1, p. 6.
- [S] RSI against thermopiles elsewhere: annual mean bias -0.6 % for GHI and DNI. GEUDER14 p. 2335.

### Inferences
Own comparison with OLWIN, same roof, April 2022 to March 2023, zero-flag cells only:
- [C] SZA < 80 deg, GHI > 50 W/m2: GHI bias -5.2 W/m2 (-1.5 %), rRMSD 4.2 %. DNI bias -0.3 %, rRMSD 5.2 %. DHI bias +1.3 %, rRMSD 5.8 %.
- [C] GHI monthly median ratio (SZA < 70 deg): Apr 0.984, May 0.983, Jun 0.975, Jul 0.980, Aug 0.972, Sep 0.985, Oct 0.998, Nov 1.008, Feb 1.008, Mar 1.003.
- [C] The change survives a fixed sun-angle band (SZA 50-65 deg, clear): 0.987 in April 2022, 0.974-0.976 in June-August, 1.001 in March 2023. Against OLWIN's DHI + DNI·cos(SZA) the same band gives 0.998 to 1.016.
- [C] The two OLWIN references (MS-80 GHI versus the component sum) differ from each other by 1-2 %. So 1-2 % is the floor of what can be resolved here.
- [C] At 1 Feb 2023: median DNI ratio (SZA 70-80 deg) 1.004 before and 1.019 after; GHI 1.023 and 1.025. Few clear winter days and unusual ratios on 7-10 Feb mean **this does not prove a step** caused by the program change.
- [D] There is an apparent seasonal/long-term change of about 2-3 % in OLUOL GHI against OLWIN. Cause unresolved: temperature, spectrum, tilt, soiling, OLWIN itself, or the 2023 unit change.
- [D] Practical floor: injected bias, gain or drift should clearly exceed this. About 5 % of signal or more is defensible for GHI/DNI/DHI. Around 2-3 % is not separable from the native state.

### Gaps
- No satellite validation (CAMS, SARAH) naming OLUOL was found. Two DLR theses on CAMS/satellite comparisons were scanned and do not report OLUOL metrics.
- No published independent check of the GTI channel was found.
- No BSRN station exists in Oldenburg among the sources consulted; OLWIN is the local reference. OLDLR is another RSI station, not a BSRN-type one (PAPER Table 2).

---

## Q5. Physical limits, closure tests and cloud enhancement

### Takeaway
The BSRN limits are wide by design. They catch gross faults only. One-minute GHI above clear-sky, and sometimes above the extraterrestrial value, is real.

### Cited Findings
From [Long & Dutton, BSRN QC tests V2.0](https://epic.awi.de/id/eprint/30083/1/BSRN_recommended_QC_tests_V2.pdf). Sa = solar constant adjusted for Earth-Sun distance; m = cos(SZA), set to 0 when SZA > 90 deg.

| Quantity | Physically possible | Extremely rare |
|---|---|---|
| GHI | -4 to Sa·1.5·m^1.2 + 100 | -2 to Sa·1.2·m^1.2 + 50 |
| DHI | -4 to Sa·0.95·m^1.2 + 50 | -2 to Sa·0.75·m^1.2 + 30 |
| DNI | -4 to Sa | -2 to Sa·0.95·m^0.2 + 10 |

- [S] Closure, Sum = DHI + DNI·m, only if Sum > 50 W/m2: GHI/Sum within ±8 % for SZA < 75 deg, ±15 % for 75-93 deg.
- [S] Diffuse ratio, only if GHI > 50: DHI/GHI < 1.05 for SZA < 75 deg, < 1.10 for 75-93 deg.
- [S] [Forstinger et al. 2021](https://backend.orbit.dtu.dk/ws/files/284073958/swc2021_0104_Forstinger.pdf) (IEA PVPS Task 16), Tables 1-5, uses the same limits plus K-tests: Kt < 1.35, Kn < (1100 + 0.03·altitude)/ETN, K < 1.05 (SZA < 75) or < 1.10 (SZA ≥ 75), K < 0.96 when Kt > 0.6, GHI > 150, SZA < 85. (Symbols were lost in text extraction; I matched them through the flag names. Check the PDF before coding.)
- [S] They raise the Kt limit because 1-min GHI "can be much higher than the corresponding clear-sky value" during cloud enhancement. Forstinger §2.3.
- [S] Enhanced irradiance can exceed clear-sky and even extraterrestrial irradiance. [Mol et al. 2024](https://edepot.wur.nl/656679), introduction.
- [S] Values above 1400 up to 1691 W/m2 have been registered worldwide. At one site in Uruguay, 5 years of 1-min data peak at 1601 W/m2, 16.4 % above the extraterrestrial value. [Russo et al. 2021](https://proceedings.ises.org/conference/swc2021/papers/swc2021-0100-Russo.pdf).
- [S] Ten years at Cabauw (Netherlands, flat, maritime) contain 186 685 enhancement events. [Mol et al. 2023](https://essd.copernicus.org/articles/15/2139/2023/), §3.4.

### Inferences
- [C] OLUOL, zero-flag, SZA < 80 deg: GHI exceeds the extraterrestrial horizontal value in 584 minutes (0.3 %), at most by 17.5 %. It exceeds 1.1 × the file's clear-sky GHI in 14.7 % of minutes and 1.3 × in 2.2 %. OLWIN shows the same behaviour (488 minutes; maximum 1259 W/m2).
- [D] Clear-sky or extraterrestrial values must not be used as hard limits for spikes or saturation.
- [D] Flagged ERL points (GHI 110, DHI 127) are candidates for real enhancement, not proven faults. Excluding them is conservative but slightly removes real extremes.
- [D] A closure tolerance of 8 % cannot reveal a gain error of a few percent, even with three independent sensors.

### Gaps
- Long & Shi (2008) full text: the publisher PDF link returned an archive page. The formulas above come from the BSRN document that PAPER also cites.
- SERI-QC: the original document was not consulted.
- Gueymard (2017): full text blocked. Search snippets mention about 1.6 suns at 1 min for a Colorado site at 1829 m; not verified in the paper.

---

## Q6. Published detection methods and what they can resolve

### Takeaway
Gross faults are caught automatically. Small bias, drift and time errors need a reference and an expert. Published automatic time-shift tools work in steps of about 15 minutes, far coarser than a direct comparison with OLWIN.

### Cited Findings
- [S] BSRN-type range tests cannot detect low-magnitude defects such as shading, soiling or calibration errors. [Urraca et al. 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6603785/), §1.
- [S] BQC compares daily deviations of several satellite/reanalysis products with their usual range. Windows: 20 days (n = 2.4) for short defects, 90 days (n = 0.4) for calibration or shading; minimum deviation 5 W/m2 or 5 %. Every flag is then checked visually. Urraca §2.3.
- [S] Time lags "cannot be detected in daily data"; the sub-daily range tests found them, including missing DST correction. Urraca §3.1.
- [S] Expert QC: AM/PM symmetry of GHI for levelling or timestamp errors, and the clear-sky index over time for calibration. A constant index well below 1 or an abrupt step suggests calibration trouble, but cloudy weather can look the same, so an expert must decide. Forstinger §2.8, pp. 1040-1043 region (PDF pp. 6-7).
- [S] Timestamps, time zone and interval label errors can "only be identified through visual examination by an expert". Forstinger §2 (PDF p. 4).
- [S] `pvanalytics.quality.time.shifts_ruptures`: change points in daily solar-noon time against the modelled transit; default minimum shift 15 min, results **rounded to multiples of 15 min**, minimum 15 days between shifts. [Documentation](https://pvanalytics.readthedocs.io/en/stable/generated/pvanalytics.quality.time.shifts_ruptures.html).
- [S] Logger clocks may drift up to 1 s per month even at high quality; unchecked for months this "may already lead to significant deviations" in RSI DNI. DST changes can overwrite one hour of data. RSI-BP §5.5, pp. 19-20.
- [S] Remote calibration of Eye2Sky stations against OLWIN is demonstrated for city stations under clear sky, but suitable moments are rare at this latitude. THESIS abstract and p. 50.

### Inferences
- [C] GHI lag between OLUOL and OLWIN, from 1-min differences: 0.01-0.03 min in all 12 months; on 248 usable days it never exceeds 0.07 min. **No relative clock drift or step.**
- [D] Both loggers synchronise with the same server, so a shared clock error would not show in that test.
- [C] Absolute check through solar geometry: OLUOL's logger-computed DNI agrees with mid-minute sun position within about ±0.3 min. This confirms the right-edge label and that logger time equals file time. With OLWIN's tracked DNI the estimate scatters by up to 1-2.6 min because levelling error looks like a time shift.
- [D] So: no hour-level (DST, time zone) error; absolute timing defensible at about 1-2 min; relative timing far better.
- [C] **T and RH are offset by one record between the stations.** The correlation of 1-min T changes peaks with OLUOL one minute earlier than OLWIN (0.51, against 0.29 at zero lag) in every month; RH shows the same. Which station is late is unknown. Irradiance has no such offset.
- [D] For timestamp defects, use shifts of at least several minutes, and do not treat T/RH-to-irradiance alignment as exact at 1 min.
- [C] The file's SZA matches the label time (end of minute) better than mid-minute. Expect a half-minute geometric offset when computing closure or clear-sky ratios.

### Gaps
- Accuracy tables of the time-shift survey (Perry, Meyers, Muller 2023) could not be read: NREL and OSTI were unreachable.
- No published statement on the smallest time shift detectable in 1-min irradiance was found.

---

## Q7. Prior use of Eye2Sky with injected defects, and reported data issues

### Takeaway
I found no study that injects artificial defects into Eye2Sky data. Downstream work is about nowcasting and cameras. Data issues are reported mainly in the DLR theses.

### Cited Findings
- [S] OpenAlex, 24 Dec 2026: 18 works listed as citing PAPER and 5 citing RECORD. Titles concern nowcasting, cloud height, variability classes, satellite products and radiometer benchmarks; none names fault injection, anomaly detection or imputation. [OpenAlex, works citing PAPER](https://api.openalex.org/works?filter=cites:W4410105290), [works citing RECORD](https://api.openalex.org/works?filter=cites:W6911799576).
- [S] Camera soiling and object errors, with detection methods, are studied in [a DLR master thesis, 2025](https://elib.dlr.de/215798/1/Goerlitz_Arne_MA.pdf) (abstract). Images, not irradiance.
- [S] Radiation-sensor deviations, missing data from connection problems, and calibration-constant mistakes are reported in THESIS (pp. 31-33, 49-51, 88).

### Inferences
- [D] Using this station with injected defects appears new. The justification must therefore be built by the thesis team; it cannot be borrowed.

### Gaps
- Title and abstract screening only. Citing papers were not read in full.

---

## Recommended conditions if the station is used [D]

1. Keep cells that are finite, flag == 0, and equal in `flagged` and `cleaned`.
2. Start RSI use after 13 Apr 2022 15:00 UTC (end of the logged maintenance). Mask 10 May 2022 and all cleaning minutes with a margin.
3. Treat before and after 1 Feb 2023 11:10 UTC as two calibration states. As a precaution, also split at 27 Feb 2023 (ambiguous log entry).
4. For irradiance bias, gain and drift: daylight only, magnitude about 5 % or more, and check each reference window against OLWIN first.
5. RH: exclude from bias, gain, drift and saturation. For stuck, spike and missing, use only RH below about 90 %. If RH is needed for value-based defects, consider OLWIN's RH, whose sensor was renewed on 13 Apr 2022.
6. GTI: fine for structural and gross defects. Weak for small calibration-type defects.
7. Do not cite closure as evidence that OLUOL is clean.
8. State in the thesis that OLWIN is an independent instrument set but shares site, operator and time server.

---

## Sources not accessed or only partly read

| Source | Problem |
|---|---|
| Geuder et al. 2012, Twin RSI accuracy (elib.dlr.de/78578) | authorisation required |
| Long & Shi 2008 | publisher link gave an archive page; BSRN V2.0 used instead |
| Gueymard 2017, Solar Energy 153 | HTTP 403 |
| Perry, Meyers, Muller 2023, time-shift survey (NREL 85699 / OSTI 1990039) | hosts unreachable |
| Geuder et al. 2015; Espinar et al. 2012; Lorenz et al. 2022 (origins of gradient and GTI limits) | not opened; limits taken from PAPER |
| SERI-QC manual; solar-data-tools paper | not opened |
| Eye2Sky internal logbook | only extracts in QC-REPORT and THESIS App. D |
| BLUM26 Table 1 (Oldenburg dates) and per-site bars | images, not readable as text. Its text says development data ended Dec 2021, seven months before the evaluation period, so the Oldenburg test probably started about Aug 2022 [D] |

Reproduction material (temporary folder, will be cleared): `<temporary folder>\cmp1.py` to `cmp5.py`; downloads in `...\scratchpad\eye2sky_dl`. OLWIN.zip MD5 cd50b2066d7b6ca7dc6a84e089493517 (matches the record).
