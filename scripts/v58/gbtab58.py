"""Phase 5.8 Gate B closed-loop table (DECISIONS_58 I16): outcome MLP / DiT at geometry levels G0-G3 on gbcl58 (roots 708-719 x reorient /
reposition / repose) per combination; pooled success, losses, face-change goals; paired comparison of each level against G0 of the same family
on matched (combination, task, root) trials (exact sign test on discordant pairs; 95 % bootstrap interval resampling (combination, root) clusters,
10 000 resamples, seed 0); per-family selection by the frozen I16 rule (closed-loop success, ties -> fewer losses -> lower offline held-out regret).
  python3 scripts/v58/gbtab58.py [combos]   -> results/phase_5_8/analysis/gateB_closed.{json,md}"""
import collections, glob, json, os, sys
from math import comb
from pathlib import Path

import numpy as np

BASE = Path("results/phase_5_8/eval/gbcl58"); TASKS = ("reorient", "reposition", "repose"); A = Path("results/phase_5_8/analysis")
COMBOS = sys.argv[1].split(",") if len(sys.argv) > 1 else ["c_FB_phillips", "d_OD_marker", "e_CP_wrench"]
OFF = json.loads((A / "gateB_offline.json").read_text()); OUTS = A / ("gateB_closed" + ("" if len(sys.argv) == 1 else "_" + "_".join(c.split("_")[0] for c in COMBOS)))


def load(tag):
    out = {}
    for c in COMBOS:
        for t in TASKS:
            for f in glob.glob(f"{BASE}/{c}/{t}/{tag}/root_*.json"):
                s = Path(f).stem.split("_")[-1]
                if s.isdigit():
                    r = json.loads(Path(f).read_text()); out[(c, t, int(s))] = dict(s=bool(r["success"]), l=bool(r["lost"]), fc=r["goal"]["face"] != r["start"]["face"])
    return out


def paired(X, Y):
    keys = sorted(k for k in X if k in Y)
    if not keys:
        return None
    a = sum(X[k]["s"] and not Y[k]["s"] for k in keys); b = sum(Y[k]["s"] and not X[k]["s"] for k in keys); n = a + b
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(a, b) + 1)) / 2 ** n) if n else 1.0
    cl = sorted({(k[0], k[2]) for k in keys}); by = {q: [k for k in keys if (k[0], k[2]) == q] for q in cl}; rng = np.random.default_rng(0); d = []
    for _ in range(10000):
        ks = [k for i in rng.integers(0, len(cl), len(cl)) for k in by[cl[i]]]; d.append(np.mean([X[k]["s"] for k in ks]) - np.mean([Y[k]["s"] for k in ks]))
    lo, hi = np.percentile(d, [2.5, 97.5]); return dict(n=len(keys), arm_only=a, g0_only=b, p_sign=p, diff_pp=100 * (np.mean([X[k]["s"] for k in keys]) - np.mean([Y[k]["s"] for k in keys])), boot95_pp=[100 * lo, 100 * hi])


res = {}; L = []
for fam in ("MLP", "DIT"):
    D = {l: load(f"B_{fam}_G{l}") for l in range(4)}; res[fam] = {}
    for l in range(4):
        X = D[l]; row = dict(n=len(X), success=sum(v["s"] for v in X.values()), lost=sum(v["l"] for v in X.values()),
                             face=f'{sum(v["s"] for v in X.values() if v["fc"])}/{sum(1 for v in X.values() if v["fc"])}',
                             per_combo={c: dict(success=sum(v["s"] for k, v in X.items() if k[0] == c), n=sum(1 for k in X if k[0] == c), lost=sum(v["l"] for k, v in X.items() if k[0] == c),
                                                by_task={t: f'{sum(v["s"] for k, v in X.items() if k[0] == c and k[1] == t)}/{sum(1 for k in X if k[0] == c and k[1] == t)}' for t in TASKS}) for c in COMBOS},
                             offline_heldout_regret=OFF[f"GB_O_{'DIT' if fam == 'DIT' else 'MLP'}_G{l}"]["a_B2_flat"]["regret_mean"])
        if l > 0 and paired(X, D[0]) is not None:
            row["vs_G0"] = paired(X, D[0])
        res[fam][f"G{l}"] = row
    complete = all(r["n"] == 36 * len(COMBOS) for r in res[fam].values())
    sel = sorted([g for g in res[fam] if res[fam][g]["n"]], key=lambda g: (-res[fam][g]["success"], res[fam][g]["lost"], res[fam][g]["offline_heldout_regret"]))[0]
    res[fam]["selected"] = sel; res[fam]["complete"] = complete
p = Path(str(OUTS) + ".json"); t = p.with_suffix(".tmp"); t.write_text(json.dumps(res, indent=1)); os.replace(t, p)
L = [f"Gate B closed loop on gbcl58 (roots 708-719 x 3 tasks) for {', '.join(COMBOS)}; outcome models with geometry level G0-G3; Ours 5.6 controller.", "",
     "| Family | Level | Success | " + " | ".join(COMBOS) + " | Face-change goals | Lost | vs G0 (pp, 95 % CI, discordant, p) | Offline held-out regret |", "|---" * (7 + len(COMBOS)) + "|"]
for fam in ("MLP", "DIT"):
    for l in range(4):
        r = res[fam][f"G{l}"]; v = r.get("vs_G0")
        if not r["n"]:
            continue
        L.append(f"| {fam} | G{l}{' (selected)' if len(sys.argv) == 1 and res[fam]['selected'] == f'G{l}' else ''} | {r['success']}/{r['n']} | " + " | ".join(f"{r['per_combo'][c]['success']}/{r['per_combo'][c]['n']}" for c in COMBOS)
                 + f" | {r['face']} | {r['lost']} | " + (f"{v['diff_pp']:+.1f} [{v['boot95_pp'][0]:+.1f}, {v['boot95_pp'][1]:+.1f}], {v['arm_only']}/{v['g0_only']}, {v['p_sign']:.3f}" if v else "-") + f" | {r['offline_heldout_regret']:.2f} |")
md = "\n".join(L) + "\n"; t = Path(str(OUTS) + ".md.tmp"); t.write_text(md); os.replace(t, str(OUTS) + ".md"); print(md); print({f: (res[f]["selected"], res[f]["complete"]) for f in res})
