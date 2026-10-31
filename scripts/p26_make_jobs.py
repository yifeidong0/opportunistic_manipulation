"""Phase 2.6 job files: grasp-pose variants of training tools, evaluated zero-shot with the Phase 2.5 library L40 and model W40.
Tools: 2 per hull family from the training split (seeded), variants deep / mid / flip / side (side only where a second extent fits the jaw).
Writes jobs/p26_eval.txt (hybrid final planner, 5 starts x 3 goals per tool x variant) and prints the tool list."""
import json, re, numpy as np
from pathlib import Path
import sys; sys.path.insert(0, "src")
from opportunistic_play.envs.effector_library import mount_from_hull
S = json.load(open("configs/oplay/split_2_5.json")); fam = S["families"]; train = S["train"]
rng = np.random.default_rng(26); tools = []
for f in sorted(set(fam.values())):
    m = sorted(e for e in train if fam[e] == f); rng.shuffle(m); tools += m[:2]
line = [l for l in Path("jobs/p25_eval.txt").read_text().splitlines() if "p25_ev_hyb_" in l][0]
L = re.search(r"--library (.*?) --eval-seeds", line).group(1); PJ = re.search(r"--planner-json '(.*?)'", line).group(1)
out = ["# Phase 2.6: grasp-pose variants (zero-shot, L40 + W40, hybrid final planner), 5 starts x 3 goals"]; cells = 0
for e in tools:
    for v in ("deep", "mid", "flip", "side"):
        if not mount_from_hull(e, variant=v).get("usable"):
            continue
        out.append(f"p26_var_{e}_{v} 3G -- python -m opportunistic_play.cli eval-mpc --config src/opportunistic_play/configs/phase22_step.yaml --policy skill_hybrid --checkpoint results/oplay25/wm/w40 --effector ycbg:{e}@{v} --fixture step --library {L} --eval-seeds 5 --max-actions 300 --planner-json '{PJ}' --out results/oplay26/eval_var/hyb_w40_a300/{e}@{v} --video-every 2 --label p26_var"); cells += 1
Path("jobs/p26_eval.txt").write_text("\n".join(out) + "\n"); print(len(tools), "tools", tools, cells, "cells")
