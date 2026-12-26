# Unexplained jumps, splitting the series, and what earlier authors assumed

25 December 2026. Two questions: do we ruin the series if we cut at every suspicious place, and what did other authors assume about their data before injecting defects?

**Short answer.** An unexplained jump is not a proven defect, so it should stay in the series. Cutting at every one would destroy 42 to 48 % of the long windows on sunlight and solar power. We split around proven faults only, keep a list of the unexplained places, and never inject the same defect family on top of them. Interpolated values are never turned into gaps (section 3). Most earlier authors did much less: they called the original data normal and moved on.

## 1. What happens if we cut

We compared policies on the same series:

- **Cut at proven cells only:** flagged values, fault codes, values changed by the authors, interpolated seconds, logged maintenance.
- **Cut at everything unexplained too:** every isolated value, short run or lasting step found by our search.

| Data | One unexplained place per … samples | Typical block, proven only | Typical block, cut at all | 300-sample windows lost by cutting at all |
|---|---|---|---|---|
| Utrecht solar power, 175 systems | 181 | 542 | 253 | 42 % |
| Eye2Sky sunlight, 4 sensors | 94 | 524 | 274 | 48 % |
| Eye2Sky temperature | 5,931 | 109,560 | 13,934 | 2 % |
| Eye2Sky humidity | 7,411 | 10,794 | 5,860 | 2 % |
| Batch temperatures, 33 runs | 44,902 | 129 | 129 | 0 % |
| Batch pressures | 4,342 | 129 | 128 | 0 % |
| Batch flows | 776 | 105 | 97 | 50 % |
| Intel temperature, 10 motes | 999 | 98 | 96 | 8 % |
| SensorScope temperature, 9 nodes | 2,690 | 2,692 | 2,042 | 5 % |

Blocks and windows are counted in samples: 1 minute for Eye2Sky and Utrecht, 1 second for batch, about 30 seconds for Intel and 2 minutes for SensorScope. Utrecht and sunlight use daylight only, so a block can never be longer than one day. The typical block is the one that holds the median sample; with several series, it is the median over them.

**Suspicion is not the main cause of splitting in batch and Intel.**

- **Batch:** about one second in 75 was filled in by interpolation. The share differs by run: typically 1.3 %, but 8 to 11 % in three water-mixture runs (op004, op007, op010). Cutting there leaves blocks of about two minutes. For long defects, where those seconds can stay in with their value, blocks reach about 87 minutes and the temperature windows go from 280 to 6,500.
- **Intel:** radio packets were lost. Only motes 22, 23 and 45 have long blocks. No cleaning rule can change that.

## 2. Are the unexplained jumps real events?

We looked at other sensors at the same moment. "By chance" is the same test at a different time.

| Data | Jumps checked | Seen elsewhere | By chance | Reading |
|---|---|---|---|---|
| Eye2Sky temperature, lasting steps | 86 | 100 % | 35 % | Real weather |
| Eye2Sky sunlight (GHI) | 1,445 | 99 to 100 % | 20 to 24 % | Real clouds |
| Intel temperature, lasting steps | 105 | 100 % | 28 % | Real events in the room; typically all the other motes with data move too |
| SensorScope temperature, lasting steps | 21 | 95 % | 80 % | Suggests real events, but weak |
| Utrecht solar power | 548,641 | 99.8 % | 93 % | Real clouds: at the same moment, typically 79 to 87 % of the other systems jump too, against 20 to 23 % at the same time the next day |
| Batch | 484 | no better than chance for most groups | | The plant moves all the time, so this test cannot tell |

A jump that no other sensor sees is still **unknown**, not a defect. It may be local. Ni et al. (2009) say it plainly: without a model of the event, "it is impossible to determine whether anomalous behavior is a fault or an event without human intervention".

## 3. The rule we use

| Class | Examples | What we do |
|---|---|---|
| **Proven invalid** | Fault code −1.000, failed quality flag, value changed or repaired by hand, logged maintenance | Reject: split around it or leave the window out. Never a target, never scored |
| **Rebuilt** | Interpolated second in batch, interpolated cleaning minutes in Eye2Sky | Depends on the defect, see below. Never scored |
| **Native gap** | Eye2Sky code −999, lost Intel packets, empty Utrecht minutes | Keep as a gap, in its own mask, separate from the gaps we inject. No missingness is injected in Intel and Utrecht, where much is already missing ([page 06](06_defect_suitability_per_dataset.md)) |
| **Natural** | Clouds, humidity at 100 %, inverter clipping, gas bubbles | Keep. Inject that defect family somewhere else |
| **Unexplained** | Jumps nobody can explain, SensorScope nodes 15 and 20, the 39 held windows in Utrecht | Keep and list. Do not inject the same family on or next to them |

