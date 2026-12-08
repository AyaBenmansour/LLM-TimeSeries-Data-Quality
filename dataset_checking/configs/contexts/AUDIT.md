# Audit of `full_context.zip` — 5 December 2026

## Executive verdict
All nine expected context packages are present and readable. All 18 YAML files in the nested packages parse successfully, and every inner ZIP passes a CRC integrity check. The content is useful research context, but it is **not yet a uniform executable schema for the planned unified checker**. It contains dataset-level context, some screening policy and some unverified data-derived observations. Do not send full research YAML/audit files to the evaluated LLM.

## What was inspected
- The nine nested ZIP contents, all full-context YAML and label-free YAML files, and accompanying local markdown audits.
- Structural validity, field conventions, context scope, source references, potential benchmark-label leakage, and consistency of dataset roles and channels.
- No raw time-series measurements are bundled here, so this audit does not rerun screening or independently verify the previously reported numerical results.
- This was a focused package audit, not a complete new independent check of every cited URL and scientific assertion.

## Dataset status
| Dataset | Label-free context | Scope / caveat |
|---|---|---|
| UCI Air Quality | Present | 13 channels; original UCI version only; full original data screening was previously pending |
| BATADAL | Renamed and source IDs made self-contained | 43 measured channels, attack-free and attack-containing splits must be distinct |
| BDG2 | Present | 15 selected meters, **not** verified as the same 15 chosen by collaborator |
| ETTh1 | Present | 7 channels, incomplete timestamp-specific operations metadata |
| Household Electric Power | Present | 7 channels, incomplete timestamp-specific appliance event evidence |
| MetroPT-3 | Present | 15 channels; four published air-leak periods belong in internal event labels, not evaluated static context |
| Penmanshiel WT08 | **Sanitized** | 65 channels; derived, previously forward-filled hourly data; post-hoc April 2018 anomaly removed from evaluated static context |
| Smart Factory IoT | **Sanitized** | Covers five matched XES pairs only; 90 per-pair stream descriptions, **not** 90 independent sensors and **not** the whole original dataset |
| Tennessee Eastman | Renamed, injection policy removed | 52 simulation variables; 500 training + 500 testing fault-free runs, keep run boundaries |

## Specific corrections in this package
1. All nine evaluated-model inputs now use `llm_static_context_NO_LABELS.yaml`. BATADAL and Tennessee Eastman previously used `llm_input_context_NO_LABELS.yaml`.
2. Penmanshiel: removed the detected April 2018 unit/scale-change timestamp and related per-channel anomaly hints from its LLM input, and removed a post-hoc observed gear-ratio statistic. These findings remain in the **internal** original full-context and audit files.
3. BATADAL: included source registry entries referenced by its static file (excluding URLs for attack-table figures that reveal held-out attack intervals), replacing a stale reference to absent `source_registry.json`.
4. Tennessee Eastman: removed the `injection_channel_roles` experimental selection block from the evaluated static context; per-variable sensor-vs-control roles remain in `channels`.
5. Smart Factory: removed `cleaned`/`issues` version roles from the evaluated context and added an explicit five-pair scope warning.
6. Added `context_index.yaml` with paths, package scopes and SHA-256 fingerprints of full and static context files for reproducibility. **This is an index, not a completed common schema.**

## Remaining requirements BEFORE running the unified checker
1. **Create one enforceable schema** (YAML/JSON Schema) for required fields: dataset ID and version, actual file column names, unit, type (continuous/discrete/vector), expected sampling pattern, time-zone interpretation, data provenance, source/evidence references, and sensor applicability. Current files have **nine different structures**.
2. **Keep evidence levels separate**: official per-dataset facts, dataset-derived observations, general external domain context, and unverified hypotheses. Only hard validated constraints can automatically exclude; generic claims must be review-only.
3. **Separate policy from knowledge**: do not use threshold parameters, reviewed defect intervals, proposed injection channels, exclusion masks, or published attack periods as evaluated LLM context.
4. **Freeze train/test splits before fitting any adaptive statistics**. For each dataset/window, do not leak future observations or test-window information into fitted bounds or source-based contextual queries.
5. **Support dataset semantics**: run boundaries for Tennessee Eastman; discrete controller states and challenge attacks for BATADAL/MetroPT; per-channel eligibility for Household/Air Quality; circular angles and known forward filling for Penmanshiel; per-building weather/timezone handling for BDG2; XES streams and vector sensors for Smart Factory.
6. **Confirm source coverage**: Smart Factory context describes five sample activities, not all original subprocesses; BDG2 context describes a particular 15-meter pilot; Air Quality modified version was not supplied.
7. **Human verification remains necessary** to label specific naturally occurring suspicious intervals. Current context does not establish full real-defect ground truth.

## Safety rule for evaluation
The evaluator should be given only the relevant `llm_static_context_NO_LABELS.yaml` fields plus **past/available** process context for the current window. Keep the full research metadata, screening flags, reference-selection policies, real-event timing labels, and injected ground-truth masks outside the model prompt. For experiments that test the contribution of specific metadata, expose only the defined ablation condition.

## What this audit does not claim
- It does not certify any retained data as clean.
- It does not independently confirm every third-party source or real-world sensor claim.
- It does not rerun any of the original screening scripts or reproduce the nine datasets' prior reported counts.
- The normalized package is an organizational/safety patch; it does not yet implement the unified screening checker.
