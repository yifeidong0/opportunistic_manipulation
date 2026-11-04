"""Block until every H1 play dataset of an arm (5 objects x 2 effectors B) has at least --ticks simulated ticks on disk (read from index.json).
  python scripts/v210b/wait_play210b.py --arm E --seed 1 --ticks 5000"""
import argparse, json, time
from pathlib import Path
import numpy as np
SP = json.load(open("docs/cross_effector_wm_2_11/SPLITS_210B.json")); T = list(SP["targets"]["train"]); np.random.default_rng(2101).shuffle(T)
ap = argparse.ArgumentParser(); ap.add_argument("--arm", required=True); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--ticks", type=int, default=5000); ap.add_argument("--val", action="store_true"); a = ap.parse_args()
objs = T[5:8] if a.val else T[:5]
def ok(o, b):
    f = Path(f"results/oplay210b/play/{'val' if a.val else a.arm + '/s' + str(a.seed)}/{o}/{b.split(':')[1]}/ds/index.json")
    return f.exists() and json.loads(f.read_text())["ticks"] >= a.ticks
while not all(ok(o, b) for o in objs for b in SP["tools"]["b_effectors"]):
    time.sleep(60)
print("ready", a.arm, a.ticks, flush=True)
