# intel

This folder contains the compressed, lossless archive of this dataset. The numbered parts are not independent files; the restoration script joins them in manifest order.

- Original source files: 270
- Original size: 208,552,760 bytes
- Compressed size: 25,425,872 bytes
- Archive parts: 4

From the root of this raw-datasets checkout (Python 3.14+):

    python restore.py --dataset intel --destination "PATH_TO_FYP_REPO"

## Original file structure

The tree below is the exact relative file layout restored by the script. These are inventory entries, not individually downloadable raw files.

```text
└── phase1_datasets/
    └── intel/
        └── data/
            ├── interpolated/
            │   ├── clean/
            │   │   ├── Node01_interpolated.txt
            │   │   ├── Node04_interpolated.txt
            │   │   ├── Node06_interpolated.txt
            │   │   ├── Node19_interpolated.txt
            │   │   ├── Node22_interpolated.txt
            │   │   ├── Node23_interpolated.txt
            │   │   ├── Node29_interpolated.txt
            │   │   ├── Node33_interpolated.txt
            │   │   ├── Node34_interpolated.txt
            │   │   └── Node45_interpolated.txt
            │   ├── injected_bias/
            │   │   ├── mote=19_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=19_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=1_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=1_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=22_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=22_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=23_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=23_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=29_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=29_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=33_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=33_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=34_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=34_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=45_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=45_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=4_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=4_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=6_sensortype=light_faulttype=bias.txt
            │   │   └── mote=6_sensortype=temperature_faulttype=bias.txt
            │   ├── injected_drift/
            │   │   ├── mote=19_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=19_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=1_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=1_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=22_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=22_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=23_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=23_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=29_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=29_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=33_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=33_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=34_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=34_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=45_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=45_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=4_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=4_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=6_sensortype=light_faulttype=drift.txt
            │   │   └── mote=6_sensortype=temperature_faulttype=drift.txt
            │   ├── injected_malfunction/
            │   │   ├── mote=19_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=19_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=1_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=1_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=22_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=22_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=23_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=23_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=29_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=29_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=33_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=33_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=34_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=34_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=45_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=45_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=4_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=4_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=6_sensortype=light_faulttype=malfunction.txt
            │   │   └── mote=6_sensortype=temperature_faulttype=malfunction.txt
            │   ├── injected_mixed/
            │   │   ├── mote=19_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=19_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=1_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=1_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=22_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=22_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=23_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=23_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=29_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=29_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=33_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=33_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=34_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=34_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=45_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=45_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=4_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=4_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=6_sensortype=light_faulttype=mixed.txt
            │   │   └── mote=6_sensortype=temperature_faulttype=mixed.txt
            │   ├── injected_polydrift/
            │   │   ├── mote=19_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=19_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=1_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=1_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=22_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=22_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=23_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=23_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=29_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=29_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=33_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=33_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=34_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=34_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=45_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=45_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=4_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=4_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=6_sensortype=light_faulttype=polydrift.txt
            │   │   └── mote=6_sensortype=temperature_faulttype=polydrift.txt
            │   └── injected_random/
            │       ├── mote=19_sensortype=light_faulttype=random.txt
            │       ├── mote=19_sensortype=temperature_faulttype=random.txt
            │       ├── mote=1_sensortype=light_faulttype=random.txt
            │       ├── mote=1_sensortype=temperature_faulttype=random.txt
            │       ├── mote=22_sensortype=light_faulttype=random.txt
            │       ├── mote=22_sensortype=temperature_faulttype=random.txt
            │       ├── mote=23_sensortype=light_faulttype=random.txt
            │       ├── mote=23_sensortype=temperature_faulttype=random.txt
            │       ├── mote=29_sensortype=light_faulttype=random.txt
            │       ├── mote=29_sensortype=temperature_faulttype=random.txt
            │       ├── mote=33_sensortype=light_faulttype=random.txt
            │       ├── mote=33_sensortype=temperature_faulttype=random.txt
            │       ├── mote=34_sensortype=light_faulttype=random.txt
            │       ├── mote=34_sensortype=temperature_faulttype=random.txt
            │       ├── mote=45_sensortype=light_faulttype=random.txt
            │       ├── mote=45_sensortype=temperature_faulttype=random.txt
            │       ├── mote=4_sensortype=light_faulttype=random.txt
            │       ├── mote=4_sensortype=temperature_faulttype=random.txt
            │       ├── mote=6_sensortype=light_faulttype=random.txt
            │       └── mote=6_sensortype=temperature_faulttype=random.txt
            ├── not-interpolated/
            │   ├── clean/
            │   │   ├── Node01_clean.txt
            │   │   ├── Node04_clean.txt
            │   │   ├── Node06_clean.txt
            │   │   ├── Node19_clean.txt
            │   │   ├── Node22_clean.txt
            │   │   ├── Node23_clean.txt
            │   │   ├── Node29_clean.txt
            │   │   ├── Node33_clean.txt
            │   │   ├── Node34_clean.txt
            │   │   └── Node45_clean.txt
            │   ├── injected_bias/
            │   │   ├── mote=19_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=19_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=1_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=1_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=22_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=22_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=23_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=23_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=29_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=29_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=33_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=33_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=34_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=34_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=45_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=45_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=4_sensortype=light_faulttype=bias.txt
            │   │   ├── mote=4_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=6_sensortype=light_faulttype=bias.txt
            │   │   └── mote=6_sensortype=temperature_faulttype=bias.txt
            │   ├── injected_drift/
            │   │   ├── mote=19_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=19_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=1_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=1_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=22_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=22_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=23_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=23_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=29_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=29_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=33_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=33_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=34_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=34_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=45_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=45_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=4_sensortype=light_faulttype=drift.txt
            │   │   ├── mote=4_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=6_sensortype=light_faulttype=drift.txt
            │   │   └── mote=6_sensortype=temperature_faulttype=drift.txt
            │   ├── injected_malfunction/
            │   │   ├── mote=19_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=19_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=1_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=1_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=22_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=22_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=23_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=23_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=29_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=29_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=33_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=33_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=34_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=34_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=45_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=45_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=4_sensortype=light_faulttype=malfunction.txt
            │   │   ├── mote=4_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=6_sensortype=light_faulttype=malfunction.txt
            │   │   └── mote=6_sensortype=temperature_faulttype=malfunction.txt
            │   ├── injected_mixed/
            │   │   ├── mote=19_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=19_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=1_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=1_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=22_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=22_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=23_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=23_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=29_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=29_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=33_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=33_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=34_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=34_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=45_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=45_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=4_sensortype=light_faulttype=mixed.txt
            │   │   ├── mote=4_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=6_sensortype=light_faulttype=mixed.txt
            │   │   └── mote=6_sensortype=temperature_faulttype=mixed.txt
            │   ├── injected_polydrift/
            │   │   ├── mote=19_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=19_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=1_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=1_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=22_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=22_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=23_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=23_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=29_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=29_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=33_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=33_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=34_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=34_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=45_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=45_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=4_sensortype=light_faulttype=polydrift.txt
            │   │   ├── mote=4_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=6_sensortype=light_faulttype=polydrift.txt
            │   │   └── mote=6_sensortype=temperature_faulttype=polydrift.txt
            │   └── injected_random/
            │       ├── mote=19_sensortype=light_faulttype=random.txt
            │       ├── mote=19_sensortype=temperature_faulttype=random.txt
            │       ├── mote=1_sensortype=light_faulttype=random.txt
            │       ├── mote=1_sensortype=temperature_faulttype=random.txt
            │       ├── mote=22_sensortype=light_faulttype=random.txt
            │       ├── mote=22_sensortype=temperature_faulttype=random.txt
            │       ├── mote=23_sensortype=light_faulttype=random.txt
            │       ├── mote=23_sensortype=temperature_faulttype=random.txt
            │       ├── mote=29_sensortype=light_faulttype=random.txt
            │       ├── mote=29_sensortype=temperature_faulttype=random.txt
            │       ├── mote=33_sensortype=light_faulttype=random.txt
            │       ├── mote=33_sensortype=temperature_faulttype=random.txt
            │       ├── mote=34_sensortype=light_faulttype=random.txt
            │       ├── mote=34_sensortype=temperature_faulttype=random.txt
            │       ├── mote=45_sensortype=light_faulttype=random.txt
            │       ├── mote=45_sensortype=temperature_faulttype=random.txt
            │       ├── mote=4_sensortype=light_faulttype=random.txt
            │       ├── mote=4_sensortype=temperature_faulttype=random.txt
            │       ├── mote=6_sensortype=light_faulttype=random.txt
            │       └── mote=6_sensortype=temperature_faulttype=random.txt
            └── raw/
                ├── Node01.txt
                ├── Node04.txt
                ├── Node06.txt
                ├── Node19.txt
                ├── Node22.txt
                ├── Node23.txt
                ├── Node29.txt
                ├── Node33.txt
                ├── Node34.txt
                └── Node45.txt
```

All source file SHA-256 checksums are recorded in the root [manifest.json](../../manifest.json).
