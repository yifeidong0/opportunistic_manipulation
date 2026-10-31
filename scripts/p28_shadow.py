"""Shadow diagnostics: learned choice vs simulated outcome of every candidate, and how far a 1.5 mm path offset changes the outcome."""
import json, glob, sys, collections
import numpy as np
for name in sys.argv[1:]:
    R = collections.defaultdict(list); S = collections.defaultdict(list)
    for f in glob.glob(f"results/oplay28/dev/{name}/*/*/eval.json") + glob.glob(f"results/oplay28/dev/{name}/*/*/partial.json"):
        for t in json.load(open(f))["trials"]:
            for d in (t["stats"] or {}).get("shadow", []):
                e = np.array(d["end"]); J = np.array(d["J"]); Jo = np.array(d["J_o"]); th = d["th"]; n = len(e)
                if n < 4:
                    continue
                p = int(np.argmin(J)); po = int(np.argmin(e)); R["regret"].append(e[p] - e.min()); R["random"].append(e.mean() - e.min()); R["gain_best"].append(th - e.min()); R["gain_pick"].append(th - e[p]); R["gain_mean"].append(th - e.mean()); R["pick_is_top3"].append(e[p] <= np.sort(e)[2]); R["pick_oracleJ_top3"].append(Jo[p] <= np.sort(Jo)[2])
                for s, g in zip(d["src"], th - e):
                    S[s].append(g)
                if d.get("end2"):
                    e2 = np.array(d["end2"]); R["jit_abs"].append(np.abs(e2 - e).mean()); p2 = int(np.argmin(e2)); R["jit_regret"].append(e[p2] - e.min()); R["jit_rank_corr"].append(np.corrcoef(np.argsort(np.argsort(e)), np.argsort(np.argsort(e2)))[0, 1])
    print(name, "decisions", len(R["regret"])); print({k: round(float(np.nanmean(v)), 2) for k, v in R.items()}); print("gain by source", {k: (round(float(np.mean(v)), 1), len(v)) for k, v in S.items()})
