# Timestamp injection — taxonomy constraint review

**Status (2026-12-31):** implementation audit and decision record, not a code change. `Approved` refers to Aya's decisions during the discussion; other recommendations are explicitly marked as proposals for team review.

Sources: `important_documents/Taxonomy_and_Injection_Protocol.pdf`, section 4.12 (printed pp. 15–16); `defect_injection/src/tsdq/availability.py`, `composition.py`, `data.py`, `engine.py`; `defect_injection/configs/presets/pdf_v1.yaml` and `prepared_datasets.yaml`. The existing pilot is not proof that all implemented variants were exercised.

## 1. Fixed timestamp shift

Taxonomy: a signed offset of `(round(1 + 9s) + 0.5) * sampling_step`. The implementation supports the median reference gap or an explicit physical-time offset, a configurable fractional part and sign.

| Constraint | Current implementation | Decision / reason |
|---|---|---|
| Mandatory half-step (0.5 sampling interval) | Default 0.5; zero and other configured offsets supported | **Approved: remove mandatory half-step.** Include integer and fractional shifts; real clock corrections need not avoid the nominal grid. Update pilot variant selection. |
| Offset at most 10% of shortest evaluation window | Not implemented | **Approved: do not implement.** A clock error is independent of LLM window size. |
| Irregular sampling: use median gap | Implemented | Retain as a configurable reference scale; explicit time offsets are also useful for a known clock mechanism. |
| Irregular sampling: offset at least the 95th percentile of gaps | Not implemented | **Proposal: do not enforce universally.** Real clock shifts can be smaller than native long gaps; use justified offsets and record whether they are observable. |
| Reject collisions and chronological reversals | Configurable; currently rejected by default | **Approved: relax for explicit clock-step scenarios.** Backward shifts and corrections can produce overlaps, duplicates or reversals; forward shifts can produce timestamp gaps. Do not remove these consequences simply to make labels easier. |

## 2. Timestamp jitter

Taxonomy: zero-mean Gaussian deviations with nominal standard deviation `(0.05 + 0.4s) * sampling_step`.

| Constraint | Current implementation | Decision / reason |
|---|---|---|
| Gaussian jitter with severity-dependent standard deviation | Implemented; uniform also configurable | Retain. Record realized displacement statistics because clipping and encoding change the realized distribution. |
| Regular sampling: displacement no greater than half a step; irregular: less than 0.45 of minimum adjacent gaps | Default local bound is 0.45 for both; clipping/redraw supported; encoded bounds checked | Retain the strict local bound for the bounded, order-preserving jitter variant. The regular implementation is slightly stricter than the taxonomy. |
| No timestamp collision or reversal | Enforced by default | Retain for bounded jitter, not as a universal condition for all temporal defects. |
| Irregular sampling: gap IQR must increase by at least 1.5 times | Not implemented | **Proposal: do not enforce universally.** A zero or already large native gap IQR makes this ratio uninformative. Prefer measured displacement, changed gap statistics and timestamp precision; use a regime-specific threshold only with evidence. |

## 3. Progressive clock drift and time stretching

Taxonomy: clock displacement `e(t) = sign * 10^(-4 + 2s) * (t - t0)`; slower time-stretch variant `t' = t0 + f * (t - t0)`, where `f = 1.5 + 3.5s`. Both change timestamps, not measurement values.

| Constraint / feature | Current implementation | Decision / reason |
|---|---|---|
| Clock drift proportional to true elapsed time, logarithmic severity-to-rate mapping | Implemented; fraction and ppm supported | Retain; validate or explicitly approximate rates for each failure/device scenario. The taxonomy range is not proof of a hardware limit. |
| Sufficient elapsed duration for a measurable clock displacement | No dedicated dataset-dependent minimum; checks that some timestamp actually changes after encoding | **Proposal: implement.** Use elapsed time, clock rate and timestamp precision, independently of evaluation window size. Keep a deliberately subtle tier rather than requiring every drift to be easy to detect. Record final offset, realized rate and duration. |
| Slower time-stretch with factor 1.5–5 | Implemented, feature gated; not exercised in existing pilot | **Proposal: test as a distinct scenario before enabling.** Faster clocks (factor below 1) may be considered with justification; they are not the default. The generator relabels times rather than simulating extra acquisitions or deleting readings. |
| Order and collisions | Configurable, prohibited by default | Retain for scenarios intended to preserve ordering; permit and label consequences of realistic discontinuities or corrections where applicable. |

## 4. Repeated timestamps (duplicates)

