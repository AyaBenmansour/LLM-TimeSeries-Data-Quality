# Can we inject each defect fairly? Verdict by definition

25 December 2026. This page replaces the verdicts of [the older matrix](defect_suitability/eligibility_matrix.csv), which depended on parameter values and on the unfinished injector. Here only the taxonomy's definitions and formulas count.

**Short answer.** Every major defect can be injected in all five datasets, and the label is always exact, because we know what we changed. Whether the model can fairly find it is a different question. Drift and scaling are only fair when the model also sees a neighbouring sensor; the exception is scaling in parts of the batch data. The other major defects work on the series alone in all five, sometimes only in selected parts. None of the five datasets is certified clean, so we must keep the good parts, drop the doubtful ones, and claim only the change we made.

## Coverage

*Yes*: usable as it is. *Parts*: usable in selected stretches or units. *Context*: usable only if the model also sees another sensor or a stated fact.

| Defect | Eye2Sky | Utrecht | Batch | Intel | SensorScope |
|---|---|---|---|---|---|
| Spike | yes | yes | yes | yes | yes |
| Glitch | yes | parts | yes | yes | yes |
| Burst, global | yes | yes | yes | yes | parts |
| Burst, contextual | yes | parts | yes | yes | parts |
| Bias starting inside the window | yes | parts | yes | parts | parts |
| **Drift** | context | context | context | context | context |
| **Scaling starting inside the window** | context | context | parts | context | context |
| Noise | yes | parts | yes | yes | parts |
| Stuck (normal value held) | yes | yes | yes | yes | yes |
| Hard-over (value held outside the statistical range, global or local) | yes | yes | yes | yes | yes |
| Saturation (clipping at the sensor's limit) | yes | parts | yes | yes | yes |
| Missing at random places (MCAR), any pattern | yes | no | yes | no | yes |
| MAR, MNAR | context | no | context | no | context |
| Time shift, clock drift | yes | context | parts | parts | yes |
| Duplicate timestamps | yes | yes | yes | parts | parts |

The cell shows the best sensor of the dataset. All 616 sensor and defect pairs, with reasons, are in [suitability_by_definition.csv](defect_suitability/suitability_by_definition.csv).

- **Bias or scaling present from the first sample** always needs a reference. Nothing inside the series can show it.
- **By sensor type**, spikes, glitches, bursts, noise, bias and flat lines work on six types: temperature, sunlight, power, pressure, flow and humidity. Drift never works without context. Scaling without context works only on batch temperatures that move. See [the table by sensor type](defect_suitability/suitability_coverage_by_sensor_type.csv).

## Count over the taxonomy

The protocol has 19 sub-types. With companion sensors shown (decided on 25 December 2026), **14 can be injected in all five datasets**, sometimes only on selected sensors, in selected parts or with a large enough size. The other five:

- **MCAR, MAR and MNAR: three datasets**, Eye2Sky, batch and SensorScope. Much is already missing in Intel and Utrecht.
- **Jitter: four datasets.** Not Intel, whose times already jitter.
- **Daylight-saving error: two datasets**, Eye2Sky and Utrecht. The others contain no clock change.

MNAR can be injected in those three, but its cause can never be proven from the data, so it needs a clue such as a sensor limit. Bias and scaling that cover the whole window are variants, not extra sub-types. They need a trustworthy companion: Eye2Sky and the stable Utrecht systems. SensorScope and batch T703 and T709 suit whole-window bias only; Intel suits neither.

### Values that are already missing

Rule decided on 25 December 2026: keep native gaps as they are, treat them as values missing completely at random (MCAR), and inject no missingness into a dataset that already has many.

| Dataset | Already missing | Inject missingness? |
|---|---|---|
| Batch | 0 % (the publisher filled about 1.3 % of the seconds in a typical run) | Yes |
| Eye2Sky | 0.3 to 4.4 % by sensor | Yes |
| SensorScope | 0.3 to 3.8 % by node | Yes |
| Utrecht, daylight | 11 % for the median system, 0.6 to 30 % | **No** |
| Intel | 13 to 65 % by mote, median 44 % | **No** |

- **The line between few and many** is our reading: nothing lies between 4.4 % and 11 % when datasets are compared.
- **Where we inject missingness**, windows come from the `short_*` lists, which contain no native gap. Every gap in them is ours.
- **Where we inject another defect**, native gaps may be present. The Python rule finds them, so they are neither a false alarm nor the injected defect.
- **Native gaps are treated as missing completely at random (MCAR).** This is an assumption: it means that a gap has nothing to do with the values. Long outages can still be MCAR.
- **Utrecht was checked for MAR with sunlight as the cause, and we found no sign of it** (35 systems). Overall, 14 % is missing at low sun and 7 % at high sun, but this comes from the calendar: 57 % of the missing minutes are outages of nearly all systems at once, and the longest period of them ran through the winter of 2015 to 2016, when the sun is low. On the same day, low and high sun have the same share (8.9 and 8.8 %). At equal sun height, low power does not bring more gaps either (15 of 35 systems).

### Who does what for missing values and duplicates

Decided on 25 December 2026.

| Task | Python rule | LLM |
|---|---|---|
| Find missing values | Yes: empty values, skipped times (Intel has no row for a lost record), codes such as −999 | No |
| Find duplicate timestamps | Yes | No |
| Say why values are missing: MCAR, MAR or MNAR | No | **Yes, classification only**, in windows where we injected missingness |

The LLM receives the gap positions found by the rule, the related variable and the sensor limit, in every such window, whatever the true cause. The amount and length of gaps should be similar in the three classes. If MCAR gaps were always short and MNAR gaps always long, the length would give the answer away.

Tests: `scripts/native_12_missing_share.py`, `native_13_missing_pattern.py`, `native_14_utrecht_mar.py`, `native_15_utrecht_outages.py`.

### How MAR and MNAR become testable

Idea agreed on 25 December 2026; the examples are not strict rules.

- **MAR:** another variable causes the gaps, and the model sees that variable. It must vary inside the window and must not simply follow the target. If it does follow it, the gaps also line up with the target's own value and MAR looks like MNAR.
- **MNAR:** we choose a sensor limit, tell the model, and remove the values beyond it. Values that stay visible must respect the limit. Every window states a limit, also those without MNAR, and in those the data must not go beyond it.

| Dataset, target | Candidate cause for MAR | Median correlation with the target in a window | Windows that qualify |
|---|---|---|---|
| Batch, T703, T704, T709 | Pressure PY23 | 0.07 to 0.09 | 99 % |
| Batch, same | Flows FT703, FT704 | 0.14 to 0.19 | 81 to 87 % |
| SensorScope temperature | Wind direction | 0.22 | 85 % |
| Eye2Sky GHI | Humidity or temperature | 0.45 to 0.47 | 53 to 55 % |
| Eye2Sky temperature | Sunlight GHI | 0.47 | 53 % |
| Intel temperature | Light | 0.57 | 21 % |
| Intel temperature | Battery voltage | 0.79 | 1 % |
| Utrecht power | None recorded with it | | |

Intel and Utrecht are listed for information only, since no missingness is injected there. A window qualifies when the cause takes at least 5 different values and its correlation with the target is below 0.5 (our limits). Test: `scripts/mar_10_drivers.py`. Low battery voltage is the natural example, but real Intel voltage follows temperature and takes about 4 values per window.

**Same input everywhere.** Every window gets the same kind of input, whether it holds a defect or not: the series, the companion sensors, units, sampling step, sensor limits and place type. Never shown: labels, publisher quality flags, our lists of unexplained places, file names and exact dates.

## Correction: drift and scaling need a neighbour

An earlier version of this page said that drift works alone on Eye2Sky and SensorScope temperature. We then measured how often **untouched** windows already look drifted, and it was wrong. *S* is the usual standard deviation of a window. The limit of 2 *S* is only an example.

| Data, windows of 300 samples | Untouched windows with a trend of 2 *S* or more, alone | Same, next to a neighbour | Drift that would stand out next to a neighbour |
|---|---|---|---|
| Eye2Sky temperature (5 h) | 60 % | 0.2 % | above 0.6 °C |
| Eye2Sky sunlight, GHI (5 h) | 43 % | 0 % | above 33 W/m² |
| Utrecht, 6 stable systems (5 h) | 42 to 45 % | 0.5 to 5 % | above 20 to 41 % of the system's peak |
| SensorScope nodes 2, 7, 17, 29 (10 h) | 53 to 62 % | 3 to 9 % | above 1.8 to 2.2 °C |
| Intel motes 22, 23, 45 (2.5 h) | 74 % | 34 to 47 % | above 3.6 to 8.7 °C |
| Batch temperatures (5 min) | 48 to 62 % | 36 to 40 % | above 1.2 to 3.1 °C |

"Would stand out" means that only 5 % of untouched windows change that much. Longer windows help: over three days on Eye2Sky temperature, a drift above 0.2 °C stands out next to the second station, against 9.6 °C alone. Even then, 23 % of three-day windows look drifted when seen alone.

Scaling behaves the same way. Between the two halves of an untouched window, the amplitude alone changes by up to a factor of 4.5 to 10 (batch: 1.8 to 2.5). Next to the second station the factor is 1.35 for Eye2Sky temperature and 1.08 for GHI.

**Choosing the companion sensor matters.** The table above used one fixed neighbour. We then tried every candidate. "Must exceed" means that only 5 % of untouched windows of 300 samples differ more from their companion.

| Target | Companion to show | Drift must exceed |
|---|---|---|
| Eye2Sky temperature | Second station | 0.5 °C |
| Eye2Sky GHI | GHI at the second station | 21 W/m² |
| Utrecht, stable systems | The 3 systems that follow it best | 13 to 25 % of peak power |
| Batch T702, T703, T704, T706, T708 | Two others of this group | 0.4 to 0.7 °C |
| SensorScope nodes 2, 7, 17, 29 | Two or three other nodes | 1.7 to 2.2 °C |
| Intel motes 22 and 23 | Each other; mote 29 for 23 | 1.3 to 2.5 °C |

Related sensors of another kind (humidity for temperature, sunlight for temperature, flow for pressure) helped much less. For batch, 0.4 °C is still 4 to 5 times the usual movement of T703 in 5 minutes. All targets, including those without a good companion: [companion_sensors.csv](defect_suitability/companion_sensors.csv). Test: `scripts/native_09_companions.py`.

**So the best hosts for drift and scaling are Eye2Sky with its second station, then Utrecht (drift), the five batch temperatures and SensorScope. Intel only suits large drifts.** Abrupt bias is different: no untouched window of temperature on Intel or SensorScope, and 0.1 % on Eye2Sky, holds a sudden lasting change of 2 *S*. Numbers: `test_results/drift_scaling_lookalikes.csv`.

## What "clean" means to each author

| Dataset | Their word | What it really means |
|---|---|---|
| Eye2Sky | "cleaned" | Values failing some gross tests were deleted. Other flagged values are still in the file |
| Utrecht | "filtered" | Values breaking a rule were set to empty. The rest was not verified |
| Batch | "normal" | The process ran normally in the judgement of one author. It says nothing about the sensors |
| Intel | "clean" (de Bruijn et al.) | Looked good by eye. "Still not entirely guaranteed to be free of all faulty readings" |
| SensorScope | "clean" (same authors) | Series cut before the first long fault, short faults repaired by hand |

## What the authors declared, per defect

*Declared*: a test or step aims at this defect. *Partly*: only gross cases, only by eye, or only some of the data. *Nothing*: we found no statement.

| Defect | Eye2Sky temperature, humidity | Eye2Sky sunlight | Utrecht | Batch | Intel | SensorScope |
|---|---|---|---|---|---|---|
| Spike, glitch | declared | partly | partly | partly | partly | partly |
| Burst | nothing | nothing | partly | nothing | partly | partly |
| Bias | nothing | partly | nothing | partly | partly | partly |
| Drift | nothing | nothing | nothing | nothing | partly | partly |
| Scaling | nothing | partly | partly | partly | nothing | nothing |
| Noise | nothing | nothing | nothing | nothing | partly | partly |
| Flat line | partly | nothing | declared | nothing | partly | partly |
| Saturation | nothing | nothing | partly | nothing | nothing | nothing |
| Missing values | declared | declared | declared | declared | partly | partly |
| Timestamps | nothing | nothing | nothing | partly | nothing | partly |

Quotes and sources: [declared_screening.csv](defect_suitability/declared_screening.csv) and [the evidence report](reports/Dataset%20screening%20evidence.md). **Drift, noise and saturation were hardly checked by anyone.** So we checked the data ourselves.

## What we found in the data

We searched every sensor for native shapes that look like our defects: single outliers, short runs, lasting steps, noisy stretches and constant stretches. The search only sees jumps more than 10 times the usual step between readings, so smaller native defects can remain. We tested it on planted jumps of three times the local spread. It found all of them on the temperatures tested and 83 to 95 % on sunlight (GHI). It missed most of them on the batch pressure sensor PY23.

| Dataset | Native look-alikes |
|---|---|
| Eye2Sky | Temperature: no isolated spike in 521,958 minutes. Its 86 lasting steps also appear at the second station, so they are weather. Sunlight: cloud edges; 99 to 100 % of the GHI cases appear at the second station too |
| Utrecht | Clouds, about 35 short shapes per 10,000 daylight minutes. 39 suspicious frozen windows in seven systems. Natural clipping in 71 of 175 systems |
| Batch | Temperatures: 13 short candidates in 33 runs, none above 0.1 K. Flow sensors: real spikes from gas bubbles |
| Intel | Temperature: one short run in 65,583 records, but 99 lasting steps and no reference sensor |
| SensorScope | One likely real glitch, 7 short runs and 28 leftover fault codes |

## What to drop

**Unexplained is not the same as defective.** We split around proven faults or leave the window out; we never turn a value into a gap. Interpolated values may stay in for drift, bias and scaling only, and are never scored. Unexplained places stay in the series, are listed, and are not used for the same defect family ([page 07](07_splitting_and_assumptions.md)). The full list, with 37 rules and the reason type of each, is [keep_drop_list.csv](defect_suitability/keep_drop_list.csv). The most important ones:

- **SensorScope node 9, completely.** It has 27 fault codes, 19 repaired values and almost no supply voltage.
- **SensorScope nodes 15 and 20 for bias, drift, scaling and bursts.** They read up to 2.8 K and 1.7 K high for some days, and nobody explains why. Nodes 2, 7, 17 and 29 are the best base.
- **Eye2Sky humidity for drift, scaling and saturation.** It reads about 6 % high and sticks at 100 %.
- **Eye2Sky flagged values.** The "cleaned" file still contains them.
- **Batch runs stored to 0.1 K** (water-mixture op001 and op035, acetone-mixture op006) for stuck and noise. One temperature is naturally flat for 49 minutes.
- **Batch flow sensors** in runs with bubble events, for all short defects.
- **Utrecht: 13 often-clipped systems** for saturation.
- **Intel: light, and 2 March 2004.**

**A caution on SensorScope.** The ten stations in the "clean" set were chosen in 2013 *because* they had many faults. The authors call the other 13 stations of the same deployment "almost correct". Those 13 are public and could be better base series. We have only checked them for the fault code, and two of them contain it.

## How earlier papers handled this

We found 14 papers that inject a growing drift into real data. Seven say nothing about native drift. One admits it is unknown. One assumes recent calibration: it injects drift into this same Intel dataset and calls its training days "void of any drift". Only two compare their sensors with a reference instrument. This is a sample we found, not a full review.

So injecting drift into real data has precedent, but the usual silence about native defects is a weakness we should not copy.

## Rules that keep the evaluation fair

These are our proposals.

1. Inject only in the kept parts, and never where a native look-alike of the same family sits.
2. Make the injected change clearly larger than the native one. For drift this means above the differences normally seen between neighbours.
3. Run the untouched window too. An alarm there is reported separately and is not counted as a plain error, because it may be a real native defect.
4. Say "the recorded value", never "the true value".
5. Spread each defect over at least three datasets. For drift, always with a neighbour shown: Eye2Sky temperature and sunlight, the 43 stable Utrecht systems, and SensorScope nodes 7 and 17.

## Still open

- **Drift and scaling** depend on showing a neighbour. Decided on 25 December 2026: the model may see neighbouring sensors. The best extra dataset for drift is Logan River, which has documented real drift ([note 06](research_notes/06_additional_datasets.md)).
- **Two defects in one window** is not decided and was not used here.
- Rebuild: `scripts/make_declared_screening.py`, `make_suitability.py`, `make_keep_drop.py`, all run from the project root.
