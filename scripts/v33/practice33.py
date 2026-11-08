"""Phase 3.3 practice set for on-policy world-model data (never evaluated as a result): the 3.2 scene generator with its own salt (scenes disjoint from
the benchmark and the dev set), seen-split grasps only (all of them, cycling), 12 trials per tool (task-family mix as the benchmark).
  python scripts/v33/practice33.py   -> docs/cross_effector_wm_3_3/PRACTICE_33.json"""
import hashlib, json, sys, time
from pathlib import Path

import numpy as np
sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v32")
from opportunistic_play.bench210b.goals210b import sample_trial
from manifest32 import BANK, CATS, FAM, OBJECTS, POOL, SHORT, obj

K = 12


def main():
    O = {o: obj(o) for o in OBJECTS}; tools = [t for t, v in BANK["tools"].items() if v["included"]]; trials = []
    for i, tool in enumerate(tools):
        G = sorted(g for g, v in BANK["grasps"].items() if v["tool"] == tool and v["split"] == "train")
        for k in range(K):
            gid = G[k % len(G)]; fam = FAM[k % 3]; asset = OBJECTS[(5 * i + k + 3) % 15]; cat = CATS[(i + k + 2) % 8]; scene = f"pr33_{tool[4:12]}_{k:02d}"
            rng = np.random.default_rng(int(hashlib.sha256((scene + ":33prac").encode()).hexdigest(), 16) % 2 ** 32); V, com_b, size, table = O[asset]
            t0 = sample_trial(scene, k // 3, asset, tool, fam, V, com_b, size, table, None if cat == "none" else POOL["pools"]["eval"][cat], rng)
            tid = f"pr33_{gid.replace(':', '-')}_{k:02d}_{SHORT[fam]}"
            trials.append(dict(t0, id=tid, pair_id=tid, scene_id=scene, grasp_id=gid, grasp_split="seen", seed=0, constraint=cat, grasp_family=BANK["grasps"][gid]["family"], affordance=BANK["grasps"][gid]["affordance"], slot=0, entry_k=k))
    body = dict(kind="phase33_practice", frozen=time.strftime("%Y-%m-%d %H:%M CET"), bank_sha=BANK["sha256"], n=len(trials), trials=trials, design="per tool 12 trials, seen grasps cycling, own salt; on-policy WM data only")
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest(); out = Path("docs/cross_effector_wm_3_3/PRACTICE_33.json"); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(body, default=float)); tmp.replace(out)
    print(len(trials), "practice trials", body["sha256"][:12])


if __name__ == "__main__":
    main()
