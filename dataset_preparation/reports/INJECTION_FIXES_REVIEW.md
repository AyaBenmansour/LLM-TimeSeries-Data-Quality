# Injection framework: fixes, open decisions and next pilot

**Date:** 31 December 2026. **Status:** review and implementation plan, not a new injection run or a change to the protocol. This consolidates the value-defect discussions, completes the missingness review and clarifies severity. `Agreed` means a direction Aya approved; `Proposed` means a recommendation requiring team review. Existing implementation and pilot settings are distinguished from both.

## 1. What to decide now

The two remaining topics do not require another long literature-review phase. Keep the existing missingness engine, fix its few semantic gaps and select a small set of meaningful scenarios. Keep severity 0.2/0.5/0.8 for comparability with the previous pilot, but separate the physical parameters it controls. Do not claim those three numbers represent equal physical severity across defects or sensors.

Before a new pilot, agree on: (1) missingness mechanisms versus patterns and their rate denominators; (2) the actual duration, magnitude and dependency parameters to vary; (3) dataset-specific calibration and eligibility; (4) which unresolved scenarios belong to the core benchmark versus future extensions. No full-scale generation before this review.

## 2. Evidence and current pilot

Sources inspected: `important_documents/Taxonomy_and_Injection_Protocol.pdf` (sections 3.2–3.6 and 4; particularly 4.11, printed pp. 14–15), `defect_injection/configs/presets/pdf_v1.yaml`, `configs/prepared_datasets.yaml`, `src/tsdq/{config,core,missingness,composition,availability,values,value_checks,scheduler}.py`, `scripts/run_phase1_pilot.py`, `docs/missingness.md` and `docs/value_defects.md` (paths relative to `defect_injection/` where abbreviated). The saved pilot CSVs and ground-truth target metadata were re-read; this is not a fresh scan of every raw dataset or a new validation of physical sensor limits.

Saved pilot under `defect_injection/results/phase1_pilot_verified/`: 849 accepted of 873 planned cases (24 unavailable), training only. Of these, 126 missingness cases have saved rate verification. All 126 have exact equality of requested and actual artificial missing counts. The pilot uses one pattern per replicate (pointwise, isolated, block), not three repeats of each pattern. The following counts were computed from `missingness_rate_verification.csv` and `cases.csv`, not inferred from figures:

| Dataset / target | MCAR | MAR | MNAR | Total |
|---|---:|---:|---:|---:|
| Batch T703 | 9 | 9 | 9 | 27 |
| Eye2Sky T | 9 | 9 | 9 | 27 |
| Eye2Sky DHI | 9 | 9 | 9 | 27 |
| Eye2Sky GHI | 0 | 9 | 0 | 9 |
| Eye2Sky DNI | 0 | 9 | 0 | 9 |
| SensorScope temperature | 9 | 9 | 9 | 27 |
| Intel temperature / Utrecht P_AC | 0 | 0 | 0 | 0 |
| Total | 36 | 54 | 36 | 126 |

Each of the three patterns appears 42 times overall. No Markov, Gilbert–Elliott, decay, terminal or mechanism-specific periodic scenarios were tested by this pilot. No missingness injections in Intel/Utrecht reflects prior suitability/pilot scope, not a demonstrated impossibility. Do not use the saved pilot as scientific proof that the mechanisms are realistic or identifiable. It predates several fixes under discussion.

## 3. Missingness: exactly what the implementation does

### 3.1 Separate mechanism, temporal pattern and representation

Mechanism answers why loss occurs: MCAR (independent of values), MAR (conditional on other observed information), MNAR (depends on the missing value itself or unobserved information). Pattern describes the arrangement: scattered points, isolated points, blocks, etc. Representation is explicit `NaN` or removal of the record. A gap may result from a planned shutdown, a clock shift or acquisition failure; the pattern alone cannot establish its cause. Natural missingness without supporting evidence remains unknown, not automatically MCAR. Expected absence is an event, not a defect by default.

