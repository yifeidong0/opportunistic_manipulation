"""Symlink view of finished Phase 2.15 play sessions for the trainers: results/phase_2_15/wmdata/<arm>_s<seed>/<object>/<tool>__<ctx>/ds.  python scripts/v215/wmdata215.py"""
import json, os
from pathlib import Path

D = json.load(open("results/phase_2_15/DESIGN_215.json")); n = 0
# the H1 control (G0c, seed 1, fixture contexts; DECISIONS 3) is training data too
for arm, s in (("G0cw", 1), ("Gvw", 2), ("G0c", 1)):
    for c in D["primary"]:
        src = Path(f"results/phase_2_15/play/{arm}/s{s}/{c}"); f = src / "index.json"
        if not f.exists() or json.load(open(f)).get("status") != "COMPLETE":
            continue
        ctx = D["contexts"][c]; dst = Path(f"results/phase_2_15/wmdata/{arm}_s{s}/{ctx['object']}/{ctx['tool'].split(':')[1]}__{c}/ds"); dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists():
            os.symlink(os.path.relpath(src, dst.parent), dst); n += 1
print("new symlinks", n)