### Invalid and rebuilt values

**Correction, 25 December 2026.** An earlier version of this page said to set these values to missing. That was wrong. It contradicted the project's reconstruction policy (README, "Reconstruction policy: detection and mitigation"), and it would have created gaps that nobody labelled. In batch, a 300-second window would typically receive about four, and missing data is itself one of our defects.

| | Short defects: spike, glitch, burst, noise, flat lines, missing, timestamps | Long defects: drift, bias, scaling |
|---|---|---|
| **Rebuilt value** | Split around it, or leave the window out | Keep it, with its time and value, if its effect is shown to be small |
| **Invalid value** | Split or leave out | Split or leave out |
| **Native gap** | Split | Keep the gap and the time order |
| **Window list** | `exclusions_and_splits/short_*` | `exclusions_and_splits/long_*` |

- **Scoring.** Only recorded values that we changed are scored. A rebuilt value never is.
- **Provenance.** The positions of rebuilt values stay in the team's files and are not shown to the model.
- **Joining.** Two separate stretches are never joined.
- **Injecting across a rebuilt value.** Apply the drift, bias or scaling to every value in the interval, the rebuilt ones too. Otherwise the rebuilt value stays at the old level and looks like a spike. Example with a bias of +3: 20.0, 20.1, *20.2*, 20.3 becomes 23.0, 23.1, *23.2*, 23.3. The rebuilt value (in italics) is changed but not scored. Approved on 25 December 2026.

**Is the effect small?** We hid recorded values, rebuilt them by interpolation, and compared (`test_results/reconstruction_effect.csv`).

| Data | What was rebuilt | Change of the trend over 300 samples | Effect on short defects |
|---|---|---|---|
| Batch temperatures | One second in 75 | At most about 0.003 °C | Roughness about 1 % lower |
| Batch temperatures | One second in 10, as in the three worst runs | At most about 0.01 °C | Roughness about 7 % lower, so noise is already altered |
| Eye2Sky sunlight | One hole of 3 to 6 minutes | Typically below 0.2 W/m², at most about 10 | A single minute can be wrong by 400 to 550 W/m² on GHI, DNI and tilted sunlight |

"At most" is the 99th percentile. So keeping rebuilt values is acceptable for long defects here and not for short ones. The batch test has only 28 windows from 3 runs, because fully recorded stretches of 300 seconds are rare.

**Windows available**

| Data | Short list, 100 samples | Short list, 300 samples | Long list, 300 samples |
|---|---|---|---|
| Eye2Sky | 16,494 | 4,742 | 4,796 |
| Batch | 18,676 | 392 | 9,100 |
| Intel temperature | 593 | 138 | 138 |
| SensorScope temperature | 750 | 233 | 233 |
| Utrecht | 807,386 | 190,505 | 230,050 |

Counts add all channels of a dataset. Batch short defects therefore need windows of about 100 seconds.

### Unexplained places

- **There is enough room.** With this rule, 85 to 100 % of the 300-sample windows still offer 100 samples in a row that are at least 10 samples away from any unexplained place.
- **Scoring.** If the model flags a listed place, report it separately and do not count it as an error. If the listed place is of the injected family, use another window.
- **The untouched window** is also shown to the model, so we can see what it flags before any injection.

The [keep/drop list](defect_suitability/keep_drop_list.csv) now has a `basis` column with these classes. In the long lists, a hole of up to 10 samples does not split a stretch; that limit is our choice, and a longer hole starts a new stretch. The listed places are in `exclusions_and_splits/unexplained_places_*.csv` (team only). The older `*_segments.csv` files use stricter cutting and are kept because earlier results were computed on them.

## 4. What earlier authors assumed about the data

From 14 papers that inject drift and other papers that inject other defects. This is a sample we found, not a full review.

