# utrecht

This folder contains the compressed, lossless archive of this dataset. The numbered parts are not independent files; the restoration script joins them in manifest order.

- Original source files: 8
- Original size: 7,787,952,960 bytes
- Compressed size: 2,224,316,859 bytes
- Archive parts: 283

From the root of this raw-datasets checkout (Python 3.14+):

    python restore.py --dataset utrecht --destination "PATH_TO_FYP_REPO"

## Original file structure

The tree below is the exact relative file layout restored by the script. These are inventory entries, not individually downloadable raw files.

```text
└── phase1_datasets/
    └── utrecht/
        ├── data/
        │   ├── filtered_pv_power_measurements_ac.csv
        │   └── unfiltered_pv_power_measurements.csv
        └── others/
            ├── __init__.py
            ├── example.py
            ├── metadata.csv
            ├── metadata_units.csv
            ├── qcpv.py
            └── qcpv.zip
```

All source file SHA-256 checksums are recorded in the root [manifest.json](../../manifest.json).
