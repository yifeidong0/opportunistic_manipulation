"""Phase 3.6 §13 acquisition diagnostics for the play arms U / G (G0c) / GR: per context (same 32 contexts and seeds) charged ticks, restores,
validation ticks, distinct contact-graph nodes (graph213 key) and edges, settled face changes, rare transitions (edges whose (src, dst) key pair
occurs <= 2 times in the arm's whole graph), useful transitions per 1,000 charged ticks, and for GR the restore validity, bucket counts,
transient resets, archive sizes and bytes. Paired Wilcoxon over contexts for GR vs U and GR vs G, plus the matched-prefix view (every arm cut to
the smallest per-context charged budget). -> results/phase_3_6/analysis/gr36_coverage.json + docs table printed.
  python scripts/v36/gr36.py"""
import json, os
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

ROOT = Path("results/phase_3_6/play"); OUT = Path("results/phase_3_6/analysis/gr36_coverage.json")


def load(arm):
    d = {}
    for f in ROOT.glob(f"{arm}/s1/*/index.json"):
        I = json.load(open(f)); ctx = f.parent.name; G = json.load(open(f.parent / "graph.json")) if (f.parent / "graph.json").exists() else dict(visits={}, edges=[])
        st = I["stat_total"]; E = G["edges"]; pairs = Counter((e["src"], e["dst"]) for e in E); rare = sum(1 for e in E if pairs[(e["src"], e["dst"])] <= 2 and e["src"] != e["dst"])
        d[ctx] = dict(status=I["status"], ticks=I["ticks"], val_ticks=I.get("val_ticks", 0), restores=I["restores"], nodes=len(G["visits"]), edges=len(E), distinct_edges=len(pairs), face=st.get("face_changes", 0), rare=rare,
                      resets=st.get("resets"), invalid=st.get("invalid_restores"), transient=st.get("transient_resets"), archive=st.get("archive"), keys=st.get("keys"), b=dict(cov=st.get("b_cov"), hold=st.get("b_hold"), rand=st.get("b_rand"), root=st.get("b_root")), bytes=I.get("archive_bytes", 0), scenes=len(I["scenes"]))
    return d


def main():
    A = {a: load(a) for a in ("U", "G", "GR")}; res = dict(arms={}, paired={})
    for a, d in A.items():
        if not d:
            continue
        T = sum(x["ticks"] for x in d.values()); res["arms"][a] = dict(contexts=len(d), complete=sum(x["status"] == "COMPLETE" for x in d.values()), ticks=T, val_ticks=sum(x["val_ticks"] for x in d.values()), restores=sum(x["restores"] for x in d.values()),
            nodes=sum(x["nodes"] for x in d.values()), distinct_edges=sum(x["distinct_edges"] for x in d.values()), face=sum(x["face"] for x in d.values()), rare=sum(x["rare"] for x in d.values()),
            face_per_1k=round(1000 * sum(x["face"] for x in d.values()) / max(T, 1), 2), rare_per_1k=round(1000 * sum(x["rare"] for x in d.values()) / max(T, 1), 2), nodes_per_1k=round(1000 * sum(x["nodes"] for x in d.values()) / max(T, 1), 2))
        if a == "GR":
            r = sum(x["resets"] or 0 for x in d.values()); inv = sum(x["invalid"] or 0 for x in d.values())
            res["arms"][a].update(resets=r, invalid_restores=inv, valid_rate=round(1 - inv / max(r + inv, 1), 4), transient_resets=sum(x["transient"] or 0 for x in d.values()), buckets={k: sum((x["b"][k] or 0) for x in d.values()) for k in ("cov", "hold", "rand", "root")}, archive_entries=sum(x["archive"] or 0 for x in d.values()), archive_keys=sum(x["keys"] or 0 for x in d.values()), archive_bytes=sum(x["bytes"] for x in d.values()))
    for a, b in (("GR", "U"), ("GR", "G"), ("G", "U")):
        ks = sorted(set(A[a]) & set(A[b]))
        if len(ks) < 5:
            continue
        P = {}
        for q in ("nodes", "face", "rare", "distinct_edges"):
            da = np.array([A[a][k][q] for k in ks], float); db = np.array([A[b][k][q] for k in ks], float); diff = da - db
            P[q] = dict(n=len(ks), a=float(da.sum()), b=float(db.sum()), mean_diff=round(float(diff.mean()), 3), a_gt_b=int((diff > 0).sum()), b_gt_a=int((diff < 0).sum()), p=(round(float(wilcoxon(diff).pvalue), 4) if np.any(diff) else 1.0))
        ta = sum(A[a][k]["ticks"] for k in ks); tb = sum(A[b][k]["ticks"] for k in ks); P["ticks"] = dict(a=ta, b=tb, imbalance_pct=round(100 * (ta - tb) / max(tb, 1), 1))
        res["paired"][f"{a}_vs_{b}"] = P
    OUT.parent.mkdir(parents=True, exist_ok=True); t = OUT.with_suffix(".tmp"); t.write_text(json.dumps(res, indent=1)); os.replace(t, OUT)
    print("| arm | contexts (complete) | charged ticks | validation ticks | nodes | distinct edges | face changes | rare transitions | face / 1k | rare / 1k |\n|---|---|---|---|---|---|---|---|---|---|")
    for a, r in res["arms"].items():
        print(f"| {a} | {r['contexts']} ({r['complete']}) | {r['ticks']:,} | {r['val_ticks']:,} | {r['nodes']} | {r['distinct_edges']} | {r['face']} | {r['rare']} | {r['face_per_1k']} | {r['rare_per_1k']} |")
    for k, P in res["paired"].items():
        print(k, {q: (v["mean_diff"], v["a_gt_b"], v["b_gt_a"], v["p"]) for q, v in P.items() if q != "ticks"}, P["ticks"])
    if "GR" in res["arms"]:
        g = res["arms"]["GR"]; print("GR resets", g["resets"], "invalid", g["invalid_restores"], "valid rate", g["valid_rate"], "transient", g["transient_resets"], "buckets", g["buckets"], "archive", g["archive_entries"], "entries /", g["archive_keys"], "keys", g["archive_bytes"], "bytes")


if __name__ == "__main__":
    main()
