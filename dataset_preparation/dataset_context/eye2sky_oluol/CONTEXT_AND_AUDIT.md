# Eye2Sky, station OLUOL

**Role: main dataset.** Air temperature is the best-supported sensor in Phase 1. Humidity should not be used for level, gain, stuck or saturation defects.

## What it is

A roof-top weather station in Oldenburg, Germany, from 1 April 2022 to 31 March 2023. One value per minute, 525,600 minutes, in UTC. Each stamp marks the end of the minute.

| Sensor | Measures | Usable minutes in long stretches | Second instrument |
|---|---|---|---|
| GHI, DHI, DNI | Total, diffuse and direct sunlight | 487,559 to 502,797 (DHI 471,802) | OLWIN: within about 1.4 % |
| GTI | Sunlight on a 30° south-facing plane | 521,096 | None |
| T | Air temperature | 521,958 | OLWIN: 0.0 K; weather service: about 0.1 K |
| RH | Relative humidity | 480,489 | OLWIN: +6.1 %RH |

## What we accept

Finite, flag 0, and equal in the flagged and cleaned files. The cleaned file alone is not enough. It keeps thousands of suspicious values and contains 279 interpolated cleaning minutes per sunlight channel.

## What we found

- **The clock is good.** 0.02 minutes from the second station, about 2 minutes from sunrise and sunset.
- **DNI is not measured separately.** The logger calculates it from GHI and DHI. Checking that the three agree proves nothing.
- **Humidity is wrong in a known way.** It reads too high, more so each month, and stops at 100 % while the neighbour shows 92 to 96 %. The longest flat stretch lasts 43 hours without a flag.
- **The calibration may change.** 13 April and 10 May 2022, 1 February and 27 February 2023. We saw no clear step, but do not let a window cross these dates for sunlight.
- **Temperature is flat for 1,080 minutes on calm days.** These minutes are flagged and look natural.

## Confirmed and plausible events

The eclipse of 25 October 2022 and the heat of 19 July 2022 are real. Cloud edges push sunlight above the clear-sky value; that is normal.

## How to use it

- Temperature: any defect. Use at least 1,440 minutes for stuck, and the new rule for noise.
- Sunlight: daylight only. For bias, drift and gain, use K of 1 or more and show the other sunlight channels.
- For defects present from the first minute, add OLWIN (same Zenodo record, 12804613).
- Humidity: missing data and time defects. Value defects only below 90 %.

## Not known

Calibration dates before February 2023, the exact clock protocol, and whether the tilted sensor has a constant error.

Files: [team context](eye2sky_oluol_context.yaml), [model context](llm_input_context_NO_LABELS.yaml), [literature](../../research_notes/01_eye2sky.md), [usable stretches](../../data_for_injection/SEGMENT_RULES.md).
