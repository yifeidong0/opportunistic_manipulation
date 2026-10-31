"""Write the Phase 2.4 final job file for one planner configuration (used for the combination cells and the showcase video).
  python scripts/p24_make_final.py <name> <policy: skill_template|skill_hybrid> '<planner json>' [--checkpoint results/oplay22/wm/g2wide] [--actions 300]
Cells: 4 in-domain effectors x 10 starts (eval30), 5 held-out x 5 starts (eval_ood30), 11 other training + 4 new effectors x 5 starts (eval_show).
Every trial is recorded with per-tick frames so the showcase can pick successes for any effector."""
import argparse, re
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("policy"); ap.add_argument("planner"); ap.add_argument("--checkpoint", default="results/oplay22/wm/g2wide"); ap.add_argument("--actions", type=int, default=300)
ap.add_argument("--out", default=None); ap.add_argument("--skip-in", action="store_true", help="in-domain cells already exist under eval30/<name>_a300"); a = ap.parse_args()
lib = re.search(r"--library (.*?) --eval-seeds", Path("jobs/p24_r3.txt").read_text().splitlines()[1]).group(1)
IN = ["004_sugar_box", "013_apple", "030_fork", "040_large_marker"]
OOD = ["009_gelatin_box", "057_racquetball", "043_phillips_screwdriver", "007_tuna_fish_can", "037_scissors"]
SHOW = ["005_tomato_soup_can", "031_spoon", "061_foam_brick", "017_orange", "044_flat_screwdriver", "065-a_cups", "008_pudding_box", "056_tennis_ball", "042_adjustable_wrench", "010_potted_meat_can", "015_peach",
        "006_mustard_bottle", "011_banana", "014_lemon", "032_knife"]
ck = f" --checkpoint {a.checkpoint}" if a.policy != "skill_template" else ""
lines = [f"# Phase 2.4 final cells for {a.name}: {a.policy} {a.planner} @{a.actions}"]
for grp, effs, starts in ([] if a.skip_in else [("eval30", IN, 10)]) + [("eval_ood30", OOD, 5), ("eval_show", SHOW, 5)]:
    for e in effs:
        lines.append(f"p24_fin_{a.name}_{e} 3G -- python -m opportunistic_play.cli eval-mpc --config src/opportunistic_play/configs/phase22_step.yaml --policy {a.policy}{ck} --effector ycb:{e} --fixture step --library {lib} "
                     f"--eval-seeds {starts} --max-actions {a.actions} --planner-json '{a.planner}' --out results/oplay24/{grp}/{a.name}_a{a.actions}/{e} --video-every 1 --label fin_{a.name}")
out = Path(a.out or f"jobs/p24_final_{a.name}.txt"); out.write_text("\n".join(lines) + "\n"); print(out, len(lines) - 1, "cells")
