"""Phase 3.2 physical play: the Phase 3.1 collector (scripts/v31/play31.py, seen grasps of the 3.2 bank, acquisition -> half-speed transport ->
oracle-ranked contact candidates, tool state logged per tick) with scenes rotating over the 8 constraint types of FIXTURE_POOLS_32 (play pools,
disjoint from the evaluation pools): scene i uses type CAT[(i + offset) % 8], offset from the run seed; the recipe is realized around the object's
start hull (fixtures210.realize); 'none' = no fixture. Output layout identical to play31 (train28 shards).
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v32/play32.py --tool ycb:031_spoon --asset 061_foam_brick --bank docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json --split train --ticks 12000 --seed 3 --out results/phase_3_2/play/<tool>/<object>/train"""
import json, sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v31")
import play31 as P31
from opportunistic_play.bench210.fixtures210 import realize
from opportunistic_play.envs.scenes29 import world_hull

POOL = json.load(open("docs/cross_effector_wm_3_2/FIXTURE_POOLS_32.json")); CATS = POOL["categories"]
_base_scene = P31.P29.Collector.scene


MAX_SCENES = 80                                                                 # stop rule (09:58): a run ends after 80 scenes even if the tick target is not reached (a tool that never yields contact data would loop forever)


def scene32(self, i):
    if i >= MAX_SCENES:
        print(f"stop: {MAX_SCENES} scenes reached before the tick target", flush=True); raise SystemExit(0)
    sc = _base_scene(self, i); cat = CATS[(i + int(self.a.seed)) % len(CATS)]; sc["constraint"] = cat; sc["arrangement"] = cat
    if cat == "none":
        sc["fixtures"] = []; return sc
    rng = np.random.default_rng(int(sc["seed"]) + 17); pool = POOL["pools"]["play"][cat]; Vs = world_hull(self.V, R.from_quat(sc["q_start_xyzw"]), sc["xy"]); boxes = None
    for _ in range(60):
        rec = pool[int(rng.integers(len(pool)))]; boxes, _turn = realize(rec, Vs)
        if boxes is not None:
            sc["recipe"] = rec["hash"]; break
    sc["fixtures"] = [dict(center=list(map(float, b["center"])), half=list(map(float, b["half"])), yaw=float(b.get("yaw", 0.0)), mu=float(b.get("mu", 0.6))) for b in (boxes or [])]
    if not boxes:
        sc["constraint"] = "none (no layout fitted)"
    return sc


P31.Collector31.scene = scene32
from opportunistic_play.envs.physical_tool import PhysicalToolGeometry
PhysicalToolGeometry.DEFAULT_TIP_RULE = "far_end"                                   # Phase 3.2: the exposed end is the working part

if __name__ == "__main__":
    P31.main()
