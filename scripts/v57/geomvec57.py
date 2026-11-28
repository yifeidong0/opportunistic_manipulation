"""Phase 5.7: global geometry descriptor of a system + grasp (the same 6 numbers as traingeo57.geom_vec): target hull extents / 0.1 m (3, ASSETS_57
extents_m), target mass / 1 kg (ASSETS_57 mass_kg), held-tool tip reach / 0.1 m and grasp width / 0.01 m (CATALOG_35). Measured quantities only.
  python3 scripts/v57/geomvec57.py <system id> <grasp id>   -> comma-separated, for env OPLAY_GEOM57"""
import json, sys
A = json.load(open("docs/cross_effector_wm_5_7/ASSETS_57.json"))["systems"][sys.argv[1]]; G = json.load(open("docs/cross_effector_wm_3_5/CATALOG_35.json"))["grasps"][sys.argv[2]]
v = [x / 0.1 for x in A["extents_m"]] + [float(A["mass_kg"]), float(G["tip_reach_m"]) / 0.1, float(G["width"]) / 0.01]
print(",".join(f"{x:.6f}" for x in v))
