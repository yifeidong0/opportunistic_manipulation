"""Phase 3.7 acquisition diagnostics for U / G / GR (Phase 3.6 play) and DG37 (results/phase_3_7/play/DG): the gr36 per-context measures plus
macro-level coverage from seg37.json (distinct phi nodes and (phi, family, phi') edges per arm), paired Wilcoxon over the 32 contexts for
DG vs GR, DG vs G, DG vs U. Incomplete DG contexts are excluded from the paired tests (reported).
  python scripts/v37/gr37.py -> results/phase_3_7/analysis/gr37_coverage.json"""
import json, os, sys
from pathlib import Path
import numpy as np
from scipy.stats import wilcoxon

sys.path.insert(0, "scripts/v36")
import gr36

OUT = Path("results/phase_3_7/analysis/gr37_coverage.json")


def load_arm(a):
    if a == "DG":
        old = gr36.ROOT; gr36.ROOT = Path("results/phase_3_7/play")
        try:
            return gr36.load("DG")
        finally:
            gr36.ROOT = old
    return gr36.load(a)


def main():
    A = {a: load_arm(a) for a in ("U", "G", "GR", "DG")}; res = dict(arms={}, paired={}, incomplete_DG=sorted(k for k, v in A["DG"].items() if v["status"] != "COMPLETE"))
    seg = Path("results/phase_3_7/segments/seg37.json"); gp = json.load(open(seg))["gprim"] if seg.exists() else {}
    for a, d in A.items():
        if not d: continue
        c = {k: v for k, v in d.items() if v["status"] == "COMPLETE"}; T = sum(x["ticks"] for x in c.values())
        res["arms"][a] = dict(contexts=len(d), complete=len(c), ticks=T, val_ticks=sum(x["val_ticks"] for x in c.values()), nodes=sum(x["nodes"] for x in c.values()), distinct_edges=sum(x["distinct_edges"] for x in c.values()), face=sum(x["face"] for x in c.values()), rare=sum(x["rare"] for x in c.values()),
                              face_per_1k=round(1000 * sum(x["face"] for x in c.values()) / max(T, 1), 2), rare_per_1k=round(1000 * sum(x["rare"] for x in c.values()) / max(T, 1), 2), nodes_per_1k=round(1000 * sum(x["nodes"] for x in c.values()) / max(T, 1), 2), macro=gp.get(a))
        if a in ("GR", "DG"):
            r = sum(x["resets"] or 0 for x in c.values()); inv = sum(x["invalid"] or 0 for x in c.values())
            res["arms"][a].update(resets=r, invalid_restores=inv, valid_rate=round(1 - inv / max(r + inv, 1), 4), buckets={k: sum((x["b"][k] or 0) for x in c.values()) for k in ("cov", "hold", "rand", "root")})
    for a, b in (("DG", "GR"), ("DG", "G"), ("DG", "U"), ("GR", "U")):
        ks = sorted(k for k in set(A[a]) & set(A[b]) if A[a][k]["status"] == "COMPLETE" and A[b][k]["status"] == "COMPLETE")
        if len(ks) < 5: continue
        P = {}
        for q in ("nodes", "face", "rare", "distinct_edges"):
            da = np.array([A[a][k][q] for k in ks], float); db = np.array([A[b][k][q] for k in ks], float); diff = da - db
            P[q] = dict(n=len(ks), a=float(da.sum()), b=float(db.sum()), mean_diff=round(float(diff.mean()), 3), a_gt_b=int((diff > 0).sum()), b_gt_a=int((diff < 0).sum()), p=(round(float(wilcoxon(diff).pvalue), 4) if np.any(diff) else 1.0))
        ta = sum(A[a][k]["ticks"] for k in ks); tb = sum(A[b][k]["ticks"] for k in ks); P["ticks"] = dict(a=ta, b=tb, imbalance_pct=round(100 * (ta - tb) / max(tb, 1), 1)); res["paired"][f"{a}_vs_{b}"] = P
    OUT.parent.mkdir(parents=True, exist_ok=True); t = OUT.with_suffix(".tmp"); t.write_text(json.dumps(res, indent=1)); os.replace(t, OUT)
    print("| arm | contexts (complete) | charged ticks | validation ticks | graph nodes | distinct edges | face changes | rare transitions | face / 1k | rare / 1k | macro nodes | macro edges |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
    for a, r in res["arms"].items():
        m = r.get("macro") or {}; print(f"| {a} | {r['contexts']} ({r['complete']}) | {r['ticks']:,} | {r['val_ticks']:,} | {r['nodes']} | {r['distinct_edges']} | {r['face']} | {r['rare']} | {r['face_per_1k']} | {r['rare_per_1k']} | {m.get('nodes', '-')} | {m.get('edges', '-')} |")
    for k, P in res["paired"].items():
        print(k, {q: (v["mean_diff"], v["a_gt_b"], v["b_gt_a"], v["p"]) for q, v in P.items() if q != "ticks"}, P["ticks"])
    for a in ("GR", "DG"):
        if a in res["arms"] and "resets" in res["arms"][a]: g = res["arms"][a]; print(a, "resets", g["resets"], "invalid", g["invalid_restores"], "valid rate", g["valid_rate"], "buckets", g["buckets"])
    print("incomplete DG:", res["incomplete_DG"])


if __name__ == "__main__":
    main()
