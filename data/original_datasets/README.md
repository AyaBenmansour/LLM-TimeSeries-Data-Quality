# Original datasets

Put the downloaded files here, with exactly these names. Each dataset folder also has a
`source.txt` (where it was downloaded, date, checksum). The data files themselves are not
pushed to GitHub.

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
tennessee_eastman _process/data/dataverse_files.zip
smart_factory_iot/data/20130794/pairs.zip
```

The exact paths come from `dataset_checking/configs/screening/<dataset>.yaml` (`path:`).

## How the checker finds the data

There is no fixed path in the code. The checker (`dataset_checking/`) looks for the data in
the folder `data/original_datasets/` **of the same project folder**, wherever the project is
on the computer:

```
<project folder>/
    data/original_datasets/     <- the checker reads the data here
    dataset_checking/           <- the checker
```

Inside that folder, each dataset's file is found with the `path:` line of its config
(`dataset_checking/configs/screening/<dataset>.yaml`), for example
`path: etth1/data/ETTh1.csv` means `data/original_datasets/etth1/data/ETTh1.csv`.

To use data stored somewhere else, either give the folder on the command line
(`python -m fyp_checker --data-root D:/my/data run --dataset etth1`) or set the
environment variable `FYP_DATA_ROOT` to that folder. The signal viewer uses the same folder.

## How to put a dataset here

1. Make one folder per dataset, named with the dataset key used in
   `dataset_checking/configs/screening/` (for example `etth1`, `bdg2`).
2. Put the downloaded files inside it **exactly as downloaded** (do not rename,
   unzip or edit them; the checker verifies their checksums). The paths must match
   the list above.
3. Add a `source.txt` in the dataset folder: where it was downloaded (link),
   the date, the licence and the SHA-256 checksum of each file. This is the only
   file of the dataset that goes to GitHub.

## Adding a new dataset later

Use the same simple layout every time:

```
<dataset_key>/
    source.txt
    data/<files exactly as downloaded>
```

The checker does not guess the layout: it reads the `path:` line of the dataset's
config. A new dataset therefore also needs, in `dataset_checking/`:

1. `configs/screening/<dataset_key>.yaml` with `path: <dataset_key>/data/<file>`
   and the checks to run,
2. a context file in `configs/contexts/` (sensors, units, known events),
3. a reader for its file format in `src/fyp_checker/ingest.py` (`ADAPTERS`).
