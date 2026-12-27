"""Phase 4 evidence for the BDG2 fleet questions (read-only).

1. Long exact constants (held, >= 12 h): value composition per meter type (zero vs non-zero), month profile of
   zero runs, and a stale-value test for non-zero runs based on each meter's own repeat behaviour.
2. All-empty meters: metadata vs raw vs cleaned.
3. Weather negative precipitation: value inventory vs the NOAA ISD-Lite convention (trace = -1).
4. kaggle.csv: value ratio kaggle/raw per site and meter code vs the BDG2 wiki unit table.
5. DST signature of missing meter hours.
6. A recommended, stratified injection subset of the 583 meters meeting the pilot thresholds.
Outputs in results/phase4/evidence/ and results/phase4/bdg2_recommended_injection_subset.csv
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "Datasets/bdg2/data/building-data-genome-project-2/data"
FULL = ROOT / "results/screening/bdg2_full"
OUT = ROOT / "results/phase4/evidence"
OUT.mkdir(parents=True, exist_ok=True)
TYPES = ["electricity", "chilledwater", "steam", "hotwater", "gas", "water", "irrigation", "solar"]
res = {}

# ---------------------------------------------------------------- 1. constants
flags = pd.read_parquet(FULL / "candidate_flags.parquet")
const = flags[flags["rule"] == "long_exact_constant"].copy()
rows = []
for t in TYPES:
    raw = pd.read_csv(BASE / f"meters/raw/{t}.csv")
    ts = pd.to_datetime(raw["timestamp"])
    cl = pd.read_csv(BASE / f"meters/cleaned/{t}_cleaned.csv")
    c = const[const["meter_type"] == t]
    # per-meter probability that an hour repeats the previous hour exactly (whole record, non-zero values only)
    vals = raw.drop(columns="timestamp")
    nz = vals.where(vals != 0)
    rep = (nz.diff() == 0).sum() / nz.diff().notna().sum().replace(0, np.nan)
    for r in c.itertuples(index=False):
        v = vals[r.channel].iloc[r.start_pos]
        seg_cl = cl[r.channel].iloc[r.start_pos:r.end_pos + 1] if r.channel in cl else pd.Series(dtype=float)
        p = rep.get(r.channel, np.nan)
        n = int(r.n_observations)
        rows.append({"meter_type": t, "meter_id": r.channel, "start_time": r.start_time, "end_time": r.end_time,
                     "n_hours": n, "value": float(v), "is_zero": bool(v == 0),
                     "month": int(ts.iloc[r.start_pos].month),
                     "meter_nonzero_repeat_prob": float(p) if pd.notna(p) else None,
                     # expected number of such runs by chance under independent repeats (only meaningful for v != 0)
                     "chance_runs_expected": float(17544 * p ** (n - 1)) if pd.notna(p) and v != 0 else None,
                     "publisher_cleaned_masked_share": float(seg_cl.isna().mean()) if len(seg_cl) else None})
    print(t, len(c), flush=True)
cr = pd.DataFrame(rows)
cr["nonzero_stale_signature"] = (~cr["is_zero"]) & (cr["chance_runs_expected"].fillna(1) < 0.01)
cr.to_parquet(OUT / "bdg2_constant_runs_composition.parquet", index=False)
summ = {}
for t, g in cr.groupby("meter_type"):
    z = g[g.is_zero]
    summ[t] = {"runs": int(len(g)), "hours": int(g.n_hours.sum()),
               "zero_runs": int(len(z)), "zero_hours": int(z.n_hours.sum()),
               "nonzero_runs": int((~g.is_zero).sum()), "nonzero_hours": int(g.loc[~g.is_zero, "n_hours"].sum()),
               "nonzero_runs_with_stale_signature": int(g.nonzero_stale_signature.sum()),
               "nonzero_hours_with_stale_signature": int(g.loc[g.nonzero_stale_signature, "n_hours"].sum()),
               "zero_hours_by_month": {int(k): int(v) for k, v in z.groupby("month").n_hours.sum().items()},
               "publisher_masked_share_zero_runs": round(float((z.n_hours * z.publisher_cleaned_masked_share.fillna(0)).sum() / max(z.n_hours.sum(), 1)), 3),
               "publisher_masked_share_nonzero_runs": round(float((g.loc[~g.is_zero, "n_hours"] * g.loc[~g.is_zero, "publisher_cleaned_masked_share"].fillna(0)).sum() / max(g.loc[~g.is_zero, "n_hours"].sum(), 1)), 3)}
res["constants"] = summ

# ---------------------------------------------------------------- 2. empty meters
md = pd.read_csv(BASE / "metadata/metadata.csv")
ms = pd.read_csv(FULL / "meter_summary.csv")
empty = ms[ms["n_observed"] == 0][["meter_type", "meter_id", "cleaned_n_observed", "metadata_meter_flag_yes", "site_id"]]
res["empty_meters"] = {"n": int(len(empty)), "all_cleaned_also_empty": bool((empty["cleaned_n_observed"] == 0).all()),
                       "metadata_flag_yes": int(empty["metadata_meter_flag_yes"].sum()),
                       "by_site": empty.groupby("site_id").size().to_dict(),
                       "by_type": empty.groupby("meter_type").size().to_dict()}
empty.to_csv(OUT / "bdg2_empty_meters.csv", index=False)

# ---------------------------------------------------------------- 3. weather negatives
w = pd.read_csv(BASE / "weather/weather.csv")
neg = {}
for c in ["precipDepth1HR", "precipDepth6HR"]:
    v = w[c]
    neg[c] = {"n_negative": int((v < 0).sum()), "negative_values": {str(k): int(n) for k, n in v[v < 0].value_counts().items()},
              "sites_with_negative": sorted(w.loc[v < 0, "site_id"].unique().tolist()),
              "n_positive": int((v > 0).sum()), "n_zero": int((v == 0).sum()), "min_positive": float(v[v > 0].min())}
res["weather_negative_precip"] = neg

# ---------------------------------------------------------------- 4. kaggle ratios
kg = pd.read_csv(BASE / "meters/kaggle/kaggle.csv")
kg["timestamp"] = pd.to_datetime(kg["timestamp"])
mdk = md.dropna(subset=["building_id_kaggle"])[["building_id", "building_id_kaggle", "site_id"]]
mdk["building_id_kaggle"] = mdk["building_id_kaggle"].astype(int)
code_type = {0: "electricity", 1: "chilledwater", 2: "steam", 3: "hotwater"}
ratios = []
for code, t in code_type.items():
    raw = pd.read_csv(BASE / f"meters/raw/{t}.csv")
    raw["timestamp"] = pd.to_datetime(raw["timestamp"])
    long = raw.melt(id_vars="timestamp", var_name="building_id", value_name="raw")
    k = kg[kg["meter"] == code].merge(mdk, left_on="building_id", right_on="building_id_kaggle", suffixes=("_k", ""))
    k = k.merge(long, on=["timestamp", "building_id"], how="inner")
    k = k[(k["raw"] > 0) & (k["meter_reading"] > 0)]
    k["ratio"] = k["meter_reading"] / k["raw"]
    for s, g in k.groupby("site_id"):
        ratios.append({"meter_code": code, "meter_type": t, "site_id": s, "n_pairs": int(len(g)),
                       "median_ratio_kaggle_over_raw": round(float(g["ratio"].median()), 5),
                       "share_ratio_within_0_1pct_of_median": round(float((abs(g["ratio"] / g["ratio"].median() - 1) < 0.001).mean()), 3)})
kr = pd.DataFrame(ratios)
kr.to_csv(OUT / "bdg2_kaggle_unit_ratios.csv", index=False)
res["kaggle_ratio_rows"] = int(len(kr))

# ---------------------------------------------------------------- 5. DST signature of missing hours
miss = flags[flags["rule"] == "missing_value_empty"]
dst_hours = ["2016-03-13 02:00:00", "2017-03-12 02:00:00"]
m1 = miss[miss["start_time"].isin(dst_hours) & (miss["n_observations"] == 1)]
res["dst_spring_forward_single_hour_missing"] = {"n_meter_hours": int(len(m1)),
                                                  "n_meters": int(m1["channel"].nunique()),
                                                  "sites": sorted(set(m1["channel"].str.split("_").str[0]))}

# ---------------------------------------------------------------- 6. recommended subset
inj = pd.read_csv(FULL / "injection_suitability.csv")
pool = inj[inj["meets_pilot_thresholds"]].copy()
sw = pd.read_csv(FULL / "weather/site_weather_summary.csv")
sw["weather_grid_completeness"] = 1 - sw["n_grid_hours_missing"] / sw["n_grid_hours"]
sw["airtemp_completeness"] = 1 - sw["airTemperature__n_missing"] / sw["n_grid_hours"]
pool = pool.merge(sw[["site_id", "weather_grid_completeness", "airtemp_completeness"]], on="site_id", how="left")
pool["weather_ok"] = (pool["airtemp_completeness"] >= 0.99)
quota = {"electricity": 48, "chilledwater": 16, "steam": 12, "water": 8, "gas": 5, "hotwater": 2}
sel = []
for t, q in quota.items():
    g = pool[pool["meter_type"] == t].sort_values(["weather_ok", "rank_within_type"], ascending=[False, True])
    picked, seen_site_use = [], {}
    # round-robin over sites, preferring an unseen primary use within the site, until the quota is met
    sites = list(dict.fromkeys(g["site_id"]))
    while len(picked) < min(q, len(g)):
        progressed = False
        for s in sites:
            cand = g[(g["site_id"] == s) & (~g["meter_id"].isin([p["meter_id"] for p in picked]))]
            if not len(cand) or len(picked) >= q:
                continue
            used = seen_site_use.setdefault(s, set())
            fresh = cand[~cand["primaryspaceusage"].isin(used)]
            row = (fresh if len(fresh) else cand).iloc[0]
            used.add(row["primaryspaceusage"])
            picked.append(row.to_dict())
            progressed = True
        if not progressed:
            break
    sel += picked
sub = pd.DataFrame(sel)
sub["selection_rule"] = ("meets pilot thresholds; per-type quota; round-robin over sites; prefer unseen primary use per "
                         "site; prefer sites with >= 99% air-temperature completeness; then provisional rank")
sub["status"] = "recommended_provisional_requires_human_approval"
sub.to_csv(ROOT / "results/phase4/bdg2_recommended_injection_subset.csv", index=False)
res["subset"] = {"n": int(len(sub)), "by_type": sub["meter_type"].value_counts().to_dict(),
                 "n_sites": int(sub["site_id"].nunique()), "by_site": sub["site_id"].value_counts().to_dict(),
                 "n_primary_uses": int(sub["primaryspaceusage"].nunique()),
                 "weather_ok_share": round(float(sub["weather_ok"].mean()), 3),
                 "pool_by_type": pool["meter_type"].value_counts().to_dict(),
                 "pool_sites": int(pool["site_id"].nunique())}
(OUT / "bdg2_phase4_evidence.json").write_text(json.dumps(res, indent=1, default=str))
print(json.dumps(res, indent=1, default=str)[:6000])
