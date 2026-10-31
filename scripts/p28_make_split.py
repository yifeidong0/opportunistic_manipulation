"""Phase 2.8 frozen benchmark, part 1: geometric eligibility of every installed YCB mesh (no success data, no names as features).
  python scripts/p28_make_split.py            -> docs/cross_object_2_8/ELIGIBILITY.json (all meshes with reasons)
Rules (declared before any Phase 2.8 result):
  round / rolling excluded   sphericity > 0.92 (balls, marbles, near-spheres, pear, lemon ...; cups 0.90 and mug 0.89 stay); the 077 cube mesh is excluded as the earlier task object
  size                       largest extent 60-220 mm, smallest extent >= 18 mm, hull volume >= 30 cm3, mass <= 0.6 kg
  stable poses               trimesh quasi-static stable poses of the hull, merged within 15 deg of the down direction, probability >= 3 %,
                             COM stability margin >= 6 mm inside the support polygon
  yaw-valid pose             a stable pose whose footprint is not axisymmetric about the vertical (radial profile spread >= 12 %)
  reorientation pair         ordered pair of stable poses with a tilt of 45-135 deg and a tipping COM rise <= 50 mm
Near-duplicate shapes and the 15/5 split are decided in p28_freeze.py from these statistics only."""
import json, sys
from pathlib import Path
import numpy as np, trimesh
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, "src")
from opportunistic_play.envs.effector_library import YCB_MODELS, hull_family

TOOLS = ["013_apple", "004_sugar_box", "040_large_marker", "030_fork", "007_tuna_fish_can", "031_spoon", "050_medium_clamp", "043_phillips_screwdriver"]


def poly_margin(q, P2):
    try:
        h = ConvexHull(P2)
    except Exception:
        return -1.0
    return float(-(h.equations[:, :2] @ q + h.equations[:, 2]).max())


def stable_poses(hull):
    com = np.asarray(hull.center_mass, float); V = np.asarray(hull.vertices, float)
    T, P = trimesh.poses.compute_stable_poses(hull, center_mass=com, sigma=0.0, n_samples=1, threshold=0.0)
    groups = []
    for Ti, pi in sorted(zip(T, P), key=lambda x: -x[1]):
        Rm = np.asarray(Ti)[:3, :3]; down = Rm.T @ np.array([0, 0, -1.0])
        for g in groups:
            if g["down"] @ down > np.cos(np.radians(15)):
                g["prob"] += float(pi); break
        else:
            groups.append(dict(Rm=Rm, down=down, prob=float(pi)))
    out = []
    for g in groups:
        Rm = g["Rm"]; W = (V - com) @ Rm.T; z0 = W[:, 2].min(); sup = W[W[:, 2] < z0 + 0.002][:, :2]
        margin = poly_margin(np.zeros(2), sup) if len(sup) >= 3 else -1.0
        q = R.from_matrix(Rm).as_quat()                 # xyzw
        ang = np.arctan2(W[:, 1], W[:, 0]); r = np.hypot(W[:, 0], W[:, 1]); prof = np.zeros(72)
        idx = ((ang + np.pi) / (2 * np.pi) * 72).astype(int) % 72
        for k, ri in zip(idx, r):
            prof[k] = max(prof[k], ri)
        prof = prof[prof > 0]
        # radial support function of the footprint (robust against sparse hull vertices)
        dirs = np.stack([np.cos(np.arange(72) * 2 * np.pi / 72), np.sin(np.arange(72) * 2 * np.pi / 72)], 1); sf = (W[:, :2] @ dirs.T).max(0)
        spread = float((sf.max() - sf.min()) / sf.mean())
        out.append(dict(q_xyzw=q.tolist(), down_b=g["down"].tolist(), prob=g["prob"], margin_m=margin, com_h=float(-z0), spread=spread, foot=[float(np.ptp(W[:, 0])), float(np.ptp(W[:, 1]))], height=float(np.ptp(W[:, 2]))))
    return out


def tip_rise(hull, Rm_a, Rm_rel):
    """COM rise while tipping from pose a by the rotation Rm_rel about the horizontal axis (rotation about the support edge)."""
    com = np.asarray(hull.center_mass, float); V = np.asarray(hull.vertices, float); W = (V - com) @ Rm_a.T; rv = R.from_matrix(Rm_rel).as_rotvec()
    ang = np.linalg.norm(rv); h0 = -W[:, 2].min()
    if ang < 1e-6:
        return 0.0
    best = 0.0
    for f in np.linspace(0, 1, 25):
        Wf = R.from_rotvec(rv * f).apply(W); best = max(best, -Wf[:, 2].min() - h0)
    return float(best)


