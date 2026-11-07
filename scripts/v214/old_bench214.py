"""Old benchmark (Phase 2.10b official matrix, 1,080 trials) summary for the Phase 2.14 extension: success by stratum for the frozen controllers
(c10b_m0, ours210), the best post-hoc controller r1_m3h on the full matrix (this phase completes it), and the side-contact-filter variant on the
face strata (stopped for futility), paired against r1_m3h on the overlapping valid trials. -> results/phase_2_14/old_bench.json
  python scripts/v214/old_bench214.py"""
import glob, json
from math import comb
from pathlib import Path

import numpy as np

M = json.load(open("docs/cross_effector_wm_2_11/MANIFEST_210B_official.json")); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}


def load(ctrl):
    return {Path(f).stem: json.loads(Path(f).read_text()) for f in glob.glob(f"results/oplay210b/eval/{ctrl}/official_t600/*.json")}


def strata(t):
    return [("all",), (t["family"], t.get("stratum")), ("nfix", t.get("n_fix"))]


def summary(R):
    V = {i: r for i, r in R.items() if not r.get("invalid_start") and i in T}; by = {}
    for i, r in V.items():
        for s in strata(T[i]):
            k = " ".join(str(x) for x in s if x is not None); d = by.setdefault(k, [0, 0]); d[0] += int(r["success"]); d[1] += 1
    return dict(recorded=len(R), valid=len(V), **{k: dict(k=v[0], n=v[1], rate=round(v[0] / v[1], 4)) for k, v in by.items()})


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c); return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def main():
    out = dict(controllers={}, paired={})
    R = {c: load(c) for c in ("c10b_m0", "ours210", "r1_m3h", "r1_m3h__side")}
    for c, rr in R.items():
        if rr:
            out["controllers"][c] = summary(rr)
    a, b = R["r1_m3h__side"], R["r1_m3h"]; ids = [i for i in a if i in b and not a[i]["invalid_start"] and not b[i]["invalid_start"]]
    if ids:
        d = np.array([float(a[i]["success"]) - float(b[i]["success"]) for i in ids]); rng = np.random.default_rng(0); ctx = np.array([T[i]["id"].rsplit("_", 2)[0] for i in ids]); ug = sorted(set(ctx)); idx = {g: np.where(ctx == g)[0] for g in ug}; bs = []
        for _ in range(4000):
            pick = rng.choice(len(ug), len(ug)); bs.append(np.concatenate([d[idx[ug[j]]] for j in pick]).mean())
        bb = sum(a[i]["success"] and not b[i]["success"] for i in ids); cc = sum(b[i]["success"] and not a[i]["success"] for i in ids)
        out["paired"]["r1_m3h__side-r1_m3h"] = dict(n=len(ids), delta_pp=[round(100 * float(d.mean()), 2), round(100 * float(np.percentile(bs, 2.5)), 2), round(100 * float(np.percentile(bs, 97.5)), 2)], discordant=[bb, cc], mcnemar_p=round(mcnemar(bb, cc), 4), rates=[round(float(np.mean([a[i]["success"] for i in ids])), 4), round(float(np.mean([b[i]["success"] for i in ids])), 4)])
    Path("results/phase_2_14/old_bench.json").write_text(json.dumps(out, indent=1))
    for c, s in out["controllers"].items():
        print(c, "valid", s["valid"], "all", s["all"], "face", s.get("reorientation face"), "repose face", s.get("repose face"))
    print("paired", out["paired"])


if __name__ == "__main__":
    main()
