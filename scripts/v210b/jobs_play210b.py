"""H1 play job list (rebuilt from disk: a dataset at its budget is skipped; a partial one resumes from its index.json).
Per adaptation effector B: 5 play objects x arms A-F x 5,000 ticks (= 25k per arm and B), seed s; validation: uniform play on 3 other training objects
x 4,000 ticks, seed 99 (the fixed WM validation panel). Objects: a seeded shuffle of the training targets (first 5 play, next 3 validation).
  python scripts/v210b/jobs_play210b.py --seed 1 --snap s3 [--arms ABCDEF] -> jobs/p210b_play_s1.txt"""
import argparse, json
from pathlib import Path
import numpy as np
SP = json.load(open("docs/cross_effector_wm_2_11/SPLITS_210B.json")); T = list(SP["targets"]["train"]); np.random.default_rng(2101).shuffle(T)
PLAY, VAL = T[:5], T[5:8]
ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--snap", required=True); ap.add_argument("--arms", default="ABCDEF"); ap.add_argument("--budget", type=int, default=5000)
a = ap.parse_args(); E = f"env PYTHONPATH=results/oplay210b/snap/{a.snap}/src OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json"; L = []
import subprocess
RUN = subprocess.run(["systemctl", "--user", "list-units", "bdex-p210b_play*", "--no-legend", "--plain"], capture_output=True, text=True).stdout


def done(out, budget):
    f = Path(out) / "index.json"; return f.exists() and json.loads(f.read_text())["ticks"] >= budget


for obj in PLAY:
    for arm in a.arms:
        for b in SP["tools"]["b_effectors"]:
            bn = b.split(":")[1]; out = f"results/oplay210b/play/{arm}/s{a.seed}/{obj}/{bn}/ds"
            if not done(out, a.budget) and f"p210b_play_{arm}{a.seed}_{bn}_{obj}" not in RUN:
                L.append(f"p210b_play_{arm}{a.seed}_{bn}_{obj} 3G -- {E} python -m opportunistic_play.play.play210b --asset {obj} --tool {b} --arm {arm} --budget {a.budget} --seed {a.seed} --out {out}")
if a.seed == 1:
    for obj in VAL:
        for b in SP["tools"]["b_effectors"]:
            bn = b.split(":")[1]; out = f"results/oplay210b/play/val/{obj}/{bn}/ds"
            if not done(out, 4000) and f"p210b_play_val_{bn}_{obj}" not in RUN:
                L.insert(0, f"p210b_play_val_{bn}_{obj} 3G -- {E} python -m opportunistic_play.play.play210b --asset {obj} --tool {b} --arm A --budget 4000 --seed 99 --out {out}")
f = Path(f"jobs/p210b_play_s{a.seed}.txt"); f.write_text("".join(x + "\n" for x in L)); Path(str(f) + ".done").unlink(missing_ok=True); print(f, len(L), "jobs; play", PLAY, "val", VAL)
