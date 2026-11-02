"""Paired summary of development runs: python scripts/v2/devsum29.py base other [other ...]; base and others are run names under results/oplay29/dev or paths."""
import glob, json, os, sys
import numpy as np
def load(n):
    r = {}; root = n if os.path.isdir(n) else f"results/oplay29/dev/{n}"
    for f in glob.glob(root + "/*/*/*/eval.json"):
        for t in json.load(open(f))["trials"]:
            if not t["invalid_start"]:
                r[(f.split("/")[-4], t["asset"], t["tool"], t["k"], t["goal"])] = t
    return r
B = load(sys.argv[1])
for n in sys.argv[1:]:
    O = load(n); K = sorted(set(O) & set(B)); s = lambda D, g=None, grp=None: (sum(D[k]["success30"] for k in K if (g is None or k[4] == g) and (grp is None or k[0] == grp)), sum(1 for k in K if (g is None or k[4] == g) and (grp is None or k[0] == grp)))
    only_b = sum(B[k]["success30"] and not O[k]["success30"] for k in K); only_o = sum(O[k]["success30"] and not B[k]["success30"] for k in K)
    print(f"{n:18s} own {sum(t['success30'] for t in O.values())}/{len(O)} | paired {s(O)} base {s(B)} only+ {only_o} only- {only_b} | yaw90 {s(O,'yaw90')} yaw180 {s(O,'yaw180')} reorient {s(O,'reorient')} | train {s(O,None,'train')} dev {s(O,None,'exposed')} | unsafe {sum(1 for t in O.values() if t['reason'])} plan_ms {np.mean([t['plan_time_s'] for t in O.values()])*1000:.0f}")
