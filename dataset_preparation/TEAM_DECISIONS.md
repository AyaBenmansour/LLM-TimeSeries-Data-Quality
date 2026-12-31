# Team decisions for Phase 1 (real data, injected defects)

> **Implementation status, 30 December 2026:** the raw rebuild and train-only pilot are complete. See [verified results](reports/PHASE1_REBUILD_AND_PILOT.md). The gap limits are experimental and have not been ratified as scientific thresholds. Six independent train blocks per pilot target provided calibration; validation and test remain untouched. No native defect was newly labelled from pattern suspicion.


State updated 29 December 2026 after the checker/injection review. This page separates what the team decided, what is only suggested, and what is still open.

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
| Data sets | Three: training (needed to fine-tune an LLM), validation and test. The test set must represent the other two, so every dataset appears in all three. The original snapshot still has development/test; separate pilot lists now use three groups |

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
| Real behaviour, such as a cloud | Genuine event when independently established; ordinary valid measurements are normal. |
| A confirmed defect | Supported by publisher/log/paper or a deterministic structural violation; generated defects have injection ground truth. |
| A jump nobody can explain | Unknown, not confirmed normal or defective. Preserve it and report it; do not cut solely because of it |

### Values that are not normal recorded readings

| Kind of value | Short defects: spike, glitch, burst, noise, flat lines | Drift, bias, scaling |
|---|---|---|
| Interpolated or rebuilt | Do not inject a short defect on it; no need to cut a whole region | Keep it and modify its available reconstructed value; do not score it |
| Invalid (fault code, failed check, hand repair) | Do not modify a confirmed invalid value or sentinel | May cross the interval; invalid values remain unavailable; no repair score |
| Already missing | Do not inject on an already missing reading | May cross gaps while leaving them missing |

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
| Gaps already in the data | Noted as natural missing values, with their start, end and length, so they are never confused with gaps we inject. Mechanism unknown unless independent evidence supports MCAR, MAR or MNAR. Expected non-recording is a genuine operational event, not an injected defect. Small gaps remain in regions; final large-gap thresholds are dataset-specific and open |
| Relationships checked so far | None found. Intel: temperature, light, humidity, battery voltage. SensorScope: temperature, humidity. Utrecht: sunlight. Eye2Sky and batch: not checked |
| Datasets with many gaps | Defer additional missingness in the first pilot when suitable support is scarce; not a universal prohibition. Existing gaps never count toward the injected rate. |
| Finding missing values and duplicate timestamps | A Python rule does it, not the LLM |
| Role of the LLM for missing values | Classification only: MCAR, MAR or MNAR. Python gives it the gap positions |
| MAR | Show the variable that causes the gaps, such as battery voltage. This is an example, not a strict rule |
| MNAR | Use a soft probabilistic dependency on the latent target value. Hardware limits are examples only, not required, and must not be invented |
| If MAR, MNAR or time defects are not possible | Use MCAR with varied patterns |

### Order of work: inject first, cut into windows later

**Choose segments → inject → save the start and end time of each defect → cut into windows → LLM.**

- A **segment** is a screened observation region where defects may be injected. It is not proven defect-free; gaps and genuine events may exist. Segments are selected before synthetic injection.
- **Windowing** is how segments are cut before they are shown to the LLM. It can change later without injecting again.
- The first windowing is only a baseline: 300 readings, no overlap. Other strategies are tested later: other lengths, overlap, one window per day or run, wide view then zoom.
- All strategies are compared on the same injected data, using validation data only. Test data are used once, at the end.
- Defect sizes use a fixed reference length, not the length of the LLM's window.
- Run the LLM on the untouched copy as well as its synthetically changed copy; compare on identical coordinates. Native look-alikes are not automatically labelled defects.
- **Windows are cut blindly**, as they would be on new data. Defect positions are never used to place, choose or reject a window.
- After cutting, a script compares the saved defect times with each window to get the correct answer: which defects are in it, and which part of each. This is used for scoring only.
- If only part of a defect is in the window, that part is the correct answer. Results can then be reported by how much of the defect was visible.

This agrees with the protocol, section 3.5: "Long series first, windows second."

### What the LLM sees

- At most two neighbouring or related sensors initially, whenever they exist, in **every** window, because we act as if we do not know whether or where there is a defect. Drift, bias and scaling depend on them most.
- All useful context, except the answers: no labels, marks, quality flags or lists of suspicious places.

**What "neighbour" means:** another sensor that normally moves together with the one being checked. It can measure the same thing in another place, or be another channel of the same system.

