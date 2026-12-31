# Problems in the light checker, and their fixes

27 December 2026. This page lists every problem we found in `fyp_checker`, with its fix.

- **The checker's code has not been changed.** The fixes are in [`proposed_fixes.patch`](proposed_fixes.patch), ready for review.
- **Our prepared data are not affected.** They were made and checked by other scripts, in `dataset_preparation/`.
- Each problem marked "patch" was reproduced or read in the code, then fixed and tested on a separate copy.

**Most urgent:** problems 1 to 4. The checker finishes normally, but the result is wrong.

## Summary

| # | Problem | Group | Fix |
|---|---|---|---|
| 1 | Day and month can be swapped | Wrong result | Patch |
| 2 | A missing code written as text is accepted as a real value | Wrong result | Patch |
| 3 | The same period can be used twice | Wrong result | Patch |
| 4 | A bad timestamp hides the gap next to it | Wrong result | Patch |
| 5 | Valid times with fractions of a second are rejected | Wrong result | Patch |
| 6 | An interval without a unit is read as nanoseconds | Wrong result | Patch |
| 7 | Times stored as numbers are read as nanoseconds | Wrong result | Patch |
| 8 | One text cell can make a whole column unreadable | Wrong result | Patch |
| 9 | Every missing value cuts the series | Against our decisions | Patch, new setting |
| 10 | Only windows are saved, not segments | Against our decisions | Patch |
| 11 | The publisher's quality flags are ignored | Against our decisions | Patch, new setting |
| 12 | One bad channel rejects all channels | Against our decisions | Patch, new setting |
| 13 | Crash when the UTC offset changes | Crash | Patch |
| 14 | Crash on `min: null` or `max: null` | Crash | Patch |
| 15 | Crash when `missing_codes` is empty or a single value | Crash | Patch |
| 16 | Crash when channels are written as a list | Crash | Patch |
| 17 | Crash when the time is the Parquet index | Crash | Patch |
| 18 | `min` equal to `max` is refused | Crash | Patch |
| 19 | Unclear message for a mistake in the settings | Crash | Patch |
| 20 | One failing dataset stops all the others | Crash | Patch |
| 21 | Cannot read a ZIP that holds several files | Reading | Patch, new setting |
| 22 | Cannot read several files of one dataset | Reading | Patch |
| 23 | Cannot read date and time in separate columns | Reading | Patch |
| 24 | The length of a gap is not counted | Reporting | Patch |
| 25 | "Windows kept X of Y" ignores lost records | Reporting | Patch |
| 26 | It can report more windows kept than possible | Reporting | Patch |
| 27 | No count per channel | Reporting | Patch |
| 28 | No warning when a channel has no limits | Reporting | Patch |
| 29 | No warning when no window is kept, and no error code | Reporting | Patch |
| 30 | Results do not say what they were made from | Reporting | Patch |
| 31 | A code with a space around it gets the wrong name | Reporting | Patch |
| 32 | Row numbers do not always match the file | Reporting | Patch (guide) |
| 33 | The main README describes deleted files | Instructions | Patch |
| 34 | The data README describes deleted commands | Instructions | Patch |
| 35 | Two different default data folders | Instructions | Patch |
| 36 | The checker's README misses a step | Instructions | Patch |
| 37 | `.gitignore` rules of the old checker | Instructions | Patch |
| 38 | The only dataset set up is one we excluded | Setup | To decide |
| 39 | None of our five datasets is set up | Setup | Examples below |
| 40 | The tests do not cover these cases | Tests | Patch |

Section 8 lists 13 limits that the patch does **not** remove, and what to do about each.

## 1. Wrong results

### 1. Day and month can be swapped
- **What happens:** without a `format`, pandas guesses the order of day and month. `03/02/2020` (3 February) is read as 2 March.
- **Why it matters:** no problem is reported. With daily data, part of the dates also become "invalid": 59 of 100 in our test.
- **Where:** `reader.py`, `read_table`.
- **Fix:** without a `format`, only year-first times are accepted, such as `2020-02-03 14:00`. If most times cannot be read, the checker stops and asks for a format.
- **Until then:** always fill in `format`.

### 2. A missing code written as text is accepted as a real value
- **What happens:** with `missing_codes: ["-9999"]` and a column of numbers, −9999 is not recognised. It stays in the windows as a normal value, unless a `min` catches it.
- **Where:** `checks.py`, `find_bad_values`.
- **Fix:** a code works the same as text or as a number.
- **Until then:** write number codes without quotes: `[-9999]`.

