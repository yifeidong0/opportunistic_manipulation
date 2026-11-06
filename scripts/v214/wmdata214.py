"""Symlink view of finished Phase 2.14 play sessions in the layout the world-model trainer and evaluator expect (root/<object>/<tool>__<ctx>/ds):
results/phase_2_14/wmdata/<arm>_s<seed>/... -> results/phase_2_14/play/<arm>/s<seed>/<ctx> (primary contexts) and results/phase_2_14/wmdata/ood_U_s1/...
for the held-out evaluation set (U play of the OOD contexts). Only COMPLETE sessions; re-run any time.
  python scripts/v214/wmdata214.py"""
import json, os
from pathlib import Path

D = json.load(open("results/phase_2_14/DESIGN_214.json")); n = 0
for arm in ("U", "G0c", "Ua", "Gg", "G0"):
    for s in (1, 2, 3):
        for c in D["primary"] + D["ood"]:
            src = Path(f"results/phase_2_14/play/{arm}/s{s}/{c}"); f = src / "index.json"
            if not f.exists() or json.load(open(f)).get("status") != "COMPLETE":
                continue
            ctx = D["contexts"][c]; tag = f"{arm}_s{s}" if c in D["primary"] else f"ood_{arm}_s{s}"; dst = Path(f"results/phase_2_14/wmdata/{tag}/{ctx['object']}/{ctx['tool'].split(':')[1]}__{c}/ds"); dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists():
                os.symlink(os.path.relpath(src, dst.parent), dst); n += 1
print("new symlinks", n)