### 3.2 Support, eligible records and exact counts

The scheduler supplies a channel and observation support. The mechanism engine selects finite, original/scorable target records not already erased. A pre-existing NaN or interpolated target is never counted as newly missing. A native gap or reconstructed slot may occur inside the support. The fraction denominator is the eligible count in that support (for pointwise MAR it is further restricted to rows with observed drivers; see below). Default target fraction `r(s)=0.02+0.28*s`; `max_fraction=0.5` is a cap on new missingness relative to that eligible denominator, not the total final fraction. Exact mode requests `K=floor(r*N_eligible+0.5)`; zero/infeasible requests are rejected, not silently adjusted.

Example: 300 scheduled records, 40 already absent and 10 reconstructed, leaving 250 eligible originals. A 16% artificial rate gives 40 new missing records; if NaNs are used, final missingness is 80/300 = 26.7%, assuming other records are unchanged. Reconstructed observations remain unscored, not automatically counted as missing. In pointwise MAR, if only 200 of the 250 have observed drivers, the current exact budget would instead be 32. Report 32/200, 32/250 and final coverage rather than presenting them as the same rate.

### 3.3 MCAR

Pointwise exact mode samples K eligible positions uniformly without replacement. Selection ignores sensor values; neighboring selected observations are allowed. Isolated mode forbids adjacent new losses and adjacency to native NaNs within the support. Block mode selects starts independently of values and masks eligible records forward from those starts; overlaps/native gaps may reduce the number of newly removed records in a block. The final block may be truncated to exhaust the budget. Temporal patterns with a deterministic time trend (terminal, decay) are value-independent but not strictly MCAR if time is a relevant observed covariate. Label them accordingly.

### 3.4 MAR

The user or experiment defines target channel, observed driver channels (`cause_channel` or `cause_channels`), per-driver directions (`cause_sides` high/low), optional positive weights, slope, pattern and target fraction. The framework does not discover real failure causes. For each triggerable target reading:

1. Align each observed driver's latest measurement at or before the target time. Default tolerance is two median driver sampling intervals; one-observation drivers require exact timing. Exclude unavailable/reconstructed driver values. Protect driver records used as evidence against overlapping defects.
2. Standardize each driver using the jointly observed values in the selected support: `z_j=(w_j-mean_j)/std_j`. Flip sign when low readings should favor loss. Combine `z=sum(normalized_weight_j * sign_j * z_j)`; weights sum to one. Compute `a_i=alpha*z_i`, where alpha is the configured `slope` (stored as `b1`), default 2. Strongly correlated drivers are diagnosed, not rejected merely for correlation. Constant drivers/combined scores are invalid.
3. Exact-count pointwise: draw `u_i` uniformly from (0,1), form `P_i=log(u_i/(1-u_i))-a_i`, and select the K smallest priorities. Higher driver scores favor selection probabilistically. No beta/intercept is needed; a common intercept would not change the order. The selections are not independent Bernoulli trials.
4. Expected-rate pointwise: solve by bisection for beta (`b0`) such that the mean of `max(sigmoid(beta+a_i), floor)` equals r, where the default MAR floor is `min(0.01,r/2)`. Draw Bernoulli outcomes. Counts vary; optional `rate_tolerance` rejects out-of-range draws instead of editing them. Tolerance conditions the distribution and must be reported. Alpha is not estimated by the injector; beta is automatically solved only when required by the stochastic mode.
5. Blocks use the same score-weighted priorities for **onset**, then continue through the chosen record span. Markov outages use the driver-dependent onset hazard, with persistence determining continuation; a gap may persist even if driver measurements subsequently become unavailable. The dependence applies to onset, not necessarily to every missing value.

