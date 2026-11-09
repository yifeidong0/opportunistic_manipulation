"""Phase 3.4 catalog, task manifest and split (frozen before any Phase 3.4 episode).
Catalog: 4 tools x 2 grasps (screening-only rule) x 3 fixture options (none, wall on the object's +x side, wall on its -y side; one recipe in Phase 2.10
units). Tasks: new scenes from the Phase 2.10b sampler (new salt ':34'), <= 1 fixture, thin-box-upright goals removed (Phase 3.3 rule), 8 objects seen
in W32 play (task generalisation only). Dev = 4 tasks per object (one per dev stratum), test = 12 per object. Transfer tasks on objects outside W32 training
are built with --transfer (conditional experiment).
  python scripts/v34/build34.py            -> docs/cross_effector_wm_3_4/{CATALOG_34,MANIFEST_34,SPLIT_34}.json"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, "src")
from opportunistic_play.bench210.fixtures210 import _box, footprint
from opportunistic_play.bench210b.goals210b import TOL, clearance_check, sample_trial, stable_table
from opportunistic_play.envs.fixtures import depth
from opportunistic_play.envs.scenes29 import _bad, load_cfg, world_hull
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec

D = Path("docs/cross_effector_wm_3_4"); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); BANK = json.load(open("docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json"))
W32 = json.load(open("results/phase_3_2/wm/w32/data_manifest.json"))
TOOLS = ["ycb:043_phillips_screwdriver", "ycb:048_hammer", "ycb:033_spatula", "ycb:025_mug"]
OBJECTS = ["036_wood_block", "061_foam_brick", "073-a_lego_duplo", "BlackBlack_Nintendo_3DSXL", "Schleich_African_Black_Rhino", "COAST_GUARD_BOAT", "Ecoforms_Plant_Container_QP_Turquoise", "Great_Dinos_Triceratops_Toy"]
WALL = dict(kind="wall", L_D=2.0, T_D=None, T_abs=0.02, H_H=1.0, gap=0.010, off=0.0, turn_deg=0.0, mu=0.6)        # gap = 1 cm from the start hull, widened to clear the goal hull by 6 mm
FIX = {"none": None, "wall_px": 0.0, "wall_my": -np.pi / 2}                   # direction of the wall from the object (world yaw, rad)
THIN, TALL = 0.4, 1.8                                                         # Phase 3.3 thin-box-upright rule
STRATA = ["pos", "yaw", "face", "pose_yaw", "pose_face"]
DEV_CYCLE = ["pos", "yaw", "face", "pose_yaw"]                                 # dev: 4 per object, one per stratum (pose_face ~3 % in 3.3: test only)
TEST_MIX = ["pos"] * 3 + ["yaw"] * 3 + ["face"] * 3 + ["pose_yaw"] * 2 + ["pose_face"]
XFER = ["Crayola_Crayons_Washable_24_crayons", "Tune_Belt_Sport_Armband_For_Samsung_Galaxy_S3", "Little_Big_Planet_3_Plush_Edition", "Wooden_ABC_123_Blocks_50_pack"]
XFER_MIX = ["pos", "pos", "yaw", "yaw", "face", "pose_yaw"]


def stab(gid):
    w = BANK["grasps"][gid].get("transport_worst") or [9.0, 9.0]; return float(w[0]) + float(w[1])


def pick_grasps(tool):
    """Screening-only rule: a = handle family (T-/A-handle) grasp with the highest screening torque capacity, b = same among the other families; ties (all
    grasps saturate the screening cap) broken by the smallest worst transport slip (mm + deg). Fallback for b: second-best overall."""
    v = BANK["tools"][tool]; G = v["matrix_seen"] + v["matrix_held_out"]; key = lambda g: (-float(BANK["grasps"][g].get("torque_cap_Nm") or 0.0), stab(g), g)
    hand = sorted([g for g in G if BANK["grasps"][g]["family"] in ("T-handle", "A-handle")], key=key); other = sorted([g for g in G if g not in hand], key=key)
    a = hand[0] if hand else sorted(G, key=key)[0]; rest = [g for g in sorted(G, key=key) if g != a]; b = other[0] if other else rest[0]
    return [a, b]


def objinfo(asset):
    o = ObjectModel.from_spec(object_spec(TB, asset)); V = np.asarray(o.hull.vertices, float); e = np.sort(np.ptp(V, 0))
    return V, np.asarray(o.hull.center_mass, float), float(o.size), stable_table(TB["objects"][asset]), float(e[0] / e[2])


def fixture_options(t, V, cfg):
    """Admissible fixture boxes per option (geometry only, before any outcome). Returns {option: dict(boxes|None, ok, why)}."""
    Rs = R.from_quat(t["q_start_xyzw"]); Vs = world_hull(V, Rs, np.asarray(t["origin_xy"], float)); Rg = R.from_quat(t["q_goal_xyzw"]) if t.get("q_goal_xyzw") is not None else Rs
    Vg = world_hull(V, Rg, np.asarray(t["goal_origin_xy"], float)); Fs, Fg = footprint(Vs), footprint(Vg); ext = float(np.ptp(Fs, axis=0).max())
    d = np.zeros(2)
    if t["family"] != "reorientation":
        com_s = (Rs.apply(np.asarray(t["_com_b"])) + np.r_[t["origin_xy"], 0])[:2]; d = np.asarray(t["p_goal_xy"], float) - com_s
    chk = clearance_check(Fs, Fg, d, (t["p_goal_xy"] if t.get("p_goal_xy") is not None else Fs.mean(0)), t["family"], ext); out = {}
    for k, phi in FIX.items():
        if phi is None:
            out[k] = dict(boxes=None, ok=True, why=None); continue
        dv = np.array([np.cos(phi), np.sin(phi), 0.0]); c0 = np.r_[np.asarray(Vs)[:, :2].mean(0), 0.0]
        gap = max(WALL["gap"], float(((np.asarray(Vg) - c0) @ dv).max() - ((np.asarray(Vs) - c0) @ dv).max()) + 0.006)
        b = _box(dict(WALL, phi=phi, gap=gap), Vs, phi, cfg); b["gap_m"] = round(gap, 4); why = _bad(b, Vs, cfg)
        if why is None and depth(np.asarray(Vg, float), dict(center=b["center"], half=np.asarray(b["half"]) + 0.005, yaw=b["yaw"])).max() > 0:
            why = "goal_overlap"
        if why is None:
            why = chk([b])
        out[k] = dict(boxes=[b] if why is None else None, ok=why is None, why=why)
    return out


def make_task(asset, stratum, salt, k, O, cfg):
    V, com_b, size, table, thin = O[asset]; fam = dict(pos="reposition", yaw="reorientation", face="reorientation", pose_yaw="repose", pose_face="repose")[stratum]
    want = "face" if stratum in ("face", "pose_face") else ("yaw" if stratum in ("yaw", "pose_yaw") else None)
    for rep in range(40):
        rng = np.random.default_rng(int(hashlib.sha256(f"{salt}:{asset}:{stratum}:{k}:{rep}:34".encode()).hexdigest(), 16) % 2 ** 32)
        idx = (0 if want == "yaw" else 1) + 2 * ((k + rep) % 3) if want else (k + rep) % 3
        try:
            t = sample_trial(f"{salt}_{asset[:10]}_{stratum}_{k}", idx, asset, None, fam, V, com_b, size, table, None, rng)
        except RuntimeError:
            continue
        if want and t["stratum"] != want:
            continue
        if want == "face":
            hz = lambda q: float(np.ptp(R.from_quat(q).apply(V)[:, 2]))
            if thin < THIN and hz(t["q_goal_xyzw"]) >= TALL * hz(t["q_start_xyzw"]):
                t = dict(t, _thin_upright=True)
        t["_com_b"] = com_b.tolist(); fo = fixture_options(t, V, cfg); t["fixture_options"] = fo; t["strat"] = stratum; t["rep"] = rep
        return t
    raise RuntimeError(f"no task {asset} {stratum} {k}")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--transfer", action="store_true"); a = ap.parse_args(); cfg = load_cfg()
    for o in OBJECTS:
        assert o in W32["objects"], o
    for t in TOOLS:
        assert t in W32["tools"] and BANK["tools"][t]["included"], t
    O = {o: objinfo(o) for o in OBJECTS}; G = {t: pick_grasps(t) for t in TOOLS}
    configs = [dict(id=f"{t[4:]}|{g.split(':')[1]}|{f}", tool=t, grasp_id=g, grasp_slot=j, fixture=f) for t in TOOLS for j, g in enumerate(G[t]) for f in FIX]
    cat = dict(kind="phase34_catalog", frozen=time.strftime("%Y-%m-%d %H:%M CET"), bank_sha=BANK["sha256"], tools=TOOLS, grasps={t: [dict(id=g, slot="ab"[j], family=BANK["grasps"][g]["family"], affordance=BANK["grasps"][g]["affordance"], split32=BANK["grasps"][g]["split"],
               transport_worst=BANK["grasps"][g].get("transport_worst"), torque_cap_Nm=BANK["grasps"][g].get("torque_cap_Nm"), load_cap_N=BANK["grasps"][g].get("load_cap_N"), width=BANK["grasps"][g]["width"]) for j, g in enumerate(G[t])] for t in TOOLS},
               grasp_rule="a = handle-family (T-/A-handle) matrix grasp with the highest screening torque capacity, b = same among other families; ties by smallest worst transport slip (mm + deg); fallback b = second best overall",
               fixtures=dict(options=list(FIX), direction_rad={k: v for k, v in FIX.items()}, wall_recipe=WALL, setup="installed by the experimenter before the episode (external setup, not executed by the robot)"),
               configs=configs, n_configs=len(configs))
    cat["sha256"] = hashlib.sha256(json.dumps(cat, sort_keys=True, default=float).encode()).hexdigest()
    tasks = []; drop = dict(thin_upright=0)
    for i, o in enumerate(OBJECTS):
        for j in range(4):
            st = DEV_CYCLE[(i + j) % 4]; t = make_task(o, st, "dev34", j, O, cfg); t.update(id=f"v34d_{i}{j}_{st}", split="dev", obj_i=i); tasks.append(t)
        for j, st in enumerate(TEST_MIX):
            t = make_task(o, st, "test34", j, O, cfg); t.update(id=f"v34t_{i}{j:02d}_{st}", split="test", block="A", obj_i=i); tasks.append(t)
        for j, st in enumerate(TEST_MIX):                                       # test block B (declared 23:40, before any test outcome): same design, new salt
            t = make_task(o, st, "test34b", j, O, cfg); t.update(id=f"v34u_{i}{j:02d}_{st}", split="test", block="B", obj_i=i); tasks.append(t)
    keep = []
    for t in tasks:
        if t.pop("_thin_upright", False):
            drop["thin_upright"] += 1; continue
        t["entry_k"] = int(hashlib.sha256(t["id"].encode()).hexdigest(), 16) % 997; t["tool"] = None; t["n_fix"] = 0; t["boxes"] = None; keep.append(t)
    from collections import Counter
    man = dict(kind="phase34_manifest", frozen=time.strftime("%Y-%m-%d %H:%M CET"), catalog_sha=cat["sha256"], objects=OBJECTS, rules=dict(max_fixtures=1, thin_ratio=THIN, tall_ratio=TALL, tol=TOL), dropped=drop,
               n=len(keep), by_split=dict(Counter(t["split"] for t in keep)), by_block=dict(Counter(t.get("block", "-") for t in keep)), by_stratum={s: dict(Counter(t["strat"] for t in keep if t["split"] == s)) for s in ("dev", "test")},
               fixture_admissible={s: {k: sum(t["fixture_options"][k]["ok"] for t in keep if t["split"] == s) for k in FIX} for s in ("dev", "test")},
               fixture_rejections=dict(Counter(f"{k}:{t['fixture_options'][k]['why']}" for t in keep for k in FIX if not t["fixture_options"][k]["ok"])), tasks=keep)
    man["sha256"] = hashlib.sha256(json.dumps(man, sort_keys=True, default=float).encode()).hexdigest()
    split = dict(kind="phase34_split", frozen=time.strftime("%Y-%m-%d %H:%M CET"), world_model=dict(checkpoint="results/phase_3_2/wm/w32", trained_on_objects=W32["objects"], trained_on_tools=W32["tools"], episodes=W32["episodes"], ticks=W32["ticks"]),
                 objects_main=OBJECTS, objects_status="all 8 in W32 play data: new scenes = task generalisation only, not category transfer", dev=[t["id"] for t in keep if t["split"] == "dev"], test=[t["id"] for t in keep if t["split"] == "test"],
                 grasp_screening="Phase 3.2 bank (independent screening): requested T_GT and screening T_GT_after_lift; no Phase 3.4 execution data used for unselected candidates",
                 salts=dict(dev="dev34", test="test34"), previously_evaluated_data_used=dict(catalog_tools="tools chosen for geometric diversity; Phase 3.3 per-tool benchmark rates were visible", none_for_selection=True))
    if a.transfer:                                                             # conditional H5 set: objects never in W32 training (Phase 2.8 SPLIT_V3 test objects)
        Ox = {o: objinfo(o) for o in XFER}; xt = []; xd = dict(thin_upright=0)
        for i, o in enumerate(XFER):
            for j, st in enumerate(XFER_MIX):
                t = make_task(o, st, "xfer34", j, Ox, cfg); t.update(id=f"v34x_{i}{j}_{st}", split="xfer", obj_i=100 + i)
                if t.pop("_thin_upright", False):
                    xd["thin_upright"] += 1; continue
                t["entry_k"] = int(hashlib.sha256(t["id"].encode()).hexdigest(), 16) % 997; t["tool"] = None; t["n_fix"] = 0; t["boxes"] = None; xt.append(t)
        xb = dict(kind="phase34_transfer", frozen=time.strftime("%Y-%m-%d %H:%M CET"), catalog_sha=cat["sha256"], objects=XFER, object_status={o: f"{TB['test_kind'].get(o)}; {TB['test_origin'].get(o)}; not in W32 training" for o in XFER}, dropped=xd, n=len(xt), tasks=xt)
        xb["sha256"] = hashlib.sha256(json.dumps(xb, sort_keys=True, default=float).encode()).hexdigest(); p = D / "XFER_34.json"; tmp = p.with_suffix(".tmp"); tmp.write_text(json.dumps(xb, default=float, indent=0)); os.replace(tmp, p); print("transfer", len(xt), "dropped", xd)
    for name, body in (("CATALOG_34.json", cat), ("MANIFEST_34.json", man), ("SPLIT_34.json", split)):
        p = D / name; tmp = p.with_suffix(".tmp"); tmp.write_text(json.dumps(body, default=float, indent=0)); os.replace(tmp, p)
    print("grasps", G); print("tasks", man["by_split"], man["by_stratum"], "dropped", drop); print("fixture admissible", man["fixture_admissible"]); print("rejections", man["fixture_rejections"]); print("sha", cat["sha256"][:12], man["sha256"][:12])


if __name__ == "__main__":
    main()
