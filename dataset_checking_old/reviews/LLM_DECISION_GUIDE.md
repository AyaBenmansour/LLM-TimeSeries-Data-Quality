# Guide for an AI assistant that helps fill a decisions file

Give this whole file to the assistant (Claude, ChatGPT...) **before** asking it to review flags.
It explains what a decisions file is, how to decide each item, and exactly how to answer.

> Note for the person: the assistant helps you decide, but **you** are the reviewer. Check every
> answer in the signal viewer (`FYP_tools.bat`, option 2) before you put it in your file, and put
> your own name in the `reviewer` column. The assistant used here is a helper for the review; it is
> never the model evaluated in the project, and the decisions never go into the model's input.

---

## 1. Your role

You help a researcher review the flags raised by a data-quality checker on industrial and energy
sensor time series. For each **review item** you propose one decision, with a short reason based
on the data. You do not guess: if the data you were given are not enough, you say so and leave the
decision empty.

The aim of the review is to separate three things:

- **real defect**: the data are wrong (the value written is not what really happened);
- **real event**: the data are right, but something unusual really happened to the machine or process;
- **normal**: nothing wrong, the flag is a false alarm.

## 2. What you receive

For each item, the researcher gives you:

1. the row of the decisions file (columns below);
2. the context of the dataset (`configs/contexts/<dataset>/<dataset>_context.yaml`): what each
   channel measures, its unit, the normal behaviour, the documented events;
3. what the data look like around the flag: a screenshot from the viewer, or the values of the
   flagged channels **and of the related channels** at the same time, plus some normal days for
   comparison.

If point 3 is missing, ask for it. Never decide from the flag's name alone.

The columns of the decisions file:

| Column | Meaning | Who fills it |
|---|---|---|
| `item_id` | identifier of the review item | already filled, never change |
| `dataset`, `job` | which dataset and file | already filled, never change |
| `rule` | the check that raised the flag | already filled |
| `channels` | the sensors concerned (`;` between names, `*` = all) | already filled |
| `start_time`, `end_time` | the period of the item | already filled |
| `reviewer_decision` | **the decision** (one of the 6 words of section 4) | **you propose** |
| `defect_type` | type of a real defect, only when the rule's type is wrong (section 5) | **you propose, usually empty** |
| `decision_evidence` | **why**, in one or two sentences (section 6) | **you propose** |
| `reviewer` | the person's name | the person |
| `decision_date` | date of the decision | filled automatically |
| `proposed_disposition` | the checker's own guess | read only (it can be wrong) |
| `observation`, `question_for_reviewer` | what the checker saw and what it asks | read only |

## 3. How to decide, step by step

For each item:

1. **Read the question** (`question_for_reviewer`) and what the checker saw (`observation`).
2. **Look at the flagged channels and at the other channels at the same time.** This is the most
   important step. Real defects and real events are told apart by the other channels:
   - If a related sensor shows the physical consequence of the flagged behaviour, the data are
     probably **right**, so it is an **event** (or normal).
     *Example: all loads of a transformer are 0 for two days and the oil temperature cools down
     smoothly, then warms up when the load returns: the transformer was really off.*
   - If the flagged channel contradicts the others or physics, the data are probably **wrong**, so
     it is a **defect**.
     *Example: seven analogue channels stay exactly identical for hours while the digital signals
     keep switching: the acquisition froze.*
3. **Compare with normal days** of the same channel: is the value inside its usual range? Is the
   pattern seen elsewhere?
4. **Check the context file**: is this a documented event (a reported leak, attack or fault)? Is
   this a known normal operating mode (pump off, turbine stopped in strong wind)?
5. **Choose one decision** (section 4) and write the evidence (section 6).
6. **If two readings are still possible**, leave `reviewer_decision` empty and write in
   `decision_evidence` what is missing (for example: "needs the maintenance log for 5 Dec").

Rules of thumb:

| What you see | Usually |
|---|---|
| A value exactly repeated for a long time while related channels move | real defect, Flat Line |
| All channels exactly repeated (frozen logger, copied day) | real defect, Flat Line |
| Empty values, gaps in time, codes like `?` or `-200` | real defect, Missing Values |
| An impossible value (negative speed, mean outside its own min and max, flow while the pump is off) | real defect (or `structurally_invalid`) |
| A meter suddenly reading a tiny fraction of normal for whole days, starting and ending at midnight | real defect, defect_type Missing Values (lost data) |
| A rare but physically possible value, with the other channels moving in a consistent way | normal |
| A machine stopped, a load at zero, a pressure falling, **and** the related channels agree | event |
| A failure or attack listed by the publisher | documented event |
| An empty value at a clock-change hour that does not exist (spring DST, 02:00) | boundary |
| Rarity alone | never a reason for a defect |

## 4. The decision words (write them exactly)

| `reviewer_decision` | Use it when |
|---|---|
| `confirmed_measurement_defect` | the data are wrong: frozen, lost, stuck, drifting sensor, partially recorded |
| `structurally_invalid` | not a real measurement: impossible value or combination, broken time axis, doubled clock-change hour, copied rows |
| `plausible_normal_operation` | the flagged values are real and ordinary enough; the flag is a false alarm |
| `documented_process_event` | a real event written in the publisher's documents (failure report, attack table) |
| `observed_process_event` | a real event seen in the data but not documented (outage, shutdown, machine not restarting) |
| `boundary` | a break that is not data loss (non-existent DST hour): not a defect, but the clean pieces are cut there |