Current pilot uses the last configured companion as the single MAR driver. Verified target metadata: Batch T703 uses PY23; Eye2Sky T/DHI/GHI/DNI use OLUOL RH; SensorScope node 2 temperature uses local humidity. Intel's proposed companion list contains humidity and battery voltage, Utrecht's contains systems ID065/ID017, but there were no missingness cases for either. These are experimental associations, not verified failure causes. In particular, RH is not automatically causal merely because it is available. **Proposed:** retain user-chosen drivers, explicitly document a plausible loss scenario (or label the dependence as synthetic), choose high/low direction and slope independently, and validate synchronized coverage on training blocks. Use no automatic correlation-only choice of driver.

### 3.5 MNAR

Default soft mode uses the original target values, before masking: `z=(x-mean(x))/std(x)` over eligible records. `upper` uses z, `lower` uses -z, `extreme` uses abs(z). Then `a=alpha*z` and the same exact or expected-rate procedures apply. Alpha is default 2; the code does not calculate it from sensor physics. In the pilot, only the upper tail is used. The legacy hard-limit option remains for reproducibility, but it is not the default. The old taxonomy centers soft MNAR at a training quantile and scales by robust S; current implementation uses mean/std and does not require a physical threshold. This is a deliberate methodological difference, not a literal implementation of the original equation. In an unclipped logistic model a shift of the score center can be absorbed into beta (and does not change exact ranking), but the scale changes dependency strength. MNAR is not necessarily caused by exceeding hardware limits. **Agreed:** do not prescribe a hardware limit as a default missingness mechanism. **Proposed:** retain soft mode; test high, low and extreme directions; preserve the quantile rule only as an explicitly named artificial scenario, not a factual hardware limit.

### 3.6 Patterns: coverage against taxonomy §4.11

| Pattern | Implemented now | Recommendation |
|---|---|---|
| Pointwise | MCAR/MAR/MNAR; exact or expected rate | Core; keep. |
| Isolated | All three; exact count, no adjacent native NaNs inside support | Core; change eligibility to inspect adjacent expected slots/boundaries too. Use the taxonomy's separate 1–10% range as a proposed initial isolated setting; current rate is shared 2–30%. |
| Block | All three; exact budget, fixed or random lengths, `block_density` | Core; keep onset dependency. Current default all budget allocated to blocks. Record actual physical durations and fragmentation. |
| Recurring random | Multiple blocks or scheduler random episodes; no dedicated subtype | Covered in part. Use stochastic starts for random outages; do not claim exact independent Bernoulli block starts in fixed-budget mode. |
| Periodic | Generic scheduler supports periodic starts in samples or seconds; not a dedicated mechanism-conditioned pattern | Add a driver/value-dependent trigger only if a plausible recurring failure scenario is defined; otherwise use scheduled periodic loss and label time-dependent mechanism. Do not guarantee exact fraction and exact duty cycle simultaneously when infeasible. |
| Terminal | `monotone` removes final eligible records (MCAR-labelled value-independent only); generic unresolved gap available | Add explicit event-driven terminal onset, including MAR/MNAR if feasible. Use recording end rather than arbitrary LLM window end. Current terminal rate differs from taxonomy 5–30%. |
| Whole channel | Generic whole-channel removal; no dedicated MAR/MNAR subtype for a full-support trigger | Separate blackout scenario with external evidence/context; not automatically MCAR or MAR. A wholly unobserved channel cannot identify its mechanism from values alone. |
| Multi-channel | Generic common physical-time support; mechanism-specific channel masks sampled independently | Add intentionally synchronized joint loss when logger/network failure affects multiple channels, not independent masks called a blackout. Keep unaffected channels as context. |
| Decay | Supported for all three, exact or expected | Optional extension. Time-dependent loss should not be labelled strict MCAR when time matters. |
| Markov | All three; expected rate, persistence; dependent onset calibrated through transition probabilities | Optional communications-outage experiment. Never trim a Markov realization to hit a quota. |
| Gilbert–Elliott | MCAR-like value-independent hidden state; expected rate; two state-dependent loss probabilities | Optional leaky outage; test only for communication scenarios. |

