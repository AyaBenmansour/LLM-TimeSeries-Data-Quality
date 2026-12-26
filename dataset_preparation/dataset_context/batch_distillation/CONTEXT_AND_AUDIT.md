# Batch distillation plant

**Role: main dataset, after exclusions.** Its temperatures are strong carriers for value defects. "Normal" here means no anomaly an expert judged relevant. It does not mean fault-free sensors.

## What it is

A laboratory distillation column logged once per second: 119 experiments, 38 of them labelled normal. We use the operating phase of normal runs only.

## Which runs

| Step | Runs left |
|---|---|
| Labelled normal | 38 |
| Remove both ethanol runs (about 58 % interpolated rows) | 36 |
| Keep runs with at least one 100 s stretch without interpolation | 33 |
| Flow sensors: runs with no annotated flow event | 13 |

In runs op001 and op035, ignore FYI702 only. It is all zero in the first and a replay from another day in the second.

## Sensors

| Sensors | Support | Note |
|---|---|---|
| T703, T709 (boiling liquid and lower column) | Good | Agree with the other fluid sensors to about 1 K before heating |
| T705, T711, T712 (upper column) | Good | Vary very little, so use offsets of at least 0.5 K |
| T701, T702, T704, T706, T708 (heaters) | Weak level, good for short defects | Nominal ±0.95 K |
| PY23 (system pressure) | Fair | Close to its setpoint in 36 of 38 runs (reported) |
| PDI701 | **Contradicted** | Reads −0.5 to +0.7 mbar with no flow, depending on pressure |
| PDI702, FYI702 | Weak | FYI702 is ±15 % |
| FT703, FT704 (flows) | Weak | Real bubble peaks in 23 normal runs |
| LS701, LS702 (level switches) | Not for value defects | One is constant. The other drops to 0 for 171 single seconds in 22 runs |

## What we found

- **The interpolation mark is missing in three of the four ethanol runs.** We missed this at first; see [the analysis report](../../03_analysis_and_reproduction.md).
- **Normal runs contain annotated events.** The per-second label stays 0, so filtering on it does not help.
- **The local label archive is outdated.** Version 1.1.4 adds 32 events. Our event list uses it.
- **Times were rebuilt** on a whole-second grid. Native timing errors can no longer be seen.

## Real defects in the anomalous runs

Useful as an outside test, never as clean data: added noise in op009, op015 and op016; a 0.02 °C/s ramp on T703 in op008; logging interruptions in op004 and op011. They were made while the controller was running, so other sensors reacted too. Injection into stored data does not reproduce that.

## How to use it

- Temperatures: spikes, glitches, global bursts and hard-over in 100 to 600 s windows. Offsets too, except on T705, T711 and T712, which need 0.5 K.
- Stuck on temperatures: 4,320 s and severity 0.5 or more. 21 of the 36 admitted runs are long enough. Such windows contain interpolated seconds. They keep their value and are never scored; whether that is acceptable for a stuck window still has to be shown.
- Never join two runs.

## Not known

Calibration dates, sensor ranges, and the cause of the PDI701 offset.

Files: [team context](batch_distillation_context.yaml), [model context](llm_input_context_NO_LABELS.yaml), [literature](../../research_notes/03_batch_distillation.md), [usable stretches](../../data_for_injection/SEGMENT_RULES.md), events (`exclusions_and_splits/batch_events_v1.1.4_PRIVATE.csv`, local only).
