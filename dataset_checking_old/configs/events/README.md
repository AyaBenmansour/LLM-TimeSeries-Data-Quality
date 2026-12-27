# Documented event registry (INTERNAL — never LLM-facing)

`event_registry.csv` lists **publisher-documented process events** only. They are reserved from
reference eligibility and kept for a separate anomaly-vs-defect evaluation. They are **not**
sensor-corruption labels and are never written into `llm_static_context_NO_LABELS.yaml`
(`python -m fyp_checker validate-contexts` scans for leakage of these dates).

| Dataset | Events | Source (publisher) |
|---|---|---|
| MetroPT-3 | 4 air leaks | Failure-information table in `Data Description_Metro.pdf` inside the official UCI ZIP |
| BATADAL | 7 attacks (Training dataset 2), 7 attacks (Test) | Official attack tables `Attacks_TrainingDataset2.png`, `Attacks_TestDataset.png` |
| Others | none | No timestamp-specific events are documented by the publishers (do not invent). |

Transcription checks performed in `tests/screening/test_event_registry.py`: BATADAL inclusive
durations equal the publisher "Duration [hours]" column (sum 492 h and 407 h) and every
`ATT_FLAG=1` row of dataset04 falls inside a registry interval with per-attack labelled-hour counts
matching the table.

Columns: `end` is the publisher end time; `end_inclusive` is the inclusive bound actually applied
(MetroPT minute-resolution ends are extended to the end of the stated minute — an interpretation,
recorded in `notes`).
