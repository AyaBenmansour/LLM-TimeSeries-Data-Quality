# Utrecht residential rooftop PV (Visser et al. 2022; Zenodo 10953360): evidence on the measurement chain, QC routine and suitability as a pre-injection reference

Reading conventions
- **Cited Findings** = what a source STATES. **Inferences** = what I DEDUCE. Code line numbers refer to the local `phase1_datasets/utrecht/others/qcpv.py` (md5 `5ab06e01…`, identical to the Zenodo v2 file).
- Page numbers: "p. 043501-N" = journal page; "thesis p. N" = printed page (PDF page = N + 1).
- [CODE] = local qcpv.py, public copy at https://zenodo.org/records/10953360. [TEST] = I re-ran only the isolated logic lines on small synthetic arrays (pandas 3.1.1). No statistics were computed on the multi-GB CSVs; only their header and first few rows were displayed.

Short names used in links
- [Visser 2022](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1) (doi 10.1063/5.0100939)
- [Erratum 2024](https://dspace.library.uu.nl/handle/1874/437467) (doi 10.1063/5.0203147)
- [Elsinga thesis 2017](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1)
- [Upp datasheet, archived June 2013](https://web.archive.org/web/20130616033526/http://www.uppenergy.nl:80/static/documents/datasheet_nl.pdf); [Upp manual, archived June 2013](https://web.archive.org/web/20130616034154/http://www.uppenergy.nl:80/static/documents/manual_nl.pdf); [Upp FAQ, archived Jan 2015](https://web.archive.org/web/20150104173240/http://www.uppenergy.nl:80/faq) (all in Dutch; translations mine)

## 1. Measurement chain: logger, sampling, resolution, accuracy, calibration, clock, averaging, outages, negatives

### Takeaway
The logger is a commercial CT-based Upp Energy sensor (0.7 W resolution, about 2 s interval) on the inverter's AC output. The sources call it "calibrated" but give no procedure, result, accuracy class or drift specification, and I found no statement on clock synchronisation, timestamp label or how the 1-minute values were formed. Absolute gain, slow drift and clock accuracy are therefore undocumented, not certified.

### Cited Findings

**Instrument and location of the measurement**
- Each system is "directly connected on the AC side of the inverter with a data logger that measures the AC power output"; recording at 0.5 Hz (about one value per 2 s), 0.7 W resolution; values are sent "instantly" over the internet to a remote server — [Visser 2022, Sec. II.B.1, p. 043501-2](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1). That paper cites the Upp Energy "1f" product page as its instrument reference (Ref. 15).
- "202 rooftop PV-systems are connected with commercial off-the-shelf but calibrated Upp-energy power measurement data loggers"; 0.7 W resolution, "stored real time at approx. 2 sec. interval in a database" — [Elsinga thesis, Sec. 4.2, p. 65](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1). "Commercial but calibrated" is repeated on thesis p. 58.
- Upp Sensor 1F: 24 A nominal, 48 A peak; measuring method CT (current transformer); outputs power (W) and energy (Wh), "real, reactive and apparent power"; interval "continuous"; 433 MHz ISM radio; powered from the inverter AC cable (0.2 W). Sensor 3F: 72 A nominal, 144 A peak (24/48 A per phase) — [Upp datasheet](https://web.archive.org/web/20130616033526/http://www.uppenergy.nl:80/static/documents/datasheet_nl.pdf).
- The datasheet lists **no accuracy class, no calibration statement, no temperature coefficient and no long-term stability figure** — [Upp datasheet](https://web.archive.org/web/20130616033526/http://www.uppenergy.nl:80/static/documents/datasheet_nl.pdf).
- The sensor goes between inverter and distribution board, one sensor per inverter, preferably in the meter cupboard — [Upp manual, pp. 3-4](https://web.archive.org/web/20130616034154/http://www.uppenergy.nl:80/static/documents/manual_nl.pdf). The user registers it as a "production" or a "consumption" sensor (p. 10).

**Communication and buffering**
- Path: sensor → 433 MHz radio → Upp Box → Ethernet/router → Upp servers — [Upp datasheet](https://web.archive.org/web/20130616033526/http://www.uppenergy.nl:80/static/documents/datasheet_nl.pdf).
- Without internet the Upp Box stores measurements until the connection returns; with one sensor it can hold two weeks, less with several sensors — [Upp FAQ](https://web.archive.org/web/20150104173240/http://www.uppenergy.nl:80/faq).

**Calibration and residual gain evidence in the thesis**
- No calibration procedure or result for the loggers appears in the thesis (full-text search for calibrat*, accuracy, clock, NTP, synchron*) — [Elsinga thesis](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1).
- To reduce "aging, soiling or other systematic errors", the thesis multiplied each system's derived irradiance by a correction factor obtained by regression against a clear-sky model (mean of 6 clear days); "these factors are in the order of a few percent" — [thesis p. 67](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1).
- Owner-supplied DC and AC capacities contained "several mistakes", so both were re-estimated **from the power data themselves**: DC by least squares on 18 clear days (zenith < 65°, below AC limit), AC by visual reading of the cut-off power — [Visser 2022, Sec. III.A, pp. 043501-2 to -5](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1). Fit quality: mean RMSE below 4 % of DC capacity, mean bias below ±0.2 % (Sec. IV.A, p. 043501-8).

**Time**
- Published timestamps are UTC, format `YYYY-MM-DD HH:MM:SS+00:00` — [Zenodo 10953360](https://zenodo.org/records/10953360). Thesis figures of this network are also in UTC (e.g. Fig. 4.3, p. 70; Fig. 4.6, p. 76) — [thesis](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1).
- The thesis reports "time stamp mismatching after the GPRS signal was interrupted", with power above 140 % of rating — [thesis p. 27](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1). **This concerns a different, earlier network**: 25 systems, pulse kWh-meters with Leiderdorp Instruments loggers, 60 W resolution at 1 min (thesis p. 25). It must not be attributed to the Upp loggers.

**1-minute aggregation**
- For the thesis's own validation the 2 s data were "down-sampled by taking the mean value over bins of Δt = 60 s. **Missing values were interpolated at 1st order.**" Systems with an outage above one hour in a day were dropped for that day — [thesis p. 66](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1).
- The 2022 paper gives the 1-min resolution but does not state the aggregation function, a minimum count per minute, or the label convention — [Visser 2022, Sec. II.B](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1).

**Outages**
- Missing values are NaN. Single-system gaps come from "a temporal power outage or disconnection of the data logger"; all-system gaps from "disconnection of the remote server, mostly due to failure or power outage of the local WiFi router" — [Visser 2022, Sec. II.B.2, p. 043501-2](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1).
- Highest availability: January 2014 to August 2015; high for many systems again September 2016 to December 2017 — [Visser 2022, Sec. VI, p. 043501-10](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1).
- An independent user reports "simultaneous data unavailability among all users for consecutive months" — [Clustering Rooftop PV Systems via Probabilistic Embeddings, Sec. IV.A](https://arxiv.org/pdf/2505.10699).

**Negative values**
- Paper: some loggers "register negative power output values during sunrise and sunset", attributed to orientation, low irradiance and shading — [Visser 2022, p. 043501-6](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1).
- Manufacturer: negatives occur when it is dark and the inverter draws standby power, or at low light when the inverter consumes before switching off — [Upp FAQ](https://web.archive.org/web/20150104173240/http://www.uppenergy.nl:80/faq).

### Inferences
- Small negatives at night and dawn/dusk are a **legitimate physical signal** (inverter standby), not sensor bias. qcpv removes this signal, so the filtered file no longer has a natural zero-reference at night. The unfiltered night level is the only internal check on additive offset, and it mixes standby consumption with any CT offset.
- The metered circuit should carry only the inverter. Another load wired on the same circuit is possible but undocumented; persistent negatives far above a few watts would indicate it.
- The sensor is powered by the line it measures, so an AC outage or tripped breaker stops the sensor too. Those gaps depend on the state being measured.
- 48 A peak at 230 V is about 11 kW per phase (24 A nominal about 5.5 kW). The largest estimated AC capacity in `metadata.csv` is 7.6 kW, so sensor-range saturation is unlikely; flat tops come from inverters, not the meter.
- There is tension between the manufacturer's two-week buffer and the paper's router-failure explanation of gaps. Buffered data may have been lost, or server-side ingestion may have failed. Whether back-filled values carry sensor time or arrival time is unknown.
- 0.7 W steps averaged over about 30 samples give a finer effective grid, so exact repeated 1-min values in daylight are improbable physically. Exact repeats or exact straight lines are strong evidence of hold or interpolation.
- The thesis's first-order interpolation shows that linear gap-filling was part of this group's processing. It is **not documented** whether the published "unfiltered" file was built from interpolated data. "Unfiltered" must not be read as "raw".
- "Correction factors of a few percent" is the only quantitative hint about absolute gain. It mixes meter gain, metadata error, ageing, soiling and model error.

### Gaps
- Accuracy class, calibration certificate, CT drift: not found in the paper, thesis, datasheet or manual.
- Clock source (NTP or server arrival time), drift of the box clock, and left/right/centre minute label: not found anywhere.
- No per-system maintenance, logger replacement or inverter replacement log. A later user notes historic metadata are unavailable for privacy reasons — [Wandji Nyamsi et al. 2026, Sec. 5.1](https://amt.copernicus.org/articles/19/899/2026/amt-19-899-2026.pdf).

## 2. What qcpv does, line by line

### Takeaway
qcpv sets values to 0 or NaN; it **never interpolates and never corrects**. It removes gross anomalies and does not test for constant gain error, slow drift, noise level, clock offset, jitter, duplicates or DST. The shipped script does not run as delivered, and one step changed between Zenodo versions while the data files did not, so the published CSVs cannot be assumed to be the exact output of the published code.

### Cited Findings

Order of execution, from the local `example.py` lines 47-76 (public copy: [Zenodo](https://zenodo.org/records/10953360)): availability → night → sunrise/sunset → lower limit → upper limit → linear → availability (again) → persistence → daily energy ratio. Parameters (`example.py` lines 12-25): one location for all systems (De Bilt 52.11 N, 5.18 E), kPV = 1.4, max_consec = 20, minimum availability 0.5, inverter efficiency 0.96, temperature coefficient −0.0035.

| Step / function | Lines | Test | Action |
|---|---|---|---|
| `min_availability` | 14-62 | Per UTC day: non-NaN count at zenith < 85° is below 50 % of rows (57) | whole day (24 h) → **NaN** (60) |
| `night_time` | 65-154 | Simulated clear-sky AC output (Solis, Perez, SAPM, PVWatts) equals 0, after `fillna(0)` (148) | value → **0**, including former NaN and negatives (150) |
| `around_sundown` | 157-214 | value < 0 and time before sunrise + 30 min or after sunset − 30 min (201-204, 211) | value → **0** |
| `lower_limit` | 218-238 | any remaining value < 0 | → **NaN** (236) |
| `upper_limit`, AC part | 296-297 | P > 1.025 × estimated AC capacity | → **NaN** |
| `upper_limit`, clear-sky part | 299-344 | P > 1.4 × clear-sky AC output at zenith < 80° (337); for 80-85° also P > 0.125 × DC capacity (338-341); for ≥ 85° also P > 0.075 × DC capacity (342-344) | → **NaN** |
| `consecutive_period` | 353-401 | per day, zenith < 85°: run of ≥ 20 exactly equal first differences (392-393) | run → **NaN** (397) |
| `persistence` | 405-459 | per day, zenith < 80°: std of normalised output below 1/8 of its mean, or above 0.35 (450-457) | whole day → **NaN** (458) |
| `daily_energy_ratio` | 465-522, 529-592 | daily energy / clear-sky energy, divided by the system's own maximum (588), outside fleet mean ± 0.25 (513-514) | whole day → **NaN** (518) |

**Files**
- Three power files: unfiltered; `_sc` after single-system filters; `_ac` after single- and across-system filters. **"sc" and "ac" mean single criteria and across criteria, not DC and AC power.** All files hold AC power in watts — [Visser 2022, Table IV and Sec. IV.B, p. 043501-9](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1); [Zenodo](https://zenodo.org/records/10953360).
- 27 of 202 systems were excluded: under one year of data, or DC capacity could not be estimated reliably, which "holds solely for PV systems that experience significant shadowing"; selection was by visual inspection — [Visser 2022, Sec. IV.C, p. 043501-9/10](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1).

**Amounts removed** ([Visser 2022, Table III, p. 043501-9](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1); absolute = sum over systems, relative = mean share per system)

| Stage | Filtered (million) | Filtered (%) | Residual (million) |
|---|---|---|---|
| Unfiltered: 324.3 total, 49.2 NaN (14.9 %) | | | 275.0 |
| Availability #1 | 7.60 | 2.28 | 267.4 |
| Night filter (net gain, NaN → 0) | −7.90 | −2.44 | 275.3 |
| Lower limit | 4.35 | 1.34 | 271.0 |
| Upper limit | 1.53 | 0.47 | 269.4 |
| Linear values | 0.38 | 0.13 | 269.1 |
| Availability #2 | 2.39 | 0.73 | 266.7 |
| Persistence | 0.16 | 0.05 | 266.5 |
| Daily energy ratio | 4.08 | 1.12 | 262.4 |

- The text gives different totals from the table: 264.3 million after single filters and 260.3 million after all filters — [Visser 2022, p. 043501-9](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1).
- An independent user measured on average **29 % missing** in the quality-controlled data, from 12 % to 77 % per system — [Renkema et al. 2024, Sec. 3.1](https://dspace.library.uu.nl/server/api/core/bitstreams/6adbb7db-49e2-4b5e-ae83-e8ab1d5c7dd6/content).

**Reported issues**
- Loggers that temporarily report "a constant, a linear increasing or decreasing value"; example: system ID082 on 7 August 2014 stuck at 0 around noon (Fig. 9) — [Visser 2022, p. 043501-7](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1).
- Inverter clipping, visible as a "cut off power value, which is rarely exceeded" — p. 043501-5, same source. Inverter capacity can be exceeded for up to about 10 min, hence the 1.025 factor — p. 043501-7.
- I found no mention in the paper of time shift, clock error, DST, duplicates, curtailment, snow, soiling, gain change or drift, and no explicit list of untreated defects — [Visser 2022](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1) (full-text reading).

**Versions and erratum**
- v1 (6906504, 1 Aug 2022) and v2 (10953360, 28 Apr 2024) have **byte-identical power CSVs and metadata.csv** (same md5 in the Zenodo API). v2 adds `metadata_units.csv` and changes `qcpv.py`/`qcpv.zip` — [v1](https://zenodo.org/records/6906504), [v2](https://zenodo.org/records/10953360).
- The only functional code change is in `persistence`, line 448: v1 uses `extra/1000`; v2 uses `cos(zenith) × extra/1000` — my diff of the two published files.
- The erratum corrects typographical errors in Eqs. (7)-(10) and states that "the explanation, results, and code used and published in the original work were correct" — [Erratum 2024](https://dspace.library.uu.nl/handle/1874/437467).

### Inferences

**Provenance of the CSVs**
- The CSVs predate the v2 change to `persistence`, so the local `qcpv.py` is not the exact generator of the filtered file for that step.
- The shipped script cannot run as delivered: `min_availability` returns a float, not a dataframe (chained assignment, line 60) [TEST]; `upper_limit` needs a column literally named `Power` (line 297), while the files use `ID001…`; `example.py` loops over the first system only (line 38); `DataFrame.append` (209) and the astral 1.x call (189) need old library versions. The authors must have used a somewhat different working version. Treat code as documentation of intent and verify effects by comparing the unfiltered and `_ac` files.

**What each step leaves behind**
- *Stuck values:* the filter needs at least **21** equal readings and leaves the first one in place [TEST]. Holds of up to 20 min pass undocumented.
- *Linear ramps:* the test uses exact floating-point equality. A ramp with integer steps is caught, but interpolated ramps with decimal end-points (60 and 120 min) were **not flagged at all** [TEST]. Interpolated segments may therefore survive in both files. A tolerance-based test is needed, e.g. [pvanalytics `interpolation_diff`](https://pvanalytics.readthedocs.io/en/stable/generated/pvanalytics.quality.gaps.interpolation_diff.html) (rtol 1e-5, atol 1e-8).
- *Legitimate zeros and plateaus:* daytime zeros of ≥ 21 min (snow cover, inverter trip) and exactly flat clipping plateaus are removed as if they were logger faults. Real plant outages and sensor faults are not separated.
- *Night zeros:* 7.9 million is a net count. The number of non-zero standby readings overwritten by 0 is not reported. Filtered night data are partly synthetic and must be excluded from any noise, stuck, bias or missing-data evaluation.
- *Weather gaps:* line 148 turns a missing simulation into 0, so a missing temperature or wind value would zero genuine daytime power. Whether it occurred is unknown; it can be checked as daytime 0 in `_ac` where the unfiltered value is positive.
- *Constant gain:* **invisible to qcpv.** DC and AC capacities are fitted to the same data, and the energy ratio is divided by the system's own maximum.
- *Drift and gain steps:* the band is ±0.25 in absolute ratio units. If the fleet mean is 0.8, a relative change of roughly 30 % is needed for removal. On dull days with a fleet mean below 0.25 the lower bound is negative, so even a dead system passes this test. Drift of a few percent per year passes.
- *Bug:* `drop_duplicates(keep=False)` (line 517) compares values, not dates. Two or more out-of-band days with the identical ratio (e.g. 0) cancel and are not removed [TEST]. The practical effect is probably small because long zero runs are caught earlier.
- *Time errors:* a shift barely changes daily energy, and the night and upper-limit steps only trim the edges. qcpv does not certify timestamps. Edge trimming also hides the evidence, so **clock tests should use the unfiltered file**.
- *Spikes:* only values above 1.025 × AC capacity or 1.4 × clear-sky are removed. Positive spikes below the envelope and all downward spikes stay.
- *Missingness created by QC is value-dependent (MNAR by construction)*: negatives, high values, flat segments and low-energy days are deleted. The filtered file's NaN pattern mixes communication loss with this selection.

**Counts**
- The table and the text differ by about 2.1 to 2.2 million values and cannot both describe the same file. For 175 systems × 1461 days × 1440 min = 368.2 million cells, 260.3 and 262.4 million imply 29.3 % and 28.7 % missing; both agree with the independent 29 %. Count the file directly.
- 324.3 million "total" is below 368.2 million, so Table III probably counts only each system's own recording period.

### Gaps
- Which code version produced the CSVs, and whether any interpolation preceded the "unfiltered" export.
- The weather file used by the routine (1-min interpolation of KNMI hourly data?) is not published with the code.
- The conference/journal text of the original QCPV paper (Killinger et al. 2017) was not accessible in full; see Section 6.

## 3. Downstream studies using the data or the same network

### Takeaway
Published users mostly aggregate to hourly values and report missing data, clipping and lack of metadata. I found no study that validates this dataset's timestamps, gain stability or degradation, and none that injects artificial faults into it.

### Cited Findings
- **Same loggers, 1 s to 15 min study:** two Utrecht household systems with Upp loggers "as part of a larger PV system network", 0.7 W, 0.5 Hz. The inverter-limited system (2.6 kW rated AC) showed "distinct plateaus" at **3.2 and 3.0 kW**, with two consecutive steps about 10 min apart; the authors call this an inverter artefact, not meteorology. On highly variable days output "can exceed the capacity significantly" — [Kreuwel et al. 2020, Secs. 2.2.2, 3.1, 3.3](https://edepot.wur.nl/525202) (doi 10.1016/j.solener.2020.05.093).
- **Peer-to-peer forecasting on the network:** systems with inverter rating below panel rating were omitted because clipping hides irradiance variability; 133 locations remained — [Elsinga thesis, p. 66](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1). Published as doi 10.1016/j.apenergy.2017.09.115.
- The thesis synthesis says metadata uncertainty, outages, shading and inverter clipping are "considerable", and measurement-error outliers were "more extreme than Normally distributed errors" — [thesis p. 158](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1).
- Cloud-motion direction derived from time lags between systems agreed with a sky camera with a median absolute error of 20° to 40° depending on the method pair — [thesis Table 6.1, p. 147](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1).
- **Day-ahead forecasting, 152 systems of the province, January 2014 to February 2017:** selected for ≥ 95 % diurnal availability; night set to 0, negatives to NaN, NaN filled by linear interpolation of the clear-sky index for up to 3 h — [Visser et al. 2022, Renewable Energy 183, Secs. 2.2, 3.1](https://dspace.library.uu.nl/handle/1874/413445).
- **Conformal prediction:** 29 % missing on average (12-77 %); the authors aggregated all 175 systems for that reason; visual inspection of *hourly aggregated* data "does not indicate outliers" — [Renkema et al. 2024, Sec. 3.1](https://dspace.library.uu.nl/server/api/core/bitstreams/6adbb7db-49e2-4b5e-ae83-e8ab1d5c7dd6/content).
- **Hybrid forecasting on ID107:** "Data inspection identified no significant anomalies or outliers", after conversion to hourly — [De Oliveira Santos et al. 2025](https://edepot.wur.nl/704451).
- **Cloud optical depth from ID023** (`_ac` file, compared with the Cabauw BSRN station): somewhat lower performance than the other sites; causes such as inverter malfunction could not be investigated without historic metadata — [Wandji Nyamsi et al. 2026, Sec. 5.1](https://amt.copernicus.org/articles/19/899/2026/amt-19-899-2026.pdf).
- **Representative characteristics of PV systems** (Killinger et al. 2018): a metadata study of 2.8 million systems (tilt, azimuth, capacity, yield), including 7,180 Dutch systems; it is not a study of these time series — [Killinger et al. 2018](https://dspace.library.uu.nl/handle/1874/369808).

### Inferences
- "No anomalies" statements refer to hourly or fleet-aggregated data and do not certify 1-min data. Short stuck runs, spikes and clock errors of minutes are averaged out.
- The network's lag-based results suggest that system clocks were not grossly inconsistent (many minutes to an hour) in March-August 2015. This is weak, indirect evidence and no bound can be derived from it.
- ID023 is attractive for an external check because Cabauw provides 1-min BSRN irradiance. A clear-day solar-noon and ramp-timing comparison could bound its clock offset, which most systems lack.
- The AC limit is read from observed data, so the 3.0/3.2 kW type of plateau is probably below the estimated AC limit and kept. Kreuwel's result shows that **stepwise plateaus with abrupt falls are normal inverter behaviour** and look like stuck values, saturation or a gain step.

### Gaps
- "Meng" forecasting or degradation work on this dataset: I found no match.
- My citation list came from Semantic Scholar and was truncated on display, so it is not exhaustive. Closed-access citing papers were not read.
- No soiling, snow or degradation study using these 175 systems was found.

## 4. Legitimate behaviour that mimics defects

### Takeaway
Clipping, cloud enhancement, fast cloud edges, shading, snow, trips and standby draw reproduce the appearance of most taxonomy defects. Physical degradation (about 0.5-0.75 %/year) is the same order as plausible slow gain drift, so AC power alone cannot separate the two.

### Cited Findings

| Behaviour | Evidence | Defect it mimics |
|---|---|---|
| Inverter clipping and thermal step plateaus | Plateaus at 3.2/3.0 kW on a 2.6 kW inverter, steps about 10 min apart — [Kreuwel 2020](https://edepot.wur.nl/525202) | saturation, stuck, gain step |
| Cloud enhancement | Irradiance above 1200 W/m² on highly variable days versus about 1000 W/m² on high-yield days; peaks persist at 5 s to 1 min and vanish at 15 min — [Kreuwel 2020, Secs. 3.3-3.4](https://edepot.wur.nl/525202) | spike, burst |
| Cloud ramps | Largest ramps about 20 % at 5 s, 70-80 % at 5-10 min — [Kreuwel 2020, abstract](https://edepot.wur.nl/525202) | glitch, burst, noise |
| Object shading | Midday dip from "possibly a chimney" on a clear day — [Visser 2022, App. A](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1). Shading can enter a data-driven clear-sky baseline as a regular feature — [Meyers et al. 2019, Fig. 3](https://arxiv.org/pdf/1907.08279) | negative glitch, bias at fixed hours |
| Grid over-voltage | Dutch definition: voltage above 253 V for at least 60 s; over 200,000 events in one third of the Netherlands; typical duration about 5 min; driven by high PV output — [Kreuwel et al. overvoltage study](https://edepot.wur.nl/554203) | hard-over to zero, dropouts, gaps |
| Module/system degradation | Literature median 0.5 %/year, mean 0.8 %/year, 78 % of values below 1 %/year — [Jordan & Kurtz 2012](https://docs.nlr.gov/docs/fy12osti/51664.pdf). US fleet median −0.75 %/year — [Deline et al. 2024](https://docs.nlr.gov/docs/fy24osti/88769.pdf) | drift |
| Inverter standby | See Section 1 — [Upp FAQ](https://web.archive.org/web/20150104173240/http://www.uppenergy.nl:80/faq) | negative bias |

- The over-voltage study found **no** reduction in event duration attributable to inverter or grid control — [same source](https://edepot.wur.nl/554203).
- NREL lists the physical issues seen in real PV data: soiling, string outages, utility curtailment, inverter clipping, permanent degradation, misalignment and self-shading — [Muller et al. 2023, Sec. 1.2](https://docs.nlr.gov/docs/fy23osti/86459.pdf).

### Inferences
- Four years at 0.5-0.75 %/year is about 2-3 % cumulative loss, comparable with the "few percent" residual factors of Section 1. A small injected drift would sit on an unknown natural trend of similar size. Injected drift should be several times larger, and results should be reported as added to an unknown background.
- An injected constant gain or bias has a known *change*, but the *original* absolute correctness is not certified. Paired clean/corrupted evaluation is defensible; claiming that the original is unbiased is not.
- Clear days (smooth, predictable) are the best windows for spikes, noise, stuck and time-shift injections. Highly variable days are the hard negatives.
- 67 of 175 systems have estimated DC/AC ratio above 1, and 28 above 1.1 (my count from `metadata.csv`). Clipping-prone systems can be separated in advance.

### Gaps
- No measured instrument drift figure for Upp sensors or comparable low-cost CT meters was found, so the degradation-versus-instrument-drift comparison is only qualitative.
- No Utrecht-specific snow, soiling or curtailment measurements were found. No inverter event logs exist in the dataset.

## 5. Reference-free detection methods and fault-injection precedents

### Takeaway
Open tools can find large clock errors, exact repeats or interpolation, clipping and abrupt gain steps. They cannot certify offsets of a few minutes, constant gain error or slow drift. Artificial insertion of known errors into screened PV data has direct NREL precedents.

### Cited Findings

**Time shifts**
- NREL/SLAC took 19 AC power and irradiance streams from 8 systems judged free of time shifts and **randomly inserted** erroneous DST, random shifts of 15-120 min and wrong time zones, at 1-, 15-, 30- and 60-min sampling — [Perry, Meyers, Muller 2023](https://docs.nlr.gov/docs/fy23osti/85699.pdf). Average MAE in minutes:

| Issue | SDT-Alpha | SDT-Omega | PV-OSD | PV-CPD |
|---|---|---|---|---|
| Full DST | 35.32 | 13.77 | 9.57 | 3.56 |
| Partial DST | 22.27 | 12.76 | 8.78 | 5.35 |
| Wrong time zone | 18.47 | 17.84 | 7.65 | 1.83 |
| None (baseline) | 0.12 | 0.39 | 6.35 | 1.55 |
| Random shifts | 14.02 | 5.80 | 7.31 | 5.03 |

  (Row and column alignment checked with a table-mode extraction of the PDF.) The authors warn that PV-CPD may be favoured by its rounding to 15 min.
- `pvanalytics.quality.time.shifts_ruptures` rounds to multiples of `shift_min` (default 15 min) and needs segments of at least `period_min` (default 15) days — [pvanalytics docs](https://pvanalytics.readthedocs.io/en/stable/generated/pvanalytics.quality.time.shifts_ruptures.html).

**Gain or capacity steps**
- Changepoint detection on 101 manually labelled daily series: average F1 of 0.76 or more within a ±30-day window; aimed at abrupt shifts — [Perry & Muller 2022](https://docs.nlr.gov/docs/fy23osti/83062.pdf). Below two years of data no seasonal correction is applied — [pvanalytics docs](https://pvanalytics.readthedocs.io/en/stable/generated/pvanalytics.quality.data_shifts.detect_data_shifts.html).

**Stuck, interpolated, clipped**
- The PV Fleets example uses `stale_values_round(window=3, decimals=2)`, z-score outliers, completeness trimming, time-shift, data-shift and geometric clipping checks on 15-min data — [pvanalytics PV Fleets power QA](https://pvanalytics.readthedocs.io/en/stable/generated/gallery/pvfleets-qa-pipeline/pvfleets-power-qa.html).
- `clipping.geometric` downsamples data finer than 10 min to 15-min means — [pvanalytics docs](https://pvanalytics.readthedocs.io/en/stable/generated/pvanalytics.features.clipping.geometric.html).

**Baselines and degradation**
- Statistical Clear Sky Fitting estimates a clear-sky signal from power alone, with a year-over-year term representing overall degradation — [Meyers et al. 2019](https://arxiv.org/pdf/1907.08279).
- RdTools: irradiance sensor drift or recalibration biases degradation rates; the clear-sky workflow is proposed to avoid it — [Deceglie et al. 2018](https://docs.nlr.gov/docs/fy18osti/71468.pdf).
- PV-Pro needs DC voltage, DC current, module temperature and plane-of-array irradiance — [PV-Pro README](https://github.com/DuraMAT/pvpro).

**Realistic error rates and injection precedent**
- NREL built a synthetic PV dataset with documented quality and physical problems because true parameters are unknown in real data. In 47 QA-passed real systems, three problems persisted: missing days, residual seasonality and data shifts of tens of percent. Outages averaged 3.1 days (sd 10.5), 8.6 per year (sd 8.3) — [Muller, Anderson, Deceglie 2023, Sec. 1.1](https://docs.nlr.gov/docs/fy23osti/86459.pdf). Dataset doi 10.21948/1999772.

### Inferences
- PV-Pro is not applicable here: only AC power is published.
- RdTools' clear-sky approach removes *irradiance*-sensor drift. It does not remove *power-meter* drift, which would appear as degradation. No listed tool separates the two from AC power alone.
- The time-shift survey is the closest methodological precedent for this project: screen real streams, insert known errors, record them, score against the insertion log.
- A solar-noon screen can plausibly exclude 1 h DST errors and shifts of tens of minutes. It cannot support a claim of minute-level accuracy: the best algorithm averages 1.8-5.4 min of error on shifted series and 5.0 min on random shifts, and shading or non-south orientation moves the apparent noon.
- Longitude spans about 4.79° E to 5.62° E, i.e. about 3.3 min of solar time across the fleet. Use each system's own grid cell, not De Bilt, for noon tests.
- Neighbour comparison (cross-correlation of ramps on variable days) could resolve relative clock offsets better than noon tests, but cloud travel time creates real lags of minutes (9 min at 6.7 km in thesis Fig. 4.3, p. 70). It needs very close pairs or averaging over many wind directions.

### Gaps
- No published fault injection into the Utrecht dataset was found.
- No tool documentation states a minimum detectable gain step or drift.

## 6. Reading for the eligibility decision, defect by defect

### Takeaway
After project-specific screening, selected daytime windows are defensible hosts for short, large or structural defects (spike, glitch, burst, stuck, hard-over, missing, duplicates, large time shifts). Gain, bias and drift are defensible only as *relative* changes to an uncertified original; small clock errors and jitter are the weakest.

### Cited Findings
- The inputs are the findings in Sections 1-5. The main ones: undocumented accuracy and clock — [Visser 2022, Sec. II.B](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1), [Upp datasheet](https://web.archive.org/web/20130616033526/http://www.uppenergy.nl:80/static/documents/datasheet_nl.pdf); filters that only zero or delete — [Zenodo code](https://zenodo.org/records/10953360); insertion precedent — [Perry et al. 2023](https://docs.nlr.gov/docs/fy23osti/85699.pdf).

### Inferences (my assessment; the team decides)

| Defect | What QC/documentation supports | Main risk | Assessment and condition |
|---|---|---|---|
| Spike | Values above 1.4 × clear-sky or 1.025 × AC limit removed | Cloud enhancement; in-envelope spikes remain | Suitable on clear days, after a neighbour check |
| Glitch / burst | Only gross exceedance and extreme daily variability removed | Cloud transients look identical | Conditional: clear or uniformly overcast windows |
| Noise | No noise test; 0.7 W resolution known | Natural variability far exceeds instrument noise | Conditional: clear-day windows, level relative to local residual |
| Stuck | Runs of ≥ 21 equal values removed | Holds ≤ 20 min and decimal ramps can remain; plateaus and zeros are legitimate | Suitable after an own tolerance-based screen; exclude night and clipping |
| Hard-over | Upper envelope applied; zero runs ≥ 21 min removed | Trips to zero are real events | High rail suitable; zero rail conditional |
| Saturation | Real inverter clipping kept | Natural saturation already present | Use systems with DC/AC < 1 and inject below their natural maximum |
| Bias | Night negatives explained by standby | No zero-reference in filtered file | Relative change only; daytime; not "original is unbiased" |
| Scaling / gain | Not testable by qcpv; capacity fitted to the data | Constant gain error unknown | Relative step only, well above a few percent, after a changepoint screen |
| Drift | Not tested | Degradation 0.5-0.75 %/year, soiling, seasonality | Weak for slow drift; conditional for short, strong, relative drift |
| Missing (MCAR/MAR/MNAR) | Natural NaN plus QC NaN | QC NaN are value-dependent; night NaN became 0 | Suitable only inside complete daytime blocks; use the unfiltered file to label natural gaps |
| Timestamp shift | UTC stated; no clock evidence | True offset unknown | Large shifts (≥ 15-60 min) suitable after a noon screen; small shifts not |
| Progressive clock offset | Nothing | Cannot exclude natural clock drift of minutes | Weak; only offsets well above the screening error |
| Jitter | Published on a regular 1-min grid | Original 2 s stamps lost | Only as an artificial change to the grid; no claim about native jitter |
| Duplicates | Not mentioned; structurally checkable | None if index is unique | Suitable after an index check |
| DST error | UTC stated | Wrong conversion for some systems not excluded | Suitable after a noon test across both transitions per system |

Recommended screening before any injection:
1. Build a mask from the unfiltered-versus-`_ac` comparison: unchanged, set to 0, set to NaN, changed otherwise (the last class should be empty).
2. Inject only where both files agree, zenith is below about 80°, and the window is complete.
3. Run a tolerance-based test for linear and constant runs from 3 samples upward.
4. Test solar noon per system and season on the unfiltered file.
5. Screen each system for gain steps against its neighbours.
6. Record clipping-prone systems and the estimated AC limit.
7. Prefer January 2014 to August 2015, where the authors report the highest availability.

### Gaps
- All thresholds above still need confirmation on the data themselves; that is outside this literature task.

## 7. Sources not accessed or only partly verified

### Takeaway
The core primary sources (paper, erratum, thesis, code in both versions, logger datasheet) were read directly. The items below were not.

### Cited Findings
- Killinger, Engerer, Müller 2017, "QCPV" (doi 10.1016/j.solener.2016.12.053): full text not accessed. Only the abstract record and the authors' [open 2017 ISES paper](https://proceedings.ises.org/conference/swc2017/papers/swc2017-0138-Killinger.pdf) were seen; the latter confirms that atypical values are set to NaN.
- The publisher copies of the erratum (AIP, WUR) were behind an anti-bot page; the open Utrecht repository copy was used instead ([handle](https://dspace.library.uu.nl/handle/1874/437467)).

### Inferences
- None.

### Gaps
- Elsinga & van Sark 2017 (Applied Energy) journal version: not opened; thesis Chapter 4 was used.
- PVPRO article (doi 10.1016/j.solener.2023.03.011): only the project README was read.
- IEC 61724-1 and IEC 61869 texts: not accessed, so no accuracy-class comparison is made.
- A TU Delft thesis on soiling in Delft appeared in search results but was not read, so no figure is used.
