# Team decisions for Phase 1 (real data, injected defects)

State on 27 December 2026. This page separates what the team decided, what is only suggested, and what is still open.

**Changed since 26 December:** no more "one defect per window"; windows are cut without using defect positions; a training set is needed; new open questions on how a drift ends and on splitting at missing values (section 3). Where another file of this folder says otherwise, this page is right.

## 1. Decided

### Method

| Topic | Decision |
|---|---|
| Reference document | `Taxonomy_and_Injection_Protocol.pdf` governs. Later team decisions override it where they differ |
| How to judge a dataset | By the definitions and formulas of the taxonomy, not by parameter values or by the unfinished injector. The "From the literature" paragraphs are ignored |
| Defects per window | No fixed number. Windows are cut without knowing where the defects are, so a window may hold none, one, several or only part of one |
| What we claim | We do not claim that the data are clean, only that we know exactly what we changed |
| Coverage | Every major defect (spike, glitch, burst, bias, drift, scaling, noise, flat line) is tested on more than one dataset |
| Using part of a dataset | Allowed. Doubtful parts can be left out |
| Original files | Never modified |
| Data sets | Three: training (needed to fine-tune an LLM), validation and test. The test set must represent the other two, so every dataset appears in all three. The current files still have only development and test |

### Flat-line defects

| Defect | Meaning |
|---|---|
| 1. Stuck | A **normal** value is held |
| 2. Hard-over | An **abnormal** value is held: it lies outside the statistical range, global or local |
| 3. Saturation (clipping) | The signal is cut at the sensor's limit |

The statistical range is the one of the protocol (section 3.4): the Tukey fences, computed on the whole series (global) or around the point (local). No physical limit is needed for a hard-over.

Beyond its limit, a sensor may either clip the value or record nothing. Both are possible.

### Defect or not?

| Case | Decision |
|---|---|
| Real behaviour, such as a cloud | Not a defect |
| A jump nobody can explain | Not a defect. It stays in the series and is listed. The series is not cut there |

### Values that are not normal recorded readings

| Kind of value | Short defects: spike, glitch, burst, noise, flat lines | Drift, bias, scaling |
|---|---|---|
| Interpolated or rebuilt | Split around it or leave that part out | Keep it if its effect is shown to be small |
| Invalid (fault code, failed check, hand repair) | Split or leave out | Split or leave out |
| Already missing | Open question, see section 3 | Open question, see section 3 |

- Interpolated and invalid values are **never** turned into missing values.
- Drift, bias and scaling apply to every value in the interval, interpolated ones included.
- An interpolated value is never scored, because its true value was never measured.
- Separate stretches are never joined.

### Size and length of the injected defects

| Topic | Decision |
|---|---|
| Strength and length | Both follow the chosen severity. Each can also be set alone, depending on the experiment |
| Values below zero after a bias, such as negative sunlight | Kept. A real bias can cause them |

