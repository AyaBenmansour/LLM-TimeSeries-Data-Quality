# Coverage and diversity

> **Update, 25 December 2026.** This page describes the older matrix, which depends on parameter values and on the unfinished injector. For which defect fits which sensor, use [06_defect_suitability_per_dataset.md](06_defect_suitability_per_dataset.md).

## How well each defect is covered

Numbers in brackets count variables. "Strong" means eligible in at least three datasets, "adequate" in two, "thin" in one.

**Update, 25 December 2026:** no missingness is injected in Intel and Utrecht any more, because much is already missing there. The missing-data rows below show the earlier state; [page 06](06_defect_suitability_per_dataset.md) governs.

| Defect | Eligible in | Conditional in | Coverage |
|---|---|---|---|
| spike | Eye2Sky (1); Batch (11); Intel (1); SensorScope (1) | Eye2Sky (5); Utrecht (1); Batch (5); Intel (1) | strong |
| glitch | Eye2Sky (1); Batch (10); Intel (1); SensorScope (1) | Eye2Sky (5); Utrecht (1); Batch (5); Intel (1) | strong |
| burst global | Eye2Sky (1); Batch (10); Intel (1); SensorScope (1) | Eye2Sky (1); Batch (6) | strong |
| burst contextual | none | Eye2Sky (2); Batch (10); Intel (1); SensorScope (1) | conditional only |
| bias onset | Eye2Sky (1); Batch (7); SensorScope (1) | Eye2Sky (5); Utrecht (1); Batch (9); Intel (1) | strong |
| bias whole | Eye2Sky (1) | Eye2Sky (3); Utrecht (1); Batch (2); SensorScope (1) | thin |
| drift unresolved | Eye2Sky (1) | Eye2Sky (5); Utrecht (1); Batch (16); Intel (1); SensorScope (1) | thin |
| drift then bias | Eye2Sky (1) | Eye2Sky (5); Utrecht (1); Batch (16); Intel (1); SensorScope (1) | thin |
| drift temporary | Eye2Sky (1) | Eye2Sky (5); Utrecht (1); Batch (16); Intel (1); SensorScope (1) | thin |
| scaling onset | none | Eye2Sky (5); Utrecht (1); Batch (16); Intel (1); SensorScope (1) | conditional only |
| scaling whole | none | Eye2Sky (4); Utrecht (1) | conditional only |
| noise | none | Eye2Sky (6); Utrecht (1); Batch (16); Intel (1); SensorScope (1) | conditional only |
| stuck | Eye2Sky (4); Utrecht (1); Batch (2) | Eye2Sky (1); Batch (14); SensorScope (1) | strong |
| hard over | Eye2Sky (1); Batch (11); Intel (1); SensorScope (1) | Eye2Sky (5); Utrecht (1); Batch (5); Intel (1) | strong |
| saturation hard | Eye2Sky (5); Batch (13); SensorScope (1) | Utrecht (1); Batch (2); Intel (1) | strong |
| saturation soft | Eye2Sky (5); Batch (13); SensorScope (1) | Utrecht (1); Batch (2); Intel (1) | strong |
| missing mcar | Eye2Sky (6); Utrecht (1); Batch (16); SensorScope (1) | Batch (2); Intel (2) | strong |
| missing mar | none | Eye2Sky (6); Utrecht (1); Batch (17); Intel (2); SensorScope (1) | conditional only |
| missing mnar | none | Eye2Sky (6); Utrecht (1); Batch (16); Intel (2); SensorScope (1) | conditional only |
| missing block | Eye2Sky (6); Utrecht (1); Batch (16); SensorScope (1) | Batch (2); Intel (2) | strong |
| missing periodic | Eye2Sky (6); Utrecht (1); Batch (16); SensorScope (1) | Batch (2); Intel (2) | strong |
| missing terminal | Eye2Sky (6); Utrecht (1); Batch (16); SensorScope (1) | Batch (2); Intel (2) | strong |
| missing whole channel | Eye2Sky (6); Batch (16) | Utrecht (1); Batch (2); Intel (2); SensorScope (1) | adequate |
| missing recurring | Eye2Sky (6); Utrecht (1); Batch (16); SensorScope (1) | Batch (2); Intel (2) | strong |
| missing multichannel | Eye2Sky (6); Batch (16) | Utrecht (1); Batch (2); Intel (2); SensorScope (1) | adequate |
| ts shift | Eye2Sky (6); Utrecht (1); SensorScope (1) | Batch (18); Intel (2) | strong |
| ts jitter | Eye2Sky (6); Utrecht (1); SensorScope (1) | Batch (18) | strong |
| ts progressive | Eye2Sky (6); Utrecht (1); SensorScope (1) | Batch (18) | strong |
| ts duplicate | Eye2Sky (6); Utrecht (1); Batch (18) | SensorScope (1) | strong |
| ts dst | none | Eye2Sky (6); Utrecht (1) | conditional only |

