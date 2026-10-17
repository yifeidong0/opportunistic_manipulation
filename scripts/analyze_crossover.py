"""Crossover analysis: how the useful (tool, grasp) options change with B's physical parameters.

  python scripts/analyze_crossover.py  -> results/crossover/summary.json
SlotExtractAlign: stage 2 (dock) for B mass in {0.1, 0.3, 0.6, 1.0} kg x mu_B {0.3, 0.7}.
RecessedDialAndSlide: stage 1 (turn) for mass {0.1, 0.3, 0.6} x mu_B {0.25, 0.5}.
For every variant: success rate per tool and per grasp position (rear / middle / front of the handle), grasp-failure
rate, and the best option; plus, when rows_phys.jsonl exists, how well the transmissible force separates successes.
"""

import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path("results/crossover")


def gpos(g):
    m = re.search(r"([+-]\d+)mm", g)
    s = int(m.group(1)) if m else 0
    return "rear" if s < -5 else ("front" if s > 5 else "middle")


def main():
    out = {}
    for d in sorted(ROOT.glob("*_m*_mu*")):
        task_dir = next(d.glob("*/"), None)
        if task_dir is None:
            continue
        f = task_dir / ("rows_phys.jsonl" if (task_dir / "rows_phys.jsonl").exists() else "rows.jsonl")
        rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        rows = [r for r in rows if r.get("cid") != "__screen__"]
        fam, m, mu = re.match(r"(\w+)_m([\d.]+)_mu([\d.]+)", d.name).groups()
        stage = 2 if fam == "slot" else 1
        R = [r for r in rows if r["stage"] == stage]
        if not R:
            continue
        by_tool, by_grasp, by_tg = defaultdict(list), defaultdict(list), defaultdict(list)
        gf = []
        for r in R:
            ok = bool(r["eval"].get(f"stage{stage}"))
            by_tool[r["tool"]].append(ok)
            by_grasp[gpos(r["grasp"])].append(ok)
            by_tg[(r["tool"], gpos(r["grasp"]))].append(ok)
            gf.append(r.get("grasp_rot_drift_deg", 0) > 5 or r.get("grasp_drift_m", 0) > 0.01)
        best = max(by_tg, key=lambda k: (np.mean(by_tg[k]), len(by_tg[k])))
        out.setdefault(fam, []).append(dict(
            mass=float(m), mu=float(mu), n=len(R), success=float(np.mean([any(x) for x in [by_tool[t] for t in by_tool]])),
            option_success=float(np.mean([bool(r["eval"].get(f"stage{stage}")) for r in R])),
            grasp_failure_rate=float(np.mean(gf)),
            by_tool={t: float(np.mean(v)) for t, v in by_tool.items()},
            by_grasp={g: float(np.mean(v)) for g, v in by_grasp.items()},
            by_tool_grasp={f"{t}|{g}": float(np.mean(v)) for (t, g), v in by_tg.items()},
            best=f"{best[0]}|{best[1]}"))
    for fam in out:
        out[fam].sort(key=lambda e: (e["mu"], e["mass"]))
        print(f"== {fam}")
        for e in out[fam]:
            print(f"  m={e['mass']:.1f} mu={e['mu']:.2f} n={e['n']:3d} options ok {e['option_success']:.2f} grasp-fail "
                  f"{e['grasp_failure_rate']:.2f} | grasp {({k: round(v, 2) for k, v in e['by_grasp'].items()})} | best {e['best']}")
    (ROOT / "summary.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