| Assumption | Who | In their words | Weakness |
|---|---|---|---|
| **"It is normal because we say so"** | [Haldimann 2019](https://arxiv.org/pdf/1909.02449), petrochemical plant; [Dahiya 2026](https://arxiv.org/pdf/2610.21188), diesel engine; [Fu 2024](https://arxiv.org/pdf/2403.16153), wind turbine | "Our working hypothesis is that only sensors measurements in the normal state are available"; "Their original recorded values are treated as healthy" | A normal process does not mean a correct sensor |
| **"Someone who knows says it is normal"** | [FADED 2024](https://ewsn.org/file-repository/ewsn2024/ewsn24-final89.pdf), building | "suggested as normal by the facility manager" | Not checked defect by defect |
| **"New sensors have not drifted yet"** | [Takruri 2009](https://opus.lib.uts.edu.au/bitstream/10453/30253/8/02Whole.pdf), on our Intel data; [PRNet 2017](https://arxiv.org/pdf/1707.03682) | "We assume that this data is void of any drift ... sensors are usually calibrated before deployment" | Takruri did not verify it. PRNet did, on its own testbed |
| **"It looks clean"** | [de Bruijn 2016](https://www.scitepress.org/Papers/2016/56379/56379.pdf), on our Intel and SensorScope data; [Sharma 2010](https://doi.org/10.1145/1754414.1754419) | "still not entirely guaranteed to be free of all faulty readings" | The eye misses drift, bias and small noise |
| **"A twin or reference tells us"** | [WONS 2024](https://dl.ifip.org/db/conf/wons/wons2024/1570970228.pdf), reference device; [Bradl 2026](https://papers.phmsociety.org/index.php/phme/article/download/4977/2887), twin solar plant | The twin "is assumed to represent fault-free operation" | Strongest, but rare. Bradl's twin is itself assumed healthy |
| **"We do not know"** | [Boechat 2012](https://skoge.folk.ntnu.no/prost/proceedings/offshore-control-2012/papers/0037.pdf), oil wells; [Gupchup](https://arxiv.org/pdf/1902.03492), soil sensors | "It is not known if the data set includes some faulty data"; "we do not know which actual sensor readings are faulty" | Honest, but Boechat still scores "considering the original data as error free" |
| **"It does not matter, we measure the change"** | [TS-Fault 2026](https://arxiv.org/pdf/2606.18539), [SensorFault-Bench 2026](https://arxiv.org/pdf/2605.10822) | "A pair is a clean context X and its faulted counterpart" | Fits a comparison before and after. It does not prove the original is clean |

**Assumptions they made while injecting**

- **Everything not injected is normal.** [Goswami 2023](https://arxiv.org/pdf/2210.01078) labels it "(pseudo-)negative"; Noshad 2019 simply calls it "normal". A native defect or event then counts against the model.
- **A simple formula stands for the real defect.** TS-Fault admits its faults "are constructed, not harvested from incident logs".
- **The start of a defect is often drawn at random.** Goswami disagrees: "Natural anomalies do not occur randomly", so it starts them at the beginning of a cycle.

**What they did with suspicious parts**

- **de Bruijn** stopped each SensorScope series before its first long fault, and repaired short faults by interpolation.
- **Boechat** left visible zeros in.
- **Bradl** injected only where nothing was already labelled as anomalous. This is closest to our rule.
- **Gupchup** scored real rain events separately, using a weather station.

We found no paper that cuts a series at every unexplained jump.

## 5. What we can write in the report

> We do not claim that the original data are free of defects. We split around, or left out, places with positive evidence of a fault or alteration. Values interpolated by the publisher were kept only for long defects, where we measured their effect, and were never scored. Unexplained changes were kept and listed, and no defect of the same family was injected on or next to them. Each label describes the change we made to the recorded data. Every window was also evaluated untouched.

Use it only once the rule has been approved and the untouched windows have been run.

## Limits

- Our search sees only jumps above 10 times the usual step, so small native defects are not listed.
- It does not see slow drift. The separate comparison between sensors covers that, where one exists.
- In Utrecht, neighbouring systems jump at similar times because the same clouds pass. This shows most jumps are real, not that every one is.
- The share of windows with enough room was computed with a slightly looser rule, before invalid values split a stretch.

Scripts: `scripts/make_windows.py`, `native_11_reconstruction_effect.py`, `native_06_fragmentation.py`, `native_07_seen_elsewhere.py`, `make_fragmentation_summary.py`. Paper details and page numbers: [injection_baseline_justification.md](research_notes/Dataset%20screening%20evidence/injection_baseline_justification.md).
