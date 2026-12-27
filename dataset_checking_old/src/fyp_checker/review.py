"""Contextual review queue for human-assisted verification (Phase 4 input).

Every item asks a concrete question and leaves the decision blank. Allowed reviewer decisions:
``verified_defect``, ``legitimate_process_event``, ``real_process_anomaly``, ``uncertain``,
``qualified_reference``. The queue is INTERNAL: it must never be passed to the evaluated LLM.
"""
from __future__ import annotations

import pandas as pd

QUEUE_COLUMNS = ["item_id", "dataset", "job", "priority", "category", "current_reference_action", "rule",
                 "group_id", "channels", "start_time", "end_time", "n_observations", "n_flags",
                 "evidence_level", "observation", "question_for_reviewer", "evidence_that_would_resolve",
                 "reviewer_decision", "reviewer", "decision_date", "decision_evidence"]
DECISIONS = "verified_defect | legitimate_process_event | real_process_anomaly | uncertain | qualified_reference"

QUESTIONS = {
    "documented_process_event": ("Publisher-documented process event reserved from reference eligibility. "
                                 "Confirm the interval boundaries and keep it for separate anomaly-vs-defect "
                                 "evaluation (never as sensor-corruption ground truth).",
                                 "Publisher table / report; timezone convention."),
    "suspected_measurement_defect": ("Strong but unverified artifact candidate held provisionally. Is this a "
                                     "recording/processing artifact, or legitimate behaviour?",
                                     "Logger/maintenance records, upstream raw data, operating state."),
    "uncertain_requires_review": ("Context-dependent finding. Could this be a legitimate operating state or "
                                  "process event rather than a measurement defect?",
                                  "Operating-state/event logs, sensor specification, domain expert judgement."),
    "statistical_candidate": ("Statistical review candidates (kept eligible). Sample-check the top-scoring "
                              "cases: real process behaviour or measurement problem?",
                              "Plots in context of related channels; operating mode; event logs."),
}

PRIORITY = {"suspected_measurement_defect": 1, "documented_process_event": 2, "uncertain_requires_review": 2,
            "statistical_candidate": 3}


def _collapse_simultaneous_flags(part: pd.DataFrame, enabled_rules: set[str]) -> pd.DataFrame:
    """Group same-time multichannel flags for review, without changing the flag ledger.

    The original per-channel flags remain intact in candidate_flags.csv. Merged
    review rows count the *time interval* once, and ``n_flags`` preserves the
    number of underlying channel findings.
    """
    part = part.copy()
    part["_n_flags"] = 1
    if part.empty or not enabled_rules:
        return part
    take = part["rule"].isin(enabled_rules)
    if not take.any():
        return part
    grouped = []
    consumed = set()
    keys = ["rule", "category", "group_id", "start_row_id", "end_row_id", "start_time", "end_time"]
    for _, members in part.loc[take].groupby(keys, dropna=False, sort=False):
        if len(members) < 2:
            continue
        merged = members.iloc[0].copy()
        names = sorted(set(members["channel"].astype(str)))
        merged["channel"] = f"<{len(names)} simultaneous channels>"
        merged["channels"] = ";".join(names)
        merged["n_observations"] = int(members["n_observations"].max())
        merged["_n_flags"] = len(members)
        merged["details"] = (f"{len(members)} channel flags share this exact interval; "
                             f"channels: {', '.join(names)}. Each original flag remains in candidate_flags.csv.")
        grouped.append(merged)
        consumed.update(members.index)
    if not grouped:
        return part
    remainder = part.loc[~part.index.isin(consumed)]
    return pd.concat([remainder, pd.DataFrame(grouped)], ignore_index=True)


