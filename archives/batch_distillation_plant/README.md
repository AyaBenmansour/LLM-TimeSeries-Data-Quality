# batch_distillation_plant

This folder contains the compressed, lossless archive of this dataset. The numbered parts are not independent files; the restoration script joins them in manifest order.

- Original source files: 6
- Original size: 79,420,497 bytes
- Compressed size: 76,470,756 bytes
- Archive parts: 10

From the root of this raw-datasets checkout (Python 3.14+):

    python restore.py --dataset batch_distillation_plant --destination "PATH_TO_FYP_REPO"

## Original file structure

The tree below is the exact relative file layout restored by the script. These are inventory entries, not individually downloadable raw files.

```text
└── phase1_datasets/
    └── batch_distillation_plant/
        └── data/
            ├── 00_Batch_Distillation_Plant_M-202210_Timeseries_Label_Anomaly_Metadata.zip
            ├── 01_Batch_Distillation_Plant_M-202210_Timeseries_Sensors.zip
            ├── 02_Batch_Distillation_Plant_M-202210_Timeseries_Actuators.zip
            ├── 03_Batch_Distillation_Plant_M-202210_Timeseries_Sensor_Uncertainties.zip
            ├── 06_Batch_Distillation_Plant_M-202210_Tabular_Plant_Information.zip
            └── 07_Batch_Distillation_Plant_M-202210_Tabular_Operation_Logs.zip
```

All source file SHA-256 checksums are recorded in the root [manifest.json](../../manifest.json).