**Rate and block constraints to fix:** the current one knob simultaneously maps the target fraction and default block length; pattern-specific rates in the taxonomy are advisory experimental choices, not physical laws. `block_length` counts positions in the record array, not elapsed seconds. A span may end early, merge with another span or cross native gaps. A requested 10-position block is not a guarantee of 10 contiguous newly missing physical slots. For asynchronous data, support physical-time block lengths and explicitly define expected acquisition schedules; on a regular grid validate both artificial and combined run lengths. Keep requested/achieved block span, number of starts, longest run, actual loss count and elapsed outage duration. For isolated points, never force an infeasible count; distinguish artificial isolation from isolation relative to native missing timestamps. Generic whole-channel/periodic/terminal loss also needs an eligibility-aware policy for pre-existing missing and reconstructed data; currently generic availability transform requires finite support. Do not define total loss by the LLM window.

### 3.7 Missingness decisions for the next pilot

**Agreed:** preserve native missingness and operational events, use unknown mechanism for unsupported natural gaps, no new artificial missing labels on already missing or reconstructed values, distinguish timestamp symptoms and underlying causes, do not impose deterministic hardware-limit MNAR. Exact counts are appropriate when a controlled artificial rate is requested; do not reshape mechanism-dependent masks afterward.

**Proposed:** first revised benchmark uses pointwise, isolated and block across all feasible mechanisms; retain Markov and Gilbert–Elliott as a separate generative experiment, and do not delay core fixes for unvalidated periodic/terminal variants. For rate-controlled comparisons use equal *eligible-normalized* rates, matching driver visibility, comparable support and report total observed fraction. Avoid conditioning on unusually strong realized dependency: retain subtle cases and evaluate mechanism identifiability separately from localization. Test if artificial missingness can be added to some Intel/Utrecht portions using training-only actual coverage (no blanket prohibition, no automatic expansion). For reproducibility, record seed, driver alignment, direction, alpha, beta if applicable, frozen reference/standardization, rate/pattern, eligible/triggerable counts, removed IDs and attempts. Use ground truth privately.

## 4. Severity: keep the knob, separate its meanings

Taxonomy §3.2 already says the knob is **not** a comparable severity score. The default linear map `theta(s)=lo+s*(hi-lo)` maps scalar inputs; log ranges interpolate geometrically; ordered choices select rounded indices. `severity_magnitude` maps generator parameters via the transform context, and `severity_duration` maps the scheduled duration in `Request.resolve`. Both fall back to `severity`; the pilot passed just `severity`. Thus equal severity currently changes several characteristics at once. Important: missingness `block_length` lives in transform params, so changing only `severity_duration` does not change block length. The two-knob support is real but incomplete for separating all controls. A scalar parameter stays constant regardless of severity.

| Current prepared preset (illustrative; no approved physical ranges) | s=0.2 | s=0.5 | s=0.8 |
|---|---:|---:|---:|
| Missingness new fraction | 7.6% | 16% | 24.4% |
| Missing count if 300 eligible | 23 | 48 | 73 |
| Default nominal block length (positions) | 6 | 11 | 16 |
| Bias/drift amplitude multiplier K | 0.8 | 1.625 | 2.45 |
| Bias scheduled length (300 reference readings) | 108 | 180 | 252 |
| Drift scheduled ramp length (300 reference readings) | 132 | 195 | 258 |
| Noise target total variation ratio q | 1.8 | 2.25 | 2.7 |
| Clock drift fractional rate | 0.0002512 | 0.001 | 0.003981 |

These are requested parameters, not achieved effects. At equal 0.5 severity, bias of 1.625 robust-scale units has no common physical scale with 16% missingness, 2.25 noise ratio or clock error of 1000 ppm. Also, 180 readings mean approximately 3 minutes at 1 s versus 6 hours at 2 min, ignoring irregularity and endpoint differences. For the pilot, 300-reference length is already independent of subsequent LLM windows, but numerical equality does not justify its physical use for all duration types. The user specifically wants duration independent of **any** window size.