def build_review_queue(ds, loaded, flags: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    rcfg = cfg.get("review_queue", {})
    max_items_per_rule = int(rcfg.get("max_individual_items_per_rule", 40))
    items = []
    if flags.empty:
        return pd.DataFrame(columns=QUEUE_COLUMNS)
    rq = flags[flags["category"].isin(["suspected_measurement_defect", "uncertain_requires_review",
                                       "documented_process_event"])].copy()
    # Only independently approved explanations may be routed to a compact spot-check
    # queue. Flags and eligibility remain unchanged, and the rule is always auditable.
    explained = pd.DataFrame()
    if "operating_state_rule_id" in rq:
        yes = rq["operating_state_rule_id"].fillna("").astype(str).ne("")
        explained, rq = rq.loc[yes], rq.loc[~yes]
    if not explained.empty:
        for (rule_id, rule_name), part in explained.groupby(["operating_state_rule_id", "rule"]):
            items.append({"dataset": ds.key, "job": loaded.job, "priority": 4,
                          "category": "uncertain_requires_review", "current_reference_action": "review",
                          "rule": rule_name, "group_id": "<multiple>",
                          "channels": "; ".join(sorted(set(part["channel"].astype(str)))[:20]),
                          "start_time": part["start_time"].min(), "end_time": part["end_time"].max(),
                          "n_observations": int(part["n_observations"].sum()), "n_flags": len(part),
                          "evidence_level": "documented_evidence",
                          "observation": f"{len(part)} candidate flags explained by approved operating-state rule {rule_id}; "
                                         "the original flags remain and no hold was released.",
                          "question_for_reviewer": "Spot-check this approved normal-state rule; revoke if counterexamples appear.",
                          "evidence_that_would_resolve": "; ".join(sorted(set(
                              part["operating_state_rule_evidence"].dropna().astype(str)))[:5])})
    simultaneous = set(rcfg.get("group_simultaneous_review_rules", []))
    if simultaneous:
        rq = _collapse_simultaneous_flags(rq, simultaneous)
    else:
        rq["_n_flags"] = 1
    for (rule, cat), part in rq.groupby(["rule", "category"], sort=True):
        q, ev = QUESTIONS[cat]
        q = rcfg.get("questions", {}).get(rule, q)
        part = part.sort_values("n_observations", ascending=False)
        if len(part) <= max_items_per_rule:
            for _, f in part.iterrows():
                items.append({"dataset": ds.key, "job": loaded.job, "priority": PRIORITY[cat], "category": cat,
                              "current_reference_action": f["reference_action"], "rule": rule,
                              "group_id": f["group_id"], "channels": f["channels"], "start_time": f["start_time"],
                              "end_time": f["end_time"], "n_observations": int(f["n_observations"]), "n_flags": int(f["_n_flags"]),
                              "evidence_level": f["evidence_level"], "observation": f["details"],
                              "question_for_reviewer": q, "evidence_that_would_resolve": ev})
        else:
            top = part.head(5)
            ex = "; ".join(f"{r.group_id}|{r.channel}|{r.start_time}..{r.end_time} ({r.n_observations})"
                           for r in top.itertuples())
            items.append({"dataset": ds.key, "job": loaded.job, "priority": PRIORITY[cat], "category": cat,
                          "current_reference_action": part["reference_action"].iloc[0], "rule": rule,
                          "group_id": "<multiple>", "channels": "; ".join(sorted(part["channel"].astype(str).unique())[:20]),
                          "start_time": part["start_time"].min(), "end_time": part["end_time"].max(),
                          "n_observations": int(part["n_observations"].sum()), "n_flags": int(part["_n_flags"].sum()),
                          "evidence_level": part["evidence_level"].iloc[0],
                          "observation": f"{len(part)} flags aggregated; largest: {ex}",
                          "question_for_reviewer": q + " (aggregated: review a sample, decide per rule/channel)",
                          "evidence_that_would_resolve": ev})
    stat = flags[flags["category"] == "statistical_candidate"]
    for (rule, ch), part in stat.groupby(["rule", "channel"], sort=True):
        q, ev = QUESTIONS["statistical_candidate"]
        top = part.sort_values("max_score", ascending=False).head(5)
        ex = "; ".join(f"{r.group_id}|{r.start_time} (score {r.max_score:.1f})" if pd.notna(r.max_score)
                       else f"{r.group_id}|{r.start_time}" for r in top.itertuples())
        items.append({"dataset": ds.key, "job": loaded.job, "priority": 3, "category": "statistical_candidate",
                      "current_reference_action": "review", "rule": rule, "group_id": "<multiple>"
                      if part["group_id"].nunique() > 1 else part["group_id"].iloc[0], "channels": ch,
                      "start_time": part["start_time"].min(), "end_time": part["end_time"].max(),
                      "n_observations": int(part["n_observations"].sum()), "n_flags": int(len(part)),
                      "evidence_level": "statistical_suspicion",
                      "observation": f"{len(part)} candidate intervals; top by score: {ex}",
                      "question_for_reviewer": q, "evidence_that_would_resolve": ev})
    gaps = flags[flags["rule"] == "recording_gap"]
    if len(gaps):
        items.append({"dataset": ds.key, "job": loaded.job, "priority": 2, "category": "structural_issue",
                      "current_reference_action": "boundary", "rule": "recording_gap", "group_id": "<multiple>",
                      "channels": "__timestamp__", "start_time": gaps["start_time"].min(),
                      "end_time": gaps["end_time"].max(), "n_observations": int(gaps["n_observations"].sum()),
                      "n_flags": int(len(gaps)), "evidence_level": "deterministic_observation",
                      "observation": f"{len(gaps)} recording gaps split segments.",
                      "question_for_reviewer": "Are these gaps acquisition outages (missing data) or planned "
                                               "downtime? Either way segments are split; only the label differs.",
                      "evidence_that_would_resolve": "Operational schedule / logger documentation."})
    for extra in rcfg.get("dataset_questions", []):
        items.append({"dataset": ds.key, "job": loaded.job, "priority": extra.get("priority", 2),
                      "category": "uncertain_requires_review", "current_reference_action": extra.get("action", "none"),
                      "rule": extra.get("id", "context_question"), "group_id": "*", "channels": extra.get("channels", "*"),
                      "start_time": "", "end_time": "", "n_observations": 0, "n_flags": 0,
                      "evidence_level": extra.get("evidence_level", "unverified_interpretation"),
                      "observation": extra.get("observation", ""), "question_for_reviewer": extra["question"],
                      "evidence_that_would_resolve": extra.get("evidence", "")})
    q = pd.DataFrame(items)
    q = q.sort_values(["priority", "category", "rule", "n_observations"], ascending=[True, True, True, False])
    q.insert(0, "item_id", [f"RQ-{ds.key}-{loaded.job}-{i:04d}" for i in range(len(q))])
    for c in ("reviewer_decision", "reviewer", "decision_date", "decision_evidence"):
        q[c] = ""
    q["reviewer_decision"] = ""
    return q[QUEUE_COLUMNS]
