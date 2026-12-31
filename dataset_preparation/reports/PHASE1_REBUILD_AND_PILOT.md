# Phase 1 raw rebuild and injection pilot — 30 December 2026

## Status

Completed the new raw rebuild, a first diagnostic pilot, a calibration and
duplicate-placement correction, and a second verified pilot. No LLM was
trained or evaluated. The original files and legacy prepared-data snapshots
were not modified. No benchmark-scale corpus was generated, committed or pushed.

## Rebuild scope and rules

| Dataset | Source scope actually processed | Source rows |
|---|---|---:|
| Eye2Sky | OLUOL and OLWIN, original flagged and cleaned station archives; full year, nights retained | 1,051,200 |
| Batch | 38 normal runs; both binary/ternary archived; 36 ternary runs eligible for Phase 1 allocation | 225,152 |
| Intel | Ten selected nodes, scoped original week including the documented clock disturbance | 123,592 |
| SensorScope | Ten selected nodes, original records within the publisher-prepared time extents | 81,353 |
| Utrecht | Original and filtered time rows, all 43 previously selected PV systems, 2014–2017; nights and expected absences retained | 2,103,839 time rows |

Utrecht time rows each carry 43 system measurements. Raw source manifests
and SHA-256 fingerprints were verified for 51 source/configuration files.
This is not a scan of every unselected original experiment or station.

Clock reversals begin a new period, identical timestamp/value/status copies
are canonicalized, and divergent repeated measurements are unavailable only
for the conflicting channel. The selected raw rebuild contained no repeated
canonical-time records inside periods, but Intel contained 733 backwards
epoch steps. Deterministic structural handling applies to any input. Minor
gaps, natural jumps, real flatlines and nights do not automatically split a
series. Physical outlier suspicion is not a confirmed native defect.

| Dataset | Positive training gaps | 95th percentile (nominal missing readings) | Pilot max gap | Time |
|---|---:|---:|---:|---:|
| Batch | 0 | 0 | 30 | 30 s |
| Eye2Sky | 15 | 451.2 | 120 | 120 min |
| Intel | 22,364 | 5 | 30 | 15 min |
| SensorScope | 57 | 12 | 30 | 60 min |
| Utrecht | 745,494 | 32 | 32 | 32 min |

The rule is ceil(training 95th-percentile gap), bounded to 30–120 nominal
readings. It is a **pilot policy**, not a scientifically established boundary.
The floor protects context through ordinary small gaps, and the cap prevents
hours-long holes from becoming synthetic supports indiscriminately.
The observation input retains actual timestamps and native missingness.

Rebuilt: **65,844 regions, 53,140 pilot blocks**, comprising 36,614 train,
9,150 validation and 7,376 test blocks. Region length is independent of the
300-reading evaluation window. Pilot solar scenarios are a daylight stratum;
the archive retains nights. The preserved event intervals are the Eye2Sky
heat episode and conditional/cloud-obscured eclipse, the Utrecht eclipse
for test systems and the Intel clock disturbance for structural audit.
The 751 control intervals include 738 fragmented Intel clock-disturbance
period/day pieces; they are not 751 distinct confirmed physical events.

| Dataset | Training groups | Validation groups | Test groups |
|---|---:|---:|---:|
| Batch (operating point) | 24 | 5 | 5 |
| Eye2Sky (14-day groups) | 19 | 4 | 4 |
| Intel (civil day, shared across nodes) | 4 | 1 | 1 |
| SensorScope (civil day, shared across nodes) | 16 | 4 | 3 |
| Utrecht (whole system) | 30 | 7 | 6 |

Group counts round 70/15/15 and reserve events; exact row proportions are
not forced. Utrecht is a held-out-system split, not a held-out-weather-date
experiment. Eye2Sky held-out events override strict chronological allocation.
The test and validation partitions have not been injected in this pilot.

## Second, verified injection pilot

One main target per dataset, plus DHI/GHI/DNI challenge targets. Three
independent source blocks per feasible variant and severity (0.2/0.5/0.8);
no multiple injections in the same individual copy. Independent training
calibration uses six non-overlapping blocks spread across the training clock,
with missing-only reference boundaries to prevent cross-block smoothing.
Companion identities are fixed per target using physical relevance or
matched training observations only; at most two. Candidate retries do not
change severity or validity criteria. Cases across different variants may
reuse original source blocks; therefore these cases are not independent
statistical replicates of an LLM evaluation.

| Dataset | Target | Requested | Accepted | Unavailable |
|---|---|---:|---:|---:|
| Batch | T703, operating point 028 | 171 | 161 | 10 |
| Eye2Sky | OLUOL T | 171 | 162 | 9 |
| Eye2Sky | OLUOL DHI | 63 | 63 | 0 |
| Eye2Sky | OLUOL GHI | 27 | 27 | 0 |
| Eye2Sky | OLUOL DNI | 27 | 27 | 0 |
| Intel | Node 22 temperature | 117 | 113 | 4 |
| SensorScope | Node 2 temperature | 153 | 153 | 0 |
| Utrecht | System ID089 P_AC | 144 | 143 | 1 |
| **Total** | | **873** | **849** | **24** |