| Dataset | Neighbour used |
|---|---|
| Eye2Sky | Same quantity at the second station |
| Utrecht | At most two power companions, same partition for the pilot; validate selection on training data only |
| Intel, SensorScope | Temperature at two other nodes |
| Batch | Two other temperatures in the same run |

### Work already approved

- Step 1, preparing the data: done, see [data_for_injection/](data_for_injection/README.md). The team still has to review the plots.
- The original segment lists are preserved. New pilot lists regroup their existing candidate regions into three splits; raw preparation must be rebuilt from the revised checker before a full benchmark. Do not inject into either on a large scale yet. Its current rules: [SEGMENT_RULES.md](data_for_injection/SEGMENT_RULES.md).
- Sharing: raw archives are shared separately on the raw-datasets branch; prepared snapshots are separate.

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


## 3. Still open

- **Overlapping synthetic defects:** no overlap in the first pilot. Later experiments may test realistic overlap; native missingness/interpolation does not forbid long defects.
- **Number of defects per series:** short and long rates must be separate. Pilot 3 examples per feasible defect/severity (0.2, 0.5, 0.8) per initial dataset target; independent copies. For corpus-scale trials, a proposed combined long-support ceiling of 15% of available observation slots is configurable, not a fixed team decision.
- **Pilot split target:** 70 %, 15 % and 15 % by indivisible groups; approximate due to group sizes and held-out events. A draft allocation exists in `exclusions_and_splits/pilot_splits.csv`; the old prepared snapshot has not been regenerated.

### How should a drift end?

| Option | What happens |
|---|---|
| A. No repair | The error grows until the end of the series |
| B. Repair | Someone cleans, recalibrates or replaces the sensor. The error drops to zero at once, usually after a gap |
| C. Both | Some drifts end like A, others like B |

**The gap in option B.** The sensor normally records nothing while it is being repaired, so the drift should not simply jump back to normal between two readings. The number of missing readings depends on the sampling period:

missing readings ≈ repair time ÷ time between readings

| Repair time | One reading per second | One per 30 seconds | One per minute | One per 2 minutes | One per hour |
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
| Intel | 30 seconds | A few days | Unlikely |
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

**Updated:** A/B, never split by small gaps by default. Dataset-specific large-gap thresholds remain to validate; checker defaults to reporting and preserving gaps, with optional max_gap independently of later window length.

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


## Follow-up injection review (pending implementation)

- Aya agrees that glitch eligibility should require the original measurement
  inside both local and global statistical intervals, and the injected measurement
  outside the local interval but inside the global interval. This is an injection
  eligibility condition, never a native defect label.
- Review burst/noise duration boundaries and all duration choices per dataset
  and channel; the current 20-reading guard is a pilot convention, not a
  scientific distinction. No new numerical thresholds approved yet.
- Scaling review (Aya): the current mean-centred gain changes peaks and valleys
  in opposite directions around the segment mean. Keep this as an open taxonomy
  question: contrast mean-centred amplitude distortion with a physical gain
  error around zero or a documented calibration baseline. Do not silently
  replace the existing scaling equation before team discussion.
- Saturation review (Aya): do not represent a training-data quantile as an
  actual hardware clipping limit. Review documented sensor/measurement limits
  and feasible supports; separately label any deliberately artificial clipping
  scenario. No replacement cap values approved yet.
- Long-defect review (Aya): retain persistent, temporary/recovering and
  pre-existing scenarios; persistent defects require a minimum elapsed-time
  duration. Review amplitude and duration per dataset/channel independently of
  evaluation-window length. Retain the drift-to-bias scenario with separate
  linked phases. Exact durations and magnitude ranges remain open.
- Aya rejects a universal 20-reading burst/noise separation. Distinguish the
  error profiles and acknowledge ambiguous realizations; any numerical sample
  minimum for estimating noise is separate from the taxonomy.
- Drift rate calibration (Aya): prefer documented failure rates when available;
  otherwise allow explicitly justified approximate rates based on sensor context,
  related evidence or training-only comparative analysis. Record assumptions,
  units, sources and uncertainty; never present estimates as certified hardware
  limits. Apply rate constraints to linear and nonlinear drift; for exponent p,
  distinguish average rate (final magnitude / ramp duration) from instantaneous
  rate, which reaches p times the average at ramp end for p >= 1. Numerical
  ranges are still open; no injector change is approved by this note alone.