| Constraint / feature | Current implementation | Decision / reason |
|---|---|---|
| Exact duplicate adds an observation; optional fraction `0.01 + 0.09s` | Implemented; prepared configuration uses 1–10%; selects eligible recorded sources without replacement and rounds to a count | Retain. Record requested fraction, realized count and denominator. A duplicate is additional data, not a replacement of the original row. |
| Near duplicate with nonzero offset below 0.1 step (local gap for irregular data) | Implemented; default fraction of local gap 0.01–0.09; validator accepts fractions below 1; encoded nonzero change checked but strict encoded 0.1 bound not specifically enforced | **Proposal: enforce the taxonomy's bound after encoding for this named variant.** When activating near duplicates, explicitly configure copy fraction (default null copies all selected rows). Larger offsets should not automatically be called near duplicates. |
| Conflicting duplicate: same timestamp, different values | Not implemented | **Approved: add as a separate synthetic variant.** It occurs in our data. Preserve both records and provenance; define plausible value corruption and mitigation scoring before implementation. |
| Repeated blocks rather than single records | Not a dedicated scenario | Open optional extension; not prerequisite for the next pilot. |

## 5. Invalid timestamps / daylight-saving shifts

| Constraint / feature | Current implementation | Decision / reason |
|---|---|---|
| Optional one-hour daylight-saving clock error, one episode, not driven by severity | Fixed-hour offset generator implemented and feature gated; valid timezone metadata required. Does not automatically validate the actual transition or strictly enforce one episode | **Proposal: implement applicability and transition validation before using a DST label.** The dataset must use an applicable civil-time convention, not merely be located in a DST timezone. Keep the physically appropriate one-hour offset (or documented actual transition) rather than arbitrary severity scaling. |
| Malformed / impossible calendar timestamps | No dedicated generator | Defer until representation, parsing and evaluation can preserve the invalid raw timestamp; not necessary to force this into the numeric clock-shift generator. |

## 6. Cross-cutting decisions and remaining implementation work

- **Approved:** include clock errors present at recording start, errors starting during recording and persisting, and errors followed by recovery. A correction may be automatic or manual; a manual correction may coincide with an outage, but neither always causes one. The scheduler supports generic persistence/temporary/whole-channel placement; linked correction and outage scenarios and explicit recovery behavior are not fully implemented. Preserve causal links instead of labelling an intentionally simulated interruption as independent MCAR.
- **Approved:** native observations must be described as observable symptoms: explicit missing value, absent expected timestamp, repeated timestamp, chronological reversal. Do not infer a clock shift or other root cause without evidence. Keep originals unchanged; distinguish exact redundant copies from ambiguous conflicting observations; preserve both clock periods when an unresolved reversal requires segmentation. For injected cases, the generating mechanism is known and its consequences must be recorded separately.
- Retain existing checks that timestamp changes actually survive output encoding, the measurement values of shifted rows remain unchanged, and original timestamps/record identities remain available as private ground truth. Duplicates add rows. **Proposal:** explicitly preserve acquisition order and score reversals in that order, since sorting output for duplicate handling can hide a reversal; record induced gaps, collisions and reversals as separate consequences, not independent injected root causes by default.
- **Proposal:** validate each permitted consequence scenario with targeted tests, including integer shifts, backward shifts, recovery, near-duplicate rounding, conflicting duplicates and drift across native gaps; do not globally disable integrity checks. Keep strict checks for variants defined to preserve order.
- Synthetic operational context, if introduced, must be identified as simulated and kept separate from real dataset documentation. Whether the LLM receives such context is an evaluation-design question; ground-truth labels must not leak into its input.

## 7. Priority for the next revision

1. Update fixed-shift scenario selection (integer/fractional, forward/backward, persistence/recovery) and scenario-specific validation of collisions/reversals.
2. Preserve acquisition-order provenance and distinguish timestamp symptoms from generating causes in labels and evaluation.
3. Add conflicting duplicates; enforce encoded near-duplicate bounds and deliberate copy fractions when enabling that variant.
4. Calibrate clock-drift rates and elapsed durations by dataset/clock precision; keep injection independent of evaluation windows.
5. Review bounded jitter statistics, test time stretching, and gate DST scenarios on actual timestamp conventions and transitions.

Do not add mandatory half-steps, window-relative offset caps, or universal collision/reversal rejection. The P95 minimum shift and 1.5-fold jitter IQR criterion are proposed for removal as universal requirements, pending team agreement. The original taxonomy PDF and injector code are unchanged by this record.
