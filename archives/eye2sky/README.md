# eye2sky

This folder contains the compressed, lossless archive of this dataset. The numbered parts are not independent files; the restoration script joins them in manifest order.

- Original source files: 1
- Original size: 38,522,149 bytes
- Compressed size: 37,335,621 bytes
- Archive parts: 5

From the root of this raw-datasets checkout (Python 3.14+):

    python restore.py --dataset eye2sky --destination "PATH_TO_FYP_REPO"

## Original file structure

The tree below is the exact relative file layout restored by the script. These are inventory entries, not individually downloadable raw files.

```text
└── phase1_datasets/
    └── eye2sky/
        └── data/
            └── OLUOL.zip
```

All source file SHA-256 checksums are recorded in the root [manifest.json](../../manifest.json).
