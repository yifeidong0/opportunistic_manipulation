"""Phase 6.1 grasp catalogue (EXECUTION_61 §2.2, DECISIONS_61 D2): five stable, diverse grasps per tool, frozen for collection.
Stable (ACRONYM criterion, Eppner et al. ICRA 2021) = the simulated acquire, hold and transport (shaking) screens all pass
(scripts/v31/grasps31_screen.physical_screen results in results/phase_6_1/grasps/<asset> or, for Phase 3.2 tools, results/phase_3_2/grasps/<asset>).
Mount check (CATALOG_35 rule): at the robot's start pose the tool's lowest vertex is >= 2 cm above the table. Diversity: first one grasp per
affordance family (T-handle, A-handle, T-head, A-head, T-mid; smallest slip during lift), then farthest point in (station fraction, roll).
Grasp id = <asset>:g61_<k>. A tool with fewer than five stable grasps keeps what it has (logged); a tool whose screen cannot run (no acquired
grasp) falls back to its CATALOG_35 geometric grasps, flagged stability_verified = false.
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v61/select61.py -> docs/cross_effector_wm_6_1/GRASPS_61.json"""
import glob, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, "src")
from opportunistic_play.envs.effectors import ensure_registered
from opportunistic_play.envs.physical_tool import tool_assets

TRAIN = ["013_apple", "011_banana", "037_scissors", "030_fork", "043_phillips_screwdriver", "056_tennis_ball", "054_softball", "005_tomato_soup_can", "016_pear", "025_mug", "003_cracker_box",
         "073-b_lego_duplo", "026_sponge", "006_mustard_bottle"]
TEST = ["044_flat_screwdriver", "042_adjustable_wrench", "007_tuna_fish_can", "021_bleach_cleanser", "015_peach", "055_baseball", "065-c_cups", "072-c_toy_airplane"]
ORDER = ["T-handle", "A-handle", "T-head", "A-head", "T-mid"]; K = 5
CAT = json.loads(Path("docs/cross_effector_wm_3_5/CATALOG_35.json").read_text()); T_WG0 = np.asarray(CAT["T_WG_start"], float)


def cands(asset):
    out = []
    for d in (f"results/phase_6_1/grasps/{asset}", f"results/phase_3_2/grasps/{asset}"):
        X = [json.loads(Path(f).read_text()) for f in sorted(glob.glob(d + "/cand_*.json"))]
        if X:
            return d, X
    return None, []


def main():
    G = {}; T = {}
    for split, tools in (("train", TRAIN), ("test", TEST)):
        for asset in tools:
            eid = f"ycb:{asset}"; ensure_registered(eid); V = tool_assets(asset, "hull")["V_mesh"]; src, X = cands(asset)
            stab = [x for x in X if x.get("ok_acquire") and x.get("transport_ok") and (x.get("hold") or {}).get("ok", True)]
            def mount_ok(p):
                Tg = np.asarray(p["T_GT"], float); Pw = (T_WG0 @ np.c_[(Tg[:3, :3] @ V.T).T + Tg[:3, 3], np.ones(len(V))].T).T[:, :3]; return Pw[:, 2].min() >= 0.02
            ok = [x for x in stab if mount_ok(x["proposal"])]; slip = lambda x: float((x.get("acquire") or {}).get("slip_close_to_lift_mm", 0.0) or 0.0)
            chosen = []
            for fam in ORDER:
                P = sorted([x for x in ok if x["family"] == fam], key=slip)
                if P and len(chosen) < K:
                    chosen.append(P[0])
            feat = lambda x: np.array([float(x["proposal"]["station_frac"]), np.sin(float(x["proposal"]["roll"])), np.cos(float(x["proposal"]["roll"]))])
            rest = [x for x in ok if x not in chosen]
            while len(chosen) < K and rest:
                d = [min(np.linalg.norm(feat(x) - feat(c)) for c in chosen) if chosen else 1.0 for x in rest]; chosen.append(rest.pop(int(np.argmax(d))))
            rec = dict(asset=asset, split=split, source=src, n_screened=len(X), n_stable=len(stab), n_mount_ok=len(ok), grasp_ids=[], stability_verified=True)
            if not chosen:
                rec["stability_verified"] = False; rec["fallback"] = "CATALOG_35 geometric grasps (screen acquired none)"
                for k, gid in enumerate(CAT["tools"].get(eid, {}).get("grasp_ids", [])[:K]):
                    g = dict(CAT["grasps"][gid]); nid = f"{asset}:g61_{k}"; g.update(id=nid, k=k, reference=(k == 0), stability_verified=False, source="CATALOG_35 " + gid); G[nid] = g; rec["grasp_ids"].append(nid)
            for k, x in enumerate(chosen):
                p = x["proposal"]; Tg = np.asarray(p["T_GT"], float); Pt = (Tg[:3, :3] @ V.T).T + Tg[:3, 3]; nid = f"{asset}:g61_{k}"
                G[nid] = dict(id=nid, tool=eid, k=k, family=p["family"], affordance=p["affordance"], station_frac=round(float(p["station_frac"]), 4), roll_deg=round(float(np.degrees(float(p["roll"]))), 1),
                              depth=float(p.get("depth", 0.0)), width=round(float(p["width"]), 4), exposed=p.get("exposed"), T_GT=Tg.round(6).tolist(), tip_reach_m=round(float(np.linalg.norm(Pt, axis=1).max()), 4),
                              reference=(k == 0), stability_verified=True, screen=dict(src=src, cand=int(x["id"]), slip_mm=slip(x), transport_worst_mm_deg=x.get("transport_worst_mm_deg"), load_capacity_at_least_N=x.get("load_capacity_at_least_N")))
                rec["grasp_ids"].append(nid)
            T[eid] = rec; print(f"{asset:28s} {split:5s} screened {len(X):3d} stable {len(stab):3d} mount {len(ok):3d} -> {len(rec['grasp_ids'])} {[G[g]['family'] for g in rec['grasp_ids']]}{'' if rec['stability_verified'] else ' FALLBACK'}", flush=True)
    body = dict(kind="phase61_grasps", created=time.strftime("%Y-%m-%d %H:%M %Z"), method=__doc__.split("\n")[1:7], T_WG_start=T_WG0.tolist(), tools=T, grasps=G)
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    p = Path("docs/cross_effector_wm_6_1/GRASPS_61.json"); t = p.with_suffix(".tmp"); t.write_text(json.dumps(body, indent=1)); os.replace(t, p); print(p, len(G), "grasps")


if __name__ == "__main__":
    main()
