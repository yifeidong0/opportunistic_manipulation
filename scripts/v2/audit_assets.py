"""Asset inventory and eligibility for benchmark v2. Rules fixed before any v2 play or evaluation; geometry and physics only, no success data.
Excluded as targets (held tools may stay effectors):
  named types     cans, cups, mugs, bottles, jars, balls, bowls, fruit, pens and markers, read from name and description (a screen, never the only test)
  held tools      the eight held tools are not targets
  roll index      in each stable pose, for eight horizontal axes through the centre of mass, relative variation of the support function around the axis; its minimum is 0 for a body that rolls like a solid of revolution and 0.34 for a cube on a face. Excluded when poses with index below 0.20 hold more than a quarter of the stable-pose probability
  axis index      over 300 axes through the centre of mass, the smallest relative variation of the support function around the axis: near 0 for a body of revolution such as a pot, urn or tape roll even when it stands stably. Below 0.10: excluded. Cube 0.14 (body diagonal)
  rod             largest extent at least three times the middle one and axis index below 0.25: a handle or pen shape that rolls when it lies down
  size            largest extent 60-240 mm, smallest extent >= 18 mm, hull volume >= 30 cm3, mass <= 0.8 kg at the benchmark density of 300 kg/m3
  poses           stable poses of the hull with probability >= 3 %, COM margin >= 6 mm; at least one yaw-valid pose and one reorientation pair with tilt 45-135 deg and tipping rise <= 50 mm
  physics         every used pose settles in the real scene with the robot parked
Collision shape is the convex hull, as in all earlier phases: concave features of an object do not exist in simulation.
  python scripts/v2/audit_assets.py --gso ~/datasets/gso_models --out docs/cross_object_2_8b/ASSET_AUDIT.json"""
import argparse, json, re, sys
from pathlib import Path
import numpy as np, trimesh
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
import p28_make_split as MS, p28_freeze as FZ
from opportunistic_play.envs.effector_library import YCB_MODELS, hull_family
ap = argparse.ArgumentParser(); ap.add_argument("--gso", default=str(Path.home() / "datasets/gso_models")); ap.add_argument("--out", default="docs/cross_object_2_8b/ASSET_AUDIT.json"); ap.add_argument("--no-physics", action="store_true"); a = ap.parse_args()
BAD = re.compile(r"(^|[ _-])(can|cans|cup|cups|mug|mugs|tumbler|bottle|bottles|jar|jars|ball|balls|baseball|softball|bowl|vase|canister|tube|thermos|marker|markers|pen|pencil|apple|lemon|orange|peach|pear|plum|strawberry|banana|marbles|cleanser|windex)($|[ _-])", re.I)
TOOLS = {"013_apple", "004_sugar_box", "040_large_marker", "030_fork", "007_tuna_fish_can", "031_spoon", "050_medium_clamp", "043_phillips_screwdriver"}


def roll_index(V, com, Rm):
    """Rm: world-from-body rotation of a resting pose."""
    W = (V - com) @ Rm.T; best = 9.0
    for b in np.arange(8) * np.pi / 8:
        u = np.array([np.cos(b), np.sin(b), 0.0]); e1 = np.array([-np.sin(b), np.cos(b), 0.0]); e2 = np.array([0, 0, 1.0]); ph = np.linspace(0, 2 * np.pi, 48, endpoint=False); D = np.outer(np.cos(ph), e1) + np.outer(np.sin(ph), e2); h = (W @ D.T).max(0); best = min(best, float((h.max() - h.min()) / h.mean()))
    return best


FIB = np.array([[np.cos(t) * np.sin(p), np.sin(t) * np.sin(p), np.cos(p)] for p, t in zip(np.arccos(1 - np.arange(300) / 300), np.pi * (1 + 5 ** 0.5) * np.arange(300))])


def axis_index(V, com):
    W = V - com; best = 9.0; ph = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    for u in FIB:
        e1 = np.cross(u, [0.3, 0.5, 0.81]); e1 /= np.linalg.norm(e1); e2 = np.cross(u, e1); D = np.outer(np.cos(ph), e1) + np.outer(np.sin(ph), e2); h = (W @ D.T).max(0); best = min(best, float((h.max() - h.min()) / h.mean()))
    return best


