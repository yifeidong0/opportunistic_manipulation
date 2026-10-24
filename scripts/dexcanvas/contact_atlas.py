"""Contact atlas for irregular objects (exploration): the planner's categorical "face" becomes a categorical over surface PATCHES.
From a mesh: sample surface points with outward normals, cluster (k-means on position + scaled normal) into N patches; for a given
resting pose, classify each patch as pushable (horizontal normal: side push), pressable (upward normal: top press) or unusable
(downward / occluded by the table). The wrench screen then runs per patch: tip about the support-polygon edge in the tipping direction.
Outputs results/dexcanvas/atlas_<category>.png and .json. No simulator.

  python scripts/dexcanvas/contact_atlas.py banana powerdrill cube2 bowl
"""
import json, sys
from pathlib import Path

import numpy as np
import trimesh
from scipy.cluster.vq import kmeans2
from scipy.spatial import ConvexHull

ROOT = Path("/home/yif/datasets/dexcanvas")
G = 9.81


def rest_pose(mesh: trimesh.Trimesh):
    """Place the mesh on the table in its most stable orientation (trimesh stable poses) and return the transformed mesh."""
    T, probs = mesh.compute_stable_poses(n_samples=6, threshold=0.0)
    m = mesh.copy(); m.apply_transform(T[0])
    m.apply_translation([-m.centroid[0], -m.centroid[1], -m.bounds[0, 2]])     # centre xy at 0, bottom at z = 0
    return m, float(probs[0])


def atlas(mesh: trimesh.Trimesh, n_patches=24, n_samples=4000, seed=0):
    rng = np.random.default_rng(seed)
    pts, fid = trimesh.sample.sample_surface(mesh, n_samples, seed=seed)
    nrm = mesh.face_normals[fid]
    feat = np.concatenate([pts / (mesh.extents.max() + 1e-9), 0.35 * nrm], 1)
    cent, lab = kmeans2(feat, n_patches, minit="++", seed=seed)
    patches = []
    for k in range(n_patches):
        m = lab == k
        if m.sum() < 5:
            continue
        p = pts[m].mean(0); n = nrm[m].mean(0); n /= np.linalg.norm(n) + 1e-9
        kind = "press" if n[2] > 0.6 else ("push" if abs(n[2]) < 0.5 else "unusable")
        if kind == "push" and p[2] < 0.01:
            kind = "unusable"            # too low for the pad tip
        patches.append(dict(id=int(k), p=p.round(4).tolist(), n=n.round(3).tolist(), area_frac=float(m.mean()), kind=kind, spread=float(np.linalg.norm(pts[m] - p, axis=1).mean())))
    return patches


def support_polygon(mesh: trimesh.Trimesh, z_tol=0.004):
    low = mesh.vertices[mesh.vertices[:, 2] < mesh.bounds[0, 2] + z_tol][:, :2]
    if len(low) < 3:
        low = mesh.vertices[np.argsort(mesh.vertices[:, 2])[:8]][:, :2]
    hull = ConvexHull(low)
    return low[hull.vertices]


def tip_edge(poly, tip):
    """Support-polygon edge the object tips over when its top moves toward `tip`: the edge with the largest extent along tip
    (farthest vertex, and the neighbour that forms the edge most perpendicular to tip)."""
    d = poly @ tip[:2]
    i = int(np.argmax(d)); n = len(poly)
    cands = [((i - 1) % n), ((i + 1) % n)]
    j = max(cands, key=lambda j: d[j])
    return poly[i], poly[j]


def wrench_patch_screen(mesh, patches, mass, tip, mu_pad=0.8, mu_pivot=0.5, n_dir=36):
    poly = support_polygon(mesh); e0, e1 = tip_edge(poly, tip)
    e = np.array([*(0.5 * (e0 + e1)), 0.0]); ed = np.array([*(e1 - e0), 0.0]); ed /= np.linalg.norm(ed) + 1e-9
    c = np.array([*mesh.center_mass]) if mesh.is_watertight else mesh.centroid
    axis = ed
    tau_g = float(np.cross(c - e, [0, 0, -mass * G]) @ axis)
    if tau_g > 0:                                                           # orient the axis so gravity is restoring about the pivot
        axis, tau_g = -axis, -tau_g
    out = []
    for pa in patches:
        if pa["kind"] == "unusable":
            out.append(dict(**pa, feasible=False)); continue
        p = np.asarray(pa["p"]); n = np.asarray(pa["n"]); inward = -n
        a_ = np.array([1.0, 0, 0]) if abs(inward[0]) < 0.9 else np.array([0, 1.0, 0])
        t1 = np.cross(inward, a_); t1 /= np.linalg.norm(t1); t2 = np.cross(inward, t1)
        best = None
        for ang in np.linspace(0, np.arctan(mu_pad), 6):
            for ph in np.linspace(0, 2 * np.pi, n_dir, endpoint=False):
                d = np.cos(ang) * inward + np.sin(ang) * (np.cos(ph) * t1 + np.sin(ph) * t2)
                if pa["kind"] == "push" and np.arcsin(np.clip(d[2], -1, 1)) > 0.1:
                    continue                                                  # pad geometry: a side push cannot rise with the edge
                lever = float(np.cross(p - e, d) @ axis)
                if lever <= 1e-6:
                    continue
                F = -tau_g / lever
                r = -(F * d + np.array([0, 0, -mass * G]))
                if r[2] < 0 or np.linalg.norm(r[:2]) > mu_pivot * r[2]:
                    continue
                if best is None or F < best["F"]:
                    best = dict(F=float(F), d=d.round(3).tolist())
        out.append(dict(**pa, feasible=best is not None, **(best or {})))
    return out, dict(edge=[e0.tolist(), e1.tolist()], axis=axis.round(3).tolist(), tau_g=tau_g, support_polygon=poly.tolist())


