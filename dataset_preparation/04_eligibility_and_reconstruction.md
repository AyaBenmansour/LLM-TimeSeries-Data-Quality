# What to inject, where, and how to treat filled values

> **Update, 25 December 2026.** This page describes the older matrix, which depends on parameter values and on the unfinished injector. For which defect fits which sensor, use [06_defect_suitability_per_dataset.md](06_defect_suitability_per_dataset.md).

The full list has 840 rows: [eligibility_matrix.csv](defect_suitability/eligibility_matrix.csv). Each row gives the status, the reason, the conditions, the measured rate and the evidence numbers. This page explains it.

## The four statuses

| Status | Meaning | Count |
|---|---|---|
| Eligible | Use it with the published masks and the injector's own acceptance rules | 325 |
| Conditional | Use it only with the stated limit, protocol change or companion sensor | 379 |
| Unverified | Nothing speaks against it, but a needed check could not be made | 34 |
| Excluded | Do not use it | 102 |

Three columns are kept apart, because they answer different questions:

- `documented_screening`: did the publisher test for this kind of defect?
- `independent_reference`: does a second instrument support the sensor? It describes the sensor as a whole.
- `measured_feasibility`: can the defect be placed so that it is visible?

A sensor can score well on one and badly on another. Humidity in Eye2Sky was tested by the publisher and is contradicted by its neighbour.

## Three examples

- **Offset on Eye2Sky temperature: eligible.** The smallest injected offset is 1.85 K. The second station shows no native change above 0.1 K between months. The label cannot be confused with a native step.
- **Stuck on batch T703: conditional.** The boiler temperature moves slowly. In 600 s, no random hold would be visible. In 4,320 s, 56 % are at medium severity.
- **Fast burst on GHI: excluded.** The protocol asks for an onset faster than nature. Cloud edges are already that fast, so no daylight draw passed.

## By family

| Family | Best sensors | Main condition elsewhere |
|---|---|---|
| Spike, glitch | All temperatures. PY23 for spikes | Sunlight and power: the spike exceeds what the sun can deliver, so a range check finds it. Report that check as a baseline. Flow sensors: only the 13 runs without annotated events |
| Burst, global | All temperatures | Excluded for GHI, DNI, tilted irradiance, power and humidity |
| Burst, contextual | Temperatures, severity 0.5 or more | Report how many draws were rejected |
| Bias from inside | Eye2Sky and SensorScope temperature, T703, T709, heaters | Sunlight and power: K of 1 or more, with companion sensors. Clouds imitate milder steps in 24 to 72 % of windows |
| Bias or gain from the start | Eye2Sky temperature (bias) | Needs the second station, neighbouring roofs or MeteoSwiss in the prompt |
| Drift | Eye2Sky temperature | SensorScope: one day at most. Batch: 600 s at most, or K of 1 or more |
| Scaling | None without conditions | Window long enough for the signal to move; strong gains |
| Noise | None without conditions | Needs the changed noise rule and rounding |
| Stuck | Daylight irradiance and power, PDI702, PY23 | Temperatures: long windows and severity 0.5 or more |
| Hard-over | All temperatures, PY23 | As for spikes |
| Saturation | Irradiance, temperatures, pressures | Choose windows that reach the cap. It is an artificial cap, not a hardware limit |
| Missing: MCAR and all patterns | Nearly everything | Intel: only motes 22 and 45, because gaps are already common |
| Missing: MAR, MNAR | None yet | Generator must be written |
| Shift, jitter, progressive | Eye2Sky, Utrecht, SensorScope | Batch: whole-second stamps hide small errors |
| Duplicates | Eye2Sky, Utrecht, batch | SensorScope: remove 46 native near-duplicates first |
| Daylight saving | None without conditions | Needs a local-time copy of Eye2Sky or Utrecht |

"All temperatures" means Eye2Sky T, the ten batch temperatures, Intel and SensorScope, unless the matrix says otherwise.

<a id="windows"></a>
## Windows

| Data | Short defects (spike, glitch, burst, gaps) | Bias, drift, noise | Stuck |
|---|---|---|---|
| Eye2Sky temperature | 100 to 600 min | up to 600 min for mild sizes; longer for K of 1 or more | 1,440 to 4,320 min |
| Eye2Sky sunlight, Utrecht power | 100 to 300 min, daylight | 300 to 600 min, daylight | 300 to 600 min, daylight |
| Batch temperatures | 100 to 600 s | up to 600 s | 4,320 s |
| Batch flow and pressure | 100 to 300 s | 600 s | 300 s or more |
| SensorScope | 100 to 600 records | up to 720 records (one day) | 600 to 1,440 records |
| Intel temperature | 100 to 300 records | 100 to 300 records | not verified |

These lengths are the reference window. Prompts may show more context around it.

## Protocol changes needed

1. **Noise.** Use the spread of the local segment after removing its trend. If it is below one resolution step divided by √12, use that floor. With this rule the target ratio was met within 25 % in at least 98 % of tested segments for batch, SensorScope and daylight signals at 300 samples or more, and in 53 to 80 % for Eye2Sky temperature.
2. **Rounding.** Round to the sensor's resolution after injection. Keep the unrounded value in the private record.
3. **Realistic photodiode fault.** For whole-window faults in Eye2Sky sunlight, change GHI, DNI and DHI together. Label the single-sensor version as a separate case.
4. **Acceptance log.** Save every rejected draw. Low acceptance means the accepted windows are special.
5. **Two sizes in the record.** Store severity in units of `S` and in physical units.

## Which tasks can be scored

| Task | Scoring truth | Limit |
|---|---|---|
| Detect | Injected or not | Judge false alarms on the untouched twin and on confirmed events |
| Classify | Injected family | Do not penalise a pair the window cannot separate, such as slow drift and a real trend without a companion. Decide such pairs in advance |
| Localise | Changed cells | For saturation, only the cells actually clipped |
| Size (`quantify*`) | Injected K and physical size | With conditions, only where native change is far smaller |
| Repair (`mitigate*`) | The recorded value before injection | Never a filled value. Report the change to untouched cells separately |

Tasks marked `*` in the matrix are valid only when the row's conditions hold.

## Filled and reconstructed values

| Kind of value | May the model see it? | May it be a scoring truth? |
|---|---|---|
| Recorded value, accepted | Yes | Yes, if we changed it |
| Interpolated by the publisher and marked | Long defects: yes, value kept and position known only to the team. Short defects: split around it. Never turned into a gap | **Never** |
| Interpolated and not marked (batch ethanol runs) | No | **Never** |
| Repaired by hand (51 SensorScope values, 279 Eye2Sky cleaning minutes per sunlight channel) | No | **Never** |
| Replayed or constant placeholder (FYI702 in op001, op035) | No | **Never** |
| Natively saturated or clipped | Yes | No for value repair |
| Native gap | Stays a gap | No |

If we ever fill a gap ourselves, mark it as filled in the prompt and leave it out of every score. We did not fill anything.

## Leakage rules

- Only `dataset_context/<dataset>/llm_input_context_NO_LABELS.yaml` goes to the model.
- Use neutral window names. Dataset filenames contain words such as "anormal".
- Do not reveal exclusion dates, splits, severity, or the reference spread.
- If a companion sensor is shown, take it from the recorded data, and say that it may itself be imperfect.
- Apply rounding and time formatting to clean and injected windows alike.
