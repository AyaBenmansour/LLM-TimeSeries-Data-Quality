# Utrecht rooftop solar power

**Role: main dataset for time defects.** It offers the most independent units. Absolute power is not certified.

## What it is

AC power of 175 home solar systems around Utrecht, one value per minute, 2014 to 2017, in UTC. There is a raw file and a filtered file.

## What we accept

A minute counts if the raw and filtered values are equal and the sun is more than 10° above the horizon. A system-day counts if 98 % of its daylight minutes pass. That gives 115,748 system-days.

| Raw against filtered | Cells |
|---|---|
| Equal and positive | 123.6 million |
| Equal and zero | 36.5 million |
| Set to zero by the filter (mostly small negative night values) | 94.9 million |
| Deleted by the filter | 20.0 million |
| Gap filled with zero | 7.4 million |

## What we found

- **No interpolation** among accepted values.
- **The clocks look right.** Systems peak when their roof direction says they should. Lasting errors above roughly 20 minutes are ruled out. Short or small ones are not.
- **43 systems have steady gain** compared with the others. 61 do not, and 71 have too few months to tell.
- **The filter shapes the defects.** It removed long constant runs and values above capacity. Any injected stuck value or spike is therefore unlike the rest and easy to spot. Report a simple rule as baseline.

## Confirmed events

The eclipse of 20 March 2015 lowered the median output from 3.8 % to 0.9 % of capacity across 59 systems. The model should not call it a defect.

## How to use it

- Shift, jitter, clock drift, duplicates: any listed day.
- Missing data: not injected here, because about 11 % of daylight minutes is already missing (rule of 25 December 2026).
- Stuck: daylight windows of 300 to 600 minutes.
- Bias, drift, gain: stable systems only, K of 1 or more, with at least three neighbours shown.
- Do not use bursts. Clouds are faster than the protocol's threshold.
- To test daylight-saving errors, create a local-time copy first. There are eight dates.

## Not known

Meter accuracy, clock synchronisation, inverter models, snow and soiling. The published filter script is not exactly the version that made the files.

Files: [team context](utrecht_pv_context.yaml), [model context](llm_input_context_NO_LABELS.yaml), [literature](../../research_notes/02_utrecht_pv.md), [usable stretches](../../data_for_injection/SEGMENT_RULES.md), [stability per system](../../test_results/utr_system_eligibility.csv).
