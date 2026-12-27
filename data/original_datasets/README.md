# Original datasets

Put the downloaded files here, one folder per dataset. They stay on your computer: only this page and the
`source.txt` files go to GitHub.

```
data/original_datasets/
    <dataset>/
        source.txt
        data/<files exactly as downloaded>
```

## Add a dataset

1. Make a folder with a short name in lowercase, for example `my_plant`.
2. Put the downloaded files inside. Do not rename, edit or unzip them: the checker reads inside ZIP files.
3. Write `source.txt`: the link, the date, the licence and the SHA-256 of each file.
   On Windows: `certutil -hashfile <file name> SHA256`.
4. Copy `dataset_checking/configs/_template.yaml` to `dataset_checking/configs/my_plant.yaml` and fill it in.
   The line `file:` is the place of the file inside this folder, for example `my_plant/data/plant.csv`.
5. Check it:

```
cd dataset_checking
python -m fyp_checker my_plant
```

If the data are in another folder, add `--data` and that folder.
The checker is explained in [its README](../../dataset_checking/README.md).

The five datasets used for injection are already prepared in `dataset_preparation/data_for_injection/`.
The `source.txt` files kept here belong to the first datasets of the project.