**Proposed severity model:** keep severity tiers as reproducible labels for parameter ranges, not ground truth ordinal ratings across types. Configure separate physical axes rather than couple them to the same dial:

| Defect | Primary magnitude | Extent / secondary controls |
|---|---|---|
| Spike/glitch | Perturbation and statistical exceedance | One measurement; sign/context separate |
| Burst | Peak added error; onset rate | Elapsed duration, shape, recovery separately |
| Bias | Offset in channel units | Elapsed persistence; onset/recovery scenario |
| Drift | Average rate in channel units/time; exponent | Growing duration, final offset, hold/recovery |
| Scaling | Gain / attenuation relative to baseline | Duration, reference baseline, direction |
| Noise | Requested and achieved residual variability ratio | Duration, noise spectrum/profile, sensor resolution |
| Stuck | Native movement hidden by the flatline | Elapsed hold duration; no arbitrary amplitude knob |
| Outlier flatline | Held value deviation | Duration, baseline/context |
| Saturation | Documented cap or explicitly artificial cap; clipping coefficient | Fraction actually clipped, elapsed duration |
| Missingness | Newly missing fraction | Pattern, block duration/persistence and association slope separate |
| Timestamp | Offset seconds, jitter SD, clock rate, copy fraction | Episode duration, gap/collision effects, recovery scenario |

For example, choose `target_fraction: 0.16`, a physical outage-length range, and `slope: 1` independently; hold two fixed while varying the third. For a rate-based drift, the correct generalized equation is `error(u)=sign*r*L*(u/L)^p`, with u and L in the same units and r the average growth rate. `p>=1` gives endpoint instantaneous rate p*r. Rate and duration determine final offset (r*L), so do not independently request three incompatible values. Use opt-in `average_rate` already implemented, not a new multiplier formula. A 6-hour ramp at 0.5 units/h ends at 3 units for both p=1 and p=2, but endpoint rate is 0.5 or 1 unit/h respectively. This example is not a sensor fault limit.

**Practical pilot recommendation:** retain 0.2/0.5/0.8 magnitude for the initial comparisons with a middle duration independent of the magnitude, then add low/high duration at middle magnitude where applicable (five combinations instead of nine). For missingness use rate tiers, hold duration/alpha/direction fixed for the main comparison, then add separate shape/dependency tests at a middle rate. Use three independent examples per chosen comparison where feasible; if patterns are themselves experimental factors, do not confuse one of each with three replicates. Later explore selected combinations, not every cross-product. For mechanisms where magnitude is inapplicable, vary only meaningful axes. All numerical physical ranges are proposals until calibrated; explicit rate/duration overrides can be used immediately for controlled checks without changing the API.

## 5. Consolidated value-defect fixes

The following is a checklist for code/configuration changes, not a claim they were completed by the earlier discussions.

