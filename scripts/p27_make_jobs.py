"""Phase 2.7 stage 2: zero-shot from the cube — Phase 2.5 final planner (L40 + W40, hybrid two-stage + brace) on the 12 target objects,
4 training effectors, 5 starts; round objects get yaw goals only. Writes jobs/p27_zeroshot.txt."""
import json, re
from pathlib import Path
O = json.load(open("configs/oplay/objects_2_7.json"))["objects"]; E = ["013_apple", "004_sugar_box", "040_large_marker", "030_fork"]
line = [l for l in Path("jobs/p25_eval.txt").read_text().splitlines() if "p25_ev_hyb_" in l][0]
L = re.search(r"--library (.*?) --eval-seeds", line).group(1); PJ = re.search(r"--planner-json '(.*?)'", line).group(1)
out = ["# Phase 2.7 zero-shot from cube knowledge: L40 + W40 on 12 target objects x 4 effectors, 5 starts (round objects: yaw goals only)"]
for o in O:
    g = "yaw" if "flip90" not in o["goals"] else "standard"
    for e in E:
        out.append(f"p27_zs_{o['asset']}_{e} 3G -- python -m opportunistic_play.cli eval-mpc --config src/opportunistic_play/configs/phase22_step.yaml --policy skill_hybrid --checkpoint results/oplay25/wm/w40 --effector ycb:{e} --fixture step --library {L} --eval-seeds 5 --max-actions 300 --goals {g} --object mesh:{o['asset']} --planner-json '{PJ}' --out results/oplay27/eval_zs/hyb_w40_cube_a300/{o['asset']}/{e} --video-every 2 --label p27_zs")
Path("jobs/p27_zeroshot.txt").write_text("\n".join(out) + "\n"); print(len(out) - 1, "cells")
