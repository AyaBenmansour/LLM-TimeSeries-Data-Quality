# How the segments were made

26 December 2026. A segment is a long piece of good data where a defect may be injected later. It is not the window shown to the LLM: windows are cut after injection.

There are two lists. `segments_long.csv` is for drift, bias and scaling. `segments_short.csv` is for all other defects.

## Rules for every dataset

| Rule | Long list: drift, bias, scaling | Short list: all other defects |
|---|---|---|
| Minimum length | 300 readings | 100 readings |
| Interpolated reading | Stays in | Segment is cut |
| Missing reading | Stays a gap | Segment is cut (Intel and SensorScope: see below) |
| Rejected reading (fault code, failed check, hand repair) | Segment is cut | Segment is cut |
| Hole of more than 10 readings in a row | Segment is cut | Segment is cut |
| Unexplained jump | Stays in, and is counted | Stays in, and is counted |

- **Development and test never mix.** A segment is cut where one ends and the other begins.
- **Known real events are removed:** two solar eclipses and the July 2022 heat.
- **Drift needs a neighbour** present for at least 80 % of the segment. So do scaling (except in batch) and a bias or scaling that covers the whole window.
- **The two lists cover the same data.** Do not use one place twice.

The limits 300, 100, 10 and 80 % are our choices. They are not in the protocol.

## Eye2Sky

| | |
|---|---|
| Sensors | GHI, DNI, DHI, tilted sunlight, temperature, humidity |
| Split | The year is cut into blocks of 14 days: one development, two test, and so on. The first day of each block is not used, so that neighbouring blocks stay apart |
| Extra cuts | Night, for sunlight (sun below 10°). Station work on 10 May 2022. Sunlight before 13 April 2022, and around 1 February 2023 when new calibration values were loaded. Humidity at 100 %, where the sensor is stuck at its limit |
| Neighbour | The same sensor at the second station |

| Sensor | Not allowed | Why |
|---|---|---|
| Temperature, GHI, DNI, DHI | Nothing | |
| Tilted sunlight | Drift, scaling, whole-window bias | The second station does not measure it |
| Humidity | Drift, scaling, whole-window bias, saturation | It reads about 6 % high and is already clipped at 100 % |

## Batch distillation

| | |
|---|---|
| Sensors | Ten temperatures, PY23, PDI702, FT703, FT704 |
| Data used | Normal runs, operation phase only (no startup or shutdown) |
| Split | By operating point: 11 runs for development, 22 for test |
| Extra cuts | For the flow sensors, moments the publisher marked as disturbed |
| Neighbour | Two other temperatures of the same run |

| Left out completely | Why |
|---|---|
| Both ethanol runs | More than half of the rows were interpolated |
| Water mixture op004, op007, op010 | 8 to 11 % interpolated, so no clean stretch of 100 seconds |
| PDI701 | Its zero moves with the pressure |
| FYI702, LS701, LS702 | Artificial flow values; switches that hardly change |

| Sensor or run | Not allowed | Why |
|---|---|---|
| T701, T705, T711, T712, pressures, flows | Drift | No neighbour follows them well enough |
| Pressures, flows | Scaling | Same reason |
| All except T703 and T709 | Whole-window bias | No reliable reference |
| All | Whole-window scaling | No reliable reference |
| Flows in runs with marked disturbances, and in water op001 and op035 | Spike, glitch, bursts, noise, hard-over | Gas bubbles make the same shapes |
| PY23 in water op003, op014, op021, op028 | Spike, bursts, bias | The process itself changes the pressure in steps |
| Water op001 and op035, acetone op006 | Stuck, noise | Stored with one decimal, so naturally flat |

## Utrecht

| | |
|---|---|
| Systems | The 43 whose level and clock are stable over the years, out of 175. ID001 has no segment, because it stopped before its test period |
| Split | By system and by year: 13 systems in 2014 and 2015 for development, 30 other systems in 2016 and 2017 for test |
| Extra cuts | Night (sun below 10°), so a segment never exceeds one day. Readings the publisher removed or changed |
| Neighbours | The three systems that follow it best |
| Missing values | Small gaps stay in the long list. In 13 % of the long segments, more than 5 % is missing: check `missing_share` before using one |

| System | Not allowed | Why |
|---|---|---|
| All | Missing values (MCAR, MAR, MNAR) | About 11 % is already missing in a typical system |
| ID009, ID084, ID111 | Saturation | The inverter already clips the power |

## Intel Lab

| | |
|---|---|
| Sensor | Temperature only. Light is left out: lamps switch on and off |
| Split | 29 February and 1 March 2004 for development, 3 to 6 March for test |
| Extra cuts | The whole of 2 March, when the clocks fell behind. A pause of more than 150 seconds between two records |
| Missing records | Shorter pauses stay inside the segment, in both lists, because records are lost all the time |

| Mote | Not allowed | Why |
|---|---|---|
| All | Drift, scaling | A third or more of the untouched windows already look drifted |
| All except 22, 23, 45 | Bias | Too many gaps |
| All | Missing values | 13 to 65 % is already missing |
| All | Jitter, daylight-saving error | Times already jitter; no clock change in this period |

## SensorScope

| | |
|---|---|
| Sensor | Air temperature. Node 9 is left out: fault codes, repairs, almost no supply voltage |
| Split | Up to 20 September 2007 for development, from 22 September for test. 21 September is not used |
| Extra cuts | Fault codes and hand repairs. A pause of more than 300 seconds |
| Neighbours | Two other nodes, nodes 15 and 20 only if nothing else exists |

| Node | Not allowed | Why |
|---|---|---|
| 15, 20 | Bias, drift, scaling, bursts | They read warm on some days, without explanation |
| 6, 18, 19 | Bias, drift, scaling | Recorded for a few days only |
| 2, 18 | Noise | Naturally noisy |
| All | Whole-window scaling, daylight-saving error | No reliable reference; no clock change in this period |

**Weak spot:** no development segment for drift, because the chosen neighbours were not recording yet.

## To respect when placing a defect

These rules depend on the exact place, so they are not in the lists:

1. **Clouds.** On sunlight and solar power, put noise, glitches, contextual bursts and bias under a steady sky.
2. **Unexplained places.** Do not put a defect of the same family on or next to one. They are listed in `exclusions_and_splits/unexplained_places_*`.
3. **Flat stretches.** Do not put a stuck value where the signal is already constant.
4. **Saturation.** Choose a place that reaches the simulated limit.
5. **SensorScope:** never hold the value -1.000. It is the network's own fault code.

## Columns of the lists

| Column | Meaning |
|---|---|
| `segment_id` | Name of the segment |
| `dataset`, `unit`, `channel` | Where it comes from: station, run, system, mote or node, and sensor |
| `split` | `dev` or `test` |
| `start`, `end`, `n` | First and last reading, number of readings |
| `missing_share`, `interpolated` | Share missing, number of interpolated readings |
| `neighbour_share` | Share of readings with the first neighbour present |
| `unexplained_points`, `_runs`, `_steps` | Number of unexplained places inside |
| `defects` | What may be injected |

Made by `scripts/make_segments.py`, checked by `scripts/check_segments.py`.
