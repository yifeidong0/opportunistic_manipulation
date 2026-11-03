"""Legacy-benchmark development check (DECISIONS 22): base29 vs world-model variants on the Phase 2.8 step cells of the 21 training objects at reserve
starts 16-17, paired on trials every controller finished. python scripts/v210/legdev_summary.py"""
import glob, json, sys
from collections import defaultdict
sys.path.insert(0, "scripts/v210")
from summary import boot
R = defaultdict(dict)
for f in glob.glob("results/oplay210/legacy_dev/*/*/*/eval.json"):
    p = f.split("/"); c, o = p[3], p[4]; d = json.load(open(f))
    for t in d["trials"]:
        R[c][(o, t["k"], t["goal"])] = t
ids = set.intersection(*[set(v) for v in R.values()]); ids = [k for k in ids if not any(R[c][k]["invalid_start"] for c in R)]
for c, v in R.items():
    s = sum(v[k]["success30"] for k in ids); line = f"{c:8s} {s}/{len(ids)} " + str({g: sum(v[k]['success30'] for k in ids if k[2] == g) for g in ('yaw90', 'yaw180', 'reorient')})
    if c != "base29" and "base29" in R:
        est, ci = boot([(k[0], int(v[k]["success30"]), int(R["base29"][k]["success30"])) for k in ids]); line += f"  vs base29 {100 * est:+.1f} [{100 * ci[0]:+.0f},{100 * ci[1]:+.0f}]"
    print(line)
