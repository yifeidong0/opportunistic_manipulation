"""Phase 6.1 geometry tables for PointNet conditioning (EXECUTION_61 §0, DECISIONS_61 D3), same construction as scripts/v58/geom58.py:
  obj   (n_obj, 256, 6)   object surface points + outward normals of the collision decomposition, body frame centred at the decomposition COM
  tool  (n_grasp, 256, 6) held tool + finger surface points + normals in the TCP frame for every grasp of GRASPS_61 (PhysicalToolGeometry with T_GT)
  fix   (n_fix, 128, 6)   fixture box surface points + normals in the box frame, one per fixture kind of mpc61.FIXTURES61
with id maps obj_ids (system id -> row), grasp_ids (grasp id -> row), fix_ids (kind -> row). Sampling seeds fixed (0).
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v61/geom61.py -> results/phase_6_1/geom61.npz"""
import json, os, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v58"); sys.path.insert(0, "scripts/v61")
import geom58 as GM

FIXTURES61 = dict(rail10=[0.15, 0.005, 0.005], rail20=[0.15, 0.010, 0.010], step8=[0.15, 0.030, 0.004], wall40=[0.15, 0.005, 0.020], rail15=[0.15, 0.0075, 0.0075], ledge15=[0.15, 0.015, 0.0075], ledge12=[0.15, 0.020, 0.006])   # every kind ever drawn: v1 + v2 (DW1) + the laptop rule (its D26)


def tool_cloud61(tool_id, T_GT):
    from opportunistic_play.envs.effectors import EFFECTORS, ensure_registered
    from opportunistic_play.envs.physical_tool import PhysicalToolGeometry, tool_assets
    ensure_registered(tool_id); info = tool_assets(EFFECTORS[tool_id]["asset"], "hull")
    return PhysicalToolGeometry(tool_id, info, np.asarray(T_GT, float), n_surface=GM.N_TOOL, seed=0).descriptor().astype(np.float32)


def main():
    A = json.loads(Path("docs/cross_effector_wm_6_1/ASSETS_61.json").read_text()); G = json.loads(Path("docs/cross_effector_wm_6_1/GRASPS_61.json").read_text())
    sids = sorted(A["systems"]); gids = sorted(G["grasps"]); fids = sorted(FIXTURES61)
    obj = []; com = []
    for s in sids:
        c, cm, _ = GM.object_cloud(A["systems"][s]["asset"]); obj.append(c); com.append(cm); print("obj", s, A["systems"][s]["asset"], flush=True)
    tool = [tool_cloud61(G["grasps"][g]["tool"], G["grasps"][g]["T_GT"]) for g in gids]; fix = [GM.box_cloud(FIXTURES61[k]) for k in fids]
    out = Path("results/phase_6_1/geom61.npz"); tmp = out.with_name("geom61.tmp.npz")
    np.savez(tmp, obj=np.stack(obj), obj_com=np.stack(com), tool=np.stack(tool), fix=np.stack(fix), obj_ids=np.array(sids), grasp_ids=np.array(gids), fix_ids=np.array(fids),
             meta=json.dumps(dict(assets_sha=A.get("sha256", ""), grasps_sha=G["sha256"], n_obj=GM.N_OBJ, n_tool=GM.N_TOOL, n_fix=GM.N_FIX))); os.replace(tmp, out)
    print(out, len(sids), "objects", len(gids), "grasps", len(fids), "fixtures")


if __name__ == "__main__":
    main()
