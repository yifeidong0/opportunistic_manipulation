"""Symlink view of finished Phase 2.13 play sessions in the layout the world-model trainer and evaluator expect (root/<object>/<tool>__<ctx>/ds):
results/phase_2_13/wmdata/<arm>_s<seed>/... -> results/phase_2_13/play/<arm>/s<seed>/<ctx>. Only COMPLETE sessions; re-run any time.
  python scripts/v213/wmdata213.py"""
import json, os
from pathlib import Path

D = json.load(open("results/phase_2_13/DESIGN_213.json")); n = 0
for arm in ("U", "S", "G0", "G1", "G1s"):
    for s in (1, 2, 3):
        for c in D["curriculum"]:
            src = Path(f"results/phase_2_13/play/{arm}/s{s}/{c}"); f = src / "index.json"
            if not f.exists() or json.load(open(f)).get("status") != "COMPLETE":
                continue
            ctx = D["contexts"][c]; dst = Path(f"results/phase_2_13/wmdata/{arm}_s{s}/{ctx['object']}/{ctx['tool'].split(':')[1]}__{c}/ds"); dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists():
                os.symlink(os.path.relpath(src, dst.parent), dst); n += 1
print("new symlinks", n)
