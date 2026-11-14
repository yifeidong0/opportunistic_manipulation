"""Paired comparison of two controllers on Phase 3.8 trials: exact McNemar on discordant pairs (binomtest), Wilson intervals, strata = task family /
stratum, fixture category, height, target split (train/test instances), tool split, cell. Object-loss counts, mean plan time, primitives per trial.
  python scripts/v38/cmp38.py --set dev --a flat38 --b ours38 [--ids-file docs/cross_effector_wm_3_8/PREFIX72_dev_ids.txt] [--json out.json]"""
import argparse, json, os
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

D = Path("docs/cross_effector_wm_3_8"); M = json.loads(Path(os.environ.get("OPLAY_MANIFEST", str(D / "MANIFEST_38_full.json"))).read_text()); EV = Path(os.environ.get("OPLAY_EVAL_ROOT", "results/phase_3_8/eval")); T = {t["id"]: t for t in M["trials"]}


def load(s, c):
    out = {}
    for f in (EV / s / c).glob("*.json"):
        r = json.loads(f.read_text()); out[r["id"]] = r
    return out


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (c - h, c + h)


def row(name, ids, A, B, key="success"):
    a = sum(bool(A[i].get(key)) for i in ids); b = sum(bool(B[i].get(key)) for i in ids); ao = sum(bool(A[i].get(key)) and not B[i].get(key) for i in ids); bo = sum(bool(B[i].get(key)) and not A[i].get(key) for i in ids); n = len(ids)
    p = binomtest(ao, ao + bo, 0.5).pvalue if ao + bo else 1.0; la = sum(A[i].get("reason") == "cube_lost" for i in ids); lb = sum(B[i].get("reason") == "cube_lost" for i in ids)
    return dict(stratum=name, n=n, a=a, b=b, a_rate=a / max(n, 1), b_rate=b / max(n, 1), delta_pp=100 * (b - a) / max(n, 1), a_only=ao, b_only=bo, p=p, lost_a=la, lost_b=lb, wilson_a=wilson(a, n), wilson_b=wilson(b, n))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="dev"); ap.add_argument("--a", required=True); ap.add_argument("--b", required=True); ap.add_argument("--ids-file", default=None); ap.add_argument("--json", default=None); ap.add_argument("--key", default="success"); x = ap.parse_args()
    A = load(x.set, x.a); B = load(x.set, x.b); ids = sorted(set(A) & set(B))
    if x.ids_file:
        keep = {l.strip() for l in open(x.ids_file) if l.strip()}; ids = [i for i in ids if i in keep]
    strata = [("ALL", ids)]
    for k in sorted({f"{T[i]['family']}/{T[i].get('stratum')}" for i in ids}):
        strata.append((k, [i for i in ids if f"{T[i]['family']}/{T[i].get('stratum')}" == k]))
    strata.append(("face strata", [i for i in ids if T[i].get("stratum") == "face"])); strata.append(("yaw strata", [i for i in ids if T[i].get("stratum") == "yaw"]))
    for k in sorted({T[i]["constraint"] for i in ids}):
        strata.append((f"fixture {k}", [i for i in ids if T[i]["constraint"] == k]))
    for h in sorted({int(round(1000 * T[i]["height_m"])) for i in ids}):
        strata.append((f"height {h} mm", [i for i in ids if int(round(1000 * T[i]["height_m"])) == h]))
    for k in ("target", "tool"):
        for v in ("train", "test"):
            strata.append((f"{k} {v}", [i for i in ids if T[i]["cell"][k] == v]))
    if ids and T[ids[0]].get("phys"):                                                      # Phase 3.9 randomized trials: grasp source and physics bins
        for v in sorted({T[i]["grasp_split"] for i in ids}):
            strata.append((f"grasp {v}", [i for i in ids if T[i]["grasp_split"] == v]))
        mm = float(np.median([T[i]["phys"]["obj"]["mass"] for i in ids]))
        strata += [("mass >= median", [i for i in ids if T[i]["phys"]["obj"]["mass"] >= mm]), ("mass < median", [i for i in ids if T[i]["phys"]["obj"]["mass"] < mm]),
                   ("object mu < 0.6", [i for i in ids if T[i]["phys"]["obj"]["mu"] < 0.6]), ("object mu >= 0.6", [i for i in ids if T[i]["phys"]["obj"]["mu"] >= 0.6]),
                   ("scale < 1", [i for i in ids if T[i]["phys"]["obj"]["scale"] < 1.0]), ("scale >= 1", [i for i in ids if T[i]["phys"]["obj"]["scale"] >= 1.0])]
    rows = [row(n, s, A, B, x.key) for n, s in strata if s]
    print(f"{x.a} ({len(A)}) vs {x.b} ({len(B)}), common {len(ids)}, key {x.key}")
    for r in rows:
        print(f"  {r['stratum']:28s} n={r['n']:4d}  {x.a} {r['a']:3d}  {x.b} {r['b']:3d}  Δ {r['delta_pp']:+6.1f} pp  A-only/B-only {r['a_only']}/{r['b_only']}  p={r['p']:.3f}  lost {r['lost_a']}/{r['lost_b']}")
    extra = dict(plan_ms_a=float(np.mean([A[i].get("plan_ms", 0) for i in ids])) if ids else 0, plan_ms_b=float(np.mean([B[i].get("plan_ms", 0) for i in ids])) if ids else 0, prims_b=float(np.mean([len(B[i].get("prims", [])) for i in ids])) if ids else 0, wall_a=float(np.mean([A[i].get("wall_s", 0) for i in ids])) if ids else 0, wall_b=float(np.mean([B[i].get("wall_s", 0) for i in ids])) if ids else 0)
    print("  plan ms", round(extra["plan_ms_a"]), round(extra["plan_ms_b"]), "wall s", round(extra["wall_a"]), round(extra["wall_b"]), "prims/trial b", round(extra["prims_b"], 1))
    if x.json:
        Path(x.json).parent.mkdir(parents=True, exist_ok=True); Path(x.json).write_text(json.dumps(dict(a=x.a, b=x.b, set=x.set, key=x.key, n_a=len(A), n_b=len(B), common=len(ids), rows=rows, extra=extra), indent=1, default=float))


if __name__ == "__main__":
    main()
