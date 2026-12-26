# How earlier papers justified the baseline they injected defects into

Date of research: 2026-12-25. This extends `../05_injection_precedents.md` and does not repeat it.

**How to read this file**
- Page numbers are PDF page numbers of the linked version.
- **"None stated"** means: I had the full text, read its data, method and experiment parts, and searched the rest by keyword (clean, calibrat*, drift, fault-free, healthy, normal, quality, outlier, visual, inject). I did not read every paper line by line. Supplementary files and code were not checked.
- **"Abstract only"** means I make no claim about screening.
- Text in quotation marks is copied. "Inferences" are mine.
- The papers are a convenience sample found by search, not a systematic review. Counts describe this sample only.

---

## Evidence table: 17 newly opened papers that inject defects into real data

### Takeaway
None of the 17 new papers reports an instrument-based check that its baseline was free of drift, bias or gain error. The most common justification is a label such as "normal", "healthy" or "clean", with no evidence given. Two papers inject drift into data very close to our situation (Intel Lab, oil wells) and are open about the assumption.

### Cited Findings

#### A. Papers that inject drift

| Paper | Real dataset | Defects injected | What it says about screening the baseline | Justification type | Native defects in scoring |
|---|---|---|---|---|---|
| **Takruri 2009**, PhD thesis, UT Sydney, [pdf](https://opus.lib.uts.edu.au/bitstream/10453/30253/8/02Whole.pdf). A conference version is FUSION 2008 ([record](https://manuscript.isc.ac/Inventory/49/476859.htm), abstract only) | **Intel Lab temperature**, nodes 1, 2, 3, 4, 33, 34, 35; first ten days, 28 Feb to 9 Mar 2004 (p.116) | Exponential drift, random start after day 5 (p.116) | Training days: "We assume that this data is void of any drift ... This is a reasonable assumption in practice, as the sensors are usually calibrated before deployment" (p.110). No check described for the test days | **Recent calibration, assumed not verified** | Runs the method on the same data **without** the drift, which "represents the sensor measurements that only suffer from noise" (p.118) |
| **Boechat, Moreno, Haramura 2012**, IFAC Offshore Workshop, [pdf](https://skoge.folk.ntnu.no/prost/proceedings/offshore-control-2012/papers/0037.pdf) | Oil well pressures, 955 h | Linear drift ending at 5σ, on real and simulated data (p.5) | "**It is not known if the data set includes some faulty data, except the visible outliers equal to zero.**" (p.4) | **Residual error acknowledged** | Scores "considering the original data as error free" (p.6). Zeros left in |
| **Muñoz-Molina et al. 2021**, [arXiv 2102.01565](https://arxiv.org/pdf/2102.01565) | Pharma clean rooms: temperature, humidity, pressure, one year | Linear, exponential, logarithmic drift (p.10) | No drift check stated. Extreme values removed by alarm thresholds and Mahalanobis distance, then smoothed. "sensor redundancy is not available" (p.4). The model "does not really know what being calibrated means" (p.8) | None stated for drift; outlier filter only | Not discussed. Detection size is reported against the industry tolerance, e.g. 0.25 °C against ±0.5 °C |
| **Liu & Liu 2019**, [arXiv 1911.13263](https://arxiv.org/pdf/1911.13263) | Central air-conditioning plant, Singapore | 11% deviation (about 1 °C) and drift of 2.5, one sensor (p.7, 9) | "normal data of 4 days in October and 4 days in November" for training, 2 days in November for injection (p.6). How "normal" was decided is not said. Missing values and outliers removed (p.2) | None stated | Not discussed |
| **Fu et al. 2024**, [arXiv 2403.16153](https://arxiv.org/pdf/2403.16153) | GE offshore wind turbine proximity sensors; HAI industrial testbed | Bias 1σ, drift 0 to 2σ, noise 2σ; bias on HAI (p.5-7) | "We use a normal operation dataset provided by GE Offshore Wind" (p.6). No calibration or drift check | None stated ("normal operation" label from the owner) | Compared with the unmodified normal data |
| **FADED, Smagulova et al. 2024**, EWSN, [pdf](https://ewsn.org/file-repository/ewsn2024/ewsn24-final89.pdf) | University building temperature and airflow | Bias, drift, gain, noise, constant failure (p.4) | "we used BMS readings that were **suggested as normal by the facility manager**" (p.6) | **Operator label**, not defect-specific | Has a "normal" class. Says the method fails if its reference sensors are faulty (p.12) |
| **TS-Fault, Zhao et al. 2026**, [arXiv 2606.18539](https://arxiv.org/pdf/2606.18539) | ETTh1/h2/m1/m2, Electricity, Weather | Bias drift, saturation, quantization, stuck-at, spike, short decaying burst, missing (p.5, 7) | Calls the unmodified window "clean" (p.8). No check of those public files | **Relative comparison** | Paired: "A pair is a clean context X and its faulted counterpart" (p.8) |
| **Zhevnenko et al. 2026**, [arXiv 2602.15457](https://arxiv.org/pdf/2602.15457) | SWaT, WADI, SMD, SKAB, steam turbine, turbogenerator (TEP is simulated) | Linear and log multiplicative drift, noise, zeroed channels (p.4) | "For SMD, no dataset-specific cleaning is applied" (p.4). Labels taken "directly from the original dataset authors" (p.3) | None stated; relative comparison | Uses the original anomaly labels |

#### B. Papers that inject other defects, no drift

| Paper | Real dataset | Defects injected | What it says about screening the baseline | Justification type | Native defects in scoring |
|---|---|---|---|---|---|
| **Liu & Cheng 2017**, [arXiv 1604.00478](https://arxiv.org/pdf/1604.00478) | **Intel Lab**, 28 Feb 2004 only, sensors 9-13 (p.9) | Constant 100, offset +100, noise σ = 20, missing (p.9-10) | None. Data are resampled by Gaussian process regression first (p.9) | None stated | Not discussed. Sizes are huge against roughly 23 °C |
| **Gupchup et al.**, [arXiv 1902.03492](https://arxiv.org/pdf/1902.03492) | Jug Bay soil network: box temperature, soil moisture | Short spike, noise (p.3) | Training: "we visualized the data and manually removed any faulty readings". Test: "**we do not know which actual sensor readings are faulty**, we resort to artificially injecting" (p.3) | **Visual inspection** (training only); unknown acknowledged (test) | Scores only missed injected faults. Real rain events are scored separately with a weather station |
| **Haldimann et al. 2019**, [arXiv 1909.02449](https://arxiv.org/pdf/1909.02449) | **Real petrochemical plant**, 8 sensors, 185,444 rows (p.9) | Bias as % of the sensor mean | "Our working hypothesis is that only sensors measurements in the normal state are available" (p.2). No check described | None stated (assumed) | Not discussed |
| **Noshad et al. 2019**, Sensors 19(7):1568, [doi](https://doi.org/10.3390/s19071568) | Outdoor wireless temperature and humidity | Offset, gain, stuck, out of bounds, spike, data loss (Sec. 6.1) | None. Four of the six fault sets are reused from an earlier paper (Sec. 5.2) | None stated | Everything not injected is labelled "normal" |
| **Javaid et al. 2019**, Sensors 19(6):1334, [doi](https://doi.org/10.3390/s19061334) | SensIT vehicle data | Offset, gain, stuck, out of bounds | Calls the input "the non-faulty data gathered by the node", with no evidence | None stated | Not discussed |
| **Bradl et al. 2026**, PHM Europe, [pdf](https://papers.phmsociety.org/index.php/phme/article/download/4977/2887) | **PV plant**, string voltage and current, 30 s, 25 days | Zero dropout, gain 0.5-0.8, 6σ spike, stuck, noise 0.5σ (p.3) | A twin plant "is **assumed** to represent fault-free operation" (p.4). Physical faults on the modified plant were hand-labelled | **Redundant twin system** plus labels; no sensor calibration check | Injected "only into samples not already labeled as anomalous" (p.3). Plant differences "are counted as false positives" (p.10) |
| **Dahiya et al. 2026**, [arXiv 2610.21188](https://arxiv.org/pdf/2610.21188) | Diesel engine map, 217 steady points | Offset, gain, noise, clipping, zeros | "Their original recorded values are **treated as healthy**" (p.7) | None stated (declared by convention) | **Unmodified control**: 171 of 2,520 healthy groups raised alarms, 6.8% (p.3) |
| **Coscarelli et al. 2021**, Sci. Rep. 11, [doi](https://doi.org/10.1038/s41598-021-97685-7) | Monthly temperature: 100 Swedish and 30 Slovenian stations | 0 to 7 step breaks per station, plus gaps | Needed "a region with a network of **high-quality, quasi-homogeneous** station temperature datasets" (Data section) | **QC archive** (already homogenised) | Error measured against the original series |
| **Veli, Dalbah et al. 2025**, [arXiv 2508.02724](https://arxiv.org/pdf/2508.02724) | PM2.5 from a Utrecht reference station, one year (App. B.1) | Noise, gain, spike, missing | "A clean, one-year reference station reading". "We assume by default that all reference ground truth data originate from accurate, well-maintained instruments" | **Reference-grade instrument** (assumed well maintained) | Error measured against the reference |

### Inferences
- "Normal operation" describes the *process*. It says nothing about sensor calibration. Fu, Liu & Liu and Haldimann all rely on it.
- Only five of the 17 rest on something outside the injected data itself: FADED (operator), Bradl (twin plant), Coscarelli (homogenised archive), Veli (reference station), and Takruri (calibration, but only assumed).

### Gaps
- Mean-shift detection on Canton Tower data with offset, drift, gain and stuck faults ([record](https://journal.hep.com.cn/jseu/EN/10.3969/j.issn.1003-7985.2024.02.004)): search summary only, full text not obtained.
- Zidi et al. 2018 (IEEE Sensors J., source of Noshad's data): full text not accessible.

---

## Which papers inject drift into real data without a drift check, and which do check?

### Takeaway
Injecting drift without any drift or calibration check is the normal practice in this sample. Of 14 papers, only PRNet reports a drift-specific measurement. WONS24 compares its sensors with a reference device. The other 12 assume, inspect by eye, rely on a label, or say nothing.

### Cited Findings

**Re-verified claims from note 05**

| Paper | Verified statement | Class |
|---|---|---|
| [PRNet 2017](https://arxiv.org/pdf/1707.03682) | On public deployments: "we do not know whether those sensors are drifted and how accurate the measurements are" (p.8). On its own testbed, each sensor's offset to a thermometer varied within ±0.1 °C over time, so the data "can be considered drift-free" (p.8). It also assumes data soon after deployment "can be regarded as drift-free" (p.4) | **Reference instrument, drift-specific** |
| [WONS 2024](https://dl.ifip.org/db/conf/wons/wons2024/1570970228.pdf) | Sensors "began in a normal operational state, and their measurements were compared to those obtained from a reference device" (p.5) | **Reference instrument** |
| [de Bruijn 2016](https://www.scitepress.org/Papers/2016/56379/56379.pdf) | Intel Lab first week "was free of long-duration faults for all nodes" (p.7). Clean data are "still not entirely guaranteed to be free of all faulty readings" (p.10) | Visual inspection, limitation admitted |
| [Balaban 2009](https://ntrs.nasa.gov/api/citations/20090033812/downloads/20090033812.pdf) | Injected into "nominal (no fault injected) scenarios" from a test stand (p.7). No separate sensor calibration audit found | Controlled lab |
| [MuViS-C 2026](https://arxiv.org/pdf/2609.18396) | Cleaning is "taken unchanged from the MuViS benchmark" (p.13). I opened that paper too ([arXiv 2603.24602](https://arxiv.org/pdf/2603.24602)): it describes windowing and resampling, and I found no check for native drift or other sensor faults | None stated; relative comparison |
| [Goswami 2023](https://arxiv.org/pdf/2210.01078) | Injects into a series "without anomaly labels"; other points become "(pseudo-)negative" (p.4). The metrics "do not rely on availability of the 'clean' train part" (p.19) | None needed by design |
| [SensorFault-Bench 2026](https://arxiv.org/pdf/2605.10822) | Source archives screened "under the same missingness policy" (p.20). Compares "clean and corrupted histories against the same target" (p.5). **Its scored "Drift" is a constant offset** (Def. 3, p.28), so it is a bias precedent, not a drift precedent | Gaps screened only; relative comparison |

**Tally of the 14 papers that inject a time-varying drift into real data** (8 new, plus PRNet, WONS24, de Bruijn, Balaban, MuViS-C, Goswami)

| Basis for "no native drift" | Count | Papers |
|---|---|---|
| Measured against a reference instrument | 2 | PRNet, WONS24 |
| Controlled lab runs | 1 | Balaban |
| Visual inspection | 1 | de Bruijn |
| Operator label | 1 | FADED |
| Calibration before deployment, assumed | 1 | Takruri |
| Unknown, openly admitted | 1 | Boechat |
| Nothing drift-specific stated | 7 | Muñoz-Molina, Liu & Liu, Fu, TS-Fault, Zhevnenko, MuViS-C, Goswami |

### Inferences
- A thesis reviewer can fairly say "you did not prove absence of drift". The literature answer is that almost nobody does, and that the better papers say so openly.
- Takruri and de Bruijn independently chose the early days of the Intel Lab data. Neither measured drift there. They support the *choice of window*, not a *proof*.
- PRNet's ±0.1 °C check needed co-located sensors plus a thermometer. It shows what a real proof costs.

### Gaps
- The sample is not random, so "12 of 14" must not be quoted as a rate for the whole literature.
- I did not find a paper that measures how much native drift changes scores on injected drift.

---

## The same question for bias, scaling, noise, burst, glitch, stuck, hard-over and saturation

### Takeaway
Apart from Coscarelli's homogenised archive, no new paper reports a baseline check for the specific defect it injects. Bias and gain are the weakest, because they cannot be seen in the data. Contextual glitches again have no precedent on real data.

### Cited Findings
Papers are those in the evidence table, where the links and pages are given.

| Defect | New papers that inject it | Best justification found | Defect-specific check reported? |
|---|---|---|---|
| **Bias / offset** | Liu & Cheng, Haldimann, Fu, Liu & Liu, FADED, Noshad, Javaid, Dahiya, Coscarelli | Coscarelli: homogenised station archive | Only Coscarelli, through the archive's homogenisation |
| **Scaling / gain** | FADED, Noshad, Javaid, Bradl, Dahiya, Zhevnenko, Veli | Veli: reference-grade station; Bradl: twin plant | None |
| **Noise** | Liu & Cheng, Gupchup, Fu, FADED, Bradl, Dahiya, Zhevnenko, Veli | Gupchup: median filter and visual cleaning (training only) | None |
| **Spike** (for comparison) | Gupchup, Noshad, Bradl, TS-Fault, Veli | Gupchup: visual cleaning (training only) | Partly, by eye |
| **Burst** | TS-Fault ("a decaying burst (a short overload)") | Relative comparison | None |
| **Glitch / contextual point** | None found on real sensor data | n/a | n/a |
| **Stuck** | Noshad, Javaid, Bradl, TS-Fault, FADED (constant failure) | Bradl: not placed on already labelled samples | None. No paper reports a native flat-run check |
| **Hard-over / out of range** | Noshad and Javaid ("out of bounds"), Liu & Cheng (constant 100), zeros in Bradl, Dahiya, Zhevnenko | None | None |
| **Saturation / clipping** | Dahiya (training percentiles), TS-Fault | None | None. Dahiya does record whether clipping changed any reading (p.8) |

- FADED discards points where the variance of lag features is below 0.1. The stated reason is training-data quality, not a stuck-sensor check — [p.6](https://ewsn.org/file-repository/ewsn2024/ewsn24-final89.pdf)
- Flat runs are not always faults. An air-quality QC paper shows that constant-value episodes can be real, for example when data are stored at coarse resolution, and gives a probability test for them — [AMT 16, 3085, 2023](https://amt.copernicus.org/articles/16/3085/2023/amt-16-3085-2023.pdf). It adds artificial flat episodes to a **synthetic** series; on real data it only applies the test.

### Inferences
- Our planned per-defect screening (run lengths, pile-up at a maximum, fences on the uninjected window) would be stricter than every new paper listed here.
- The AMT test is a citable tool for screening native stuck segments in Intel Lab, Eye2Sky or PV data. It assumes a Gaussian, autocorrelated signal, so it needs care for PV power and irradiance.

### Gaps
- No precedent found for a contextual glitch, or for a burst with a verified baseline.

---

## Injection on Intel Lab, SensorScope, PV power, irradiance or weather stations, and chemical processes

### Takeaway
Precedents exist for Intel Lab, PV, a petrochemical plant and climate stations. Each chose its "good" part simply: early days, a twin plant, an assumed normal state, or a homogenised archive. I found no paper that injects value defects into solar irradiance.

### Cited Findings

| Data type | Paper | How the "fault-free" part was chosen |
|---|---|---|
| **Intel Lab** | [Takruri 2009](https://opus.lib.uts.edu.au/bitstream/10453/30253/8/02Whole.pdf) p.110, 116 | First 5 days assumed drift-free because sensors are "usually calibrated before deployment"; drift injected in the next 5 |
| | [de Bruijn 2016](https://www.scitepress.org/Papers/2016/56379/56379.pdf) p.7 | First week, by visual inspection |
| | [Liu & Cheng 2017](https://arxiv.org/pdf/1604.00478) p.9 | First day only (28 Feb), no reason given |
| **SensorScope** | de Bruijn 2016 (see note 05); no new paper found | Each node up to its first long fault |
| **PV power** | [Bradl et al. 2026](https://papers.phmsociety.org/index.php/phme/article/download/4977/2887) p.3-4 | Unmodified twin plant, "assumed" fault-free. Weather channels were not injected |
| **Solar irradiance** | None found for value defects. NREL's time-shift poster (note 05) covers timestamps only | n/a |
| **Weather and climate stations** | [Coscarelli et al. 2021](https://doi.org/10.1038/s41598-021-97685-7) | "high-quality, quasi-homogeneous" networks from the INDECIS repository |
| **Chemical / process** | [Haldimann et al. 2019](https://arxiv.org/pdf/1909.02449) p.9 | Assumed normal state |
| | [Boechat et al. 2012](https://skoge.folk.ntnu.no/prost/proceedings/offshore-control-2012/papers/0037.pdf) p.4 | First 500 h for training; faults "not known" |

- Real pyranometers do drift. One study found probable drift at 5 of 8 AmeriFlux sites, of 0.15 to 0.85% per year — [Univ. Minnesota record, seen as a search summary only](https://experts.umn.edu/en/publications/detecting-drift-bias-and-exposure-errors-in-solar-and-photosynthe/)

### Inferences
- **Intel Lab**: three independent groups used the first 1 to 10 days. That is good support for our window choice, provided we call it an assumption.
- **Irradiance**: a drift below 1% per year is tiny over a window of hours or days. If confirmed from the full text, this gives a simple size argument: native drift is far below the injected drift. It says nothing about constant bias or gain.
- **PV power and batch distillation**: I found no example of verified channel calibration. A relative claim is the honest one.

### Gaps
- No paper found that injects sensor defects into real *batch distillation* data.
- The AmeriFlux figure must be checked in the full paper before we cite it.

---

## Which safeguards are published?

### Takeaway
Unmodified controls, paired comparison, avoiding labelled segments and relative scoring all have precedents. I found **no** paper that states a rule such as "injected size must be X times the native error".

### Cited Findings

| Safeguard | Precedent |
|---|---|
| **Unmodified control run** | Takruri runs the algorithm on data with and without drift, and reports the difference as system error ([p.117-118](https://opus.lib.uts.edu.au/bitstream/10453/30253/8/02Whole.pdf)). Dahiya: 6.8% alarms on 2,520 untouched groups ([p.3](https://arxiv.org/pdf/2610.21188)). Graybeal "Test 0" (note 05) |
| **Paired clean/corrupted comparison** | TS-Fault ([p.8](https://arxiv.org/pdf/2606.18539)); SensorFault-Bench ([p.5](https://arxiv.org/pdf/2605.10822)) |
| **Relative scoring** | MuViS-C divides by the clean error ([p.5](https://arxiv.org/pdf/2609.18396)) |
| **Avoiding suspicious or labelled parts** | Bradl injects only into samples not already labelled ([p.3](https://papers.phmsociety.org/index.php/phme/article/download/4977/2887)); de Bruijn cuts SensorScope before long faults |
| **Separate scoring of real events** | Gupchup used rain records; up to 45% of event measurements were flagged as faults ([p.1](https://arxiv.org/pdf/1902.03492)) |
| **Injected size compared with a tolerance** | Muñoz-Molina reports detection at 0.25 °C against a ±0.5 °C tolerance ([p.10-12](https://arxiv.org/pdf/2102.01565)). This is about usefulness, not about native error |
| **Admitting the unknown** | Boechat ([p.4](https://skoge.folk.ntnu.no/prost/proceedings/offshore-control-2012/papers/0037.pdf)); de Bruijn ([p.10](https://www.scitepress.org/Papers/2016/56379/56379.pdf)) |
| **Expert review of false positives** | None in the new papers. Durre 2010 (note 05) remains the precedent |

### Inferences
- The strongest package for Phase 1 uses only published pieces: (1) screen for the target defect, (2) run each window untouched and injected, (3) skip suspicious segments, (4) score the change, (5) state the residual risk.
- A size rule ("native slope times window length well below the smallest injected drift") would be our own contribution. Present it as such, not as standard practice.

### Gaps
- No paper found that quantifies false positives caused by *native* defects after expert review in an injected benchmark.

---

## What do critics say?

### Takeaway
Critics agree that the baselines are poorly documented and that injected drift is simpler than real drift. The usual remedy proposed is a reference sensor, which public datasets rarely have.

### Cited Findings
- de Bruijn 2016 reviewed eight studies: "Most studies do not actually clean the dataset of faults, or they do not formally describe any cleaning method" — [p.4](https://www.scitepress.org/Papers/2016/56379/56379.pdf)
- The same paper: cleaning is "ideally done" by comparison with "a second, calibrated, high-fidelity sensor", but such a sensor "is rarely available in real-world deployments" — [p.10](https://www.scitepress.org/Papers/2016/56379/56379.pdf)
- It also advises using "sensor data that was reported before the sensor started to decay", because long faults grow with node lifetime — [p.5](https://www.scitepress.org/Papers/2016/56379/56379.pdf)
- PRNet rejected open deployments for this exact reason — [p.8](https://arxiv.org/pdf/1707.03682)
- Schaller et al. 2025: Intel Lab, Santander and SensorScope drift sets "primarily involve synthetic drift, which does not fully capture the nuanced challenges presented by natural sensor drift" — [arXiv 2502.19180, p.12](https://arxiv.org/pdf/2502.19180)
- WONS 2024: simulated faults do "not adequately mirror the complexity of real-world faulty sensor behaviors" — [p.1](https://dl.ifip.org/db/conf/wons/wons2024/1570970228.pdf)
- TS-Fault lists as a threat that its faults "are constructed, not harvested from incident logs" — [p.13](https://arxiv.org/pdf/2606.18539)

### Inferences
- The criticism targets undocumented cleaning and realism. I found no critic who says that injecting into unverified data is invalid when the claim is relative.

### Gaps
- I found no published peer-review reports on these papers, so "what reviewers say" is answered only through critical statements in other papers.

---

## Two simultaneous defects of different time scales

### Takeaway
I found no paper that places a short spike inside a long drift or bias **and** labels both. Combined faults exist, but labels are either single, by combination, or not discussed.

### Cited Findings
1. **de Bruijn 2016, "mixed" sets.** One series contains 4% random (spike-like), 4% drift, 6% malfunction (noise) and 6% bias faults. Each point carries one (value, annotation) pair — [p.6, p.8](https://www.scitepress.org/Papers/2016/56379/56379.pdf). Whether intervals may overlap is not stated in the parts I read.
2. **TS-Fault 2026.** Faults can be composed and order matters: "A drift followed by an impulse yields a different faulted window than the reverse." Each operator keeps its own parameters, so each fault "remains attributable". Systematic tests are left "to future work" — [p.7](https://arxiv.org/pdf/2606.18539)
3. **Zhevnenko et al. 2026.** Combines a linear additive trend with five 10% random sensor dropouts. The F1 loss was close to the larger single-fault loss, not the sum. Labels stay the original anomaly labels — [p.6](https://arxiv.org/pdf/2602.15457)
4. **Al-Zuriqat et al., EC3 2024 (abstract only).** Targets "different sensor fault types occurring simultaneously within an individual sensor", on data from a real monitoring system — [record](https://ec-3.org/publication/ec32024_172/). The labelling scheme is not visible in the abstract.
- FADED adds small Gaussian noise to bias, drift, gain and constant faults, but labels only the main fault — [p.4](https://ewsn.org/file-repository/ewsn2024/ewsn24-final89.pdf)
- SensorFault-Bench leaves "composed faults and their interactions for further study" — [p.10](https://arxiv.org/pdf/2605.10822)

### Inferences
- de Bruijn's percentages add up to 20%, which suggests separate, non-overlapping intervals.
- If we ever inject two defects, TS-Fault gives the best citable idea: fix the order, store each operator's own parameters and interval, and keep two labels.
- The current Phase 1 rule of one injected defect per window matches the core protocol of TS-Fault and SensorFault-Bench.

### Gaps
- Full text of the two Hamburg papers on combined faults (EC3 2024 and Smart Materials and Structures 2024) was blocked. They are the most likely place for a combined-label scheme.

---

## Synthesis for the report

### Takeaway
Lack of a drift proof is normal in this literature. Silence about it is the weakness. The better papers either measure drift with a reference (PRNet, WONS24) or state the assumption and add an untouched control (Takruri).

### Cited Findings
- See the drift tally above: 2 of 14 papers used a reference instrument; 7 of 14 stated nothing drift-specific.
- The clearest sentence to imitate is Boechat's: "It is not known if the data set includes some faulty data" — [p.4](https://skoge.folk.ntnu.no/prost/proceedings/offshore-control-2012/papers/0037.pdf)

### Inferences
Suggested wording for our own method section, to use only once the screening and the control runs have actually been done:
> "We do not claim that the baseline is free of calibration error. We screened each window for the defect to be injected, excluded suspicious segments, and ran every window both untouched and injected. Labels describe the injected change relative to the recorded data. This follows the paired design of SensorFault-Bench and TS-Fault, and the with/without-drift control of Takruri (2009) on Intel Lab data."

Defect by defect, how safe is a relative claim? (my judgement)

| Defect | Relative claim | Why |
|---|---|---|
| Spike, stuck, hard-over, saturation | Safe after screening | Native cases are visible in the data |
| Noise, burst | Fairly safe | Compare with the local native level; real events may look alike |
| Drift | Safe only if the native slope is small against the injected one | A slow native trend has the same shape |
| Bias, scaling with onset inside the window | Safe for the *change* | The step or gain change is exact |
| Bias, scaling over the whole window | Not safe without a reference | A constant error is invisible |

### Gaps
- These judgements have not been tested on our datasets.
