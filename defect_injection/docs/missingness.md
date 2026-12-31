# Mechanism-aware missingness

The injector combines our original mechanism-dependent gap initiation with the temporal pattern ideas in [TSGap](https://feruzoripov.github.io/tsgap/patterns.html) ([mathematical details](https://feruzoripov.github.io/tsgap/mathematical_details.html)). It is implemented locally with NumPy, not a runtime dependency on TSGap. We deliberately do not relocate previously selected MAR/MNAR observations into randomly placed blocks: doing so could remove the dependency we intended to benchmark.

## Mechanism and eligible observations

Use `family: missing_values` with `subtype: mcar`, `mar` or `mnar`. The default `target_fraction` spans 0.02–0.30 with severity and `max_fraction` is 0.5. The fraction is **new missing observations divided by eligible measured target observations**, not the total fraction of scheduled readings that end up missing. The scheduler may span pre-existing missing/rebuilt observations. A native NaN, previously dropped record or reconstructed/non-scorable target cannot become a newly injected missing value. Only changed source IDs are included in the artificial mask. Prepared-data marks should be mapped to the adapter's `scorable_col` (true only for trustworthy, original measurements); retain untouched values and use the dataset's eligibility/segment restrictions for planned inactivity or unrecorded periods. The injector does not infer operational events from zeros or NaNs.

- **MCAR:** selection is independent of sensor values. Patterns such as monotone or decay are time-dependent, so in a strict statistical analysis with time treated as a covariate they should be described as value-independent temporal missingness, not identically distributed MCAR.
- **MAR:** supply an independent observed driver with `cause_channel`, or `cause_channels` for several. Optional `cause_weights` are positive and normalized; `cause_sides` specifies each driver's high/low direction or they share `cause_side`. Each driver is standardized *separately* on eligible aligned observations before combining scores, so physical units cannot dominate just because their numerical scale is large. `slope` specifies association strength. The target cannot also be a driver. No automatic scientific driver selection is performed. Constant or cancelling driver scores are rejected; high correlations are reported in diagnostics rather than declared invalid. Binary drivers with both levels present are permitted.
- **MNAR:** `rule: soft` (default) uses standardized original target values. `side: upper`, `lower` or `extreme` chooses high, low or both tails; `slope` controls strength. No physical sensor limits are assumed. A constant mechanism score cannot produce the requested dependency and is rejected. The previous explicit `rule: limit` remains available for reproducing older experiments, with `limit_source: quantile` (an artificial reference threshold, not a physical limit) or `hardware` (only if independently documented metadata is explicitly supplied). The legacy rule overrides the requested temporal pattern and its achieved rate depends on values beyond that threshold. It is not used in the new default experiments.

For MAR, drivers are aligned by the latest observation at or before each target timestamp (no future lookahead), with a maximum age of two median driver sampling intervals; one-observation drivers require exact timing. Native missing or reconstructed drivers are not silently filled or given neutral scores. Driver records used as evidence are protected from other injections. A dependent block or Markov outage can continue beyond its observed trigger even through periods where its driver is absent; pointwise starts always need observed driver evidence. Incomplete driver coverage is recorded. Check alignment and the two-interval tolerance against physical acquisition schedules before interpreting real asynchronous data.

## Temporal patterns

Patterns operate on the ordered **records** in the selected support. They do not infer physically unrecorded timestamps; use prepared regular grids or explicitly scheduled physical-time episodes when elapsed duration matters. Durations in this table are samples, not seconds.

| `pattern` | MCAR | MAR/MNAR | Controls and rate |
|---|---|---|---|
| `pointwise` | Yes | Yes | Random individual points; exact count by default, or calibrated Bernoulli expected rate. Adjacent losses are possible in both modes. |
| `isolated` | Yes | Yes | Mechanism-weighted fixed count; no adjacent artificial missingness or adjacent native NaNs within the support. |
| `block` (default) | Yes | Yes | Mechanism-dependent starts; `block_length` (severity-mapped) or inclusive `block_length_range: [min, max]` sampling each block separately. `block_density` controls the share allocated to blocks, remainder is scored pointwise. Final block can be truncated to preserve artificial budget; native gaps/rebuilt cells do not consume the budget. |
| `monotone` | Yes | No | Remove the final eligible observations in the support, with fixed budget. Use an end-of-stream support for permanent loss. |
| `decay` | Yes | Yes | Increasing sigmoid time weights (`decay_rate`, `decay_center`); exact count by default, or calibrated Bernoulli expected rate. Dependent modes combine time weights with the driver/value score before selection. |
| `markov` | Yes | Yes | Randomly varying outages. `persist` controls probability of staying missing; MCAR uses stationary onset, dependent modes calculate onset hazards from the mechanism and calibrate expected new missing count through the state transitions. |
| `gilbert_elliott` | Yes | No | Hidden good/bad communication states, with `persist`, `good_loss` and `bad_loss`; expected rate, including occasional successful readings during bad periods. |

Fixed-budget mechanism-dependent selection uses logistic random priorities (not independent Bernoulli outcomes) for pointwise/decay positions, block starts and isolated positions. For probabilistic pointwise/decay modes, the logistic offset is calibrated to the requested average; MAR uses a small configurable `base_rate` capped at half the target. That probability floor is not used in exact-count selection. For stationary Markov, onset = rate × (1 − persist) / (1 − rate). Gilbert–Elliott uses the equivalent bad-state occupancy `(rate − good_loss)/(bad_loss − good_loss)`. Dependent Markov limits onset to persistence for monotone expectation calibration, starts outside a gap at the support boundary and reports infeasible requests instead of silently weakening them. No pattern reshapes a dependent mask after sampling.

### Rate control

Set `rate_mode` under the mechanism's `params`. The default `auto` resolves to `exact_count` for pointwise, isolated, block, monotone and decay, and to `expected_rate` for Markov/Gilbert–Elliott. This makes controlled benchmark severity the default wherever compatible with the requested pattern. A legacy explicit MNAR threshold uses its own threshold-defined rate.

- **`exact_count`**: choose exactly `K = floor(target_fraction * eligible_count + 0.5)` new missing records, without replacement. For dependent pointwise/decay, use the ascending priority `log(u / (1-u)) - score`, with independent uniform `u` and the mechanism's driver/value score (plus the log time weight for decay). Choose the first K eligible records. No beta is calibrated, and the selections are not independent Bernoulli outcomes. A larger dependence score favors selection without guaranteeing it. Impossible nonempty counts, counts exceeding `max_fraction`, and infeasible patterns are rejected rather than silently changing severity. Rounding is unavoidable when the requested fraction does not correspond to an integer record count.
- **`expected_rate`**: pointwise and decay calculate beta by binary search, then draw independently from the resulting probabilities. Markov and Gilbert–Elliott calibrate their transition processes as described above. These modes control the expectation, not the exact realized count. An optional `rate_tolerance: 0.02` means only accept realizations within ±2 percentage points of the requested rate. Rejections use the existing bounded retry system and are recorded; if exhausted, the request fails rather than editing the sampled mask. Conditioning on a tolerance changes the accepted distribution, so report it and rejection frequencies. Leave `rate_tolerance: null` (default) to retain the original expected-rate sampling subject to common nonempty/max-fraction constraints.

Only pointwise and decay offer both modes explicitly. Isolated/block/monotone use fixed budgets; Markov/Gilbert–Elliott use a stochastic state process. An incompatible explicit mode raises a configuration error, since trimming or adding individual losses after a state simulation would change its temporal structure. For example, 300 eligible observations and `target_fraction: 0.20` yield exactly 60 new missing records in exact-count pointwise MAR. The same request in expected-rate mode can yield a different count. Episode metadata records the requested and resolved rate mode, rounded target count, actual count/fraction, signed count/rate errors and, when applicable, calibrated expected fraction and beta.

The framework rejects empty effects, impossible fixed budgets and realized fractions above `max_fraction`, and reports those retries. Expected rates are not guaranteed counts; report realized rates and rejection frequencies. Mechanism-score shifts are diagnostics, not acceptance tests: rejecting random realizations merely because the relationship is weak would bias the benchmark toward easy examples. A long outage may traverse natural missing values without counting or modifying them; consequently artificial-mask runs need not describe the combined native/artificial pattern exactly.

The existing generic `missing_values` family (no subtype) remains available for a continuous gap, a full-channel loss, or a synchronized multi-channel interruption. For asynchronous blackout experiments, specify the same physical time interval and multiple target channels, with `duration_unit: seconds`; records are removed within each channel's actual support. Use the scheduler's recurrence controls for repeated/periodic gaps. Mechanism-specific multi-channel runs share the scheduled interval but use independent draws, not a guaranteed identical mask.

## Example plans

Multi-driver MAR with mechanism-initiated, variable-duration blocks:

```yaml
family: missing_values
subtype: mar
duration: 300
duration_unit: samples
schedule:
  channels: [temperature]
params:
  cause_channels: [battery_voltage, activity]
  cause_sides: [low, high]
  cause_weights: [0.7, 0.3]
  slope: 2
  pattern: block
  block_length_range: [3, 15]
  block_density: 1
  target_fraction: 0.15
```

These channel names are illustrative; select scientifically relevant observed drivers for the data being injected. Do not interpret this configuration as evidence that battery voltage or activity actually causes failures in a particular dataset.

The prepared-data demo accepts `--pattern`, `--rate-mode`, `--target-fraction`, `--rate-tolerance`, `--driver-column` (MAR), and `--mnar-side` (MNAR). Its existing default drivers are illustrative, not scientifically approved. SensorScope has quality marks for temperature only: the demo checks unmarked context-driver values against the original raw station file at the same timestamp and requires an accepted target record. This verifies recorded provenance, not sensor calibration or a physical failure relationship. If the raw file is unavailable, the demo refuses to treat the unmarked context as a verified driver.

Value-dependent MNAR with random-duration outages:

```yaml
family: missing_values
subtype: mnar
duration: 300
duration_unit: samples
schedule: {channels: [temperature]}
params:
  side: extreme
  slope: 3
  pattern: markov
  persist: 0.85
  target_fraction: 0.15
```

Value-independent packet loss:

```yaml
family: missing_values
subtype: mcar
duration: 300
duration_unit: samples
schedule: {channels: [temperature]}
params:
  pattern: gilbert_elliott
  persist: 0.9
  good_loss: 0.02
  bad_loss: 0.8
  target_fraction: 0.20
```

Use `representation: drop_records` to remove actual source records instead of inserting NaNs. Ground truth keeps the removed records and their timestamps. To compose long drift/bias/scaling and artificial missingness intentionally, enable `validation.native_gaps_allowed` for the desired long families and `composition.allow_overlap: [[value, missing]]`. Keep overlaps disabled for independent single-defect cases; the engine records hidden value effects if an injected gap hides them later. Ground-truth provenance and generating parameters are not LLM inputs. MCAR/MAR/MNAR are known *synthetic generating mechanisms*, not necessarily uniquely inferable from the final observations. Report uncertainty and context-dependent identifiability separately from missingness localization.

## Verification

`python -m pytest -q tests/test_missingness_patterns.py tests/test_prepared_data_features.py` checks eligibility, reproducibility, rate control, mechanism-dependent starts, multi-driver protection, high-correlation diagnostics, soft MNAR, burst statistics and composition with drift. Execute the complete test suite before releasing a dataset. Dataset-specific realism, pattern prevalence, driver choice and benchmark split selection still require experiments; TSGap-inspired simulation alone cannot establish them.