Ranges per defect: [severity, strength and length](../defect_injection/docs/prepared_data_features.md#severity-strength-and-length).

### Missing values and duplicates

| Topic | Decision |
|---|---|
| Gaps already in the data | Noted as natural missing values, with their start, end and length, so they are never confused with gaps we inject. Treated as missing completely at random (MCAR), unless we find a clear relationship with a measured variable. Whether they split the series is open, see section 3 |
| Relationships checked so far | None found. Intel: temperature, light, humidity, battery voltage. SensorScope: temperature, humidity. Utrecht: sunlight. Eye2Sky and batch: not checked |
| Datasets with many gaps | No missingness is injected |
| Finding missing values and duplicate timestamps | A Python rule does it, not the LLM |
| Role of the LLM for missing values | Classification only: MCAR, MAR or MNAR. Python gives it the gap positions |
| MAR | Show the variable that causes the gaps, such as battery voltage. This is an example, not a strict rule |
| MNAR | Set a sensor limit, tell the LLM, and remove the values beyond it. Also an example |
| If MAR, MNAR or time defects are not possible | Use MCAR with varied patterns |

### Order of work: inject first, cut into windows later

**Choose segments → inject → save the start and end time of each defect → cut into windows → LLM.**

- A **segment** is a long piece of good data where defects are injected. Segments are chosen once.
- **Windowing** is how segments are cut before they are shown to the LLM. It can change later without injecting again.
- The first windowing is only a baseline: 300 readings, no overlap. Other strategies are tested later: other lengths, overlap, one window per day or run, wide view then zoom.
- All strategies are compared on the same injected data, using validation data only. Test data are used once, at the end.
- Defect sizes use a fixed reference length, not the length of the LLM's window.
- **Windows are cut blindly**, as they would be on new data. Defect positions are never used to place, choose or reject a window.
- After cutting, a script compares the saved defect times with each window to get the correct answer: which defects are in it, and which part of each. This is used for scoring only.
- If only part of a defect is in the window, that part is the correct answer. Results can then be reported by how much of the defect was visible.

This agrees with the protocol, section 3.5: "Long series first, windows second."

### What the LLM sees

- Neighbouring or related sensors, whenever they exist, in **every** window, because we act as if we do not know whether or where there is a defect. Drift, bias and scaling depend on them most.
- All useful context, except the answers: no labels, marks, quality flags or lists of suspicious places.

**What "neighbour" means:** another sensor that normally moves together with the one being checked. It can measure the same thing in another place, or be another channel of the same system.

| Dataset | Neighbour used |
|---|---|
| Eye2Sky | Same quantity at the second station |
| Utrecht | Power of the three solar systems that follow it best |
| Intel, SensorScope | Temperature at two other nodes |
| Batch | Two other temperatures in the same run |

### Work already approved

- Step 1, preparing the data: done, see [data_for_injection/](data_for_injection/README.md). The team still has to review the plots.
- The list of segments: a first version exists, but it **will change** (missing values and the three sets, see section 3). Do not inject into it on a large scale. Its current rules: [SEGMENT_RULES.md](data_for_injection/SEGMENT_RULES.md).
- Sharing: only the prepared data are pushed, never the originals.

## 2. Suggested, not confirmed yet

| Suggestion | Why |
|---|---|
| Count Utrecht as a dataset with many gaps, like Intel, so inject no missingness there | A typical system misses about 11 % of its daylight minutes |
| In Utrecht, use only windows with at most 5 % missing | About 8 % of the long windows have more than 10 % missing, almost all in 2016 |
| Use Utrecht ID001 for development only | It stopped recording in November 2015, before the test period. Until this is confirmed, it has no segment |
| Keep three strange jumps in SensorScope (nodes 15 and 29) and inject no similar defect on them | They are not proven faults |
| Require a neighbour only for drift, scaling (except in batch) and a bias that covers everything shown. Other defects can use any segment | Without a neighbour, these defects can look like normal behaviour. A spike or a stuck value can be seen without one |
| Keep whole operating points (batch), systems (Utrecht) or blocks of time (Eye2Sky, Intel, SensorScope) in one set. Give the three sets similar shares of sensors, defect types and severities | The same piece of data must never be in two sets, and the sets must be comparable |
| Give MCAR, MAR and MNAR windows the same information and similar gaps | Otherwise the LLM could guess the class without reasoning |
| Also run the LLM on the untouched copy of each window | It shows what the LLM reports when we injected nothing |

## 3. Still open

- **Overlapping defects.** The idea is to allow one short defect (spike, glitch) inside one long defect (drift, bias, scaling), and never two short ones on top of each other. To be discussed by the two team members before the full injection.
- **Number of defects per series**, and how much of the data stays without any injected defect.
- **Sizes of the training, validation and test sets.** Suggestion: 70 %, 15 % and 15 %.

### How should a drift end?

| Option | What happens |
|---|---|
| A. No repair | The error grows until the end of the series |
| B. Repair | Someone cleans, recalibrates or replaces the sensor. The error drops to zero at once, usually after a gap |
| C. Both | Some drifts end like A, others like B |

**The gap in option B.** The sensor normally records nothing while it is being repaired, so the drift should not simply jump back to normal between two readings. The number of missing readings depends on the sampling period:

missing readings ≈ repair time ÷ time between readings

| Repair time | One reading per second | One per 31 seconds | One per minute | One per 2 minutes | One per hour |
|---|---|---|---|---|---|
| 10 minutes | 600 | 19 | 10 | 5 | 0 or 1 |
| 1 hour | 3,600 | 116 | 60 | 30 | 0 or 1 |

A drop without a gap is realistic only if the repair is shorter than the time between two readings, or if the sensor is corrected without being stopped.

**Is a repair realistic in our data?** It depends on how long the series is.

| Dataset | Time between readings | Length of a series | Repair inside it |
|---|---|---|---|
| Eye2Sky | 1 minute | A year. Segments: up to 13 days for temperature, one day at most for sunlight | Realistic for temperature. For sunlight, between two days, not inside a segment |
| SensorScope | 2 minutes | Days to weeks | Possible but rare: the site is a mountain pass |
| Utrecht | 1 minute | Years, but a segment is one day at most | Between two days, not inside a segment |
| Intel | 31 seconds | A few days | Unlikely |
| Batch | 1 second | Minutes to hours | Practically never during a run |

**To decide:** A, B or C; for B, which datasets and which repair times. The gap would be created by us and saved as part of the repair. It would not count as random missingness (MCAR), because the repair causes it. The injector does not do option B yet.

### How do we deal with values already missing: split the series there or not?

| Option | Good side | Bad side |
|---|---|---|
| A. Never split. Keep every gap and note it as a natural missing value | Closest to real data. Series stay long | A window may contain a very long gap, or almost no readings |
| B. Split only at very long gaps. Keep and note the others | Series stay long, and readings far apart in time are not treated as continuous | A limit must be chosen |
| C. Split at every gap | Every piece is complete | Many small blocks, too short for long defects. Easier than real data |

Whatever the option:

- Missing values are not filled in, and pieces separated by a split are never joined as if they were continuous.
- A defect that changes values is placed only on readings that exist.

**Suggestion:** A or B. If B, the limit should be large, such as 120 or 360 readings, or a time chosen per dataset.

The current segment files follow neither A nor B. They were made earlier with small limits the team never agreed on: 10 missing readings in Eye2Sky, Utrecht and batch, a pause of 150 seconds in Intel (about 5 readings) and of 300 seconds in SensorScope (2 to 3 readings). In Eye2Sky, Utrecht and batch, the segments for short defects are split at every gap.

Number of existing gaps longer than each limit:

| Dataset | All gaps | More than 10 readings | More than 60 | More than 120 | More than 360 |
|---|---|---|---|---|---|
| Utrecht (43 systems, daytime) | 442,128 | 34,926 | 9,562 | 7,217 | 2,964 |
| Intel | 39,952 | 686 | 72 | 1 | 1 |
| SensorScope | 249 | 18 | 0 | 0 | 0 |
| Eye2Sky temperature | 9 | 5 | 5 | 4 | 1 |

**To decide:** A, B or C, and the limit if B.

## 4. Not allowed without a new approval

- Injecting defects on a large scale
- Changing the protocol PDF

## 5. Next steps

1. Review the plots and confirm section 2.
2. Update the prepared data to match this page: rebuild the segments once the missing-value question is decided, make a list of the natural gaps, make the three sets, and let the injector accept gaps for short defects if needed.
3. Choose which segments receive which defect, and fix the reference length.
4. Complete the injector: done on 26 December 2026, see [what was added](../defect_injection/docs/prepared_data_features.md). Its last table lists the choices to confirm.
5. Run a small pilot with the baseline windowing.
6. Run the full injection, only if the pilot looks right.
7. Compare windowing strategies.

Details: [verdict per dataset and defect](06_defect_suitability_per_dataset.md), [splitting rule and invalid values](07_splitting_and_assumptions.md), [prepared data](data_for_injection/README.md).
