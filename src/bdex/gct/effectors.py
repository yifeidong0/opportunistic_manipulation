"""Student effectors: the closed jaw, the open jaw (grasp) and procedural tools mounted on the gripper (tool-changer
mount: a fixed URDF link on the TCP, not a grasp). Every effector exposes an *effector atlas* in the TCP frame:
faces e = (point e_p, outward normal e_n) that can touch the object, plus body points for the collision screen.

TCP frame (xArm gripper): z = approach (out of the fingers), y = finger closing axis.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

from bdex.gct.objects import REPO

ROBOT_DIR = REPO / "assets" / "robots" / "xarm7_xarm_gripper"
GEOM_JSON = REPO / "configs" / "gct" / "gripper_points.json"
TOOL_IDS = ("spatula_wide", "hook_thin_long", "rod_thin")
JAW_OPEN_MAX = 0.080          # usable jaw opening for a grasp (m; measured 0.089 between pad tips, keep a margin)

# closed fingers in the TCP frame (configs/contact_redistribution/finger_geometry.json)
FINGER_LO = np.array([-0.016, -0.0327, -0.0644]); FINGER_HI = np.array([0.016, 0.0327, 0.0025])



def _atomic_write(path, text):
    """Write via a temporary file and rename, so a concurrent reader never sees a half-written file."""
    import os
    tmp = path.with_name(path.name + ".%d.tmp" % os.getpid()); tmp.write_text(text); os.replace(tmp, path)

def _box_corners(lo, hi):
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])


def _grid_box(lo, hi, n=4, spacing=0.01):
    """Points on the surface of a box, at most `spacing` apart (at least n per axis)."""
    g = [np.linspace(lo[k], hi[k], max(n, int(np.ceil((hi[k] - lo[k]) / spacing)) + 1)) for k in range(3)]
    P = np.stack(np.meshgrid(*g, indexing="ij"), -1).reshape(-1, 3)
    on = (np.isclose(P, lo) | np.isclose(P, hi)).any(1)
    return P[on]


# ------------------------------------------------------------------------------------------------ tools as URDF links

def tool_boxes(tool_id):
    """Boxes of a procedural tool in the TCP frame: list of (center, R (3x3), half, role). Mount: tool x = TCP x,
    tool z = -TCP z (the tool lies flat under a top-down gripper), tool origin (handle centre) at the TCP."""
    from bdex.assets.tools import default_inventory
    tool = next(t for t in default_inventory() if t.tool_id == tool_id)
    Rm = R.from_euler("x", np.pi)
    out = []
    for b in tool.shape.boxes:
        q = np.asarray(b.quat, float)                       # wxyz
        Rb = Rm * R.from_quat([q[1], q[2], q[3], q[0]])
        out.append((Rm.apply(np.asarray(b.pos, float)), Rb.as_matrix(), np.asarray(b.half, float), b.role))
    return out, tool


def tool_agent_uid(tool_id):
    """Write the gripper URDF with the tool as a fixed link on `tcp` and register an agent class for it."""
    from mani_skill.agents.registration import REGISTERED_AGENTS, register_agent
    from bdex.contact_redistribution.robot import XArm7CR
    uid = f"xarm7_cr_{tool_id}"
    if uid in REGISTERED_AGENTS:
        return uid
    base = (ROBOT_DIR / "xarm7_xarm_gripper.urdf").read_text()
    geo = []
    if tool_id in YCB_TOOLS:                                   # mesh tool: convex parts + visual, already in the TCP frame
        parts, vis, meta = ycb_tool_parts(tool_id); m = float(meta["mass"])
        sub = ROBOT_DIR / f"ycb_{tool_id}"; sub.mkdir(exist_ok=True)
        for i, p in enumerate(parts):
            p.export(sub / f"collision_{i:03d}.obj")
            geo.append(f'<collision><origin xyz="0 0 0" rpy="0 0 0"/><geometry><mesh filename="ycb_{tool_id}/collision_{i:03d}.obj"/></geometry></collision>')
        vis.export(sub / "visual.obj")
        geo.append(f'<visual><origin xyz="0 0 0" rpy="0 0 0"/><geometry><mesh filename="ycb_{tool_id}/visual.obj"/></geometry></visual>')
        com = np.mean([p.center_mass for p in parts], 0)
    else:
        boxes, tool = tool_boxes(tool_id); m = tool.mass; com = np.array([0.05, 0, 0])
    for c, Rb, h, role in ([] if tool_id in YCB_TOOLS else boxes):
        rpy = R.from_matrix(Rb).as_euler("xyz")
        org = '<origin xyz="%.5f %.5f %.5f" rpy="%.5f %.5f %.5f"/>' % (*c, *rpy)
        box = '<geometry><box size="%.5f %.5f %.5f"/></geometry>' % tuple(2 * h)
        geo.append(f'<visual>{org}{box}<material name="tool_{role}"><color rgba="0.22 0.24 0.28 1"/></material></visual>')
        geo.append(f"<collision>{org}{box}</collision>")
    I = [m * 0.01 ** 2] * 3
    if tool_id in YCB_TOOLS:                                   # solid box of the tool's extent
        e = np.ptp(np.concatenate([p.vertices for p in parts]), 0)
        I = [m / 12 * (e[1] ** 2 + e[2] ** 2), m / 12 * (e[0] ** 2 + e[2] ** 2), m / 12 * (e[0] ** 2 + e[1] ** 2)]
    link = (f'<link name="tool"><inertial><origin xyz="{com[0]:.4f} {com[1]:.4f} {com[2]:.4f}"/><mass value="{m:.4f}"/>'
            f'<inertia ixx="{I[0]:.2e}" ixy="0" ixz="0" iyy="{I[1]:.2e}" iyz="0" izz="{I[2]:.2e}"/></inertial>{"".join(geo)}</link>'
            '<joint name="tool_fix" type="fixed"><parent link="tcp"/><child link="tool"/><origin xyz="0 0 0" rpy="0 0 0"/></joint>')
    path = ROBOT_DIR / f"xarm7_cr_{tool_id}.urdf"
    _atomic_write(path, base.replace("</robot>", link + "</robot>"))         # parallel jobs read it while others rewrite it
    srdf = ROBOT_DIR / "xarm7_xarm_gripper.srdf"
    if srdf.exists():
        _atomic_write(ROBOT_DIR / f"xarm7_cr_{tool_id}.srdf", srdf.read_text())
    cfg = dict(XArm7CR.urdf_config)
    cfg = dict(_materials=dict(cfg["_materials"], tool=dict(static_friction=0.6, dynamic_friction=0.6, restitution=0.0)),
               link=dict(cfg["link"], tool=dict(material="tool")))
    cls = type(f"XArm7CR_{tool_id}", (XArm7CR,), dict(uid=uid, urdf_path=str(path), urdf_config=cfg, disable_self_collisions=True))
    register_agent()(cls)
    return uid


# ------------------------------------------------------------------------------------------------ YCB scans as tools

YCB_DIR = REPO / "assets" / "ycb_tools"          # built by scripts/gct/build_ycb_tools.py (collision parts + visual + meta)
# Mount = rigid tool-changer link like the procedural tools: the asset point `grip` goes to the TCP origin and the asset axes
# map to the TCP axes by M (p_tcp = M (p_asset - grip)); the working part points along +x of the TCP and its top / open side
# faces -z (up under a top-down gripper). Pan and spatula are held at the handle, the plate by a top-down rim pinch (closing
# axis radial, the plate level beside the fingers along +y). The jaw is not simulated around the handle (fixed link, self-collisions off).
YCB_TOOLS = {
    "pan": dict(asset="027_skillet", label="YCB 027 skillet (lid-free proxy)", M=[[0, 1, 0], [1, 0, 0], [0, 0, -1]], grip="handle@-0.18"),
    "plate": dict(asset="029_plate", label="YCB 029 plate", M=[[0, -1, 0], [-1, 0, 0], [0, 0, -1]], grip="rim"),
    "yspatula": dict(asset="033_spatula", label="YCB 033 spatula", M=[[1, 0, 0], [0, -1, 0], [0, 0, -1]], grip="handle_end"),
    # oct29: elongated YCB scans with a mount derived from the geometry (M / grip "auto", _auto_mount)
    "yfork": dict(asset="030_fork", label="YCB 030 fork", M="auto", grip="auto"),
    "yspoon": dict(asset="031_spoon", label="YCB 031 spoon", M="auto", grip="auto"),
    "yknife": dict(asset="032_knife", label="YCB 032 knife", M="auto", grip="auto"),
    "yscrewdriver": dict(asset="044_flat_screwdriver", label="YCB 044 flat screwdriver", M="auto", grip="auto"),
    "yhammer": dict(asset="048_hammer", label="YCB 048 hammer", M="auto", grip="auto"),
    "ywrench": dict(asset="042_adjustable_wrench", label="YCB 042 adjustable wrench", M="auto", grip="auto"),
}


def _auto_mount(V):
    """Mount of an elongated tool from its vertices (asset frame): tool x = principal axis from the handle end (the end with
    the smaller cross-section) to the functional end; tool z = the thinnest direction of the functional end (a blade or bowl
    lies flat, its face along z); grip = 3 cm inside the handle end on the centre line. Returns (M, grip) with
    p_tcp = M (p_asset - grip), as the hand-written mounts."""
    c = V.mean(0); _, _, vt = np.linalg.svd(V - c, full_matrices=False); ax = vt[0]
    t = (V - c) @ ax; lo, hi = t.min(), t.max()

    def section(mask):
        d = V[mask] - c; d = d - np.outer(d @ ax, ax)
        return float(np.linalg.norm(d, axis=1).max()) if mask.sum() > 3 else 1.0
    if section(t < lo + 0.25 * (hi - lo)) > section(t > hi - 0.25 * (hi - lo)):
        ax = -ax; t = -t; lo, hi = -hi, -lo
    far = V[t > hi - 0.25 * (hi - lo)] - c; far = far - np.outer(far @ ax, ax)
    _, _, w = np.linalg.svd(far, full_matrices=False); z = w[1] - (w[1] @ ax) * ax; z /= np.linalg.norm(z)   # w[2] is ax itself
    y = np.cross(z, ax); M = np.stack([ax, y, z])
    near = V[np.abs(t - (lo + 0.03)) < 0.006]
    g = (near.mean(0) if len(near) > 3 else c + ax * (lo + 0.03))
    return M, g


def _ycb_grip(spec, meta, V):
    if spec["grip"].startswith("handle@"):                     # pan: a measured handle cross-section (meta.handle_sections)
        y = float(spec["grip"].split("@")[1]); h = min(meta["handle_sections"], key=lambda r: abs(r["y"] - y))
        return np.array([h["x"], h["y"], h["z"]])
    if spec["grip"] == "handle_end":                           # spatula: 3 cm from the handle end, on the handle centre line
        x0 = V[:, 0].min() + 0.03; s = V[np.abs(V[:, 0] - x0) < 0.004]
        return np.array([x0, s[:, 1].mean(), 0.5 * (s[:, 2].min() + s[:, 2].max())])
    r = np.linalg.norm(V[:, :2], axis=1); rim = V[r > r.max() - 0.012]   # plate: rim pinch at +x
    return np.array([r.max() - 0.008, 0.0, 0.5 * (rim[:, 2].min() + rim[:, 2].max())])


def ycb_tool_parts(tool_id):
    """Convex collision parts and the visual mesh of a YCB tool in the TCP frame (trimesh), plus its meta."""
    import trimesh
    spec = YCB_TOOLS[tool_id]; d = YCB_DIR / spec["asset"]
    meta = json.loads((d / "meta.json").read_text())
    parts = [trimesh.load(f, force="mesh") for f in sorted(d.glob("collision_*.obj"))]
    if spec["M"] == "auto":
        M, g = _auto_mount(np.concatenate([p.vertices for p in parts]))
    else:
        g = _ycb_grip(spec, meta, np.concatenate([p.vertices for p in parts])); M = np.asarray(spec["M"], float)
    T = np.eye(4); T[:3, :3] = M; T[:3, 3] = -M @ g
    assert np.isclose(np.linalg.det(M), 1.0)
    for p in parts:
        p.apply_transform(T)
    vis = trimesh.load(d / "visual.obj", force="mesh"); vis.apply_transform(T)
    return parts, vis, meta


def _inside_parts(P, parts, margin=0.0):
    inside = np.zeros(len(P), bool)
    for p in parts:
        A = p.convex_hull.face_normals; b = np.einsum("ij,ij->i", A, p.convex_hull.triangles[:, 0])
        inside |= (P @ A.T - b < -margin).all(1)
    return inside


def _ycb_surface(parts, spacing=0.004, seed=0):
    """Outer surface samples of a union of convex parts: (points, outward normals), dropping samples covered by another part."""
    import trimesh
    rng = np.random.default_rng(seed); P, N = [], []
    for p in parts:
        n = max(8, int(p.area / spacing ** 2))
        pts, fi = trimesh.sample.sample_surface(p, n, seed=int(rng.integers(1 << 30)))
        P.append(pts); N.append(p.face_normals[fi])
    P = np.concatenate(P); N = np.concatenate(N)
    keep = ~_inside_parts(P + 0.003 * N, parts)
    return P[keep], N[keep]


def _ycb_faces(P, N, n_faces=14, r_excl=0.05, seed=0):
    """Working faces of a mesh tool: clusters of outer-surface samples by position and normal, away from the grip."""
    from scipy.cluster.vq import kmeans2
    far = np.linalg.norm(P, axis=1) > r_excl
    P, N = P[far], N[far]
    X = np.concatenate([P, 0.12 * N], 1)                       # normals weigh enough to split the two sides of a 4 mm wall
    _, lab = kmeans2(X, n_faces, seed=seed, minit="++")
    faces = []
    for k in range(n_faces):
        m = lab == k
        if m.sum() < 10:
            continue
        nm = N[m].mean(0); coh = np.linalg.norm(nm)
        if coh < 0.85:                                         # mixed orientations (an edge region): not a face
            continue
        nm /= coh; c = P[m].mean(0); j = int(np.argmin(np.linalg.norm(P[m] - c, axis=1)))
        Q = P[m] - P[m][j]; Q -= np.outer(Q @ nm, nm)
        faces.append((f"f{k:02d}", P[m][j], nm, float(2 * np.sqrt(np.linalg.eigvalsh(Q.T @ Q / len(Q))[-2:].prod()) ** 0.5)))
    return faces


# ------------------------------------------------------------------------------------------------ effector atlas

class Effector:
    """kind: 'jaw' (closed-jaw pushes + open-jaw grasps), 'jaw_push' (pushes only) or 'tool:<id>'."""

    def __init__(self, kind: str):
        self.kind = kind
        self.tool_id = kind.split(":", 1)[1] if kind.startswith("tool:") else None
        self.can_grasp = kind == "jaw"
        g = json.loads(GEOM_JSON.read_text()) if GEOM_JSON.exists() else {}
        body = [_grid_box(FINGER_LO, FINGER_HI)]
        for lo, hi in g.get("gripper_aabbs", []):              # gripper base / knuckles in the TCP frame (closed jaw)
            body.append(_grid_box(np.asarray(lo), np.asarray(hi), 3, spacing=0.02))
        faces = []
        if self.tool_id is None:
            lo, hi = FINGER_LO, FINGER_HI
            mid = 0.5 * (lo + hi); z_face = hi[2] - 0.012          # side faces: 12 mm behind the pad tips
            faces = [("tip", [0, 0, hi[2]], [0, 0, 1.0], 0.016),
                     ("side+y", [0, hi[1], z_face], [0, 1.0, 0], 0.016), ("side-y", [0, lo[1], z_face], [0, -1.0, 0], 0.016),
                     ("side+x", [hi[0], 0, z_face], [1.0, 0, 0], 0.016), ("side-x", [lo[0], 0, z_face], [-1.0, 0, 0], 0.016)]
            self.mu = 1.0                                           # pad (2.0) against object (0.5), PhysX average
            self.torsion_r = 0.015                                  # finger links have a 1.5 cm torsional patch (robot.py): soft-finger contact
        elif self.tool_id in YCB_TOOLS:
            parts, _, _ = ycb_tool_parts(self.tool_id)
            P, N = _ycb_surface(parts)
            body.append(P[np.random.default_rng(0).choice(len(P), min(len(P), 1500), replace=False)])
            faces = _ycb_faces(P, N)
            self.mu = 0.55; self.torsion_r = 0.0
        else:
            boxes, _ = tool_boxes(self.tool_id)
            for c, Rb, h, role in boxes:
                corners = (Rb @ (_box_corners(-h, h)).T).T + c
                body.append(corners); body.append((Rb @ _grid_box(-h, h, 4).T).T + c)
                if role in ("handle", "neck", "crank"):      # connectors are not working faces
                    continue
                for ax in range(3):
                    for sgn in (1, -1):
                        n = sgn * Rb[:, ax]; p = c + sgn * h[ax] * Rb[:, ax]
                        probe = p + 0.005 * n
                        occl = any(np.all(np.abs(Rb2.T @ (probe - c2)) < h2) for c2, Rb2, h2, r2 in boxes if r2 != role)
                        size = float(np.prod(np.delete(h, ax)) ** 0.5)
                        if not occl and size > 0.002:
                            faces.append((f"{role}{'+-'[sgn < 0]}{'xyz'[ax]}", p, n, size))
            self.mu = 0.55                                          # tool (0.6) against object (0.5)
            self.torsion_r = 0.0                                    # tool links: point contacts
        self.faces = [dict(name=f[0], p=np.asarray(f[1], float), n=np.asarray(f[2], float), size=f[3]) for f in faces]
        self.body = np.concatenate(body, 0)

    def tcp_from_contact(self, face, p_w, d_w, psi, prefer=np.array([0, 0, -1.0])):
        """TCP pose (p, R) that puts effector face `face` at world point p_w with its outward normal along d_w (the
        push direction, into the object), rotated by psi about d_w from the orientation whose approach axis is closest to
        `prefer` (down)."""
        e_n, e_p = face["n"], face["p"]
        R0 = _align(e_n, d_w)
        a = R0.apply([0, 0, 1.0]); a = a - (a @ d_w) * d_w; b = prefer - (prefer @ d_w) * d_w
        best = float(np.arctan2(d_w @ np.cross(a, b), a @ b)) if np.linalg.norm(a) > 1e-6 and np.linalg.norm(b) > 1e-6 else 0.0
        Rt = R.from_rotvec((best + psi) * d_w) * R0
        return p_w - Rt.apply(e_p), Rt

    def tcp_grasp(self, p_mid, axis_w, psi, prefer=np.array([0, 0, -1.0])):
        """Grasp TCP: y along the closing axis, approach z perpendicular to it, rotated by psi from the most downward."""
        y = axis_w / np.linalg.norm(axis_w)
        z0 = prefer - (prefer @ y) * y
        if np.linalg.norm(z0) < 1e-3:
            z0 = np.cross(y, [1.0, 0, 0])
        z0 /= np.linalg.norm(z0)
        z = R.from_rotvec(psi * y).apply(z0)
        x = np.cross(y, z)
        return p_mid, R.from_matrix(np.stack([x, y, z], 1))


def _align(a, b):
    """Rotation taking unit vector a to unit vector b."""
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b)
    v = np.cross(a, b); c = float(a @ b)
    if np.linalg.norm(v) < 1e-8:
        if c > 0:
            return R.identity()
        p = np.cross(a, [1.0, 0, 0]) if abs(a[0]) < 0.9 else np.cross(a, [0, 1.0, 0])
        return R.from_rotvec(np.pi * p / np.linalg.norm(p))
    return R.from_rotvec(v / np.linalg.norm(v) * np.arctan2(np.linalg.norm(v), c))


def grasp_pairs(atlas, obj=None, max_open=JAW_OPEN_MAX, min_w=0.0005, cos_tol=0.85, k=48):
    """Antipodal grasp pairs: from every atlas patch a ray goes into the material along -n and leaves it at q with outward
    normal m; (p, q) is a pair when m is opposite to n and the width fits the jaw. Works for thin walls (a bowl rim pinch),
    cylinders and spheres alike. Returns dicts (i, p1, n1, p2, n2, w), most antipodal first."""
    P, N = atlas["p"], atlas["n"]
    if obj is None:
        out = []
        for i in range(len(P)):
            for j in range(i + 1, len(P)):
                d = P[j] - P[i]; w = np.linalg.norm(d)
                if min_w < w < max_open and N[i] @ N[j] < -cos_tol and (-N[i]) @ (d / w) > 0.8 and N[j] @ (d / w) > 0.8:
                    out.append(dict(i=i, p1=P[i], n1=N[i], p2=P[j], n2=N[j], w=float(w)))
        return out[:k]
    m = obj.surface()
    loc, ray, tri = m.ray.intersects_location(P - 1e-4 * N, -N, multiple_hits=False)
    out = []
    for q, r, t in zip(loc, ray, tri):
        nq = m.face_normals[t]
        if nq @ N[r] > 0:                         # mesh normals may be inward: the exit normal must oppose n
            nq = -nq
        w = float(np.linalg.norm(q - P[r]))
        if min_w < w < max_open and nq @ N[r] < -cos_tol:
            out.append(dict(i=int(r), p1=np.array(P[r]), n1=np.array(N[r]), p2=np.array(q), n2=np.array(nq), w=w))
    out.sort(key=lambda x: float(x["n1"] @ x["n2"]))
    return out[:k]