Source: [coverage_by_defect.csv](defect_suitability/coverage_by_defect.csv).

**Where coverage is weak**

- **Contextual burst.** Only temperatures can carry it, and most low-severity draws are rejected. Results describe an unusually easy subset.
- **Noise and gain change.** Usable on nearly every sensor once the protocol is changed, on none before.
- **Drift.** Only Eye2Sky temperature needs no extra condition. Elsewhere the process or the weather drifts by itself.
- **Defects present from the start.** They need a second instrument. Only Eye2Sky temperature and sunlight, Utrecht neighbours, two batch temperatures and SensorScope have one.
- **Daylight saving.** Two transitions in Eye2Sky and eight in Utrecht. All Utrecht roofs share the same eight dates.

## Counting independent evidence

Thousands of windows from one sensor are not thousands of independent tests.

| Dataset | Independent unit | Usable units | Shared cause to watch |
|---|---|---|---|
| Eye2Sky | two-week block | 26 blocks, one station | one site, one logger |
| Batch | run | 33 runs (21 of the 36 admitted last 4,320 s or longer) | one plant, one controller |
| Utrecht | system and day | 175 systems, 115,748 system-days; 43 stable systems | same weather over the region |
| SensorScope | node and day | 9 nodes (node 9 dropped); nodes 2, 7, 17 and 29 preferred | one mountain pass |
| Intel | mote and day | 9 motes with usable stretches, 6 days; only motes 22, 23 and 45 have long ones | one room |

Report results per unit, with intervals computed over units, not windows.

**Diversity.** Four settings: open sky, solar power, chemical process, and air temperature indoors and outdoors. Temperature is over-represented: 13 of 28 variables. There is no vibration, flow network, medical or traffic data.

## Interactions that matter

One defect per window avoids most of them. These remain:

- **Injected defect on top of a native one of the same family.** Example: a stuck value placed over interpolated seconds. The masks prevent it.
- **Severity and window length.** A mild offset is visible in 100 samples of temperature and hidden by weather in 1,440.
- **One faulty sensor in a coupled group.** A gain error on GHI alone breaks the relation with DNI and DHI and is easy to spot. A real photodiode fault moves all three. Test both and label them apart.
- **Closed-loop plant.** In the batch plant a wrong T703 changes the heaters. Injection into stored data cannot show that.

## Real events that are not defects

The model should not flag these. "Confirmed" means evidence from outside the affected series.

| Event | Dataset | Status |
|---|---|---|
| Solar eclipse, 20 March 2015, 83 % covered. Median output fell from 3.8 % to 0.9 % of capacity | Utrecht, 59 systems checked | Confirmed, clear |
| Solar eclipse, 25 October 2022, 27 % covered | Eye2Sky | Confirmed, but clouds hide much of it |
| Heat of 19 July 2022, 36.8 °C | Eye2Sky | Confirmed by the weather service |
| Pressure steps, heater changes, cooling loss, nitrogen, foaming | Batch, 87 events in up to 57 anomalous runs | Confirmed: the plant team caused or identified them. Another 70 have no known cause and count as plausible only |
| Bubble peaks in the flow sensors | Batch, 23 normal runs | Physical cause, misleading reading. Keep as its own class |
| Lamps switched on and off | Intel light | Plausible only |
| Jump of +6 K on 25 September 2007 | SensorScope node 15 | Unresolved. Do not label |

![Eclipse in Utrecht](figures/fig6_real_event_eclipse.png)

**Real defects for an outside check.** They were not made by our injector, so they show whether results carry over: added noise (7 events in 3 batch runs), a 0.02 °C/s ramp on T703 (batch op008), an unresponsive level switch, two logging interruptions, Intel light saturation, the frozen SensorScope node 9, and the clipped Eye2Sky humidity.

## Datasets worth adding

Candidates were opened and sampled, not audited. **(reported)**

| Priority | Dataset | Gap it fills | Weakness |
|---|---|---|---|
| 1 | [Logan River Observatory](https://www.hydroshare.org/resource/a6ea89ae20354e39b3c9f1228997e27a/), water quality, 15 min | Dated real drift, with raw and corrected values | The correction is a technician's judgement |
| 2 | [KIT grid frequency](https://osf.io/by5hu/), 1 s, GPS time | Trusted clock, four sites measuring one grid | Already cleaned |
| 3 | [USCRN triplicate thermometers](https://www.ncei.noaa.gov/pub/data/uscrn/products/gsrn/history/), 5 min | Three sensors at one spot: offset and gain | Two stations; 2025 mostly missing |
| 4 | [NREL solar station](https://midcdmz.nlr.gov/apps/data_api.pl?site=BMS&begin=20240615&end=20240615), 1 min | Many sensors, calibration history | Header mismatch to resolve |

Details and six more candidates are in [note 06](research_notes/06_additional_datasets.md). Free and already found: the second Eye2Sky station, OLWIN, in the same public record as OLUOL. Adding it makes offset and gain tests from the first sample possible.
