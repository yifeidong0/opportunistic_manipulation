"""Showcase grids for the Phase 2.5 / 2.6 / 2.7 pages from finished evaluation cells (one measured success per grid cell).
  python scripts/p567_showcase.py 25|26|27"""
import json, sys, subprocess
from pathlib import Path
ph = sys.argv[1]; cells = []; cols = 5
if ph == "25":
    S = json.load(open("configs/oplay/split_2_5.json"))
    for e in S["train"]: cells.append(dict(label=e.split("_", 1)[1].replace("_", " "), dir=f"results/oplay25/eval_train/hyb_w40_a300/{e}", tag=False))
    for e in S["test"]: cells.append(dict(label=e.split("_", 1)[1].replace("_", " "), dir=f"results/oplay25/eval_test/hyb_w40_a300/{e}", tag="test"))
    out = "results/oplay25/showcase/showcase_50_hyb_w40.mp4"; cols = 5
elif ph == "26":
    M = json.load(open("artifacts/cross-effector-wm-2-6/data/metrics.json"))
    for a in M["tools"]:
        cells.append(dict(label=a.split("_", 1)[1].replace("_", " "), dir=f"results/oplay25/eval_train/hyb_w40_a300/{a}", tag="default"))
        for v in M["variants"]: cells.append(dict(label=a.split("_", 1)[1].replace("_", " "), dir=f"results/oplay26/eval_var/hyb_w40_a300/{a}@{v}", tag=v))
    out = "results/oplay26/showcase/showcase_tools_x_grasps.mp4"; cols = 5
else:
    O = [o["asset"] for o in json.load(open("configs/oplay/objects_2_7.json"))["objects"]]; E = ["013_apple", "004_sugar_box", "040_large_marker", "030_fork"]
    pol = sys.argv[2] if len(sys.argv) > 2 else "eval_zs/hyb_w40_cube_a300"
    for o in O:
        for e in E: cells.append(dict(label=o.split("_", 1)[1].replace("_", " ") + " / " + e.split("_", 1)[1].replace("_", " "), dir=f"results/oplay27/{pol}/{o}/{e}", tag=False))
    out = f"results/oplay27/showcase/showcase_objects_{pol.split('/')[-1]}.mp4"; cols = 4
cj = Path(f"results/oplay{ph}/showcase/cells.json"); cj.parent.mkdir(parents=True, exist_ok=True); cj.write_text(json.dumps(cells))
subprocess.run([sys.executable, "-m", "opportunistic_play.reporting.showcase_video", out, "--cells", str(cj), "--cols", str(cols)], check=False)
