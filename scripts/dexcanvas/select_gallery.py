"""Pick N diverse DexCanvas trajectories for the replay gallery from results/dexcanvas/scan_inhand.csv.
Preference 1: low lift (tiers < 3 cm, < 8 cm, rest). Preference 2: in-hand manipulation. Each trajectory gets the type whose feature is
most extreme relative to the dataset: rotate (object rotation relative to the wrist while >= 2 fingers hold it), slide (object translation
relative to the wrist while held), gait (debounced finger-contact changes), roll (low lift, large world rotation with displacement on the
table), push-turn (low lift, world rotation, little in-hand motion). Greedy round-robin over types, balancing object categories.
  python scripts/dexcanvas/select_gallery.py --n 100 --out results/dexcanvas/gallery/selection.json"""
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=100); ap.add_argument("--out", required=True); a = ap.parse_args()
d = pd.read_csv("results/dexcanvas/scan_inhand.csv", dtype={"shard": str, "label": str})
pr = lambda c: d[c].rank(pct=True)
d["s_rotate"], d["s_slide"], d["s_gait"] = pr("rot_hand_total_deg"), pr("slide_hand_m"), pr("gait_changes")
low = d.lift_m < 0.08
d["s_roll"] = np.where(low & (d.dxy_world_m > 0.03), pr("rot_world_total_deg") * 1.05, 0.0)
d["s_pushturn"] = np.where(low & (d.rot_world_net_deg > 30), pr("rot_world_net_deg"), 0.0)
types = ["rotate", "slide", "gait", "roll", "pushturn"]
S = d[["s_" + t for t in types]].to_numpy()
d["type"] = [types[i] for i in S.argmax(1)]; d["score"] = S.max(1)
d["tier"] = np.select([d.lift_m < 0.03, d.lift_m < 0.08], [0, 1], 2)
d = d.sort_values(["tier", "score"], ascending=[True, False])
buckets = {t: d[d.type == t].to_dict("records") for t in types}
sel, cat_n, used = [], {}, set(); CAP = int(np.ceil(a.n / 5))
while len(sel) < a.n and any(buckets.values()):
    for t in types:
        if len(sel) >= a.n or not buckets[t]:
            continue
        b = [r for r in buckets[t] if cat_n.get(r["category"], 0) < CAP]; buckets[t] = b      # at most CAP clips per object category
        if not b:
            continue
        best_tier = min(r["tier"] for r in b)
        pool = [r for r in b if r["tier"] == best_tier][:40]
        r = min(pool, key=lambda r: (cat_n.get(r["category"], 0), -r["score"]))
        b.remove(r)
        if r["traj"] in used:
            continue
        used.add(r["traj"]); cat_n[r["category"]] = cat_n.get(r["category"], 0) + 1
        r["rank"] = len(sel); sel.append({k: (v.item() if hasattr(v, "item") else v) for k, v in r.items()})
Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text(json.dumps(sel, indent=1))
s = pd.DataFrame(sel)
print(len(s)); print(s.type.value_counts().to_dict()); print(s.category.value_counts().to_dict()); print(s.tier.value_counts().to_dict())
print(s.groupby("type")[["lift_m", "rot_hand_total_deg", "slide_hand_m", "gait_changes", "rot_world_net_deg"]].median().round(3))
