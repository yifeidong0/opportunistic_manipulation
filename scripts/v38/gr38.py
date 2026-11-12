"""Phase 3.8 collector comparison at matched charged budget: per arm and context, from play38 outputs: charged ticks (branch + root validation
+ restore validation), reset overhead (root + restore ticks), distinct fine nodes (G_dyn keys), distinct macro edges (cell|touching > family > cell|endpoint),
settled support-face changes, handoffs, pivot completions (post_critical / target releases), rare transitions (macro edges seen <= 2 times in the
pooled data of all arms), root family mix and acceptance, restore validity. Paired Wilcoxon over contexts between arms (per 1,000 charged ticks).
  PYTHONPATH=src python scripts/v38/gr38.py --root results/phase_3_8/play --arms A B C D E --out results/phase_3_8/analysis/gr38_pilot.json"""
import argparse, json
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon


def ctx_stats(d):
    I = json.loads((d / "index.json").read_text()); G = json.loads((d / "graph.json").read_text()) if (d / "graph.json").exists() else dict(visits={}, edges=[], macro={}); roots = json.loads((d / "roots.json").read_text()) if (d / "roots.json").exists() else []
    st = I.get("stat_total", {}); edges = G["edges"]; macro = {}
    for e in edges:
        k = f"{e['src'].split('|')[0]}|{e['src'].split('|')[-2]}>{e['family']}>{e['dst'].split('|')[0]}|{e['endpoint']}"; macro[k] = macro.get(k, 0) + 1
    recs = []
    for i in range(len(I["scenes"])):
        f = d / f"rec_{i:05d}.json"
        if f.exists():
            recs += json.loads(f.read_text())
    ex = [r for r in recs if r["endpoint"] != "entry_fail"]; piv = sum(1 for r in ex if r["family"] in ("tpivot", "hpivot") and any("release:post_critical" in e or "release:target" in e for e in r["events"]))
    fam = {}
    for r in ex:
        fam[r["family"]] = fam.get(r["family"], 0) + 1
    val = [json.loads((d / f"arch_{i:05d}.json").read_text()).get("validation", []) for i in range(len(I["scenes"])) if (d / f"arch_{i:05d}.json").exists()]; val = [v for vv in val for v in vv]
    rf = {}
    for r in roots:
        rf.setdefault(r["family"], [0, 0]); rf[r["family"]][0] += 1; rf[r["family"]][1] += int(r["accepted"])
    return dict(ticks=int(I["ticks"]), val_ticks=int(I.get("val_ticks", 0)), root_ticks=int(I.get("root_ticks", 0)), nodes=len(G["visits"]), edges=len(edges), macro=macro, n_macro=len(macro), face=int(st.get("face_changes", 0)), handoffs=int(st.get("handoffs", 0)), pivots=piv, branches=len(ex), entry_fail=sum(1 for r in recs if r["endpoint"] == "entry_fail"), lost=int(st.get("lost", 0)),
                restores=int(st.get("restores", 0)), invalid_restores=int(st.get("invalid_restores", 0)), restore_valid=(1 - np.mean([not v["ok"] for v in val])) if val else None, families=fam, roots=rf, buckets={k: v for k, v in st.items() if k.startswith("b_")}, status=I["status"], wall_s=I["seconds"], scenes=len(I["scenes"]))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--root", default="results/phase_3_8/play"); ap.add_argument("--arms", nargs="+", default=list("ABCDE")); ap.add_argument("--out", required=True); x = ap.parse_args()
    S = {a: {d.name: ctx_stats(d) for d in sorted((Path(x.root) / a).iterdir()) if (d / "index.json").exists()} for a in x.arms}
    pool = {}
    for a in S:
        for c, s in S[a].items():
            for k, v in s["macro"].items():
                pool[k] = pool.get(k, 0) + v
    rare_keys = {k for k, v in pool.items() if v <= 2}
    per = {}
    for a in S:
        for c, s in S[a].items():
            s["rare"] = sum(v for k, v in s["macro"].items() if k in rare_keys); s["distinct_rare"] = sum(1 for k in s["macro"] if k in rare_keys)
    common = sorted(set.intersection(*[set(S[a]) for a in S])) if S else []
    def per_k(a, key):
        return np.array([S[a][c][key] / max(S[a][c]["ticks"], 1) * 1000.0 for c in common])
    out = dict(arms={a: dict(contexts=len(S[a]), complete=sum(1 for c in S[a].values() if c["status"] == "COMPLETE"), ticks=sum(c["ticks"] for c in S[a].values()), overhead_ticks=sum(c["val_ticks"] for c in S[a].values()), nodes=sum(c["nodes"] for c in S[a].values()), macro=sum(c["n_macro"] for c in S[a].values()), distinct_macro_pooled=len({k for c in S[a].values() for k in c["macro"]}), face=sum(c["face"] for c in S[a].values()), handoffs=sum(c["handoffs"] for c in S[a].values()), pivots=sum(c["pivots"] for c in S[a].values()), rare=sum(c["rare"] for c in S[a].values()), branches=sum(c["branches"] for c in S[a].values()), entry_fail=sum(c["entry_fail"] for c in S[a].values()), lost=sum(c["lost"] for c in S[a].values()), restores=sum(c["restores"] for c in S[a].values()), invalid_restores=sum(c["invalid_restores"] for c in S[a].values()), restore_valid=float(np.nanmean([c["restore_valid"] for c in S[a].values() if c["restore_valid"] is not None])) if any(c["restore_valid"] is not None for c in S[a].values()) else None, families={}, roots={}, buckets={}, wall_h=sum(c["wall_s"] for c in S[a].values()) / 3600) for a in S}, common_contexts=common, per_context=S, pairs={})
    for a in S:
        for c in S[a].values():
            for k, v in c["families"].items():
                out["arms"][a]["families"][k] = out["arms"][a]["families"].get(k, 0) + v
            for k, v in c["roots"].items():
                r = out["arms"][a]["roots"].setdefault(k, [0, 0]); r[0] += v[0]; r[1] += v[1]
            for k, v in c["buckets"].items():
                out["arms"][a]["buckets"][k] = out["arms"][a]["buckets"].get(k, 0) + v
    for a in S:
        for b in S:
            if a >= b or len(common) < 5:
                continue
            res = {}
            for key in ("nodes", "n_macro", "face", "handoffs", "pivots", "rare"):
                xa, xb = per_k(a, key), per_k(b, key); d = xb - xa
                try:
                    p = float(wilcoxon(d).pvalue) if np.any(d != 0) else 1.0
                except ValueError:
                    p = 1.0
                res[key] = dict(a=float(xa.mean()), b=float(xb.mean()), diff=float(d.mean()), b_gt_a=int((d > 0).sum()), a_gt_b=int((d < 0).sum()), p=p)
            out["pairs"][f"{a}_vs_{b}"] = res
    Path(x.out).parent.mkdir(parents=True, exist_ok=True); tmp = Path(x.out + ".tmp"); tmp.write_text(json.dumps(out, indent=1, default=float)); tmp.replace(x.out)
    for a, s in out["arms"].items():
        print(a, {k: s[k] for k in ("contexts", "complete", "ticks", "overhead_ticks", "nodes", "distinct_macro_pooled", "face", "handoffs", "pivots", "rare", "lost", "invalid_restores", "restore_valid")})
    for k, v in out["pairs"].items():
        print(k, {m: (round(r["diff"], 2), r["p"]) for m, r in v.items()})


if __name__ == "__main__":
    main()
