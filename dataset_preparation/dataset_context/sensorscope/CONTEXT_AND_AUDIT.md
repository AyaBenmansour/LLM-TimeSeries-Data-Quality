# SensorScope, Grand St Bernard

**Role: supporting.** Mountain air temperature with regular timing and an independent weather station nearby.

## What it is

Ten wireless stations on an alpine pass, September and October 2007, one reading every 2 minutes. Times are Swiss summer time, UTC+2 throughout.

## What we accept

Records whose temperature equals the raw station file: 81,302 of 81,353. The other 51 were repaired by hand by the publishers and are dropped.

| Native problem | Where | Action |
|---|---|---|
| Frozen at −1.000 °C for 26 readings | Node 9, 18 September | Excluded |
| Repaired values and a doubtful peak | Node 2, 17 September | Excluded |
| Repair rising exactly 1 °C per step | Node 29, 30 September | Excluded |
| Leftover fault code −1.000 °C | Node 29, 26 September 14:12:03 | Excluded |
| Likely real glitch of −1.7 K | Node 2, 18 September 15:41:59 | Excluded |
| Reads up to 2.8 K high (node 15) and 1.7 K high (node 20) for some days | Nodes 15 and 20, 26 to 29 September | Not used for offsets, drift, scaling or bursts |
| 27 fault codes, 19 repairs, supply voltage near 0 | Node 9 | Whole node dropped |
| Jump of +6 °C, cause unknown | Node 15, 25 September | Excluded, not labelled |
| Near-duplicate records | 46 | Keep the first |

## Comparison with MeteoSwiss

- **Level.** Nodes read 0.45 to 1.83 K warmer at night. Place and housing may explain it. Do not claim absolute accuracy.
- **Drift.** Node 15 rises by 0.08 K per day and node 2 by 0.06. Node 20 probably drifts too. Nodes 7 and 17 do not. For node 29 the data cannot tell.
- **Clock.** No delay at the 10-minute resolution of the reference.

One day of native drift is at most 0.08 K. The smallest injected drift is about 1.2 K. Windows of one day are therefore safe. A window over the whole period is not: node 15 moves by about 1.8 K.

## How to use it

- Spikes, glitches, global bursts, offsets, hard-over, missing data, shift, jitter, clock drift: yes.
- Stuck: 600 to 1,440 records and severity 0.5 or more.
- Drift: nodes 2, 7, 15, 17, 20 and 29, one day at most.
- Offset from the start: K of 1 or more, with the MeteoSwiss series shown.
- Do not use the author-injected fault files.

## Not known

Exact node positions and any calibration check after deployment.

Files: [team context](sensorscope_context.yaml), [model context](llm_input_context_NO_LABELS.yaml), [literature](../../research_notes/04_intel_sensorscope.md), [usable stretches](../../data_for_injection/SEGMENT_RULES.md).
