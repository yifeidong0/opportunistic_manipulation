"""Phase 5.8 evaluation root suites, frozen 2026-11-27 before any Phase 5.8 closed-loop run (DECISIONS_58 I13); same independence checks as
scripts/v56/manifest56.conf (scene seeds unique, no clash with Phase 5.0-5.5b recorded seeds or Phase 5.5 panels, no result files) plus no
result files in Phase 5.6 / 5.7 / 5.8:
  smoke58 696-707 x 3 tasks (36 trials per arm): Gate A smoke arms and Gate A/B development selection;
  gbcl58  708-719 x 3 tasks per combination: Gate B closed loop (training combinations c, d, e; held-out a only after selection is frozen);
  conf58  672-695 x 3 tasks (72 trials, the Conf57 task balance): Gate C confirmation, run once per finalist after selection is frozen.
-> results/phase_5_8/manifests/splits58.json (not rewritten if present)."""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, "scripts/v56")
import manifest56 as M

SUITES = dict(smoke58=((696, 707), "Gate A smoke arms and Gate A/B development selection (development data once used)"),
              gbcl58=((708, 719), "Gate B closed loop per combination; held-out combination a only after the selection is frozen"),
              conf58=((672, 695), "Gate C fresh confirmation: finalists + O-MLP + O-DiT + reference, each run once"))
p = Path("results/phase_5_8/manifests/splits58.json")
if p.exists():
    print("exists")
else:
    out = dict(created=time.strftime("%Y-%m-%d %H:%M:%S %Z"))
    for name, ((lo, hi), use) in SUITES.items():
        M.CONF = (lo, hi); c = M.conf(); c["used_by"] = use
        c["existing_phase56_58_files"] = sorted(str(f) for r in range(lo, hi + 1) for d in ("results/phase_5_6", "results/phase_5_7", "results/phase_5_8") for f in Path(d).rglob(f"root_{r}.json"))[:10]
        out[name] = c
    p.parent.mkdir(parents=True, exist_ok=True); p.with_suffix(".tmp").write_text(json.dumps(out, indent=1)); os.replace(p.with_suffix(".tmp"), p); print(json.dumps(out)[:2500])
