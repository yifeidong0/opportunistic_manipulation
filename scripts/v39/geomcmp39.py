"""Geometry sensitivity on DEV39 (RESULTS §7): the same controller on the same trials and seed with one convex hull per object (records of
§5, results/phase_3_9/eval/dev39/<ctrl>) vs the convex decomposition (results/phase_3_9/eval/dev39_decomp/<ctrl>); per controller and for the
grasp gain (hyb39_gopt vs ours38b_s) under each geometry. Strata: object hull fill from results/object_decomp/audit.json (< 0.75 strongly
concave). Exact two-sided McNemar on paired trials; only trials with both records count (PARTIAL n / 180 otherwise).
  python scripts/v39/geomcmp39.py [--json results/phase_3_9/analysis/geomcmp39.json]"""
import argparse
import json
import os
from math import comb
from pathlib import Path

EV = Path("results/phase_3_9/eval"); D = Path("docs/cross_effector_wm_3_9")
IDS = [l.strip() for l in open(D / "DEV39_ids.txt") if l.strip()]
T = {t["id"]: t for t in json.loads((D / "MANIFEST_39_full.json").read_text())["trials"]}
FILL = {r["asset"]: r["hull_fill"] for r in json.loads(Path("results/object_decomp/audit.json").read_text())["rows"]}
CTRLS = ["hyb39_gopt", "ours38b_s"]


def mcnemar(w, l):
    n = w + l
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n)


def load(sd, c):
    return {f.stem: json.loads(f.read_text()) for f in (EV / sd / c).glob("*.json")}


def pair(A, B, ids):
    a = sum(bool(A[i]["success"]) for i in ids); b = sum(bool(B[i]["success"]) for i in ids)
    w = sum(bool(B[i]["success"]) and not A[i]["success"] for i in ids); l = sum(bool(A[i]["success"]) and not B[i]["success"] for i in ids)
    return dict(n=len(ids), a=a, b=b, b_only=w, a_only=l, p=mcnemar(w, l))


def strata(ids):
    return [("all", ids), ("strongly concave (fill < 0.75)", [i for i in ids if FILL[T[i]["asset"]] < 0.75]),
            ("other objects", [i for i in ids if FILL[T[i]["asset"]] >= 0.75]),
            ("face-change goals", [i for i in ids if T[i].get("stratum") == "face"]), ("yaw goals", [i for i in ids if T[i].get("stratum") == "yaw"]),
            ("reposition", [i for i in ids if T[i]["family"] == "reposition"])]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--json", default=None); x = ap.parse_args()
    H = {c: load("dev39", c) for c in CTRLS}; Dc = {c: load("dev39_decomp", c) for c in CTRLS}; out = {}
    for c in CTRLS:
        ids = [i for i in IDS if i in H[c] and i in Dc[c]]; st = "FINAL" if len(ids) == len(IDS) else f"PARTIAL {len(ids)} / {len(IDS)}"
        out[f"hull_vs_decomp_{c}"] = dict(status=st, rows={k: pair(H[c], Dc[c], s) for k, s in strata(ids)})
        for k, r in out[f"hull_vs_decomp_{c}"]["rows"].items():
            print(f"{c:10s} hull → decomp [{st}] {k:31s} n={r['n']:3d}  hull {r['a']:3d}  decomp {r['b']:3d}  decomp-only / hull-only {r['b_only']}/{r['a_only']}  p={r['p']:.3g}")
    for geo, S in (("hull", H), ("decomp", Dc)):
        ids = [i for i in IDS if all(i in S[c] for c in CTRLS)]; st = "FINAL" if len(ids) == len(IDS) else f"PARTIAL {len(ids)} / {len(IDS)}"
        out[f"grasp_gain_{geo}"] = dict(status=st, rows={k: pair(S["ours38b_s"], S["hyb39_gopt"], s) for k, s in strata(ids)})
        for k, r in out[f"grasp_gain_{geo}"]["rows"].items():
            print(f"grasp gain under {geo:6s} [{st}] {k:31s} n={r['n']:3d}  ours38b_s {r['a']:3d}  hyb39_gopt {r['b']:3d}  wins / losses {r['b_only']}/{r['a_only']}  p={r['p']:.3g}")
    reasons = {}
    for c in CTRLS:
        for geo, S in (("hull", H), ("decomp", Dc)):
            ids = [i for i in IDS if i in H[c] and i in Dc[c]]
            rs = {}
            for i in ids:
                if not S[c][i]["success"]:
                    k = S[c][i].get("reason") or "timeout"; rs[k] = rs.get(k, 0) + 1
            reasons[f"{c}_{geo}"] = rs; print(f"failures {c} {geo}: {rs}")
    out["failure_reasons"] = reasons
    if x.json:
        p = Path(x.json); tmp = p.with_name(p.name + ".tmp"); tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, p)


if __name__ == "__main__":
    main()
