"""Phase 3.10 corrected physical contracts for target objects (PLAN_310 §A.1). Simulator collision = the convex decomposition of
objdecomp.py; mass = density x volume of those pieces (the solid the simulator collides with), not of the convex hull as in Phase 3.9
(dr39.attach_mass), which overstated the mass of hollow objects by up to 4x. Geometric exclusion rule (no names): a scan whose surface
splits into two or more separated bodies (each >= 5 % of the surface samples, gap > max(3 mm, 3 median sample spacings)) is not one rigid object and is excluded."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from opportunistic_play.objdecomp import asset_dir, object_parts

GEOM310_VERSION = "geom310_v1"
BODY_GAP_M, BODY_MIN_FRAC, N_SAMPLES = 0.003, 0.05, 60000


def decomp_volume(asset: str, scale: float = 1.0) -> float:
    """Volume (m^3) of the convex pieces at isotropic `scale`."""
    return float(object_parts(asset)["parts_volume"]) * float(scale) ** 3


def scan_bodies(asset: str):
    """Separated bodies of the textured scan: surface samples linked when closer than BODY_GAP_M; returns sorted body fractions."""
    import trimesh
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    m = trimesh.load(asset_dir(asset) / "textured.obj", force="mesh"); X, _ = trimesh.sample.sample_surface(m, N_SAMPLES, seed=0); T = cKDTree(X)
    # link radius: the gap threshold, or three median sample spacings on large scans so that sampling sparsity never splits a body
    r = max(BODY_GAP_M, 3.0 * float(np.median(T.query(X, k=2)[0][:, 1])))
    A = T.sparse_distance_matrix(T, r, output_type="coo_matrix"); n, lab = connected_components(A, directed=False)
    fr = np.sort(np.bincount(lab) / len(X))[::-1]; return [round(float(f), 4) for f in fr[:6]], int((fr >= BODY_MIN_FRAC).sum())


def exclusion(asset: str) -> str | None:
    fr, n_big = scan_bodies(asset)
    return f"multi_body_scan ({n_big} bodies >= {BODY_MIN_FRAC:.0%} of the surface)" if n_big >= 2 else None


def attach_mass310(phys: dict, asset: str) -> dict:
    """mass = density x scaled decomposition volume; keeps dr39's name convention (asset@s<scale>)."""
    from opportunistic_play.phase39.dr39 import obj_name
    o = dict(phys["obj"]); v = decomp_volume(asset, o["scale"]); o["mass"] = round(float(o["density"]) * v, 5); o["volume_m3"] = round(v, 9); o["mass_rule"] = "density x decomposition volume (geom310)"; o["name"] = obj_name(asset, o["scale"])
    return dict(phys, obj=o, geom=GEOM310_VERSION)
