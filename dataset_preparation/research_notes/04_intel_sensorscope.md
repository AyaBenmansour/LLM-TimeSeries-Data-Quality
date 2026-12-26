# Intel Berkeley Lab, SensorScope Grand St Bernard and the de Bruijn et al. (2016) fault benchmark

**Evidence labels.** STATED = the cited source says it. LOCAL = computed for these notes from the repository copy of the data (read-only). DEDUCED = our interpretation. Everything under "Inferences" is DEDUCED.

**Source keys**

| Key | Source |
|---|---|
| dB16 | de Bruijn, Nguyen, Bucur, Tei, SENSORNETS 2016, pp. 185-195, [doi 10.5220/0005637901850195](https://doi.org/10.5220/0005637901850195), [PDF](https://www.scitepress.org/Papers/2016/56379/56379.pdf) (full text read) |
| MIT | [Intel Lab Data page](http://db.csail.mit.edu/labdata/labdata.html) (full text read) |
| Sh10 | Sharma, Golubchik, Govindan, ACM TOSN 6(3):23, 2010. Local file `SharmaGG10.pdf`; page numbers are those of this preprint |
| Ni09 | Ni et al., ACM TOSN 5(3):25, 2009. Local file `Sensor Network Data Fault Types.pdf` |
| In10 | Ingelrest et al., ACM TOSN 6(2):17, 2010, [PDF](https://gsfr.github.io/pdf/tosn2010.pdf) (full text read) |
| Ba08 | Barrenetxea et al., "Hitchhiker's Guide", SenSys 2008, [doi 10.1145/1460412.1460418](https://doi.org/10.1145/1460412.1460418), [author copy](https://gsfr.github.io/pdf/sensys2008.pdf) |
| SHT1x | Sensirion SHT1x datasheet v4.1, Sept 2008, [PDF](https://courses.cs.tau.ac.il/0368-4166/docs/TelosB/SHT11.pdf) |
| SHT7x | Sensirion SHT1x/SHT7x datasheet v2.02, July 2004, [PDF](https://www.eol.ucar.edu/isf/facilities/isff/tram/doc/sht75.pdf) |
| TSL | TAOS TSL2550 datasheet, [PDF](https://www.farnell.com/datasheets/48715.pdf) |
| MCH | MeteoSwiss open data: [station file](https://data.geo.admin.ch/ch.meteoschweiz.ogd-smn/ogd-smn_meta_stations.csv), [10-min GSB 2000-2009](https://data.geo.admin.ch/ch.meteoschweiz.ogd-smn/gsb/ogd-smn_gsb_t_historical_2000-2009.csv), [conventions](https://opendatadocs.meteoswiss.ch/general/download), [terms](https://opendatadocs.meteoswiss.ch/general/terms-of-use) |

**Five findings that change the working assumptions**

1. The benchmark's labels do not match our taxonomy. Its "bias" is a frozen constant (our stuck/hard-over), its "drift" is a step offset plus noise (our bias + noise). Only "polydrift" is a ramp, and it reaches +517 °C.
2. The Intel "clean" files contain a network-wide timestamp disturbance on 2004-03-02 of up to about 50 minutes.
3. The Intel "clean" light files contain native saturation at 1847.36 lux (mote 34: 1,385 rows; mote 45: 70 rows).
4. The SensorScope "clean" file for station 9 still contains an unrepaired stuck run of 26 samples at -1.000 °C, a value the authors replaced elsewhere.
5. An independent, open, 10-minute MeteoSwiss reference exists for the Grand-St-Bernard pass in autumn 2007. Conversely, the SensorScope fault statistics in Sh10 are for a different deployment (Lausanne) and must not be quoted for Grand St Bernard.

---

## 1. De Bruijn et al.: selection, cleaning, repair, interpolation, fault models

### Takeaway
"Clean" means a visually chosen, least-affected interval with a few hand repairs, not a verified fault-free one; the authors say so. The code also differs from the published formulas, so the injected files must not be used as labelled examples of our taxonomy.

### Cited Findings

**Selection and cleaning (STATED)**
- Cleaning relies "on visual inspection and some domain knowledge"; "no perfect, general cleaning method exists" — dB16 p.186.
- Intel: the first week "was free of long-duration faults for all nodes", so that interval was selected; 10 sensors, temperature and light — dB16 §4.1 p.191, p.186. No criterion is given for choosing those 10 of 54 motes.
- SensorScope: some nodes had long faults in week one, so a custom interval per node was used, "up until the first long duration interval is present" — dB16 §4.1 p.191.
- Short faults were removed by hand by interpolating between correct neighbouring values — dB16 §4.1 pp.191-192. "Short" is "typically less than 10 values" — §3.1.2 p.189.
- Visual inspection suits high-intensity faults in low-variance signals such as temperature; low-intensity faults in high-variance signals "such as light are much harder to spot" — dB16 §3.1.2 pp.188-189.
- No comparison with a reference sensor or neighbouring motes, no calibration check and no timestamp check is described — dB16, whole paper (absence observed by us).

**Interpolation (STATED, then LOCAL)**
- Two forms are published: original timestamps with gaps, and a regular grid in which missing timestamps are filled linearly — dB16 §4.2 p.192. The paper gives five minutes only as an example, not the periods used.
- LOCAL: grids are 30 s (Intel, 20,160 rows per mote) and 120 s (SensorScope).
- LOCAL: original rows as a share of grid rows. Values on the grid are not flagged as filled.

| Intel mote | 1 | 4 | 6 | 19 | 22 | 23 | 29 | 33 | 34 | 45 |
|---|---|---|---|---|---|---|---|---|---|---|
| Original / grid | .652 | .576 | .470 | .553 | .889 | .772 | .550 | .348 | .477 | .843 |
| Longest gap (min) | 5.7 | 8.7 | 12.0 | 8.5 | 3.0 | 11.5 | 27.0 | 17.0 | 27.5 | 3.5 |

| SensorScope station | 2 | 6 | 7 | 9 | 15 | 17 | 18 | 19 | 20 | 29 |
|---|---|---|---|---|---|---|---|---|---|---|
| Original / grid | .997 | .994 | .981 | .964 | .996 | .979 | .994 | .993 | .997 | .988 |
| Longest gap (min) | 22 | 26 | 40 | 64 | 27 | 72 | 28 | 28 | 18 | 36 |

**How much was actually repaired (LOCAL)**
- Intel non-interpolated: every clean (temperature, light) pair exists in the raw file at the same second for all 10 motes. We found **zero altered values**. The earlier count of 46 "non-matches" therefore reflects duplicate-second ambiguity, not repair.
- SensorScope non-interpolated: exactly **51 altered values**: station 2 (26, on 2007-09-17), station 9 (19, on 2007-09-19), station 29 (6, on 2007-09-30). In the rows inspected the raw values were -1.000, NaN, or absurd (e.g. 101.32 °C).
- No raw row inside a selected SensorScope span is missing from the clean file.

**Fault models: published versus implemented**

| Benchmark label | Published model (dB16 §3.2, pp.190-191; Table 5 p.192) | What the files contain (LOCAL, interpolated temperature files) |
|---|---|---|
| random | `x(1+i)`, i from (1.5, 2.5), density 20% inside intervals | Multipliers exactly 2.5 or 3.5 |
| malfunction | `x + N(0, σ²)·1.5` | Added-noise SD about 1.5 × interval SD. Algorithm 2 writes `v ← variance`, `N(0,v²)`; read literally that is SD = variance, which the data contradict |
| drift | `x + N(0, σ²)·2 + offset`, offset = first value × one of (-2,-1,1,2) | Same: constant step plus noise. **No growth with time** |
| poly-drift | `x + Σ aᵢkⁱ`; coefficients not given | Linear ramp: +1.5 °C per sample (Intel), +1.2 °C per sample (SensorScope), reaching about +517 and +361 °C |
| bias | `1.5 × mean`, noise 0 | A constant equal to 1.5 × the **first value** of the interval in 70/70 segments for each dataset, not 1.5 × the mean |
| mixed | 4% random intervals, 4% drift, 6% malfunction, 6% bias | Consistent |

- Share of affected data: drift 20%, bias and malfunction 21%, random 20% of data at 20% density (about 4% real faults) — dB16 §4.3 p.192.
- LOCAL: typically 7 segments per bias/malfunction file and 10 per drift/poly-drift file (e.g. about 518 rows = 4.3 h, and 346 rows = 2.9 h, for Intel).
- LOCAL: label codes are 0 clean, 1 random, 2 malfunction, 4 bias, 8 drift, 16 poly-drift.
- LOCAL: faulty temperatures range from -42 to 88 °C (Intel drift) and up to 551 °C (Intel poly-drift).
- Parameters were "obtained through trial and error" — dB16 p.192. The algorithms "apply the fundamental work" of Sharma et al. — p.189.

**Admitted limitations (STATED)**
- The main limitation is that the cleaned data are "still not entirely guaranteed to be free of all faulty readings" — dB16 §5 p.194.
- Ideal cleaning needs a concurrent calibrated high-fidelity sensor, rarely available; the practical process is error-prone and may not separate faults from true environmental anomalies — §5 p.194.
- The paper "does not contribute a data-cleaning methodology" — §5 p.194.
- Users decide whether to treat outliers as faults or anomalies — §2.2 p.188.

### Inferences
- Documented screening covers only defects that are visible at plot scale: large spikes, large steps, long freezes, strong noise. It is no evidence about small bias, slow drift, gain, timestamps, duplicates or missingness mechanism.
- Use only the non-interpolated clean files, and re-inject with our own protocol.
- Multiplicative "random" and "bias" faults shrink to nothing near 0 °C or in darkness, so the benchmark severity is not comparable across windows.

### Gaps
- The Java library and the authors' list of repairs were not obtained; the parameters above are recovered from the data.
- The bias rule was verified on temperature files only.

---

## 2. Intel Lab: sensors, resolution, voltage, clock, native faults

### Takeaway
Within 2004-02-29 to 2004-03-06 the 10 motes run above the known low-battery failure region, and temperature is a reasonable reference for value defects injected relative to it. Light is quantised to 128 levels and natively saturates, timestamps are unreliable on 2004-03-02, and absolute accuracy is uncertified.

### Cited Findings

**What the source states**
- 54 Mica2Dot motes with weather boards, 28 Feb to 5 Apr 2004, one reading every 31 s, collected with TinyDB; x/y coordinates in metres are supplied — MIT.
- Epoch is a monotonically increasing sequence number per mote; the same epoch means the readings were produced at the same time; some epochs are missing — MIT.
- Humidity is temperature-corrected RH; light is in lux; voltage is 2-3 V and "highly correlated with temperature" — MIT.
- "We make no warranties as to the quality or accuracy" — MIT. The page gives no sensor part numbers, no calibration, no time zone and no clock-synchronisation method.

**Sensor identity (DEDUCED from exact numerical signatures, LOCAL)**
- Temperature: all 401,853 raw rows below 100 °C lie exactly on `T = -38.4 + 0.0098·N` with integer N. N = 16383 (14-bit full scale) gives 122.153 °C. A 14-bit code with a 0.01 °C step is the Sensirion SHT1x/7x format (SHT1x p.2, Table 9). Conclusion: an SHT11-class digital sensor.
- Light: raw values take **exactly 128 distinct levels**, all multiples of 0.46 (three readings excepted within the study week), with maximum 4016 × 0.46 = 1847.36. The TSL2550 outputs a 7-bit code in 8 chords of 16 steps, and its lux formula uses the factor 0.46 — TSL pp.9-11. Conclusion: TAOS TSL2550.
- The lux formula multiplies by `exp(-3.13·Ch1/Ch0)` to remove infrared — TSL p.11. Values that are pure multiples of 0.46 imply this correction was **not applied**, so "lux" is biased under infrared-rich light (sun, incandescent).
- Voltage: all values equal `593.92/N` (N integer), a step of about 0.012 V near 2.7 V.

**Accuracy and resolution (STATED by datasheets, conditional on the identification above)**
- SHT11 temperature: ±0.4 °C typical, repeatability ±0.1 °C, resolution 0.01 °C, long-term drift < 0.04 °C/yr, response time 5-30 s, range -40 to 123.8 °C — SHT1x p.2.
- Supply must be 2.4-5.5 V; the low-battery flag trips near 2.47 V — SHT1x §2 and status-register section.
- Conversion offset d1 moves only from -39.6 °C (3 V) to -39.4 °C (2.5 V) — SHT1x Table 9.
- TSL2550 sensor lux / actual lux: 0.65 to 1.35 (fluorescent, 300 lux) — TSL electrical characteristics.

**Effect of battery voltage**
- Low battery caused a combination of NOISE and CONSTANT faults, correlated with the last days of the deployment — Sh10 §2.1 and §5.2 p.23.
- Two nearby motes fail at approximately the same voltage: a spike with excessive gradient, then stuck at one value for the rest of the deployment — Ni09 §5.2.3 and Fig. 10, pp.25:24-25:25.
- "Less than 2.4 V or greater than 3 V" is reported by Ni09 p.25:25 for the **redwood deployment of Tolle et al. 2005**, not for Intel Lab. The two are often conflated.
- LOCAL: first temperature above 60 °C for the 10 motes falls between 2004-03-19 and 2004-03-25, at 2.21-2.32 V. In the study week voltage stays within 2.517-2.802 V.

**Published native faults**
- SHORT temperature faults over the whole deployment: motes 2, 4, 14 and 17 (one each) and 16 (two), six in total — Sh10 Table VII p.25. Of our ten motes only **mote 4** appears, once, with no date given.
- 20-25% of samples are affected by NOISE/CONSTANT faults, spatiotemporally correlated — Sh10 Table VIII p.31. These relate to the end of the deployment.
- Light clipping at 1847.36, shown for motes 24 and 32 — Ni09 §5.2.5 and Fig. 12, p.25:27.
- Average yield about 50% of expected samples — Sh10 p.24.
- We found no published fault list per mote and date for 29 Feb to 6 Mar.

**Native defects inside the "clean" week (LOCAL)**

| Issue | Evidence | Consequence |
|---|---|---|
| Light saturation | 1847.36 in 1,385 of 9,618 rows of mote 34 (14.4%), mostly 08:00-15:59, all days except 29 Feb (3 rows) and 1 Mar (0); 70 rows in mote 45, mainly 5 Mar 15:00-16:59 | Native saturation: mask |
| Timestamp disturbance | On 2004-03-02, recorded time minus 30 s × epoch exceeds 60 s in **2,719 of 123,592** clean rows, across all 10 motes. Minor episodes from about 04:00; sustained 14:52-18:44; maximum 2,979 s; back to normal by 18:58 | Exclude at least 2004-03-02 04:00-19:00 for timestamp, jitter and missing-data work |
| Epoch label error | Mote 6: two rows stamped 14:16 on 2 Mar carry epochs 8771-8772, about 12 h too early; light 861 lux supports the timestamp, not the epoch | Drop two rows |
| Missingness | 11% (mote 22) to 65% (mote 33) of epochs absent | No complete series exists |

- LOCAL: the true period is 30.00 s per epoch, not 31 s.
- LOCAL: outside the disturbance, recorded time sits typically 0-30 s from the epoch grid, and the same epoch is stamped at times differing by 7 s (median) and 24 s (p95) between motes.
- LOCAL: mean light rises between recorded hours 06 and 08 and falls between 16 and 18, which matches local Pacific daylight, not UTC.
- LOCAL: consecutive records have equal temperature in 18-29% of cases (longest run 24 records) and equal light in 76-88%.

### Inferences
- Because lag grows and then vanishes while epochs stay regular, the timestamps look like **arrival/logging times**, with a backlog on 2 March. This is not a drifting mote clock.
- The Intel conversion differs from the datasheet's 3 V formula by `1.2 - 0.0002·N`: about +0.1 °C at 15 °C, 0 near 20 °C, -0.3 °C at 35 °C. That is a native 2% gain difference, inside the sensor tolerance, but it shows that gain correctness cannot be certified.
- Timestamps are local civil time (PST). The study week contains no US daylight-saving change (which came in early April 2004).

### Gaps
- No document naming the weather-board parts, no calibration record, no explicit time-zone statement. The part identification is strong but inferred.
- Tolle et al. 2005 could not be opened; it is cited only through Ni09.

---

## 3. SensorScope Grand St Bernard: accuracy, calibration, clock, faults, reference station

### Takeaway
This deployment has better provenance than Intel: documented pre-deployment comparison against reference stations, network time synchronisation, few gaps, and an open independent reference nearby. Per-station results, positions and post-deployment checks were not found, and one retained native fault must be masked.

### Cited Findings

**Deployment and sensor (STATED)**
- Grand St. Bernard: 45 days in 2007, 17 stations, 4,300,000 data points, high mountain pass — In10 Table III p.17:18, Ba08 Table 2 (column alignment read from extracted text).
- The site is known as the "Combe des Morts"; in-situ maintenance had to be minimised — Ba08 §3.3.
- Air temperature: SHT75, -20 to 60 °C, ±0.3 °C — In10 Table I p.17:7. Datasheet resolution 0.01 °C at 14 bits, and "without any detectable drift" in qualification tests — SHT7x Table 1 and p.6.
- Every packaged sensor was tested indoors, then outdoors, against high-precision reference stations for several days, and bad ones discarded; offsets above 2 °C were found in these tests — In10 §6.2.2 p.17:26.
- The rejection criterion was a **correlation coefficient below 0.98** — Ba08, "Data You Can Trust".
- Repeating calibration after deployment is described as "important" — In10 p.17:27. No results for this deployment are reported.
- Packaging is a stacked-plate structure that blocks direct sun and lets wind through; many early sensor failures and reboots occurred in cold, humid periods — Ba08, packaging section.

**Time (STATED, then LOCAL)**
- Nodes timestamp their own data; time propagates from the sink; the server converts network time to actual time — In10 §4.2 pp.17:10-17:12.
- Crystal drift is about 120 ms/h indoors and 375 ms/h in a freezer; updates are hourly — In10 Fig. 6 and p.17:12.
- LOCAL: the calendar fields equal the Unix epoch plus 7,200 s throughout, apart from isolated ±1 s cases and one 16 s case (station 5, not selected). They are therefore Swiss summer time. Data end on 25 October 2007, before the autumn clock change.
- LOCAL: intervals are 119-121 s in the large majority of records.

**Known faults**
- Station 14's **rain gauge** reported false values after 6 October because connector corrosion caused a short circuit — In10 §6.1.2 and Fig. 15, pp.17:23-17:24. Station 14 is not one of the ten.
- Humidity failures from condensation (Ba08 Fig. 5a), the wind-counter overflow (In10 §6.3.2) and the perfect 23 October weather example concern the **Génépi** deployment, not Grand St Bernard.
- Sh10's SensorScope results (< 0.01% SHORT, no NOISE or CONSTANT) are for 64 stations sampled every 30 s over six months; its reference list identifies the **Lausanne Urban Canopy Experiment** — Sh10 §5.1 pp.22-23 and references.

**Native defects (LOCAL)**

| Issue | Evidence | Consequence |
|---|---|---|
| Sentinel left in clean data | Station 9, 2007-09-18 20:34-21:24: 26 consecutive values of -1.000 °C, preceded by -2.14 and followed by -1.49, while surface temperature keeps varying; one more at 2007-09-19 05:26:21 between -2.7 and -3.2 | Native stuck fault: mask |
| Exact duplicates | 46 record pairs ≤ 5 s apart with identical values remain in the clean files (stations 17: 18, 15: 8, 18: 6, 9: 5, 19: 3, 7: 3, 20: 2, 2: 1). In raw data every such pair is identical in **all** channels | De-duplicate before injecting duplicates |
| Repair artefact | Station 29, 2007-09-30 19:48-19:58: values rise by exactly 1.0 °C per step | Mask |
| Doubtful excursion | Station 2, 2007-09-17 23:12-23:16: 7.66, 11.71, 9.91, 5.92 °C, immediately after repaired values | Mask |
| Network event | Values of -39.46/-39.47 °C (near the converter's zero code) cluster on 19 October in many raw files | After all selected windows |

- The raw folder holds 23 station files, not 17. Five of them (25, 28, 29, 31, 32) begin on 25 September. The discrepancy is unexplained.

**Independent reference (MCH)**
- Station GSB, Col du Grand St-Bernard, 2,472 m, 45.869092 N, 7.170683 E, exposition "pass". The 10-minute 2 m temperature series starts on 2004-02-01; hourly values start in 1981.
- Timestamps are UTC, and a 10-minute stamp marks the end of its interval. Licence CC BY 4.0. Humidity, wind and global radiation are also available at 10 minutes.

**Comparison of the ten clean files with GSB (LOCAL, 10-min means, UTC = calendar time minus 2 h)**

| Station | Nights | Correlation | Night difference, median (°C) | Range of nightly medians (°C) | Trend of nightly difference (°C/week) |
|---|---|---|---|---|---|
| 2 | 17 | .986 | +1.10 | -0.48 to 1.64 | +0.33 |
| 6 | 6 | .965 | +0.58 | -0.72 to 1.02 | +2.10 (too short) |
| 7 | 15 | .990 | +0.44 | -1.37 to 1.07 | +0.04 |
| 9 | 5 | .983 | +1.32 | 1.10 to 1.80 | -0.41 (too short) |
| 15 | 22 | .967 | +1.83 | 0.70 to 3.45 | +0.56 |
| 17 | 16 | .979 | +1.33 | -0.63 to 1.91 | +0.25 |
| 18 | 5 | .956 | +1.43 | 0.30 to 1.61 | +1.43 (too short) |
| 19 | 5 | .946 | +1.60 | -0.12 to 1.83 | +2.64 (too short) |
| 20 | 15 | .979 | +1.32 | 0.44 to 2.56 | +0.67 |
| 29 | 11 | .986 | +1.10 | -0.39 to 1.53 | +0.53 |

- Best lag is 0 min for stations 2, 6 (-10), 7, 15, 17, 19 and 20 within the 10-min resolution; stations 9, 18 and 29 peak at -20, +30 and +20 min with a correlation gain of at most 0.005, which is not meaningful.
- Between stations, night-time relative trends over 8-17 nights are mostly within ±0.5 °C/week with intervals (±2 standard errors) of 0.3-1.1 °C/week. Exceptions beyond their interval: 20 vs 7 (+1.97 ± 0.70, 8 nights), 2 vs 20 (-0.47 ± 0.39) and 2 vs 7 (+0.30 ± 0.27).

### Inferences
- The reference rules out gross time-zone or hour-scale timestamp errors and offsets of many degrees. The 0.4-1.8 °C differences may be altitude or exposure, so they are neither proof nor disproof of bias.
- Native drift smaller than roughly 0.5-1 °C per week cannot be excluded. Injected drift should end clearly above that, and be scored relative to the observed baseline.
- A correlation ≥ 0.98 test is blind to constant offset and to gain: both leave correlation at 1. The In10 screening evidence therefore supports "no erratic sensor" more than "no bias", although large offsets were noticed.

### Gaps
- No station coordinates or altitudes, so no lapse-rate correction.
- No per-station calibration results, maintenance log or post-deployment check. SensorScope's own site was not checked for them.
- SHT75 radiation-shield error was not quantified for these stations.

---

## 4. How other work injects faults, and on what reference

### Takeaway
In every study examined, the "normal" data are assumed normal or judged by eye. None certifies the absence of bias, drift or gain. Precedent supports relative ground truth (what we changed), not absolute truth.

### Cited Findings

| Study | Data | Reference assumption | Formulas and magnitudes |
|---|---|---|---|
| Sh10 §4, pp.14-19 | NAMOS for most methods; SensorScope station 3 temperature (30 s) for ARIMA | No ground truth; faults defined as deviation from expected value. No cleanliness check of the injected base is described | SHORT: `v + f·v`, f = 1.5, 2, 5, 10. NOISE: `v + N(0,σ²)`, giving 0.5×, 1.5×, 3× increase in SD, 60 to 3,000 samples. CONSTANT+NOISE: add 20 to 720 samples |
| dB16 | Intel, SensorScope, Santander | Visual inspection plus domain knowledge | Section 1 |
| [Noshad et al. 2019, Sensors 19(7):1568](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6480196/) (read via Europe PMC) | Two outdoor multi-hop sensors, temperature and humidity; 9,566 vectors, 40 datasets. **Not** Intel or SensorScope | Takes four faulted datasets from Zidi et al.; no verification described | Gain `βx+η`, offset `α+x+η`, stuck-at, out of bounds, plus spike and data loss; rates 10-50%. We found no numerical β or α in the text |
| Zidi, Moulahi, Alaya 2018, [doi 10.1109/JSEN.2017.2771226](https://doi.org/10.1109/JSEN.2017.2771226) | Known only through Noshad et al. | Not verified | Same four fault types |

- Sh10 obtained real-fault labels for SensorScope (Lausanne) by visual inspection plus the SHORT rule, because no ground truth existed — Sh10 §5.1 p.22.
- Sh10 calls detecting calibration errors without ground truth "an open problem" — §2.1 p.6.
- Of eight studies surveyed, three used visual inspection and most did not clean or did not describe cleaning — dB16 §3.1.1 p.188.
- Critique: common single-fault simulation "does not adequately mirror the complexity of real-world faulty sensor behaviors" — [Attarha and Förster, WONS 2024](https://dl.ifip.org/db/conf/wons/wons2024/1570970228.pdf), abstract.

### Inferences
- Our two-level claim is defensible: exact ground truth for the injected change, plus an explicit statement of what is unknown about the baseline.
- Severity should be set in units of local variability or sensor accuracy, not as a multiple of the reading as in Sh10 and dB16.

### Gaps
- Zidi et al. full text, and any link to the North Carolina labelled dataset, could not be confirmed.
- Saeed et al., Javaid/Jan et al., Windmann et al., Warriach et al. and Baljak et al. were not read. We found no later paper evaluating on the de Bruijn files.

---

## 5. Legitimate behaviour that mimics defects

### Takeaway
Light and outdoor temperature contain many genuine steps, plateaus and slow trends. They are useful hard negatives, but most explanations below are plausible rather than documented for a given date.

### Cited Findings
- Over snow, naturally ventilated shielded sensors can read up to **10 °C** (30-min mean) away from sonic-anemometer temperature. The error grows faster with reflected than with incident radiation and falls with wind — [Huwald et al. 2009, WRR 45(8), doi 10.1029/2008WR007600](https://doi.org/10.1029/2008WR007600), abstract.
- In the related Génépi deployment, stations with the same sun exposure differed because of ice under the rocks: about 2 °C variation in the valley against 5 °C at the border, with katabatic wind — In10 §5.2.4 p.17:21.
- At Grand St Bernard, precipitation recorded on 3 October could be rain or melting earlier snow; the sensors cannot tell — In10 §6.3.4 p.17:29.
- Battery voltage at Intel Lab varies with temperature, so a voltage change is not by itself a fault — MIT; Ni09 §5.3 p.25:27.
- LOCAL, genuine plateau: station 7, 2007-09-26 23:38 to 27 00:10, 17 equal values at -3.200 °C, while humidity and surface temperature still move slightly and the value then changes by 0.01 °C. This is quantisation in calm conditions, not a stuck sensor.
- LOCAL, unresolved event: station 15, 2007-09-25 06:27:58, temperature jumps 5.20 → 11.16 °C and stays near 9-10 °C while humidity falls from 92% to 71%. GSB shows no change (3.4 °C, RH 100%, no radiation). Local warm dry air is possible, but temperature and humidity come from the same chip, so a fault is not excluded. Do not label it either way.

### Inferences

| Real behaviour | Resembles | How to handle |
|---|---|---|
| Lights switched on or off (Intel light) | Bias step, spike, burst | Avoid light for these unless neighbours are given as context |
| Darkness or constant lighting (Intel light) | Stuck; also makes gain a no-op | Do not inject stuck or scaling there; keep as negatives |
| Sun patch on a mote (light, temperature) | Burst, drift, saturation | Compare neighbouring motes |
| HVAC cycles, occupancy (Intel temperature) | Small drift, scaling | Use periods longer than one day |
| Night cooling, inversions, foehn, cloud passage (SensorScope) | Drift, bias step, burst | Provide GSB or neighbours |
| Sun on snow, snow or ice on the shield (SensorScope) | Daytime positive bias, damped amplitude | Judge offsets at night; use GSB radiation |

### Gaps
- No occupancy, HVAC or lighting log for Intel, and no snow or maintenance log for Grand St Bernard.

---

## 6. Defect-by-defect suitability of the clean subsets

### Takeaway
Intel temperature and SensorScope temperature are defensible for most value defects injected mid-series and scored relative to the baseline, after masking. Intel light is weak except for saturation. Absolute (from-first-sample) bias, scaling and drift are not verifiable on either.

### Cited Findings
- All facts used below are cited in Sections 1-5.

### Inferences

"OK" = defensible with the masks listed; "Cond." = only under the stated condition; "No" = not recommended.

| Defect | Intel temperature | Intel light | SensorScope temperature |
|---|---|---|---|
| Spike | OK: SHORT faults are rare in Sh10 | Cond.: real switching | OK; screening was visual only |
| Glitch | Cond.: must exceed 0.01 °C steps and local noise | No | Cond.: fast weather |
| Burst | Cond. | No | Cond.: genuine local warm/cold events |
| Bias, onset inside series | OK: set size against ±0.4 °C accuracy | No | OK: set size against ±0.3 °C and GSB |
| Bias, from first sample | No: not observable | No | Cond.: with GSB supplied; altitude unknown |
| Drift | Cond.: one week only | No | Cond.: end value well above 0.5-1 °C/week |
| Scaling / gain | Cond.: relative only | No: infrared effect, coarse levels | Cond.: relative only; never screened |
| Noise | OK: above quantisation | Cond.: step size grows with level | OK |
| Stuck | OK: only where the signal really varies, longer than about 24 samples | No in darkness or constant light | OK: only where it really varies, longer than about 17 samples |
| Hard-over | OK: 122.153 °C is a real full-scale value | Cond. | OK: -39.46 °C is a real failure value |
| Saturation | OK: artificial cap | OK: 1847.36 is the real cap; use motes and hours with none | OK: artificial cap |
| Missing MCAR/MAR/MNAR | Cond.: 11-65% already missing; label only what we delete | Cond.: same | OK: under 4% missing |
| Fixed shift | Cond.: exclude 2 March | Cond.: same | OK: GSB confirms the time base at 10-min resolution |
| Jitter | Cond.: native spread is seconds to tens of seconds | Same | OK: native jitter about ±1 s |
| Progressive offset | Cond.: exclude 2 March | Same | OK |
| Duplicates | OK: no repeated epoch except mote 6 (two mislabelled rows) | Same | OK after removing 46 native pairs |
| DST error | OK as an artificial shift; no real change in window | Same | Same |

**Minimum masks before any injection**
1. Use non-interpolated files only; map back to raw by station and time.
2. Intel: remove 2004-03-02 04:00-19:00 for all motes when time matters; remove mote 6 epochs 8771-8772; mask light = 1847.36.
3. SensorScope: mask station 9 (2007-09-18 20:34-21:24, 2007-09-19 05:26:21), the 51 altered values, station 2 (2007-09-17 23:12-23:16) and station 29 (2007-09-30 19:40-20:02); remove duplicate pairs; keep station 15 from 2007-09-25 06:27 as "unresolved".
4. Prefer SensorScope stations 2, 7, 15, 17, 20 and 29 for long defects. Stations 6, 9, 18 and 19 have only 4-6 days.

### Gaps
- Numerical size thresholds are proposals to be calibrated, not published values.
- The masks come from targeted checks, not an exhaustive screening; other native defects may remain.

---

## 7. Sources not accessed and reproducibility

### Takeaway
Core sources were read in full; several secondary ones were not, and are marked as such.

### Cited Findings
- Not accessible: Tolle et al. 2005 (server unreachable); Zidi et al. 2018 (full text not obtained); EPFL Infoscience PDFs (human-verification page; author copy used for Ba08); Huwald et al. 2009 full text (abstract only, via Crossref).
- Found but not read: Rajasegarar et al. 2007, "Analysis of Anomalies in IBRL Data", [doi 10.1109/SENSORCOMM.2007.4394914](https://doi.org/10.1109/SENSORCOMM.2007.4394914), which defines anomalies on a subset of Intel data. Worth obtaining.

### Inferences
- LOCAL results come from seven short read-only scripts, `wsn_probe.py` and `wsn_probe2.py` to `wsn_probe7.py`, in the session scratchpad `<temporary folder>`. That folder is temporary: copy them if the numbers will be cited in the thesis. They take the `phase1_datasets` path as argument; `wsn_probe3.py` also needs the MeteoSwiss file.

### Gaps
- LOCAL counts were produced in one pass and not independently re-implemented.
