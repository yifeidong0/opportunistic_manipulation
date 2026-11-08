"""Phase 3.1 benchmark manifest (section 8.2): 3 tools x (2 seen + 2 held-out grasps / tool) x 3 target objects x 2 fixture settings x 3 task
families x 2 seeds = 432 requested trials per attachment condition. Goals / starts / fixtures by the Phase 2.10b rules (bench210b/goals210b.py:
random stable starts in the start region, goal by family, 30 deg / 3 cm tolerances; fixtures from the 2.10b training single-fixture recipes).
Frozen before any evaluation -> docs/cross_effector_wm_3_1/MANIFEST_31.json (sha in the file).
  python scripts/v31/manifest31.py [--seeds 2]"""
import argparse, hashlib, json, time
from itertools import product
from pathlib import Path

import numpy as np
import sys
sys.path.insert(0, "src")
from opportunistic_play.bench210b.goals210b import CLEAR, STABLE, TOL, sample_trial, stable_table
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec

TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); SP = json.load(open("docs/cross_effector_wm_2_11/SPLITS_210B.json")); BANK = json.load(open("docs/cross_effector_wm_3_1/GRASP_SPLIT_31.json"))
OBJECTS = ["036_wood_block", "061_foam_brick", "Schleich_African_Black_Rhino"]; FAM = ("reorientation", "reposition", "repose"); SHORT = dict(reorientation="rot", reposition="pos", repose="pose")


def obj(asset):
    o = ObjectModel.from_spec(object_spec(TB, asset)); return np.asarray(o.hull.vertices, float), np.asarray(o.hull.center_mass, float), float(o.size), stable_table(TB["objects"][asset])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seeds", type=int, default=2); ap.add_argument("--per-split", type=int, default=2); a = ap.parse_args()
    grasps = {}
    for tool in BANK["tools"]:
        G = [(gid, g) for gid, g in BANK["grasps"].items() if g["tool"] == tool]; rng = np.random.default_rng(int(hashlib.sha256((tool + ":31").encode()).hexdigest(), 16) % 2 ** 32)
        for split in ("train", "test"):
            c = [gid for gid, g in G if g["split"] == split]; rng.shuffle(c); grasps[(tool, split)] = sorted(c[:a.per_split])
    cells = {}; O = {o: obj(o) for o in OBJECTS}; fpool = SP["fixtures"]["train"]; n = 0
    for tool, split in grasps:
        for gid in grasps[(tool, split)]:
            for asset, fs, fam in product(OBJECTS, ("none", "fix"), FAM):
                name = f"g31_{gid.replace(':', '-')}_{asset[:12]}_{fs}_{SHORT[fam]}"; rng = np.random.default_rng(int(hashlib.sha256((name + ":31").encode()).hexdigest(), 16) % 2 ** 32); V, com_b, size, table = O[asset]; trials = []
                for s in range(a.seeds):
                    t = sample_trial(f"{name}_{s:02d}", s, asset, tool, fam, V, com_b, size, table, None if fs == "none" else fpool, rng); t.update(grasp_id=gid, grasp_split=("seen" if split == "train" else "held_out"), seed=s, pair_id=f"{name}_{s:02d}"); trials.append(t); n += 1
                cells[name] = dict(family=fam, fixtures=fs, tool=tool, grasp_id=gid, grasp_split=("seen" if split == "train" else "held_out"), target=asset, trials=trials)
    rej = {}
    for c in cells.values():
        for t in c["trials"]:
            for k, v in t["rejected"].items():
                rej[k] = rej.get(k, 0) + v
    body = dict(kind="phase31", version="3.1", frozen=time.strftime("%Y-%m-%d %H:%M CET"), bank_sha=BANK.get("sha256"), splits_sha=SP["sha256"], grasps={f"{k[0]}|{k[1]}": v for k, v in grasps.items()}, objects=OBJECTS, rules=dict(stable=STABLE, clear=CLEAR, tol=TOL, min_rot_deg=60, min_disp_m=0.06, max_actions=600, acquisition_attempts=2), cells=cells, n=n, rejected=rej)
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest(); out = Path("docs/cross_effector_wm_3_1/MANIFEST_31.json"); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(body, default=float)); tmp.replace(out)
    print(len(cells), "cells", n, "trials per condition; grasps", {f"{k[0]}|{k[1]}": v for k, v in grasps.items()}, "rejected draws", rej, body["sha256"][:12])


if __name__ == "__main__":
    main()
