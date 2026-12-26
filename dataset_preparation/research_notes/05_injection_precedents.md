# Injection precedents: how earlier work built "clean" references and injected defects

Scope: every family and subtype of `important_documents/Taxonomy_and_Injection_Protocol.pdf` (called "the taxonomy" below). Date of research: 2026-12-24.

How to read this file
- Page numbers are PDF page numbers of the version linked, unless stated otherwise.
- "Read" = full text was open and searched. "Abstract/page only" = the full text was not available to me. Nothing here comes from memory unless marked.
- Reference tiers used in the matrix (my own classification, not the authors' wording):
  - **R0** raw as-is, or only missingness handled
  - **R1** visual or domain inspection
  - **R2** documented QC or manual labels
  - **R3** redundant or reference instrument, or controlled experiment
  - **R4** simulated or synthetic signal, true by construction
- Formulas are rewritten in plain text: `x` observed baseline, `y` injected, `σ` standard deviation, `s` in [0,1] severity.

**Main sources (all "Read" unless noted)**

| Key | Source |
|---|---|
| Sharma10 | Sharma, Golubchik, Govindan, ACM TOSN 6(3), 2010, [doi](https://doi.org/10.1145/1754414.1754419). Page numbers refer to the local author manuscript `Literature Review/SharmaGG10.pdf` |
| Ni09 | Ni et al., ACM TOSN 5(3), 2009, [doi](https://doi.org/10.1145/1525856.1525863). Local PDF pages |
| deBruijn16 | de Bruijn et al., SENSORNETS 2016, pp. 185-195, [pdf](https://www.scitepress.org/Papers/2016/56379/56379.pdf) |
| Windmann26 | SensorFault-Bench, [arXiv 2605.10822v2](https://arxiv.org/pdf/2605.10822) |
| Brandt25 | From Faults to Features, NeurIPS 2025, [pdf](https://papers.neurips.cc/paper_files/paper/2025/file/e43ac0bc7daa066aa6861e2c04d5dfdc-Paper-Conference.pdf) |
| MuViS-C | Brandt et al., [arXiv 2609.18396](https://arxiv.org/pdf/2609.18396) |
| TSQAgent | Wu et al., [arXiv 2606.03629v2](https://arxiv.org/pdf/2606.03629) |
| Lai21 | Lai et al., NeurIPS D&B 2021, [pdf](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/file/ec5decca5ed3d6b8079e2e7e7bacc9f2-Paper-round1.pdf) |
| Goswami23 | Goswami et al., [arXiv 2210.01078](https://arxiv.org/pdf/2210.01078) |
| Balaban09 | Balaban et al., IEEE Sensors J. 9(12), 2009, [NASA pdf](https://ntrs.nasa.gov/api/citations/20090033812/downloads/20090033812.pdf) |
| Fang22 | Fang, Song, Mei, PVLDB 15(9), 2022, [pdf](https://vldb.org/pvldb/vol15/p1848-song.pdf) |
| Gschw12 | Gschwandtner et al., CD-ARES 2012, [author pdf](https://www.cvast.tuwien.ac.at/sites/default/files/bibcite/364/PubDat_209199.pdf) |
| Jombo24 | Jombo, Zhang, Lu, IFAC SAFEPROCESS 2024, [pdf](https://uhra.herts.ac.uk/id/eprint/14536/1/ifacconf_sensor_fdd_methods_and_challenges_final4.pdf) |
| Schultheis25 | Schultheis et al., IoT 6(4):63, 2025, [doi](https://doi.org/10.3390/iot6040063), [pdf](https://www.wi2.uni-trier.de/shared/publications/2025_IoT_SchultheisEtAl.pdf) |
| TSI-Bench | [arXiv 2406.12747](https://arxiv.org/pdf/2406.12747) |
| TSB-UAD | Paparrizos et al., PVLDB 15(8), 2022, [pdf](https://www.vldb.org/pvldb/vol15/p1697-paparrizos.pdf) |
| TSB-AD | Liu & Paparrizos, NeurIPS D&B 2024, [pdf](https://proceedings.neurips.cc/paper_files/paper/2024/file/c3f3c690b7a99fba16d0efd35cb83b2c-Paper-Datasets_and_Benchmarks_Track.pdf) |
| WuKeogh | [arXiv 2009.13807](https://arxiv.org/pdf/2009.13807) |
| Kim22 | Kim et al., AAAI 2022, [arXiv 2109.05257](https://arxiv.org/pdf/2109.05257) |
| Venema12 | COST HOME benchmark, Clim. Past 8, 89-115, [pdf](https://cp.copernicus.org/articles/8/89/2012/cp-8-89-2012.pdf) |
| Durre08 | Strategies for Evaluating QA Procedures, JAMC 47, 1785-1791, [pdf](https://ncei.noaa.gov/pub/data/ghcn/daily/papers/durre-etal2008.pdf) |
| Durre10 | GHCN-Daily QA, JAMC 49, 1615-1633, [pdf](https://ncei.noaa.gov/pub/data/ghcn/daily/papers/durre-menne-etal2010.pdf) |
| HubbardYou | Hubbard & You chapter, [IntechOpen 38926](https://www.intechopen.com/chapters/38926). Read through a page-extraction tool; quotes are as that tool returned them |
| Graybeal02 | Graybeal, Eggleston, DeGaetano, AMS Applied Climatology conference paper 2.11, [pdf](https://ams.confex.com/ams/pdfpapers/41232.pdf) |
| PRNet17 | Wang et al., Blind Drift Calibration, IEEE Sensors J. 17(13), 2017, [arXiv 1707.03682](https://arxiv.org/pdf/1707.03682) |
| WONS24 | Attarha et al., Sensing the Unknowns, WONS 2024, [pdf](https://dl.ifip.org/db/conf/wons/wons2024/1570970228.pdf) |
| Delaine20 | Delaine et al., Sensors 20(16):4577, [doi](https://doi.org/10.3390/s20164577) |
| NREL-TS | Perry, Meyers, Muller, Survey of time shift detection algorithms, poster PO-5K00-85699, 2023, [pdf](https://www.nrel.gov/docs/fy23osti/85699.pdf) (read through the Internet Archive copy) |
| NREL-Clip | Perry, Muller, Anderson, Clipping detection, CP-5K00-78954, 2021, [pdf](https://www.nrel.gov/docs/fy22osti/78954.pdf) (read through the Internet Archive copy) |
| Toye25 | Toye, Celik, Kleinberg, CHIL 2025, PMLR 287. Local PDF `Literature Review/Missingness.pdf` |
| ICU25 | Turubayev et al., [arXiv 2510.24217](https://arxiv.org/pdf/2510.24217) |
| GRIN | Cini et al., [arXiv 2108.00298](https://arxiv.org/pdf/2108.00298) |
| Khayati20 | Mind the Gap, PVLDB 13(5), 2020, [pdf](https://www.vldb.org/pvldb/vol13/p768-khayati.pdf) |
| LiuHAR | Liu et al., sampling irregularity in HAR, [arXiv 2501.15330](https://arxiv.org/pdf/2501.15330) |
| PMU20 | Zhu & Hill, [arXiv 2005.01060](https://arxiv.org/pdf/2005.01060) |
| Ju20 | Low-quality synchrophasor data, [arXiv 2011.12365](https://arxiv.org/pdf/2011.12365) |
| Odgaard09 | Wind turbine FTC benchmark, SAFEPROCESS 2009, [pdf](https://vbn.aau.dk/ws/files/56213377/safeprocess_2009_1.pdf) |
| Sundial | Gupchup et al., [arXiv 1901.09670](https://arxiv.org/pdf/1901.09670) |
| HeidariDup | Sampling from data with duplicate records, [arXiv 2008.10549](https://arxiv.org/pdf/2008.10549) |
| KhakiWater | Smart water meter cleaning, [arXiv 2002.02552](https://arxiv.org/pdf/2002.02552) |

---

## 1. Which published precedents exist for each defect subtype? (precedent matrix)

### Takeaway
Most value defects have at least two independent injection precedents. No precedent was found for four things: linear clock drift in ppm, near-duplicate timestamps, invalid times, and the global/contextual split of bursts. Several others have only one precedent, or only synthetic-signal precedents (glitch, periodic gaps, quadratic drift on verified data). Almost no precedent verified that the target defect was absent from the baseline. The clear exceptions are PRNet17, WONS24, NREL-TS and Schultheis25.

### Cited Findings

#### 1A. Point outliers and bursts

| Subtype | Precedent, data and domain | Reference tier and cleanliness check for this defect | Injection: formula, unit, duration, location | Task and metric | Limitation / what transfers |
|---|---|---|---|---|---|
| **Spike** | [Sharma10](https://doi.org/10.1145/1754414.1754419) p.13-14: lake chlorophyll (NAMOS buoy 106, 8 s) | R1. Visual inspection plus feedback from the project team "to ensure (to the extent possible)" no faults (p.14) | `y = x + f*x`, f in {1.5, 2, 5, 10}; one sample. Unit: fraction of the local value | Detected fraction, false negatives, false positives | Multiplicative form is a no-op at zero and depends on the unit origin (°C vs K). Do not reuse the formula; reuse the intensity sweep |
| | [deBruijn16](https://www.scitepress.org/Papers/2016/56379/56379.pdf) p.6 (Alg. 1), p.8: Intel Lab, SensorScope, Santander | R1. Visual selection of clean subsequences; short faults removed by hand and interpolated (p.7) | "Random" fault: `y = x(1+i)`, i in {1.5, 2.5}, density 20% inside chosen intervals, 4% of data overall | None evaluated; labelled dataset only | Same unit problem. Interpolated points are not flagged as such in the description |
| | [Windmann26](https://arxiv.org/pdf/2605.10822) Def. 6, p.29: Beijing air, Penmanshiel WT08, ETTh1, Traffic | R0. Only missingness is screened, then forward-filled (App. A.1, p.20) | `y = x + δ(s)`, δ from 0 to 7.5 training-σ, one random step, positive only | Forecast MSE ratio | Relative design; not a detection benchmark |
| | [Brandt25](https://papers.neurips.cc/paper_files/paper/2025/file/e43ac0bc7daa066aa6861e2c04d5dfdc-Paper-Conference.pdf) App. J p.25; [MuViS-C](https://arxiv.org/pdf/2609.18396) Table 1 p.5 | Real vehicle and multi-domain data; I found no screening for native spikes in the text | Bernoulli 0.05 per step, `U(-3σ, 3σ)`; MuViS-C up to p=0.3 with `U(-3,3)` z-units | RMSE degradation | Uniform draws around 0 produce many invisible "spikes"; supports the taxonomy's decision to use a floor |
| | [Graybeal02](https://ams.confex.com/ams/pdfpapers/41232.pdf) p.2: US hourly temperature | R0/R2, **plus a "Test 0" with no modification**, to measure flags on the original data | Seven realistic digitising errors: digit transposition, sign, ±100 °F, ±multiples of 10 °F, scale shift, units shift, both; random samples of 100 hours per season and station | Percent of seeded errors flagged | Best practice to copy: the unmodified control run |
| **Glitch (contextual point)** | [Lai21](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/file/ec5decca5ed3d6b8079e2e7e7bacc9f2-Paper-round1.pdf) Sec. 3.3 p.6 | R4. Sinusoids | Replaces the value: `x_t = μ(X[t-k,t+k]) ± λσ(X[t-k,t+k])`; no numerical λ, k in the main text | F1 of 9 detectors | Synthetic only |
| | Second independent precedent on real sensor data: **none found** that defines an in-range, locally wrong point. Graybeal02's digit transposition (53 to 35 °F) can produce one but does not control for it | | | | The taxonomy's pair of local and global checks is new, so it needs its own justification |
| **Burst, global** | [Ni09](https://doi.org/10.1145/1525856.1525863) Sec. 5.1.2 p.17 | Definition only, no injection | "a rate of change much greater than expected over a short period of time which may or may not return to normal"; "at least a few data samples and not one isolated data reading" | n/a | Definition source |
| | [TSQAgent](https://arxiv.org/pdf/2606.03629) Table 8 p.19 | R4. Synthetic templates (App. B.1) | V-shaped excursion, 2-4 steps, 4-5σ | Pairwise quality choice, precision/recall of dimension | Not split into global/contextual |
| | [TSQAgent](https://arxiv.org/pdf/2606.03629) temporary level shift | R4 | 5-10 steps, 1.5-2.5σ | same | Closer to a temporary bias |
| **Burst, contextual** | TSQAgent calls the V-shape "contextual", without testing whether it stays inside the global range | R4 | as above | as above | **No precedent found for the global/contextual split of bursts, or for burst injection on a real signal.** The taxonomy honestly marks the split "our choice" |

#### 1B. Bias, drift, scaling, noise

| Subtype | Precedent, data and domain | Reference tier and check | Injection | Task and metric | Limitation / transfer |
|---|---|---|---|---|---|
| **Bias** | [Balaban09](https://ntrs.nasa.gov/api/citations/20090033812/downloads/20090033812.pdf) p.7: electromechanical actuator, lab | R3-like. Controlled "nominal (no fault injected)" runs. The text searched gives no separate audit of sensor calibration | Percent of average baseline temperature (80 °F), with noise at SNR 5 on the bias | Fault classification | Percent of a °F mean is arbitrary; runs with a known state are a good model for batch data |
| | [Brandt25](https://papers.neurips.cc/paper_files/paper/2025/file/e43ac0bc7daa066aa6861e2c04d5dfdc-Paper-Conference.pdf) Sec. 5.1; [MuViS-C](https://arxiv.org/pdf/2609.18396) Table 1 | R0 as far as described | `x + 1σ`; `x + s*k`, k=3 z-units, whole window | MSE / relative RMSE | No onset inside the window |
| | [Windmann26](https://arxiv.org/pdf/2605.10822) Def. 3 p.28 (called "Drift") | R0 | `x + δ`, 0 to 0.75σ, whole window | MSE ratio | Name clash with real drift |
| | [Venema12](https://cp.copernicus.org/articles/8/89/2012/cp-8-89-2012.pdf) p.5: monthly climate networks | R4 surrogate of homogenised real series | Step breaks, Poisson, average 5 per 100 years; size `N(0, 0.8 °C)` with a seasonal cycle; also simultaneous network breaks | Blind test; centred RMSE to truth, trend error, contingency scores | Strongest design found: many small breaks, blind truth |
| | [WONS24](https://dl.ifip.org/db/conf/wons/wons2024/1570970228.pdf) Eq. 3 p.4 | **R3.** Sensors checked against a reference device | `x + β`, several β | Train on injected, test on *really* degraded sensors | See Section 4 |
| | **Not a precedent:** [deBruijn16](https://www.scitepress.org/Papers/2016/56379/56379.pdf) "bias" (Alg. 4 p.7) sets the segment to `1.5 * segment mean` with noise intensity 0, i.e. a constant value | | | | Under the taxonomy this is a flat line, not a bias |
| **Drift, linear** | [Balaban09](https://ntrs.nasa.gov/api/citations/20090033812/downloads/20090033812.pdf) p.7 | Controlled runs | Drift velocity (0.08-0.23 °F/s in Fig. 10) in random segments of up to 1000 points, noise SNR 5 on velocity | Classification | Physical-rate units |
| | [Venema12](https://cp.copernicus.org/articles/8/89/2012/cp-8-89-2012.pdf) p.5 | R4 | Local linear trend in 10% of temperature stations, 30-60 years, final size `N(0, 0.8 °C)`; in half of the cases the offset "continues at the end of the trend", in the other half the station "returns to its original value" | as above | Published precedent for having both persistent and recovering drift |
| | [Goswami23](https://arxiv.org/pdf/2210.01078) App. A.5 p.18 "Wander" | R0. States the method does not need a clean train part | `x + linspace(0, baseline, L)`, user-defined size, starts at the beginning of a cycle | Model selection | No published magnitude |
| | [PRNet17](https://arxiv.org/pdf/1707.03682) p.8 | **R3.** Four co-located sensors in each of six units, offset to a thermometer stable within ±0.1 °C, then "can be considered drift-free" | Random-walk drift, Gaussian increments; 3σ level set to 60% of the sensor range for training augmentation | Recovery rate of drifted sensors, calibration RMSE | Best precedent for *verifying* no native drift |
| | [Delaine20](https://doi.org/10.3390/s20164577) Sec. 4 | R4 | Gain drift: random, up to 5% per 7 days, starts after 12 weeks | MAE, RMSE, slope/intercept error model | "Weekly" piecewise increase |
| **Drift, quadratic** | [MuViS-C](https://arxiv.org/pdf/2609.18396) Table 1 | R0 as described | `x + s*k*(t/(T-1))^2`, k=3 | Relative RMSE | Whole window |
| | [Windmann26](https://arxiv.org/pdf/2605.10822) Table 8 p.25 "NonlinearDrift"; Brandt25 App. J (max 2σ at last step); [deBruijn16](https://www.scitepress.org/Papers/2016/56379/56379.pdf) Eq. 3 general polynomial | R0 / R0 / R1 | linear + quadratic terms 0.5+0.5 | Training augmentation only for Windmann | The first three share an author (J. U. Brandt), so they are **not independent** of each other; deBruijn16 is |
| **Scaling / gain** | [Balaban09](https://ntrs.nasa.gov/api/citations/20090033812/downloads/20090033812.pdf) p.7 (accelerometer, 40% example) | Controlled runs | `a*x`, noise SNR 5 | Classification | Raw gain |
| | [Windmann26](https://arxiv.org/pdf/2605.10822) Def. 4 p.28 | R0 | `a*x` on z-scored data, a from 1 to 0.25 | MSE ratio | Because data are z-scored, this is scaling around the training mean |
| | [MuViS-C](https://arxiv.org/pdf/2609.18396), Brandt25 (factor 2), Goswami23 "Scale", TSQAgent (per-cycle log-normal) | R0/R4 | up to x3 | | TSQAgent also separates baseline and oscillation before scaling (p.19), a precedent for mean-preserving scaling |
| | [Venema12](https://cp.copernicus.org/articles/8/89/2012/cp-8-89-2012.pdf) p.5 | R4 | Multiplicative monthly factors for rain, 15% sd | | Correct choice for non-negative variables |
| **Noise** | [Sharma10](https://doi.org/10.1145/1754414.1754419) p.16 | R1 | `x + N(0,σ²)` on successive samples; low/medium/high "correspond to 0.5x, 1.5x, and 3x increase in standard deviation"; 100-3000 samples | as for spike | Longest and best documented |
| | [deBruijn16](https://www.scitepress.org/Papers/2016/56379/56379.pdf) p.6 "malfunction" | R1 | `x + 1.5*N(0, v²)`, where Alg. 2 sets **v = variance of S** and draws `N(0, v²)` | | As printed, the unit is wrong (variance used as standard deviation); check the Java code before reusing |
| | [Windmann26](https://arxiv.org/pdf/2605.10822) Def. 5; Goswami23; TSB-UAD Sec. 4.3; TSQAgent (multiplier 1.2-5.0) | R0/R4 | additive Gaussian up to 1σ (Windmann) | | Global σ, not residual σ |

#### 1C. Flat line

| Subtype | Precedent | Reference tier and check | Injection | Limitation / transfer |
|---|---|---|---|---|
| **Stuck** | [Windmann26](https://arxiv.org/pdf/2605.10822) Def. 9 p.30 | R0. Native gaps up to 13 h 20 min in the WT08 target were forward-filled first (p.20), which creates native flat segments | Hold last value, 0 to 100% of the window | Shows the exact danger to avoid: imputation makes unlabelled stuck segments |
| | [TSB-UAD](https://www.vldb.org/pvldb/vol15/p1697-paparrizos.pdf) p.7 ("insert a plateau region") | Labelled public datasets | plateau | Little parameter detail |
| | [TSQAgent](https://arxiv.org/pdf/2606.03629) Table 8 | R4 | flat spots, 5-15% of length | |
| | [PMU20](https://arxiv.org/pdf/2005.01060) p.6 | R4 (Nordic test system) for injection; separate tests on real grid data | "repeated values" imposed at random | Domain precedent for power signals |
| | [Odgaard09](https://vbn.aau.dk/ws/files/56213377/safeprocess_2009_1.pdf) Sec. 3.1 p.3 | R4 | "fixed value" on pitch/rotor sensors for 100 s | Numerical values were not legible in my text extraction |
| **Hard-over** | [WONS24](https://dl.ifip.org/db/conf/wons/wons2024/1570970228.pdf) Table I | Definition and formula `y = constant`, "such as zero/null or at a specific level" | constant | A formula does exist, under the name "stuck" |
| | [MuViS-C](https://arxiv.org/pdf/2609.18396) "hard fault" | R0 | `y = s*k`, up to 3 z-units | Not guaranteed out of range |
| | [Balaban09](https://ntrs.nasa.gov/api/citations/20090033812/downloads/20090033812.pdf) p.7 "Loss of Signal" | Controlled runs | all samples after the failure point replaced by zeros | Fail-low case; persistent to the end |
| | deBruijn16 "bias" | R1 | constant at 1.5x segment mean | De facto the same operator on Intel/SensorScope |
| | Definition: [Jombo24](https://uhra.herts.ac.uk/id/eprint/14536/1/ifacconf_sensor_fdd_methods_and_challenges_final4.pdf) Sec. 2.9 | | | **No precedent found that checks physical impossibility of the held value** |
| **Saturation / clipping** | [NREL-Clip](https://www.nrel.gov/docs/fy22osti/78954.pdf) p.5: AC power streams | **R2.** Subset of manually labelled data | Threshold drawn **above the 70th percentile**; all values >= threshold set to it; up to 5 thresholds per series, random location | F-score. Direct domain precedent for PV power, and for the 70th-percentile cap |
| | [Brandt25](https://papers.neurips.cc/paper_files/paper/2025/file/e43ac0bc7daa066aa6861e2c04d5dfdc-Paper-Conference.pdf) App. J p.25 | R0 | clamp to [μ-σ, μ+σ]; soft variant with factor 0.6 | |
| | [MuViS-C](https://arxiv.org/pdf/2609.18396) Table 1 | R0 | clamp at ±(1-s)k; soft factor default 0.4 | Fully flat at s=1 |
| | TSQAgent | R4 | cap at 40-80% of peak | |

#### 1D. Missing values: mechanisms and patterns

| Subtype | Precedent | Reference | Injection | Limitation / transfer |
|---|---|---|---|---|
| **MCAR** | Toye25 Sec. 3.2 (local PDF) | Real glucose and heart-rate data with native gaps | Bernoulli deletion, 5-30% | |
| | [LiuHAR](https://arxiv.org/pdf/2501.15330) p.2; [ICU25](https://arxiv.org/pdf/2510.24217) p.4; [GRIN](https://arxiv.org/pdf/2108.00298) p.7 (25% points) | R0 | random deletion | Scored only where the truth was observed |
| **MAR** | Toye25 Sec. 3.2 | R0 | Meals, exercise or step count trigger a gap; **duration sampled from the dataset's own observed gap lengths** | Best realistic design found; copy the duration rule |
| | [ICU25](https://arxiv.org/pdf/2510.24217) p.4 | R0 | logistic model on fully observed variables, rescaled to the target rate | Supports the taxonomy's logistic form better than PyGrinder/TSI-Bench does |
| **MNAR** | Toye25 Sec. 3.2 ("NMAR") | R0 | target value < 70 or > 150 mg/dL; heart rate < 60 or > 100 bpm; sampled durations | Precedent for a hard value threshold |
| | [ICU25](https://arxiv.org/pdf/2510.24217) p.4 | R0 | logistic masking whose inputs are then masked | |
| **Isolated** | TSQAgent (2-8%); GRIN; LiuHAR | R4/R0 | random scatter | No precedent for the "no two adjacent" rule |
| **Block** | [GRIN](https://arxiv.org/pdf/2108.00298) p.7 | R0 | 5% points plus failure probability 0.15%, length 1-4 h (traffic) or 2 h-2 days (energy) | |
| | [Khayati20](https://www.vldb.org/pvldb/vol13/p768-khayati.pdf) p.8; TSI-Bench p.6 | R0 | disjoint / overlapping blocks | |
| **Periodic** | TSQAgent Table 8, 2-8% | R4 | approximately periodic gaps | **One precedent only, on synthetic series** |
| **Terminal** | [Venema12](https://cp.copernicus.org/articles/8/89/2012/cp-8-89-2012.pdf) p.5 | R4 | removes the *earliest* data (1900-1925) | Start, not end |
| | Balaban09 "Loss of Signal" | Controlled runs | zeros from failure to the end | Coded as zero, not NaN. **No exact precedent for a NaN tail** |
| **Whole channel** | [Schultheis25](https://doi.org/10.3390/iot6040063) Sec. 5.1 p.20 "missing sensors" | Lab factory; "verified to be error-free" | domain expert script | Method not detailed |
| | Brandt25 Sec. 5.1 | R0 | whole channel replaced by its mean | Coded as constant |
| **Multi-channel** | [Khayati20](https://www.vldb.org/pvldb/vol13/p768-khayati.pdf) "Blackout" p.8 | R0 | all series missing together | |
| | [Windmann26](https://arxiv.org/pdf/2605.10822) Def. 10 p.30; ICU25 "Blackout"; Venema12 wartime gap (50% chance in 1945, p.6) | R0/R0/R4 | synchronous gap up to 50%, forward-filled | Forward fill hides the defect as a flat line |

#### 1E. Timestamp defects

| Subtype | Precedent | Reference and check | Injection | Limitation / transfer |
|---|---|---|---|---|
| **Fixed shift** | [NREL-TS](https://www.nrel.gov/docs/fy23osti/85699.pdf): PV power and irradiance | **R2.** 19 streams in 8 systems "free of time shifts, were identified" in PVDAQ; the check itself is not described | Random shifts of 15 to 120 min; wrong time-zone label; 1, 15, 30, 60 min sampling | MAE in minutes, **including a "no issues" baseline row**. Directly transferable to Eye2Sky and Utrecht |
| | Schultheis25 Sec. 4.3.3 | "verified to be error-free" | "starting point of logging is shifted"; no formula | Detection failed: precision, recall and F1 all 0.00 for time shift |
| **Jitter** | [Fang22](https://vldb.org/pvldb/vol15/p1848-song.pdf) Sec. 6.1.1 p.9: energy, PM, air quality | R0, chosen because timestamps are regular | Gaussian random delays; mean and variance not given in the section | RMSE on timestamps |
| | [LiuHAR](https://arxiv.org/pdf/2501.15330) Eq. 2-4 p.2 | R0; timestamps generated when absent | `t_i + U(-δ, δ)`, tested up to rate 0.9, then **values re-interpolated at the new times** | Different operator: value changes, timestamps are true. Taxonomy keeps values and changes times |
| **Progressive: clock drift** | **No injection precedent found.** Real-world evidence: [Sundial](https://arxiv.org/pdf/1901.09670) p.4: 100 ppm error gives 52 min over a year | | | Use Sundial for magnitude and for a light-based check |
| **Progressive: rate change** | [Windmann26](https://arxiv.org/pdf/2605.10822) Def. 8 p.29 | R0 | stretch factor 1-5, compress 1-0.1, over half the window, linear interpolation | Snaps back after the segment |
| | [Goswami23](https://arxiv.org/pdf/2210.01078) p.18 "Speedup" | R0 | frequency x2 or x1/2 | |
| **Duplicates, exact** | [Fang22](https://vldb.org/pvldb/vol15/p1848-song.pdf) p.9, p.11 | R0 | 1% repeated, varied 1-10% | |
| | [HeidariDup](https://arxiv.org/pdf/2008.10549) p.8, p.19 | R0; **Intel Lab data** | "duplicated records are added manually" | The quantity for the Intel data is not stated clearly |
| **Duplicates, near** | **No injection precedent found.** | | | Real cases exist: duplicate times with unequal readings, [KhakiWater](https://arxiv.org/pdf/2002.02552) p.6 |
| **Daylight saving** | [NREL-TS](https://www.nrel.gov/docs/fy23osti/85699.pdf) | R2 | "Erroneous DST (full series or partial series)" | One precedent; real duplicates from DST also seen in KhakiWater p.6 |
| **Invalid time** | **No injection precedent found.** Definition in Gschw12 | | | |

### Inferences
- **Independence is weaker than citation counts suggest.** J. U. Brandt is an author of Brandt25, MuViS-C and Windmann26, and Windmann is an author of MuViS-C. The three should be counted as one research line.
- **Unit conventions split in two groups.** Machine-learning benchmarks use z-units. Instrument and climate work uses physical units or rates. For quantification tasks, storing both is safer.
- Verified-reference precedents exist for drift (PRNet17), degradation (WONS24), and time shift (NREL-TS), but not for spikes, glitches, bursts, noise or stuck values.

### Gaps
- Odgaard09 fault magnitudes were not legible in my text extraction.
- MDPI "automotive HIL" study (Sensors 22(11):4066) names hard-over, gain, stuck-at and delay among eight injected classes in a search snippet. The PDF I obtained was damaged, so the formula is unverified.
- Jan et al. 2017 (IEEE Access) simulates hard-over, drift, erratic, spike and stuck faults in normal data according to search snippets. Full text not accessible, so it is not counted in the matrix.
- "No precedent found" means not found in this search. It does not prove absence.

---

## 2. How was the reference obtained, and did anyone verify cleanliness?

### Takeaway
Six strategies recur. The most common one is to accept or lightly inspect the data. Authors who care about calibration defects say plainly that public deployments cannot be certified, and they build their own redundant or simulated reference instead.

### Cited Findings

**Strategy A. Accept as-is and measure relative change**
- Windmann26 compares "clean and corrupted histories against the same target", which "attributes the change in forecasting error to the injected input fault" — [Sec. 4, p.5](https://arxiv.org/pdf/2605.10822)
- The curation it describes screens gaps only. Before forward fill, target gaps reached 24 h (Tiantan PM2.5) and 13 h 20 min (WT08 power); 0.22% of WT08 test target values were missing in the source — [App. A.1, p.20](https://arxiv.org/pdf/2605.10822)
- It also warns that transfer to real faults "requires separate validation against recorded fault episodes" — [Sec. 7, p.10](https://arxiv.org/pdf/2605.10822)

**Strategy B. Visual or domain inspection**
- Sharma10: "Ideally, before injecting faults, we should ensure that the dataset does not have any faulty samples." They relied on visual inspection and project feedback — [p.13-14](https://doi.org/10.1145/1754414.1754419)
- For its time-series model, Sharma10 injected into SensorScope station 3 temperature. The section I read describes no cleaning step for that series — [p.14](https://doi.org/10.1145/1754414.1754419)
- deBruijn16 surveyed eight studies: most "do not actually clean the dataset of faults, or they do not formally describe any cleaning method"; three of eight used visual inspection — [Sec. 3.1.1, p.4](https://www.scitepress.org/Papers/2016/56379/56379.pdf)
- deBruijn16 chose Intel Lab's first week because it was "free of long-duration faults for all nodes". For SensorScope they took each node up to its first long fault. Short faults were removed by interpolation — [Sec. 4.1, p.7](https://www.scitepress.org/Papers/2016/56379/56379.pdf)
- They admit the result is "still not entirely guaranteed to be free of all faulty readings" — [Sec. 5, p.10](https://www.scitepress.org/Papers/2016/56379/56379.pdf)
- They also state low-intensity faults in high-variance signals such as light "are much harder to spot" — [p.5](https://www.scitepress.org/Papers/2016/56379/56379.pdf)

**Strategy C. QC-screened archive, with an honest definition of "clean"**
- HubbardYou seeded about 2% of observations with `E = σ_x * r`, r uniform with range ±3.5. "Clean" "does not necessarily infer that the data are true values" but "that the largest outliers have been removed" — [IntechOpen](https://www.intechopen.com/chapters/38926)
- Graybeal02 ran a "Test 0" with no modification, then inspected flags on original data — [p.2](https://ams.confex.com/ams/pdfpapers/41232.pdf)

**Strategy D. Redundant or reference instruments**
- PRNet17 rejects public deployments: "we do not know whether those sensors are drifted and how accurate the measurements are." It built a testbed with four co-located sensors per position — [p.8](https://arxiv.org/pdf/1707.03682)
- Its check: each cheap sensor's offset to the thermometer (between -0.8 and 0.5 °C) varied by no more than ±0.1 °C over 1 March to 24 April 2016 — [p.8](https://arxiv.org/pdf/1707.03682)
- WONS24 compared sensors with a reference device, then degraded some with heat, and labelled data by datasheet accuracy (±2 °C, ±5% RH, ±50 ppm CO2) — [Sec. IV-A, p.5](https://dl.ifip.org/db/conf/wons/wons2024/1570970228.pdf)

**Strategy E. Controlled runs with a known state**
- Balaban09 injects into recordings from "nominal (no fault injected)" scenarios — [Sec. VI, p.7](https://ntrs.nasa.gov/api/citations/20090033812/downloads/20090033812.pdf)
- Schultheis25 says its lab factory data "has been verified to be error-free", without describing how — [Sec. 5.1, p.20](https://www.wi2.uni-trier.de/shared/publications/2025_IoT_SchultheisEtAl.pdf)

**Strategy F. Simulated or surrogate truth**
- Venema12 generates surrogates that reproduce the distribution and spectra of homogenised real networks — [Sec. 2, p.3-4](https://cp.copernicus.org/articles/8/89/2012/cp-8-89-2012.pdf)
- Even then, native defects leaked in: "some of the input data was not homogenized well enough", the surrogate reproduced it, and only the best 15 networks were kept — [p.4](https://cp.copernicus.org/articles/8/89/2012/cp-8-89-2012.pdf)
- Delaine20: "in experimental operating conditions, true values are not known perfectly"; but simulated models are "more or less realistic, questioning the relevance of the results" — [p.3-4](https://doi.org/10.3390/s20164577)
- The Met Office daily benchmark follows the same clean-world and error-world design — [Hadley Centre](https://www.metoffice.gov.uk/hadobs/benchmarks/)

**Facts about our own candidate datasets that appeared in these papers**
- Intel Lab: faulty temperature samples were "well correlated with the last few days of the deployment", when batteries failed. Average yield was 50% — [Sharma10 Sec. 5.2, p.23-24](https://doi.org/10.1145/1754414.1754419)
- Intel Lab: "A total of 6" SHORT faults in the whole deployment — [Sharma10 p.25](https://doi.org/10.1145/1754414.1754419)
- **Sharma10's SensorScope is not Grand St Bernard.** Its reference is the Lausanne LUCE deployment, 64 stations — [Sec. 5.1 and reference list](https://doi.org/10.1145/1754414.1754419). Its fault rates must not be quoted for Grand St Bernard.

### Inferences
- The early-week choice for Intel Lab is supported by two independent papers (deBruijn16's inspection, Sharma10's battery evidence). That supports absence of *long, large* faults. It says nothing about calibration bias or gain.
- deBruijn16's interpolated repairs mean the published "clean" files are not all original observations. Matching to the raw files, as the project already does, is necessary.
- deBruijn16's fault labels should not be mapped by name onto our taxonomy. "Bias" is a constant segment, "drift" is a constant offset plus noise (Alg. 3, offset = first value x intensity), "malfunction" is noise.
- PRNet17 also assumes that, because sensors are calibrated before deployment, data "collected within a short period after deployment can be regarded as drift-free" — [p.4](https://arxiv.org/pdf/1707.03682). That argues for early windows, but it is an assumption, not a check.

### Gaps
- How NREL-TS confirmed its 19 streams were free of shifts is not explained in the poster.
- I did not read the MuViS dataset paper that MuViS-C cites for its cleaning pipeline.

---

## 3. How do these works separate genuine anomalies from data defects?

### Takeaway
Nobody separates them from the shape of the signal alone. Every credible method uses outside evidence: a parallel channel, neighbours, weather reports, or a documented event.

### Cited Findings
- Ni09: "Without such a model for events it is impossible to determine whether anomalous behavior is a fault or an event without human intervention" — [p.5](https://doi.org/10.1145/1525856.1525863)
- deBruijn16 does not separate them; it leaves users to treat labels "as faults, or as anomalies" — [p.4](https://www.scitepress.org/Papers/2016/56379/56379.pdf)
- Graybeal02 checked flagged temperature spikes against thunderstorm, precipitation, 45° wind shift or a 5 mph wind jump. "The large majority" of sampled flags on original data co-occurred with such weather — [p.3-4](https://ams.confex.com/ams/pdfpapers/41232.pdf)
- PMU20 uses neighbouring buses: a true event appears at several locations, bad data does not. It notes the call "may be difficult even for experienced practitioners" — [p.4](https://arxiv.org/pdf/2005.01060)
- Ju20 tests under recorded normal *and* event conditions, so real events act as negatives — [case studies](https://arxiv.org/pdf/2011.12365)
- WuKeogh confirms a subtle pulse anomaly with a parallel ECG channel (the ECG "offers out-of-band evidence that this is a true anomaly") — [Sec. 3.1, p.7](https://arxiv.org/pdf/2009.13807)
- Durre10 validated flags against scanned observer forms and required a false-positive rate of at most 20% per check, to avoid flagging true extremes — [p.3](https://ncei.noaa.gov/pub/data/ghcn/daily/papers/durre-menne-etal2010.pdf)

### Inferences
- Our negatives should be *confirmed events*, each with a stored evidence source (another channel, neighbour station, run log). Plausible events without evidence should be a separate class.
- The evidence used to confirm an event should be available in the model's context only when it would be available in real use. Otherwise the test is unsolvable or leaks the answer.
- Neighbour checks fail for shared causes. Sharma10 notes Intel faults were correlated because all batteries died together (Sec. 5.2), which breaks the independence that spatial checks need.

### Gaps
- I found no benchmark that scores detectors on matched pairs of same-shape real events and injected defects. This looks like a real contribution opportunity.

---

## 4. What do published critiques say about semi-synthetic benchmarks and "relative" ground truth?

### Takeaway
Injected labels are exact for *what was changed*, not for *what is wrong*. Published critiques focus on unlabelled native anomalies, unrealistic injections, and weak transfer to real faults. I found no paper that formally names or proves a "relative ground truth" concept, although several rely on it.

### Cited Findings
- Durre08: seeding gives detection power versus magnitude. But with little knowledge of true errors, "the correspondence between the miss rate for seeded errors and the miss rate for true errors is unknown" — [p.2](https://ncei.noaa.gov/pub/data/ghcn/daily/papers/durre-etal2008.pdf)
- Durre08: flagged values mix "seeded errors, valid values, and true errors", so "error seeding is not well suited to determining a check's false-positive rate" — [p.2](https://ncei.noaa.gov/pub/data/ghcn/daily/papers/durre-etal2008.pdf). **This is the most important sentence for our precision metric.**
- WuKeogh: all the benchmark datasets examined "appear to have mislabeled data, both false positives and false negatives" — [Sec. 2.4, p.4](https://arxiv.org/pdf/2009.13807)
- WuKeogh's own synthetic route starts from "a dataset that is free of anomalies" and inserts one plausible anomaly, e.g. a real left-foot cycle into a right-foot series. How freedom from anomalies was checked is not stated in that section — [Sec. 3.2, p.7](https://arxiv.org/pdf/2009.13807)
- TSB-AD criticises that approach. A single-anomaly design "disregards other problematic, potentially anomalous regions, leading again to different types of mislabeling problems" — [p.2](https://proceedings.neurips.cc/paper_files/paper/2024/file/c3f3c690b7a99fba16d0efd35cb83b2c-Paper-Datasets_and_Benchmarks_Track.pdf)
- TSB-AD's remedy: four human annotators, plus detector agreement, to check label quality — [Sec. 4.1, p.5-6](https://proceedings.neurips.cc/paper_files/paper/2024/file/c3f3c690b7a99fba16d0efd35cb83b2c-Paper-Datasets_and_Benchmarks_Track.pdf)
- Kim22 is mainly about the point-adjustment metric, which lets random scores reach high F1. Its label argument is narrower: test labels are incomplete, and some windows labelled anomalous look normal — [Sec. 4.2, p.4](https://arxiv.org/pdf/2109.05257). It does **not** study native anomalies in injected benchmarks.
- WONS24 tested the realism question directly: train on injected faults, test on really faulty sensors. The authors conclude that combining noise, bias and scaling "leads to an improved classification process" for humidity — [p.6](https://dl.ifip.org/db/conf/wons/wons2024/1570970228.pdf)
- Its own tables are more mixed. Accuracy on a degraded humidity sensor (SVM / CNN, %): gain alone 79.3 / 83.5; bias alone 70.5 / 42.3; noise alone 61.3 / 61.3; drift alone 61.3 / 61.2; gain+noise 79.1 / 86.4; all three 84.4 / 75.3; trained on real faults 85.3 / 62.3 — [Table II, p.7](https://dl.ifip.org/db/conf/wons/wons2024/1570970228.pdf)
- For a degraded *temperature* sensor all results were weak (at most 67%). The authors single out bias+gain as most accurate — [p.6; Table IV, p.7](https://dl.ifip.org/db/conf/wons/wons2024/1570970228.pdf)
- They report only "the optimal classification results" after tuning fault magnitudes — [p.6](https://dl.ifip.org/db/conf/wons/wons2024/1570970228.pdf)
- TSQAgent states its injected defects "may not fully reflect the complexity of real-world data quality issues" — [App. H](https://arxiv.org/pdf/2606.03629)
- Goswami23: "Natural anomalies do not occur randomly", so it injects at the start of a cycle — [App. A.5, p.17](https://arxiv.org/pdf/2210.01078)

### Inferences
- **Recall on injected defects is defensible with a relative reference. Precision is not**, unless false alarms on the untouched baseline are reported separately. A flag outside the injected mask may be a true native defect.
- Practical fix, from Graybeal02's Test 0 and NREL-TS's "no issues" row: always run the model on the **uninjected** window too. Report the paired difference.
- The relative label breaks when a native defect of the *same family* overlaps the injection. Examples: injecting stuck over a forward-filled gap, or missing values next to native gaps.
- Which defects tolerate an unknown native error? My derivation, not a published result. Let the observed baseline be `x = g*x0 + b`, with `x0` the truth and `g`, `b` constant:
  - Injected bias with onset inside the window: `y = x + δ`. The step δ is exact whatever g and b are. Only the unit of δ inherits g.
  - Mean-preserving scaling: `μ + a(x - μ)`. b cancels, and the total gain is `a*g`. The relative gain a is exact.
  - Raw gain `a*x`: b is scaled too, so bias and gain mix. This is another reason to keep the taxonomy's segment-mean form.
  - Injected drift: safe only if the native drift over the window is much smaller than the mildest injected size (0.25 S).
  - "M" variants that cover the whole channel from the first point: not safe. They need a verified absolute reference.

### Gaps
- No published study was found that measures how much native anomalies distort scores in an injected sensor benchmark.

---

## 5. How can residual native defects be bounded, defect by defect?

### Takeaway
No single method covers all families. Timestamps, missing values and long flat runs can be checked almost deterministically. Constant bias and gain cannot be bounded without an outside reference. Each method answers only one question.

### Cited Findings
- **Triple collocation** estimates the RMSE of three collocated systems, and its extension adds a correlation with the unknown truth — [McColl et al. 2014, abstract](https://doi.org/10.1002/2014GL061322)
- It assumes the sources measure the same quantity, "which can be unrealistic in regions with strong gradients" — [Ocean Science 15, 249, 2019](https://os.copernicus.org/articles/15/249/2019/os-15-249-2019.pdf)
- **Redundancy:** ±0.1 °C offset stability against co-located sensors was accepted as drift-free — [PRNet17 p.8](https://arxiv.org/pdf/1707.03682)
- **Model or neighbour reference only gives relative faults:** without ground truth, "calibration faults can only be determined relative to an expected model" — [Ni09 p.22](https://doi.org/10.1145/1525856.1525863); detecting calibration faults without truth "remains an open problem" — [Sharma10 p.6](https://doi.org/10.1145/1754414.1754419)
- **Known zero input:** pyranometer night readings expose zero offset, but the offset is not constant. Precipitation triggers night-time zero offsets — [AMT 10, 1169, 2017](https://amt.copernicus.org/articles/10/1169/2017/amt-10-1169-2017.pdf)
- **Solar geometry as a clock:** measured solar noon against modelled solar noon reveals time shifts — [NREL-TS](https://www.nrel.gov/docs/fy23osti/85699.pdf). Sundial used light readings on motes to rebuild timestamps — [Sundial](https://arxiv.org/pdf/1901.09670)
- **Manual audit of samples:** Durre10 drew random flagged and unflagged values and judged validity. Overall false-positive rate was about 1-2% — [p.15](https://ncei.noaa.gov/pub/data/ghcn/daily/papers/durre-menne-etal2010.pdf)

### Inferences
The table is my synthesis. It proposes checks; none has been run here.

| Family | Main native confusion | Check that bounds it | What stays unknown |
|---|---|---|---|
| Spike, glitch | Isolated native spikes, real transients | Run the same Tukey fences on the uninjected window; count and mask. Second channel for real events | In-range native glitches |
| Burst | Clouds, load switching, light switches | Rate-of-change percentile per regime; confirmed event list | Cause of unexplained bursts |
| Bias | Constant calibration error | Known zero (night irradiance), co-located reference, on-site calibration record | Bias away from zero; gain |
| Drift | Slow calibration drift, seasonal or physical trend | Pairwise differences to neighbours over time; before/after calibration; keep native slope x window much below 0.25 S | Common-mode drift |
| Scaling | Unknown gain | Reference at two or more levels; closure relation (e.g. GHI from DNI and DHI) | Cannot be settled from zero input |
| Noise | Regime-dependent variance | Residual-variance map; difference of co-located sensors | |
| Stuck | Constant physics, resolution, forward fill | Native run-length distribution at the sensor's resolution; exclude imputed cells; require movement under the hold | |
| Hard-over | Native fill codes such as -999, 0 | Physical range and code list | |
| Saturation | Native clipping (inverter limit, RH at 100%) | Pile-up of values at one maximum; device rating | Soft clipping |
| Missing | Native gaps | Exact grid check | Mechanism of native gaps (MCAR/MAR/MNAR) |
| Timestamp | Logger drift, DST, resampling | Interval histogram; solar-noon check; DST dates; cross-correlation with a neighbour | Constant small shift on non-solar channels |

- A zero-input check supports offset only. It never supports gain.
- Triple collocation gives random-error size, assuming linear calibration and stationary errors. It is a poor tool for certifying absence of drift, because drift breaks stationarity.

### Gaps
- I could not open the full text of McColl et al. 2014, so the assumptions are cited from a secondary paper and a search summary. Verify before quoting.
- The closure relation GHI = DNI cos(θ) + DHI is standard, but I did not collect a citation here.

---

## 6. Does the taxonomy cite its sources correctly?

### Takeaway
Most attributions check out, including the exact definitions, tables and numbers from Windmann26, MuViS-C and TSQAgent. Three need correction and six need softer or fuller wording.

### Cited Findings

**Needs correction**
1. **Stuck cited to Sharma's CONSTANT fault (Table 1, Sec. 4.8).** The taxonomy defines stuck as frozen at a *plausible* level. Sharma10 says the constant "is either very high or very low compared to the 'normal' sensor readings" — [Sharma10 p.5](https://doi.org/10.1145/1754414.1754419). That matches the taxonomy's hard-over. Better source for stuck: Ni09, where the stuck value "may be within or outside the range of expected values" — [Ni09 Sec. 5.1.3](https://doi.org/10.1145/1525856.1525863).
2. **"Gschwandtner et al., Section 4.1" for duplicates and daylight saving.** The paper's Section 4 is "Further Work" and has no 4.1. The problem table is in Section 3.2. Duplicates are supported. Daylight saving appears only as "no proper dealing with summer time-change", listed under *incorrect derived values* (computed durations) — [p.11](https://www.cvast.tuwien.ac.at/sites/default/files/bibcite/364/PubDat_209199.pdf). It does not describe skipped or repeated timestamps. Better sources: NREL-TS (injected DST) and KhakiWater p.6 (real DST duplicates).
3. **Noise "up to 3, the high level of [12]".** Sharma10 writes "0.5x, 1.5x, and 3x *increase* in standard deviation" — [p.16](https://doi.org/10.1145/1754414.1754419). As increases, the total ratios are 1.5, 2.5 and **4**. If the numbers are instead the added noise in units of σ, as Windmann26 Table 7 reads them, the totals are about 1.12, 1.80 and 3.16. Neither reading gives q = 3. Say "of the order of Sharma's high level", or extend q to 4.

**Needs softer or fuller wording**
4. **Soft-clipping factor 0.6 from "Brandt et al., Section 3.1".** Section 3.1 only allows a factor between 0 and 1. The value 0.6 is in Appendix J — [p.25](https://papers.neurips.cc/paper_files/paper/2025/file/e43ac0bc7daa066aa6861e2c04d5dfdc-Paper-Conference.pdf). MuViS-C uses 0.4 — [Table 1](https://arxiv.org/pdf/2609.18396).
5. **"This split follows Windmann" (Sec. 2.1).** Windmann26 has *three* classes: Value, Timing, Availability. It places StuckSensor under **Availability**, while the taxonomy places stuck under Value defects — [App. B.2, p.23](https://arxiv.org/pdf/2605.10822). State both differences.
6. **PyGrinder functions "used by TSI-Bench".** The taxonomy does say it takes only function names and parameters. But TSI-Bench says it deviates "from the traditional categories of missing mechanisms introduced by (Rubin, 1976)" and tests point, subsequence and block missing instead — [p.6](https://arxiv.org/pdf/2406.12747). It is no precedent for MAR or MNAR. Cite ICU25 and Toye25. The function names do exist in the [PyGrinder README](https://raw.githubusercontent.com/WenjieDu/PyGrinder/main/README.md).
7. **Fang "1% by default, varied up to 10%, Section 6.1.1".** Correct for missing and repeated points, but the 1-10% range is in Section 6.6.2. The size of the Gaussian delays is not given in 6.1.1 — [p.9, p.11](https://vldb.org/pvldb/vol15/p1848-song.pdf).
8. **"No paper we reviewed gives an injection formula" for hard-over.** Constant-value formulas exist: WONS24 Table I, MuViS-C "hard fault", Balaban09 "Loss of Signal". Claim novelty only for the plausibility check and the two-axis severity.
9. **"Real low-cost clocks (20 to 50 ppm)" has no citation.** Sundial supports the effect of 100 ppm (52 min per year, p.4), not the 20-50 range.

**Also worth disclosing**
- TSQAgent's sizes (V-shape 4-5σ, flat spots 5-15%, gaps 2-8%) come from *synthetic templates*, not real sensors — [App. B.1](https://arxiv.org/pdf/2606.03629). Its burst-type gaps are 2-5%, not 2-8%.
- The 70th-percentile lowest cap is labelled "our choice", but NREL-Clip already used thresholds above the 70th percentile on real PV power — [p.5](https://www.nrel.gov/docs/fy22osti/78954.pdf). Cite it as support.
- The taxonomy's default mix puts "two or three defects" in 40% of windows (Sec. 3.5). The project README restricts Phase 1 to one defect at a time. These conflict.

**Checked and correct**
- Windmann26 Definitions 1, 3, 4, 6, 8, 9, 10 and their endpoints.
- MuViS-C k = 3 and its bias, drift, scaling, outlier, clipping and hard-fault forms.
- Balaban09 bias, drift and scaling equations (p.2).
- Goswami23 wander. Lai21 contextual formula, and no λ or k values in the main text.
- Ni09 spike definition. Jombo24 Sections 2.7 and 2.9.
- Schultheis25 time-shift wording and absence of a formula.

### Inferences
- None of these errors changes an injection formula. Items 1-3 could be challenged by an examiner and are quick to fix.

### Gaps
- Rubin 1976 was not opened. The use made of it is standard.

---

## 7. What should Phase 1 take from this?

### Takeaway
Use a relative reference with declared limits, add an uninjected control run, and reserve absolute claims for channels with outside evidence.

### Cited Findings
- Paired design on one observed baseline — [Windmann26 p.5](https://arxiv.org/pdf/2605.10822)
- Unmodified control — [Graybeal02 p.2](https://ams.confex.com/ams/pdfpapers/41232.pdf), [NREL-TS](https://www.nrel.gov/docs/fy23osti/85699.pdf)
- Gap lengths drawn from the dataset's own native gaps — Toye25 Sec. 3.2 (local PDF)
- Blind truth and many small defects — [Venema12 p.3-5](https://cp.copernicus.org/articles/8/89/2012/cp-8-89-2012.pdf)
- PV-specific injections for time shift, DST and clipping — [NREL-TS](https://www.nrel.gov/docs/fy23osti/85699.pdf), [NREL-Clip](https://www.nrel.gov/docs/fy22osti/78954.pdf)

### Inferences
Recommended practice (my judgement):
1. **Name the claim.** "Injected change relative to the observed baseline" for the main set. "Verified against reference" only where evidence exists.
2. **Run every window twice**, uninjected and injected. Report recall on injected defects, plus false alarms on the uninjected twin.
3. **Screen only for the target family**, using the table in Section 5. Mask native instances instead of repairing them.
4. **Never inject into, or next to, imputed cells** for stuck, missing, noise and burst.
5. **Prefer onsets inside the window** for bias, drift and scaling. Treat whole-channel "M" variants as unverified unless a reference exists.
6. **Do not use Sharma's or deBruijn16's multiplicative spike** on °C or on night-time zero power.
7. **Tag each subtype with precedent strength.** Suggested: strong for spike, bias, linear drift, scaling, noise, stuck, saturation, MCAR, block; moderate for quadratic drift, hard-over, MAR, MNAR, fixed shift, jitter, rate change, exact duplicates, multi-channel; weak for glitch, burst, periodic, terminal, whole channel, DST; none for clock drift in ppm, near duplicates, invalid time.
8. **State the realism limit.** In WONS24, transfer from single injected faults to real degraded sensors depended strongly on the fault: gain alone transferred almost as well as the combined model, while noise or drift alone transferred poorly. One small study, so treat it as a warning, not a rule. Phase 2 is where this gets tested.

### Gaps
- The proposed checks have not been run on the project datasets as part of this note.

---

## Sources I could not access, or only partly

| Source | Status |
|---|---|
| Balzano & Nowak 2007, Blind calibration | Full text blocked. Only known through secondary descriptions and search results: blind methods recover gains under a subspace assumption, and offsets need extra assumptions |
| Delaine, Lebental, Rivano 2019 review, [doi](https://doi.org/10.1109/JSEN.2019.2910317) | Downloaded copy damaged, HAL blocked. The authors' 2020 framework paper was used instead |
| Hubbard et al. 2005, JTECH 22, 105-112, [doi](https://doi.org/10.1175/JTECH-1657.1) | Full text blocked. Used the Hubbard & You chapter and Durre08's description. Hubbard 2007 not found |
| McColl et al. 2014 | Abstract page only |
| Jan et al. 2017, [doi](https://doi.org/10.1109/ACCESS.2017.2705644) | Not accessible |
| Automotive HIL fault injection, Sensors 22(11):4066 | PDF damaged |
| Killick 2016 thesis | Project web page only |
| Rubin 1976 | Not opened |
| Seismology clock-error papers | Search results only. None was seen to inject known shifts |
| TSRating (local PDF) | Text-searched only. Its controlled test uses synthetic series with added noise, so it adds no real-data precedent |