rows = {}; S = json.load(open("docs/cross_object_2_8/SPLIT.json")); S2 = json.load(open("docs/cross_object_2_8/SPLIT_OOD2.json"))
srcs = [("ycb", d, d.name, d.name) for d in sorted(YCB_MODELS.iterdir()) if (d / "collision.ply").exists()]
for d in sorted(Path(a.gso).iterdir()):
    if (d / "textured.obj").exists():
        m = json.loads((d / "meta.json").read_text()); srcs.append(("gso", d, d.name, f"{d.name} {m.get('description') or ''}"))
for src, d, name, text in srcs:
    r = dict(asset=name, source=src, reasons=[], license="CC-BY 4.0, Google Scanned Objects" if src == "gso" else "YCB object set, ManiSkill distribution")
    try:
        if src == "gso" and not (d / "collision.ply").exists():
            trimesh.load(d / "textured.obj", force="mesh", process=False).convex_hull.export(d / "collision.ply")
        hull = trimesh.load(d / "collision.ply", force="mesh").convex_hull; ext = np.sort(np.asarray(hull.bounding_box_oriented.primitive.extents, float)); fam, spher, aspect, fill = hull_family(hull, ext); mass = 300.0 * float(hull.volume); com = np.asarray(hull.center_mass, float); V = np.asarray(hull.vertices, float)
        N = hull.face_normals; A = hull.area_faces; flat = float(A[(N @ N[np.argmax(A)]) > 0.98].sum() / A.sum())
        r.update(family=fam, sphericity=spher, aspect=aspect, fill=fill, extents=ext.tolist(), volume_cm3=float(hull.volume * 1e6), mass=mass, flat_frac=flat)
        if BAD.search(text.replace("_", " ")): r["reasons"].append("excluded type by name or description")
        ai = axis_index(V, com); r["axis_index"] = ai
        if ai < 0.10: r["reasons"].append(f"body of revolution, axis index {ai:.2f}")
        if ext[2] >= 3 * ext[1] and ai < 0.25: r["reasons"].append(f"rod, axis index {ai:.2f}")
        if name in TOOLS: r["reasons"].append("held tool")
        if name == "077_rubiks_cube": r["reasons"].append("task object of phases 2.1-2.6")
        if ext[2] > 0.24 or ext[2] < 0.06: r["reasons"].append(f"largest extent {ext[2] * 1000:.0f} mm")
        if ext[0] < 0.018: r["reasons"].append(f"smallest extent {ext[0] * 1000:.0f} mm")
        if hull.volume * 1e6 < 30: r["reasons"].append("volume < 30 cm3")
        if mass > 0.8: r["reasons"].append(f"mass {mass:.2f} kg")
        if not r["reasons"]:
            P = [p for p in MS.stable_poses(hull) if p["prob"] >= 0.03 and p["margin_m"] >= 0.006]; yaw = [i for i, p in enumerate(P) if p["spread"] >= 0.12]; pairs = []
            ri = [roll_index(V, com, R.from_quat(p["q_xyzw"]).as_matrix()) for p in P]; pr = np.array([p["prob"] for p in P], float); rs = float(pr[np.array(ri) < 0.20].sum() / max(pr.sum(), 1e-9)) if P else 0.0; r["roll_index"] = [round(x, 3) for x in ri]; r["roll_share"] = rs
            if rs > 0.25: r["reasons"].append(f"rolls in {rs:.0%} of stable-pose probability")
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
            r.update(poses=P, yaw_poses=yaw, pairs=pairs)
            if not yaw: r["reasons"].append("no yaw-valid pose")
            if not pairs: r["reasons"].append("no reorientation pair")
            if not r["reasons"] and not a.no_physics:
                ok, log = FZ.settle_screen(name, r); r["settle"] = log; r["valid_yaw"] = [i for i in yaw if i in ok]; r["valid_pairs"] = [p for p in pairs if p["i"] in ok and p["j"] in ok]
                if not r["valid_yaw"] or not r["valid_pairs"]: r["reasons"].append("does not settle")
    except Exception as e:
        r["reasons"].append("error " + repr(e)[:100])
    r["eligible"] = not r["reasons"]; rows[name] = r; print(name[:40], src, "OK" if r["eligible"] else r["reasons"], flush=True)
    Path(a.out).write_text(json.dumps(rows, indent=0))
print(sum(r["eligible"] for r in rows.values()), "eligible of", len(rows), flush=True)
