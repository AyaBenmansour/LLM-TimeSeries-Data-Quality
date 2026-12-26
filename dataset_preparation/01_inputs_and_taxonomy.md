# Inputs and taxonomy

## Which document governs

| Document | Role |
|---|---|
| `README_PHASE1_INVESTIGATION.md` | Governs scope: one defect at a time, no leakage, filled values never score |
| `important_documents/Taxonomy_and_Injection_Protocol.pdf` (v1, 18 pages) | **The authoritative taxonomy and injection protocol.** Governs defect names, formulas and severity |
| `important_documents/Phase1_Reference_Selection_Guide.pdf`, `FYP_description.pdf`, `FYP_Dataset_Revised_Approach.pdf` | Background and intent |
| `phase1_datasets/Phase1_Context_Pack/` | Earlier audit. Treated as claims to test |
| `defect_injection/` (code, preset, documentation) | How the protocol is implemented today |

All were read in full. The PDF text lost some mathematical symbols; formulas were cross-checked against the wording and the code. 450 source files were hashed ([input_sha256.txt](test_results/input_sha256.txt)).

**Order of authority** (confirmed by the thesis team on 25 December 2026). The PDF above is the protocol. Where it conflicts with the team's later methodological decisions, above all one defect per window, the later decisions win. No protocol document is missing.

## The taxonomy

`S` is the normal spread of the sensor (interquartile range / 1.349 of a long reference stretch). `K` is the size in units of `S`. `Wref` is the reference window. Codes: **U** visible in the series itself, **U+** needs metadata, **M** needs another channel or a reference.

| Family | Subtypes | Code | Size range | Protocol section |
|---|---|---|---|---|
| Point outlier | spike; glitch | U | K 3 to 7.5; K 3 to 6 on local spread | 4.1, 4.2 |
| Burst | global; contextual | U | K 3 to 6, 3 to 10 points, five shapes, onset faster than the natural 99th percentile | 4.3 |
| Bias | from a point inside the window; from the start | U; M | K 0.25 to 3 | 4.4 |
| Drift | unresolved; then constant; temporary | U or M | K 0.25 to 3, linear or quadratic | 4.5 |
| Scaling | from a point inside; from the start | U; M | gain 1.25 to 3, or 0.75 to 0.25 | 4.6 |
| Noise | added random noise | U | total spread ratio 1.5 to 3 | 4.7 |
| Flat line | stuck; hard-over; saturation (hard, soft) | U; U+; U+ | length 5 to 50 % of Wref; caps at the 95th to 70th percentile | 4.8, 4.9, 4.10 |
| Missing | MCAR, MAR, MNAR; isolated, block, periodic, terminal, whole channel; optional recurring and multi-channel | U, U+ or M | 2 to 30 % missing | 4.11 |
| Timestamp | shift; jitter; progressive (clock drift, rate change); optional duplicates and daylight-saving errors | U+ or M | shift 1.5 to 10.5 steps; jitter 0.05 to 0.45 step; drift 0.01 to 1 % | 4.12 |

The machine-readable list has 30 entries: [taxonomy.yaml](defect_suitability/taxonomy.yaml). "Isolated" missing values are covered by the MCAR entry, and clock drift and rate change share one entry with a note to report them apart. Each entry carries its protocol section.

Out of scope by the protocol: genuine anomalies, delivery delay, out-of-order storage, hysteresis, crosstalk.

## Conflicts

| Conflict | Handling |
|---|---|
| Protocol §3.5 puts two or three defects in 40 % of windows; the README allows one | **Settled:** one defect per window. Mixed windows are out of scope |
| Noise duration: 0.1 to 0.5 Wref in the PDF, 0.2 to 0.5 in the code | Recorded choice in the code: with a 100-sample window, 0.1 is below the 20-point minimum. The PDF range fits again from 200 samples |
| The PDF defines MAR and MNAR; the code has no generator | Marked conditional everywhere |
| "Hard-over" is called `outlier_flatline` in the code and is checked against statistics, not hardware limits | Recorded later correction in the code. The matrix keeps the PDF name and describes the level as "outside the observed interval" |
| The PDF sets a 95th-percentile floor for shifts on irregular series; the code allows smaller ones | Recorded later choice in the code. It affects only Intel Lab, the one irregular dataset, where the matrix already asks for shifts of at least 150 s |
| Up to three spikes per window in one table, one in the preset | One defect episode per window |

## Corrections the taxonomy document needs

We confirmed the first two in the project copy of the paper. The rest come from the literature note.

1. **Stuck is cited to Sharma's CONSTANT fault.** That paper describes a value "either very high or very low", which is our hard-over. Ni et al. (2009) is the right source for stuck.
2. **Noise "up to 3, the high level of Sharma".** Sharma writes "0.5x, 1.5x, and 3x *increase*". As increases, the high level is a ratio of 4.
3. **Duplicates and daylight saving are cited to Gschwandtner, Section 4.1.** The researcher's reading is that the paper has no such section; the table is in Section 3.2.
4. The claim that no paper gives a hard-over formula is too strong. Three do. Only the plausibility check is new.
5. The figure "20 to 50 ppm" for cheap clocks has no citation.

None of these changes a formula. The other items are in [note 05, section 6](research_notes/05_injection_precedents.md).
