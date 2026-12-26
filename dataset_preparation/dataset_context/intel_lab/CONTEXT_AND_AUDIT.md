# Intel Berkeley Lab

**Role: limited.** Temperature can carry short value defects. Light and most time defects should be avoided.

## What it is

Ten battery-powered sensors in one office laboratory, 29 February to 6 March 2004. Temperature and light, one reading about every 30 s, many of them lost by the radio network.

## What we accept

Original records from the "clean, not interpolated" files. All 123,546 uniquely matched rows equal the raw data, so nothing was cleaned or repaired. The interpolated files are not used.

| Problem | Size | Action |
|---|---|---|
| Clocks fall behind on 2 March 2004 | All ten sensors, up to 50 minutes | Drop the whole day |
| Missing records | 11 to 65 % | Longest stretches are in motes 22, 23 and 45. Mote 33 has none |
| Light saturates at 1847.36 lux | 1,385 rows in mote 34, 70 in mote 45 | Exclude by value |
| Light has only 128 levels | All motes | Avoid noise, stuck and offset tests |

## What supports the sensors

Only neighbouring sensors and a datasheet for a part we inferred. The publisher gives no accuracy guarantee. Batteries failed weeks later, so that known problem does not affect this week.

## How to use it

- Temperature: spikes, glitches, global bursts, hard-over in windows of 100 to 300 records.
- Bias and drift: K of 0.5 or more, with neighbouring motes shown.
- Missing data: not injected here, because 13 to 65 % is already missing (rule of 25 December 2026). Native gaps stay as they are.
- Do not use jitter, clock drift or duplicates. The native timing is already irregular.
- Do not use the author-injected fault files. Their "bias" is a frozen constant and their "drift" a noisy step.

Because all sensors share one room, treat the week as few independent cases. Lamps cause real jumps in light.

Files: [team context](intel_lab_context.yaml), [model context](llm_input_context_NO_LABELS.yaml), [literature](../../research_notes/04_intel_sensorscope.md), [usable stretches](../../data_for_injection/SEGMENT_RULES.md).
