# Utrecht rooftop PV (175 systems, 1-min AC power, 2014-2017): declared screening and known remaining defects

Reading conventions
- "Quoted" text is copied from the source. **Inferences** are mine. [TEST] = I ran only the isolated logic lines of the filter on small synthetic series; no statistics were computed on the real CSVs.
- "I found no statement" means the source was read or searched and nothing was found.
- Script lines refer to `qcpv.py` in Zenodo v2 (md5 `5ab06e01…`, same as the local copy).
- Page "043501-N" = journal page. "Thesis p. N" = printed page.
- Older notes = `research_notes/02_utrecht_pv.md`. What was confirmed, corrected or not checkable is listed in the last section.

Main sources
- [Visser 2022](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1) (doi 10.1063/5.0100939), re-read in full for this note
- [Zenodo v2](https://zenodo.org/records/10953360), [Zenodo v1](https://zenodo.org/records/6906504), [Erratum 2024](https://dspace.library.uu.nl/handle/1874/437467)
- [Elsinga thesis 2017](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1)

## 1. Per defect family: what was screened, how, and what was left?

### Takeaway
The publisher screens gross events only: negatives, values above an envelope, exact flat or linear runs longer than 20 min, days with too few data, and days whose energy is far from the fleet. The publisher does not test for constant bias, gain error, drift, noise level, in-envelope spikes or timestamp errors. "Filtered" therefore means "values that broke one of these rules were deleted", not "the remaining values were verified or calibrated".

### Cited Findings

**What the authors mean by "quality controlled" and "filtered"**
- Purpose: "The objective of this quality control routine is to detect erroneous values." — [Visser 2022, Sec. I, p. 043501-1](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1)
- Action: "The filtered values present the values that are flagged and set to NaN or removed per filter." — [Visser 2022, Sec. IV.B, p. 043501-9](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1)
- Exception, the night filter: it "sets values to zero, including values that were formerly reported as NaN" — [same, p. 043501-9](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1)
- No flag column is published. The three power files are unfiltered, `_sc` (single-system filters) and `_ac` (single + across-system filters) — [Zenodo v2](https://zenodo.org/records/10953360). Neither version lists a readme file; the documentation is the record description, the paper and the code.
- The record claims "high quality PV power measurements" and that qcpv "can be applied to filter erroneous PV power measurements" — [Zenodo v2](https://zenodo.org/records/10953360).
- System-level selection: 27 of 202 systems were removed, either for under one year of data or because DC-capacity estimation was "deemed unreliable… solely for PV systems that experience significant shadowing"; "identified through visual inspection" — [Visser 2022, Sec. IV.C, p. 043501-10](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1).

**Main table.** Columns (a)-(d) are facts from the paper or code unless marked "Inf."; (e) lists native defects reported by anyone. All quotes in the table are from [Visser 2022](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1) unless another link is given; script lines are from [qcpv.py on Zenodo](https://zenodo.org/records/10953360).

| Defect family | (a) Screened? Test and threshold | (b) Quote and location | (c) Action | (d) Not covered | (e) Native defects reported |
|---|---|---|---|---|---|
| **Spike / glitch** | Partly. Upper: P > 1.025 × estimated AC capacity; P > 1.4 × clear-sky power at zenith < 80° (extra floor of 0.125 or 0.075 × DC capacity above 80° and 85°). Lower: P < 0 | "An upper limit filter is applied to identify unrealistic high values" (p. 043501-7); "assigns NaN values to all negative values" (p. 043501-7). Lines 236, 297, 337-344 | → NaN (negatives within 30 min of sunrise/sunset → 0, line 211) | Any spike inside the envelope; any downward spike that stays ≥ 0. There is no rate-of-change or neighbour-in-time test (Inf. from code) | 1.53 M values above the limit, 4.35 M daytime negatives (Table III). Example ID082, 6 July 2014 (Fig. 8) |
| **Burst** | Partly, by day. Std of normalised output > 0.35 → whole day | "flag and remove days where persistent or highly fluctuating power values are reported" (p. 043501-7). Lines 450-457 | Whole day → NaN | Short bursts. The rule needs very strong fluctuation over the whole day [TEST, below] | 0.16 M values removed by this filter, 0.05 % (Table III). I found no burst described individually |
| **Bias (offset)** | No dedicated test. Negatives removed; day-energy rule catches only large offsets | I found no statement on offset in the paper. The word "bias" is used only for the capacity fit: "a mean bias of less than ±0.2%" (p. 043501-8) | – | Constant or small offsets. Night is forced to 0, so the zero level cannot be checked in the filtered files (Inf.) | None reported. The standby explanation of negatives comes from the vendor — [Upp FAQ](https://web.archive.org/web/20150104173240/http://www.uppenergy.nl:80/faq) |
| **Drift** | No | I found no statement: the words drift, degradation and soiling do not occur in the paper | – | All slow drift. Only a day more than 0.25 from the fleet-mean energy ratio is removed | None measured. The same group's thesis corrected "aging, soiling or other systematic errors" by factors "in the order of a few percent" — [thesis p. 67](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1) |
| **Scaling / gain** | Indirect. Daily energy ratio outside fleet mean ± 0.25 | "enables to flag and remove every day (d) with significant deviating power production values"; k "was empirically set to 0.25" (p. 043501-8). Lines 513-518, 588 | Whole day → NaN | Constant gain error: capacity is fitted to the same data, and the code divides each ratio by the system's own maximum | 4.08 M values removed, 1.12 % (Table III); causes not given. Owner-reported capacities had "several mistakes" (p. 043501-2) |
| **Noise** | No | I found no statement: the word noise does not occur in the paper. Only resolution is given: "0.7 W resolution" (p. 043501-2) | – | Any noise level below the "highly fluctuating day" rule | None reported |
| **Flat line: stuck** | Yes. Equal first differences for ≥ 20 steps, per day, zenith < 85° | "some data loggers were found to temporary report a constant, a linear increasing or decreasing value"; NaN if "violated for at least 20 consecutive time steps, i.e., a period of 20 min or more" (p. 043501-7). Lines 392-397 | Run → NaN | Holds of up to 20 equal readings; near-constant holds; most interpolated ramps [TEST] | **Confirmed by the authors**: 0.38 M values, 0.13 %. ID082 on 7 August 2014 stuck at 0 around noon, "caused by temporary failure of the data logger" (Fig. 9) |
| **Flat line: hard-over / saturation** | High rail: AC limit × 1.025 and 1.4 × clear-sky. Zero rail: only as a stuck run | As above | → NaN | Meter saturation is not discussed. Real zero-output events are not separated from logger faults (Inf.) | None reported apart from the stuck-at-0 example |
| **Inverter clipping** | Recognised and **kept** | "characterized by a cut off power value, which is rarely exceeded" (p. 043501-5). Capacity read by "visual inspection" of the distribution | Not removed; only P > 1.025 × limit → NaN. Exactly flat clipping of > 20 min would also be deleted as "linear" (Inf.) | No clipping flag is published | Yes, native. ID077 clips at 2950 W (Figs. 5-6). Plateaus at 3.2 and 3.0 kW on a 2.6 kW system of the same network — [Kreuwel 2020](https://edepot.wur.nl/525202) |
| **Missing values** | Yes. Day removed if < 50 % of minutes present at zenith < 85°; run twice | "A complete day is removed from the dataset in case the daily power measurements fall below 50%" (p. 043501-5). Lines 54-60 | Day → NaN. No interpolation anywhere in the script. Night NaN → 0 | Causes are not labelled per gap; QC deletions are not distinguishable from outages in `_ac` alone | 49.2 M NaN (14.9 %) before filtering (Table III). See Section 5 for 29 % after filtering |
| **Timestamp errors** (shift, clock drift, jitter, duplicates, DST) | No | I found no statement on clock, synchronisation, duplicates or DST. Only "Timestamps are in UTC" — [Zenodo](https://zenodo.org/records/10953360) | – | Everything in this family | None reported for this network. The GPRS "time stamp mismatching" in the thesis (p. 27) belongs to an earlier 25-system network |

**Counts do not agree inside the paper**
- Table III ends at 266.5 M values after single-system filters and 262.4 M after all filters. The text gives 264.3 M and 260.3 M, with "a total of 10.7 × 10⁶" removed at the single stage — [Visser 2022, p. 043501-9](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1). The erratum does not address this — [Erratum](https://dspace.library.uu.nl/handle/1874/437467).

**Independent evaluation of this exact routine (new evidence)**
- The Finnish Meteorological Institute re-applied the routine to its own PV data. Sentences indexed by Semantic Scholar: "Applying the quality-control routine of Visser et al. (2022) highlighted several shortcomings under high-latitude, low-sun conditions" and "In the original implementation (Visser et al. 2022), values or entire days failing a filter are removed" — [Semantic Scholar citation contexts](https://api.semanticscholar.org/graph/v1/paper/DOI:10.1063/5.0100939/citations?fields=title,contexts&limit=100) for [Karhu et al., Geoscience Data Journal](https://doi.org/10.1002/gdj3.70039).
- Search-engine excerpts of the same paper say the routine flags many genuine issues, but also rejects acceptable data and misses some obvious problems, and that one daily-energy-ratio flag looked like a false positive on manual inspection — [Karhu et al.](https://doi.org/10.1002/gdj3.70039). **I could not open the full text (HTTP 403 and a bot check), so treat this wording as second-hand.** It concerns Finnish data, not the Utrecht data.

### Inferences

**Logic tests on synthetic series [TEST]**
- *Stuck:* 15, 19 and 20 equal readings gave 0 flagged. 21 readings gave 20 flagged, so the first reading always stays. The paper says 20 time steps; the code needs 21 equal readings.
- *Near-stuck:* a 60-min hold with 0.01 W of jitter gave 0 flagged.
- *Linear ramps:* 400 random interpolated ramps per case. Only about 4-7 % were mostly flagged at full float precision, and about 0-2 % when rounded to 1-2 decimals. The test uses exact float equality (line 393). **Linear-interpolated gaps are therefore largely invisible to this filter.**
- *Fluctuation rule:* added white noise with standard deviation up to 0.2 × DC capacity did not trigger the 0.35 limit; 0.3 did (v2 formula). With the v1 formula (no cosine of zenith) even 0.4 did not. The published CSVs are byte-identical in v1 and v2, so they predate the v2 formula. If they were made with v1 code, the "highly fluctuating" branch almost never fired.

**Risk that an unlabelled native defect of the same kind makes scoring unfair** (my assessment, not the authors')

| Family | Native risk in `_ac` | Consequence for injection |
|---|---|---|
| Spike / glitch | Medium. In-envelope spikes were never searched for; cloud edges look the same | Inject in clear-sky windows after an own neighbour/Hampel check |
| Burst | Medium | As above. Do not rely on the 0.05 % removed as proof of cleanliness |
| Bias | Unknown | Score only the injected *change*, never "the original is unbiased" |
| Drift | Unknown; a natural trend is expected | Weakest family. Use strong, short, relative drift, and compare with neighbours |
| Scaling / gain | Unknown constant error; large daily errors removed | A relative step is defensible after a changepoint screen |
| Noise | Unknown level | Define relative to the local clear-day residual |
| Stuck | **Known to exist**; ≤ 20-min holds and ramps remain | Must re-screen with a tolerance from 3 samples upward before injecting |
| Hard-over, high rail | Low above the envelope | Suitable. An injected value above 1.025 × AC limit has no native twin in `_ac` |
| Zero rail | Medium: trips, snow and logger faults up to 20 min remain | Conditional |
| Saturation | **Native in many systems**. 67 of 175 have estimated DC/AC > 1, 28 above 1.1 (my count from `metadata.csv`) | Use systems with DC/AC < 1 |
| Missing | Native and frequent, but directly visible as NaN | Suitable inside complete daytime blocks; native NaN can be labelled |
| Timestamp | Unknown, never tested | Large shifts only, after an own solar-noon check |

### Gaps
- I found no published list of which values each filter removed. It can only be partly rebuilt by comparing the unfiltered and `_ac` files.
- Whether the published CSVs were made with the v1 script is not stated.

## 2. What do the authors and related work say about meter type, accuracy, loggers, clock and calibration?

### Takeaway
The meter is a commercial Upp Energy sensor wired **in line** on the inverter AC cable with an internal current transformer. It is not a clamp-on sensor. The thesis calls it "calibrated", but I found no procedure, certificate, accuracy class or clock statement anywhere.

### Cited Findings
- "Every PV system is directly connected on the AC side of the inverter with a data logger that measures the AC power output… recorded at 0.5 Hz… and 0.7 W resolution" — [Visser 2022, Sec. II.B.1, p. 043501-2](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1). The words calibration, accuracy and clock do not occur in that paper (full-text search).
- "commercial off-the-shelf but calibrated Upp-energy power measurement data loggers" — [thesis p. 65](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1). Also "a commercial but calibrated combined power measurement / data logger device (Upp Energy)" — [thesis p. 58](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1).
- **In-line installation:** the manual says to cut the AC cable in two and push the bare wires into the sensor terminals ("Knip de stroomkabel vanaf de omvormer doormidden") — [Upp manual v1.1, p. 4](https://web.archive.org/web/20130616034154/http://www.uppenergy.nl:80/static/documents/manual_nl.pdf). It says the sensor "meet nauwkeurig" (measures accurately) but gives no number.
- Product page that the paper cites as its instrument reference: 24 A nominal, 48 A peak, "CT (Current transformer)", real/reactive/apparent power, interval "Continue", DIN rail, powered from the inverter cable. No accuracy figure — [Upp 1F product page, archived July 2014](https://web.archive.org/web/20140713015524/http://upp.nl/product/details/1f).
- The vendor states that received data are "geschikt gemaakt" (made suitable) for presentation, and that it runs "controle functies" (check functions) to judge whether an installation works properly. Sites without internet got a GSM version of the box — [Upp solution page, archived June 2012](https://web.archive.org/web/20120623223349/http://upp.nl:80/solution).
- Buffering during internet loss: up to two weeks with one sensor — [Upp FAQ](https://web.archive.org/web/20150104173240/http://www.uppenergy.nl:80/faq).
- **1-min aggregation (closes an old gap):** a later paper co-authored by the dataset's first author says the 1-min values "are constructed considering the average of the registered power values" — [Campion et al. 2025, Sec. 2.3.3](https://dspace.library.uu.nl/handle/1874/474459) (doi 10.1016/j.rser.2024.115044).
- For the thesis's own validation: mean over 60 s bins, and "Missing values were interpolated at 1st order" — [thesis p. 66](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1).

### Inferences
- "Calibrated" is an unsupported adjective in this documentation. It cannot be cited as evidence of low bias or low drift.
- An in-line sensor removes some clamp-on errors (open jaw, wrong position). It does not remove CT ratio or phase error.
- Averaging about 30 samples smooths second-scale spikes. A 1-min spike in the data is therefore already an average.
- The vendor-side processing means the "unfiltered" file may not be raw sensor output. The extent is unknown.

### Gaps
- I found no statement on: clock source, sensor time versus server arrival time, minute-label convention, minimum number of 2-s samples per minute, logger replacements, or whether the "unfiltered" file contains interpolated values.

## 3. What do datasheets or independent tests say about bias, noise, resolution and drift?

### Takeaway
I found no independent test of the Upp sensor and no manufacturer accuracy figure. Tests of other low-cost CT meters show errors of roughly 4-6 % at a few hundred watts, which gives only an order of magnitude.

### Cited Findings
- The Upp datasheet gives current range, method, temperature range (-40 to +70 °C) and radio data. It has no accuracy, temperature-coefficient or long-term stability line — [Upp datasheet, archived June 2013](https://web.archive.org/web/20130616033526/http://www.uppenergy.nl:80/static/documents/datasheet_nl.pdf).
- A different low-cost CT meter (Current Cost) "produces errors of less than 6% as long as the power is above 100 watts" in a lab comparison — [UK-DALE paper, Technical Validation](https://arxiv.org/pdf/1404.0284).
- A research split-core meter (Triumvi) had "4.3% RMS error" over 150-600 W; the error "comes primarily from an offset present during the steady-states… and from spikes when the load suddenly changes" — [Campbell et al. 2018](https://www.cs.virginia.edu/~bjc8c/papers/campbell18triumvi.pdf).

### Inferences
- These devices are not the Upp sensor, so 4-6 % must not be quoted as its accuracy. They only show that a few-percent gain or offset error is plausible for this class.
- An injected gain or bias of a few percent would be inside this plausible native error. It should be clearly larger.

### Gaps
- Upp drift per year, noise floor, temperature effect and low-load error: I found no figure from the maker, the authors or testers.

## 4. What do PV data-quality guides say such filters detect and miss?

### Takeaway
The international guides ask for more checks than this routine has: tolerance-based stuck tests, abrupt-change tests and duplicate checks; open tools add time-shift, capacity-shift and clipping detectors. Even the guides call range filters a minimum that is often insufficient.

### Cited Findings
- IEA-PVPS Task 13 (2024) on IEC 61724-3:2016: the recommended AC-power range filter is -0.01 to 1.02 × STC power at 15-min resolution. The standard "specifies to detect and omit missing data or duplicates, stuck values and data with abrupt changes… detected using derivatives" — [T13-28:2024, Sec. 3.3, Table 3, p. 39](https://iea-pvps.org/wp-content/uploads/2024/12/IEA-PVPS-T13-28-2024-REPORT-Technical-and-Economic-KPIs.pdf).
- "The application of these filters should be the minimum requirement of a cleaning process but will often not be sufficient", and the standard "does not specify at what levels of erroneous data imputation or filtering should be conducted" — [same, p. 39](https://iea-pvps.org/wp-content/uploads/2024/12/IEA-PVPS-T13-28-2024-REPORT-Technical-and-Economic-KPIs.pdf).
- Task 13 found clipping, data shifts and wrong-polarity negative periods in several real benchmark datasets ("It is likely that the polarity has been switched for the time period of recorded negative values") — [T13-22:2021, Sec. 3.4.2](https://iea-pvps.org/wp-content/uploads/2021/04/IEA-PVPS-T13-22_2021-Assessment-of-Performance-Loss-Rate-of-PV-Power-Systems-report.pdf).
- PVAnalytics offers separate tests per family: `stale_values_diff`, `interpolation_diff`, `tukey`/`zscore`/`hampel`, `shifts_ruptures`, `has_dst`, `detect_data_shifts`, clipping `levels`/`threshold`/`geometric` — [PVAnalytics API](https://pvanalytics.readthedocs.io/en/stable/api.html).
- Its stale and linear tests default to a **window of 6** with tolerance (rtol 1e-5, atol 1e-8) — [stale_values_diff](https://pvanalytics.readthedocs.io/en/stable/generated/pvanalytics.quality.gaps.stale_values_diff.html), [interpolation_diff](https://pvanalytics.readthedocs.io/en/stable/generated/pvanalytics.quality.gaps.interpolation_diff.html).
- Its capacity-shift test is not season-corrected below 2 years of data — [detect_data_shifts](https://pvanalytics.readthedocs.io/en/stable/generated/pvanalytics.quality.data_shifts.detect_data_shifts.html).

**Comparison per family** (guide or tool check from the sources above; qcpv column from [the code](https://zenodo.org/records/10953360))

| Family | Check in guides/tools | In qcpv? |
|---|---|---|
| Range / hard-over | -0.01 to 1.02 × STC power | Yes: < 0; > 1.025 × AC limit; > 1.4 × clear-sky |
| Spike (abrupt change) | Derivative test; Hampel, z-score | No |
| Stuck / interpolated | Derivative test; window 6 with tolerance | Yes, but ≥ 21 readings and exact equality |
| Clipping | `levels`, `threshold`, `geometric` | No flag |
| Gain step | `detect_data_shifts` | No; only a daily ± 0.25 band |
| Time shift, DST | `shifts_ruptures`, `has_dst` | No |
| Duplicates | Required by IEC per Task 13 | No |
| Bias, slow drift, noise of the power meter | I found no dedicated AC-power test in the API list | No |

### Inferences
- The missing guide checks are the ones the project must run itself before injection: tolerance-based stuck/linear test, derivative or Hampel test, changepoint test, time-shift test, duplicate-index check.
- For bias, slow drift and noise, neither the publisher nor the standard tools can certify the original series. Only relative claims are safe.

### Gaps
- IEC 61724-1/-3 texts are paywalled. I used Task 13's description, not the standard itself.
- The Solar Data Tools documentation page I opened does not list its detected problems or limits, so I make no claim from it. RdTools documentation was not opened in this round (see the older notes).
- These guides are written mostly for 15-min data. I found no guide with thresholds for 1-min residential power.

## 5. Who used the dataset, and did they report extra cleaning or defects?

### Takeaway
Later users report long gaps, extra outlier removal and aggregation to 15 min or 1 h. None that I could read reports a time shift, gain step, drift or degradation, but none describes testing for them either.

### Cited Findings

| Study | Data used | Extra cleaning or problem reported |
|---|---|---|
| [DePIN forecasting 2025, Secs. 3.1-3.2](https://www.mdpi.com/2571-9394/7/4/77) | 47 systems kept, Jan-Sep 2017 | "all systems experienced extended periods of missing data in 2016"; systems with > 20 % missing dropped; Z-score > 3 removed; gaps filled by multivariate regression (MICE); **negatives set to 0** and 22:00-05:00 set to 0; 15-min |
| [Conformal prediction 2024, Sec. 3.1](https://dspace.library.uu.nl/server/api/core/bitstreams/6adbb7db-49e2-4b5e-ae83-e8ab1d5c7dd6/content) | All 175, aggregated | "On average 29% of the data is missing, ranging from 12% to 77%"; hourly data show no outliers by visual inspection |
| [Conformal prediction for bidding, PSCC 2024](https://arxiv.org/pdf/2403.20149) | All 175, aggregated hourly | "night values are set to zero and outliers are removed"; rule not given |
| [Campion et al. 2025, Sec. 2.3.3](https://dspace.library.uu.nl/handle/1874/474459) | ID002, filtered | 8.6 % missing, "from disconnection or a power outage… or originate from the data filtering process"; ID002 chosen for high availability |
| [Hybrid forecasting 2026, Sec. 2.3](https://edepot.wur.nl/721032) | ID107 | Theoretical-power checks and removal of days with excessive gaps; then "Data inspection identified no significant anomalies or outliers"; hourly |
| [Q-CNN-GRU 2025](https://doi.org/10.1038/s41598-025-12797-8) | ID003 | Resampling, zenith filter, missing-value handling; the passages I read name no native defect |
| [Living Forecast 2025](https://arxiv.org/pdf/2510.12271) | 175 households, 15-min | Normalised by estimated AC capacity; values after 17:00 excluded from scoring; no defect reported |
| [Clustering 2025, Sec. IV.A](https://arxiv.org/pdf/2505.10699) | 175 | "simultaneous data unavailability among all users for consecutive months" |
| [Cloud optical depth 2026, Sec. 5.1](https://amt.copernicus.org/articles/19/899/2026/amt-19-899-2026.pdf) | ID023, `_ac` | "somewhat lower performance"; causes "like inverter malfunctions, electrical issues" could not be investigated because historic metadata are unavailable |
| [Kreuwel et al. 2020](https://edepot.wur.nl/525202) | Two household systems of the same network, 2-s data | Clipping plateaus at 3.2 and 3.0 kW, about 10 min apart, called an inverter artefact; output "can exceed the capacity significantly" on variable days |
| [Visser et al. 2022, Renewable Energy, Sec. 2.2](https://dspace.library.uu.nl/handle/1874/413445) | 152 systems, 2014 to Feb 2017 | ≥ 95 % diurnal availability required; negatives → NaN; NaN interpolated up to 3 h |

- Citation coverage: OpenAlex lists 31 citing works and Semantic Scholar 24 — [OpenAlex record](https://api.openalex.org/works/doi:10.1063/5.0100939).

### Inferences
- 2016 is a poor year for host windows. This agrees with the authors' own advice that availability is highest from January 2014 to August 2015 ([Visser 2022, Sec. VI](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1)).
- "No anomalies" statements refer to hourly data. They do not certify 1-min data.
- If the DePIN study met negatives, it probably used the unfiltered file, because the filtered files should contain none. The paper does not say which file it used.
- Silence about time shifts or gain steps is absence of testing, not evidence of absence.

### Gaps
- Closed or blocked citing papers were not read, including the multi-site graph-network, copula and clear-sky-index papers (IEEE), and the FMI full text.
- I found no study of soiling, snow, degradation or clock error on these 175 systems, and no artificial fault injection into them.
- A Utrecht thesis on PV monitoring ([Tsafarakis 2023](https://dspace.library.uu.nl/handle/1874/428856)) may contain related malfunction work. I could not download its text, and do not know whether it uses this network.

## 6. Status of the older notes' main claims

### Takeaway
The older notes hold up on all central points. Two statements needed correction or refinement, one gap is now closed, and three items could not be checked.

### Cited Findings

| Older claim | Status | Evidence |
|---|---|---|
| Filters, order, thresholds and line numbers of qcpv | **Confirmed** | [Zenodo code](https://zenodo.org/records/10953360) re-read line by line |
| Script only sets 0 or NaN, never interpolates | **Confirmed** | Same |
| Power CSVs identical in v1 and v2; only the persistence line changed | **Confirmed** (md5 from the Zenodo API; my diff of both scripts) | [v1](https://zenodo.org/records/6906504), [v2](https://zenodo.org/records/10953360) |
| Erratum changes only equations (7)-(10) | **Confirmed**: "the explanation, results, and code used and published in the original work were correct" | [Erratum](https://dspace.library.uu.nl/handle/1874/437467) |
| Table III and text totals disagree | **Confirmed** | [Visser 2022, p. 043501-9](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1) |
| "Commercial but calibrated", without procedure | **Confirmed** | [Thesis pp. 58, 65](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1) |
| GPRS time-stamp mismatch belongs to an earlier network | **Confirmed** | [Thesis p. 27](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1) |
| Interpolated ramps "were not flagged at all" | **Corrected**: a few percent are flagged, depending on float rounding; most are not | [TEST], Section 1 |
| Stuck filter needs ≥ 21 readings and leaves the first | **Confirmed** | [TEST], Section 1 |
| 1-min aggregation function undocumented | **Closed**: average of the registered values. Minimum count and label convention still undocumented | [Campion et al. 2025](https://dspace.library.uu.nl/handle/1874/474459) |
| CT-based sensor | **Refined**: in-line device with internal CT, not a clamp | [Upp manual, p. 4](https://web.archive.org/web/20130616034154/http://www.uppenergy.nl:80/static/documents/manual_nl.pdf) |
| 67 systems with DC/AC > 1, 28 above 1.1, maximum AC 7.6 kW | **Confirmed** (recount of `metadata.csv`) | [Zenodo](https://zenodo.org/records/10953360) |

### Inferences
- The persistence rule is weaker than the older notes imply. Its upper branch needs extreme all-day fluctuation, so it gives little evidence against native noise or bursts.

### Gaps
- Could not check: the full text of the original QCPV paper (Killinger et al. 2017, doi 10.1016/j.solener.2016.12.053; no open copy found); the IEC standards; the Applied Energy version of the peer-to-peer paper (not opened).
- Not re-verified in this round: the NREL time-shift benchmark figures, degradation rates and grid over-voltage evidence of the older notes (Sections 4-5 there).
