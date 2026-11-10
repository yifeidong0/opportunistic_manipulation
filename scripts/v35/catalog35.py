"""Phase 3.5 tool catalog: tool instances x four geometrically distinct fixed grasps (T_GT), declared before any outcome.
Tools = Phase 2.10b broad core (20) + Phase 3.2 bank tools + further YCB assets that are not evaluation target objects (target 50 instances).
Grasps = geometric proposals of src/opportunistic_play/grasps32/proposals.py (same families as Phase 3.2), one representative per family in the
order T-handle, A-handle, T-head, T-mid (fallback A-head): the feasible proposal of that family with the smallest |roll| and the station closest
to the family median (no outcome labels). Reference grasp = first family present. Mount check: tool surface at START_QPOS above the table.
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v35/catalog35.py -> docs/cross_effector_wm_3_5/CATALOG_35.json"""
import hashlib, json, sys, time
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, "src")
from opportunistic_play.envs.effectors import ensure_registered, EFFECTORS
from opportunistic_play.envs.physical_tool import tool_assets, T_of
from opportunistic_play.grasps32.proposals import propose, FAMILIES

CFG = yaml.safe_load(open("src/opportunistic_play/configs/phase32_tools.yaml"))["tools"]
TARGETS = {"003_cracker_box", "008_pudding_box", "036_wood_block", "061_foam_brick", "071_nine_hole_peg_test", "073-a_lego_duplo", "073-e_lego_duplo"}
CORE210B = ["004_sugar_box", "005_tomato_soup_can", "007_tuna_fish_can", "011_banana", "013_apple", "026_sponge", "030_fork", "031_spoon", "032_knife", "037_scissors", "040_large_marker", "042_adjustable_wrench",
            "043_phillips_screwdriver", "044_flat_screwdriver", "050_medium_clamp", "051_large_clamp", "055_baseball", "056_tennis_ball", "065-a_cups", "072-b_toy_airplane"]
EXTRA = ["002_master_chef_can", "009_gelatin_box", "010_potted_meat_can", "012_strawberry", "014_lemon", "015_peach", "016_pear", "017_orange", "018_plum", "019_pitcher_base", "024_bowl", "029_plate",
         "053_mini_soccer_ball", "054_softball", "057_racquetball", "058_golf_ball", "062_dice", "065-b_cups", "065-c_cups", "070-a_colored_wood_blocks", "072-a_toy_airplane", "073-b_lego_duplo", "077_rubiks_cube"]
NONCONVEX = {"019_pitcher_base", "024_bowl", "065-b_cups", "065-c_cups", "065-a_cups", "072-a_toy_airplane", "072-b_toy_airplane", "073-b_lego_duplo"}
ORDER = ["T-handle", "A-handle", "T-head", "T-mid", "A-head"]
SMOKE6 = ["043_phillips_screwdriver", "048_hammer", "033_spatula", "031_spoon", "030_fork", "042_adjustable_wrench"]   # mug substituted (only 3 feasible grasp families at mount), decided before outcomes


def prior_of(asset):
    eid = f"ycb:{asset}"
    if eid in CFG:
        return dict(CFG[eid], source="phase32_tools.yaml")
    return dict(category=asset.split("_", 1)[1].rstrip("s") if "_" in asset else asset, collision=("coacd" if asset in NONCONVEX else "hull"), working_end="thick", working=[0.0, 0.35], handle=[0.55, 0.95], conventional=False, source="generic (no conventional working end declared)")


