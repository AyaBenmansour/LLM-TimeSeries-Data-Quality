# Team decisions for Phase 1 (real data, injected defects)

State on 26 December 2026. This page separates what the team decided, what is only suggested, and what is still open.

## 1. Decided

### Method

| Topic | Decision |
|---|---|
| Reference document | `Taxonomy_and_Injection_Protocol.pdf` governs. Later team decisions override it where they differ |
| How to judge a dataset | By the definitions and formulas of the taxonomy, not by parameter values or by the unfinished injector. The "From the literature" paragraphs are ignored |
| Defects per window | One |
| What we claim | We do not claim that the data are clean, only that we know exactly what we changed |
| Coverage | Every major defect (spike, glitch, burst, bias, drift, scaling, noise, flat line) is tested on more than one dataset |
| Using part of a dataset | Allowed. Doubtful parts can be left out |
| Original files | Never modified |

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
| Interpolated or rebuilt | Split around it or leave the window out | Keep it if its effect is shown to be small |
| Invalid (fault code, failed check, hand repair) | Split or leave out | Split or leave out |
| Already missing | Split | Stays a gap |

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
| Gaps already in the data | Kept, and treated as missing completely at random (MCAR). This is an assumption |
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
- All strategies are compared on the same injected data, using development data only. Test data are used once, at the end.
- Defect sizes use a fixed reference length, not the length of the LLM's window.

This agrees with the protocol, section 3.5: "Long series first, windows second."

### What the LLM sees

- Neighbouring or related sensors, in **every** window, because we act as if we do not know whether or where there is a defect. Drift, bias and scaling depend on them most.
- All useful context, except the answers: no labels, marks, quality flags or lists of suspicious places.

### Work already approved

- Step 1, preparing the data: done, see [data_for_injection/](data_for_injection/README.md). The team still has to review the plots.
- The list of segments: done. Rules per dataset: [SEGMENT_RULES.md](data_for_injection/SEGMENT_RULES.md).
- Sharing: only the prepared data are pushed, never the originals.

## 2. Suggested, not confirmed yet

| Suggestion | Why |
|---|---|
| Count Utrecht as a dataset with many gaps, like Intel, so inject no missingness there | A typical system misses about 11 % of its daylight minutes |
| In Utrecht, use only windows with at most 5 % missing | About 8 % of the long windows have more than 10 % missing, almost all in 2016 |
| Use Utrecht ID001 for development only | It stopped recording in November 2015, before the test period. Until this is confirmed, it has no segment |
| Keep three strange jumps in SensorScope (nodes 15 and 29) and inject no similar defect on them | They are not proven faults |
| Use only segments whose neighbour is present, for all defects | It follows from showing neighbours in every window. The list already requires it for drift, and for scaling except in batch |
| Let a drift grow until the end of the series, without returning to zero | A sensor that drifts does not repair itself |
| Give MCAR, MAR and MNAR windows the same information and similar gaps | Otherwise the LLM could guess the class without reasoning |
| Also run the LLM on the untouched copy of each window | It shows what the LLM reports when we injected nothing |

## 3. Still open

- **Defects cut by a window border.** If a window holds only the first minutes of a drift, must the LLM find it? The protocol already records how much of the defect each window holds. A minimum still has to be chosen, together with the baseline.
- **Distance between defects.** To keep one defect per window with every strategy, two defects in a segment must be further apart than the longest window we want to test. That length has to be fixed before injection.
- **Two defects in one window?** The idea is one long defect (drift, bias, scaling) with one short defect inside it. To be discussed by the two team members. Until then: one defect. This must be settled before the full injection.

## 4. Not allowed without a new approval

- Injecting defects on a large scale
- Changing the protocol PDF

## 5. Next steps

1. Review the plots and confirm section 2.
2. Choose which segments receive which defect, and fix the reference length.
3. Complete the injector: done on 26 December 2026, see [what was added](../defect_injection/docs/prepared_data_features.md). Its last table lists the choices to confirm.
4. Run a small pilot with the baseline windowing.
5. Run the full injection, only if the pilot looks right.
6. Compare windowing strategies.

Details: [verdict per dataset and defect](06_defect_suitability_per_dataset.md), [splitting rule and invalid values](07_splitting_and_assumptions.md), [prepared data](data_for_injection/README.md).
