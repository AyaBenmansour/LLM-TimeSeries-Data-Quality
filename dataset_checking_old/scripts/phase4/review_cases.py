"""Phase 4 contextual verification: one evidence-based disposition per screening review case.

Inputs (read-only): every results/screening/<dataset>/<job>/contextual_review_queue.csv, the underlying
candidate_flags.csv, the source data (re-read through the screening adapters), the event registry, the
publisher documentation archived in results/phase4/sources/, and the targeted Phase 4 evidence files in
results/phase4/evidence/ (produced by the other scripts in this folder).

Output:
  CONTEXTUAL_REVIEW_DECISIONS.csv                      one row per case (aggregated items may be split into
                                                       sub-cases when their flags need different dispositions)
  results/phase4/interval_actions.csv                  flag-level reference actions implied by the decisions
  results/phase4/statistical_flag_evidence.parquet     per-flag window evidence for statistical items
  results/phase4/plots/<dataset>/<case>.png            before/during/after plots

How decisions are made: every disposition below comes from an explicit, rule-specific evidence test written
in this file (numbers are recorded in `evidence_metrics`). Statistical rarity alone never yields a defect
disposition. No LLM output is used as evidence; the decisions are PROPOSED dispositions that still carry an
empty `human_signoff` column. Nothing in results/screening/ is modified.
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from p4lib import (P4, ROOT, SCREEN, JobView, axis_series, jdump, job_flags, load_job, load_queues,  # noqa: E402
                   plot_window, read_csv_safe, to_axis, window_stats)

TODAY = date.today().isoformat()
DECIDER = "phase4/review_cases.py (rule-based, evidence recorded; not human-approved)"
EVID = P4 / "evidence"
PLOTS = P4 / "plots"
MAX_STAT_FLAGS = 40

SRC = {
    "registry": "configs/events/event_registry.csv",
    "sf_readme": "Datasets/smart_factory_iot/data/20130794/README.md",
    "sf_figshare": "results/phase4/sources/figshare_20130794_article.json (api.figshare.com/v2/articles/20130794, v6)",
    "sf_paper": "Malburg, Grueger, Bergmann, arXiv:2209.02702 (HTML v1), Sections 2-4",
    "pen_readme": "Datasets/penmanshiel_wt08/dataset/README.md (Derivation section)",
    "bdg2_wiki": "results/phase4/sources/bdg2_wiki_Meters-data-features.md (BDG2 wiki 'Meters data features')",
    "isd": "results/phase4/sources/noaa_isd-lite-format.txt (NOAA ISD-Lite format documentation, Field 11/12)",
    "bdg2_kaggle": "results/phase4/sources/bdg2_wiki_Meters-data-features.md (Kaggle units table)",
    "tep_rieth": "Rieth et al. 2017, Harvard Dataverse doi:10.7910/DVN/6C3JR1 (fault introduced after 1 h training / 8 h testing)",
    "tep_dv": "Downs & Vogel 1993, Comput. Chem. Eng. 17(3):245-255 (IDV(1)-IDV(20) definitions)",
    "en50160": "EN 50160 (supply voltage: 10-min mean r.m.s. within +/-10 % for 95 % of a week) - general domain knowledge",
}


# ----------------------------------------------------------------------------------------------- recording
class Book:
    def __init__(self):
        self.rows: list[dict] = []
        self.actions: list[dict] = []
        self.stat_evidence: list[dict] = []

    def add(self, item: pd.Series | dict, disposition: str, confidence: str, evidence: str, *,
            metrics: dict | None = None, ds_sources: str = "", domain: str = "", uncertainties: str = "",
            injection: str = "", ref_action: str = "", sub: str | None = None, plot: str | None = None,
            human: bool = False, n_obs: int | None = None, start=None, end=None, channels=None, n_flags=None):
        it = dict(item)
        cid = it["item_id"] + (f"::{sub}" if sub else "")
        self.rows.append({
            "case_id": cid, "item_id": it["item_id"], "dataset": it.get("dataset"), "job": it.get("job"),
            "group_id": it.get("group_id"), "channels": channels if channels is not None else it.get("channels"),
            "start_time": start if start is not None else it.get("start_time"),
            "end_time": end if end is not None else it.get("end_time"),
            "n_observations": n_obs if n_obs is not None else it.get("n_observations"),
            "n_flags": n_flags if n_flags is not None else it.get("n_flags"),
            "original_category": it.get("category"), "original_rule": it.get("rule"),
            "original_reference_action": it.get("current_reference_action"),
            "original_evidence_level": it.get("evidence_level"), "original_question": it.get("question_for_reviewer"),
            "disposition": disposition, "confidence": confidence, "evidence_summary": evidence,
            "evidence_metrics": jdump(metrics or {}), "dataset_specific_sources": ds_sources,
            "general_domain_knowledge": domain, "plot_or_comparison": plot or "", "uncertainties": uncertainties,
            "injection_suitability": injection, "phase4_reference_action": ref_action,
            "requires_human_decision": bool(human), "decided_by": DECIDER, "decision_date": TODAY,
            "human_signoff": "", "source_queue_file": it.get("_queue_file", ""),
        })
        return cid

    def act(self, cid: str, flags: pd.DataFrame, action: str, dataset: str, job: str):
        """Record flag-level reference actions (only those that change or confirm eligibility)."""
        if flags is None or not len(flags):
            return
        for r in flags.itertuples(index=False):
            self.actions.append({"case_id": cid, "dataset": dataset, "job": job, "group_id": r.group_id,
                                 "channel": r.channel, "rule": r.rule, "start_time": r.start_time,
                                 "end_time": r.end_time, "start_row_id": r.start_row_id,
                                 "end_row_id": r.end_row_id, "n_observations": r.n_observations,
                                 "phase4_action": action})


def item_flags(F: pd.DataFrame, it: pd.Series) -> pd.DataFrame:
    if F is None or not len(F):
        return pd.DataFrame()
    m = F["rule"] == it["rule"]
    ch = str(it["channels"])
    if ch not in ("*", "<multiple>", "nan", "__process__") and not ch.startswith("<"):
        if (F["channels"].astype(str) == ch).any() or (F["channel"].astype(str) == ch).any():
            m &= (F["channel"].astype(str) == ch) | (F["channels"].astype(str) == ch)
        else:  # aggregated item: ';'-joined channel list
            m &= F["channel"].astype(str).isin({c.strip() for c in ch.split(";")})
    g = str(it["group_id"])
    if g not in ("*", "<multiple>", "nan"):
        m &= F["group_id"].astype(str) == g
    sub = F[m]
    # a non-aggregated item refers to exactly one flag interval: match it by its own start/end
    if pd.notna(it.get("n_flags")) and int(it["n_flags"]) == 1 and len(sub) > 1:
        same = (sub["start_time"].astype(str) == str(it["start_time"])) & (sub["end_time"].astype(str) == str(it["end_time"]))
        if same.any():
            sub = sub[same]
    return sub


def plot_flag(view, it, fl_row, channels, name, pad_factor=3, min_pad=24):
    if view is None:
        return None
    t0 = to_axis(fl_row["start_time"], view.L.time_kind)
    t1 = to_axis(fl_row["end_time"], view.L.time_kind)
    path = PLOTS / it["dataset"] / f"{name}.png"
    title = f"{name} | {it['rule']} | {fl_row['group_id']} | {fl_row['start_time']}..{fl_row['end_time']}"
    try:
        return plot_window(view, str(fl_row["group_id"]), t0, t1, channels, path, title, pad_factor, min_pad)
    except Exception as e:  # plotting must never block a decision
        return f"plot_failed: {e}"


# ------------------------------------------------------------------------------------ statistical evaluator
LEVEL_RULES = {"global_outlier", "isolated_spike", "local_outlier", "level_shift", "sudden_change"}
VAR_RULES = {"variance_change", "low_variability"}


def eval_statistical(book: Book, it, F, view, events):
    fl = item_flags(F, it)
    if not len(fl):
        book.add(it, "uncertain_requires_human_review", "low",
                 "No underlying candidate flags could be matched to this aggregated item.",
                 ref_action="keep_eligible_provisional", injection="no change")
        return
    fl = fl.sort_values("max_score", ascending=False, na_position="last")
    sample = fl.head(MAX_STAT_FLAGS)
    chans = ([str(it["channels"])] if str(it["channels"]) in view.L.df.columns else
             [c.strip() for c in str(it["channels"]).split(";") if c.strip() in view.L.df.columns]) if view else [] if view else []
    rel = str(it["rule"]).startswith("rel_") or "ratio" in str(it["rule"])
    results = []
    for _, r in sample.iterrows():
        t0, t1 = to_axis(r["start_time"], view.L.time_kind), to_axis(r["end_time"], view.L.time_kind)
        w = view.window(str(r["group_id"]), t0, t1)
        if w is None or not chans:
            continue
        prim = chans[0]
        st = window_stats(view, prim, w)
        rec = {"case_item": it["item_id"], "flag_id": r["flag_id"], "rule": r["rule"], "group_id": r["group_id"],
               "channel": prim, "start_time": r["start_time"], "end_time": r["end_time"],
               "max_score": r.get("max_score"), **{f"p_{k}": v for k, v in st.items()}}
        cand = [c for c in view.L.channels if view.L.kinds.get(c) == "continuous"]
        parts = view.partners(str(r["group_id"]), prim, cand)
        best = None
        for c, rho in parts:
            ps = window_stats(view, c, w)
            if r["rule"] in VAR_RULES:
                a, b = st.get("log_std_ratio"), ps.get("log_std_ratio")
                ok = a is not None and b is not None and np.sign(a) == np.sign(b) and abs(b) >= 0.3 * abs(a)
            else:
                a, b = st.get("robust_z_during"), ps.get("robust_z_during")
                if r["rule"] == "isolated_spike":
                    a, b = st.get("max_abs_robust_z_during"), ps.get("max_abs_robust_z_during")
                    ok = a is not None and b is not None and b >= max(1.0, 0.3 * a)
                else:
                    ok = (a is not None and b is not None and abs(b) >= max(1.0, 0.3 * abs(a))
                          and np.sign(a) * np.sign(rho) == np.sign(b))
            if best is None or ok:
                best = (c, rho, ok)
            if ok:
                break
        rec["n_partners"] = len(parts)
        rec["partner"] = best[0] if best else None
        rec["partner_rho"] = best[1] if best else None
        rec["corroborated"] = bool(best[2]) if best else None
        rec["in_documented_event"] = _in_event(events, r, view.L.time_kind)
        results.append(rec)
    book.stat_evidence += results
    ev = pd.DataFrame(results)
    n = len(ev)
    with_p = ev[ev["n_partners"] > 0] if n else ev
    share_corr = float(with_p["corroborated"].mean()) if len(with_p) else np.nan
    share_event = float(ev["in_documented_event"].mean()) if n else 0.0
    metrics = {"n_flags_total": int(len(fl)), "n_flags_evaluated": n, "n_with_correlated_partner": int(len(with_p)),
               "share_corroborated_by_partner": None if np.isnan(share_corr) else round(share_corr, 3),
               "share_inside_documented_event": round(share_event, 3),
               "median_abs_robust_z": _med(ev, "p_robust_z_during"),
               "median_abs_log_std_ratio": _med(ev, "p_log_std_ratio")}
    top_partner = ev.iloc[0]["partner"] if n and isinstance(ev.iloc[0]["partner"], str) else None
    plot = plot_flag(view, it, fl.iloc[0], chans + ([top_partner] if top_partner else []),
                     it["item_id"]) if len(chans) else None
    if share_event >= 0.5:
        disp, conf = "documented_process_event", "high"
        txt = (f"{share_event:.0%} of evaluated candidates fall inside documented events (registry); the statistical "
               f"deviation is attributed to the documented event, not to sensor corruption.")
        ref = "reserve_event"
    elif rel:
        disp, conf = "uncertain_requires_human_review", "low"
        txt = ("Cross-sensor relation residual; the relation itself is heuristic (no documented transfer function). "
               "Window evidence recorded per flag; no independent corroboration either way.")
        ref = "keep_eligible_provisional"
    elif not np.isnan(share_corr) and share_corr >= 0.5:
        disp, conf = "plausible_normal_operation", "medium"
        txt = (f"In {share_corr:.0%} of {len(with_p)} evaluated candidates at least one strongly correlated channel "
               f"(|Spearman| >= 0.6) moves coherently in the same window, consistent with genuine process change "
               f"rather than a single-sensor artefact. Statistical rarity alone is not treated as a defect.")
        ref = "keep_eligible_provisional"
    else:
        disp, conf = "uncertain_requires_human_review", "low"
        basis = ("no strongly correlated channel exists for corroboration" if not len(with_p) else
                 f"only {share_corr:.0%} of candidates are mirrored by a correlated channel")
        txt = (f"Statistical-only candidate: {basis}. Not enough evidence for a defect (rarity alone) nor for "
               f"normal operation. Kept eligible as provisional; covered by the single statistical-candidate "
               f"policy decision in HUMAN_APPROVAL_REQUIRED.md (H-STAT).")
        ref = "keep_eligible_provisional"
    book.add(it, disp, conf, txt, metrics=metrics, plot=plot, ref_action=ref,
             ds_sources="candidate_flags.csv windows; results/phase4/statistical_flag_evidence.parquet",
             domain="Co-movement of physically coupled channels indicates real process change (general).",
             uncertainties="Correlation-based corroboration is indirect; operating logs unavailable.",
             injection="eligible base (provisional); not usable as defect ground truth")


def _med(ev, col):
    if col not in ev or not len(ev):
        return None
    v = pd.to_numeric(ev[col], errors="coerce").abs().dropna()
    return round(float(v.median()), 3) if len(v) else None


def _in_event(events: pd.DataFrame, r, time_kind) -> bool:
    if events is None or not len(events):
        return False
    t0, t1 = to_axis(r["start_time"], time_kind), to_axis(r["end_time"], time_kind)
    for e in events.itertuples(index=False):
        if e.group_id not in ("*", r["group_id"]):
            continue
        a, b = to_axis(e.start, time_kind), to_axis(e.end_inclusive, time_kind)
        if t0 <= b and t1 >= a:
            return True
    return False


# ---------------------------------------------------------------------------------- dataset question table
QUESTIONS = {
    "aq_license": ("plausible_normal_operation", "high",
                   "Licence question, not a data case. The local UCI record (context YAML) states CC BY 4.0; modified data may be redistributed with attribution.",
                   "configs/contexts/air_quality/air_quality_context.yaml", False),
    "aq_nmhc_coverage": ("structurally_invalid", "high",
                         "NMHC(GT) is missing (-200 marker) for {nmhc_missing:.1%} of hours; observations exist mainly in the first weeks. The channel cannot support multivariate reference windows. Remains excluded from multivariate sets (no change).",
                         "Air Quality CSV (-200 missing marker documented by UCI)", False),
    "aq_timezone_and_averaging_semantics": ("uncertain_requires_human_review", "medium",
                                            "Phase 4 check: the 9,357 timestamps form an unbroken hourly grid 2004-03-10 18:00 .. 2005-04-04 14:00 with no duplicate and no missing hour, i.e. no DST spring-forward gap and no fall-back repeat. That indicates a non-DST clock (e.g. standard time or UTC) but the documentation does not say which, nor whether stamps mark interval start or end. Low impact for injection (relative timing preserved).",
                                            "results/phase4/evidence/air_quality_row_count.json", False),
    "batadal_inp_demands": ("plausible_normal_operation", "high",
                            "Official BATADAL FAQ (context source B2): the CTOWN.INP demand patterns differ from those used for the data, so INP control thresholds are context only. No data defect.",
                            "configs/contexts/batadal/batadal_context.yaml (B2 FAQ)", False),
    "batadal_simulation_scope": ("plausible_normal_operation", "high",
                                 "Study-design item: BATADAL is EPANET-simulated. dataset03 (train1) is the publisher's attack-free set; report BATADAL separately from field data. No data defect.",
                                 "configs/contexts/batadal/batadal_context.yaml (B1)", True),
    "bdg2_meter_selection": ("uncertain_requires_human_review", "high",
                             "The pilot 15 meters are a provisional deterministic selection. Phase 4 proposes a stratified fleet subset (results/phase4/bdg2_recommended_injection_subset.csv); the collaborator list is still absent.",
                             "results/screening/bdg2_full/injection_suitability.csv", True),
    "bdg2_timezone_dst": ("plausible_normal_operation", "medium",
                          "Phase 4 check: pilot missing hours fall exactly on 2016-03-13 02:00 and 2017-03-12 02:00 (US DST spring-forward) and around 2016-11-06 / 2017-11-05 01:00 (fall-back). That is the signature of local clock time with DST, consistent with the BDG2 wiki statement 'local timezone'. Those empty hours are non-existent/duplicated local hours, not sensor defects. (Weather wiki says 'DST is ignored' for weather; meter/weather alignment across DST is therefore approximate by up to 1 h.)",
                          "results/screening/bdg2/raw_electricity_pilot15/candidate_flags.csv; BDG2 wiki Weather-features", False),
    "etth1_31st_day_origin": ("probable_measurement_defect", "high",
                              "All 14 calendar 31st days in the record (14/14) are bitwise frozen on all 7 channels, and these are the only 14 days with zero OT range (5th percentile of daily OT range = 1.9 degC). A calendar-locked pattern points to preprocessing/padding, not plant behaviour. The authors have not documented it, so 'probable', not 'confirmed'.",
                              "ETTh1.csv; see cases for all7_exact_freeze", True),
    "etth1_units_and_sign_conventions": ("uncertain_requires_human_review", "medium",
                                         "Load units and the sign convention are undocumented (negative values observed). No value-range rule is used; scaling-defect injection must stay relative.",
                                         "ETDataset README (context)", True),
    "household_reactive_power_unit": ("plausible_normal_operation", "high",
                                      "Documentation item: UCI labels Global_reactive_power in kW; the physical unit is kvar by convention. Keep the published label in the LLM context (it is what the data states); no value defect.",
                                      "UCI record (context YAML)", False),
    "household_timezone_dst": ("plausible_normal_operation", "medium",
                               "The 1-min clock is strictly continuous (screening time-axis audit), i.e. no DST jumps: the logger used a non-DST clock. Naive timestamps are internally consistent.",
                               "results/screening/household_electric_power/full/time_axis_audit.csv", False),
    "metropt_cadence_documentation": ("uncertain_requires_human_review", "medium",
                                      "Publisher PDF states 1 Hz / 15,169,480 points; the file has 1,516,948 rows at ~10 s (factor 10 on both). Observed cadence is used; the 12 s cadence inside all analogue-freeze intervals is an additional acquisition-mode signature.",
                                      "Data Description_Metro.pdf; MetroPT3 csv", False),
    "metropt_timezone": ("uncertain_requires_human_review", "low",
                         "Timezone of data and failure report is unspecified; leak windows are applied on the file clock with minute-inclusive ends. Misalignment of up to 1-2 h cannot be excluded.",
                         "Data Description_Metro.pdf", False),
    "penmanshiel_power_factor_semantics": ("uncertain_requires_human_review", "medium",
                                           "Signed power-factor min/max ordering is not interpretable without the upstream channel mapping; constants at exactly 1.0 / -0.99 are saturation values. Recommendation: exclude power factor channels from injection targets.",
                                           "penmanshiel_hourly_wt08.parquet", True),
    "penmanshiel_upstream_10min": ("uncertain_requires_human_review", "high",
                                   "Upstream 10-min WT08 SCADA (Zenodo 16807304) was not downloaded in Phase 4 (multi-GB). The publisher README nonetheless documents forward-fill of short gaps and hourly aggregation of six 10-min rows, which resolves the full-row repeats without upstream data. Scale transitions remain unverified upstream.",
                                   SRC["pen_readme"], False),
    "sf_prefix_points": ("documented_process_event", "medium",
                         "The publisher paper describes delayed/missing events in the native log and states that the corrected log restored missing events and generated missing data. Points present only in the cleaned version at task start are consistent with that correction; issues-version omissions are publisher-described quality issues, not sensor corruption.",
                         SRC["sf_paper"], False),
    "sf_units_and_ranges": ("uncertain_requires_human_review", "medium",
                            "FTOnto ontology (value ranges) not retrieved; no ranges are invented, value-range checks stay disabled.",
                            "Datasets/smart_factory_iot/data/20130794/README.md (ontology pointer)", False),
}


def eval_question(book, it, extra):
    q = QUESTIONS.get(it["rule"])
    if q is None:
        book.add(it, "uncertain_requires_human_review", "low", "Dataset-level question without a Phase 4 resolution.",
                 human=True, ref_action="none")
        return
    disp, conf, txt, src, human = q
    book.add(it, disp, conf, txt.format(**extra), ds_sources=src, human=human, ref_action="none",
             injection="dataset-level; see text")


# ------------------------------------------------------------------------------------- event evaluator
def eval_event(book, it, F, events, onset_rates):
    ev_id = str(it["rule"]).split(":", 1)[1]
    e = events[events["event_id"] == ev_id]
    fl = F[F["rule"] == it["rule"]] if F is not None and len(F) else pd.DataFrame()
    metrics = {"event_id": ev_id, "n_flag_rows": int(len(fl)), "observations_reserved": int(it["n_observations"])}
    txt = ""
    if len(e):
        r = e.iloc[0]
        metrics.update({"registry_start": r["start"], "registry_end_inclusive": r["end_inclusive"],
                        "event_type": r["event_type"], "source": r["source"]})
        txt = (f"Registry interval {r['start']} .. {r['end_inclusive']} ({r['event_type']}); source: {r['source']} "
               f"[{r['source_locator']}]. ")
    if it["dataset"] == "tennessee_eastman_process":
        job = it["job"]
        rt = onset_rates[(onset_rates["job"] == job) & (onset_rates["category"] == "statistical_candidate")]
        if len(rt):
            x = rt.iloc[0]
            metrics.update({"pre_onset_stat_rate_per_1000": x["pre_rate_per_1000"],
                            "post_onset_stat_rate_per_1000": x["post_rate_per_1000"]})
            txt += (f"Statistical candidate rate before onset {x['pre_rate_per_1000']:.3f} and after onset "
                    f"{x['post_rate_per_1000']:.3f} per 1,000 channel-samples (fault-free baseline 0.035-0.038). ")
        txt += ("Faulty runs are simulated process faults (labels: faultNumber), never sensor corruption and never "
                "reference data. Onset convention: training sample 20 (1 h), testing sample 160 (8 h) with a "
                "1-sample margin (registry starts 3420 s / 28620 s).")
        conf = "high"
    elif it["dataset"] == "batadal":
        txt += "Cyber-physical attack = process/telemetry manipulation; kept as a security event, not sensor corruption."
        conf = "high"
    else:
        txt += "Publisher failure report (air leak); process event reserved from reference eligibility."
        conf = "medium" if "timezone" in str(e.get("notes", "")).lower() else "high"
    book.add(it, "documented_process_event", conf, txt, metrics=metrics,
             ds_sources=f"{SRC['registry']}; " + (SRC["tep_rieth"] if it["dataset"] == "tennessee_eastman_process" else ""),
             uncertainties=("Timezone/boundary convention not documented by publisher (+/- minutes to 1 h)."
                            if it["dataset"] != "tennessee_eastman_process" else
                            "Exact onset sample convention (sample 20 vs 21) not stated by publisher; +/-1 sample reserved."),
             injection="reserved_for_separate_event_evaluation (never clean base, never sensor-defect ground truth)",
             ref_action="reserve_event")
    book.act(book.rows[-1]["case_id"], fl, "reserve_event", it["dataset"], it["job"])


# ------------------------------------------------------------------------------- deterministic evaluators
def _rows(view, fl_row):
    t0, t1 = to_axis(fl_row["start_time"], view.L.time_kind), to_axis(fl_row["end_time"], view.L.time_kind)
    pos, inside = view.positions(str(fl_row["group_id"]), t0, t1)
    return pos[inside]


def _overlaps(a0, a1, b0, b1):
    return a0 <= b1 and a1 >= b0


def eval_etth1(book, it, F, view):
    df, ax = view.L.df, view.ax
    ch = view.L.channels
    ts = pd.to_datetime(pd.Series(ax))
    day = ts.dt.normalize()
    ot_rng = df.groupby(day.values)["OT"].agg(lambda s: s.max() - s.min())
    freeze = F[F["rule"] == "all7_exact_freeze"]
    lower = F[F["rule"] == "lower_load_pair_constant"]
    zero6 = F[F["rule"] == "six_loads_simultaneously_zero"]
    rule = it["rule"]
    fl = item_flags(F, it)
    if rule == "all7_exact_freeze":
        r = fl.iloc[0]
        rows = _rows(view, r)
        d = pd.Timestamp(r["start_time"])
        m = {"day_of_month": d.day, "n_unique_per_channel": {c: int(df[c].iloc[rows].nunique()) for c in ch},
             "OT_range_during": float(df["OT"].iloc[rows].max() - df["OT"].iloc[rows].min()),
             "OT_daily_range_p05_all_days": round(float(ot_rng.quantile(0.05)), 3),
             "n_days_with_zero_OT_range_in_record": int((ot_rng == 0).sum()),
             "n_31st_days_in_record": int((pd.Series(day.unique()).dt.day == 31).sum()),
             "n_31st_days_frozen": int(len(freeze))}
        plot = plot_flag(view, it, r, ch, it["item_id"], pad_factor=2, min_pad=48)
        cid = book.add(it, "probable_measurement_defect", "high",
                       f"24 h of bitwise-identical values on all 7 channels on day {d.date()}. Every calendar 31st day "
                       f"in the record ({m['n_31st_days_frozen']}/{m['n_31st_days_in_record']}) is frozen the same way, "
                       f"and these are the only {m['n_days_with_zero_OT_range_in_record']} days with zero oil-temperature "
                       f"range (5th percentile of daily OT range: {m['OT_daily_range_p05_all_days']} degC). A transformer "
                       f"oil temperature cannot stay bitwise constant for 24 h under a varying load; the calendar lock "
                       f"points to a preprocessing/padding artefact. Not 'confirmed' because the authors do not document it.",
                       metrics=m, plot=plot, ds_sources="ETTh1.csv (all days); ETDataset README via context",
                       domain="Transformer oil temperature follows load and ambient with a daily cycle (general).",
                       uncertainties="Cause undocumented (padding vs copy of another day).",
                       injection="exclude from clean base; usable only as an example of a real stale-value artefact",
                       ref_action="exclude")
        book.act(cid, fl, "exclude", it["dataset"], it["job"])
    elif rule == "lower_load_pair_constant":
        r = fl.iloc[0]
        w = view.window("all", pd.Timestamp(r["start_time"]), pd.Timestamp(r["end_time"]))
        st = {c: window_stats(view, c, w) for c in ch}
        m = {c: {k: st[c][k] for k in ("median_pre", "median_during", "median_post", "n_unique_during")} for c in ch}
        plot = plot_flag(view, it, r, ch, it["item_id"])
        cid = book.add(it, "probable_measurement_defect", "high",
                       f"LUFL frozen at {st['LUFL']['median_during']} (about 2x its surrounding median "
                       f"{st['LUFL']['median_pre']}) and LULL frozen at {st['LULL']['median_during']} for "
                       f"{int(r['n_observations'])} h, while HUFL/HULL/MUFL/MULL ({st['HUFL']['n_unique_during']}, "
                       f"{st['HULL']['n_unique_during']}, {st['MUFL']['n_unique_during']}, {st['MULL']['n_unique_during']} "
                       f"distinct values) and OT ({st['OT']['n_unique_during']}) keep varying. Both lower-load channels "
                       f"return to their prior level afterwards. Pattern = stale acquisition of one feeder pair.",
                       metrics=m, plot=plot, ds_sources="ETTh1.csv", uncertainties="No logger records.",
                       injection="exclude LUFL/LULL in this interval; other channels unaffected", ref_action="exclude")
        book.act(cid, fl, "exclude", it["dataset"], it["job"])
    elif rule == "six_loads_simultaneously_zero":
        r = fl.iloc[0]
        rows = _rows(view, r)
        ot = df["OT"].iloc[rows].to_numpy()
        pre_ot = df["OT"].iloc[rows[0] - 6:rows[0]].to_numpy()
        m = {"OT_start": float(ot[0]), "OT_min": float(ot.min()), "OT_max": float(ot.max()), "OT_end": float(ot[-1]),
             "OT_before_6h_mean": float(pre_ot.mean()), "OT_n_unique": int(len(np.unique(ot)))}
        plot = plot_flag(view, it, r, ch, it["item_id"], pad_factor=1, min_pad=48)
        cid = book.add(it, "plausible_normal_operation", "medium",
                       f"All six load channels are exactly 0 for {int(r['n_observations'])} h (2016-12-05 09:00 .. "
                       f"2016-12-07 18:00) while OT stays live ({m['OT_n_unique']} distinct values): it decays from "
                       f"{m['OT_before_6h_mean']:.1f} to {m['OT_min']:.1f} degC with a day/night cycle and re-heats after "
                       f"load returns. A de-energised transformer cooling to winter ambient is the physically coherent "
                       f"explanation (outage/maintenance), not missing-value coding. Undocumented, so not a "
                       f"'documented_process_event'.",
                       metrics=m, plot=plot, ds_sources="ETTh1.csv", uncertainties="No outage log; a few OT values are exactly 0.000.",
                       domain="Oil temperature of an unloaded transformer relaxes toward ambient (general).",
                       injection="load channels: unusual operating state - not a clean base until approved (H-ETT-2); OT eligible",
                       ref_action="requires_human_approval", human=True)
        book.act(cid, fl, "requires_human_approval", it["dataset"], it["job"])
    elif rule == "long_exact_constant":
        cats = {"in_31st_day_freeze": [], "in_lower_pair_interval": [], "in_six_zero_outage": [], "other": []}
        for i, r in fl.iterrows():
            a0, a1 = pd.Timestamp(r["start_time"]), pd.Timestamp(r["end_time"])
            if any(_overlaps(a0, a1, pd.Timestamp(q.start_time), pd.Timestamp(q.end_time)) for q in freeze.itertuples()):
                cats["in_31st_day_freeze"].append(i)
            elif any(_overlaps(a0, a1, pd.Timestamp(q.start_time), pd.Timestamp(q.end_time)) for q in lower.itertuples()):
                cats["in_lower_pair_interval"].append(i)
            elif any(_overlaps(a0, a1, pd.Timestamp(q.start_time), pd.Timestamp(q.end_time)) for q in zero6.itertuples()):
                cats["in_six_zero_outage"].append(i)
            else:
                cats["other"].append(i)
        spec = {"in_31st_day_freeze": ("probable_measurement_defect", "high", "exclude",
                                       "Single-channel constants that are part of the calendar-31st all-channel freezes (see all7_exact_freeze cases)."),
                "in_lower_pair_interval": ("probable_measurement_defect", "high", "exclude",
                                           "LUFL/LULL constants of the 2017-07-23..29 stale feeder pair (see lower_load_pair_constant case)."),
                "in_six_zero_outage": ("plausible_normal_operation", "medium", "requires_human_approval",
                                       "Zero-valued load constants of the 2016-12-05..07 de-energised interval (see six_loads_simultaneously_zero case)."),
                "other": ("uncertain_requires_human_review", "low", "keep_eligible_provisional",
                          "Constant runs not explained by a corroborated multi-channel pattern.")}
        for k, idx in cats.items():
            if not idx:
                continue
            sub = fl.loc[idx]
            d, c, a, t = spec[k]
            cid = book.add(it, d, c, f"{len(sub)} of {len(fl)} aggregated flags: {t}", sub=k, n_obs=int(sub["n_observations"].sum()),
                           n_flags=len(sub), start=sub["start_time"].min(), end=sub["end_time"].max(),
                           channels=";".join(sorted(sub["channel"].astype(str).unique())),
                           metrics={"channels": sub["channel"].value_counts().to_dict()},
                           ref_action=a, injection="see referenced case", ds_sources="candidate_flags.csv overlap test",
                           human=(k == "in_six_zero_outage"))
            book.act(cid, sub, a, it["dataset"], it["job"])
    else:
        eval_generic_uncertain(book, it, fl)


def eval_household(book, it, F, view):
    df = view.L.df
    ch = view.L.channels
    fl = item_flags(F, it)
    rule = it["rule"]
    freeze = F[F["rule"] == "all7_exact_freeze"]
    if rule == "all7_exact_freeze":
        r = fl.iloc[0]
        rows = _rows(view, r)
        v_prev = df["Voltage"].iloc[rows[0] - 30:rows[0]]
        m = {"frozen_values": {c: float(df[c].iloc[rows[0]]) for c in ch},
             "n_unique_during": {c: int(df[c].iloc[rows].nunique()) for c in ch},
             "voltage_distinct_values_previous_30min": int(v_prev.nunique()),
             "first_frozen_equals_reading_at": str(r["start_time"])}
        plot = plot_flag(view, it, r, ch, it["item_id"], pad_factor=1, min_pad=120)
        cid = book.add(it, "probable_measurement_defect", "high",
                       f"For {int(r['n_observations'])} consecutive minutes every channel repeats the reading taken at "
                       f"{r['start_time']} exactly, including Voltage at 0.01 V resolution ({m['frozen_values']['Voltage']} V). "
                       f"In the 30 minutes before, voltage takes {m['voltage_distinct_values_previous_30min']} distinct values. "
                       f"Grid voltage cannot stay constant to 0.01 V for 6.7 h; this is a last-value hold by the logger.",
                       metrics=m, plot=plot, ds_sources="household_power_consumption.txt",
                       domain="Low-voltage supply voltage fluctuates continuously (general).",
                       uncertainties="Logger documentation unavailable; 'probable' rather than 'confirmed'.",
                       injection="exclude interval from clean base", ref_action="exclude")
        book.act(cid, fl, "exclude", it["dataset"], it["job"])
    elif rule == "long_exact_constant":
        r = fl.iloc[0]
        cov = any(_overlaps(pd.Timestamp(r["start_time"]), pd.Timestamp(r["end_time"]),
                            pd.Timestamp(q.start_time), pd.Timestamp(q.end_time)) for q in freeze.itertuples())
        if cov:
            cid = book.add(it, "probable_measurement_defect", "high",
                           "Single-channel constant inside the 2008-10-06 all-channel logger freeze (see all7_exact_freeze case); "
                           "the extra 1-3 minutes at the edges are the first/last frozen samples.",
                           metrics={"overlaps_all7_freeze": True}, ref_action="exclude", injection="exclude",
                           ds_sources="candidate_flags.csv overlap test")
            book.act(cid, fl, "exclude", it["dataset"], it["job"])
        else:
            eval_generic_uncertain(book, it, fl)
    elif rule == "submeter_energy_exceeds_total":
        r = fl.iloc[0]
        i = _rows(view, r)[0]
        P = df["Global_active_power"] * 1000 / 60
        S = df["Sub_metering_1"] + df["Sub_metering_2"] + df["Sub_metering_3"]
        res = (P - S)
        m = {"residual_Wh": round(float(res.iloc[i]), 3), "residual_sum_pm1min_Wh": round(float(res.iloc[i - 1:i + 2].sum()), 3),
             "residual_sum_pm2min_Wh": round(float(res.iloc[i - 2:i + 3].sum()), 3),
             "submeters_Wh": [float(df[c].iloc[i]) for c in ("Sub_metering_1", "Sub_metering_2", "Sub_metering_3")],
             "total_Wh": round(float(P.iloc[i]), 3)}
        ok = m["residual_sum_pm1min_Wh"] >= 0
        cid = book.add(it, "plausible_normal_operation" if ok else "uncertain_requires_human_review",
                       "high" if ok else "low",
                       f"One-minute deficit of {m['residual_Wh']} Wh (submeters {m['submeters_Wh']} Wh vs total "
                       f"{m['total_Wh']} Wh). Summed over +/-1 min the identity {'holds' if ok else 'still fails'} "
                       f"({m['residual_sum_pm1min_Wh']} Wh). Sub-meters are integer Wh counters (rounding up to 1.5 Wh "
                       f"for three meters) and minute boundaries of counters and the averaged power need not align: "
                       f"{'a timing/rounding effect, not a sensor fault' if ok else 'unexplained'}.",
                       metrics=m, ds_sources="household_power_consumption.txt; UCI attribute description (context)",
                       domain="Energy-counter quantisation and sampling asynchrony (general metrology).",
                       injection="eligible", ref_action="keep_eligible_provisional")
        book.act(cid, fl, "keep_eligible_provisional", it["dataset"], it["job"])
    elif rule == "voltage_above_253V_one_minute":
        V = pd.Series(df["Voltage"].to_numpy(), index=pd.to_datetime(view.ax))
        out = []
        for _, r in fl.iterrows():
            seg = V[r["start_time"]:r["end_time"]]
            t = seg.idxmax()
            w = V[t - pd.Timedelta("5min"):t + pd.Timedelta("4min")]
            out.append({"t": str(t), "vmax": float(seg.max()), "centred_10min_mean": round(float(w.mean()), 2)})
        mx10 = max(o["centred_10min_mean"] for o in out)
        r = fl.iloc[0]
        plot = plot_flag(view, it, r, ["Voltage", "Global_active_power", "Global_intensity"], it["item_id"], 1, 60)
        cid = book.add(it, "plausible_normal_operation", "high" if mx10 <= 253 else "medium",
                       f"Peak one-minute voltage {max(o['vmax'] for o in out):.2f} V; the centred 10-min mean around the "
                       f"peak is {mx10:.2f} V. The +10 % limit (253 V) applies to 10-min means (EN 50160), so "
                       f"{'no' if mx10 <= 253 else 'a marginal'} supply-standard exceedance; values are continuous with "
                       f"neighbouring minutes (night/low-load high-voltage pattern). Not a sensor defect.",
                       metrics={"peaks": out}, plot=plot, ds_sources="household_power_consumption.txt",
                       domain=SRC["en50160"], injection="eligible", ref_action="keep_eligible_provisional")
        book.act(cid, fl, "keep_eligible_provisional", it["dataset"], it["job"])
    else:
        eval_generic_uncertain(book, it, fl)


ANALOG = ["TP2", "TP3", "H1", "DV_pressure", "Reservoirs", "Oil_temperature", "Motor_current"]


def eval_metropt(book, it, F, view, events):
    df = view.L.df
    fl = item_flags(F, it)
    rule = it["rule"]
    freeze = F[F["rule"] == "all7_analog_freeze"]
    dig = [c for c in view.L.channels if c not in ANALOG]
    if rule == "all7_analog_freeze":
        r = fl.iloc[0]
        rows = _rows(view, r)
        dt = pd.Series(view.ax[rows]).diff().dt.total_seconds()
        all_dt = pd.Series(view.ax).diff().dt.total_seconds()
        ev_near = []
        for e in events.itertuples(index=False):
            gap_h = (pd.Timestamp(e.start) - pd.Timestamp(r["end_time"])).total_seconds() / 3600
            if -24 * 3 <= gap_h <= 24 * 3:
                ev_near.append({"event": e.event_id, "hours_from_freeze_end_to_event_start": round(gap_h, 2)})
        m = {"n_unique_analog": {c: int(df[c].iloc[rows].nunique()) for c in ANALOG},
             "n_unique_digital": {c: int(df[c].iloc[rows].nunique()) for c in dig},
             "frozen_motor_current_A": float(df["Motor_current"].iloc[rows[0]]),
             "median_step_s_during": float(dt.median()), "median_step_s_whole_file": float(all_dt.median()),
             "documented_events_within_72h": ev_near}
        plot = plot_flag(view, it, r, ["TP2", "Reservoirs", "Oil_temperature", "Motor_current", "COMP", "Towers"],
                         it["item_id"], 1, 2000)
        cid = book.add(it, "probable_measurement_defect", "high",
                       f"All 7 analogue channels bitwise constant for {int(r['n_observations'])} samples "
                       f"({r['start_time']} .. {r['end_time']}), including oil temperature and motor current "
                       f"({m['frozen_motor_current_A']} A), while {sum(v > 1 for v in m['n_unique_digital'].values())} "
                       f"digital channels keep switching. The sampling step changes to {m['median_step_s_during']:.0f} s "
                       f"(file median {m['median_step_s_whole_file']:.0f} s) for the whole interval: an acquisition-mode "
                       f"change with stale analogue values. Pressures cannot stay constant while the compressor cycles."
                       + (f" Documented failure window(s) start within 72 h: {ev_near}." if ev_near else ""),
                       metrics=m, plot=plot, ds_sources="MetroPT3(AirCompressor).csv; Data Description_Metro.pdf",
                       domain="Compressed-air pressures and oil temperature vary with compressor duty cycle (general).",
                       uncertainties="No logger documentation; relation to maintenance around failures unknown.",
                       injection="exclude; do not use as clean base. Could illustrate a real 'frozen sensor' artefact.",
                       ref_action="exclude")
        book.act(cid, fl, "exclude", it["dataset"], it["job"])
    elif rule == "long_exact_constant":
        cov = [any(_overlaps(pd.Timestamp(r.start_time), pd.Timestamp(r.end_time), pd.Timestamp(q.start_time),
                             pd.Timestamp(q.end_time)) for q in freeze.itertuples()) for r in fl.itertuples()]
        cov = np.array(cov)
        a = fl[cov]
        cid = book.add(it, "probable_measurement_defect", "high",
                       f"{int(cov.sum())} of {len(fl)} single-channel constant runs lie inside the 8 all-analogue freezes "
                       f"(see all7_analog_freeze cases); the extra samples at the edges belong to the same freezes.",
                       metrics={"n_inside_freeze": int(cov.sum()), "n_outside": int((~cov).sum())}, sub="in_analog_freeze",
                       n_obs=int(a["n_observations"].sum()), n_flags=len(a), ref_action="exclude", injection="exclude",
                       ds_sources="candidate_flags.csv overlap test")
        book.act(cid, a, "exclude", it["dataset"], it["job"])
        if (~cov).any():
            eval_generic_uncertain(book, it, fl[~cov], sub="other")
    elif rule == "loaded_intake_with_motor_off":
        r = fl.iloc[0]
        stats = []
        for _, q in fl.iterrows():
            rows = _rows(view, q)
            res = df["Reservoirs"].iloc[rows].to_numpy()
            stats.append({"start": q["start_time"], "n": int(q["n_observations"]),
                          "TP2_range": round(float(np.ptp(df["TP2"].iloc[rows])), 3),
                          "Reservoirs_change_bar": round(float(res[-1] - res[0]), 3),
                          "Motor_current_median": float(df["Motor_current"].iloc[rows].median()),
                          "hour": pd.Timestamp(q["start_time"]).hour})
        plot = plot_flag(view, it, r, ["TP2", "Reservoirs", "Motor_current", "COMP", "DV_eletric", "MPG"],
                         it["item_id"], 2, 300)
        cid = book.add(it, "uncertain_requires_human_review", "medium",
                       f"{len(fl)} intervals where COMP=0 (publisher: intake active) while motor current is ~0 A. In all of "
                       f"them Reservoirs pressure falls (consumption without supply) and TP2 is flat or depressurising, "
                       f"i.e. the analogue channels consistently say 'compressor off'. The digital COMP state therefore "
                       f"contradicts the analogue state; whether COMP is latched/inverted in standby or a signal defect "
                       f"cannot be decided without publisher semantics. Values of analogue channels are coherent and kept.",
                       metrics={"intervals": stats}, plot=plot, ds_sources="MetroPT3 csv; Data Description_Metro.pdf (COMP definition)",
                       uncertainties="Digital-signal semantics in standby undocumented.",
                       injection="analogue channels eligible; do not use COMP as an injection target in these windows",
                       ref_action="keep_eligible_provisional", human=True)
        book.act(cid, fl, "keep_eligible_provisional", it["dataset"], it["job"])
    elif rule == "tp3_reservoirs_disagreement_gt_0_05bar":
        r = fl.iloc[0]
        rows = _rows(view, r)
        i = rows[0]
        m = {"TP3": float(df["TP3"].iloc[i]), "Reservoirs": float(df["Reservoirs"].iloc[i]),
             "abs_diff_bar": round(abs(float(df["TP3"].iloc[i] - df["Reservoirs"].iloc[i])), 3),
             "Motor_current": float(df["Motor_current"].iloc[i]),
             "diff_prev_sample": round(abs(float(df["TP3"].iloc[i - 1] - df["Reservoirs"].iloc[i - 1])), 3),
             "diff_next_sample": round(abs(float(df["TP3"].iloc[i + 1] - df["Reservoirs"].iloc[i + 1])), 3)}
        cid = book.add(it, "plausible_normal_operation", "medium",
                       f"Single sample with |TP3-Reservoirs| = {m['abs_diff_bar']} bar while the motor runs "
                       f"({m['Motor_current']} A); neighbouring samples differ by {m['diff_prev_sample']} / "
                       f"{m['diff_next_sample']} bar. TP3 and the reservoir sensor sit at different points of the circuit, "
                       f"so a one-sample pressure difference during a compression transient is expected; the 0.05 bar "
                       f"threshold is an exploratory heuristic, not a manufacturer limit.",
                       metrics=m, ds_sources="MetroPT3 csv", injection="eligible", ref_action="keep_eligible_provisional")
        book.act(cid, fl, "keep_eligible_provisional", it["dataset"], it["job"])
    elif rule == "recording_gap":
        eval_gap(book, it, fl)
    else:
        eval_generic_uncertain(book, it, fl)


def eval_gap(book, it, fl):
    det = fl["details"].astype(str).str.extract(r"Gap of (\d+)s")[0].astype(float) if len(fl) else pd.Series(dtype=float)
    m = {"n_gaps": int(len(fl)), "gap_s_median": float(det.median()) if len(det) else None,
         "gap_s_max": float(det.max()) if len(det) else None, "missing_steps_total": int(fl["n_observations"].sum())}
    cid = book.add(it, "structurally_invalid", "high",
                   f"{m['n_gaps']} time-axis gaps (median {m['gap_s_median']} s, max {m['gap_s_max']} s). No observations "
                   f"exist inside a gap, so there is nothing to verify; segments are already split at each gap. Whether "
                   f"a gap is an outage or planned downtime changes only its label, not reference eligibility.",
                   metrics=m, ds_sources="time_axis_audit.csv; candidate_flags.csv", ref_action="exclude",
                   injection="gap boundaries are hard segment boundaries; no interpolation across them")
    book.act(cid, fl, "segment_boundary", it["dataset"], it["job"])


def eval_generic_uncertain(book, it, fl, sub=None):
    cid = book.add(it, "uncertain_requires_human_review", "low",
                   "Deterministic context rule without corroborating evidence either way; current screening action kept.",
                   sub=sub, n_obs=int(fl["n_observations"].sum()) if len(fl) else 0, n_flags=len(fl),
                   ref_action="hold_pending_human" if it.get("current_reference_action") == "hold" else "keep_eligible_provisional",
                   human=it.get("current_reference_action") == "hold", injection="unchanged")
    book.act(cid, fl, "hold_pending_human" if it.get("current_reference_action") == "hold" else "keep_eligible_provisional",
             it["dataset"], it["job"])


def eval_penmanshiel(book, it, F, view):
    df = view.L.df
    fl = item_flags(F, it)
    rule = it["rule"]
    ffill = F[F["rule"].isin(["full_row_exact_repeat_forward_fill_candidate", "partial_multichannel_staleness"])]
    trans = json.loads((EVID / "penmanshiel_transitions.json").read_text())

    def near_ffill(r, hours=0):
        a0 = pd.Timestamp(r["start_time"]) - pd.Timedelta(hours=hours)
        a1 = pd.Timestamp(r["end_time"]) + pd.Timedelta(hours=hours)
        return any(_overlaps(a0, a1, pd.Timestamp(q.start_time), pd.Timestamp(q.end_time)) for q in ffill.itertuples())

    if rule == "full_row_exact_repeat_forward_fill_candidate":
        r = fl.iloc[0]
        rows = _rows(view, r)
        prev = rows[0] - 1
        same = bool((df[view.L.channels].iloc[rows].eq(df[view.L.channels].iloc[prev]).all(axis=1)).all())
        plot = plot_flag(view, it, r, ["Power (kW)", "Wind speed (m/s)", "Rotor speed (RPM)", "Grid voltage (V)"],
                         it["item_id"], 2, 24)
        cid = book.add(it, "structurally_invalid", "high",
                       f"All 65 hourly aggregates for {int(r['n_observations'])} h are identical to the preceding hour "
                       f"(verified: {same}). The publisher README documents 'Forward-fill remaining shorter gaps only "
                       f"inside the retained segment' before aggregating complete hourly bins of six 10-min rows. Hourly "
                       f"means of real 10-min data cannot repeat bitwise on 65 channels, so these rows are imputed copies, "
                       f"not observations.",
                       metrics={"identical_to_previous_hour_all_channels": same}, plot=plot, ds_sources=SRC["pen_readme"],
                       uncertainties="Upstream 10-min rows not inspected (would make this 'confirmed').",
                       injection="exclude (imputed values)", ref_action="exclude")
        book.act(cid, fl, "exclude", it["dataset"], it["job"])
    elif rule == "partial_multichannel_staleness":
        r = fl.iloc[0]
        rows = _rows(view, r)
        const = [c for c in view.L.channels if df[c].iloc[rows].nunique() == 1]
        temps = [c for c in const if "temperature" in c.lower()]
        plot = plot_flag(view, it, r, (temps[:2] + ["Power (kW)", "Wind speed (m/s)"]), it["item_id"], 2, 24)
        cid = book.add(it, "structurally_invalid", "medium",
                       f"{len(const)} of 65 channels unchanged for {int(r['n_observations'])} h, including {len(temps)} "
                       f"temperature channels, while others vary. Hourly means of temperatures cannot repeat bitwise for "
                       f"19 h; consistent with the documented per-channel forward-fill of short gaps (README). The same "
                       f"window carries most min/mean/max violations of 2019-07-11/12.",
                       metrics={"constant_channels": const}, plot=plot, ds_sources=SRC["pen_readme"],
                       uncertainties="Which channels were filled vs measured cannot be told without upstream rows.",
                       injection="exclude interval for the constant channels", ref_action="exclude")
        book.act(cid, fl, "exclude", it["dataset"], it["job"])
    elif rule == "low_power_in_strong_wind_operating_mode":
        r = fl.iloc[0]
        rows = _rows(view, r)
        m = {"wind_mean": round(float(df["Wind speed (m/s)"].iloc[rows].mean()), 2),
             "power_mean_kW": round(float(df["Power (kW)"].iloc[rows].mean()), 2),
             "rotor_rpm_mean": round(float(df["Rotor speed (RPM)"].iloc[rows].mean()), 3),
             "adjacent_to_forward_fill": near_ffill(r, 6)}
        stopped = m["rotor_rpm_mean"] < 1
        plot = plot_flag(view, it, r, ["Power (kW)", "Wind speed (m/s)", "Rotor speed (RPM)", "Generator RPM (RPM)"],
                         it["item_id"], 2, 24)
        cid = book.add(it, "plausible_normal_operation", "medium" if stopped else "low",
                       f"Wind {m['wind_mean']} m/s, power {m['power_mean_kW']} kW (small negative = auxiliary consumption), "
                       f"rotor {m['rotor_rpm_mean']} RPM. Power, rotor and generator speed agree: the turbine is "
                       f"{'stopped/idling' if stopped else 'barely rotating'} (fault stop, maintenance or curtailment). "
                       f"An operating state, not a sensor defect; no event log available."
                       + (" Adjacent to forward-filled hours (data gap) - consistent with a stop." if m["adjacent_to_forward_fill"] else ""),
                       metrics=m, plot=plot, ds_sources="penmanshiel_hourly_wt08.parquet",
                       domain="Turbines in stop show ~0 rotor speed and slightly negative power (general).",
                       injection="eligible as data; not representative for power-curve-based defect injection",
                       ref_action="keep_eligible_provisional")
        book.act(cid, fl, "keep_eligible_provisional", it["dataset"], it["job"])
    elif rule == "wind_sensor_disagreement_gt_2ms":
        r = fl.iloc[0]
        rows = _rows(view, r)
        s1c, s2c = "Wind speed Sensor 1 (m/s)", "Wind speed Sensor 2 (m/s)"
        s1, s2 = df[s1c].iloc[rows].mean(), df[s2c].iloc[rows].mean()
        rel = abs(s2 - s1) / max(s1, s2)
        band = (df[s1c] - s1).abs() <= 2  # same wind-speed band as this window
        allrel = ((df[s2c] - df[s1c]) / df[[s1c, s2c]].max(axis=1)).where(band).abs()
        m = {"sensor1": round(float(s1), 2), "sensor2": round(float(s2), 2), "relative_difference": round(float(rel), 3),
             "band_abs_relative_diff_p50": round(float(allrel.median()), 3),
             "band_abs_relative_diff_p99": round(float(allrel.quantile(0.99)), 3)}
        ok = rel <= m["band_abs_relative_diff_p99"]
        cid = book.add(it, "plausible_normal_operation" if ok else "uncertain_requires_human_review",
                       "medium" if ok else "low",
                       f"Sensor 1 {m['sensor1']} vs Sensor 2 {m['sensor2']} m/s (relative {rel:.1%}). At similar wind speeds "
                       f"(Sensor 1 within +/-2 m/s, all hours) the two anemometers differ (median {m['band_abs_relative_diff_p50']:.1%}, 99th "
                       f"pct {m['band_abs_relative_diff_p99']:.1%}); "
                       + ("this window is within that usual relative offset - a calibration/mounting difference, not a fault."
                          if ok else "this window exceeds the usual relative offset; icing or sensor fault possible, undetermined."),
                       metrics=m, ds_sources="penmanshiel_hourly_wt08.parquet",
                       domain="Nacelle anemometers sit in the rotor wake; paired sensors differ systematically (general).",
                       injection="eligible", ref_action="keep_eligible_provisional")
        book.act(cid, fl, "keep_eligible_provisional", it["dataset"], it["job"])
    elif rule == "min_mean_max_order_linear_channels":
        a = fl[fl.apply(lambda r: near_ffill(r, 0), axis=1)]
        rest = fl.drop(a.index)
        ws = rest[rest["channel"].astype(str).str.startswith("Wind speed Sensor 1")]
        other = rest.drop(ws.index)
        if len(a):
            cid = book.add(it, "structurally_invalid", "medium",
                           f"{len(a)} min/mean/max order violations inside forward-filled/stale windows: the aggregates of "
                           f"a channel come from different (partly imputed) sample sets. Imputation artefact.",
                           sub="inside_forward_fill", n_obs=int(a["n_observations"].sum()), n_flags=len(a),
                           channels=";".join(sorted(a["channel"].astype(str).unique())[:10]),
                           start=a["start_time"].min(), end=a["end_time"].max(), ds_sources=SRC["pen_readme"],
                           ref_action="exclude", injection="exclude")
            book.act(cid, a, "exclude", it["dataset"], it["job"])
        if len(ws):
            rows = np.concatenate([_rows(view, r) for _, r in ws.iterrows()])
            wmean = float(df["Wind speed Sensor 1 (m/s)"].iloc[rows].median())
            cid = book.add(it, "uncertain_requires_human_review", "medium",
                           f"{len(ws)} violations on Wind speed Sensor 1 aggregates, concentrated at very low wind (median "
                           f"{wmean:.2f} m/s) with Minimum > mean. A minimum cannot exceed the mean of the same samples, so "
                           f"min/max and mean are computed on different sample sets (e.g. anemometer start threshold or a "
                           f"validity filter). Aggregation semantics, not corruption; undocumented.",
                           sub="wind_sensor1_low_wind", n_obs=int(ws["n_observations"].sum()), n_flags=len(ws),
                           channels="Wind speed Sensor 1 (min/mean/max)", start=ws["start_time"].min(),
                           end=ws["end_time"].max(), metrics={"median_wind_sensor1": wmean},
                           ref_action="keep_eligible_provisional",
                           injection="do not inject into Sensor-1 min/max channels; mean channel eligible")
            book.act(cid, ws, "keep_eligible_provisional", it["dataset"], it["job"])
        if len(other):
            eval_generic_uncertain(book, it, other, sub="other_channels")
    elif rule == "negative_rotational_speed":
        vmax = float(df["Generator RPM, Max (RPM)"].max())
        mins = fl.apply(lambda r: float(df[r["channel"]].iloc[_rows(view, r)].min()), axis=1)
        imp = fl[mins < -vmax]
        small = fl[mins >= -vmax]
        if len(imp):
            cid = book.add(it, "confirmed_measurement_defect", "high",
                           f"{len(imp)} flag(s) with generator speed values down to {mins.min():,.0f} RPM. The largest "
                           f"positive generator speed in the record is {vmax:,.0f} RPM; a reverse speed beyond that is "
                           f"physically impossible for this drive train (rotor near standstill in the same hours). "
                           f"Corrupted values in the hourly aggregate.", sub="physically_impossible",
                           n_obs=int(imp["n_observations"].sum()), n_flags=len(imp), start=imp["start_time"].min(),
                           end=imp["end_time"].max(), channels=";".join(imp["channel"].astype(str).unique()),
                           metrics={"min_values": [round(float(x), 2) for x in mins[mins < -vmax]],
                                    "max_positive_generator_rpm": vmax},
                           ds_sources="penmanshiel_hourly_wt08.parquet", ref_action="exclude",
                           injection="exclude these hours for RPM channels")
            book.act(cid, imp, "exclude", it["dataset"], it["job"])
        if len(small):
            wind = float(np.median([df["Wind speed (m/s)"].iloc[_rows(view, r)].mean() for _, r in small.iterrows()]))
            cid = book.add(it, "plausible_normal_operation", "medium",
                           f"{len(small)} flags with small negative generator speed (median minimum "
                           f"{float(mins[mins >= -vmax].median()):.2f} RPM) at low wind (median {wind:.1f} m/s): a parked or "
                           f"idling drive train rocking slightly backwards, or encoder offset at standstill.",
                           sub="small_negative_at_standstill", n_obs=int(small["n_observations"].sum()), n_flags=len(small),
                           start=small["start_time"].min(), end=small["end_time"].max(),
                           channels=";".join(small["channel"].astype(str).unique()),
                           ds_sources="penmanshiel_hourly_wt08.parquet", ref_action="keep_eligible_provisional",
                           injection="eligible")
            book.act(cid, small, "keep_eligible_provisional", it["dataset"], it["job"])
    elif rule == "scale_or_definition_shift":
        r = fl.iloc[0]
        rows = _rows(view, r)
        s = df[r["channel"]]
        i = rows[0]
        m = {"median_168h_before": round(float(s.iloc[max(0, i - 168):i].median()), 2),
             "median_168h_after": round(float(s.iloc[i + 2:i + 170].median()), 2),
             "forward_fill_or_stop_within_72h": near_ffill(r, 72), "regime": r["group_id"]}
        plot = plot_flag(view, it, r, [r["channel"], "Gear oil pump pressure (bar)", "Power (kW)"], it["item_id"], 1, 168)
        cid = book.add(it, "uncertain_requires_human_review", "low",
                       f"Step in {r['channel']} inside regime {r['group_id']} (weekly median {m['median_168h_before']} -> "
                       f"{m['median_168h_after']}). Unlike the regime switches (exact sqrt(3)/~100x factors on several "
                       f"channels at once) this is a single-channel step"
                       + (" next to a turbine stop / forward-filled gap, consistent with maintenance (e.g. oil service)"
                          if m["forward_fill_or_stop_within_72h"] else "")
                       + ". Maintenance vs definition change undetermined. Only the 2 transition hours stay held.",
                       metrics=m, plot=plot, ds_sources="penmanshiel_hourly_wt08.parquet",
                       ref_action="hold_pending_human",
                       injection="exclude gear-oil pressure from injection targets until resolved", human=True)
        book.act(cid, fl, "hold_pending_human", it["dataset"], it["job"])
    elif rule == "long_exact_constant":
        pf = fl[fl["channel"].astype(str).str.contains("Power factor|Reactive power", regex=True)]
        ff = fl.drop(pf.index)
        ffa = ff[ff.apply(lambda r: near_ffill(r, 0), axis=1)] if len(ff) else ff
        rest = ff.drop(ffa.index)
        if len(pf):
            vals = pf.apply(lambda r: float(df[r["channel"]].iloc[_rows(view, r)[0]]), axis=1)
            cid = book.add(it, "plausible_normal_operation", "medium",
                           f"{len(pf)} constant runs on power-factor/reactive-power aggregates at values "
                           f"{sorted(set(round(v, 3) for v in vals))[:8]}: limit/saturation values (cos phi = 1, -0.99, "
                           f"standard deviation 0) under steady converter control - expected, not stale data.",
                           sub="power_factor_saturation", n_obs=int(pf["n_observations"].sum()), n_flags=len(pf),
                           start=pf["start_time"].min(), end=pf["end_time"].max(),
                           channels=";".join(pf["channel"].astype(str).unique()), ref_action="keep_eligible_provisional",
                           injection="power factor not recommended as injection target (H-PEN-2)")
            book.act(cid, pf, "keep_eligible_provisional", it["dataset"], it["job"])
        if len(ffa):
            cid = book.add(it, "structurally_invalid", "medium", f"{len(ffa)} constant runs inside forward-filled windows.",
                           sub="inside_forward_fill", n_obs=int(ffa["n_observations"].sum()), n_flags=len(ffa),
                           ref_action="exclude", ds_sources=SRC["pen_readme"], injection="exclude")
            book.act(cid, ffa, "exclude", it["dataset"], it["job"])
        if len(rest):
            eval_generic_uncertain(book, it, rest, sub="other_channels")
    elif rule == "penmanshiel_export_regime_switch":
        sm = {k: {"n_channels_level_change_ge_1_5x": v["n_level_change_ge_1_5x"],
                  "grid600_share_before": round(v["median_grid600_share_before"], 3),
                  "grid600_share_after": round(v["median_grid600_share_after"], 3),
                  "selected_ratios": {c: rr for c, rr in v["channels_level_change"].items()
                                      if any(s in c for s in ("Grid voltage", "Gear oil", "Drive train"))}}
              for k, v in trans.items()}
        book.add(it, "uncertain_requires_human_review", "high",
                 "Cross-sensor test at each switch (7 days either side, 4 placebo dates): at 2018-04-21 07:00 and "
                 "2018-05-16 11:00 grid voltage changes by exactly 1.732 / 0.578 (sqrt 3: line-to-line vs phase "
                 "voltage), both gear-oil pressures by ~0.01 / ~97-99x, drive-train acceleration by ~0.11 / ~9.6x, and the "
                 "share of values on the 1/600 grid flips (A on grid, B off grid). Weather-driven channels show no "
                 "systematic step at these instants and no placebo date shows such factors. Conclusion (high confidence): "
                 "export/definition changes, not physical events. Which definition is canonical is NOT resolvable without "
                 "upstream channel definitions: regimes stay separate (per-regime calibration); cross-regime use of the "
                 "affected channels needs a decision.",
                 metrics=sm, ds_sources="results/phase4/evidence/penmanshiel_transitions.csv/.json; README Derivation",
                 domain="sqrt(3) relates line-to-line and phase voltage in three-phase systems (general).",
                 uncertainties="The 2018-04-05 switch coincides with a weather change; its factors are noisier (grid voltage 0.576).",
                 injection="affected channels (grid voltage x4, gear-oil pressures x2, drive-train acceleration): within-regime only",
                 ref_action="regime_boundary", human=True)
    else:
        eval_generic_uncertain(book, it, fl)


def eval_batadal(book, it, F, view, events):
    df = view.L.df
    fl = item_flags(F, it)
    rule = it["rule"]
    r = fl.iloc[0]
    inside = _in_event(events, r, view.L.time_kind)
    rows = _rows(view, r)
    if rule == "zero_flow_while_status_on_V2":
        m = {"F_V2_max": float(df["F_V2"].iloc[rows].max()), "S_V2_min": float(df["S_V2"].iloc[rows].min()),
             "inside_documented_attack": inside}
        disp = "documented_process_event" if inside else "plausible_normal_operation"
        txt = ("Inside a documented attack interval (registry). " if inside else "") + (
            f"V2 status 1 with zero flow for {int(r['n_observations'])} h. In EPANET an open valve carries zero flow "
            f"whenever there is no head difference/demand across it (context note S2). Simulated data: there is no "
            f"physical sensor that could malfunction independently of the model.")
        cid = book.add(it, disp, "medium", txt, metrics=m, ds_sources="BATADAL test data; batadal_context.yaml S2",
                       domain="EPANET hydraulic solution semantics (EPA manual, context source B6).",
                       injection="test partition: never a reference (contains attacks)", ref_action="keep_eligible_provisional")
        book.act(cid, fl, "keep_eligible_provisional", it["dataset"], it["job"])
    elif rule == "negative_flow":
        ch = r["channel"]
        m = {"channel": ch, "value": float(df[ch].iloc[rows].min()), "inside_documented_attack": inside,
             "n_negative_in_job": int((pd.to_numeric(df[ch], errors="coerce") < 0).sum())}
        disp = "documented_process_event" if inside else "uncertain_requires_human_review"
        cid = book.add(it, disp, "medium" if inside else "low",
                       f"Negative flow {m['value']} on {ch} " + ("inside a documented attack interval: attributed to the "
                       "attack (process/telemetry manipulation)." if inside else "outside documented attacks; reverse "
                       "flow through a pipe/valve element is hydraulically possible, through a pump it is not; undetermined."),
                       metrics=m, ds_sources="BATADAL_dataset04.csv; event registry", ref_action="keep_eligible_provisional",
                       injection="train2 is partially labeled: not a clean reference partition")
        book.act(cid, fl, "keep_eligible_provisional", it["dataset"], it["job"])
    else:
        eval_generic_uncertain(book, it, fl)


_BDG2_CLEAN = {}


def _bdg2_cleaned():
    if "e" not in _BDG2_CLEAN:
        p = ROOT / "Datasets/bdg2/data/building-data-genome-project-2/data/meters/cleaned/electricity_cleaned.csv"
        c = pd.read_csv(p)
        c["timestamp"] = pd.to_datetime(c["timestamp"])
        _BDG2_CLEAN["e"] = c.set_index("timestamp")
    return _BDG2_CLEAN["e"]


def eval_bdg2_pilot(book, it, F, view):
    df = view.L.df
    fl = item_flags(F, it)
    rule = it["rule"]
    cleaned = _bdg2_cleaned()
    r = fl.iloc[0]
    meter = r["channel"]
    rows = _rows(view, r)
    t = pd.to_datetime(pd.Series(view.ax[rows]))
    s = pd.to_numeric(df[meter], errors="coerce")
    cl = cleaned[meter].reindex(t.values) if meter in cleaned else pd.Series(dtype=float)
    vals = s.iloc[rows]
    m = {"meter": meter, "value": float(vals.iloc[0]), "weekday_start": t.iloc[0].day_name(),
         "meter_n_unique": int(s.nunique()), "meter_median": float(s.median()), "meter_p05": float(s.quantile(0.05)),
         "publisher_cleaned_masked_share": float(cl.isna().mean()) if len(cl) else None}
    plot = plot_flag(view, it, r, [meter], it["item_id"], 2, 48)
    if rule == "zero_electricity_reading":
        nb = [float(s.iloc[rows[0] - 1]), float(s.iloc[rows[-1] + 1])]
        m["neighbours"] = nb
        cid = book.add(it, "probable_measurement_defect", "medium",
                       f"Isolated single-hour zero on whole-building electricity meter {meter} between {nb[0]} and "
                       f"{nb[1]} kWh. A building load does not drop to exactly 0 for one hour and return; the publisher's "
                       f"cleaning documentation states 'electricity meter reading shouldn't be absolute zero'. (The "
                       f"cleaned-table mask itself is not used as a label.)",
                       metrics=m, plot=plot, ds_sources=SRC["bdg2_wiki"], ref_action="exclude", injection="exclude this hour")
        book.act(cid, fl, "exclude", it["dataset"], it["job"])
    elif rule == "long_exact_constant":
        wk = t.dt.day_of_week
        m.update({"share_hours_on_weekend": round(float((wk >= 5).mean()), 3),
                  "constant_value_at_or_below_meter_p05": m["value"] <= m["meter_p05"]})
        cid = book.add(it, "uncertain_requires_human_review", "low",
                       f"{meter} holds exactly {m['value']} kWh for {int(r['n_observations'])} h from {m['weekday_start']} "
                       f"{r['start_time']} ({m['share_hours_on_weekend']:.0%} of hours on a weekend). All 11 runs of this "
                       f"meter fall on weekends/holidays (unoccupied base load) - plausible operation - but exact constancy "
                       f">= 12 h on a meter with {m['meter_n_unique']} distinct values also fits gap-filling by the metering "
                       f"system. Publisher-cleaned masked share in the run: {m['publisher_cleaned_masked_share']} (annotation only).",
                       metrics=m, plot=plot, ds_sources="BDG2 raw electricity.csv; cleaned table (annotation only)",
                       ref_action="hold_pending_human", injection="keep held until H-BDG2-1 is decided", human=True)
        book.act(cid, fl, "hold_pending_human", it["dataset"], it["job"])
    else:
        eval_generic_uncertain(book, it, fl)


def eval_sf_pilot(book, it, F, view):
    fl = item_flags(F, it)
    rule = it["rule"]
    if rule == "NaT_identifier_token":
        cid = book.add(it, "plausible_normal_operation", "medium",
                       "NaT token in a context-only identifier (NFC/text) stream: absence of a tag reading is a legitimate "
                       "state; the stream is not a measurement and never an injection target.",
                       ref_action="none", injection="context stream; not a target")
        book.act(cid, fl, "none", it["dataset"], it["job"])
    elif rule == "long_exact_constant":
        tgt = fl["channel"].astype(str).str.contains("Target_Position|MotorSpeed|Compressor|Valve|Switch|State", regex=True)
        a, b = fl[tgt], fl[~tgt]
        if len(a):
            cid = book.add(it, "plausible_normal_operation", "medium",
                           f"{len(a)} constant runs on set-point / actuator streams (target positions, motor speed, "
                           f"compressor, valves, switches, states): commanded values that legitimately stay fixed while an "
                           f"axis is idle within an activity; identical runs appear in both log versions.",
                           sub="setpoints_and_actuators", n_obs=int(a["n_observations"].sum()), n_flags=len(a),
                           channels="setpoint/actuator streams", ref_action="keep_eligible_provisional",
                           injection="not measurement targets; context")
            book.act(cid, a, "keep_eligible_provisional", it["dataset"], it["job"])
        if len(b):
            eval_generic_uncertain(book, it, b, sub="sensor_streams")
    elif rule == "recording_gap":
        eval_gap(book, it, fl)
    else:
        eval_generic_uncertain(book, it, fl)


# ------------------------------------------------------------------------------------------------- TEP
DETECTABILITY_NOTE = {
    3: "IDV(3) D-feed temperature step - widely reported in the TEP literature as practically undetectable",
    9: "IDV(9) random variation of D-feed temperature - widely reported as practically undetectable",
    15: "IDV(15) condenser cooling-water valve sticking - widely reported as practically undetectable",
    19: "IDV(19) unknown fault type - low detectability reported in the literature",
}


def eval_tep(book, it, onset_rates):
    job = it["job"]
    rule = it["rule"]
    faulty = job.startswith("faulty")
    fault = int(job[-2:]) if faulty else None
    if rule == "tep_xmv_role":
        book.add(it, "plausible_normal_operation", "high",
                 "xmv_1..11 are controller outputs (manipulated variables), not sensors; context-only by design. They "
                 "stay excluded as injection targets and remain available as context.",
                 ds_sources="configs/contexts/tennessee_eastman_process (context_only_by_default)", ref_action="none",
                 injection="not a target (context only)")
        return
    if rule in ("channel_qualification_hold_xmeas_37", "negative_mole_percent"):
        book.add(it, "plausible_normal_operation", "medium",
                 "xmeas_37 (product analysis, component D) sits near zero mol %; the simulator adds measurement noise, so "
                 "small negative readings occur in fault-free and faulty runs alike (fault-free: 9,280 training / 18,010 "
                 "testing). Simulated analyser noise, not a malfunction; but value-range based injection/checks on this "
                 "channel would be confounded. Recommendation: keep xmeas_37 as context, exclude it as injection target.",
                 metrics={"n_flags": int(it["n_flags"]) if pd.notna(it["n_flags"]) else None},
                 ds_sources="TEP RData fault-free partitions; screening flags", ref_action="channel_not_injection_target",
                 domain=SRC["tep_dv"], injection="exclude xmeas_37 as target", human=(not faulty))
        return
    rt = onset_rates[(onset_rates["job"] == job) & (onset_rates["category"] == "statistical_candidate")].iloc[0]
    if rule == "long_exact_constant":
        book.add(it, "documented_process_event", "medium",
                 f"Multi-channel exact constants late in faulty runs of IDV({fault}) ({int(it['n_flags'])} flags). In "
                 f"IDV(6) testing every run freezes on 32 channels from ~49,900 s (about 6 h after the 28,620 s onset), "
                 f"the signature of the simulated plant hitting a shutdown limit after the fault. Fault consequence inside "
                 f"a reserved interval; never reference, never sensor-corruption ground truth.",
                 ds_sources=f"{SRC['registry']}; candidate_flags.csv", domain=SRC["tep_dv"],
                 uncertainties="Shutdown mechanism inferred from the simulator literature, not from a run log.",
                 ref_action="reserve_event", injection="reserved (faulty run)")
        return
    post = float(rt["post_rate_per_1000"])
    near_base = post <= 3 * 0.038
    note = DETECTABILITY_NOTE.get(fault, "")
    pre_note = (f" Pre-onset candidates ({int(rt['pre_onset_obs'])} obs) start at samples 151-158 of testing runs, i.e. "
                f"windowed detectors reaching across the documented onset (detector boundary effect)."
                if job.startswith("faulty_testing") and rt["pre_onset_obs"] > 0 else "")
    book.add(it, "documented_process_event", "high",
             f"Statistical candidates inside a documented simulated fault run (IDV({fault})). Post-onset rate {post:.3f} per "
             f"1,000 channel-samples vs fault-free baseline 0.035-0.038"
             + (f": indistinguishable from baseline. {note}. Poor detectability is a property of the fault, not evidence "
                f"that the labels are wrong." if near_base else f" ({post / 0.038:.0f}x baseline): fault response.")
             + pre_note,
             metrics={"fault": fault, "pre_rate": float(rt["pre_rate_per_1000"]), "post_rate": post, "near_baseline": near_base},
             ds_sources=f"tennessee_eastman_process/INTERNAL_labels_DO_NOT_SHARE_WITH_LLM/fault_onset_flag_rates.csv; {SRC['tep_rieth']}",
             domain=SRC["tep_dv"], ref_action="reserve_event", injection="reserved (faulty run); never a reference")


# --------------------------------------------------------------------------------------------------- main
DISPATCH = {"etth1": eval_etth1, "household_electric_power": eval_household, "penmanshiel_wt08": eval_penmanshiel,
            "bdg2": eval_bdg2_pilot, "smart_factory_iot": eval_sf_pilot}


def main():
    queues = load_queues()
    events = pd.read_csv(ROOT / SRC["registry"])
    onset = pd.read_csv(SCREEN / "tennessee_eastman_process/INTERNAL_labels_DO_NOT_SHARE_WITH_LLM/fault_onset_flag_rates.csv")
    aq = json.loads((EVID / "air_quality_row_count.json").read_text())
    book = Book()
    for (dataset, job), q in queues.groupby(["dataset", "job"], sort=True):
        print(f"[{dataset}/{job}] {len(q)} items", flush=True)
        tep_faulty = dataset == "tennessee_eastman_process" and job.startswith("faulty")
        F = None if tep_faulty else job_flags(dataset, job)
        needs_data = not tep_faulty
        view = JobView(load_job(dataset, job)) if needs_data else None
        ev = events[(events["dataset"] == dataset) & (events["job"].isin([job, "*"]))]
        for _, it in q.iterrows():
            cat, rule = it["category"], str(it["rule"])
            if cat == "documented_process_event":
                if tep_faulty:
                    book.add(it, "documented_process_event", "high",
                             f"Documented simulated fault onset (registry {rule.split(':', 1)[1]}): faulty run interval "
                             f"from the documented onset (3420 s training / 28620 s testing, 1-sample margin) to run end. "
                             f"Faulty runs are never references and never sensor-corruption ground truth.",
                             ds_sources=f"{SRC['registry']}; {SRC['tep_rieth']}", ref_action="reserve_event",
                             uncertainties="Publisher does not state whether the fault acts from sample 20/160 or 21/161; +/-1 sample reserved.",
                             injection="reserved_for_separate_event_evaluation")
                else:
                    eval_event(book, it, F, ev, onset)
            elif dataset == "tennessee_eastman_process" and (tep_faulty or cat != "statistical_candidate"):
                eval_tep(book, it, onset)
            elif cat == "statistical_candidate":
                eval_statistical(book, it, F, view, ev)
            elif pd.isna(it["n_observations"]) or (it["n_observations"] == 0 and str(it["channels"]) in ("*", "nan")):
                eval_question(book, it, aq)
            elif dataset == "metropt3":
                eval_metropt(book, it, F, view, ev)
            elif dataset == "batadal":
                eval_batadal(book, it, F, view, ev)
            elif dataset in DISPATCH:
                DISPATCH[dataset](book, it, F, view)
            else:
                eval_generic_uncertain(book, it, item_flags(F, it))
        del view
    out = pd.DataFrame(book.rows)
    out.to_csv(P4 / "decisions_from_queues.csv", index=False)
    pd.DataFrame(book.actions).to_csv(P4 / "interval_actions.csv", index=False)
    pd.DataFrame(book.stat_evidence).to_parquet(P4 / "statistical_flag_evidence.parquet", index=False)
    print(out["disposition"].value_counts().to_string())
    print("cases:", len(out), "items:", out["item_id"].nunique(), "of", len(queues))


if __name__ == "__main__":
    main()
