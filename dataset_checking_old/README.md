# Dataset checker: how to use it

This folder checks the original datasets for data-quality problems (gaps, frozen values,
spikes, impossible values, broken time axis...). It only **flags** suspicious places.
A person then looks at each flag and writes a **decision** (real defect, normal, real event...)
in their own decisions file.

From the decisions, two datasets are then built for the project:

- **Dataset A = clean + injected.** Clean pieces of each series: the series is cut at every real
  defect (and never joined back), real events stay inside the pieces but are marked so nothing is
  injected on them. Our injector adds the defects to these pieces. Main benchmark.
- **Dataset B = original.** The full original series, every value labelled (real defect + its
  type, event, ...). Nothing injected. Used to test the LLM on real defects.

Everything is done with **one file**: double-click **`FYP_tools.bat`** in this folder. It opens a
menu; type a number and press Enter. After each tool it comes back to the menu.

| Option | What it does |
|---|---|
| 1 | checks every dataset whose data is in `data/original_datasets` |
| 2 | opens the viewer in the browser, with two pages (left panel): **Signals, flags and decisions** (plots, the checker's flags, the decision for each flag and the reason written with it) and **Datasets A and B** (plots and lists, after option 5) |
| 3 | only for a dataset the checker has never seen (see the end) |
| 4 | creates / checks your decisions file |
| 5 | step 2: builds dataset B (labels) and dataset A (clean data) |
| 6 | step 3: you approve a dataset; it is then locked for injection |
| 7 | shows the status of every dataset (not approved / approved / changed since approval) |
| 8 | exports datasets A and B to Excel and CSV, to open them without Python (see "Open A and B in Excel") |

You need Windows and Python 3 installed (`py` or `python` in a terminal). The first run of
`FYP_tools.bat` (option 1) installs the Python packages by itself (a few minutes, once).

---

## Step 1. Put your data in the right place

The data goes in the folder `data/original_datasets/` of the project (next to this
`dataset_checking/` folder), **one folder per dataset**, with the files **exactly as
downloaded** (do not rename, unzip or edit them; the checker reads inside the ZIP files):

```
LLM-TimeSeries-Data-Quality/
    data/original_datasets/
        air_quality/
            source.txt
            data/air+quality.zip
        batadal/
            source.txt
            data/BATADAL_dataset03.csv
            data/BATADAL_dataset04.csv
            data/BATADAL_test_dataset.zip
        tennessee_eastman_process/
            source.txt
            data/dataverse_files.zip
        smart_factory_iot/
            source.txt
            data/20130794/pairs.zip
    dataset_checking/          <- this folder
```

(Wissam's datasets `etth1`, `metropt3`, `household_electric_power`, `penmanshiel_wt08`, `bdg2`
go in the same way; you only need the datasets you work on.)

`source.txt` = a few lines saying where the files were downloaded (link), the date, the
licence and the SHA-256 checksum of each file. It is the only file of the dataset pushed
to GitHub; the data files are never pushed.

If a folder or sub-folder is named a bit differently, the checker still finds a file by its
**name**, so the file names are what matters most. Full details:
`data/original_datasets/README.md`.

## Step 2. Run the checker

Double-click **`FYP_tools.bat`** (option 1). At the end it prints, for example:

```
Checked : air_quality, batadal, smart_factory_iot, tennessee_eastman_process
No data : bdg2, etth1, household_electric_power, metropt3, penmanshiel_wt08
Failed  : -
```

- **Checked**: the dataset was found and checked.
- **No data**: its files are not on this computer; it is simply skipped (not an error).
- **Failed**: something went wrong; take a screenshot of the window.

The results go to `dataset_checking/results/screening/<dataset>/<job>/` (not pushed to
GitHub, each person keeps their own). The two important files there:

- `candidate_flags.csv`: every flag the checker found;
- `contextual_review_queue.csv`: the **review items** = the flags grouped into questions for
  a person. These are what you decide on in Step 4.

Running it again is fast: a dataset already checked with the same data, config and code is
not recomputed.

## Step 3. Look at the signals

Open the viewer: **`FYP_tools.bat`**, option 2 (it opens in the browser), page **Signals, flags and decisions**.

- Choose the dataset and the sensors at the top (as many as you want).
- Move in time with **back / next**, or jump with **previous flag / next flag**.
- Flags are the red bands. The table under the plot lists the flags of the window shown, with:
  a plain-language name (**Why flagged**), the **Decision**, **Why this decision** (the reason
  written with the decision in the decisions file, or the automatic reason), the label the value
  finally has **In dataset B**, and who decided (with the decision line, e.g. `RQ-etth1-full-0030`).

## Step 4. Make your decisions file

### 4.1 Create it

Double-click **`FYP_tools.bat`** (option 4) and type your first name in lowercase (`aya`).
It creates `dataset_checking/reviews/decisions_aya.csv` with **one line per review item** of
the datasets checked on your computer, with the decision still empty. Items already decided
in someone else's file (for example `decisions_wissam.csv`) are not added.

### 4.2 Fill it in

Open `decisions_aya.csv` (Excel is fine) and, for each line, fill in only these columns:

| Column | What to write |
|---|---|
| `reviewer_decision` | **one of the 6 words below**, exactly as written |
| `decision_evidence` | one or two sentences: why (what you saw in the plot) |

Leave the other columns as they are: `item_id`, `dataset`, `job`, `rule`, `channels`,
`start_time`, `end_time` say which flag the line is about; `observation` and
`question_for_reviewer` explain the flag; `reviewer` and `decision_date` are filled for you.

The 6 decision words:

| `reviewer_decision` | Meaning | Example |
|---|---|---|
| `confirmed_measurement_defect` | **real defect**: the data is wrong here. It is labelled as a real defect (missing values included). | a sensor frozen for a day while the others move; a meter reading 1% of normal for whole days |
| `structurally_invalid` | **invalid data**: impossible values or broken time axis | negative flow; a 0/1 signal reading 0.5; duplicated timestamps |
| `plausible_normal_operation` | **normal**: nothing wrong, the flag is a false alarm | a rare but real peak; a pump switching on/off |
| `documented_process_event` | **real event written in the publisher's documents** | the attacks listed in the BATADAL attack tables |
| `observed_process_event` | **real event seen in the data**, not documented | all loads at 0 while the temperature cools down (a power cut) |
| `boundary` | **a break that is not data loss**: not a defect in B, but A is cut there | an empty value at a DST hour that does not exist (02:00 on the spring-forward day) |

Optional column `defect_type` (only for real defects): leave it empty and the type is taken from
the rule (a frozen value is a Flat Line, a spike a Point Outlier, an empty value Missing Values...).
Fill it only when the rule's type is wrong, with one of: `Missing Values`, `Flat Line`,
`Point Outlier`, `Burst`, `Noise`, `Bias`, `Drift`, `Scaling`, `Timestamp`, `Invalid Value`.
Example: a meter that reads 1% of normal for whole days is flagged as "low variability", but it is
really lost data, so `defect_type` = `Missing Values`.

How to decide: open the item in the viewer (same dataset, go to its `start_time`, look at
the sensors of `channels`), then ask: *is the data wrong, or did the machine really do this?*
Data wrong: defect (or invalid). Machine really did it: event (or normal if it is ordinary).
If you are not sure, leave the decision empty and write your question in `decision_evidence`.

Optional: if one item covers a long period but the defect is only in some parts of it, you can
add extra lines with the exact periods (copy the line, add `-p1`, `-p2`... at the end of the
`item_id`, and change `start_time` / `end_time`). See `decisions_wissam.csv`, item
`RQ-bdg2-raw_electricity_pilot15-0038`, for an example.

Help from an AI assistant: give it the file `reviews/LLM_DECISION_GUIDE.md` first, then the items
with a screenshot or the values around each flag. It answers with CSV lines ready to paste and a
short list of points to check. You stay the reviewer: check each answer in the viewer.

### 4.3 Check it

Save the file (if Excel asks, keep the CSV format), then double-click
**`FYP_tools.bat`** (option 4) again with the same name. It:

- repairs what Excel may have changed. Excel often saves the file with `;` instead of `,` and
  rewrites dates (for example `2016-07-31 00:00:00` becomes `31/07/2016 00:00`), or empties them.
  For every line, the tool finds the original review item by its `item_id` and puts the original
  dates back. A date you wrote yourself on purpose, in the form `YYYY-MM-DD HH:MM:SS`, is kept;
- checks the decision words and lists any line with a wrong word;
- adds the date to the lines you decided;
- prints how many items are still to decide, per dataset.

Run it again whenever you change the file. It never deletes or changes your decisions.

### 4.4 Good to know

- Each person has their **own** file (`decisions_aya.csv`, `decisions_wissam.csv`). Never
  edit someone else's file.
- If two lines (in any files) decide the same item, the one with the latest `decision_date`
  counts. The same is true for each flag: the latest line that covers it decides it. So, to
  change the decision of part of an item only, add a line with the same `rule` and `channels`
  and the shorter period, with a later date (example in `decisions_wissam.csv`:
  `RQ-etth1-full-0017-dec2016`).
- The viewer reads every `reviews/decisions_*.csv`, so your decisions and their reasons appear
  in its **Decision** and **Why this decision** columns (press R in the browser to refresh).

## Step 5. Build the two datasets (A and B)

When the decisions are done, double-click **`FYP_tools.bat`** (option 5). For every checked dataset
it reads all the decisions files and writes, in `results/datasets/<dataset>/<job>/`:

| File | Content |
|---|---|
| `B_labels.csv` | dataset B as a list: every labelled period (label, type, channels, start, end, which decision it comes from) |
| `B_point_labels.parquet` | dataset B value by value: for each row and channel, its label and type; `__gap_after__` marks a gap after the row |
| `A_pieces.csv` | dataset A: the clean pieces (one channel, or a group of channels), their start/end, length, and how many rows are a real event (no injection there) |
| `A_data.parquet` | dataset A as real data: only the clean values (one column per sensor, empty outside its pieces), the piece number of every value (`<sensor>__piece`, and `__set_<group>__piece` for groups of sensors) and `<sensor>__event` (a real event: no injection there). The injector reads this file, not the original data |
| `summary.json` | counts: real defects by type, events, gaps, pieces |

How each value is labelled:

| Label | When |
|---|---|
| `real_defect` (+ type) | decided as a real defect or invalid; also, automatically, every empty value and every gap in the time axis (type Missing Values) |
| `event` | decided as an event (documented or observed); covers all sensors of the machine for that period |
| `boundary` | decided as a boundary |
| `pending` | a suspicious flag nobody decided yet (it is cut out of A) |
| `allowed` | everything else (normal data, and statistical flags decided normal) |

Dataset A is cut at every `real_defect`, `pending`, `boundary` and gap, never across them;
pieces shorter than the minimum length of the dataset's config are dropped.

If the window says some flags are **not decided yet**, decide them (Step 4) and build again.

### Look at A and B

Open the viewer (**`FYP_tools.bat`**, option 2), page **Datasets A and B**. Four tabs:

| Tab | What you see |
|---|---|
| Overview | one line per sensor: green = clean pieces of A, red = real defects, blue = real events, purple = boundaries, orange = not decided, grey = gaps |
| Dataset B | the original series step by step, every value coloured by its label; jump to the next real defect / event / gap; table of the labels in the window |
| Dataset A | one clean piece at a time (per sensor or per group), with what was cut around it in grey and why it stops there; event rows in blue (no injection there) |
| As a list | the labelled periods of B, the pieces of A, and the data rows with their label and their piece, with filters and a CSV download |

### Open A and B in Excel

Datasets A and B are saved as parquet files (small and exact, but they need Python to open).
To open them in Excel, choose **`FYP_tools.bat`**, option 8
(or run `python export_datasets.py etth1`). It asks for the dataset (Enter = all) and whether to
write the full data as CSV too (slower; answer `n` for the Excel file only). It writes, in
`results/exports/<dataset>/<part>/`:

| File | What is inside |
|---|---|
| `<dataset>_A_and_B.xlsx` | open this first. Sheets: **Read me** (what every sheet and column means), **Summary** (counts), **B labels** (every labelled period: label, defect type, sensors, from, to, the decision line and why), **A pieces** (every clean piece: sensor, from, to, length, event rows), **B data** and **A data** (the values themselves, all rows for small datasets, the first rows for big ones) |
| `B_data_part1.csv`, ... | dataset B in full: the time, then for every sensor its original value and its label (`normal`, `real defect: Flat Line`, `real event`, ...) |
| `A_data_part1.csv`, ... | dataset A in full: the time, then for every sensor its clean value (empty outside a clean piece) and `yes` on real-event rows |

The CSV files are cut in parts of 1,000,000 rows so that Excel can open each part.
The big datasets (household, MetroPT) take a few minutes. These files are not pushed to GitHub
(`results/exports/` is in `.gitignore`) and must stay inside the team and supervisors: the ETTh1 licence does not
allow sharing modified copies.

## Step 6. Approve each dataset

Look at the summary (and at the signals if needed). If it is right, double-click
**`FYP_tools.bat`** (option 6), type the dataset name and your name. This saves
`reviews/approvals/<dataset>.json` with a fingerprint of that dataset's A (pieces and data) and B.

- The injector only takes pieces of an **approved** dataset (in Python: `load_piece(piece_id)`
  for one piece, or `load_dataset_a(dataset, job)` for the whole of A).
- If anything changes afterwards (a decision, the data, the code), the fingerprint no longer
  matches: the dataset shows **CHANGED since approval** and must be approved again.
- A dataset with undecided flags cannot be approved.

`FYP_tools.bat` (option 5) also shows the status of every dataset (not approved / approved by ... /
CHANGED since approval).

## Step 7. Push

Push `reviews/decisions_aya.csv`, `reviews/approvals/*.json` and your `source.txt` files to
GitHub. The data files and the `results/` folder are never pushed (each person rebuilds them
with `FYP_tools.bat`; with the same data and decisions, the fingerprints match).

Note: the older scripts in `scripts/phase4/` and `reference_gate.py` (the previous step 2 and 3)
are replaced by `FYP_tools.bat` (option 5) and `FYP_tools.bat` (option 6); they are kept only for reference.

---

## Adding a dataset the checker has never seen

If the dataset is one table file (CSV, TXT, Excel or Parquet, also inside a ZIP) with a time
column and one column per sensor: put it in `data/original_datasets/<name>/data/`, then
double-click **`FYP_tools.bat`** (option 3). It finds the time column, format, separator and sensors
by itself and creates the config, so no Python is needed. Then run `FYP_tools.bat` (option 1) as usual.
Details and options: `data/original_datasets/README.md`.

## If something goes wrong

| Message | What to do |
|---|---|
| "No data" for your dataset | the files are not where the checker looks: compare with Step 1 (folder names and file names) |
| "Failed" | take a screenshot of the window and send it |
| "SHA-256 does not match audited index" | a context file in `configs/contexts/` was edited on purpose: in a terminal opened in this folder, run `set PYTHONPATH=src` then `.venv\Scripts\python.exe -m fyp_checker rehash-context <dataset>` (if it was not on purpose, get the file back with `git checkout`) |
| "No review items found" (Step 4) | run `FYP_tools.bat` (option 1) first |
| Viewer: "Could not find the original data" | type the folder `...\data\original_datasets` in the left panel |
