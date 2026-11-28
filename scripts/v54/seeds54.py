"""Phase 5.4 multi-seed comparison (PLAN_54 §5, CLAUDE_INSTRUCTIONS_54 §11.1: >= 3 training seeds for any variant close to promotion).
For each variant with seed panels <tag>, <tag>_s1, <tag>_s2 on the development trials (results/phase_5_4/mpc/dev24c): success / face change /
physical loss per seed (mean ± standard error over seeds) and the pooled paired difference against the baseline (seed i of the variant vs seed i of
the baseline on the same (task, root); 95 % interval from a cluster bootstrap over (task, root); exact sign test over all discordant pairs).
  python scripts/v54/seeds54.py --base Base54 --variants A3_hybrid_term A5_mix A3_hybrid A2_term"""
import argparse, json
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

PANEL = Path("results/phase_5_4/mpc/dev24c")


def load(tag):
    out = {}
    for f in PANEL.glob(f"*/{tag}/root_*.json"):
        r = json.loads(f.read_text())
        if r.get("status") == "DONE":
            out[(r["task"], r["root"])] = r
    return out


def seeds_of(tag):
    return [t for t in (tag, f"{tag}_s1", f"{tag}_s2") if load(t)]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base", default="Base54"); ap.add_argument("--variants", nargs="+", required=True); ap.add_argument("--out", default="results/phase_5_4/eval/seeds54.json"); a = ap.parse_args()
    B = [load(t) for t in seeds_of(a.base)]; res = {}; L = []
    for v in [a.base] + a.variants:
        S = [load(t) for t in seeds_of(v)]
        if not S:
            continue
        per = {k: [sum(bool(r.get(k)) for r in s.values()) for s in S] for k in ("success", "face_change", "lost")}; n = [len(s) for s in S]
        row = dict(seeds=len(S), n=n, **{f"{k}_per_seed": per[k] for k in per}, **{f"{k}_mean": float(np.mean(per[k])) for k in per}, **{f"{k}_se": (float(np.std(per[k], ddof=1) / np.sqrt(len(S))) if len(S) > 1 else None) for k in per})
        if v != a.base:
            for key in ("success", "lost", "face_change"):
                pairs = []
                for i, s in enumerate(S):
                    if i < len(B):
                        for k in set(s) & set(B[i]):
                            pairs.append((k, int(bool(s[k].get(key))) - int(bool(B[i][k].get(key)))))
                keys = sorted({k for k, _ in pairs}); d_by = {k: [x for kk, x in pairs if kk == k] for k in keys}; d = np.array([x for _, x in pairs]); rng = np.random.default_rng(0); bs = []
                for _ in range(4000):
                    pick = rng.choice(len(keys), len(keys)); bs.append(np.mean([x for j in pick for x in d_by[keys[j]]]))
                w = int((d > 0).sum()); l = int((d < 0).sum()); row[f"paired_{key}"] = dict(n_pairs=len(d), diff_pp=100 * float(d.mean()), lo=100 * float(np.percentile(bs, 2.5)), hi=100 * float(np.percentile(bs, 97.5)), wins=w, losses=l, p=float(binomtest(w, w + l, 0.5).pvalue) if w + l else 1.0)
        res[v] = row
        ps = row.get("paired_success"); pl = row.get("paired_lost")
        L.append(f"| {v} | {row['seeds']} | {' / '.join(map(str, per['success']))} of {n[0]} | {row['success_mean']:.1f} ± {row['success_se'] or 0:.1f} | {row['lost_mean']:.1f} ± {row['lost_se'] or 0:.1f} | {row['face_change_mean']:.1f} | " + (f"{ps['diff_pp']:+.1f} pp [{ps['lo']:+.1f}, {ps['hi']:+.1f}] (p = {ps['p']:.3f}) | {pl['diff_pp']:+.1f} pp [{pl['lo']:+.1f}, {pl['hi']:+.1f}] (p = {pl['p']:.3f})" if ps else "– | –") + " |")
    Path(a.out).write_text(json.dumps(res, indent=1)); hdr = "| controller | seeds | success per seed | success mean ± SE | losses mean ± SE | face changes mean | Δ success vs base (pooled paired) | Δ losses vs base |\n|---|---:|---|---|---|---:|---|---|"
    print(hdr); print("\n".join(L))


if __name__ == "__main__":
    main()
