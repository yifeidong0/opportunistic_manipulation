"""Two-seed analysis on SMOKE38_DEV: for controllers A and B, per-trial success summed over evaluation seeds 0 (results/phase_3_8/eval/dev)
and 1 (eval/dev_s1); per-seed totals, the pooled difference in pp with a 95 % bootstrap interval over trials (10,000 resamples, seed 0), and an
exact sign test over trials whose summed score differs (the trial is the unit; seeds are not treated as independent). Strata: all, face, yaw,
reposition. Only trials with records for both controllers under both seeds enter.
  python scripts/v38/seeds38.py --a ours36 --b ours38b_s [--json results/phase_3_8/analysis/seeds_ours36_ours38b_s.json]"""
import argparse, json
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

D = Path("docs/cross_effector_wm_3_8"); M = {t["id"]: t for t in json.loads((D / "MANIFEST_38_full.json").read_text())["trials"]}; SETS = ("dev", "dev_s1")


def load(s, c):
    return {json.loads(f.read_text())["id"]: bool(json.loads(f.read_text())["success"]) for f in (Path("results/phase_3_8/eval") / s / c).glob("*.json")}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--a", required=True); ap.add_argument("--b", required=True); ap.add_argument("--json", default=None); x = ap.parse_args()
    R = {(s, c): load(s, c) for s in SETS for c in (x.a, x.b)}; ids = sorted(set.intersection(*[set(v) for v in R.values()])); out = dict(a=x.a, b=x.b, n_trials=len(ids), strata={})
    strata = dict(all=ids, face=[i for i in ids if M[i].get("stratum") == "face"], yaw=[i for i in ids if M[i].get("stratum") == "yaw"], reposition=[i for i in ids if M[i]["family"] == "reposition"])
    rng = np.random.default_rng(0)
    for name, I in strata.items():
        if not I:
            continue
        sa = np.array([sum(R[(s, x.a)][i] for s in SETS) for i in I]); sb = np.array([sum(R[(s, x.b)][i] for s in SETS) for i in I]); d = (sb - sa) / len(SETS)
        bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(10000)]; lo, hi = np.percentile(bs, [2.5, 97.5]); np_, nn = int((d > 0).sum()), int((d < 0).sum())
        r = dict(n=len(I), per_seed={s: dict(a=int(sum(R[(s, x.a)][i] for i in I)), b=int(sum(R[(s, x.b)][i] for i in I))) for s in SETS}, delta_pp=100 * float(d.mean()), ci95_pp=[100 * float(lo), 100 * float(hi)],
                 trials_b_better=np_, trials_a_better=nn, sign_p=float(binomtest(np_, np_ + nn, 0.5).pvalue) if np_ + nn else 1.0)
        out["strata"][name] = r
        print(f"{name:11s} n={len(I):3d}  " + "  ".join(f"{s}: {x.a} {r['per_seed'][s]['a']} / {x.b} {r['per_seed'][s]['b']}" for s in SETS) + f"  pooled Δ {r['delta_pp']:+.1f} pp [{r['ci95_pp'][0]:+.1f}, {r['ci95_pp'][1]:+.1f}]  trials B>A {np_} / A>B {nn}  sign p {r['sign_p']:.3f}")
    if x.json:
        tmp = Path(x.json + ".tmp"); tmp.write_text(json.dumps(out, indent=1)); tmp.replace(x.json)


if __name__ == "__main__":
    main()