### 3. The same period can be used twice
- **What happens:** when time jumps back, the series is split there, but both parts are kept. In our test, 20 minutes appeared twice and all 12 windows were kept.
- **Why it matters:** the same moment can end up in two windows, or in both development and test data.
- **Where:** `checker.py`, `_cut_windows`.
- **Fix:** a period already covered by a kept piece is not used again. The same test now keeps 10 windows, without overlap. Two parts in the wrong order that do not overlap are both kept, as before.

### 4. A bad timestamp hides the gap next to it
- **What happens:** the step is measured from the previous row only. If that row has an unreadable time, a one-day gap just after it is not reported.
- **Where:** `checks.py`, `find_time_breaks`.
- **Fix:** the step is measured from the last readable time.
- **Note:** the windows were already correct, because the bad row splits the series. Only the report was wrong.

### 5. Valid times with fractions of a second are rejected
- **What happens:** if the first time is `00:00:00`, a later `00:03:00.250` becomes `invalid_timestamp`.
- **Where:** `reader.py`, `read_table`.
- **Fix:** times with and without fractions are both read.
- **Until then:** set `format: ISO8601`. We tested it and it works.

### 6. An interval without a unit is read as nanoseconds
- **What happens:** `interval: 60` means 60 nanoseconds, so every row is a gap and no window is kept. In YAML, `interval: 1:00:00` without quotes becomes the number 3600, with the same result.
- **Where:** `settings.py`, `TimeAxis`.
- **Fix:** a number without a unit is refused, with a clear message.
- **Until then:** write `1min`, `30s` or `1h`.

### 7. Times stored as numbers are read as nanoseconds
- **What happens:** Unix seconds such as 1577836800 become times in 1970, a few nanoseconds apart. No window is kept.
- **Where:** `reader.py`, `read_table`.
- **Fix:** new setting `time.unit` (`s`, `ms`, `us` or `ns`). Without it, or a `format`, the checker stops and asks. SensorScope stores its time this way.

### 8. One text cell can make a whole column unreadable
- **What happens:** with `1.234,5` style numbers and one text cell such as `err`, all 100 values became `not_a_number`.
- **Where:** `reader.py`, `_read_csv`. It replaces the decimal comma but forgets the thousands separator.
- **Fix:** both are handled. Only the text cell is now reported.

## 2. Against our team decisions

### 9. Every missing value cuts the series
- **Our decision:** original missing values stay as gaps and are treated as MCAR. For drift, bias and scaling, small gaps stay inside, and only holes of more than 10 readings cut.
- **What happens:** the checker lists missing values but never keeps a window that contains one.

| Defect | Our rule | Checker today |
|---|---|---|
| Drift, bias, scaling | Small gaps stay in | Cuts at every gap: **conflict** |
| Short defects | Cut at missing values | Same |
| Short defects in Intel and SensorScope | Short pauses stay in, because records are often lost | Cuts at every pause above its tolerance: **conflict** |

- **How much it matters:** every Intel segment has gaps. In Utrecht, 177 of the 700 long segments we tested have missing values.
- **Fix:** two new settings under `windows`:

| Setting | Meaning | Default |
|---|---|---|
| `max_gap` | Longest hole, in readings, that may stay inside | 0: every hole cuts, as today |
| `max_missing_share` | Largest share of missing readings in a window | 1.0: no extra limit |

- An empty cell and a lost record count the same, and holes that touch are added together.
- Gaps are still listed, never filled. `windows.csv` gives the number of missing readings per window.
- For Utrecht, 5 % (`0.05`) was suggested. **The team has not confirmed it.**

### 10. Only windows are saved, not segments
- **Our decision:** inject into long segments first, cut into windows later.
- **What happens:** the checker cuts fixed windows at once and does not save the long pieces.
- **Fix:** a new file, `segments.csv`, holds the pieces before they are cut. Pieces shorter than one window are left out.

### 11. The publisher's quality flags are ignored
- **What happens:** readings that the publisher marked as bad or interpolated pass, if their value looks possible.
- **Fix:** optional `flag` and `accepted_flags` per channel. Other readings are reported as `rejected_by_flag`:

```yaml
channels:
  T: {min: -40, max: 45, flag: T.flag, accepted_flags: [0]}
```

### 12. One bad channel rejects all channels
- **What happens:** if one channel is empty, no window is kept for any channel. The checker does this on purpose, and it makes sense when windows show all channels together.
- **Why it matters:** we inject into one sensor at a time.
- **Fix:** `channels_together: false` gives each channel its own segments and windows. The default stays as today.

## 3. Crashes

