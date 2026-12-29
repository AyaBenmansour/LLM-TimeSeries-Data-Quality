# Phase 1 source-data snapshot

This independent branch contains **only the five locally available Phase 1 source-data folders**, losslessly archived. It does not contain FYP source code, injected data, generated experimental outputs, Phase1_Context_Pack, or the old datasets for which only source.txt remains in the project.

The original files, including the publisher's ZIP archives and the benchmark's raw/interpolated/non-interpolated data, are preserved byte-for-byte. The Utrecht folder also includes the original metadata and quality-control companion code. The snapshot is not a new cleaned reference or a complete copy of every publisher's downloadable record.

## Browse the archived datasets

Each dataset has a separate folder with its compressed parts and a README that lists the exact original file tree.

| Dataset | Original files | Compressed parts |
| --- | ---: | ---: |
| [batch_distillation_plant](archives/batch_distillation_plant/) | 6 | 10 |
| [eye2sky](archives/eye2sky/) | 2 | 10 |
| [intel](archives/intel/) | 270 | 4 |
| [sensorscope](archives/sensorscope/) | 164 | 2 |
| [utrecht](archives/utrecht/) | 8 | 283 |

The individual CSV, TXT and original ZIP files are recovered by restoration, not shown as extracted GitHub files.

## Retrieve and restore

Clone only this branch into a separate folder:

    git clone --single-branch --branch raw-datasets https://github.com/AyaBenmansour/LLM-TimeSeries-Data-Quality.git FYP-raw-datasets

Use Python 3.14 or later to restore to the root of your normal FYP checkout:

    python FYP-raw-datasets/restore.py --destination "PATH_TO_FYP_REPO"

To check archives without extracting:

    python FYP-raw-datasets/restore.py --verify-only

Use --dataset utrecht (or another dataset name) to restore a single dataset. The restored folder layout is the original phase1_datasets/<dataset>/... structure. Existing identical files are skipped; differing files will not be overwritten. Allow room in the system temporary directory for one combined compressed archive during restore.

## Archive organization

One or more independent Zstandard-compressed TAR streams per dataset, divided into numbered binary parts of at most 8 MiB (parts accepted by GitHub before this retry may be up to 90 MiB) to stay below GitHub's 100 MiB object limit. The parts of each stream are concatenated in manifest order; they are not independent TAR files. Eye2Sky contains separate OLUOL and OLWIN streams and both are recovered by the same restore command. manifest.json records SHA-256 hashes of every part, complete archive, and every source file. The earlier dataset_preparation/test_results/input_sha256.txt audit was used as an independent source-integrity reference.

A separate/orphan branch keeps these files out of the main and dataset-preparation working trees, but a full Git clone of all branches may still fetch the compressed data. Clone a code branch with --single-branch if you do not want the archive.

## Source attribution and licences

All rights remain with the original providers. No source measurements have been modified by packaging. The following are the recorded local sources; preserve their license terms and cite the original publications, not this mirror.

| Dataset | Source | Licence / notes |
| --- | --- | --- |
| Batch distillation | Arweiler et al., Batch Distillation Data for Developing Machine Learning Anomaly Detection Methods, https://doi.org/10.5281/zenodo.17395543 | CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ |
| Eye2Sky OLUOL and OLWIN meteorology | Schmidt et al., Eye2Sky dataset, DLR, https://doi.org/10.5281/zenodo.12804613 | Community Data License Agreement - Sharing, version 1.0, https://cdla.dev/sharing-1-0/ (meteorological measurements) |
| Utrecht PV | Visser, Elsinga, AlSkaif and van Sark, Open-source quality control routine and multi-year power generation data of 175 PV systems, https://zenodo.org/records/10953360 | Project records state CC BY 4.0, https://creativecommons.org/licenses/by/4.0/; retain the publisher's notices for companion code |
| Intel Lab and SensorScope benchmark | de Bruijn, Nguyen, Bucur and Tei, Benchmark Datasets for Fault Detection and Classification in Sensor Data, https://doi.org/10.5220/0005637901850195 ; https://www.dropbox.com/s/l98aln9g87caatk/datasets-release-v3.zip?dl=0 | Project documentation records CC BY-SA 4.0, https://creativecommons.org/licenses/by-sa/4.0/; confirm the original benchmark archive's licensing terms before public redistribution. The original Intel Lab data page, https://db.csail.mit.edu/labdata/labdata.html, does not state a license. |
| Original SensorScope | Guillermo Barrenetxea, Sensorscope Data, https://doi.org/10.5281/zenodo.2654726 | Project documentation records CC BY 4.0 for the original data; benchmark-specific license above. |

This snapshot contains benchmark data, including published fault/clean labels and modified benchmark input series. Do not expose audit or labels to a blind LLM detector; follow the project's established no-leakage experiment rules.

## Upload completion
The final commit publishes the complete manifest. Do not restore from a partially uploaded branch.
