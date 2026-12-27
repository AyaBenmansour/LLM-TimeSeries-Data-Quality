# Review decisions

decisions_wissam.csv: one decision per review item of Wissam's 5 datasets
(ETTh1, MetroPT-3, UCI Household, Penmanshiel WT08, BDG2).

Decisions: confirmed_measurement_defect (taken out, labelled as a real defect),
structurally_invalid (taken out), plausible_normal_operation (kept),
documented_process_event (kept apart: real event from the publisher's documents),
observed_process_event (kept apart: real event seen in the data, no publisher document),
boundary (a break that is not data loss, e.g. a non-existent DST hour: not a defect in B, cut in A).
Optional column defect_type: type of a real defect when the rule's type is wrong. The latest line per item counts.

Review_decisions_simple.pdf: simple report with a picture of each kind of problem.
To look at the signals themselves: double-click `FYP_tools.bat` (option 2).

To create or check your own decisions file (decisions_<name>.csv): double-click
`FYP_tools.bat` (option 4). Full steps: ../README.md (Step 4).

approvals/<dataset>.json: step-3 approval of a dataset (`FYP_tools.bat`, option 6).

LLM_DECISION_GUIDE.md: instructions to give an AI assistant (Claude, ChatGPT...) so it can help fill a
decisions file and answer in the right format. The person still checks every answer and signs it.
