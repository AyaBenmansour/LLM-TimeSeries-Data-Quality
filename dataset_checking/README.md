# Light checker: region-first screening

This checker preserves the original files. It describes timestamp structure, declared invalid values and available regions; it does not certify "clean" data, identify physical events, or generate evaluation windows.

## Run

From the repository root (PowerShell):

```powershell
$env:PYTHONPATH = "dataset_checking"
python -m fyp_checker intel sensorscope batch_distillation --configs dataset_checking/configs/examples --data phase1_datasets
python -m pytest dataset_checking/tests
```

Copy `configs/_template.yaml` for a new dataset. Supported formats: CSV/TXT/TSV/DAT/DATA, Parquet, NetCDF, compressed and ZIP files. The raw examples are scoped examples, not preparation of all datasets.

## Region rules

| Finding | Treatment |
|---|---|
| Missing cell or implicit gap | Record it; preserve the surrounding observations. |
| Irregular positive step | Report. Do not infer a missing slot if the estimated count is zero. Do not cut unless `split_irregular: true`. |
| Identical repeated time, value and declared flag | Keep one representative in each channel; report extra copies. |
| Conflicting repeated time | Unavailable for that channel at that moment; preserve every original row on disk. |
| Clock moves backwards / unreadable time | Start a new clock period. Do not reorder or delete earlier/later overlapping clock periods. |
| Known invalid numeric value or rejected publisher flag | Unavailable for that channel; not an automatic region boundary. |
| Ambiguous code or unsourced range | Report a candidate for review, not proof of a defect; retain. |
| Declared binding range | Only apply as a rejection rule when a `constraint_source` is explicitly supplied. Its accuracy still requires domain review. |

Per-channel screening is the default. `channels_together: true` is optional for applications that require the same simultaneous support.

`segments.max_gap: null` leaves gaps intact. Set a dataset-specific nonnegative nominal-slot limit to split when the gap between consecutive usable readings exceeds it. `segments.min_observations` controls reportable region size, independently of the LLM's 300-reading windows. A region starts and ends with usable observations and may contain unavailable or missing slots. Gap counts derived from observed cadence are estimates; a clock error can invalidate them.

Intel's selected experiment uses epoch × 30 seconds as a **sequence coordinate**, not a wall clock. The example restricts reads to 29 Feb–6 Mar 2004 excluding 2 March (source preparation exclusion). Both resets and implicit lost readings are still checked. SensorScope -1 is ambiguous and not globally discarded.

## Outputs

- `problems.csv`: precise source-row ranges for each finding.
- `segments.csv`: group, channel, period, source rows, available readings, nominal missing slots, unavailable slots and total nominal slots.
- `summary.json`: counts, warnings, source hashes and settings. It includes the total readings and missing slots in reported segments.

The checker never generates evaluation windows. Old `windows:` configs are rejected with a migration message. All shipped configs use the region-first policy above.

For compatibility with the older segment-only checker, `segments: {min_length: 300, max_gap: 10}` still selects its strict segmentation rules (no windows, but cuts on rejected values and irregular steps, and excludes overlapping time coverage). Use `min_observations` instead of `min_length` for the region-first policy. Do not mix those two keys. In region-first mode `max_gap: unlimited` is an alias for `null`. Strict mode remains only for reproducing earlier checks; its results are not interchangeable with the region-first preparation rules. Physical-event/context masks and reconstruction provenance belong to preparation, not a large automatic defect-detection system. Original timestamps remain in raw files; the report's period identifier and source rows must be retained if downstream data are reconstructed. Each dataset is currently read into memory. Row numbers refer to source records, starting at zero; with file grouping they restart in each file. A new run replaces the checker outputs for that dataset. Failed datasets are reported without stopping the others.
