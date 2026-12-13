# Original datasets

Put the downloaded files here. Each dataset folder also has a `source.txt` (where it was
downloaded, date, licence, checksum). The data files themselves are not pushed to GitHub.

Expected places (from the `path:` lines of `dataset_checking/configs/screening/<dataset>.yaml`):

```
etth1/data/ETTh1.csv
metropt3/data/metropt+3+dataset.zip
household_electric_power/data/individual+household+electric+power+consumption.zip
penmanshiel_wt08/dataset/penmanshiel_hourly_wt08.parquet
bdg2/data/building-data-genome-project-2/data/meters/raw/electricity.csv
bdg2/data/building-data-genome-project-2/data/meters/cleaned/electricity_cleaned.csv
bdg2/data/building-data-genome-project-2/data/metadata/metadata.csv
bdg2/data/building-data-genome-project-2/data/weather/weather.csv
air_quality/data/air+quality.zip
batadal/data/BATADAL_dataset03.csv
batadal/data/BATADAL_dataset04.csv
batadal/data/BATADAL_test_dataset.zip
tennessee_eastman_process/data/dataverse_files.zip
smart_factory_iot/data/20130794/pairs.zip
```

You only need the datasets you work on. Double-clicking `dataset_checking/1_run_checks.bat`
checks **every dataset whose files are here** and skips the others. At the end it prints:

```
Checked : etth1, metropt3, ...
No data : air_quality, batadal, ...
Failed  : -
```

## How the checker finds the data

There is no fixed path in the code. The checker (`dataset_checking/`) reads the folder
`data/original_datasets/` **of the same project folder**, wherever the project is on the computer:

```
<project folder>/
    data/original_datasets/     <- the checker reads the data here
    dataset_checking/           <- the checker
```

For each file it tries, in this order:

1. the exact place written in the config (list above);
2. a file with the **same name** inside the dataset's folder, even if that folder is named a bit
   differently (case, spaces, `_` or `-` are ignored: `Tennessee Eastman Process/` works for
   `tennessee_eastman_process/`) or the file is in another sub-folder;
3. a file with the same name anywhere in `data/original_datasets/`, only if there is exactly one.

So the safest is still to use the names above, but a different folder layout does not break it.
Do not rename the files themselves, and do not unzip ZIP files (the checker reads inside them).

To use data stored somewhere else, either give the folder on the command line
(`python -m fyp_checker --data-root D:/my/data run-all`) or set the environment variable
`FYP_DATA_ROOT` to that folder. The signal viewer uses the same folder.

## How to put a dataset here

1. Make one folder per dataset, named with the dataset key (for example `etth1`, `batadal`).
2. Put the downloaded files inside it **exactly as downloaded** (do not rename, unzip or edit them).
3. Add a `source.txt` in the dataset folder: where it was downloaded (link), the date, the
   licence and the SHA-256 checksum of each file. This is the only file of the dataset that goes
   to GitHub.
   To get the SHA-256 of a file on Windows, open a terminal in the folder and type
   `certutil -hashfile <file name> SHA256`. The checker also records it, in
   `dataset_checking/results/screening/<dataset>/<job>/run_manifest.json` (`input_files`).

## Adding a new dataset later (no Python needed)

For a dataset the checker has never seen, with **one table file** (CSV, TXT, TSV, Excel or
Parquet, also inside a ZIP) that has a time column and one column per sensor:

1. Put the file in `data/original_datasets/<key>/data/` (key = short name, lowercase, e.g. `my_plant`)
   and write its `source.txt`.
2. Double-click `dataset_checking/3_add_dataset.bat` and answer the questions, or run
   `python -m fyp_checker new-dataset my_plant my_plant/data/plant.csv`
   (options: `--member <file in the ZIP>`, `--time-column Date Time`,
   `--time-format "%d/%m/%Y %H:%M:%S"`, `--missing-markers ? NA`, `--missing-numeric -200`).

   It finds by itself the separator, the decimal comma, the time column(s) and their format,
   the time between readings and the numeric columns, and writes:
   - `dataset_checking/configs/screening/my_plant.yaml` (the checks to run: gaps, time axis,
     frozen values, outliers, level and variance shifts);
   - `dataset_checking/configs/contexts/my_plant/` (list of sensors, units still empty);
   - an entry in `dataset_checking/configs/contexts/context_index.yaml`.
3. Optional: fill in the units and descriptions in `configs/contexts/my_plant/my_plant_context.yaml`
   (and the same in `llm_static_context_NO_LABELS.yaml`), then run
   `python -m fyp_checker rehash-context my_plant`. The checker refuses a context file that was
   changed without this step, on purpose (it keeps the contexts audited).
4. Optional: add rules specific to that machine under `rules:` in its config
   (examples in `etth1.yaml`, `metropt3.yaml`, `batadal.yaml`).
5. Run `1_run_checks.bat`. The new dataset is checked and appears in the signal viewer.

Only files that are not one simple table (several files to join, nested formats such as XES,
R data files) need a reader written in Python in `dataset_checking/src/fyp_checker/ingest.py`
(`ADAPTERS`), like the readers of the nine original datasets.
