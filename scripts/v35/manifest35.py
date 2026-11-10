"""Phase 3.5 manifests (declared before any outcome).
core      : Phase 2.10b official suite (1,080 trials, 20 tools, 36 objects, 0/1 fixture) under current rules (thin-box-upright exclusion),
            rigid attachment with the catalog's reference grasp of the historical tool.  -> MANIFEST_35_full.json
selection : the same tasks with the historical tool kept only as provenance (`tool_hist`).  -> MANIFEST_35_selection.json
smoke     : 6 tools x 4 grasps x 6 objects x {no fixture, one fixture} = 288 cells; scenes/goals from the Phase 2.10 v2 suite (never used in 3.x
            training; declared development-exposed here), face probes first (4 face : 1 yaw : 1 position per 6 cells).  -> MANIFEST_35_smoke.json
dev       : the smoke scenes (development), plus a face-heavy confirmation set (v2 scenes of the 30 other core objects).  -> MANIFEST_35_dev.json
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v35/manifest35.py"""
import hashlib, json, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v33")
from bench01_33 import ObjectModel, object_spec, THIN, TALL

D = Path("docs/cross_effector_wm_3_5"); CAT = json.load(open(D / "CATALOG_35.json")); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json"))
M210B = json.load(open("docs/cross_effector_wm_2_11/MANIFEST_210B_official.json")); M210 = json.load(open("docs/cross_effector_wm_2_10/MANIFEST_official_v2.json"))
OBJ = {}


def obj(asset):
    if asset not in OBJ:
        o = ObjectModel.from_spec(object_spec(TB, asset)); V = np.asarray(o.hull.vertices, float); e = np.sort(np.ptp(V, 0)); fill = float(o.hull.volume / max(np.prod(e), 1e-9))
        OBJ[asset] = dict(V=V, thin=float(e[0] / e[2]), elong=float(e[1] / e[2]), fill=fill, com=np.asarray(o.hull.center_mass, float), extents=[float(x) for x in e])
    return OBJ[asset]


def thin_upright(t):
    if t.get("stratum") != "face":
        return False
    o = obj(t["asset"]); hz = lambda q: float(np.ptp(R.from_quat(q).apply(o["V"])[:, 2]))
    return o["thin"] < THIN and hz(t["q_goal_xyzw"]) >= TALL * hz(t["q_start_xyzw"])


def fixture_kind(t):
    b = t.get("boxes") or []
    if not b:
        return "none"
    return b[0].get("type", "box")