The first pilot accepted 831/891. Its one-block reference was too narrow for
several temperature cases. The fractional duplicate generator also required
every reading in the support to be accepted, incorrectly rejecting all nine
Batch duplicate requests. It now copies only eligible recorded measurements
within the requested support, with the copy fraction defined over eligible
source records. The second pilot accepted all nine Batch duplicates, all
spike/glitch cases, and 849/873 overall. The two run totals are not directly
comparable: SensorScope drift/scaling (18 requests) were deferred after the
broader training calibration failed to identify a sufficiently available
independent temperature companion.

All 24 remaining infeasibilities were stuck or saturation:
- Batch: 9 stuck, 1 saturation.
- Eye2Sky temperature: 5 stuck, 4 saturation.
- Intel temperature: 4 stuck.
- Utrecht: 1 saturation.

Stuck must hold a plausible prior recorded value while the clean underlying
signal moves enough. A naturally stable interval is not a defect. Batch
failures are informative; do not reduce the acceptance criterion simply
to force nine successes. Saturation uses a synthetic training-quantile cap;
it is not manufacturer-certified hardware saturation. A real cap requires
documented sensor metadata.

### Independent artifact verification

- 2,458 blindly cut 300-reading or partial windows.
- 63,665 changed/copy/missing records across independent cases.
- 47 reconstructed Batch readings changed by long defects; none eligible
  for physical recovery scoring.
- All 126 accepted missingness cases satisfied exactly the requested rounded
  count among eligible observations. Pointwise, isolated and block were
  each attempted per mechanism and severity; stochastic state-based patterns
  are tested in code but not covered by this pilot.
- Every scorable target value and timestamp was matched to the rebuilt source.
- All synthetic changes affected only the requested target; companion and
  untouched observations were verified. No injected support overlapped
  its training calibration rows. No native unscorable value was modified
  by a short defect.
- Four Utrecht long cases had no first peer; the second peer covered
  99.47–100% of their target observations. Record both, not an invented
  replacement peer.

The 849 accepted cases are **engineering-valid synthetic transformations**,
not guaranteed identifiable LLM tasks or confirmed native faults. Natural
missingness mechanism remains unknown unless independently supported.
SensorScope drift/scaling and Intel drift/scaling were not attempted without
a comparable peer; Intel/Utrecht additional missingness and Intel jitter
were deferred under the previous suitability assessment. DST and whole-window
bias/scaling variants are outside this initial pilot. They remain supported
or investigable separately, not proven unnecessary.

## Reproduction and outputs

Run from the repository root:

```powershell
python dataset_preparation/scripts/rebuild_phase1.py
python defect_injection/scripts/run_phase1_pilot.py
python defect_injection/scripts/verify_phase1_pilot.py
python defect_injection/scripts/plot_phase1_pilot.py
```

Generated archive: `dataset_preparation/data_for_injection/rebuilt/`
(about 391 MiB). First diagnostic:
`defect_injection/results/phase1_pilot/`. Current verified run:
`defect_injection/results/phase1_pilot_verified/` (about 82 MiB).
Each target has observations and untouched counterparts, and private
ground truth, source mapping, calibration, episodes, masks, windows,
configuration and all rejected attempts. Keep `ground_truth` out of LLM inputs.
The completion summary is `verification_summary.csv`, and exact missing
rates are in `missingness_rate_verification.csv`. The raw-derived and
injection artifacts are ignored in Git to avoid large generated commits.

The eight paired examples were rendered and visually inspected in the local
`pilot_examples.png` contact sheet. One medium-severity Batch drift rose by
roughly 27 degrees relative to its untouched signal over a few minutes; that
is an important **severity-realism question**, not evidence of a valid
physical failure of this sensor. The Intel noise example is subtle against
a broader native temperature change. Visual inspection of these eight cases
is not exhaustive review of every episode.

Before full evaluation: review the amplitude/duration distributions, agree on
stuck and saturation feasibility criteria (without turning native behavior
into defects), resolve SensorScope peer coverage, confirm gap thresholds,
and decide evaluation strategy using the validation set only. Do not
generate or tune on held-out test data until the pipeline is frozen.


## Follow-up visual review: drift and noise

Run `python defect_injection/scripts/plot_pilot_diagnostics.py` from the
repository root. The local `diagnostic_plots/pilot_review.html` provides
paired full-block, zoomed-support and injected-change plots for all 849
accepted cases; the nine PNG sheets show all 36 drift and 45 noise cases.

The Batch drift endpoint offsets range from 13.462 to 41.266 °C over
131–257 seconds. The steep straight lines follow the current linear
additive drift formula, not replacement of the original signal; the
global reference IQR amplitude is not a justified physical drift rate.
For Intel noise, the initially shown medium case has a realized peak
change of 0.0588 °C and achieved residual ratio 2.243 (target 2.25).
The signal-level overview obscures this small local change. Absolute
noise amplitudes also vary within a severity because the generator uses
segment residual variability and resolution; relative severity cannot be
interpreted as a universal absolute error magnitude.

Review the amplitude and duration together, especially for slow drift.
Consider documented drift-rate bounds or training-only operating-regime
calibration, and a calibrated noise severity policy that retains genuinely
subtle cases without confusing numerical changes with useful test cases.
No injection parameters or pilot data were changed during visualization.
