"""RQ5: net effect of the fixtures on identical tasks. Each trial with 1-2 fixtures is paired with the same trial with the boxes removed
(make_nofix.py). Per controller: helped (success only with fixtures), obstructed (success only without), both, neither; by family, fixture count, fixture
type and arrangement; paired difference with a 95 % bootstrap over target objects. Also how much of each successful fixture trial had object-fixture contact.
  python scripts/v210/fixture_pairs210.py --manifest dev --ctrl base29 twmf [--json out]"""
import argparse, json, sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, "scripts/v210")
from summary import boot, load  # noqa: E402


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--manifest", default="dev"); ap.add_argument("--ctrl", nargs="+", required=True); ap.add_argument("--json"); a = ap.parse_args()
    M = json.loads(Path(f"docs/cross_effector_wm_2_10/MANIFEST_{a.manifest}.json").read_text()); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}; out = {}
    for c in a.ctrl:
        W = load("results/oplay210/eval", c, a.manifest); N = load("results/oplay210/eval", c, a.manifest + "_nofix"); G = defaultdict(lambda: defaultdict(int)); P = defaultdict(list); used = []
        for i, r in W.items():
            j = i + "_nf"
            if j not in N or r["invalid_start"] or N[j]["invalid_start"]:
                continue
            t = T[i]; kinds = "+".join(sorted(b["type"] for b in t["boxes"])); arr = "single" if t["n_fix"] == 1 else "double"; s, s0 = int(r["success"]), int(N[j]["success"]); cls = {(1, 0): "helped", (0, 1): "obstructed", (1, 1): "both", (0, 0): "neither"}[(s, s0)]
            fx_share = float(np.mean([x.get("step") is not None for x in r["log"]["F"]]))
            for key in ("all", r["family"], arr, kinds, f"{r['family']}|{arr}"):
                G[key][cls] += 1; P[key].append((r["asset"], s, s0))
            used.append(dict(id=i, cls=cls, family=r["family"], kinds=kinds, fixture_contact_share=round(fx_share, 3)))
        out[c] = {k: dict(dict(v), n=sum(v.values()), diff=boot(P[k])[0], ci=boot(P[k])[1]) for k, v in G.items()}; out[c]["_pairs"] = used
        for k in ("all", "reorientation", "reposition", "repose", "single", "double"):
            if k in out[c]:
                v = out[c][k]; print(f"{c:8s} {k:14s} n={v['n']:3d} helped={v.get('helped', 0):3d} obstructed={v.get('obstructed', 0):3d} both={v.get('both', 0):3d} neither={v.get('neither', 0):3d} with-without={100 * v['diff']:+.1f} [{100 * v['ci'][0]:+.0f},{100 * v['ci'][1]:+.0f}]")
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
