"""Freeze the v2 method from development data only: the candidate in CANDIDATES.json with the most successes on training objects, ties by held count. Refuses to overwrite an existing freeze.  python scripts/v2/freeze.py"""
import glob, json
from pathlib import Path
C = json.load(open("docs/cross_object_2_8b/CANDIDATES.json")); F = Path("docs/cross_object_2_8b/FROZEN_V2.json"); assert not F.exists(), "already frozen"; R = {}
for n, c in C.items():
    k = h = t = 0; pl = None
    for f in glob.glob(f"results/oplay28b/dev/{n}/train/*/*/eval.json"):
        e = json.load(open(f)); pl = e["manifest"]["planner"]
        for x in e["trials"]:
            if not x["invalid_start"]:
                t += 1; s = bool(x["success30"]); k += s; h += s and x["th_final_deg"] <= 30
    if t >= 140:
        R[n] = (k, h, t, pl)
best = max(R, key=lambda n: (R[n][0] / R[n][2], R[n][1])); c = C[best]; F.write_text(json.dumps(dict(frozen=True, dev_run=best, policy=c["policy"], planner=R[best][3], checkpoint=c["checkpoint"], pom=c.get("pom"), selected_from={n: R[n][:3] for n in R}), indent=1)); print("frozen", best, {n: R[n][:3] for n in R})
