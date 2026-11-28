"""Phase 5.7 fresh confirmation suite Conf57 (roots 648-671 x 3 tasks), frozen 2026-11-27 ~07:20 before any run on it and before the Conf57 arms
are chosen from Dev55 evidence (DECISIONS H9); same independence checks as scripts/v56/manifest56.py (Phase 5.0-5.5b recorded seeds, Phase 5.5
panels, no existing result files in Phase 5.6 / 5.7). -> results/phase_5_7/manifests/splits57.json (not rewritten if present)."""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, "scripts/v56")
import manifest56 as M

M.CONF = (648, 671)
p = Path("results/phase_5_7/manifests/splits57.json")
if p.exists():
    print("exists")
else:
    c = M.conf(); c["used_by"] = "Phase 5.7 confirmation of the arms fixed in DECISIONS_57 H9 (each run once)"
    c["existing_phase56_57_files"] = sorted(str(f) for r in range(648, 672) for d in ("results/phase_5_6", "results/phase_5_7") for f in Path(d).rglob(f"root_{r}.json"))[:10]
    out = dict(created=time.strftime("%Y-%m-%d %H:%M:%S %Z"), conf57=c); p.parent.mkdir(parents=True, exist_ok=True)
    p.with_suffix(".tmp").write_text(json.dumps(out, indent=1)); os.replace(p.with_suffix(".tmp"), p); print(json.dumps(out)[:900])
