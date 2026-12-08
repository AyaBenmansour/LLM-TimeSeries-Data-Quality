"""Phase 4 evidence: are identical duplicate pairs the same point repeated at the boundary of two consecutive
subevents? Reads one cleaned file (read-only); writes results/phase4/evidence/smart_factory_dup_boundary.json."""
import json, sys
from pathlib import Path
import pandas as pd
from lxml import etree
ROOT = Path(__file__).resolve().parents[2]
XES = "{http://code.deckfour.org/xes}"; ST = "{https://cpee.org/datastream/datastream.xesext}"
inv = pd.read_csv(ROOT / "results/screening/smart_factory_iot_full/file_inventory.csv")
out = {}
for fid in sys.argv[1:]:
    p = inv.loc[inv.file == fid, "path"].iloc[0]
    rows, ev = [], -1
    for action, el in etree.iterparse(p, events=("start", "end"), huge_tree=True):
        if action == "start" and el.tag == f"{XES}event":
            ev += 1
        elif action == "end" and el.tag == f"{XES}list" and el.get("key") == "stream:point":
            ts = val = None
            for ch in el:
                ts = ts or ch.get("value") if ch.get("key") == "stream:timestamp" else ts or ch.get(f"{ST}timestamp")
                if ch.get("key") == "stream:value" or ch.get(f"{ST}value") is not None:
                    val = ch.get("value") if ch.get("key") else ch.get(f"{ST}value")
            rows.append((ev, el.get(f"{ST}system"), el.get(f"{ST}observation"), ts, val))
            el.clear()
    df = pd.DataFrame(rows, columns=["event", "system", "obs", "ts", "value"])
    df["pos"] = df.groupby(["event", "system", "obs"]).cumcount()
    df["n_in_ev"] = df.groupby(["event", "system", "obs"])["ts"].transform("size")
    d = df[df.duplicated(["system", "obs", "ts", "value"], keep=False)]
    pairs = d.groupby(["system", "obs", "ts"]).agg(events=("event", lambda s: tuple(sorted(s))),
                                                  first_pos=("pos", "min"))
    ev_diff = pairs["events"].map(lambda t: t[-1] - t[0])
    # position: last point of earlier event and first point of later event?
    def boundary(g):
        g = g.sort_values("event")
        return bool(g["pos"].iloc[0] == g["n_in_ev"].iloc[0] - 1 and g["pos"].iloc[-1] == 0)
    b = d.groupby(["system", "obs", "ts"]).apply(boundary)
    out[fid] = {"n_points": int(len(df)), "n_events": int(ev + 1), "dup_groups": int(len(pairs)),
                "groups_spanning_two_events": int((ev_diff >= 1).sum()),
                "groups_in_consecutive_events": int((ev_diff == 1).sum()),
                "groups_within_one_event": int((ev_diff == 0).sum()),
                "groups_last_point_of_event_k_equals_first_point_of_event_k_plus_1": int(b.sum())}
    print(fid, out[fid], flush=True)
(ROOT / "results/phase4/evidence/smart_factory_dup_boundary.json").write_text(json.dumps(out, indent=2))
