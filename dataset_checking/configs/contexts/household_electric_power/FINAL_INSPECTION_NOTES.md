# Final inspection — 5 December 2026

This review was performed against the two uploaded context ZIPs and the official UCI dataset records. The main sensor descriptions, known unknowns, and distinction between evidence and inference are sound. No timestamp-specific defect labels were found in either `llm_static_context_NO_LABELS.yaml`.

## Corrections made

**UCI Household**
1. Corrected the attribution of exact start/end timestamps: those precise times were observed in the uploaded source archive; the UCI webpage specifies only the period in months. Added the supplied archive SHA-256 to the full-context evidence registry.
2. Replaced the executable-looking `P <= V * I + tolerance` formula, which had no units for `tolerance` and is not a mathematically exact constraint for independently minute-averaged values, with a clearly non-executable engineering review note. No unsourced physical limit has been introduced.
3. Clarified that the uploaded text encodes missing data as `?` in six fields and an empty ninth field, while UCI's short webpage description generically describes blank fields. This reflects the actual uploaded file, not a conjecture.

**UCI Air Quality**
1. Added the officially documented `-200` missing-value sentinel to the **label-free** static metadata as a file-encoding property. Convert this sentinel to a standard missing representation during parsing; do **not** treat it as an extreme physical measurement. This is a published data-format fact, not a defect-location label.
2. Explicitly noted that the full official Air Quality file and any Aya-specific variant were unavailable for this review. No additional empirical cleanliness findings were fabricated.

## Deliberate non-changes
- Retained the UCI-published unit of `Global_reactive_power` as `kW`, with a clear warning that electrical engineering convention is `kVAr`. We do not silently overwrite source metadata.
- Kept unknown timestamp timezones, sensor models, ages, and specific event logs as unknown.
- Did **not** turn statistical outliers, ordinary appliance transitions, or environmental pollution episodes into confirmed data-quality defects.
- Did **not** add screening decisions or suspicious date intervals to the LLM-facing files.

## Recommended usage
- Use the `*_context.yaml` files for screening configuration and evidence review, **not** as unfiltered evaluation prompts.
- Pass only `llm_static_context_NO_LABELS.yaml` as the static context to evaluated LLMs. Keep review logs, exclusion decisions, and injected-defect annotations in separately restricted files.
- For comparisons with rule-based baselines, use the same parser/missing-sentinel convention for every method. Dataset-specific interpretation context can be ablated separately.
- These files **do not confirm real-event labels or certify any time series as defect-free**.

Sources checked: https://archive.ics.uci.edu/dataset/235/individual+household+electric+power+consumption and https://archive.ics.uci.edu/dataset/360/air+quality.
