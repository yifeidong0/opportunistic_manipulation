"""Phase 2.15 copy of scripts/v214/old_bench214.py with --ctrls / --roots: official-matrix summary and paired contrasts for any set of controllers.
Old benchmark (Phase 2.10b official matrix, 1,080 trials) summary for the Phase 2.14 extension: success by stratum for the frozen controllers
(c10b_m0, ours210), the best post-hoc controller r1_m3h on the full matrix (this phase completes it), and the side-contact-filter variant on the
face strata (stopped for futility), paired against r1_m3h on the overlapping valid trials. -> results/phase_2_14/old_bench.json
  python scripts/v214/old_bench214.py"""
import argparse, glob, json
from math import comb
from pathlib import Path

import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("--ctrls", nargs="+", default=["c10b_m0", "ours210", "r1_m3h", "ours215c", "ours215c_nowedge", "r1_wedge", "ours215c_wedgeforce", "ours215c_pom215", "ours215c_wmonly", "ours215_w215a", "ours215_nowedge_w215a", "ours215_nograph"]); ap.add_argument("--pairs", nargs="+", default=["ours215c-r1_m3h", "ours215c-ours210", "ours215c-c10b_m0", "ours215c-ours215c_nowedge", "r1_wedge-r1_m3h", "ours215c_nowedge-r1_m3h", "ours215c-r1_wedge", "ours215c_wedgeforce-ours215c", "ours215c_wedgeforce-r1_m3h", "ours215c_pom215-ours215c", "ours215c_pom215-r1_m3h", "ours215c_wmonly-ours215c", "ours215_w215a-r1_m3h"]); ap.add_argument("--out", default="results/phase_2_15/bench.json"); a = ap.parse_args()

M = json.load(open("docs/cross_effector_wm_2_11/MANIFEST_210B_official.json")); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}


def load(ctrl):
    fs = glob.glob(f"results/phase_2_15/mpc/{ctrl}/official_t600/*.json") or glob.glob(f"results/oplay210b/eval/{ctrl}/official_t600/*.json"); return {Path(f).stem: json.loads(Path(f).read_text()) for f in fs}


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


def paired(a, b):
    ids = [i for i in a if i in b and not a[i]["invalid_start"] and not b[i]["invalid_start"]]
    if not ids:
        return None
    d = np.array([float(a[i]["success"]) - float(b[i]["success"]) for i in ids]); rng = np.random.default_rng(0); ctx = np.array([i.rsplit("_", 2)[0] for i in ids]); ug = sorted(set(ctx)); idx = {g: np.where(ctx == g)[0] for g in ug}; bs = []
    for _ in range(4000):
        pick = rng.choice(len(ug), len(ug)); bs.append(np.concatenate([d[idx[ug[j]]] for j in pick]).mean())
    bb = sum(a[i]["success"] and not b[i]["success"] for i in ids); cc = sum(b[i]["success"] and not a[i]["success"] for i in ids); row = dict(n=len(ids), delta_pp=[round(100 * float(d.mean()), 2), round(100 * float(np.percentile(bs, 2.5)), 2), round(100 * float(np.percentile(bs, 97.5)), 2)], discordant=[bb, cc], mcnemar_p=round(mcnemar(bb, cc), 4), rates=[round(float(np.mean([a[i]["success"] for i in ids])), 4), round(float(np.mean([b[i]["success"] for i in ids])), 4)])
    for name, sel in (("face", lambda t: t.get("stratum") == "face"), ("face_fixture", lambda t: t.get("stratum") == "face" and t.get("n_fix", 0) > 0), ("repose", lambda t: t["family"] == "repose"), ("fixture", lambda t: t.get("n_fix", 0) > 0), ("nofixture", lambda t: t.get("n_fix", 0) == 0)):
        S = [i for i in ids if sel(T[i])]
        if len(S) > 1:
            ds = np.array([float(a[i]["success"]) - float(b[i]["success"]) for i in S]); b2 = sum(a[i]["success"] and not b[i]["success"] for i in S); c2 = sum(b[i]["success"] and not a[i]["success"] for i in S); row[name] = dict(n=len(S), delta_pp=round(100 * float(ds.mean()), 2), discordant=[b2, c2], mcnemar_p=round(mcnemar(b2, c2), 4), rates=[round(float(np.mean([a[i]["success"] for i in S])), 4), round(float(np.mean([b[i]["success"] for i in S])), 4)])
    return row


def main():
    out = dict(controllers={}, paired={}); R = {c: load(c) for c in a.ctrls}
    for c, rr in R.items():
        if rr:
            out["controllers"][c] = summary(rr)
    for name in a.pairs:
        x, y = name.split("-")
        if R.get(x) and R.get(y):
            pr = paired(R[x], R[y])
            if pr:
                out["paired"][name] = pr
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text(json.dumps(out, indent=1))
    for c, s in out["controllers"].items():
        print(c, "valid", s["valid"], "all", s["all"], "face", s.get("reorientation face"), "repose face", s.get("repose face"))
    for k, v in out["paired"].items():
        print(k, v["n"], v["delta_pp"], v["discordant"], v["mcnemar_p"], "face", v.get("face", {}).get("delta_pp"), "repose", v.get("repose", {}).get("delta_pp"))


if __name__ == "__main__":
    main()
