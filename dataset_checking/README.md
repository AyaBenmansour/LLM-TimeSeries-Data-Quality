# Light checker

Checks prepared time series (Phase 1) before defects are injected, and cuts windows that contain no problem.
It does not label, repair or change the data. A window that is kept is "screened", not proven clean.

## What it checks

| Family | Problems |
| --- | --- |
| Time axis | `gap`, `irregular_step`, `out_of_order`, `duplicate_timestamp`, `invalid_timestamp` |
| Missing values | `missing` (empty cells and the codes listed in the settings) |
| Structure | `not_a_number`, `infinite` |
| Impossible values | `impossible_value` (outside the `min` / `max` of the channel) |

It does not look for frozen sensors, drift, outliers or noise.

## Use

```
pip install -r requirements.txt
python -m fyp_checker penmanshiel_wt08 --data "D:\FYP\Old Datasets\original_datasets"
python -m pytest
```

Without `--data`, the datasets are read from `data/Phase1_Datasets`.
To add a dataset, copy `configs/_template.yaml` to `configs/<dataset>.yaml` and fill it in.

## Results, in `results/<dataset>/`

- `problems.csv`: every problem, with its channel, time and rows.
- `windows.csv`: the first and last row of each window that can receive defects.
- `summary.json`: the counts.

Row numbers start at 0 and refer to the original file. If the settings have a `group_column`, a window contains
only the rows of its group.
