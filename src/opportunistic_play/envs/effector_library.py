"""Generic YCB effector library (Phase 2): any YCB mesh becomes a held effector `ycb:<id>` with a mount derived from its hull.

Mount rule (TCP frame: z = approach, out of the fingers; y = closing axis; pad tips at z ~ 0):
  * grasp axis   = the hull extent that fits the jaw (smallest extent ≤ 80 mm), aligned with TCP y;
  * protrusion   = the longest remaining extent, aligned with TCP +z (the tool points out of the gripper);
  * grip point   = 30 mm inside the near end along the protrusion axis (so ~30 mm of the object sit between the pads).
Physical-usability screen (NOT a performance screen): fits the jaw, hull volume ≥ 20 cm³, protrusion ≤ 220 mm, mass ≤ 1.5 kg.
Geometry families (for stratified splits) are assigned from hull shape statistics, not from names.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from opportunistic_play.common import REPO, dump_json
from opportunistic_play.envs.effectors import EFFECTORS, GRIPPER_MAX_WIDTH, YCB_MODELS

LIB_JSON = REPO / "configs" / "oplay" / "effector_library.json"
EXCLUDE = {"077_rubiks_cube", "063-a_marbles", "063-b_marbles", "059_chain"}           # the task object itself; granular / deformable sets


def ycb_ids():
    return sorted(p.name for p in YCB_MODELS.iterdir() if (p / "collision.ply").exists() and p.name not in EXCLUDE)


def mount_from_hull(asset: str, grip_depth=0.03, max_width=0.080):
    """Returns dict(R_tcp_tool, t_tcp_tool, grip_width, protrusion, family, usable, reason, mass, extents)."""
    import trimesh
    d = YCB_MODELS / asset
    m = trimesh.load(d / "collision.ply", force="mesh"); hull = m.convex_hull
    # oriented bounding box of the hull -> axes and extents (a box's faces, a can's axis)
    V = np.asarray(hull.vertices); obb = hull.bounding_box_oriented; T = np.asarray(obb.primitive.transform)
    axes = T[:3, :3].T; c = T[:3, 3]; ext = np.asarray(obb.primitive.extents, float)
    order = np.argsort(ext)                                                     # smallest first
    info = json.loads((YCB_MODELS / "info_pick_v0.json").read_text()) if (YCB_MODELS / "info_pick_v0.json").exists() else {}
    dens = float(info.get(asset, {}).get("density", 300.0)); mass = dens * float(hull.volume)
    grasp_i = None
    for i in order:                                                            # smallest extent that fits the jaw
        if ext[i] <= max_width:
            grasp_i = i; break
    out = dict(asset=asset, extents=sorted(ext.tolist()), hull_volume_cm3=float(hull.volume * 1e6), mass=mass)
    if grasp_i is None:
        return dict(out, usable=False, reason=f"no extent fits the jaw ({ext.min() * 1000:.0f} mm > {max_width * 1000:.0f} mm)")
    rest = [i for i in range(3) if i != grasp_i]; prot_i = max(rest, key=lambda i: ext[i]); third = [i for i in rest if i != prot_i][0]
    y_ax = axes[grasp_i]; z_ax = axes[prot_i]; x_ax = np.cross(y_ax, z_ax); x_ax /= np.linalg.norm(x_ax)
    if np.dot(np.cross(x_ax, y_ax), z_ax) < 0:
        z_ax = -z_ax
    Rm = np.stack([x_ax, y_ax, z_ax])                                           # rows: TCP axes expressed in asset frame -> p_tcp = Rm (p - g)
    t_prot = (V - c) @ z_ax; near = t_prot.min()
    # choose the end with the SMALLER cross-section as the handle end (gets the grip); flip z if the far end is thinner
    def section(mask):
        P = (V[mask] - c); P = P - np.outer(P @ z_ax, z_ax); return float(np.linalg.norm(P, axis=1).mean()) if mask.sum() > 3 else 1.0
    if section(t_prot < near + 0.25 * ext[prot_i]) > section(t_prot > t_prot.max() - 0.25 * ext[prot_i]):
        z_ax = -z_ax; x_ax = -x_ax; Rm = np.stack([x_ax, y_ax, z_ax]); t_prot = (V - c) @ z_ax; near = t_prot.min()
    g = c + z_ax * (near + grip_depth)
    protrusion = float(t_prot.max() - (near + grip_depth))
    usable = out["hull_volume_cm3"] >= 20 and protrusion <= 0.22 and mass <= 1.5
    reason = "" if usable else ("too small" if out["hull_volume_cm3"] < 20 else ("protrusion > 220 mm" if protrusion > 0.22 else "mass > 1.5 kg"))
    # geometry family from hull statistics (fill = hull volume / oriented-box volume; cylinders ~0.78, boxes > 0.85, spheres ~0.52)
    e = np.sort(ext); aspect = e[2] / max(e[0], 1e-6); mid = e[1] / max(e[0], 1e-6); fill = float(hull.volume / np.prod(e))
    spher = float((np.pi ** (1 / 3) * (6 * hull.volume) ** (2 / 3)) / hull.area)
    if spher > 0.9 and aspect < 1.4:
        family = "round"
    elif fill > 0.85:
        family = "box"
    elif 0.68 < fill <= 0.85 and mid < 1.25 and aspect > 1.2:
        family = "cylinder"
    elif aspect > 2.8 and fill < 0.6:
        family = "elongated"
    else:
        family = "irregular"
    return dict(out, usable=bool(usable), reason=reason, R_tcp_tool=Rm.tolist(), t_tcp_tool=(-Rm @ g).tolist(), grip_width=float(ext[grasp_i]),
                protrusion=protrusion, family=family, sphericity=spher, aspect=float(aspect), fill=fill)


def build_library(force=False) -> dict:
    if LIB_JSON.exists() and not force:
        return json.loads(LIB_JSON.read_text())
    lib = {a: mount_from_hull(a) for a in ycb_ids()}
    dump_json(lib, LIB_JSON); return lib


def register_ycb_effectors(lib: dict | None = None):
    """Add every usable library entry to EFFECTORS as `ycb:<id>` (mount = p_tcp = R p_asset + t)."""
    lib = lib or build_library()
    for a, e in lib.items():
        if e.get("usable"):
            EFFECTORS[f"ycb:{a}"] = dict(label=f"YCB {a} held in the jaw", asset=a, mass=e["mass"], R_tcp_tool=e["R_tcp_tool"], t_tcp_tool=e["t_tcp_tool"], grip_width=e["grip_width"])
    return lib


if __name__ == "__main__":
    lib = build_library(force=True)
    us = {a: e for a, e in lib.items() if e["usable"]}
    print(f"{len(us)} usable of {len(lib)}")
    for fam in sorted({e["family"] for e in us.values()}):
        print(fam, [a for a, e in us.items() if e["family"] == fam])
    print("unusable:", {a: e["reason"] for a, e in lib.items() if not e["usable"]})
