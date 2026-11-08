"""Phase 3.3 development set (disjoint from the Phase 3.2 benchmark): the Phase 3.2 scene generator with a new scene salt, the same 15 objects,
8 constraint types (evaluation fixture pool) and task-family mix (per 6 trials: reorientation yaw / face, reposition x 2, repose yaw / face),
but grasps = SEEN-split bank grasps that are NOT benchmark matrix grasps (held-out families never enter development).
Per included tool: 2 dev grasps (different families where possible) x 6 trials -> slot 0 = quick screen (102 trials), slots 0+1 = full dev (204).
  python scripts/v33/devset33.py   -> docs/cross_effector_wm_3_3/DEVSET_33.json"""
import hashlib, json, sys, time
from pathlib import Path

import numpy as np
sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v32")
from opportunistic_play.bench210b.goals210b import sample_trial
from manifest32 import BANK, CATS, FAM, OBJECTS, POOL, SHORT, obj

K = 6


def dev_grasps(tool):
    G = sorted([g for g, v in BANK["grasps"].items() if v["tool"] == tool and v["split"] == "train" and not v.get("matrix")])
    out = []
    for g in G:                                                                  # first pass: one per family
        if BANK["grasps"][g]["family"] not in [BANK["grasps"][x]["family"] for x in out]:
            out.append(g)
    out += [g for g in G if g not in out]
    return out[:2]


def main():
    O = {o: obj(o) for o in OBJECTS}; tools = [t for t, v in BANK["tools"].items() if v["included"]]; trials = []
    for i, tool in enumerate(tools):
        for j, gid in enumerate(dev_grasps(tool)):
            for k in range(K):
                fam = FAM[k % 3]; asset = OBJECTS[(5 * i + 4 * j + k + 7) % 15]; cat = CATS[(i + 3 * j + k + 5) % 8]; scene = f"d33_{tool[4:12]}_{j}_{k:02d}"
                rng = np.random.default_rng(int(hashlib.sha256((scene + ":33dev").encode()).hexdigest(), 16) % 2 ** 32); V, com_b, size, table = O[asset]
                t0 = sample_trial(scene, k // 3, asset, tool, fam, V, com_b, size, table, None if cat == "none" else POOL["pools"]["eval"][cat], rng)
                tid = f"d33_{gid.replace(':', '-')}_{k:02d}_{SHORT[fam]}"
                trials.append(dict(t0, id=tid, pair_id=tid, scene_id=scene, grasp_id=gid, grasp_split="seen", seed=0, constraint=cat, grasp_family=BANK["grasps"][gid]["family"], affordance=BANK["grasps"][gid]["affordance"], slot=j, entry_k=k))
    body = dict(kind="phase33_dev", frozen=time.strftime("%Y-%m-%d %H:%M CET"), bank_sha=BANK["sha256"], pools_sha=POOL["sha256"], tools=tools, n=len(trials), trials=trials,
                design="per tool 2 seen non-matrix grasps x 6 trials (rot yaw/face, pos x2, pose yaw/face); new scene salt; slot 0 = quick screen")
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest(); out = Path("docs/cross_effector_wm_3_3/DEVSET_33.json"); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(body, default=float)); tmp.replace(out)
    from collections import Counter
    print(len(trials), "trials;", dict(Counter((t["family"], t.get("stratum")) for t in trials)), dict(Counter(t["constraint"] for t in trials)), dict(Counter(t["grasp_family"] for t in trials)), body["sha256"][:12])


if __name__ == "__main__":
    main()
