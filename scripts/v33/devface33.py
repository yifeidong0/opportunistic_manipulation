"""Phase 3.3 second development set, FACE-CHANGE goals only (exploratory follow-up after the benchmark): the 3.2 scene generator with its own salt
(scenes disjoint from the benchmark, DEVSET_33 and PRACTICE_33), seen non-matrix grasps (the DEVSET_33 grasps), per grasp 4 trials (reorientation
face x 2, repose face x 2). -> docs/cross_effector_wm_3_3/DEVFACE_33.json"""
import hashlib, json, sys, time
from pathlib import Path

import numpy as np
sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v32"); sys.path.insert(0, "scripts/v33")
from opportunistic_play.bench210b.goals210b import sample_trial
from manifest32 import BANK, CATS, OBJECTS, POOL, SHORT, obj
from devset33 import dev_grasps


def main():
    O = {o: obj(o) for o in OBJECTS}; tools = [t for t, v in BANK["tools"].items() if v["included"]]; trials = []
    for i, tool in enumerate(tools):
        for j, gid in enumerate(dev_grasps(tool)):
            for k, (fam, idx) in enumerate((("reorientation", 1), ("repose", 1), ("reorientation", 3), ("repose", 3))):
                asset = OBJECTS[(5 * i + 4 * j + 3 * k + 11) % 15]; cat = CATS[(i + 3 * j + k + 3) % 8]; scene = f"df33_{tool[4:12]}_{j}_{k:02d}"
                rng = np.random.default_rng(int(hashlib.sha256((scene + ":33face").encode()).hexdigest(), 16) % 2 ** 32); V, com_b, size, table = O[asset]
                t0 = sample_trial(scene, idx, asset, tool, fam, V, com_b, size, table, None if cat == "none" else POOL["pools"]["eval"][cat], rng)
                tid = f"df33_{gid.replace(':', '-')}_{k:02d}_{SHORT[fam]}"
                trials.append(dict(t0, id=tid, pair_id=tid, scene_id=scene, grasp_id=gid, grasp_split="seen", seed=0, constraint=cat, grasp_family=BANK["grasps"][gid]["family"], affordance=BANK["grasps"][gid]["affordance"], slot=j, entry_k=k + 6))
    body = dict(kind="phase33_devface", frozen=time.strftime("%Y-%m-%d %H:%M CET"), bank_sha=BANK["sha256"], n=len(trials), trials=trials, design="face-change goals only; DEVSET_33 grasps; own salt")
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest(); out = Path("docs/cross_effector_wm_3_3/DEVFACE_33.json"); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(body, default=float)); tmp.replace(out)
    from collections import Counter
    print(len(trials), "face trials", dict(Counter(t.get("stratum") for t in trials)), body["sha256"][:12])


if __name__ == "__main__":
    main()
