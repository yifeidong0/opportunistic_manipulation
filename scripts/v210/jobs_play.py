"""RQ2 play job list: arms A-D with the adaptation tool (042_adjustable_wrench, a training tool absent from the base world model's data) on 10 training
objects (every other one of the sorted list), equal simulated-tick budgets; plus a uniform validation set on the other 11 objects (seed 7).
play210 resumes from its index.json and stops at the budget, so this list is safe to re-run.  python scripts/v210/jobs_play.py <snap> [seed]"""
import json, sys
S = json.load(open("docs/cross_effector_wm_2_10/SPLITS_210.json")); O = sorted(S["targets"]["train"]); A10 = O[::2]; V11 = O[1::2]; snap = sys.argv[1]; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1; T = "ycb:042_adjustable_wrench"; L = []
env = f"env PYTHONPATH=results/oplay210/snap/{snap}/src OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json"
for arm in "ABCD":
    for o in A10:
        L.append(f"p210pl_{arm}{seed}_{o[:40]} 3G -- {env} python -m opportunistic_play.play.play210 --asset {o} --tool {T} --arm {arm} --budget 15000 --decisions 4 --seed {seed} --out results/oplay210/play/{arm}{seed}/{o}/042_adjustable_wrench/ds")
if seed == 1:
    for o in V11:
        L.append(f"p210pl_V7_{o[:40]} 3G -- {env} python -m opportunistic_play.play.play210 --asset {o} --tool {T} --arm A --budget 3000 --decisions 4 --seed 7 --out results/oplay210/play/val7/{o}/042_adjustable_wrench/ds")
open(f"jobs/p210_play_s{seed}.txt", "w").write("\n".join(L) + "\n"); print(len(L), "jobs")