- 31 December 2026: Aya approved generalizing the rate-based drift equation.
  Implemented opt-in `average_rate` with an explicit `rate_time_unit`, arbitrary
  exponent >= 1, and optional `max_instantaneous_rate`. Existing robust-scale
  mode remains the default until evidence-based rate ranges are selected.
  For unresolved rate-based drift, the full actual growing interval determines
  the final offset; hold/recovery behaviours remain distinct. No new pilot or
  dataset-specific thresholds have been generated or approved.
- Timestamp-shift review (31 December 2026, Aya): consider three onset/persistence
  scenarios: a pre-existing clock offset, a clock step beginning during recording
  and persisting, and a temporary step followed by correction. Both manual and
  automatic correction can occur without interrupting acquisition; a logger
  shutdown/restart or maintenance may instead cause a recording gap. Model these
  as recovery without interruption and recovery with interruption, separately.
  Preserve measurement identities and link any deliberately injected recovery gap
  to the clock episode; do not automatically label it MCAR. Forward steps can
  leave apparent missing timestamps, and backward steps can create repeated times
  or reversals; such consequences are not automatically invalid. Dataset-specific
  feasible causes, offset magnitudes, recovery lengths and collision policies are
  still open. No timestamp injector changes made by this note.
- Duplicate review (Aya): add conflicting duplicate timestamps (same recorded
  timestamp, different measurement values) as a separate synthetic variant,
  in addition to exact and near duplicates. Such conflicts occur in the project
  data. Preserve both record identities and original-value provenance; do not
  silently aggregate or choose the correct record for the LLM. Define the
  corruption mechanism, severity and mitigation scoring before implementation.
  This is an approved direction, not yet an implemented generator.
- Fixed timestamp shift (Aya): make the half-step component optional rather
  than mandatory. Include integer multiples of the nominal sampling interval
  as well as fractional shifts, so realistic ambiguity with missing readings
  and repeated timestamps is preserved. The existing fractional_offset setting
  supports this; the pilot variant selection remains to be updated.
- Fixed timestamp shift (Aya): reject the taxonomy's cap of 10% of the shortest
  evaluation window. Choose offset magnitudes from acquisition context and
  justified experimental ranges, independently of windowing. The cap was not
  implemented; this is an approved protocol revision for team review, not an
  edit to the original taxonomy PDF.
- Timestamp validation (Aya): do not systematically reject duplicates or
  chronological reversals caused by realistic clock-step scenarios. Permit and
  record these consequences explicitly when the selected failure mechanism
  warrants them; retain record order/provenance for scoring and mitigation.
  Keep strict no-collision/no-reorder constraints for scenarios that are meant
  to preserve chronology, such as bounded jitter. Update the pilot selection
  and validator policy later; no code change made by this note.
- Native temporal symptoms versus causes (Aya): the checker reports observable
  structural facts (explicit missing value, absent expected timestamp/temporal
  gap, repeated timestamp, chronological reversal) without automatically
  inferring a lost measurement, clock shift, retransmission or other mechanism.
  Keep raw data unchanged. In prepared data, remove an exact copy only when
  redundancy is established, preserve conflicting record identities and mark
  the moment ambiguous, keep gaps unfilled, and preserve both clock periods
  when separating unresolved reversals. Attribute causes only with sufficient
  external/contextual evidence. For synthetic injection, store the known
  generating defect and its observable consequences separately; evaluate
  symptom detection and causal classification separately where appropriate.

### Consolidated timestamp constraint audit (2026-12-31)

See [Timestamp injection — taxonomy constraint review](reports/TIMESTAMP_CONSTRAINT_REVIEW.md)
for the implementation status of each section 4.12 constraint, approved
revisions, remaining implementation tasks, and proposals awaiting team review.
In particular: optional half-steps, no evaluation-window offset cap,
scenario-specific treatment of collisions/reversals, conflicting duplicates,
and separation of observed symptoms from generating causes. The additional
recommendations on irregular-gap P95, jitter IQR, clock-drift duration,
near-duplicate encoding and DST applicability are documented as proposals,
not settled team decisions. No injector or taxonomy changes are implied by
this documentation update.

### Consolidated injection fixes review (2026-12-31)

See [Injection framework: fixes, open decisions and next pilot](reports/INJECTION_FIXES_REVIEW.md).
It records the current missingness algorithms, exact-count pilot evidence,
taxonomy pattern coverage, severity coupling and proposed independent controls,
the remaining value/timestamp fixes and a prioritized implementation plan.
The additional missingness and severity proposals remain pending team review;
no new injector behavior is approved or implemented by this note alone.

