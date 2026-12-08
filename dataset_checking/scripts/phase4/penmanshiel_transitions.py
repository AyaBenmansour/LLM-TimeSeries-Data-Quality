"""Phase 4 evidence: cross-sensor behaviour at the Penmanshiel WT08 export-regime transitions.

For each transition (2018-04-05 14:00, 2018-04-21 07:00, 2018-05-16 11:00) and every channel:
median over 7 days before/after (excluding the 6 h around the switch), ratio, and fraction of values on the
1/600 grid (hourly mean of six 0.01-resolution 10-min values). Also tests the same statistics at matched
non-transition dates (placebo) so that ordinary weekly variability is visible. Read-only.
Output: results/phase4/evidence/penmanshiel_transitions.csv and .json
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/phase4/evidence"
df = pd.read_parquet(ROOT / "Datasets/penmanshiel_wt08/dataset/penmanshiel_hourly_wt08.parquet")
df["datetime"] = pd.to_datetime(df["datetime"])
df = df.set_index("datetime")
chans = [c for c in df.columns]
TRANS = {"T1_A_to_B": "2018-04-05 14:00", "T2_B_to_A": "2018-04-21 07:00", "T3_A_to_B": "2018-05-16 11:00"}
PLACEBO = {"P1": "2017-04-05 14:00", "P2": "2017-10-10 12:00", "P3": "2018-09-01 12:00", "P4": "2019-03-01 12:00"}


def on_grid(x):
    x = x.dropna().values
    return float(np.mean(np.abs(x * 600 - np.round(x * 600)) < 1e-6)) if len(x) else np.nan


rows = []
for name, t in {**TRANS, **PLACEBO}.items():
    t = pd.Timestamp(t)
    pre = df.loc[t - pd.Timedelta("7D"): t - pd.Timedelta("3h")]
    post = df.loc[t + pd.Timedelta("3h"): t + pd.Timedelta("7D")]
    for c in chans:
        a, b = pre[c].median(), post[c].median()
        ratio = b / a if a not in (0, np.nan) and abs(a) > 1e-9 else np.nan
        rows.append({"point": name, "time": str(t), "is_transition": name.startswith("T"), "channel": c,
                     "median_before": a, "median_after": b, "ratio_after_before": ratio,
                     "grid600_share_before": on_grid(pre[c]), "grid600_share_after": on_grid(post[c])})
r = pd.DataFrame(rows)
r.to_csv(OUT / "penmanshiel_transitions.csv", index=False)
# per point: how many channels change level by >= 1.5x (or <= 1/1.5), and does the 1/600 grid flip
summ = {}
for name, g in r.groupby("point"):
    big = g[(g.ratio_after_before.abs() >= 1.5) | (g.ratio_after_before.abs() <= 1 / 1.5)]
    summ[name] = {"time": g.time.iloc[0], "n_channels": int(len(g)),
                  "n_level_change_ge_1_5x": int(len(big)),
                  "channels_level_change": {k: round(float(v), 3) for k, v in zip(big.channel, big.ratio_after_before)},
                  "median_grid600_share_before": float(g.grid600_share_before.median()),
                  "median_grid600_share_after": float(g.grid600_share_after.median())}
(OUT / "penmanshiel_transitions.json").write_text(json.dumps(summ, indent=1))
for k, v in summ.items():
    print(k, v["time"], v["n_level_change_ge_1_5x"], round(v["median_grid600_share_before"], 3),
          round(v["median_grid600_share_after"], 3))
    print("   ", list(v["channels_level_change"].items())[:14])
