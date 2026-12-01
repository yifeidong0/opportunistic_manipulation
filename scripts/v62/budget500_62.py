"""Phase 6.2 per-combination simulation budget of our counterfactual play at 500 transitions (user 12-01 13:05, DECISIONS E37): for every cell,
the simulated control steps (ticks + settle ticks, budget62 accounting) of the first 500 v3 transitions of results/phase_6_1/data in train61 order.
Coverage-driven and goal-free play are collected until each combination has spent this budget (not 500 of their own transitions).
  python scripts/v62/budget500_62.py -> results/phase_6_2/subsets/budget_ours500.json  {"info": ..., "budget": {cell: steps}, "short": {cell: n}}"""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, "scripts/v62"); import budget62 as B
N = 500; out = Path("results/phase_6_2/subsets/budget_ours500.json"); bud, short = {}, {}; t0 = time.time()
cells = sorted(json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"])
for i, c in enumerate(cells):
    E = B.cell_entries("results/phase_6_1/data", c, "v3")[:N]
    if len(E) < N:
        short[c] = len(E)
    if E:
        bud[c] = sum(e[4] for e in E) * N // len(E)          # a short cell is scaled to 500 at its own mean steps per transition
    if i % 100 == 0:
        print(time.strftime("%H:%M:%S"), i, len(cells), flush=True)
info = dict(n=N, version="v3", data="results/phase_6_1/data", cells=len(bud), short=len(short), mean_steps_per_transition=round(sum(bud.values()) / N / max(1, len(bud)), 2), wall_s=round(time.time() - t0))
out.parent.mkdir(parents=True, exist_ok=True); t = out.with_suffix(".tmp"); t.write_text(json.dumps(dict(info=info, budget=bud, short=short), indent=0)); os.replace(t, out)
print("BUDGET500_DONE", json.dumps(info), flush=True)