| # | What happens | Fix |
|---|---|---|
| 13 | Times with an offset, such as `+01:00`, crash when the clocks change: "Mixed timezones detected" | They are converted to UTC |
| 14 | `min: null` crashes with a `TypeError` | An empty limit means no limit |
| 15 | `missing_codes: null` or `missing_codes: -9999` crashes | Both are accepted |
| 16 | `channels: [temperature, power]` crashes | A list means channels without limits (see 28) |
| 17 | A Parquet file whose time is the index crashes with a `KeyError` | The index is used as the time |
| 18 | `min: 0, max: 0` is refused, though a channel may have only one possible value | Accepted. `min` above `max` is still refused |
| 19 | A typo such as `lenght`, or a missing section, gives a long Python error without the file name | A short message with the name of the settings file |
| 20 | With several datasets on the command line, the first error stops the rest | The error is shown and the other datasets are still checked |

Problem 20 comes from `__main__.py`. The others come from `settings.py`, `reader.py` and `checks.py`.

## 4. Files it cannot read

| # | What happens | Which data | Fix |
|---|---|---|---|
| 21 | A ZIP with several files is refused | Eye2Sky, batch | New setting `member`, the file inside the ZIP. `*` reads several |
| 22 | `file` names only one file | Intel, SensorScope and batch: one file per mote, node or run | `*` in `file`, for example `raw/Node*.txt`. Set `group_column: source_file` to keep the files apart |
| 23 | Date and time must be in one column | Raw Intel files | `column: [date, time]` |

## 5. Reporting

| # | What happens | Fix |
|---|---|---|
| 24 | A 30-day gap and one lost row both count as 1. Only their start and end times differ | `lost_records` in `problems.csv` and in the summary |
| 25 | Lost records are left out of "kept X of Y". With 1 row lost out of 100, it said 9 of 9 | The total now counts lost records: 9 of 10 |
| 26 | With a stride longer than the window, it said "2 of 1". The name `windows_without_any_problem` is also misleading | Renamed `windows_if_no_problem`. The total is not printed in that case |
| 27 | Counts are for the whole dataset, so a bad channel does not stand out | `problems_by_channel` in the summary |
| 28 | Without `min` and `max`, nothing is impossible. A value of 1,000,000,000 passed without a warning | A warning lists the channels without limits |
| 29 | If no window is kept, nothing warns the user. The program also ends as a success | A warning. If a dataset fails, the program ends with an error code |
| 30 | A new run replaces the old results, and nothing says which file or settings were used | The summary holds the date, the settings and the SHA-256 of the data. Results are still replaced: rename the folder to keep them |
| 31 | `" ?"` is reported as `not_a_number` instead of `missing`. It was rejected in both cases | Spaces around text are ignored |
| 32 | Row numbers do not count the header or blank lines, so they can differ from the line in the file | Explained in the README |

## 6. Instructions and setup

| # | What is wrong | Fix |
|---|---|---|
| 33 | The main `README.md` tells users to double-click `1_run_checks.bat` and `2_view_signals.bat`. Both were deleted | New quick start |
| 34 | `data/original_datasets/README.md` describes the old checker: `run-all`, `new-dataset`, `rehash-context`, `3_add_dataset.bat`, `FYP_DATA_ROOT`, `ingest.py`, Excel files, automatic search for files | Rewritten for the light checker |
| 35 | The checker looks in `data/Phase1_Datasets`, but both guides say `data/original_datasets` | `data/original_datasets` everywhere. For another folder, use `--data` |
| 36 | The README does not say to enter `dataset_checking/` first. Its example uses a folder from one computer | Both corrected |
| 37 | The main `.gitignore` still has two rules for results of the old checker | One rule for `dataset_checking/results/` |
| 38 | The only dataset set up is Penmanshiel WT08. Our context pack **excludes** it: missing values were filled with the previous value, and nothing marks them. The checker cannot see this | **To decide:** delete `penmanshiel_wt08.yaml`, or keep it only as an example |
| 39 | None of our five datasets has a settings file | Not needed for our prepared data. Examples in section 9 |

## 7. Tests (problem 40)

The 22 existing tests are correct (21 pass, 1 is skipped), but they cover neither the cases above nor the command line. The NetCDF test is skipped when `netCDF4` is not installed. The patch adds 34 tests in `tests/test_fixes.py`.

## 8. Limits that the patch does not remove

