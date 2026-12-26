# Which cells may be used, and for what

These files list the parts of each dataset that are safe to inject into. They describe the data before any injection. Nothing here says that a value is physically true.

**Team only.** Never pass these files, or any filename or date from them, to the evaluated model.

## Four separate questions

Keep one flag per cell for each question. A single "clean" flag cannot answer all four.

| Flag | Question | Rule |
|---|---|---|
| `provenance_ok` | Is this the value the sensor recorded? | Matches the raw file and is not marked as filled |
| `injection_ok` | May we change this cell? | `provenance_ok`, and outside every row of the exclusions file with `blocks_injection = 1` |
| `context_ok` | May the model see this cell? | `provenance_ok`, or an exclusion with `allowed_as_context = 1`. Interpolated values keep their value, for long defects only; the model is not told where they are |
| `scoring_ok` | May a repair be scored here? | `injection_ok` **and** changed by the injector |

Filled, interpolated, replayed or hand-repaired values never have `scoring_ok`.

## Files

On GitHub: `exclusions_*.csv`, `unexplained_places_*.csv` and `splits.csv`. The others stay local, because `data_for_injection/segments_long.csv` and `data_for_injection/segments_short.csv` replace them for injection.

| File | Content | Key |
|---|---|---|
| `eye_segments.csv` | Unbroken stretches of at least 100 minutes per channel | channel, start, end (UTC) |
| `utr_eligible_days.csv` | System-days with at least 98 % accepted daylight minutes | system, day (UTC), stability class |
| `bat_segments.csv` | Unbroken stretches of at least 100 seconds per run and sensor | run, sensor, start, end (time of day) |
| `int_segments.csv` | Stretches of at least 100 records, no gap above 150 s | mote, start, end (local time) |
| `ssc_segments.csv` | Stretches of at least 100 records, no gap above 300 s | node, start, end (UTC+2) |
| `exclusions_*.csv` | What was removed and why | as above |
| `short_*.csv` | **Use for short defects** (spike, glitch, burst, noise, flat lines, missing, timestamps). Recorded values only; split around everything else | entity, channel, start, end, n |
| `long_*.csv` | **Use for long defects** (drift, bias, scaling). Time order kept. Interpolated cells keep their value, native gaps stay gaps, invalid cells split | entity, channel, start, end, n, rebuilt, native_gap |
| `unexplained_places_*.csv` | Every unexplained place left in. Do not inject the same defect family on or next to it | entity, channel, kind, start |
| `splits.csv` | Development, test and held-out events | unit, dates |
| `batch_events_v1.1.4_PRIVATE.csv` | All annotated plant events, sorted into physical, flow artefact, sensor defect and mixed | run, begin, end |

## How to draw a window

1. Pick a unit from `splits.csv`. Every variant made from one reference window stays in that split.
2. Take a stretch from `short_*` or `long_*`, depending on the defect, that is at least as long as the reference window. For Utrecht, the lists hold minutes with the sun more than 10° above the horizon. Read the values from the raw file: the filtered file writes 0 in some minutes where nothing was recorded.
3. For Intel and SensorScope, keep the original record times. Absent records stay absent.
4. For batch windows longer than about 1,900 s, interpolated seconds are unavoidable. Keep their value, use such windows for long defects only, and leave those seconds out of scoring. Never turn them into gaps: that would add an unlabelled missing-data defect.
5. Save the untouched window before injecting. It is the scoring truth and also the control case.

Rebuild with `scripts/make_masks.py`, `scripts/make_windows.py` and `scripts/make_splits.py`.