| Defect / shared issue | Current state and required revision | Status |
|---|---|---|
| Calibration sets | Pilot uses up to six nonoverlapping training reference blocks, separate from its injection blocks; global robust fences, typical rate and local neighborhood are not universal physical limits. Calibrate on representative training regimes, with enough data and explicit source IDs, rather than treat the pilot's six blocks as final. | Proposed |
| Neighborhoods | Default eight neighbors per side and rolling median 7 readings; use actual acquisition time and channel dynamics. Do not use rare statistical values as proof of defects. | Agreed direction; choose timescales |
| Spike | Original inside global fence; injected outside; retain but validate context and materialized changes after rounding. Preserve genuine extremes. | Retain |
| Glitch | Result inside global fence and outside local fence; current point generator does not explicitly check the original glitch against either fence. Require original inside both local and global fences before injection. | Agreed; pending |
| Burst | `y=x+sign*K*S_B*g`, K=3+3s; g is one of five normalized profiles: triangle, half-sine, fast-rise exponential decay, slow-rise linear ramp, alternating. Global uses global scale/fences; contextual local scale, all corrupted values within global range and at least one outside local. Rate scaling currently uses median gap; actual positive onset gap is used in rate check. The original rapid change can already satisfy threshold. Keep actual onset gap in amplitude's rate-aware term where selected, compare native vs corrupted onset, require contribution from injection and select moderate native changes for a clean canonical subset. Do not ban all natural fast changes or ambiguous shapes. | Proposed calibration/validation |
| Burst vs noise | `noise_min_samples: 20` enforces artificial separation; set to null in revised preset (supported). Distinguish coherent error profile vs stochastic residual variation; acknowledge alternating/noise ambiguity. A noise-estimation minimum may still be necessary, not a class boundary. | Agreed; pending preset update |
| Bias | Constant `b=sign*(0.25+2.75s)*S`; not a random amplitude except sign by default. Current temporary support returns abruptly. Support pre-existing, persistent mid-series and recovering cases; physical elapsed duration and a minimum remaining time. Allow repair without outage or with linked outage where plausible. | Agreed directions; calibrate |
| Drift | Original `e=sign*K*S*(u/L)^p` and default p=1; rate-based generalized equation already implemented opt-in. Choose justified or explicitly approximate rates by dataset/channel, select exponent/elapsed duration, record endpoint rate and offset, and retain drift-to-bias as linked phases. Existing default still robust-scale with linear ramp. A dominant linear error may hide original variation; inspect paired trace and error trace, not add arbitrary waviness. | Agreed; calibration pending |
| Scaling | `y=c+k*(x-c)`; default c=segment mean, gains up 1.25–3 and down 0.75–0.25. Around-zero physical gain changes the mean unless its baseline is zero; mean-centered amplitude distortion preserves the original mean over the affected support. Discuss whether to retain both named scenarios and how to distinguish from bias; do not change silently. | Open |
| Noise | Reference mode uses `sigma_inj=S_res*sqrt(q^2-1)`. Prepared segment mode instead computes clean residual SD `d`, floor `f=max(metadata resolution, observed storage step)`, baseline `B=max(d,f)` and `sigma_inj=sqrt((q*B)^2-d^2)`. Rolling median 7 and no ratio tolerance are the default. Its reported ratio divides corrupted residual SD by B, so a resolution-dominated case is relative to the floor rather than the original SD. Independently generated Gaussian noise increases residual variation; compare clean and corrupted residuals using same baseline and report realized ratio. Smoothing removes slower dynamics to estimate residuals; choose training-calibrated time scales by channel/regime and distinguish measurement resolution from biological/physical range. Inspect local zoom, error trace, achieved ratio and absolute error; consider a justified tolerance and report retries. Preserve subtle examples; no universal 20-reading separation. | Proposed; calibrate |
| Stuck / outlier flatline | Stuck repeats previous plausible value, outlier flatline holds an extreme level; existing movement tests help but must avoid injecting on native plateaus or stuck-like regions. Genuine plateaus remain negative examples if context supports them. Statistical rare value is not hardware-impossible. | Agreed direction; verify eligibility |
| Saturation | Quantile clipping supported and default; true hardware cap only when supplied as documented metadata. Treat simulated narrower range as clearly artificial, not a manufacturer limit. Retain actual cap-crossing and unchanged in-range checks; do not assume saturation is feasible everywhere. | Agreed; reliable cap evidence / artificial variant decision |
| Long defect support | Prepared preset permits bias/drift/scaling over native NaNs; long modifications of reconstructed samples are retained, not scored as original measurements. Preserve native gaps; support durations in real time, with no dependence on later window length. Short defects must not be injected on reconstructed targets. Extend long eligibility policy deliberately rather than silently generalize to every family. | Agreed; check all family behaviors |
| Defect-specific restrictions | Existing scorable marks and suitability rules help; per-location block-by-type restrictions from checker review are not integrated uniformly. Add explicit exclusions by defect type, not blanket row or segment exclusion for a late timestamp. | Proposed implementation |