def main():
    t0 = time.time(); T_WG0 = np.asarray(json.load(open("results/phase_3_5/T_WG_start.json"))) if Path("results/phase_3_5/T_WG_start.json").exists() else None
    if T_WG0 is None:
        from opportunistic_play.phase35.env35 import make_rigid_env
        env = make_rigid_env("ycb:040_large_marker", np.eye(4)); env.reset(seed=0); T_WG0 = env.unwrapped.tool_state()["T_WG"]; env.close()
        Path("results/phase_3_5").mkdir(parents=True, exist_ok=True); json.dump(T_WG0.tolist(), open("results/phase_3_5/T_WG_start.json", "w"))
    assets = []
    for a in CORE210B + [k[4:] for k in CFG] + EXTRA:
        if a not in assets and a not in TARGETS:
            assets.append(a)
    tools = {}; grasps = {}; rows = []
    for asset in assets:
        eid = f"ycb:{asset}"; prior = prior_of(asset); rec = dict(asset=asset, category=prior["category"], collision=prior["collision"], prior_source=prior["source"], in_core210b=asset in CORE210B, smoke6=asset in SMOKE6)
        try:
            ensure_registered(eid); A = tool_assets(asset, "hull"); V = A["V_mesh"]; rec["mass_kg"] = float(EFFECTORS[eid]["mass"]); rec["extents_m"] = [round(float(x), 4) for x in A["extents"]]
            props, reg = propose(V, prior, n=1600, seed=0)
        except Exception as e:
            rec["status"] = "asset_error"; rec["error"] = repr(e)[:200]; tools[eid] = rec; rows.append(rec); print(asset, "ERROR", rec["error"], flush=True); continue
        rec["length_m"] = float(reg["length"]); ok = [p for p in props if p["ok"]]; rec["n_proposed"] = len(props); rec["n_geometry_feasible"] = len(ok)
        rec["reject_reasons"] = {}
        for p in props:
            for r in p["reasons"]:
                rec["reject_reasons"][r] = rec["reject_reasons"].get(r, 0) + 1
        chosen = []; mount_rejects = 0
        for fam in ORDER:
            P = [p for p in ok if p["family"] == fam]
            if not P or len(chosen) >= 4:
                continue
            med = float(np.median([p["station_frac"] for p in P]))
            for p in sorted(P, key=lambda p: (abs(p["roll"]), abs(p["station_frac"] - med))):
                T = np.asarray(p["T_GT"]); Pw = (T_WG0 @ np.c_[(T[:3, :3] @ V.T).T + T[:3, 3], np.ones(len(V))].T).T[:, :3]
                if Pw[:, 2].min() < 0.02:
                    mount_rejects += 1; continue
                chosen.append(p); break
        if len(chosen) < 4:                                                      # fill from remaining families / stations: distinct station terciles of the largest family
            for fam in ORDER:
                for p in sorted([p for p in ok if p["family"] == fam], key=lambda p: abs(p["roll"])):
                    if len(chosen) >= 4:
                        break
                    if all(abs(p["station_frac"] - c["station_frac"]) > 0.2 or p["family"] != c["family"] for c in chosen) and all(not np.allclose(p["T_GT"], c["T_GT"], atol=1e-6) for c in chosen):
                        T = np.asarray(p["T_GT"]); Pw = (T_WG0 @ np.c_[(T[:3, :3] @ V.T).T + T[:3, 3], np.ones(len(V))].T).T[:, :3]
                        if Pw[:, 2].min() >= 0.02:
                            chosen.append(p)
        rec["mount_rejects"] = mount_rejects; rec["n_grasps"] = len(chosen); rec["status"] = "ok" if chosen else "no_feasible_grasp"; rec["grasp_ids"] = []
        for k, p in enumerate(chosen):
            T = np.asarray(p["T_GT"]); Pt = (T[:3, :3] @ V.T).T + T[:3, 3]; d = np.linalg.norm(Pt, axis=1)
            gid = f"{asset}:g{k}"; rec["grasp_ids"].append(gid)
            grasps[gid] = dict(id=gid, tool=eid, k=k, family=p["family"], affordance=p["affordance"], station_frac=round(p["station_frac"], 4), roll_deg=round(float(np.degrees(p["roll"])), 1), depth=p["depth"], width=round(float(p["width"]), 4),
                               exposed=p["exposed"], T_GT=np.asarray(p["T_GT"]).round(6).tolist(), tip_reach_m=round(float(d.max()), 4), reference=(k == 0))
        rec["reference_grasp"] = rec["grasp_ids"][0] if chosen else None; tools[eid] = rec; rows.append(rec)
        print(f"{asset:32s} {prior['category']:12s} feas {len(ok):4d}/{len(props)} grasps {len(chosen)} {[c['family'] for c in chosen]} mass {rec['mass_kg']:.3f} L {rec['length_m']:.3f}", flush=True)
    body = dict(kind="phase35_catalog", version=1, frozen=time.strftime("%Y-%m-%d %H:%M CET"), rule=__doc__.split("\n")[1:5], T_WG_start=np.asarray(T_WG0).round(6).tolist(), smoke6=[f"ycb:{a}" for a in SMOKE6], core210b=[f"ycb:{a}" for a in CORE210B],
                n_tools=len(tools), n_tools_ok=sum(t["status"] == "ok" for t in tools.values()), n_grasps=len(grasps), tools=tools, grasps=grasps, seconds=round(time.time() - t0, 1))
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    out = Path("docs/cross_effector_wm_3_5/CATALOG_35.json"); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(body)); tmp.replace(out)
    print("tools ok", body["n_tools_ok"], "/", body["n_tools"], "grasps", body["n_grasps"], "sha", body["sha256"][:12])


if __name__ == "__main__":
    main()