def sha(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()


def convert_v2(t):
    """2.10 v2 record -> 2.10b-style record (q_goal_xyzw, p_goal_xy of the COM, stratum)."""
    Rs = R.from_quat(t["q_start_xyzw"]); o = obj(t["asset"]); com0 = np.array([*t["origin_xy"], 0.0]) + Rs.apply(o["com"])
    rv = t.get("rotvec_goal_w"); Rg = (R.from_rotvec(rv) * Rs) if rv is not None else None; d = t.get("d_goal")
    stratum = None
    if t["family"] in ("reorientation", "repose"):
        stratum = "face" if t.get("rot_kind") == "flip" else "yaw"
    return dict(id="v2_" + t["id"], entry_k=t["entry_k"], asset=t["asset"], tool_hist=t["tool"], family=t["family"], stratum=stratum, pose_start=t.get("pose"), psi_deg=t["psi_deg"], origin_xy=t["origin_xy"], q_start_xyzw=t["q_start_xyzw"],
                q_goal_xyzw=(Rg.as_quat().tolist() if Rg is not None else None), p_goal_xy=([float(com0[0] + d[0]), float(com0[1] + d[1])] if d is not None else None), goal_origin_xy=t["origin_xy"], d_cm=(100 * float(np.hypot(*d)) if d is not None else 0.0),
                rot=dict(rot_deg=(float(np.degrees(np.linalg.norm(rv))) if rv is not None else 0.0), support_change=bool(t.get("rot_kind") == "flip")), n_fix=int(t["n_fix"]), recipe=t.get("recipe"), boxes=t.get("boxes"), tol_deg=30.0, tol_m=0.03, tol2_deg=15.0, tol2_m=0.015,
                rot_kind=t.get("rot_kind"), direction=t.get("direction"), source="210_v2")


def main():
    ref = {eid: v["reference_grasp"] for eid, v in CAT["tools"].items() if v["status"] == "ok"}
    # ---- core
    core = []; drop = dict(thin_upright=0, two_fixtures=0, tool_without_grasp=0); ids = set()
    for c in M210B["cells"].values():
        for t in c["trials"]:
            if int(t["n_fix"]) > 1:
                drop["two_fixtures"] += 1; continue
            if thin_upright(t):
                drop["thin_upright"] += 1; continue
            if t["tool"] not in ref:
                drop["tool_without_grasp"] += 1; continue
            r = dict(t, tool_hist=t["tool"], grasp_id=ref[t["tool"]], grasp_split="reference", pair_id=t["id"], constraint=fixture_kind(t), cell=dict(family=c["family"], fixtures=c["fixtures"], target=c["target"], tool=c["tool"]), source="210b"); core.append(r); ids.add(t["id"])
    # ---- smoke objects: 6 of the 36 core objects spread over thinness (flat -> compact), deterministic quantiles
    objects = sorted({t["asset"] for t in core}); for_ = sorted(objects, key=lambda a: obj(a)["thin"]); qi = [int(round(q * (len(for_) - 1))) for q in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)]; smoke_objs = [for_[i] for i in qi]
    v2 = [convert_v2(t) for c in M210["cells"].values() for t in c["trials"] if int(t["n_fix"]) <= 1]; v2 = [t for t in v2 if not thin_upright(t)]
    pools = {}
    for t in v2:
        pools.setdefault((t["asset"], "fix" if t["n_fix"] else "none"), []).append(t)
    def ordered(P):
        face = sorted([t for t in P if t["stratum"] == "face"], key=lambda t: t["id"]); yaw = sorted([t for t in P if t["stratum"] == "yaw"], key=lambda t: t["id"]); pos = sorted([t for t in P if t["family"] == "reposition"], key=lambda t: t["id"]); out = []
        while face or yaw or pos:
            for src, k in ((face, 4), (yaw, 1), (pos, 1)):
                for _ in range(k):
                    if src:
                        out.append(src.pop(0))
        return out
    smoke_tools = CAT["smoke6"]; smoke = []; cells = []
    for ti, tool in enumerate(smoke_tools):
        gids = CAT["tools"][tool]["grasp_ids"][:4]
        for gi, gid in enumerate(gids):
            for oi, asset in enumerate(smoke_objs):
                for ctx in ("none", "fix"):
                    P = ordered(list(pools.get((asset, ctx), []))); i_cell = ti * 4 + gi; task = P[i_cell % len(P)] if P else None
                    cell = dict(tool=tool, grasp_id=gid, asset=asset, context=ctx, cell_index=len(cells)); cells.append(cell)
                    if task is None:
                        cell["status"] = "no_scene_available"; continue
                    r = dict(task, id=f"s35_{tool[4:]}-g{gi}_{asset[:12]}_{ctx}_{task['id']}", tool=tool, grasp_id=gid, grasp_split="catalog", pair_id=task["id"], constraint=fixture_kind(task), cell=cell, scene_id=task["id"]); smoke.append(r)
    # ---- confirmation (dev2): face-heavy set on the 30 non-smoke objects, v2 scenes, historical tool replaced by the reference grasp of a smoke tool (round robin)
    conf = []; k = 0
    for asset in objects:
        if asset in smoke_objs:
            continue
        P = sorted([t for t in v2 if t["asset"] == asset and t["stratum"] == "face"], key=lambda t: t["id"])[:4]
        for t in P:
            tool = smoke_tools[k % len(smoke_tools)]; k += 1
            conf.append(dict(t, id=f"c35_{asset[:12]}_{t['id']}", tool=tool, grasp_id=ref[tool], grasp_split="reference", pair_id=t["id"], constraint=fixture_kind(t), scene_id=t["id"]))
    rules = dict(max_fixtures=1, thin_ratio=THIN, tall_ratio=TALL, tolerances=dict(deg=30, m=0.03, strict_deg=15, strict_m=0.015), episode_cap_ticks=600, control_dt_s=0.1)
    stamp = time.strftime("%Y-%m-%d %H:%M CET"); cat_sha = CAT["sha256"]
    full = dict(kind="phase35_full", frozen=stamp, source="docs/cross_effector_wm_2_11/MANIFEST_210B_official.json", source_sha=M210B["sha256"], catalog_sha=cat_sha, rules=rules, dropped=drop, n=len(core),
                by=dict(objects=len(objects), tools=len({t["tool"] for t in core}), family_stratum={}, fixtures={}), trials=core)
    for t in core:
        k1 = f"{t['family']}/{t.get('stratum')}"; full["by"]["family_stratum"][k1] = full["by"]["family_stratum"].get(k1, 0) + 1; full["by"]["fixtures"][t["constraint"]] = full["by"]["fixtures"].get(t["constraint"], 0) + 1
    full["sha256"] = sha(full); (D / "MANIFEST_35_full.json").write_text(json.dumps(full))
    sel = dict(kind="phase35_selection", frozen=stamp, note="same tasks as MANIFEST_35_full; `tool_hist` is provenance only and must not enter a selector", catalog_sha=cat_sha, n=len(core),
               tasks=[{k: v for k, v in t.items() if k not in ("tool", "grasp_id", "grasp_split")} for t in core]); sel["sha256"] = sha(sel); (D / "MANIFEST_35_selection.json").write_text(json.dumps(sel))
    sm = dict(kind="phase35_smoke", frozen=stamp, catalog_sha=cat_sha, tools=smoke_tools, objects=smoke_objs, object_geometry={a: {k: v for k, v in obj(a).items() if k not in ("V", "com")} for a in smoke_objs}, n_cells=len(cells), n=len(smoke), cells=cells, trials=smoke, rules=rules,
              scene_source="docs/cross_effector_wm_2_10/MANIFEST_official_v2.json (0/1-fixture trials, converted; development-exposed)"); sm["sha256"] = sha(sm); (D / "MANIFEST_35_smoke.json").write_text(json.dumps(sm))
    dev = dict(kind="phase35_dev", frozen=stamp, catalog_sha=cat_sha, smoke_ids=[t["id"] for t in smoke], n_confirm=len(conf), confirm=conf, rules=rules); dev["sha256"] = sha(dev); (D / "MANIFEST_35_dev.json").write_text(json.dumps(dev))
    splits = dict(kind="phase35_splits", frozen=stamp, tools=dict(development_exposed=smoke_tools, core_only=sorted({t["tool"] for t in core} - set(smoke_tools)), catalog_only=sorted(set(ref) - {t["tool"] for t in core} - set(smoke_tools))),
                  objects=dict(development_exposed=smoke_objs, core_only=sorted(set(objects) - set(smoke_objs)), note="all 36 objects were evaluation targets in Phases 2.8-2.11 and 15 of them in 3.2/3.3 play; none is pristine OOD. Phase 3.5 play uses only the 6 development objects."),
                  scenes=dict(core="2.10b scenes, untouched by Phase 3.5 tuning", development="2.10 v2 scenes (previously evaluated in Phase 2.10, never in 3.x training)"), n=dict(core=len(core), smoke=len(smoke), confirm=len(conf)))
    splits["sha256"] = sha(splits); (D / "SPLITS_35.json").write_text(json.dumps(splits, indent=1))
    print("core", len(core), drop, full["by"]); print("smoke objects", smoke_objs, [(a, round(obj(a)["thin"], 2)) for a in smoke_objs]); print("smoke", len(smoke), "cells", len(cells), "empty", sum(1 for c in cells if c.get("status")), "confirm", len(conf))
    from collections import Counter; print("smoke strata", Counter((t["family"], t["stratum"], t["constraint"]) for t in smoke))


if __name__ == "__main__":
    main()
