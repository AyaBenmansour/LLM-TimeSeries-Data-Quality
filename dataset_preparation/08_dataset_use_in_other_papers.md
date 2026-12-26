# Who else used Eye2Sky, Utrecht and the batch data?

25 December 2026. Question: can we justify our dataset choice by saying that similar work used them?

**Short answer.** For batch distillation, yes: it was built for anomaly detection and has already been used for it. For Utrecht, partly: it is widely used, but mostly for forecasting; its data-quality link is its own cleaning routine and one paper on missing values. For Eye2Sky, no: we found only solar forecasting and cloud work. We found no paper that injects sensor defects into any of the three.

## Batch distillation: strong

| Paper | How it uses the data | Closeness to our task |
|---|---|---|
| [NoBOOM, NeurIPS 2025](https://papers.neurips.cc/paper_files/paper/2025/file/96f8c5e879c339dae55e6c2188b02a33-Paper-Datasets_and_Benchmarks_Track.pdf) | Two of its anomaly detection benchmarks come from this plant (`abm`, `bpw`) | **High.** Time-series anomaly detection |
| [UTOPYA, 2026](https://arxiv.org/pdf/2605.18188) | Trains and tests an anomaly detector on the 119 experiments | **High.** Also adds random noise and scales values by 0.9 to 1.1 during training, to imitate sensor noise and "small calibration differences" (p. 20) |
| [Marin-Lopez and Martínez-Cadena, 2026](https://doi.org/10.1016/j.chemolab.2026.105909) | Window-based anomaly detection; reported to detect 75 of 81 anomalous experiments, with false alarms in 15 of 38 normal ones | **High.** We saw only parts of the abstract in search results |
| [Saturn, 2026](https://arxiv.org/pdf/2612.23735) | Asks models, including an LLM, to name the type of each sensor (pp. 37-38) | **Medium.** An LLM reads these series, but not to find defects |
| [Sequential detection of stable intervals, 2026](https://arxiv.org/pdf/2612.01962) | Detects when the column becomes stable and when it changes afterwards (p. 28) | **Medium.** Change detection |

These papers look for **process** anomalies, not sensor defects.

The [data paper](https://doi.org/10.1038/s41597-026-07124-3) itself is titled "Batch distillation data for developing machine learning anomaly detection methods".

## Utrecht PV: partial

Semantic Scholar and OpenCitations list about 25 citing works. For 11 of them, the citing sentence confirms that they use the measurements.

| Paper | How it uses the data | Closeness to our task |
|---|---|---|
| [Visser et al. 2022](https://doi.org/10.1063/5.0100939), the data paper | Publishes the raw data together with an open quality-control routine | **High.** Data quality is its subject |
| [Clustering rooftop PV systems, 2025](https://arxiv.org/pdf/2505.10699) | All 175 systems; supports "reliable missing-value imputation" | **Medium.** Missing data |
| [Finnish solar dataset, 2025](https://doi.org/10.1002/gdj3.70039) | Uses the **routine**, not the data, and reports its limits in low sun | **Medium.** Reuse of the cleaning method |
| [Living Forecast 2025](https://arxiv.org/pdf/2510.12271), [Q-CNN-GRU 2025](https://doi.org/10.1038/s41598-025-12797-8), [conformal prediction 2024](https://arxiv.org/abs/2403.20149) and others | Power forecasting | **Low.** Shows only that the data are accepted |

We found no anomaly detection, fault detection or defect injection on these data.

## Eye2Sky: weak

Semantic Scholar lists 8 citing works, and an earlier OpenAlex check listed 18. Their titles concern solar forecasting, clouds and satellite products. The only citing sentence we could read ([LenghuSky-8](https://doi.org/10.1109/CVPRF71909.2026.00175)) compares datasets. No title mentions anomaly detection, data quality or defect injection. Several full texts were blocked.

What we can cite instead:

- **Good documentation:** a peer-reviewed [data paper](https://doi.org/10.1127/metz/2025/1245), quality flags, and a second station that serves as a neighbour.
- **Same kind of sensor in similar work:** a [2025 IEEE paper](https://ieeexplore.ieee.org/document/11126071/) on real solar data applies bias, drift, intermittent and freezing faults to the sunlight sensor signal. We saw only the search summary, so read it before citing.

## Intel Lab and SensorScope: the direct precedents

These two are the ones already used for injecting defects: [de Bruijn et al. 2016](https://www.scitepress.org/Papers/2016/56379/56379.pdf) used both, and [Takruri 2009](https://opus.lib.uts.edu.au/bitstream/10453/30253/8/02Whole.pdf) injected drift into Intel. Keeping them links our work to earlier work, even if they carry fewer defects.

## Is it a problem that some of them are known for forecasting?

No. Papers close to our task did the same:

- [TSQAgent, 2026](https://arxiv.org/pdf/2606.03629) uses LLMs to judge time-series quality. Four of its eleven real datasets are long-term forecasting datasets: Electricity, ExchangeRate, Traffic and Weather (p. 7).
- [TS-Fault, 2026](https://arxiv.org/pdf/2606.18539) injects faults into "six widely used multivariate long-term forecasting datasets" (p. 7).
- [SensorFault-Bench, 2026](https://arxiv.org/pdf/2605.10822) injects sensor faults into ETTh1 and Traffic, which it calls "public forecasting benchmarks" (p. 4).

TS-Fault and SensorFault-Bench then measure forecasting errors, not whether a model finds the defect. What matters for us is that the series are real sensor measurements and that we know what we changed. The honest weak points are different: the data are not certified clean, and no earlier result exists on them to compare with. Untouched control windows answer the first; running simple baseline methods on the same windows answers the second.

## What we can write

> Intel Lab and SensorScope were kept because earlier studies injected sensor faults into them. The batch distillation data were published for anomaly detection and are used in recent benchmarks. The Utrecht data were published together with a quality-control routine and are widely used in solar forecasting. Eye2Sky was selected for its documentation, quality flags and second station; to our knowledge, it has not been used before for data-quality assessment. We found no earlier study that injects sensor defects into these last three datasets.

"It was used before" supports the choice of a dataset. It does not show that the data are clean.

## Limits

This is a search of citing papers and the web, not a systematic review. Papers that use the data without citing them properly are missed. OpenAlex refused our requests on 25 December.
