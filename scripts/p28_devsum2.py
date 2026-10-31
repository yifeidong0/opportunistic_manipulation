"""Held-success view of dev runs: a success counts as held when the error is still within 30 deg at the end of the 12-tick hold after success."""
import json, glob, collections, sys
for name in sys.argv[1:]:
    G = collections.defaultdict(lambda: [0, 0, 0])
    for f in glob.glob(f"results/oplay28/dev/{name}/*/*/eval.json"):
        for t in json.load(open(f))["trials"]:
            if t["invalid_start"]:
                continue
            for k in (t["goal"], "all"):
                G[k][0] += bool(t["success30"]); G[k][1] += bool(t["success30"] and t["th_final_deg"] <= 30); G[k][2] += 1
    print(name, {k: f"{v[0]} ok, {v[1]} held / {v[2]}" for k, v in sorted(G.items())})
