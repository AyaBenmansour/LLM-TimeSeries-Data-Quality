# Light checker

Checks time series before defects are injected, and finds the parts that contain no obvious problem.
It never labels, repairs or changes the data. A part that is kept is "screened", not proven clean.

## Use

You need Python 3.10 or newer. From the main folder of the project:

```
cd dataset_checking
python -m pip install -r requirements.txt
python -m fyp_checker penmanshiel_wt08
python -m pytest
```

The datasets are read from `data/original_datasets/`. For another folder, add `--data "D:\my\folder"`.
To add a dataset, copy `configs/_template.yaml` to `configs/<dataset>.yaml` and fill it in.
Files with a special layout: see `configs/examples/`.

It reads `.csv`, `.txt`, `.tsv`, `.dat`, `.data` (also `.gz`), `.parquet` and `.nc`, alone or inside a `.zip`.

## What it checks

| Family | Problems |
| --- | --- |
| Time axis | `gap`, `irregular_step`, `out_of_order`, `duplicate_timestamp`, `invalid_timestamp` |
| Missing values | `missing` (empty cells and the codes listed in the settings) |
| Structure | `not_a_number`, `infinite` |
| Impossible values | `impossible_value` (outside the `min` / `max` of the channel) |
| Publisher's flags | `rejected_by_flag` (the flag is not one of `accepted_flags`) |

## Segments and windows

A **segment** is a long piece without problems. Our defects are injected into segments.
A **window** is a part of a segment with a fixed length. Pieces shorter than one window are left out.

| What is found | Effect |
| --- | --- |
| Missing value or lost record | A hole. It cuts the segment if it is longer than `max_gap` readings (default 0: every hole cuts) |
| Any other problem | Always cuts, and the row is left out |
| Time that goes back | Cuts. A period that an earlier segment covers is not used again |

A lost record and an empty cell count the same, so a window always covers the same duration.
Holes stay holes: they are listed and never filled.

By default, a problem in one channel excludes the row for all channels, because windows show them together.
With `channels_together: false`, each channel has its own segments and windows.

## Results, in `results/<dataset>/`

| File | Content |
| --- | --- |
| `problems.csv` | Every problem: channel, time, rows, and the number of records lost in a gap |
| `segments.csv` | Every segment, with its number of readings and of missing readings |
| `windows.csv` | Every window, with its segment and its number of missing readings |
| `summary.json` | The counts, the warnings, the settings, the SHA-256 of the data and the library versions |

- A new run replaces the results of the same dataset. Rename the folder to keep them.
- Row numbers start at 0 and do not count the header or blank lines. With `group_column: source_file` they start
  again in each file; when several files make one series, they count on from file to file.
- "Windows kept X of Y": Y is the number of windows if the series had no problem at all, lost records included.
- The program ends with an error code if a dataset could not be checked. The other datasets are still checked.

## Limits

- It does not look for stuck sensors, drift, outliers, noise or clipping.
- Filled or interpolated values without a flag cannot be seen. Read how the publisher made the data.
- Both copies of a duplicated time are left out, even when they are identical.
- In local time without an offset, a clock change looks like duplicates or a gap. Convert to UTC first.
- Lost records are counted from the times only. If a clock was wrong, so is the count.
- Small delays below the tolerance can add up, so keep the tolerance small.
- There is one interval and one tolerance per settings file.
- It does not know nights, real events, or development and test periods. Our segment lists already respect them.
- Each dataset is loaded into memory.
