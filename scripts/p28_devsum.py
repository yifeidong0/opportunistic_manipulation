"""Summary of dev cells: python scripts/p28_devsum.py name1 name2 ...  (grp may be dev or final)"""
import json, glob, collections, sys
import numpy as np
for name in sys.argv[1:]:
    G = collections.defaultdict(lambda: [0, 0]); O = collections.defaultdict(lambda: [0, 0]); T = collections.defaultdict(lambda: [0, 0]); R = collections.Counter(); best = collections.defaultdict(list); pm = []; nc = 0; inv = 0
    fs = glob.glob(f"results/oplay28/{name}/*/*/eval.json") if "/" in name else glob.glob(f"results/oplay28/dev/{name}/*/*/eval.json")
    for f in fs:
        d = json.load(open(f)); o, e = f.split("/")[-3:-1]; pm.append(d["summary"]["mean_plan_ms"]); nc += d["summary"]["no_contact_success"]; inv += d["summary"]["invalid"]
        for t in d["trials"]:
            if t["invalid_start"]:
                continue
            s = bool(t["success30"]); G[t["goal"]][0] += s; G[t["goal"]][1] += 1; O[o][0] += s; O[o][1] += 1; T[e][0] += s; T[e][1] += 1; R[t["reason"]] += 1; best[t["goal"]].append(t["th_best_deg"])
    K = sum(v[0] for v in G.values()); N = sum(v[1] for v in G.values())
    print(f"{name}: {K}/{N} ({100 * K / max(1, N):.0f} %) cells {len(fs)} plan {np.mean(pm) if pm else 0:.0f} ms no_contact {nc} invalid {inv} reasons {dict(R)}")
    print("   goals", {k: f"{v[0]}/{v[1]} best~{np.median(best[k]):.0f}" for k, v in sorted(G.items())}); print("   objects", {k[:14]: f"{v[0]}/{v[1]}" for k, v in sorted(O.items())}); print("   tools", {k[4:12]: f"{v[0]}/{v[1]}" for k, v in sorted(T.items())})