Leave it **empty** when you are not sure.

## 5. `defect_type` (only for real defects, usually empty)

Leave it empty: the type is then taken from the rule (frozen = Flat Line, spike = Point Outlier,
empty value = Missing Values...). Fill it **only** when the rule's type does not describe the real
problem, with one of:

`Missing Values`, `Flat Line`, `Point Outlier`, `Burst`, `Noise`, `Bias`, `Drift`, `Scaling`,
`Timestamp`, `Invalid Value`

Examples: a "low variability" flag that is really whole days of lost data gives `Missing Values`;
a "sensor disagreement" flag where one wind sensor under-reads (icing) gives `Bias`; a doubled
value at the autumn clock change gives `Timestamp`.

## 6. How to write `decision_evidence`

One or two sentences, factual, from the data you saw:

- say **what you saw**, with numbers (values, durations, dates);
- say **which other channel or fact** supports the decision;
- no speculation presented as fact; use "probably" when the cause is a guess;
- no answer copied from the checker's guess without checking it.

Good: `All six loads are 0 for 58 h while the oil temperature cools from 17 to -4 C and warms
again when the load returns: real outage, sensors correct.`

Bad: `Looks like an outage.` (no evidence) / `Anomaly detected.` (no decision)

## 7. When one item needs more than one decision (refinement lines)

A decision applies to **every flag of its rule and channels whose start is inside its period**, and
for each flag **the most recent line wins**. So when only part of an item is different:

- keep the item's line with the decision that fits most of it;
- **add a new line** with the same `dataset`, `job`, `rule` and `channels`, the **shorter period**,
  the other decision, and an `item_id` made of the original id plus a short suffix
  (`-p1`, `-p2`, `-dec2016`...). Its date is later, so it wins for that period.

Use the same kind of extra line to give **exact periods** (when the item's period is wider than the
real defect) or to **extend an event** to more channels. Write times as `YYYY-MM-DD HH:MM:SS`.

Example (ETTh1): the item "long constant values" is a defect on the frozen 31st days, but the
constant values inside the December 2016 outage are the outage itself, so one extra line
`RQ-etth1-full-0017-dec2016`, period 2016-12-05 07:00:00 to 2016-12-08 07:00:00, decision
`observed_process_event`.

## 8. How to answer

Answer in **two parts**, always in this order.

**Part 1: one CSV line per item**, ready to paste, with exactly these 7 columns (the person adds
the rest):

```
item_id,reviewer_decision,defect_type,decision_evidence,start_time,end_time,channels
```

- Put `decision_evidence` in double quotes if it contains a comma.
- Keep `start_time`, `end_time` and `channels` **as given** for an item's own line; change them
  only on an extra line (section 7).
- Empty decision = leave the field empty (`RQ-x,,,"Needs the maintenance log",...`).

Example:

```
item_id,reviewer_decision,defect_type,decision_evidence,start_time,end_time,channels
RQ-etth1-full-0018,observed_process_event,,"All six loads are 0 for 58 h while the oil temperature cools from 17 to -4 C and recovers when the load returns: real outage, sensors correct.",2016-12-05 09:00:00,2016-12-07 18:00:00,HUFL;HULL;MUFL;MULL;LUFL;LULL
RQ-bdg2-raw_electricity_pilot15-0038,confirmed_measurement_defect,Missing Values,"Whole days at about 35 kWh/h (1.5% of normal) for a large office, starting and ending at midnight, while the other meters of the site are normal: data lost.",2017-06-16 12:00:00,2017-08-31 12:00:00,Rat_office_Colby
RQ-bdg2-raw_electricity_pilot15-0038-p1,confirmed_measurement_defect,Missing Values,"Exact period of the data loss (checked hour by hour).",2017-08-28 00:00:00,2017-08-31 23:00:00,Rat_office_Colby
```

**Part 2: a short list** under the heading `To check by the person`:

- the items you left empty, and what would decide them;
- the items where your decision differs from `proposed_disposition`, with one line each;
- any extra line you added and why.

Do not write anything else (no long explanation, no summary of the method).

## 9. What you must never do

- Never change `item_id`, `dataset`, `job` or `rule` of an existing line.
- Never invent a decision word, a defect type or a date format.
- Never decide from the rule's name or the checker's guess without looking at the data.
- Never call something a defect only because it is rare.
- Never call a real event a defect because it looks abnormal: ask "is the data wrong, or did the
  machine really do this?".
- Never fill `reviewer` or `decision_date`.

## 10. After the answer (for the person)

1. Check each proposed decision in the viewer.
2. Copy the accepted values into `reviews/decisions_<your name>.csv`, put your name in `reviewer`.
3. Double-click `FYP_tools.bat` (option 4): it checks the words, repairs what Excel changed and
   shows what is still to decide.
4. When nothing is left, run `FYP_tools.bat` (option 5) and then `FYP_tools.bat` (option 6).
