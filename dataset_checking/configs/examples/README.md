# Examples for raw files

Examples show a scoped read of Intel, SensorScope and batch sensor archives.

```powershell
$env:PYTHONPATH = "dataset_checking"
python -m fyp_checker intel sensorscope batch_distillation --configs dataset_checking/configs/examples --data phase1_datasets
```

They use the region checker (no windows). The gap threshold is deliberately unset until validated against the actual dataset; the report records gap lengths so this decision can be made without discarding data. Intel uses the selected raw week and explicitly represents epochs as elapsed nominal seconds. SensorScope reports -1 as ambiguous instead of declaring all instances missing.
