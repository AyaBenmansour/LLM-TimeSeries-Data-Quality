# Published cleaning leaves calibration defects unchecked

**No publisher of our five datasets certifies a defect-free sensor.** Their checks target gross, visible faults: impossible values, long flat runs, missing data. For slow drift, small bias, gain error (scaling), noise and clock error, we mostly found no declared test. Native defects, meaning defects already in the published data, remain in all five datasets. Earlier papers had the same problem. In our sample of 14 papers that inject drift into real data, two compared the sensors with a reference instrument and seven state nothing about native drift. So we should not claim that our baseline is clean. We should claim that we know exactly what we changed. That claim is fair to the LLM if we do three things: screen each window for the defect we inject, run each window both untouched and injected, and never count a possible native defect as a plain model error.

**How to read this report.** "Stated" means a source says it. **"Measured by us"** means we computed it on the files; it is not published. "Inference" is our reasoning. "No statement found" means only that: the check may exist undocumented. The team's definitions apply: *stuck* = a normal value held; *hard-over* = an outlier value held, local or global; *saturation* = the reading reaches a limit.

## "Clean" describes a procedure, never a verified sensor

| Dataset | Word used | What it means to the author | What it does not mean |
|---|---|---|---|
| **Eye2Sky OLUOL** | "cleaned" | Logged faults were removed by hand, then 13 automatic tests ran. Only "certain tests are considered for a removal" ([Schmidt et al. 2025, p. 46](https://elib.dlr.de/215016/)) | All flagged values are gone. Several flags are kept as measured |
| **Utrecht PV** | "filtered" | Values that broke a rule were "set to NaN or removed per filter" ([Visser et al. 2022, p. 9](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1)) | The remaining values were verified |
| **Batch distillation** | "normal", "anomaly-free" | No fault was induced, and one experienced author saw nothing relevant ([data paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/)) | The sensors were fault-free. Only the operation phase is labelled |
| **Intel Lab** | "clean" (de Bruijn et al.) | A period judged "using our own domain knowledge and visual inspection" to be least affected ([de Bruijn et al. 2016, p. 194](https://www.scitepress.org/Papers/2016/56379/56379.pdf)) | The owners checked it. They give "no warranties" ([Intel Lab page](http://db.csail.mit.edu/labdata/labdata.html)) |
| **SensorScope** | "clean" (de Bruijn et al.) | Same method. Each series stops at its first long fault ([p. 191](https://www.scitepress.org/Papers/2016/56379/56379.pdf)) | A good station was chosen (see below) |

De Bruijn et al. say it themselves: their data are "still not entirely guaranteed to be free of all faulty readings" ([p. 194](https://www.scitepress.org/Papers/2016/56379/56379.pdf)).

**The ten SensorScope stations were picked because they are faulty.** An earlier paper by three of the same authors selected them because they "suffer from various faulty readings of more than one type". It calls the other 13 stations "almost correct" ([Nguyen et al. 2013, pp. 238-239](https://pure.rug.nl/ws/files/2402756/2013ProcSoICTNguyen.pdf)). We therefore use the ten faultiest stations, cut just before they fail.

## Gross faults were tested; drift, gain and noise rarely were

● = a declared test or step for this family. ◐ = partial: coarse, by eye, or before deployment only. ○ = no statement found, or the source says the test was not applied.

| Defect | Eye2Sky temperature, humidity | Eye2Sky sunlight | Utrecht PV | Batch | Intel Lab | SensorScope |
|---|---|---|---|---|---|---|
| **Spike, glitch** | ● more than 3 K/min or 10 %RH/min: removed | ◐ range limits only; rate test "not applied" | ◐ negatives and values above a ceiling: emptied | ◐ by eye; small air bubbles ignored | ◐ by eye; hand repair | ◐ range check; hand repair |
| **Burst** | ○ | ○ | ◐ only whole days of extreme fluctuation | ○ | ◐ by eye | ◐ by eye |
| **Bias** | ○ | ◐ two diodes must differ by 10-20 %; flagged, kept | ○ | ◐ calibration before use | ◐ by eye, no reference | ◐ before deployment only |
| **Drift** | ○ visual station comparison only | ○ same | ○ | ○ | ◐ by eye, long faults only | ◐ by eye, long faults only |
| **Scaling** | ○ | ◐ same diode check | ◐ days far from the fleet's energy: emptied | ◐ manufacturer calibration | ○ | ○ |
| **Noise** | ○ | ○ | ○ | ○ | ◐ by eye | ◐ by eye |
| **Stuck** | ◐ fixed 2-hour blocks; flagged, kept | ○ "not applied" | ● 21 or more equal minutes: emptied | ○ | ◐ by eye, long faults only | ◐ by eye and script |
| **Hard-over** | ◐ outside physical limits: removed | ◐ same | ◐ above the ceiling or below zero: emptied | ○ | ◐ by eye | ◐ by eye and script |
| **Saturation** | ○ | ○ | ◐ inverter clipping recognised, kept, not flagged | ○ | ○ | ○ |
| **Missing** | ● marked, left empty | ● same; sensor-cleaning minutes interpolated | ● left empty; poor days removed; night set to 0 | ● filled linearly, marked per row | ◐ known, left in | ◐ known, left in |
| **Timestamps** | ○ clock sync is a practice, no test | ○ same | ○ | ◐ rounded to 1 s, duplicates dropped | ○ | ◐ hourly clock sync, no check |

The hard-over row is our reading of the range limits; no source uses that name. Sources: [Schmidt et al. 2025, Tables 4-6](https://elib.dlr.de/215016/) and the quality report in the [Eye2Sky record](https://zenodo.org/records/12804613); [Visser et al. 2022](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1) and the [filter code](https://zenodo.org/records/10953360); the [batch paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC13044305/) and [code](https://github.com/Jarweile/batch-distillation-anomaly-detection-data); [de Bruijn et al. 2016](https://www.scitepress.org/Papers/2016/56379/56379.pdf); [Barrenetxea et al. 2008](https://gsfr.github.io/pdf/sensys2008.pdf). The full list is in [declared_screening.csv](../defect_suitability/declared_screening.csv).

**Calibration is mentioned more often than it is shown.**

| Dataset | Declared | Why it does not settle bias, gain or drift |
|---|---|---|
| Eye2Sky | New sunlight calibration values loaded on 1 February 2023 ([quality report](https://zenodo.org/records/12804613)) | The earlier constants are not given. The solar handbook says automatic checks cannot detect "calibration issues" ([IEA-PVPS 2024, p. 4-16](https://iea-pvps.org/key-topics/best-practices-handbook-for-the-collection-and-use-of-solar-resource-data-for-solar-energy-applications-fourth-edition/)) |
| Utrecht | A thesis calls the loggers "commercial but calibrated" ([Elsinga 2017, p. 58](https://dspace.library.uu.nl/bitstream/handle/1874/356774/Elsinga.pdf?sequence=1)) | No procedure, certificate or accuracy figure found |
| Batch | Five fluid temperatures compared with a reference thermometer; flow and pressure by the manufacturer ([supplement, p. 5](https://pmc-oa-opendata.s3.amazonaws.com/PMC13044305.1/41597_2026_7124_MOESM1_ESM.pdf)) | No dates, no remaining errors, no check between runs |
| Intel Lab | No statement found | – |
| SensorScope | Sensors with a correlation below 0.98 to a reference station were discarded before deployment ([Barrenetxea et al. 2008, PDF p. 9](https://gsfr.github.io/pdf/sensys2008.pdf)) | Inference: a constant offset or gain error leaves correlation unchanged |

One Eye2Sky check looks stronger than it is. The closure test compares three sunlight channels. At OLUOL, direct sunlight is calculated from the other two. Passing the test therefore proves nothing about calibration (inference).

## Every dataset still contains native defects

| Dataset | Stated by sources | Measured by us |
|---|---|---|
| **Eye2Sky** | The main diode needed a correction factor of 1.015 to 1.038 in 2025, after our period ([DLR thesis, p. 32](https://elib.dlr.de/224274/)) | "Cleaned" still holds flagged values: 1,080 for temperature, 966 to 4,449 per sunlight channel. Humidity sits at 100 % for 41,333 minutes, unflagged, and reads about 6 %RH above the second station. Temperature agrees with that station within 0.0 K every month ([note](../research_notes/Dataset%20screening%20evidence/eye2sky_screening.md)) |
| **Utrecht** | Loggers sometimes froze or reported straight lines; inverters clip ([Visser et al. 2022, pp. 5-9](https://dspace.library.uu.nl/bitstream/handle/1874/422978/5.0100939.pdf?sequence=1)) | 39 suspicious held stretches of about 20 minutes remain in seven systems. 71 of 175 systems show clipping ([suitability table](../defect_suitability/suitability_by_definition.csv), [keep/drop list](../defect_suitability/keep_drop_list.csv)) |
| **Batch** | Gas bubbles cause flow spikes ([Werner et al.](https://arxiv.org/pdf/2604.09166)). Annotations call such events "negligible" ([record](https://doi.org/10.5281/zenodo.25055495)) | 23 of 38 normal runs carry these annotations. Pressure difference PDI701 has a zero offset as large as its signal. Some coarse temperature records stay flat for up to 49 minutes. In one ethanol run, 57.9 % of the rows are unmarked midpoints. In startup, one run freezes on all channels for 301 s ([note](../research_notes/Dataset%20screening%20evidence/batch_distillation_screening.md)) |
| **Intel Lab** | Late faults come from weak batteries ([Sharma et al. 2010, p. 23](https://qed.usc.edu/papers/SharmaGG10.pdf)), after our week | No value differs from the raw data in our ten files, so no repair is visible. Light is clipped at motes 34 and 45. Timestamps lag by up to 49 minutes on 2 March 2004 ([note](../research_notes/Dataset%20screening%20evidence/intel_sensorscope_screening.md)) |
| **SensorScope** | A dead sensor is stored as -1 °C ([Dereszynski & Dietterich 2011, p. 5](https://web.engr.oregonstate.edu/~tgd/publications/dereszynski-dietterich-spatiotemporal-models-for-data-anomaly-detection-in-dynamic-environmental-monitoring-campaigns-tosn2010preprint.pdf)) | 28 such fault codes remain: 27 at station 9, one at station 29. 51 values were repaired by hand and 46 near-duplicate rows remain ([note](../research_notes/Dataset%20screening%20evidence/intel_sensorscope_screening.md)) |

Two SensorScope details matter. First, **not every -1.000 is a fault.** The other 43 rows with this value are ordinary readings taken while the temperature crosses -1 °C. A blanket filter would delete good data.

Second, **stations 15 and 20 read warm without explanation.** On 27 and 28 September 2007, station 15 reads about 2.8 K, and station 20 about 1.7 K, above the median of stations 2, 7, 17 and 29 ([daily offsets](../test_results/ssc_node_offsets_daily.csv)). Against stations 10 to 14 instead, the values are 3.4 to 3.6 K and 2.0 to 2.5 K. The cause could be local air or a fault. Neither station should host bias, drift or scaling.

Absence of a report is weak evidence. We found no later user who reports a time shift, gain step or drift in the Utrecht data, but none describes testing for them either.

## Earlier papers assumed, inspected or stayed silent

The papers below are a convenience sample found by search, not a systematic review. The counts describe this sample only.

**Basis for "no native drift" in 14 papers that inject drift into real data**

| Basis | Papers | Example |
|---|---|---|
| Compared with a reference instrument | 2 | Offsets to a thermometer stayed within ±0.1 °C ([Wang et al. 2017, p. 8](https://arxiv.org/pdf/1707.03682)) |
| Controlled laboratory runs | 1 | [Balaban et al. 2009](https://ntrs.nasa.gov/api/citations/20090033812/downloads/20090033812.pdf) |
| Visual inspection | 1 | [de Bruijn et al. 2016](https://www.scitepress.org/Papers/2016/56379/56379.pdf) |
| Operator says "normal" | 1 | [Smagulova et al. 2024](https://ewsn.org/file-repository/ewsn2024/ewsn24-final89.pdf) |
| Calibration before deployment, assumed | 1 | [Takruri 2009, p. 110](https://opus.lib.uts.edu.au/bitstream/10453/30253/8/02Whole.pdf), on Intel Lab data |
| Unknown, openly admitted | 1 | "It is not known if the data set includes some faulty data, except the visible outliers equal to zero" ([Boechat et al. 2012, p. 4](https://skoge.folk.ntnu.no/prost/proceedings/offshore-control-2012/papers/0037.pdf)) |
| Nothing specific to drift stated | 7 | [Fu et al. 2024](https://arxiv.org/pdf/2403.16153) rely on a "normal operation" label |

**Other defects are no better covered.** Among 17 newly read injection papers, one removed faulty readings by eye, for training data only. Only one other rests on a check for the defect it injects. It adds step changes to climate series that had already been corrected for such steps ([Coscarelli et al. 2021](https://doi.org/10.1038/s41598-021-97685-7)). We found no precedent for a contextual glitch on real sensor data, and none that injects value defects into sunlight data.

**What critics accept.** De Bruijn et al. found that most studies they reviewed "do not actually clean the dataset of faults, or they do not formally describe any cleaning method" ([p. 188](https://www.scitepress.org/Papers/2016/56379/56379.pdf)). Wang et al. refused public deployments for this reason ([p. 8](https://arxiv.org/pdf/1707.03682)). We found no critic who rejects injection into unverified data when the claim is only about the injected change.

Our position follows the better papers. Lack of proof is common; silence about it is the weakness.

## Fair scoring judges the change, not the sensor

**The main idea (our derivation).** Suppose a sensor always reads 1.5 °C too high. We add 3 °C from 14:00. The label "a 3 °C step at 14:00" is still exact. If we shift the *whole* window instead, nothing in the series shows it. The unknown 1.5 °C then spoils any comparison with a second station.

**Which native defects threaten the label?**

| Injected defect | Main native risk | Best hosts | Rule |
|---|---|---|---|
| Spike, glitch, burst | Clouds, gas bubbles | Eye2Sky, batch and Intel temperature; SensorScope 2, 7, 17, 29 | Glitches and contextual bursts in sunlight and PV: steady sky only, except diffuse sunlight, where look-alikes are few. Avoid flow runs with annotated events |
| Bias starting inside the window | Real steps | Eye2Sky and batch temperature; SensorScope 2, 7, 17, 29 | Drop listed native steps. Intel: motes 22, 23 and 45 |
| Drift | A slow native trend has the same shape | Eye2Sky; Utrecht stable systems; SensorScope 7 and 17 first | Always show a neighbour or second sensor: alone, 42 to 74 % of untouched windows already look drifted ([test](../06_defect_suitability_per_dataset.md)) |
| Scaling starting inside the window | Weather and place change the swing | Eye2Sky | Show a comparison sensor. Batch temperatures that move are the only exception |
| Bias or scaling over the whole window | Invisible in the series itself | None without a reference | Use only with a reference in the prompt |
| Noise | Clouds, windy hours, coarse rounding | Eye2Sky, batch and Intel temperature | Compare with the local native noise |
| Stuck, hard-over | Calm periods, coarse rounding, leftover freezes | Sunlight and PV in daylight; Intel and SensorScope temperature | Never hold -1.000 at SensorScope. Batch: drop the three coarse runs |
| Saturation | Humidity at 100 %, inverter clipping | Eye2Sky, batch, Intel and SensorScope temperature; sunlight | Drop the 13 PV systems that clip often |
| Missing (MCAR) | Native gaps | Eye2Sky, batch, SensorScope; not Intel or Utrecht, where much is already missing | Label only our own deletions |
| Timestamps | Unknown native clock error | Eye2Sky, SensorScope; Utrecht for jitter and duplicates | Intel: drop 2 March 2004 and add no jitter. SensorScope: remove native near-duplicates first |

These verdicts follow the definitions and formulas, not parameter values or the injector code. They come from our [suitability table](../defect_suitability/suitability_by_definition.csv) and [keep/drop list](../defect_suitability/keep_drop_list.csv). Some hosts are excluded: humidity for drift, scaling and saturation; PDI701 for bias, drift and scaling; Intel light, the cooling-water flow FYI702 and the level switches for all value defects; both ethanol runs and station 9 for everything.

MAR, MNAR and daylight-saving errors depend on context. MAR (gaps caused by another variable) needs that variable in the prompt. MNAR (gaps caused by the missing value itself) needs a clue such as a sensor limit. Daylight-saving errors need a stated local time zone and a date on which the clock changes. The fallback is MCAR (random gaps) with varied patterns.

**Rules that protect the LLM**

| Rule | Why | Precedent |
|---|---|---|
| Screen each window for the defect family to be injected, and skip look-alikes | An unlabelled twin of the same family breaks the label | [Bradl et al. 2026, p. 3](https://papers.phmsociety.org/index.php/phme/article/download/4977/2887) inject only into unlabelled samples |
| Never inject into, or score on, filled or repaired values | The "truth" would be someone's interpolation | Our rule |
| Run every window twice: untouched and injected | It shows what the model flags without our help | Takruri ran his method with and without drift ([p. 118](https://opus.lib.uts.edu.au/bitstream/10453/30253/8/02Whole.pdf)). Dahiya et al. saw alarms on 6.8 % of untouched groups ([p. 3](https://arxiv.org/pdf/2610.21188)) |
| Score detection on the injected change only | This is the only exact truth we have | Paired design of [SensorFault-Bench, p. 5](https://arxiv.org/pdf/2605.10822) |
| Put flags outside the injected cells in a separate class: "native or false, unresolved" | Seeded errors are "not well suited to determining a check's false-positive rate" ([Durre et al. 2008, p. 2](https://ncei.noaa.gov/pub/data/ghcn/daily/papers/durre-etal2008.pdf)) | Our proposal |
| Have a person review a random sample of these flags, without seeing which run they came from | It turns part of "unresolved" into a real false-alarm estimate | [Durre et al. 2010](https://ncei.noaa.gov/pub/data/ghcn/daily/papers/durre-menne-etal2010.pdf) audited samples by hand; hiding the run is our addition |
| Keep one defect per window | The label stays unambiguous | Current team rule |

The untouched run is a control, not a certificate. A flag on it can be a real native defect or a model error. Only outside evidence, such as a neighbour station or a run log, can decide.

Putting two defects in one window is only an undecided idea. We found no paper that places a short spike inside a long drift and labels both.

**Wording we can defend, once the screening and control runs are done:**

> We do not claim that the baseline is free of calibration error. We screened each window for the defect to be injected, excluded suspicious segments, and ran every window both untouched and injected. Labels describe the injected change relative to the recorded data.

## What remains uncertain

| Open point | Consequence |
|---|---|
| Some counts measured by us came from one-off check scripts, now kept in `scripts/screening_checks/` | Re-run them before quoting them in the thesis |
| Our search for native look-alikes finds only sharp, clear cases | "No look-alike found" is not proof of absence |
| No source explains the PDI701 offset, the 301 s freeze or the warm stations | Only the data owners can confirm |
| A Finnish study reports weaknesses in the Utrecht filter ([Karhu et al.](https://doi.org/10.1002/gdj3.70039)) | We saw it second-hand only, and it concerns Finnish data. Read it before citing |
| No paper found measures how native defects distort scores in an injected sensor benchmark | Our paired runs could provide first evidence |

## Conclusion

The question "is this dataset clean?" has no useful answer here. The useful question is narrower: *could a native defect of the same family be mistaken for ours in this window?* It can be answered family by family. It also explains why a dataset can be good for spikes and unusable for whole-window bias.

Two actions would add the most. First, build the untouched twin and the "unresolved" class into the scoring before any large run. Second, check the SensorScope stations that Nguyen et al. left out. Stations 3, 8, 10 to 14, 25, 28, 31 and 32 show no long run of the fault code in our count. They may be better hosts than the faulty ten, but we have checked nothing else on them yet.
