"""Convex decomposition of target-object meshes for simulator collision (added 2026-11-14 after the user found that every mesh object had
collided as one convex hull since Phase 2.7: cups, pots and figures lost their concavities).

Source per asset:
  * YCB (ManiSkill mani_skill2_ycb): collision.ply is already a convex decomposition (one connected component per convex piece, as
    ManiSkill itself loads it); it is used as is.
  * Google Scanned Objects: collision.ply there is the convex hull of the scan (scripts/v2/audit_assets.py), so the textured scan is
    decomposed with CoACD (Wei et al., SIGGRAPH 2022) at fixed parameters (PARAMS, seed 0).
Output (cached once per asset, written atomically): results/object_decomp/<asset>/parts.ply (convex pieces, disjoint vertex sets, unscaled
asset frame), pieces/piece_XX.obj (the same pieces one per file: the simulator adds them one by one, because SAPIEN's multi-convex loader
crashed on the combined file of two figures) and meta.json (parameters, piece count, volumes, concavity, sha256 of source and output).
Scale is applied at load time.

  python -c "from opportunistic_play.objdecomp import object_parts; print(object_parts('Lego_Friends_Mia'))"
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DECOMP_DIR = ROOT / "results" / "object_decomp"
YCB_MODELS = Path.home() / ".maniskill/data/assets/mani_skill2_ycb/models"
GSO_MODELS = Path.home() / "datasets/gso_models"
PARAMS = dict(threshold=0.04, max_convex_hull=32, preprocess_mode="auto", preprocess_resolution=50, resolution=2000, mcts_nodes=20,
              mcts_iterations=150, mcts_max_depth=3, pca=False, merge=True, seed=0)
VERSION = "objdecomp_v1"


def asset_dir(asset: str) -> Path:
    d = Path(asset) if Path(asset).exists() else YCB_MODELS / asset
    if not d.exists() and (GSO_MODELS / asset).exists():
        d = GSO_MODELS / asset
    if not d.exists():
        raise FileNotFoundError(f"object asset {asset!r} not found under {YCB_MODELS} or {GSO_MODELS}")
    return d


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def _atomic_write_bytes(p: Path, data: bytes):
    tmp = p.with_name(p.name + ".tmp"); tmp.write_bytes(data); os.replace(tmp, p)


def _concavity(mesh, parts, n=4000):
    """Volume of the convex hull not covered by the pieces, and the deepest hull-surface point below the scan surface (m)."""
    import trimesh
    hull = mesh.convex_hull; v_parts = float(sum(p.volume for p in parts))
    pts, _ = trimesh.sample.sample_surface(hull, n, seed=0)
    d = np.abs(trimesh.proximity.ProximityQuery(mesh).signed_distance(pts))
    return dict(hull_volume=float(hull.volume), parts_volume=v_parts, hull_fill=v_parts / max(float(hull.volume), 1e-12),
                hull_gap_max_m=float(d.max()), hull_gap_p95_m=float(np.percentile(d, 95)))


def _pieces(out: Path, n_parts: int) -> list:
    """One .obj per convex piece, split from parts.ply without merging vertices (pieces that touch stay separate); written once, atomically."""
    import shutil
    import trimesh
    pd = out / "pieces"
    if not pd.exists():
        parts = trimesh.load(out / "parts.ply", force="mesh", process=False).split(only_watertight=False)
        if len(parts) != n_parts:
            raise RuntimeError(f"{out.name}: parts.ply splits into {len(parts)} pieces, meta says {n_parts}")
        tmp = out / "pieces.tmp"
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir()
        for i, p in enumerate(parts):
            (tmp / f"piece_{i:02d}.obj").write_text(p.export(file_type="obj"))
        os.replace(tmp, pd)
    return [str(p) for p in sorted(pd.glob("piece_*.obj"))]


def object_parts(asset: str, rebuild: bool = False) -> dict:
    """Paths of the convex pieces of `asset` (unscaled; `path` = all pieces in one file, `pieces` = one file each) plus their metadata;
    builds and caches them on first use."""
    import trimesh
    d = asset_dir(asset); out = DECOMP_DIR / d.name; meta_p = out / "meta.json"; parts_p = out / "parts.ply"
    if meta_p.exists() and parts_p.exists() and not rebuild:
        meta = json.loads(meta_p.read_text())
        if meta.get("version") == VERSION:
            return dict(meta, path=str(parts_p), pieces=_pieces(out, meta["n_parts"]))
    out.mkdir(parents=True, exist_ok=True); t0 = time.time()
    scan = trimesh.load(d / "textured.obj", force="mesh")
    if d.parent == YCB_MODELS:
        src = d / "collision.ply"; col = trimesh.load(src, force="mesh")
        parts = [p.convex_hull for p in col.split(only_watertight=False) if len(p.vertices) >= 4]; method = "ycb_collision_ply"; params = {}
    else:
        import coacd
        coacd.set_log_level("error"); src = d / "textured.obj"
        res = coacd.run_coacd(coacd.Mesh(np.asarray(scan.vertices, float), np.asarray(scan.faces, int)), **PARAMS)
        parts = [trimesh.Trimesh(np.asarray(v), np.asarray(f)).convex_hull for v, f in res]; method = "coacd"; params = PARAMS
    parts = [p for p in parts if p.volume > 1e-10]
    if not parts:
        raise RuntimeError(f"{asset}: decomposition produced no convex piece")
    comb = trimesh.util.concatenate(parts)
    _atomic_write_bytes(parts_p, comb.export(file_type="ply"))
    meta = dict(version=VERSION, asset=d.name, source=str(src), source_sha=_sha(src), method=method, params=params, n_parts=len(parts),
                parts_sha=_sha(parts_p), build_s=round(time.time() - t0, 1), **_concavity(scan, parts))
    _atomic_write_bytes(meta_p, json.dumps(meta, indent=1).encode())
    if (out / "pieces").exists():
        import shutil
        shutil.rmtree(out / "pieces")
    return dict(meta, path=str(parts_p), pieces=_pieces(out, meta["n_parts"]))


def parts_mass_properties(parts_path: str, scale, mass: float):
    """Volume, centre of mass and full inertia tensor (about the centre of mass, asset frame) of the convex pieces at uniform density and
    total `mass`; `scale` is a float or an (sx, sy, sz) triple applied to the unscaled pieces."""
    import trimesh
    parts = [p.convex_hull for p in trimesh.load(parts_path, force="mesh", process=False).split(only_watertight=False) if len(p.vertices) >= 4]
    for p in parts:
        p.apply_scale(scale)
    vol = np.array([p.volume for p in parts]); V = float(vol.sum()); rho = mass / V
    com = sum(v * np.asarray(p.center_mass) for v, p in zip(vol, parts)) / V
    I = np.zeros((3, 3))
    for v, p in zip(vol, parts):
        Ip = np.asarray(p.moment_inertia) * rho                                    # trimesh: unit density, about the piece's own COM
        r = np.asarray(p.center_mass) - com; I += Ip + rho * v * (np.dot(r, r) * np.eye(3) - np.outer(r, r))
    return dict(volume=V, com=com, inertia=I)


def outline_edges(asset: str, scale, n_faces: int = 900, angle_deg: float = 28.0, max_edges: int = 420):
    """Wireframe of the scan's true shape for render-only goal ghosts: the scan decimated to ~n_faces, its feature edges (dihedral angle >
    angle_deg) and open-boundary edges, longest first. Returns (V (n,3) scaled asset frame, E (m,2) vertex index pairs)."""
    import trimesh
    m = trimesh.load(asset_dir(asset) / "textured.obj", force="mesh"); m.apply_scale(scale)
    if len(m.faces) > n_faces:
        m = m.simplify_quadric_decimation(face_count=n_faces)
    ang = np.asarray(m.face_adjacency_angles); E = np.asarray(m.face_adjacency_edges)[ang > np.radians(angle_deg)]
    from trimesh.grouping import group_rows
    ed = np.sort(np.asarray(m.edges), axis=1); bnd = ed[group_rows(ed, require_count=1)]
    E = np.unique(np.sort(np.concatenate([E.reshape(-1, 2), bnd.reshape(-1, 2)], 0), axis=1), axis=0); V = np.asarray(m.vertices, float)
    E = E[np.argsort(-np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1))][:max_edges]
    return V, E