### Severity assessment and aggregation (Aya; proposal for discussion)

- Use five ordered severity categories for the LLM: very low, low, moderate,
  high, very high. `Not applicable` (axis does not apply) and `Undetermined`
  (insufficient evidence) are separate statuses, not severity levels.
- Assess magnitude and temporal extent separately per detected defect. Store
  realized numerical effects privately and define channel/defect-specific
  category boundaries before evaluation; do not equate the injection knob
  with a validated severity label. Extent may instead be affected share or
  spatial scope when elapsed duration is not the appropriate measure.
- Aya proposed the maximum rule: overall severity = max(magnitude tier,
  extent tier). It is coherent as a worst-dimension triage convention, but
  does not represent cumulative impact, and cannot be scored independently
  of its inputs. Recommendation: omit overall severity from the primary LLM
  evaluation; if the team needs a summary, compute the maximum mechanically
  from the two applicable categories, naming it worst-axis severity, not
  overall physical impact. Never map undetermined to a low severity.
- Keep the existing three pilot parameter levels (0.2, 0.5, 0.8) until the
  team approves a five-tier calibration; five output categories do not by
  themselves establish five distinct ground-truth severity levels.

**Simplification (Aya):** do not combine magnitude and extent for the core
benchmark. Retain separate applicable axes, with five ordered categories as
the proposed output scale. No full factorial severity experiment, physical
impact aggregation, or overall severity prediction is required. Keep the
existing pilot levels and vary magnitude/duration independently where useful;
do not regenerate the pilot merely to populate all five categories. Before
scoring, define simple defect-specific category boundaries in the realized
parameter (using the chosen injection range as an explicitly experimental
reference, not a physical severity standard). Report exact categorical
accuracy and mean absolute ordinal error per applicable axis; report unknown
or undetermined separately. The maximum rule remains a discarded core
evaluation option, not a required output. Prioritize detector/localization
and mitigation development over elaborate severity calibration. No code
change is implied by this decision note.

**Severity example accepted for methodology (Aya):** for each applicable
dimension, divide the selected defect/channel-specific experimental parameter
range into five ordered bands (initially equal-width in the chosen parameter
scale). Assign shared internal boundaries to the higher band; include the
upper endpoint in the last band. Record target and realized numerical effects,
and derive reference categories from the realized effects, not solely the
requested injection knob. For example, an illustrative temperature bias range
of 0.5–3 °C and duration range of 1–11 h gives a 2.3 °C bias lasting 4 h the
labels High magnitude and Low extent. A prediction of Moderate magnitude and
Low extent has one correct category out of two, and a mean ordinal error of
0.5. The LLM receives neither the reference labels nor the injected parameters;
it needs a consistent definition/rubric for the severity categories. These
example ranges are not approved sensor bounds. Evaluate axes separately,
exclude non-applicable axes and report undetermined predictions separately
without silently dropping them from coverage. No aggregate severity label.

### Final injection discussion — missingness and synthetic context (Aya)

- Approved: separate missingness rate (new losses / eligible measured
  observations) from individual block duration; vary them independently.
  Choose block durations using elapsed acquisition time and the dataset's
  expected sampling schedule, not the number of readings alone. A 20-slot
  outage is approximately 20 s in Batch but 40 min in SensorScope. Do not
  enforce a universal gap duration or alter a sampled mechanism-dependent
  mask merely to meet an incompatible rate.
- Approved: meaningful simulated context may be created for **any** defect
  family or scenario that genuinely requires contextual information, not
  only missingness or clock errors. Examples include a plausible observed
  reference sensor, synthetic maintenance or acquisition logs, a simulated
  calibrated reference, or a realistic acquisition/operating regime. Use
  mechanism-consistent, unit-consistent and temporally aligned evidence;
  distinguish simulated evidence from real publisher documentation in
  private provenance. Do not falsely attribute fabricated events to the
  original dataset. Do not expose injection parameters, labels, or a clean
  target copy as ordinary context. Separate realistic simulated evidence
  from explicitly oracle-assisted experiments; evaluate with/without
  context on matched examples, including non-defective event controls.
  The exact synthetic-context generation method and experimental conditions
  remain to be specified; no generator was changed by this decision.
The consolidated discussion report is saved locally under `important_documents/FYP_Open_Questions/04_Injection_Discussion_and_Decisions_Revised.tex` and its matching `.pdf`. It is a decision record and implementation roadmap, not a claim that the proposed changes have already been implemented.
