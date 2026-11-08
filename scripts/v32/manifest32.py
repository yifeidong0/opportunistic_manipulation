"""Phase 3.2 benchmark manifest (frozen before any evaluation). Per included tool i: matrix grasps seen S[0..2] and held-out H[0..2]; for slot j and
trial k = 0..11: task family FAM[k % 3], object OBJ[(4 j + k) % 15] rotated by the tool (5 i), constraint type CAT[(i + 3 j + k) % 8]; ONE scene per
(i, j, k) (start, goal, fixture boxes from the evaluation pool of that type) shared by S[j] and H[j] -> seen vs held-out grasps are paired on scenes.
Goals / starts / validity by the Phase 2.10b rules (30 deg / 3 cm). -> docs/cross_effector_wm_3_2/MANIFEST_32.json
  python scripts/v32/manifest32.py"""
import hashlib, json, sys, time
from pathlib import Path

import numpy as np
sys.path.insert(0, "src")
from opportunistic_play.bench210b.goals210b import CLEAR, STABLE, TOL, sample_trial, stable_table
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec

TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); BANK = json.load(open("docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json")); POOL = json.load(open("docs/cross_effector_wm_3_2/FIXTURE_POOLS_32.json"))
OBJECTS = ["036_wood_block", "061_foam_brick", "Schleich_African_Black_Rhino", "008_pudding_box", "003_cracker_box", "071_nine_hole_peg_test", "073-a_lego_duplo", "COAST_GUARD_BOAT", "Lego_Friends_Mia",
           "Thomas_Friends_Woodan_Railway_Henry", "Ecoforms_Plant_Container_QP_Turquoise", "3D_Dollhouse_Swing", "Great_Dinos_Triceratops_Toy", "BlackBlack_Nintendo_3DSXL", "Circo_Fish_Toothbrush_Holder_14995988"]
FAM = ("reorientation", "reposition", "repose"); SHORT = dict(reorientation="rot", reposition="pos", repose="pose"); CATS = POOL["categories"]; K = 12


def obj(asset):
    o = ObjectModel.from_spec(object_spec(TB, asset)); return np.asarray(o.hull.vertices, float), np.asarray(o.hull.center_mass, float), float(o.size), stable_table(TB["objects"][asset])


def main():
    O = {o: obj(o) for o in OBJECTS}; tools = [t for t, v in BANK["tools"].items() if v["included"]]; cells = {}; trials_all = []; scenes = 0
    for i, tool in enumerate(tools):
        S = BANK["tools"][tool]["matrix_seen"]; H = BANK["tools"][tool]["matrix_held_out"]
        for j in range(max(len(S), len(H))):
            for k in range(K):
                fam = FAM[k % 3]; asset = OBJECTS[(5 * i + 4 * j + k) % 15]; cat = CATS[(i + 3 * j + k) % 8]; scene = f"s32_{tool[4:12]}_{j}_{k:02d}"
                rng = np.random.default_rng(int(hashlib.sha256((scene + ":32").encode()).hexdigest(), 16) % 2 ** 32); V, com_b, size, table = O[asset]
                t0 = sample_trial(scene, k // 3, asset, tool, fam, V, com_b, size, table, None if cat == "none" else POOL["pools"]["eval"][cat], rng); scenes += 1
                for split, G in (("seen", S), ("held_out", H)):
                    if j >= len(G):
                        continue
                    gid = G[j]; tid = f"g32_{gid.replace(':', '-')}_{k:02d}_{SHORT[fam]}"; t = dict(t0, id=tid, pair_id=tid, scene_id=scene, grasp_id=gid, grasp_split=split, seed=0, constraint=cat, grasp_family=BANK["grasps"][gid]["family"], affordance=BANK["grasps"][gid]["affordance"], slot=j)
                    cells.setdefault(f"g32_{gid.replace(':', '-')}", dict(tool=tool, grasp_id=gid, grasp_split=split, trials=[]))["trials"].append(t); trials_all.append(t)
    body = dict(kind="phase32", version="3.2", frozen=time.strftime("%Y-%m-%d %H:%M CET"), bank_sha=BANK["sha256"], pools_sha=POOL["sha256"], tools=tools, objects=OBJECTS, constraints=CATS, families=list(FAM), rules=dict(stable=STABLE, clear=CLEAR, tol=TOL),
                design="per tool 3 seen + <= 3 held-out grasps x 12 trials; scene shared by seen / held-out grasp of the same slot", cells=cells, n=len(trials_all), n_scenes=scenes)
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest(); out = Path("docs/cross_effector_wm_3_2/MANIFEST_32.json"); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(body, default=float)); tmp.replace(out)
    from collections import Counter
    print(len(tools), "tools,", len(cells), "grasp cells,", len(trials_all), "trials per condition,", scenes, "scenes; by split", dict(Counter(t["grasp_split"] for t in trials_all)), "by constraint", dict(Counter(t["constraint"] for t in trials_all)), "objects", len(set(t["asset"] for t in trials_all)), body["sha256"][:12])


if __name__ == "__main__":
    main()
