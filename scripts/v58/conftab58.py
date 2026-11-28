"""Phase 5.8 copy of scripts/v57/conftab57.py (suites smoke58, conf58; output results/phase_5_8/analysis). Phase 5.7 copy of scripts/v56/conftab56.py (suites conf57 = results/phase_5_7/eval/conf57, dev57 = results/phase_5_7/eval/dev; output results/phase_5_7/analysis). Phase 5.6 paired comparison with root-clustered bootstrap (PLAN_56 §4): arm vs reference on matched (task, root) trials; per task, face-change
goals, losses, termination; exact sign test on discordant pairs; 95 % bootstrap interval of the success-rate difference resampling ROOTS (the
three tasks of a root stay together), 10 000 resamples, seed 0.
  python3 scripts/v56/conftab56.py conf L_all_stop C_all      (suite conf -> results/phase_5_6/eval/conf; dev -> eval/dev with C_all from dev55)
-> results/phase_5_6/analysis/<suite>_<arm>_vs_<ref>.{json,md}; for suite conf also analysis/conf56.md"""
import collections, glob, json, os, sys
from math import comb
from pathlib import Path

import numpy as np

suite, arm, ref = sys.argv[1], sys.argv[2], sys.argv[3]; TASKS = ("reorient", "reposition", "repose"); A = Path("results/phase_5_8/analysis")
BASE = {"smoke58": "results/phase_5_8/eval/smoke58", "conf58": "results/phase_5_8/eval/conf58", "conf57": "results/phase_5_7/eval/conf57", "dev57": "results/phase_5_7/eval/dev", "conf": "results/phase_5_6/eval/conf", "conf56b": "results/phase_5_6/eval/conf56b"}[suite]


def load(tag):
    out = {}
    for t in TASKS:
        for base in ([BASE] + (["results/phase_5_6/eval/dev", "results/phase_5_5/eval/dev55"] if suite == "dev57" else [])):
            for f in glob.glob(f"{base}/{t}/{tag}/root_*.json"):
                s = Path(f).stem.split("_")[-1]
                if s.isdigit() and (t, int(s)) not in out:
                    r = json.loads(Path(f).read_text()); g = r["goal"]
                    out[(t, int(s))] = dict(s=bool(r["success"]), l=bool(r["lost"]), fc=g["face"] != r["start"]["face"], term=r.get("termination") or ("success" if r["success"] else ("lost" if r["lost"] else ("early_stop_not_held" if r["early_stop"] else ("decision_limit" if r["n_decisions"] >= r["limit"]["decisions"] else ("tick_cap" if r.get("ticks", 0) >= r["limit"]["cap"] else "other"))))), dec=r["n_decisions"],
                                            rot=(r.get("final") or {}).get("rot"), pos=(r.get("final") or {}).get("pos_cm"))
    return out


X, Y = load(arm), load(ref); keys = sorted(k for k in X if k in Y)
a = sum(X[k]["s"] and not Y[k]["s"] for k in keys); b = sum(Y[k]["s"] and not X[k]["s"] for k in keys); n = a + b
p = min(1.0, 2 * sum(comb(n, i) for i in range(min(a, b) + 1)) / 2 ** n) if n else None
roots = sorted({k[1] for k in keys}); rng = np.random.default_rng(0); diffs = []
by_root = {r: [k for k in keys if k[1] == r] for r in roots}
for _ in range(10000):
    smp = rng.choice(roots, len(roots), replace=True); ks = [k for r in smp for k in by_root[r]]
    diffs.append(np.mean([X[k]["s"] for k in ks]) - np.mean([Y[k]["s"] for k in ks]))
lo, hi = np.percentile(diffs, [2.5, 97.5])
row = lambda D, f=lambda k: True: f'{sum(D[k]["s"] for k in keys if f(k))}/{sum(1 for k in keys if f(k))}'
res = dict(suite=suite, arm=arm, ref=ref, n=len(keys), arm_success=sum(X[k]["s"] for k in keys), ref_success=sum(Y[k]["s"] for k in keys), arm_only=a, ref_only=b, p_sign=p,
           diff_pp=100 * (np.mean([X[k]["s"] for k in keys]) - np.mean([Y[k]["s"] for k in keys])), boot95_pp=[100 * lo, 100 * hi],
           by_task={t: dict(arm=row(X, lambda k, t=t: k[0] == t), ref=row(Y, lambda k, t=t: k[0] == t)) for t in TASKS},
           face_change=dict(arm=row(X, lambda k: X[k]["fc"]), ref=row(Y, lambda k: Y[k]["fc"])), lost=dict(arm=sum(X[k]["l"] for k in keys), ref=sum(Y[k]["l"] for k in keys)),
           termination=dict(arm=dict(collections.Counter(X[k]["term"] for k in keys)), ref=dict(collections.Counter(Y[k]["term"] for k in keys))))
stem = A / f"{suite}_{arm}_vs_{ref}"; t_ = Path(str(stem) + ".json.tmp"); t_.write_text(json.dumps(res, indent=1)); os.replace(t_, str(stem) + ".json")
L = [f"{arm} vs {ref} on {dict(smoke58='Smoke58 (Gate A smoke roots 696–707; development)', conf58='Conf58 (fresh roots 672–695, run once)', conf57='Conf57 (fresh roots 648–671, run once)', dev57='Dev55 (development)', conf='Conf56 (fresh roots 600–623, run once)', conf56b='Conf56b (second fresh suite, roots 624–647, run once)')[suite]}: {res['arm_success']}/{len(keys)} vs {res['ref_success']}/{len(keys)} "
     f"({res['diff_pp']:+.1f} pp; root-bootstrap 95 % [{res['boot95_pp'][0]:+.1f}, {res['boot95_pp'][1]:+.1f}] pp; discordant {a} / {b}, exact sign test p = {p:.4f}).", "",
     "| Arm | Success | Reorient | Reposition | Repose | Face-change goals | Lost | Termination |", "|---|---|---|---|---|---|---|---|"]
for nm, D, side in ((arm, X, "arm"), (ref, Y, "ref")):
    L.append(f"| {nm} | {res[side + '_success']}/{len(keys)} | {res['by_task']['reorient'][side]} | {res['by_task']['reposition'][side]} | {res['by_task']['repose'][side]} | {res['face_change'][side]} | {res['lost'][side]} | {', '.join(f'{k} {v}' for k, v in sorted(res['termination'][side].items()))} |")
md = "\n".join(L) + "\n"; t_ = Path(str(stem) + ".md.tmp"); t_.write_text(md); os.replace(t_, str(stem) + ".md")
print(md)