def main():
    out_dir = Path("results/dexcanvas"); out_dir.mkdir(exist_ok=True)
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cats = sys.argv[1:] or ["banana", "powerdrill", "cube2", "bowl"]
    fig, axs = plt.subplots(2, len(cats), figsize=(4.2 * len(cats), 7.6))
    summary = {}
    for j, cat in enumerate(cats):
        mesh = trimesh.load(str(ROOT / "assets" / "objects" / cat / "mesh.stl"), force="mesh")
        if len(mesh.faces) > 60000:                                        # heavy YCB scans: work on a random face subset for the atlas
            keep = np.random.default_rng(0).choice(len(mesh.faces), 60000, replace=False)
            mesh = trimesh.Trimesh(mesh.vertices, mesh.faces[keep], process=True)
        try:
            m, prob = rest_pose(mesh)
        except Exception:
            m, prob = mesh.copy(), 0.0
            m.apply_translation([-m.centroid[0], -m.centroid[1], -m.bounds[0, 2]])
        vol = m.volume if m.is_watertight and m.volume > 0 else float(np.prod(m.extents)) * 0.4
        mass = 600.0 * vol
        pa = atlas(m)
        rows, meta = wrench_patch_screen(m, pa, mass, np.array([0, 1.0, 0]))
        feas = sorted([r for r in rows if r["feasible"]], key=lambda r: r["F"])
        summary[cat] = dict(extents_cm=(m.extents * 100).round(1).tolist(), mass_kg=round(mass, 3), rest_pose_prob=prob, n_patches=len(pa),
                            n_push=sum(1 for r in pa if r["kind"] == "push"), n_press=sum(1 for r in pa if r["kind"] == "press"),
                            n_feasible=len(feas), best=[dict(id=r["id"], kind=r["kind"], F=round(r["F"], 2), p=r["p"], d=r["d"]) for r in feas[:5]], **meta)
        # plots: top view (x, y) and side view (y, z) with patches coloured by kind, feasible ones ringed, best marked
        hull = m.convex_hull
        for ax, (ix, iy, nm) in zip(axs[:, j], [(0, 1, "top view"), (1, 2, "side view (y, z)")]):
            hv = hull.vertices[:, [ix, iy]]; h2 = ConvexHull(hv); poly = hv[h2.vertices]
            ax.fill(poly[:, 0], poly[:, 1], color="#d9a04a", alpha=0.35, ec="k", lw=0.8)
            if iy == 2:
                ax.axhline(0, color="k", lw=1)
            else:
                sp = np.array(meta["support_polygon"]); ax.plot(np.r_[sp[:, 0], sp[0, 0]], np.r_[sp[:, 1], sp[0, 1]], "k--", lw=0.8)
                e0, e1 = np.array(meta["edge"]); ax.plot([e0[0], e1[0]], [e0[1], e1[1]], "r-", lw=2.5, label="tip edge")
            for r in rows:
                p = np.asarray(r["p"]); n = np.asarray(r["n"])
                col = {"push": "#2a78d6", "press": "#6250d6", "unusable": "#aaa"}[r["kind"]]
                ax.scatter(p[ix], p[iy], s=28, color=col, ec="k" if r["feasible"] else "none", lw=1.2, zorder=4)
                ax.plot([p[ix], p[ix] + 0.012 * n[ix]], [p[iy], p[iy] + 0.012 * n[iy]], color=col, lw=0.8)
            for r in feas[:1]:
                p = np.asarray(r["p"]); d = np.asarray(r["d"])
                ax.arrow(p[ix] - 0.03 * d[ix], p[iy] - 0.03 * d[iy], 0.028 * d[ix], 0.028 * d[iy], color="r", width=0.0015, zorder=6)
            ax.set_aspect("equal"); ax.set_title(f"{cat} · {nm}" + (f" · best {feas[0]['kind']} {feas[0]['F']:.1f} N" if feas and iy == 2 else ""), fontsize=9)
        print(cat, json.dumps({k: v for k, v in summary[cat].items() if k in ("extents_cm", "mass_kg", "n_patches", "n_push", "n_press", "n_feasible")}), "best", summary[cat]["best"][:2])
    fig.suptitle("Contact atlas: surface patches (blue = pushable side, purple = pressable top, grey = unusable), ringed = can start a tumble toward +y under the wrench screen; red arrow = cheapest", fontsize=9)
    fig.tight_layout(); fig.savefig(out_dir / "contact_atlas.png", dpi=110)
    (out_dir / "contact_atlas.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
