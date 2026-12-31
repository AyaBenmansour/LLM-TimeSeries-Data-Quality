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

<<<<<<< HEAD
`segments.max_gap: null` leaves gaps intact. Set a dataset-specific nonnegative nominal-slot limit to split when the gap between consecutive usable readings exceeds it. `segments.min_observations` controls reportable region size, independently of the LLM's 300-reading windows. A region starts and ends with usable observations and may contain unavailable or missing slots. Gap counts derived from observed cadence are estimates; a clock error can invalidate them.

Intel's selected experiment uses epoch × 30 seconds as a **sequence coordinate**, not a wall clock. The example restricts reads to 29 Feb–6 Mar 2004 excluding 2 March (source preparation exclusion). Both resets and implicit lost readings are still checked. SensorScope -1 is ambiguous and not globally discarded.

## Outputs

- `problems.csv`: precise source-row ranges for each finding.
- `segments.csv`: group, channel, period, source rows, available readings, nominal missing slots, unavailable slots and total nominal slots.
- `summary.json`: counts, warnings, source hashes and settings. `windows.csv` is empty for region mode (kept only for old clients).

Old configs explicitly containing `windows:` run the original historical preview for reproducibility; that mode is deprecated and **not the new pilot checker**. All shipped configs now use region mode. Physical-event/context masks and reconstruction provenance belong to preparation, not a large automatic defect-detection system. Original timestamps remain in raw files; the report's period identifier and source rows must be retained if downstream data are reconstructed. Each dataset is currently read into memory.
=======
## Segments

A **segment** is a long piece without problems. Our defects are injected into segments.
A piece with fewer than `min_length` real readings is left out.

The checker does not cut windows. Windows are cut later, after the injection, so changing their length never
changes the segments.

| What is found | Effect |
| --- | --- |
| Missing value or lost record | A hole. It cuts if it is longer than `max_gap` readings. `0`: every hole cuts (default). `unlimited`: a hole never cuts |
| Any other problem | Always cuts, and the row is left out |
| Time that goes back | Cuts. A period that an earlier segment covers is not used again |

A lost record and an empty cell count the same. Holes stay holes: they are listed and never filled.

By default, a problem in one channel excludes the row for all channels.
With `channels_together: false`, each channel has its own segments.

## Results, in `results/<dataset>/`

| File | Content |
| --- | --- |
| `problems.csv` | Every problem: channel, time, rows, and the number of records lost in a gap |
| `segments.csv` | Every segment, with its number of readings and of missing readings |
| `summary.json` | The counts, the warnings, the settings, the SHA-256 of the data and the library versions |

- A new run replaces the results of the same dataset. Rename the folder to keep them.
- Row numbers start at 0 and do not count the header or blank lines. With `group_column: source_file` they start
  again in each file; when several files make one series, they count on from file to file.
- The program ends with an error code if a dataset could not be checked. The other datasets are still checked.

## Limits

- It does not look for stuck sensors, drift, outliers, noise or clipping.
- Filled or interpolated values without a flag cannot be seen. Read how the publisher made the data.
- Both copies of a duplicated time are left out, even when they are identical.
- In local time without an offset, a clock change looks like duplicates or a gap. Convert to UTC first.
- Lost records are counted from the times only. If a clock was wrong, so is the count.
- Small delays below the tolerance can add up, so keep the tolerance small.
- There is one interval and one tolerance per settings file.
- It does not know nights, real events, or development and test periods. Our segment lists already respect them.
- Each dataset is loaded into memory.
>>>>>>> 339ce64416ce749f449c274f65fca893fea4297b