Timestamp constraints and all approved changes are detailed in [TIMESTAMP_CONSTRAINT_REVIEW.md](TIMESTAMP_CONSTRAINT_REVIEW.md). In brief: no mandatory half-step, no cap tied to the evaluation window, support realistic collisions/reversals with preserved acquisition order and linked effects, add conflicting copies, calibrate clock-duration/rates and preserve bounded jitter integrity. Do not reintroduce rejected constraints through validator defaults.

## 6. Prioritized implementation and acceptance plan

1. **P0 — semantics and validation:** update glitch eligibility; remove burst/noise guard; integrate defect-specific exclusions; implement scenario-dependent timestamp restrictions and acquisition-order provenance; distinguish original/synthetic missing symptoms and causes. Keep original files unchanged, preserve exact masks. Add regressions for both permitted and forbidden overlap/clock scenarios.
2. **P0 — severity and missingness controls:** separate explicit rate, block duration and slope; expose physical-time support, record denominator(s) and exact/expected rate; fix isolated boundary/native-gap checks; retain existing exact-count engine. Add tests for 300-slot support with native gaps/interpolation, missing MAR drivers and infeasible counts. Test stochastic calibration across many runs, not only single draws. Keep legacy options explicit.
3. **P1 — local and long calibration:** map channel/time regime, local/smoothing durations, statistical reference, physically justified or approximate rate/magnitude ranges, timestamp precision and realistic repair scenarios. Set persistent minimum duration and distinguish growing/hold time. Review scaling and clipping decisions with team. Use training only; no post-injection selection based on the LLM outcome.
4. **P1 — additional scenarios:** conflicting duplicate and near-duplicate bound, signed clock shift scenarios, linked recovery outage, noise diagnostics, soft MNAR directions. Add synchronized blackout and mechanism-triggered terminal loss once scenario meaning and ground truth are clear. Periodic refinements and new stochastic patterns can follow after core validation.
5. **P2 — rerun a compact training-only pilot:** paired untouched/corrupted plots, magnified region, additive-error or time-offset traces, missingness mask and driver plot. Record requested/realized parameters, rates, failure reasons and coverage. Use separate validation for comparing windowing, preserve grouped split and untouched test holdout. No overlapping synthetic defects by default; native defects may coexist. Avoid selecting examples just because the LLM detects them easily.

### Questions to take to the binome

1. Adopt pointwise/isolated/block as core, with independent rate and outage length? Keep Markov/leaky outage as separate variants? **Recommendation:** yes; do not mix deterministic quotas with stochastic transition models.
2. Which explicit driver, direction and mechanism assumption for each MAR target? **Recommendation:** use a small documented list and validate driver availability; do not infer real causality. What native-gap coverage permits a new injection in Intel/Utrecht? Decide from training coverage rather than excluding all sites.
3. Use separately controlled magnitude/extent and, for missingness, separate dependency and rate? **Recommendation:** yes; leave three tiers for reproducibility, compare realized physical effects within defect types.
4. Which numerical magnitudes and durations fit each channel, and when is physical gain or an artificial saturation variant appropriate? **Recommendation:** calibrate before generation, distinguish hardware from statistical ranges, retain both scaling scenarios only if taxonomy agreed.
5. Which recovery, extensive timestamp and joint outage scenarios are in the core? **Recommendation:** minimal realistic set first, additional combinations later. Do not invent real operational logs; simulated context must be identified as such and evaluated separately.

**Verification for this review:** the full current injector test suite (`python -m pytest defect_injection/tests -q`) passed: 309 tests in 69.14 seconds. This verifies existing test coverage, not scientific realism or the proposed changes.

No code, configuration, original taxonomy or existing pilot output was modified by this report. No full-scale injection was authorized. Numerical dataset-specific bounds remain open; the report deliberately does not invent them.

