# Examples for raw files

These settings show how to read files with a special layout. They are not needed for the prepared data of
`dataset_preparation/data_for_injection/`, which were made and checked by their own scripts.

```
python -m fyp_checker intel --configs configs/examples --data ../phase1_datasets
```

The window length of 300 is only an example. `max_gap: 10` is our rule for drift, bias and scaling.
