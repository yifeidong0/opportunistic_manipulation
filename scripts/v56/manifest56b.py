"""Phase 5.6 second fresh confirmation suite Conf56b (roots 624-647 x 3 tasks), frozen 02:28 after Conf56 was used and before any further
selection (DECISIONS G12); same independence checks as scripts/v56/manifest56.py (Phase 5.0-5.5b recorded seeds, Phase 5.5 panels, no existing files).
-> results/phase_5_6/manifests/splits56b.json (not rewritten if present)."""
import json, os, time
from pathlib import Path
import manifest56 as M

M.CONF = (624, 647)
p = Path("results/phase_5_6/manifests/splits56b.json")
if p.exists():
    print("exists")
else:
    c = M.conf(); c["used_by"] = "at most one further learned variant (Phase 5.6 exploratory batches after Conf56), plus the frozen C_all baseline"
    existing56 = sorted(str(f) for r in range(624, 648) for f in Path("results/phase_5_6").rglob(f"root_{r}.json"))
    c["existing_phase56_files"] = existing56[:10]
    M.atomic(p, dict(created=time.strftime("%Y-%m-%d %H:%M:%S %Z"), conf56b=c)); print(json.dumps(c, indent=1))
