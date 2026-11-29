"""Score the four-model comparison on the frozen test set docs/cross_effector_wm_6_1/TEST4_61.json: per group, the first 25 trials (list order)
whose goal is valid in the reference run (goal validity depends only on the scene; the same for every method), success / lost / decisions per
method; paired discordant counts against the reference.   python scripts/v61/score4_61.py W4v3_SIM W4v3_o_dit ... [--ref W4v3_SIM] [--n 25]"""
import argparse, json
from math import comb
from pathlib import Path
CK = Path("results/phase_6_1/checks")


def row(tag, e):
    f = CK / tag / e["suite"] / e["cell"] / e["task"] / "W61" / f"root_{e['root']:03d}.json"
    if not f.exists():
        return None
    r = json.loads(f.read_text()); gv = (r.get("phase61") or {}).get("goal_validity") or {}
    return dict(valid=bool(gv.get("valid", r.get("status") == "DONE")) and r.get("status") == "DONE", success=bool(r.get("success")), lost=bool(r.get("lost")), dec=r.get("n_decisions") or 0)


ap = argparse.ArgumentParser(); ap.add_argument("tags", nargs="+"); ap.add_argument("--ref", default=None); ap.add_argument("--n", type=int, default=25); a = ap.parse_args(); ref = a.ref or a.tags[0]
T = json.loads(Path("docs/cross_effector_wm_6_1/TEST4_61.json").read_text())["trials"]; groups = list(dict.fromkeys(e["group"] for e in T)); sel = {}
for g in groups:                                                                                 # first n valid (by the reference run) per group
    rs = [(e, row(ref, e)) for e in T if e["group"] == g]; sel[g] = [e for e, r in rs if r and r["valid"]][:a.n]
    pend = sum(r is None for _, r in rs); print(f"{g:24s} scored {len(sel[g])} (reference: {sum(1 for _, r in rs if r and r['valid'])} valid, {pend} not run)")
print("\n" + "group".ljust(24) + "".join(t.ljust(22) for t in a.tags))
tot = {t: [0, 0, 0, 0] for t in a.tags}
for g in groups:
    line = g.ljust(24)
    for t in a.tags:
        R = [row(t, e) for e in sel[g]]; done = [r for r in R if r]; s = sum(r["success"] for r in done); l = sum(r["lost"] for r in done)
        line += f"{s}/{len(done)} (lost {l})".ljust(22); tot[t][0] += s; tot[t][1] += len(done); tot[t][2] += l; tot[t][3] += sum(r["dec"] for r in done)
    print(line)
print("ALL".ljust(24) + "".join(f"{v[0]}/{v[1]} ({100 * v[0] / max(1, v[1]):.0f}%)".ljust(22) for v in tot.values()))
print("decisions/trial".ljust(24) + "".join(f"{v[3] / max(1, v[1]):.1f}".ljust(22) for v in tot.values()))
for t in a.tags:
    if t == ref:
        continue
    x = y = 0
    for g in groups:
        for e in sel[g]:
            p, q = row(ref, e), row(t, e)
            if p and q:
                x += p["success"] and not q["success"]; y += q["success"] and not p["success"]
    n = x + y; pv = min(1.0, 2 * sum(comb(n, i) for i in range(min(x, y) + 1)) / 2 ** n) if n else 1.0
    print(f"paired vs {ref}: {t}: {ref} only {x}, {t} only {y}, two-sided sign test p = {pv:.3g}")
