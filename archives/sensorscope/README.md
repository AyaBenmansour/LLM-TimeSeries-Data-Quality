# sensorscope

This folder contains the compressed, lossless archive of this dataset. The numbered parts are not independent files; the restoration script joins them in manifest order.

- Original source files: 164
- Original size: 93,395,172 bytes
- Compressed size: 15,402,624 bytes
- Archive parts: 2

From the root of this raw-datasets checkout (Python 3.14+):

    python restore.py --dataset sensorscope --destination "PATH_TO_FYP_REPO"

## Original file structure

The tree below is the exact relative file layout restored by the script. These are inventory entries, not individually downloadable raw files.

```text
└── phase1_datasets/
    └── sensorscope/
        └── data/
            ├── interpolated/
            │   ├── clean/
            │   │   ├── stbernard-meteo-15_interpolated.txt
            │   │   ├── stbernard-meteo-17_interpolated.txt
            │   │   ├── stbernard-meteo-18_interpolated.txt
            │   │   ├── stbernard-meteo-19_interpolated.txt
            │   │   ├── stbernard-meteo-20_interpolated.txt
            │   │   ├── stbernard-meteo-29_interpolated.txt
            │   │   ├── stbernard-meteo-2_interpolated.txt
            │   │   ├── stbernard-meteo-6_interpolated.txt
            │   │   ├── stbernard-meteo-7_interpolated.txt
            │   │   └── stbernard-meteo-9_interpolated.txt
            │   ├── injected_bias/
            │   │   ├── mote='15'_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote='17'_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote='18'_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote='19'_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote='2'_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote='20'_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote='29'_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote='6'_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote='7'_sensortype=temperature_faulttype=bias.txt
            │   │   └── mote='9'_sensortype=temperature_faulttype=bias.txt
            │   ├── injected_drift/
            │   │   ├── mote='15'_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote='17'_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote='18'_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote='19'_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote='2'_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote='20'_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote='29'_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote='6'_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote='7'_sensortype=temperature_faulttype=drift.txt
            │   │   └── mote='9'_sensortype=temperature_faulttype=drift.txt
            │   ├── injected_malfunction/
            │   │   ├── mote='15'_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote='17'_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote='18'_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote='19'_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote='2'_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote='20'_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote='29'_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote='6'_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote='7'_sensortype=temperature_faulttype=malfunction.txt
            │   │   └── mote='9'_sensortype=temperature_faulttype=malfunction.txt
            │   ├── injected_mixed/
            │   │   ├── mote='15'_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote='17'_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote='18'_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote='19'_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote='2'_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote='20'_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote='29'_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote='6'_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote='7'_sensortype=temperature_faulttype=mixed.txt
            │   │   └── mote='9'_sensortype=temperature_faulttype=mixed.txt
            │   ├── injected_polydrift/
            │   │   ├── mote='15'_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote='17'_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote='18'_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote='19'_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote='2'_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote='20'_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote='29'_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote='6'_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote='7'_sensortype=temperature_faulttype=polydrift.txt
            │   │   └── mote='9'_sensortype=temperature_faulttype=polydrift.txt
            │   └── injected_random/
            │       ├── mote='15'_sensortype=temperature_faulttype=random.txt
            │       ├── mote='17'_sensortype=temperature_faulttype=random.txt
            │       ├── mote='18'_sensortype=temperature_faulttype=random.txt
            │       ├── mote='19'_sensortype=temperature_faulttype=random.txt
            │       ├── mote='2'_sensortype=temperature_faulttype=random.txt
            │       ├── mote='20'_sensortype=temperature_faulttype=random.txt
            │       ├── mote='29'_sensortype=temperature_faulttype=random.txt
            │       ├── mote='6'_sensortype=temperature_faulttype=random.txt
            │       ├── mote='7'_sensortype=temperature_faulttype=random.txt
            │       └── mote='9'_sensortype=temperature_faulttype=random.txt
            ├── not-interpolated/
            │   ├── injected_bias/
            │   │   ├── mote=15_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=17_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=18_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=19_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=20_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=29_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=2_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=6_sensortype=temperature_faulttype=bias.txt
            │   │   ├── mote=7_sensortype=temperature_faulttype=bias.txt
            │   │   └── mote=9_sensortype=temperature_faulttype=bias.txt
            │   ├── injected_drift/
            │   │   ├── mote=15_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=17_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=18_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=19_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=20_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=29_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=2_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=6_sensortype=temperature_faulttype=drift.txt
            │   │   ├── mote=7_sensortype=temperature_faulttype=drift.txt
            │   │   └── mote=9_sensortype=temperature_faulttype=drift.txt
            │   ├── injected_malfunction/
            │   │   ├── mote=15_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=17_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=18_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=19_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=20_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=29_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=2_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=6_sensortype=temperature_faulttype=malfunction.txt
            │   │   ├── mote=7_sensortype=temperature_faulttype=malfunction.txt
            │   │   └── mote=9_sensortype=temperature_faulttype=malfunction.txt
            │   ├── injected_mixed/
            │   │   ├── mote=15_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=17_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=18_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=19_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=20_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=29_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=2_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=6_sensortype=temperature_faulttype=mixed.txt
            │   │   ├── mote=7_sensortype=temperature_faulttype=mixed.txt
            │   │   └── mote=9_sensortype=temperature_faulttype=mixed.txt
            │   ├── injected_polydrift/
            │   │   ├── mote=15_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=17_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=18_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=19_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=20_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=29_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=2_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=6_sensortype=temperature_faulttype=polydrift.txt
            │   │   ├── mote=7_sensortype=temperature_faulttype=polydrift.txt
            │   │   └── mote=9_sensortype=temperature_faulttype=polydrift.txt
            │   ├── injected_random/
            │   │   ├── mote=15_sensortype=temperature_faulttype=random.txt
            │   │   ├── mote=17_sensortype=temperature_faulttype=random.txt
            │   │   ├── mote=18_sensortype=temperature_faulttype=random.txt
            │   │   ├── mote=19_sensortype=temperature_faulttype=random.txt
            │   │   ├── mote=20_sensortype=temperature_faulttype=random.txt
            │   │   ├── mote=29_sensortype=temperature_faulttype=random.txt
            │   │   ├── mote=2_sensortype=temperature_faulttype=random.txt
            │   │   ├── mote=6_sensortype=temperature_faulttype=random.txt
            │   │   ├── mote=7_sensortype=temperature_faulttype=random.txt
            │   │   └── mote=9_sensortype=temperature_faulttype=random.txt
            │   └── motes_clean/
            │       ├── stbernard-meteo-15_clean_formatted.txt
            │       ├── stbernard-meteo-17_clean_formatted.txt
            │       ├── stbernard-meteo-18_clean_formatted.txt
            │       ├── stbernard-meteo-19_clean_formatted.txt
            │       ├── stbernard-meteo-20_clean_formatted.txt
            │       ├── stbernard-meteo-29_clean_formatted.txt
            │       ├── stbernard-meteo-2_clean_formatted.txt
            │       ├── stbernard-meteo-6_clean_formatted.txt
            │       ├── stbernard-meteo-7_clean_formatted.txt
            │       └── stbernard-meteo-9_clean_formatted.txt
            └── raw/
                ├── stbernard-meteo-10.txt
                ├── stbernard-meteo-11.txt
                ├── stbernard-meteo-12.txt
                ├── stbernard-meteo-13.txt
                ├── stbernard-meteo-14.txt
                ├── stbernard-meteo-15.txt
                ├── stbernard-meteo-17.txt
                ├── stbernard-meteo-18.txt
                ├── stbernard-meteo-19.txt
                ├── stbernard-meteo-2.txt
                ├── stbernard-meteo-20.txt
                ├── stbernard-meteo-25.txt
                ├── stbernard-meteo-28.txt
                ├── stbernard-meteo-29.txt
                ├── stbernard-meteo-3.txt
                ├── stbernard-meteo-31.txt
                ├── stbernard-meteo-32.txt
                ├── stbernard-meteo-4.txt
                ├── stbernard-meteo-5.txt
                ├── stbernard-meteo-6.txt
                ├── stbernard-meteo-7.txt
                ├── stbernard-meteo-8.txt
                ├── stbernard-meteo-9.txt
                └── stbernard-meteo-def.txt
```

All source file SHA-256 checksums are recorded in the root [manifest.json](../../manifest.json).