| # | Limit | What to do |
|---|---|---|
| A | It does not look for stuck sensors, drift, outliers, noise or clipping. Its README says so | Leave it. We keep unexplained places and list them, we do not reject them |
| B | Interpolated or filled values without a flag cannot be seen | Check how the publisher made the data before using it |
| C | A file sorted newest first gives no window, only `out_of_order` | Sort it before checking |
| D | Both copies of a duplicated row are rejected, even if they are identical | Remove one copy when preparing the data, and write it down |
| E | In local time without an offset, the autumn clock change repeats one hour (60 rows marked duplicate in our test) and the spring change looks like a gap | Convert to UTC first |
| F | Small delays below the tolerance can add up. Steps of 75 s passed with an interval of 1 min and a tolerance of 20 s | Keep the tolerance small |
| G | One interval and one tolerance for the whole dataset | Use one settings file per logger type |
| H | It does not know night, development and test periods, or real events such as an eclipse. A window can cross them | Use our segment lists, which already respect them |
| I | Limits are fixed numbers chosen by hand | Take them from the sensor's documentation |
| J | When several files are read together, they must have the same layout. In SensorScope, node 19 has a header line and the other nodes do not | Give that file its own settings |
| K | Files can be told apart by name or by a column, not by both | Use one settings file per case |
| L | Each file is loaded into memory. The full Utrecht file was not tried | Use the prepared Utrecht files |
| M | Library versions are not fixed in `requirements.txt` | We tested with Python 3.14 and pandas 3.1.1. Write down the versions used for the final results |

## 9. Example settings with the patch

These three were tried on the original files. The limits come from `dataset_preparation/scripts/prepare_03_check.py`. `max_gap: 10` is our rule for drift, bias and scaling. The window length of 300 is only an example.

```yaml
# Intel, raw files: one file per mote, date and time in two columns, no header
file: intel/data/raw/Node*.txt
time: {column: [date, clock], interval: 30s, tolerance: 5s}
group_column: source_file
read_options: {sep: " ", header: null, names: [date, clock, epoch, node, temperature, humidity, light, voltage]}
channels:
  temperature: {min: 0, max: 45}
windows: {length: 300, max_gap: 10}
```

```yaml
# SensorScope, raw files: Unix seconds, no header (nodes 10 to 17 here)
file: sensorscope/data/raw/stbernard-meteo-1[0-7]*.txt
time: {column: unix, interval: 2min, tolerance: 5s, unit: s}
group_column: source_file
read_options: {sep: " ", header: null, names: [node, y, mo, d, h, mi, s, unix, temperature, c1, c2, c3, c4, c5, c6, c7, c8]}
missing_codes: [-1.0]            # the network's own fault code
channels:
  temperature: {min: -25, max: 30}
windows: {length: 300, max_gap: 10}
```

```yaml
# Batch distillation: many files in one ZIP (first three operating points here)
file: batch_distillation_plant/data/01_*.zip
member: "*/operating_point_00[1-3]/train_normal*.csv"
time: {column: Time, interval: 1s, format: "%H:%M:%S"}
group_column: source_file
channels:
  T702: {min: -5, max: 250}
windows: {length: 300, max_gap: 10}
```

Run them with `--data` and the folder that holds the originals, for example `--data ../phase1_datasets`.

## 10. How the fixes were tested

| Test | Result |
|---|---|
| Existing and new tests | 55 pass, 1 is skipped (`netCDF4` not installed) |
| Old and patched checker on 1,050 random tables, default settings, none of the bugs involved | Same problems and same windows, every time |
| `max_gap` and `max_missing_share` on 840 random tables, against a separate slow check | No window breaks the rule |
| Original files of Intel, SensorScope (nodes 10 to 17) and batch (three operating points) | Read and checked |
| Patch on a fresh copy of the project | Applies, and all tests pass |

**Not tested:**
- The original Eye2Sky file, because `netCDF4` is not installed on this computer. A small NetCDF file inside a ZIP works.
- The original Utrecht file.
- Penmanshiel, because we do not have its data. Its settings file still loads.

## 11. What changes for users of the patch

- Dates that are not year-first need a `format`. Before, the checker guessed.
- Times stored as numbers need a `unit` or a `format`, and intervals always need a unit.
- `windows_without_any_problem` is now called `windows_if_no_problem`. One existing test was changed for this.
- `problems.csv` and `windows.csv` have new columns. `segments.csv` is new.
- The default data folder is `data/original_datasets`.

## 12. How to apply it

From the main project folder, on a new branch:

```sh
git switch -c checker-fixes
git apply dataset_checking/proposed_fixes.patch
cd dataset_checking
python -m pip install -r requirements.txt
python -m pytest
```

To undo it before committing: `git apply -R dataset_checking/proposed_fixes.patch`, from the main folder.