def main():
    rows = {}
    for d in sorted(p for p in YCB_MODELS.iterdir() if (p / "collision.ply").exists()):
        a = d.name; r = dict(asset=a, eligible=False, reasons=[])
        try:
            m = trimesh.load(d / "collision.ply", force="mesh"); hull = m.convex_hull; ext = np.sort(np.asarray(hull.bounding_box_oriented.primitive.extents, float))
            fam, spher, aspect, fill = hull_family(hull, ext); mass = 300.0 * float(hull.volume)
            # local curvature proxy: fraction of hull area on flat facet groups
            N = hull.face_normals; A = hull.area_faces; flat = float(A[(N @ N[np.argmax(A)]) > 0.98].sum() / A.sum())
            r.update(family=fam, sphericity=spher, aspect=aspect, fill=fill, extents=ext.tolist(), volume_cm3=float(hull.volume * 1e6), mass=mass, flat_frac=flat, n_verts=len(hull.vertices), watertight=bool(hull.is_watertight), is_tool=a in TOOLS)
            if a in TOOLS: r["reasons"].append("held-tool identity")
            if spher > 0.92: r["reasons"].append("round / rolling")
            if a == "077_rubiks_cube": r["reasons"].append("task object of phases 2.1-2.6")
            if ext[2] > 0.22 or ext[2] < 0.06: r["reasons"].append(f"largest extent {ext[2]*1000:.0f} mm")
            if ext[0] < 0.018: r["reasons"].append(f"smallest extent {ext[0]*1000:.0f} mm")
            if hull.volume * 1e6 < 30: r["reasons"].append("volume < 30 cm3")
            if mass > 0.6: r["reasons"].append("mass > 0.6 kg")
            if not r["reasons"]:
                P = stable_poses(hull); P = [p for p in P if p["prob"] >= 0.03 and p["margin_m"] >= 0.006]
                r["poses"] = P
                yaw_ok = [i for i, p in enumerate(P) if p["spread"] >= 0.12]
                pairs = []
                for i, a_ in enumerate(P):
                    Ra = R.from_quat(a_["q_xyzw"])
                    for j, b_ in enumerate(P):
                        if i == j: continue
                        da = Ra.apply(a_["down_b"]); db = Ra.apply(b_["down_b"]); tilt = np.degrees(np.arccos(np.clip(da @ db, -1, 1)))
                        if not 45 <= tilt <= 135: continue
                        ax = np.cross(db, da); ax /= max(np.linalg.norm(ax), 1e-9); Rrel = R.from_rotvec(ax * np.radians(tilt))
                        rise = tip_rise(hull, Ra.as_matrix(), Rrel.as_matrix())
                        if rise <= 0.05: pairs.append(dict(i=i, j=j, tilt_deg=float(tilt), rise_m=rise, rotvec_w=Rrel.as_rotvec().tolist()))
                r["yaw_poses"] = yaw_ok; r["pairs"] = pairs
                if not P: r["reasons"].append("no stable pose with margin")
                if not yaw_ok: r["reasons"].append("all stable poses axisymmetric")
                if not pairs: r["reasons"].append("no valid reorientation pair")
        except Exception as ex:
            r["reasons"].append("error " + repr(ex)[:80])
        r["eligible"] = not r["reasons"]; rows[a] = r
    Path("docs/cross_object_2_8/ELIGIBILITY.json").write_text(json.dumps(rows, indent=0))
    el = [r for r in rows.values() if r["eligible"]]
    print(len(rows), "meshes,", len(el), "eligible")
    for r in el: print(f"{r['asset']:26s} {r['family']:10s} ext {[int(e*1000) for e in r['extents']]} m {r['mass']*1000:4.0f}g sph {r['sphericity']:.2f} fill {r['fill']:.2f} poses {len(r['poses'])} yaw {len(r['yaw_poses'])} pairs {len(r['pairs'])}")
    print("rejected:", {a: r["reasons"] for a, r in rows.items() if not r["eligible"]})


if __name__ == "__main__":
    main()
