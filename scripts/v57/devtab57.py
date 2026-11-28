"""Phase 5.7 Dev55 table: every arm under results/phase_5_7/eval/dev plus the Phase 5.6 references, with offline metrics of the model where
available. python3 scripts/v57/devtab57.py -> results/phase_5_7/analysis/dev57.{json,md}"""
import glob, json, os
from math import comb
from pathlib import Path

TASKS = ("reorient", "reposition", "repose"); A = Path("results/phase_5_7/analysis"); A.mkdir(parents=True, exist_ok=True)


def load(base, tag):
    o = {}
    for t in TASKS:
        for f in glob.glob(f"{base}/{t}/{tag}/root_*.json"):
            s = Path(f).stem.split("_")[-1]
            if s.isdigit():
                r = json.loads(Path(f).read_text()); o[(t, int(s))] = (bool(r["success"]), bool(r["lost"]), r["n_decisions"])
    return o


ref = load("results/phase_5_6/eval/dev", "L_allD24_stop"); rows = [("Ours 5.6, 24 decisions + stop (reference, C_all)", "L_allD24_stop", ref, None)]
rows.append(("C_all, Phase 5.5b controller", "C_all", load("results/phase_5_5/eval/dev55", "C_all"), None))
for d in sorted(glob.glob("results/phase_5_7/eval/dev/*/*")):
    tag = Path(d).name
    if tag not in [r[1] for r in rows]:
        X = load("results/phase_5_7/eval/dev", tag); m = Path(f"results/phase_5_7/models/{tag[2:]}/metrics.json") if tag.startswith("D_") else None
        rows.append((tag, tag, X, json.loads(m.read_text()) if m and m.exists() else None))
L = ["Dev55 (72 trials; development data). Every D_* arm runs the final Ours 5.6 controller at the original budget (24 decisions, reachability check, refinement candidates, hinge cost, 2x pool, stop) with a different model; every P_* arm uses C_all with one component removed.", "",
     "| Arm | Success | Reorient | Reposition | Repose | Lost | vs reference (arm-only / ref-only) | Training candidates | Params | Natural AP | Top-1 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
out = {}
for name, tag, X, m in rows:
    if not X:
        continue
    ks = [k for k in X if k in ref]; a = sum(X[k][0] and not ref[k][0] for k in ks); b = sum(ref[k][0] and not X[k][0] for k in ks)
    bt = lambda t: f"{sum(v[0] for k, v in X.items() if k[0] == t)}/{sum(1 for k in X if k[0] == t)}"
    out[tag] = dict(n=len(X), success=sum(v[0] for v in X.values()), lost=sum(v[1] for v in X.values()), arm_only=a, ref_only=b)
    mm = (f"{m['n']} | {m.get('params', '–')} | {m['natural']['detect']['ap']:.2f} | {m['natural']['top1_recall']:.2f}") if m else "– | – | – | –"
    L.append(f"| {name}{'' if len(X) == 72 else ' (partial)'} | {out[tag]['success']}/{len(X)} | {bt('reorient')} | {bt('reposition')} | {bt('repose')} | {out[tag]['lost']} | {a} / {b} | {mm} |")
t = A / "dev57.json.tmp"; t.write_text(json.dumps(out, indent=1)); os.replace(t, A / "dev57.json"); t = A / "dev57.md.tmp"; t.write_text("\n".join(L) + "\n"); os.replace(t, A / "dev57.md"); print("\n".join(L))
