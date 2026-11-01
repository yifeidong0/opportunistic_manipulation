"""Second unseen object set for the improved method, declared before any method change after the first final evaluation and chosen without success data.
The first OOD set had its one evaluation, so a changed method needs objects that never influenced it. Pool: every YCB mesh that is not a training object, not a first-set OOD object, not a held tool, not round,
largest extent 60-280 mm, smallest extent >= 15 mm, mass <= 1 kg, with a settled yaw pose and a settled reorientation pair, and not a near-duplicate of a training object. Five objects by a seeded draw, none a near-duplicate of another.
Writes docs/cross_object_2_8/SPLIT_OOD2.json in the SPLIT.json format; `test` holds the new objects, `train` stays the same.  python scripts/p28_ood2.py"""
import json, sys
from pathlib import Path
import numpy as np, trimesh
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
import p28_make_split as MS, p28_freeze as FZ
from opportunistic_play.envs.effector_library import YCB_MODELS, hull_family
S = json.load(open("docs/cross_object_2_8/SPLIT.json")); E = json.load(open("docs/cross_object_2_8/ELIGIBILITY.json")); pool = []
used = set(S["train"]) | set(S["test"]) | {"077_rubiks_cube"} | set(FZ.TOOLS)
for d in sorted(p for p in YCB_MODELS.iterdir() if (p / "collision.ply").exists()):
    a = d.name
    if a in used:
        continue
    hull = trimesh.load(d / "collision.ply", force="mesh").convex_hull; ext = np.sort(np.asarray(hull.bounding_box_oriented.primitive.extents, float)); fam, spher, aspect, fill = hull_family(hull, ext); mass = 300.0 * float(hull.volume)
    if spher > 0.92 or not (0.06 <= ext[2] <= 0.28) or ext[0] < 0.015 or mass > 1.0 or hull.volume * 1e6 < 30:
        continue
    N = hull.face_normals; A = hull.area_faces; flat = float(A[(N @ N[np.argmax(A)]) > 0.98].sum() / A.sum())
    P = [p for p in MS.stable_poses(hull) if p["prob"] >= 0.03 and p["margin_m"] >= 0.006]; yaw = [i for i, p in enumerate(P) if p["spread"] >= 0.12]; pairs = []
    for i, x in enumerate(P):
        Ra = R.from_quat(x["q_xyzw"])
        for j, y in enumerate(P):
            if i == j:
                continue
            da = Ra.apply(x["down_b"]); db = Ra.apply(y["down_b"]); tilt = np.degrees(np.arccos(np.clip(da @ db, -1, 1)))
            if not 45 <= tilt <= 135:
                continue
            ax = np.cross(db, da); ax /= max(np.linalg.norm(ax), 1e-9); Rrel = R.from_rotvec(ax * np.radians(tilt)); rise = MS.tip_rise(hull, Ra.as_matrix(), Rrel.as_matrix())
            if rise <= 0.05:
                pairs.append(dict(i=i, j=j, tilt_deg=float(tilt), rise_m=rise, rotvec_w=Rrel.as_rotvec().tolist()))
    r = dict(asset=a, family=fam, sphericity=spher, aspect=aspect, fill=fill, extents=ext.tolist(), mass=mass, flat_frac=flat, poses=P, yaw_poses=yaw, pairs=pairs)
    if not yaw or not pairs:
        print("skip", a, "yaw", len(yaw), "pairs", len(pairs), flush=True); continue
    if any(FZ.near_dup(r, S["objects"][t], tol=0.12) for t in S["train"]):
        print("near-duplicate of a training object", a, flush=True); continue
    ok, log = FZ.settle_screen(a, r); r["settle"] = log; r["valid_yaw"] = [i for i in yaw if i in ok]; r["valid_pairs"] = [p for p in pairs if p["i"] in ok and p["j"] in ok]
    print(a, fam, "ok", len(ok), "/", len(P), "yaw", len(r["valid_yaw"]), "pairs", len(r["valid_pairs"]), flush=True)
    if r["valid_yaw"] and r["valid_pairs"]:
        pool.append(r)
rng = np.random.default_rng(282); chosen = []
for i in rng.permutation(len(pool)):
    if len(chosen) < 5 and not any(FZ.near_dup(pool[i], c, tol=0.12) for c in chosen):
        chosen.append(pool[i])
rng2 = np.random.default_rng(283); objs = dict(S["objects"]); new = []
for r in chosen:
    hull = trimesh.load(YCB_MODELS / r["asset"] / "collision.ply", force="mesh").convex_hull; new.append(r["asset"])
    objs[r["asset"]] = dict({k: r[k] for k in ("family", "extents", "mass", "sphericity", "fill", "flat_frac", "poses", "valid_yaw", "valid_pairs", "settle")}, trials=FZ.build_trials(r["asset"], r, hull, r["valid_yaw"], r["valid_pairs"], rng2))
Path("docs/cross_object_2_8/SPLIT_OOD2.json").write_text(json.dumps(dict(S, frozen="2026-11-01", test=new, first_ood=S["test"], objects=objs, pool=[r["asset"] for r in pool], seed=282), indent=0))
print("pool", [r["asset"] for r in pool]); print("OOD-2", new)
