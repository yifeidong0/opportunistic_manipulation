"""Phase 2.5 effector split: 50 YCB effectors (40 train / 10 test) chosen from the usable effector library by hull statistics only.
Near-duplicates (same hull family, extents within 5 %, volume within 7.5 %) are dropped keeping the larger one; if more than 50 remain the
smallest members of the largest family are dropped. Test set = 10, family-stratified; the five Phase 2.2–2.4 held-out effectors stay in the
test set so earlier numbers remain comparable. Writes configs/oplay/split_2_5.json."""
import json, collections, numpy as np
from pathlib import Path
L = json.load(open("configs/oplay/effector_library.json")); us = {a: e for a, e in L.items() if e.get("usable")}
keep, drops = [], []
for a, e in sorted(us.items(), key=lambda kv: -kv[1]["hull_volume_cm3"]):
    ext = np.array(e["extents"]); v = e["hull_volume_cm3"]
    dup = [k for k in keep if us[k]["family"] == e["family"] and np.all(np.abs(np.array(us[k]["extents"]) - ext) / np.maximum(ext, 1e-3) < 0.05) and abs(us[k]["hull_volume_cm3"] - v) / v < 0.075]
    (drops if dup else keep).append((a, dup[0]) if dup else a)
while len(keep) > 50:
    fam = collections.Counter(us[k]["family"] for k in keep).most_common(1)[0][0]
    victim = min((k for k in keep if us[k]["family"] == fam), key=lambda k: us[k]["hull_volume_cm3"]); keep.remove(victim); drops.append((victim, "family cap"))
fams = collections.Counter(us[k]["family"] for k in keep)
OLD_TEST = ["009_gelatin_box", "057_racquetball", "043_phillips_screwdriver", "007_tuna_fish_can", "037_scissors"]
rng = np.random.default_rng(25); test = []
quota = {f: int(round(10 * n / len(keep))) for f, n in fams.items()}
while sum(quota.values()) > 10: quota[max(quota, key=quota.get)] -= 1
while sum(quota.values()) < 10: quota[min(quota, key=lambda f: quota[f] / fams[f])] += 1
for f, q in quota.items():
    members = [k for k in keep if us[k]["family"] == f]; chosen = [k for k in members if k in OLD_TEST][:q]
    rest = [k for k in members if k not in chosen]; rng.shuffle(rest); chosen += rest[: q - len(chosen)]; test += chosen
train = [k for k in keep if k not in test]
out = dict(n=len(keep), train=sorted(train), test=sorted(test), families={k: us[k]["family"] for k in keep}, dropped=drops, quota=quota, rule=__doc__)
Path("configs/oplay/split_2_5.json").write_text(json.dumps(out, indent=1))
print(len(train), "train", len(test), "test", quota); print("test:", sorted(test)); print("dropped:", drops)
