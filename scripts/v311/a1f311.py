"""Phase 3.11 POST-HOC diagnostic A1-F (ITERATION_311.md, registered 2026-11-18 15:35): on the 134 FINAL311 scenes of A1F_ids.json, paired
comparisons of the route-pool ablation ours311_nodp, the placebo ours311_ps312 (pool_seed 312) and the registered ours311 / anchor311 records.
Primary: ours311_nodp vs ours311_ps312 (attribution supported if >= 5 net discordant successes without more lost objects). Exact McNemar.
  python3 scripts/v311/a1f311.py -> results/phase_3_11/analysis/a1f311.json"""
import glob, json, os
from math import comb

IDS = json.load(open("docs/cross_effector_wm_3_11/A1F_ids.json"))["ids"]
SRC = dict(ours311_nodp="results/phase_3_11/eval/final_posthoc/ours311_nodp", ours311_ps312="results/phase_3_11/eval/final_posthoc/ours311_ps312",
           ours311="results/phase_3_11/eval/final/ours311", anchor311="results/phase_3_11/eval/final/anchor311")


def load(d):
    out = {}
    for i in IDS:
        f = f"{d}/{i}.json"
        if os.path.exists(f):
            r = json.load(open(f))
            if r.get("success") is not None:
                out[i] = r
    return out


def mcnemar(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, k) for k in range(min(b, c) + 1)) / 2 ** n)


R = {k: load(v) for k, v in SRC.items()}
valid = lambda r: not r.get("invalid_start")
lost = lambda r: r.get("reason") == "cube_lost"
res = dict(n_ids=len(IDS), records={k: len(v) for k, v in R.items()}, arms={}, pairs={})
for k, v in R.items():
    vv = [r for r in v.values() if valid(r)]
    res["arms"][k] = dict(valid=len(vv), success=sum(bool(r["success"]) for r in vv), lost=sum(lost(r) for r in vv))
for a, b in (("ours311_nodp", "ours311_ps312"), ("ours311_nodp", "ours311"), ("ours311_ps312", "ours311"), ("ours311_nodp", "anchor311"), ("ours311_ps312", "anchor311"), ("ours311", "anchor311")):
    ids = [i for i in IDS if i in R[a] and i in R[b] and valid(R[a][i]) and valid(R[b][i])]
    x = sum(bool(R[a][i]["success"]) for i in ids); y = sum(bool(R[b][i]["success"]) for i in ids)
    xo = sum(bool(R[a][i]["success"]) and not R[b][i]["success"] for i in ids); yo = sum(bool(R[b][i]["success"]) and not R[a][i]["success"] for i in ids)
    res["pairs"][f"{a}_vs_{b}"] = dict(n=len(ids), x=x, y=y, x_only=xo, y_only=yo, net=xo - yo, p=round(mcnemar(xo, yo), 4),
                                       lost_x=sum(lost(R[a][i]) for i in ids), lost_y=sum(lost(R[b][i]) for i in ids))
pr = res["pairs"]["ours311_nodp_vs_ours311_ps312"]
done = all(len(R[k]) == len(IDS) for k in ("ours311_nodp", "ours311_ps312"))
res["complete"] = done
res["verdict"] = (None if not done else ("supported" if pr["net"] >= 5 and pr["lost_x"] <= pr["lost_y"] else ("not supported" if pr["net"] <= 4 else "inconclusive")))
o = "results/phase_3_11/analysis/a1f311.json"; json.dump(res, open(o + ".tmp", "w"), indent=1); os.replace(o + ".tmp", o)
print(json.dumps(res["records"])); print(json.dumps(res["arms"]))
for k, v in res["pairs"].items():
    print(k, v)
print("complete", done, "verdict", res["verdict"])
