"""Phase 3.9 grasp bank G39 (PLAN_39.md §3): CATALOG_35 copied unchanged (ids asset:g<k>) plus, for each of the 20 core tools, up to 8 more
grasps (ids asset:h<k>) from the same geometric proposal generator (grasps32/proposals.propose, n = 1600, seed 0, as CATALOG_35), stratified
over family x station tercile x roll sextant (stratified_pick, seed 39), passing the same geometric screens and the Phase 3.5 mount check
(tool surface >= 2 cm above the table at the start pose) and distinct from every grasp already kept (another family, or station
difference > 0.08, or roll difference > 30 deg). No outcome labels are used.
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v39/catalog39.py -> docs/cross_effector_wm_3_9/CATALOG_39.json"""
import copy, hashlib, json, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v35")
from catalog35 import CORE210B, prior_of
from opportunistic_play.envs.effectors import ensure_registered
from opportunistic_play.envs.physical_tool import tool_assets
from opportunistic_play.grasps32.proposals import propose, stratified_pick

N_NEW = 8


def distinct(p, kept):
    for c in kept:
        if c["family"] != p["family"]:
            continue
        dr = abs((np.degrees(p["roll"]) - c["roll_deg"] + 180.0) % 360.0 - 180.0)
        if abs(p["station_frac"] - c["station_frac"]) <= 0.08 and dr <= 30.0:
            return False
    return True


def main():
    t0 = time.time(); C35 = json.load(open("docs/cross_effector_wm_3_5/CATALOG_35.json")); C = copy.deepcopy(C35); T_WG0 = np.asarray(C35["T_WG_start"], float)
    for gid in C["grasps"]:
        C["grasps"][gid]["bank"] = "CATALOG_35"
    for asset in CORE210B:
        eid = f"ycb:{asset}"; ensure_registered(eid); V = tool_assets(asset, "hull")["V_mesh"]; props, reg = propose(V, prior_of(asset), n=1600, seed=0)
        kept = [dict(family=C["grasps"][g]["family"], station_frac=C["grasps"][g]["station_frac"], roll_deg=C["grasps"][g]["roll_deg"]) for g in C["tools"][eid]["grasp_ids"]]; new = []
        for p in stratified_pick(props, k=96, seed=39):
            if len(new) >= N_NEW:
                break
            T = np.asarray(p["T_GT"]); Pw = (T_WG0 @ np.c_[(T[:3, :3] @ V.T).T + T[:3, 3], np.ones(len(V))].T).T[:, :3]
            if Pw[:, 2].min() < 0.02 or not distinct(p, kept):
                continue
            k = len(new); gid = f"{asset}:h{k}"; d = np.linalg.norm((T[:3, :3] @ V.T).T + T[:3, 3], axis=1)
            C["grasps"][gid] = dict(id=gid, tool=eid, k=100 + k, family=p["family"], affordance=p["affordance"], station_frac=round(p["station_frac"], 4), roll_deg=round(float(np.degrees(p["roll"])), 1), depth=p["depth"], width=round(float(p["width"]), 4),
                                    exposed=p["exposed"], T_GT=T.round(6).tolist(), tip_reach_m=round(float(d.max()), 4), reference=False, bank="G39")
            new.append(gid); kept.append(dict(family=p["family"], station_frac=p["station_frac"], roll_deg=float(np.degrees(p["roll"]))))
        C["tools"][eid] = dict(C["tools"][eid], grasp_ids_39=C["tools"][eid]["grasp_ids"] + new)
        fams = [C["grasps"][g]["family"] for g in C["tools"][eid]["grasp_ids_39"]]
        print(f"{asset:28s} G39 {len(C['tools'][eid]['grasp_ids_39']):2d} grasps ({len(new)} new): {dict((f, fams.count(f)) for f in sorted(set(fams)))}", flush=True)
    C.update(kind="phase39_catalog", version=1, frozen=time.strftime("%Y-%m-%d %H:%M CET"), rule39=__doc__.split("\n")[0:5], core39=[f"ycb:{a}" for a in CORE210B], catalog35_sha=C35["sha256"], n_grasps=len(C["grasps"]), seconds=round(time.time() - t0, 1))
    C.pop("sha256", None); C["sha256"] = hashlib.sha256(json.dumps(C, sort_keys=True).encode()).hexdigest()
    out = Path("docs/cross_effector_wm_3_9/CATALOG_39.json"); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(C)); tmp.replace(out)
    print("grasps", C["n_grasps"], "G39 core", sum(len(C["tools"][f"ycb:{a}"]["grasp_ids_39"]) for a in CORE210B), "sha", C["sha256"][:12])


if __name__ == "__main__":
    main()
