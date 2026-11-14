"""Phase 3.9 mechanism check (no new runs): does the capability gap between a tool's chosen grasp and the trial's drawn grasp (GRASP_OPT_39.json
detail, training-object states only) predict where the optimized grasp changes the outcome? Pairs: ours38b_s (drawn grasp) vs ours39 / hyb39_gopt
(chosen grasp) on DEV39 and LOCKED39 seed 0 ("both" = these two), per trial; bins by capability gap; LOCKED39 seed 1 (locked39_s1) reported
separately as a check of the post-hoc seed-0 analysis.
  python scripts/v39/capgain39.py [--json results/phase_3_9/analysis/capgain39.json]"""
import argparse, json, os
from math import comb
from pathlib import Path

EV = Path("results/phase_3_9/eval"); G = json.load(open("docs/cross_effector_wm_3_9/GRASP_OPT_39.json"))
CAP = {r["grasp"]: r["capability"] for t in G["detail"].values() for r in t["ranking"]}


def mcnemar(w, l):
    n = w + l
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--json", default=None); x = ap.parse_args(); rows = []
    for st, ctrl in (("dev39", "hyb39_gopt"), ("locked39", "ours39"), ("locked39_s1", "ours39")):
        for f in (EV / st / "ours38b_s").glob("*.json"):
            a = json.loads(f.read_text()); g = EV / st / ctrl / f.name
            if not g.exists():
                continue
            b = json.loads(g.read_text())
            if a["grasp_id"] not in CAP or b["grasp_id"] not in CAP:
                continue
            rows.append(dict(set=st, id=a["id"], cap_drawn=CAP[a["grasp_id"]], cap_opt=CAP[b["grasp_id"]], gap=CAP[b["grasp_id"]] - CAP[a["grasp_id"]], same=a["grasp_id"] == b["grasp_id"], a=bool(a["success"]), b=bool(b["success"])))
    out = dict(n=len(rows), bins=[])
    edges = [(-1, 1e-9, "same grasp (gap 0)"), (1e-9, 0.05, "gap 0–0.05"), (0.05, 0.10, "gap 0.05–0.10"), (0.10, 0.20, "gap 0.10–0.20"), (0.20, 9, "gap ≥ 0.20")]
    for st in ("dev39", "locked39", "both", "locked39_s1"):
        R = [r for r in rows if (st == "both" and r["set"] != "locked39_s1") or r["set"] == st]
        for lo, hi, name in edges:
            S = [r for r in R if (r["same"] if lo < 0 else (not r["same"] and lo <= r["gap"] < hi))]
            w = sum(r["b"] and not r["a"] for r in S); l = sum(r["a"] and not r["b"] for r in S)
            o = dict(set=st, bin=name, n=len(S), drawn=sum(r["a"] for r in S), opt=sum(r["b"] for r in S), wins=w, losses=l, p=mcnemar(w, l)); out["bins"].append(o)
            print(f"{st:8s} {name:20s} n={o['n']:3d} drawn {o['drawn']:3d} opt {o['opt']:3d} wins/losses {w:2d}/{l:2d} p={o['p']:.3g}")
    # rank correlation of the gap with the paired outcome change (−1, 0, +1) over trials with different grasps
    import numpy as np
    from scipy.stats import spearmanr
    for st in ("dev39", "locked39", "both", "locked39_s1"):
        R = [r for r in rows if ((st == "both" and r["set"] != "locked39_s1") or r["set"] == st) and not r["same"]]
        rho, p = spearmanr([r["gap"] for r in R], [int(r["b"]) - int(r["a"]) for r in R]); out[f"spearman_{st}"] = dict(n=len(R), rho=float(rho), p=float(p))
        print(f"{st:8s} Spearman(gap, outcome change) over {len(R)} trials with different grasps: rho {rho:+.3f}, p {p:.3g}")
    if x.json:
        p = Path(x.json); tmp = p.with_suffix(".tmp"); tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, p)


if __name__ == "__main__":
    main()
