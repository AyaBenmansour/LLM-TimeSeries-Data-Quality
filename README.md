# LLM-Based Time-Series Data Quality Assessment

## Repository layout

| Folder | Purpose |
|---|---|
| [`dataset_checking/`](dataset_checking/README.md) | Light checker (`fyp_checker`): time axis, missing values, impossible values; gives the parts without obvious problems |
| `dataset_checking_old/` | First checker, kept for its decisions and its viewer. Not used any more |
| [`defect_injection/`](defect_injection/README.md) | `tsdq` package: controlled defect injection, its configs, docs, tests and defect gallery |
| [`dataset_preparation/`](dataset_preparation/README.md) | Choice of the five datasets, [team decisions](dataset_preparation/TEAM_DECISIONS.md) and [data ready for injection](dataset_preparation/data_for_injection/README.md) |
| `baselines/` | Classical (non-LLM) detection baselines |
| `models/` | LLM-based detection / rating framework |
| `evaluation/` | Metrics and scoring against injected ground truth |
| `experiments/`, `notebooks/` | Experiment scripts and exploratory notebooks |
| `data/`, `results/` | Datasets and run outputs (git-ignored). Original datasets go in `data/original_datasets/` (see its README); the checker reads them there |

### Quick start (dataset checking)

```sh
cd dataset_checking
python -m pip install -r requirements.txt
python -m fyp_checker penmanshiel_wt08
```

The datasets are read from `data/original_datasets/` (see [its README](data/original_datasets/README.md)), or from
the folder given with `--data`. Each dataset has a settings file in `dataset_checking/configs/`.

### Quick start (defect injection)

```sh
cd defect_injection
python -m pip install -r requirements.txt
python -m pytest -q
```

## Overview

Data quality is a fundamental requirement for reliable time-series analytics. However, real-world sensor and telemetry data frequently suffer from missing values, noise, outliers, communication failures, and temporal or concept drift.

This research project investigates the capabilities of Large Language Models (LLMs) in detecting, localizing, quantifying, and interpreting data quality defects in time-series data.

The main objective is to develop a systematic and reproducible framework for benchmarking LLM-based approaches to time-series data quality assessment, with a potential extension toward targeted data quality mitigation.

## Research Objectives

### 1. Benchmark Curation and Controlled Defect Injection

- Review existing approaches to LLM-based time-series analytics and data quality assessment.
- Select and preprocess representative real-world time-series datasets.
- Develop controlled data quality defect injection pipelines.
- Characterize and quantify different types and severities of data quality defects.

### 2. LLM-Based Quality Detection and Rating

- Investigate the capabilities of open-source LLMs in identifying and localizing data quality defects.
- Evaluate their ability to estimate defect severity.
- Generate structured and interpretable data quality ratings.
- Assess diagnostic reliability and hallucination rates.
- Compare LLM-based approaches against traditional baseline methods.

### 3. Data Quality Mitigation (Optional Extension)

- Investigate targeted correction and imputation strategies.
- Explore the mitigation of selected data quality defects.
- Evaluate improvements in data quality after correction.

## Proposed Framework

The proposed methodology consists of the following stages:

1. Real-world time-series dataset collection and preprocessing.
2. Controlled defect injection and ground-truth generation.
3. LLM-based data quality assessment.
4. Defect detection, localization, and severity estimation.
5. Structured quality rating and diagnostic interpretation.
6. Performance evaluation and comparison against baseline methods.
7. Targeted quality mitigation (optional).

## Data Quality Dimensions

| Defect | Description |
|---|---|
| Missing Values | Missing observations within a time series. |
| Sensor Noise | Unwanted perturbations affecting recorded measurements. |
| Outliers | Abnormal observations deviating from expected patterns. |
| Communication Failures | Data disruptions caused by transmission or connectivity issues. |
| Temporal Drift | Changes in the temporal characteristics of the data. |
| Concept Drift | Changes in the underlying data-generating relationships. |

## Evaluation

The proposed framework will be evaluated across several dimensions:

- Defect detection accuracy.
- Anomaly localization performance.
- Defect severity estimation.
- Data quality rating accuracy.
- Hallucination rates.
- Semantic diagnostic reliability.
- Comparative performance against traditional methods.

## Research Roadmap

| Phase | Period | Focus |
|---|---|---|
| Phase 1 | October – November | Literature review, dataset curation, and baseline preparation. |
| Phase 2 | December – February | Defect injection, LLM evaluation, and framework development. |
| Phase 3 | March – April | Optional mitigation, comparative experiments, and framework finalization. |
| Phase 4 | Late April – Late May | Research manuscript, thesis writing, and reproducibility. |

The roadmap remains flexible and may evolve according to experimental findings and research progress.

## Expected Contributions

- A systematic benchmark for LLM-based time-series data quality assessment.
- Reproducible data quality defect generation pipelines.
- A structured framework for defect detection, localization, and quality rating.
- An empirical investigation of LLM capabilities and limitations in time-series data quality assessment.
- A potential targeted data quality mitigation approach.
- A documented open-source research artifact.



## Project Status

This repository accompanies an ongoing Master's thesis research project. The implementation, experimental results, datasets, and documentation will be progressively updated throughout the research.

## Keywords

Large Language Models · Time-Series Analytics · Data Quality Assessment · Anomaly Detection · Data-Centric AI · Time-Series Imputation · Edge Sensor Telemetry
