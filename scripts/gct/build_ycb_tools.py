"""Build collision/visual assets and tool metadata for the three YCB tools (EXP-1..3).

Inputs (authentic YCB scans):
  * 029_plate, 033_spatula: ManiSkill's copy of the YCB google_16k scan (~/.maniskill/data/assets/mani_skill2_ycb).
  * 027_skillet: not in ManiSkill's YCB set; google_16k archive from the official YCB S3 bucket (path argument).

Collision proxies (documented in README "Tool assets"):
  * ManiSkill's VHACD proxies are too coarse for this task: the spatula has 2 hulls (the 1 cm handle becomes a 3.2 cm
    hull and the blade+neck one 3.4 cm wedge) and the plate rim hulls are 2.2 cm thick. We therefore decompose the
    authentic visual mesh into many small convex hulls (slices along the long axis for the spatula, rings x sectors for
    the plate), which keeps thin edges thin.
  * The authentic 027_skillet scan was captured with its lid on: the mesh is closed over the pan (surface points only at
    the bottom and at z = 0.08-0.13 on the dome/knob, none on an inner wall), so the concave pan interior does not exist
    in the asset. Blocker mitigation: a lid-free pan proxy whose outer radius, rim height and bottom follow the scan
    (r_out 0.137 m, rim 0.084 m above the bottom), with a 4 mm wall and 5 mm bottom, plus slice hulls of the scanned
    handle. Same size as the real pan, not a custom larger scoop.
Masses: YCB published masses (Calli et al. 2015): skillet 0.950 kg, plate 0.279 kg, spatula 0.0515 kg; uniform density.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import trimesh

REPO = Path(__file__).resolve().parents[2]          # ported from the basketball-step branch (experiments/basketball_step)
OUT = REPO / "assets" / "ycb_tools"
YCB = Path.home() / ".maniskill/data/assets/mani_skill2_ycb/models"
MASS = {"027_skillet": 0.950, "029_plate": 0.279, "033_spatula": 0.0515,
        # oct29 generic tools (YCB published masses, Calli et al. 2015, rounded)
        "030_fork": 0.034, "031_spoon": 0.030, "032_knife": 0.031, "044_flat_screwdriver": 0.098, "048_hammer": 0.665,
        "042_adjustable_wrench": 0.252}
GENERIC = ("030_fork", "031_spoon", "032_knife", "044_flat_screwdriver", "048_hammer", "042_adjustable_wrench")


def hull_parts_from_slices(v: np.ndarray, axis: int, edges: np.ndarray, pad: float) -> list[trimesh.Trimesh]:
    parts = []
    for a, b in zip(edges[:-1], edges[1:]):
        s = v[(v[:, axis] >= a - pad) & (v[:, axis] <= b + pad)]
        if len(s) >= 8:
            parts.append(trimesh.convex.convex_hull(s))
    return parts


def ring_sector_parts(v: np.ndarray, r_edges, n_sec: int, pad: float) -> list[trimesh.Trimesh]:
    r = np.linalg.norm(v[:, :2], axis=1)
    th = np.arctan2(v[:, 1], v[:, 0])
    parts = []
    for r0, r1 in zip(r_edges[:-1], r_edges[1:]):
        if r0 == 0.0:  # central disc: one hull
            s = v[r <= r1 + pad]
            parts.append(trimesh.convex.convex_hull(s))
            continue
        for k in range(n_sec):
            t0 = -np.pi + 2 * np.pi * k / n_sec
            t1 = t0 + 2 * np.pi / n_sec
            dth = np.angle(np.exp(1j * (th - (t0 + t1) / 2)))
            m = (r >= r0 - pad) & (r <= r1 + pad) & (np.abs(dth) <= np.pi / n_sec + pad / max(r0, 1e-3))
            if m.sum() >= 8:
                parts.append(trimesh.convex.convex_hull(v[m]))
    return parts


def annular_sector(r_in, r_out, t0, t1, z0, z1) -> trimesh.Trimesh:
    pts = [[r * np.cos(t), r * np.sin(t), z] for r in (r_in, r_out) for t in (t0, (t0 + t1) / 2, t1) for z in (z0, z1)]
    return trimesh.convex.convex_hull(np.array(pts))


def write_tool(tid: str, parts: list[trimesh.Trimesh], visual: trimesh.Trimesh | None, meta: dict):
    d = OUT / tid
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("collision_*.obj"):
        f.unlink()
    vol = sum(p.volume for p in parts)
    for i, p in enumerate(parts):
        p.export(d / f"collision_{i:03d}.obj")
    if visual is not None:
        visual.export(d / "visual.obj")
    allv = np.concatenate([p.vertices for p in parts])
    meta.update(
        id=tid, mass=MASS[tid], n_collision_parts=len(parts), collision_volume_m3=float(vol),
        density=float(MASS[tid] / vol), bbox_min=allv.min(0).round(4).tolist(), bbox_max=allv.max(0).round(4).tolist(),
        part_max_thickness_m=float(max(np.sort(p.bounding_box_oriented.extents)[0] for p in parts)))
    (d / "meta.json").write_text(json.dumps(meta, indent=2))
    print(tid, f"parts={len(parts)} vol={vol*1e6:.0f}cm3 density={meta['density']:.0f} thick_max={meta['part_max_thickness_m']*1e3:.1f}mm")


def build_spatula():
    m = trimesh.load(YCB / "033_spatula/textured.obj", force="mesh")
    v = m.vertices
    edges = np.linspace(v[:, 0].min(), v[:, 0].max(), 25)  # ~1.3 cm slices along the long axis
    parts = hull_parts_from_slices(v, 0, edges, pad=0.002)
    blade = v[v[:, 0] > 0.065]
    c = blade.mean(0)
    _, _, vt = np.linalg.svd(blade - c)
    n = vt[2] if vt[2][2] > 0 else -vt[2]
    tip = v[np.argmax(v[:, 0])]
    meta = dict(
        source="ManiSkill mani_skill2_ycb 033_spatula textured.obj (YCB google_16k)", frame="ManiSkill YCB frame (bbox-centered); blade toward +x",
        functional_region=dict(kind="blade", center=c.round(4).tolist(), normal=n.round(4).tolist(), half_extent=[0.045, 0.042],
                               leading_edge=tip.round(4).tolist(), x_min=0.045),
    )
    write_tool("033_spatula", parts, m, meta)


def build_plate():
    m = trimesh.load(YCB / "029_plate/textured.obj", force="mesh")
    v = m.vertices
    parts = ring_sector_parts(v, [0.0, 0.085, 0.100, 0.115, 0.135], n_sec=16, pad=0.002)
    center_top = v[np.linalg.norm(v[:, :2], axis=1) < 0.03][:, 2].max()
    meta = dict(
        source="ManiSkill mani_skill2_ycb 029_plate textured.obj (YCB google_16k)", frame="ManiSkill YCB frame (bbox-centered); concave side +z",
        functional_region=dict(kind="disc", center=[0.0, 0.0, float(round(center_top, 4))], normal=[0.0, 0.0, 1.0], radius=0.09,
                               outer_radius=0.13),
    )
    write_tool("029_plate", parts, m, meta)


def build_skillet(scan_dir: Path):
    m = trimesh.load(scan_dir / "textured.obj", force="mesh")
    v = m.vertices.copy()
    center = np.array([-0.033, 0.048])  # pan axis in the scan frame (from the radial profile, see README)
    z_bot = v[:, 2].min()
    v[:, :2] -= center
    v[:, 2] -= z_bot
    r_out, wall, t_bot, h_rim = 0.137, 0.004, 0.005, 0.084
    parts = []
    disc = [[(r_out - wall) * np.cos(t), (r_out - wall) * np.sin(t), z] for t in np.linspace(0, 2 * np.pi, 33)[:-1] for z in (0, t_bot)]
    parts.append(trimesh.convex.convex_hull(np.array(disc)))
    n_sec = 24
    for k in range(n_sec):
        t0, t1 = 2 * np.pi * k / n_sec, 2 * np.pi * (k + 1) / n_sec
        parts.append(annular_sector(r_out - wall, r_out, t0, t1, 0.0, h_rim))
    handle = v[v[:, 1] < -(r_out - 0.002)]
    edges = np.linspace(handle[:, 1].min(), -(r_out - 0.002), 13)
    parts += hull_parts_from_slices(handle, 1, edges, pad=0.002)
    visual = trimesh.util.concatenate(parts)
    hsec = []
    for y0 in (-0.15, -0.165, -0.18, -0.20):
        s = v[np.abs(v[:, 1] - y0) < 0.004]
        hsec.append(dict(y=y0, x=float(s[:, 0].mean().round(4)), z=float(((s[:, 2].min() + s[:, 2].max()) / 2).round(4)),
                         width_x=float(np.ptp(s[:, 0]).round(4)), thick_z=float(np.ptp(s[:, 2]).round(4))))
    meta = dict(
        source=f"YCB google_16k 027_skillet ({scan_dir}); lid-free proxy (scan includes lid, see module docstring)",
        frame="origin at pan axis on the outer bottom; handle toward -y; pan opening +z",
        proxy=dict(r_out=r_out, wall=wall, bottom=t_bot, rim_height=h_rim, sectors=n_sec),
        handle_sections=hsec,
        functional_region=dict(kind="disc", center=[0.0, 0.0, t_bot], normal=[0.0, 0.0, 1.0], radius=r_out - wall,
                               outer_radius=r_out, rim_height=h_rim),
    )
    write_tool("027_skillet", parts, visual, meta)


def build_generic(tid: str):
    """oct29: any elongated YCB scan as a tool. Collision = convex hulls of ~1.3 cm slices along the scan's principal axis
    (thin parts stay thin, as for the spatula); the mount (grip point, axes) is derived in bdex.gct.effectors (grip "auto")."""
    m = trimesh.load(YCB / tid / "textured.obj", force="mesh")
    v = np.asarray(m.vertices); c = v.mean(0)
    _, _, vt = np.linalg.svd(v - c, full_matrices=False)
    t = (v - c) @ vt[0]
    edges = np.linspace(t.min(), t.max(), max(8, int((t.max() - t.min()) / 0.013) + 1))
    parts = []
    for a, b in zip(edges[:-1], edges[1:]):
        sl = v[(t >= a - 0.002) & (t <= b + 0.002)]
        if len(sl) >= 8:
            try:
                parts.append(trimesh.convex.convex_hull(sl))
            except Exception:
                pass
    write_tool(tid, parts, m, dict(source="ManiSkill mani_skill2_ycb %s textured.obj (YCB google_16k)" % tid,
                                   frame="ManiSkill YCB frame; slices along the principal axis", generic=True))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "generic":     # python scripts/gct/build_ycb_tools.py generic
        for tid in GENERIC:
            build_generic(tid)
        sys.exit(0)
    # python scripts/gct/build_ycb_tools.py [assets/ycb_raw/027_skillet/google_16k]
    build_spatula()
    build_plate()
    build_skillet(Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "assets/ycb_raw/027_skillet/google_16k")
