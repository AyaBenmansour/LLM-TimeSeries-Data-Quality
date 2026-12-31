# What was added for the prepared data

26 December 2026. These additions let the injector follow the [team decisions](../../dataset_preparation/TEAM_DECISIONS.md) on the [prepared data](../../dataset_preparation/data_for_injection/README.md).

**Everything is off by default.** An existing config gives exactly the same output as before. [`configs/prepared_datasets.yaml`](../configs/prepared_datasets.yaml) switches the additions on.

| Addition | Why | Setting |
|---|---|---|
| MCAR, MAR, MNAR | They did not exist | `family: missing_values`, `subtype: mcar`, `mar` or `mnar` |
| Local hard-over | The held value may be abnormal here but normal for the whole series | `range: local` |
| Values stored like the sensor | Extra decimals revealed the defect | `validation.store_like_sensor: true` |
| Noise scaled on the segment | On rounded signals the old scale was zero | `scale_source: segment` |
| Drift, bias and scaling over existing gaps | Such gaps must stay gaps, not block the defect | `validation.native_gaps_allowed` |
| Share of duplicated readings | Before, every reading of the interval was copied, whatever the severity | `fraction` of `duplicate` and `near_duplicate` |
| Rebuilt values never scored | Their true value is unknown | `adapter.scorable_col`, then `scorable` in the masks |

## Try it

```sh
cd defect_injection
python examples/inject_prepared_segment.py eye2sky drift --plot drift.png
python examples/inject_prepared_segment.py sensorscope missing_mar --severity 0.8
python examples/inject_prepared_segment.py --check
```

The script picks a random development segment that allows the defect. It computes the scale *S* on the whole recorded series of that sensor within the same split. `--check` tries every allowed defect on a few segments per dataset and writes nothing.

## Severity, strength and length

`--severity` goes from 0 (mild) to 1 (strong) and sets strength and length together. Each can also be set alone:

```sh
python examples/inject_prepared_segment.py eye2sky bias --severity 0.8
python examples/inject_prepared_segment.py eye2sky bias --strength 1 --length 0   # strong but short
python examples/inject_prepared_segment.py eye2sky bias --duration 120            # exactly 120 readings
```

In a config or plan, the same settings are `severity`, `severity_magnitude`, `severity_duration`, and `duration` with `duration_unit: samples`.

*S* is the normal spread of the whole series. Lengths are in readings, for a reference length of 300.

| Defect | Strength, from severity 0 to 1 | Length, from severity 0 to 1 |
|---|---|---|
| Spike | 3 to 7.5 *S* | 1 |
| Glitch | 3 to 6 × local spread | 1 |
| Burst, global | 3 to 6 *S* | 3 to 10 |
| Burst, contextual | 3 to 6 × local spread | 3 to 10 |
| Bias | 0.25 to 3 *S* | 60 to 300 |
| Drift | 0.25 to 3 *S* at the end | 90 to 300 |
| Scaling | Gain 1.25 to 3, or 0.75 to 0.25 | 10 to 50 |
| Noise | Spread multiplied by 1.5 to 3 | 30 to 150 |
| Stuck | None: a normal value is held | 15 to 150 |
| Hard-over | 3 to 7.5 *S*, or × local spread | 15 to 150 |
| Saturation | Cut at the 95 % down to the 70 % quantile | 10 to 50 |
| Missing values | 2 to 30 % of the interval | Interval of 300, or the whole segment if shorter |
| Duplicated timestamps | 1 to 10 % of the interval | Interval of 300, or the whole segment if shorter |
| Time shift | 1.5 to 10.5 sampling steps | To the end of the segment |
| Clock drift | Rate of 0.0001 to 0.01 | To the end of the segment |
| Time jitter | Up to half a sampling step | 5 to 30 |
| Daylight-saving shift | Always one hour | To the end of the segment |

- Bias and scaling over a whole window last as long as the segment, whatever the severity.
- With the MNAR limit rule, the missing share does not follow severity strictly. It depends on how many values of the interval lie beyond the limit.

These values were recomputed from the protocol's formulas on the five datasets: 637 cases, no error.

## Drift

The error grows until the last reading of the series, where it is largest. The script therefore ends the series there. `end_mode` still offers the other endings, such as `recovery`, where the error returns to zero.

## Missing values

The mechanism works over a scheduled interval (`duration`). The default target is 2% to 30% of eligible measured values, depending on severity. Pointwise and decay default to exact-count control, with `rate_mode: expected_rate` available for probabilistic sampling. Markov and Gilbert–Elliott use expected rates; optional `rate_tolerance` constrains realized rates without modifying the sampled pattern. See [the updated missingness specification](missingness.md) for all patterns, rate control, eligibility and examples.

| Subtype | Where gaps start | Main settings |
|---|---|---|
| `mcar` | Independent of measurements | Seven patterns; fixed or expected rate |
| `mar` | More often when one or more observed drivers are high/low | `cause_channel` or `cause_channels`, weights, directions, slope |
| `mnar`, `rule: soft` (default) | More often for high, low or extreme target values | `side`, `slope` |
| `mnar`, `rule: limit` (legacy opt-in) | All eligible values beyond an explicitly selected threshold | `side`, `limit_source`; not a default hardware assumption |

- MAR requires varying, measured, timely driver observations. Driver-target correlations are stored as diagnostics, not used to reject MAR; correlation does not establish MNAR.
- Driver records used as evidence are protected against other injected defects.
- MNAR defaults to a soft, value-dependent probability, requiring no hardware limit. The injection parameters remain private ground truth; detection of a mechanism is not necessarily identifiable from a single corrupted window.
- At most half of eligible target observations may be newly missing by default. Existing NaNs and non-scorable values are not counted as new missing values.
- Leaving out `subtype` keeps the old behaviour: one gap without a mechanism.

## Hard-over

With `range: local`, the held value lies outside the Tukey fences of the 8 readings on each side, and inside those of the whole series. Its size uses the local scale, as for a glitch. With `range: global`, nothing changed.

## Storage

The injector learns from the clean values how the sensor writes them: fixed decimals, a list of levels (Intel and most batch temperatures), or single precision. Injected values follow it. Utrecht power has no visible rounding, so its values stay as computed.

## Choices to confirm

| Choice | Value |
|---|---|
| Reference length for durations | 300 readings, provisional |
| End of a drift | Grows until the end of the series |
| MNAR default | Soft value-dependent sampling; no assumed physical threshold |
| Time shift and clock drift | Last until the end of the segment. A shorter shift would put readings on top of their neighbours |
| Negative sunlight and solar power | Kept, because a real bias can cause them. In a small trial at medium severity, 13 of 30 bias cases on each solar dataset went below zero. These cases are easier to find, so report them separately |
| MAR causes | Example script's provisional drivers only; researchers specify scientifically justified drivers for each experiment |

## Tests

`tests/test_prepared_data_features.py` covers each addition.
