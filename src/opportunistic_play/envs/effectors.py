"""Prescribed effectors: E0 bare jaw, E1 YCB 004_sugar_box held in the jaw, E2 YCB 013_apple held in the jaw.

Held objects are rigid fixed URDF links on the gripper's `tcp` link (the simulator's fixed joint): the gripper cannot put them
down. Collision = convex hull of the YCB collision mesh (declared limitation). TCP frame: z = approach (out of the fingers,
points down for a top-down gripper), y = finger closing axis. Pad tips are at TCP z ~ 0; the closed pads span z in [-0.064, 0.0025].

Every effector exposes a geometry descriptor used by the world model and the candidate generator: N surface points with
outward normals in the TCP frame (`surface`), a few named working faces (point, outward normal), dense body points for the
collision screen, the bounding box, the protrusion beyond the pad tips, the declared TCP->tool transform and the mass.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import REPO, file_sha

ROBOT_DIR = REPO / "assets" / "robots" / "xarm7_xarm_gripper"
YCB_MODELS = Path.home() / ".maniskill/data/assets/mani_skill2_ycb/models"
GRIPPER_GEOM = REPO / "configs" / "gct" / "gripper_points.json"

# closed fingers in the TCP frame (measured on this gripper, configs/contact_redistribution/finger_geometry.json)
FINGER_LO = np.array([-0.016, -0.0327, -0.0644]); FINGER_HI = np.array([0.016, 0.0327, 0.0025])
GRIPPER_MAX_WIDTH = 0.085          # m, drive_joint 0 (open) ... 0.85 rad (closed)

# p_tcp = R_tcp_tool @ p_asset + t_tcp_tool. Sugar box: thin axis (asset x, 49 mm) along the closing axis (TCP y), long axis
# (asset z, 178 mm) along the approach axis, 30 mm of the box between the pads. Apple: centre 25 mm beyond the pad tips.
EFFECTORS = {
    "jaw": dict(label="bare parallel jaw (xArm gripper)", asset=None, mass=0.0, grip_width=None),
    "box": dict(label="YCB 004_sugar_box held in the jaw", asset="004_sugar_box", mass=0.514,
                R_tcp_tool=R.from_euler("z", np.pi / 2).as_matrix().tolist(), t_tcp_tool=[0.0, 0.0, 0.059], grip_width=0.049),
    "apple": dict(label="YCB 013_apple held in the jaw", asset="013_apple", mass=0.068,
                  R_tcp_tool=np.eye(3).tolist(), t_tcp_tool=[0.0, 0.0, 0.025], grip_width=0.076),
}
EFFECTOR_IDS = ("jaw", "box", "apple")


def _safe(eid: str) -> str:
    return eid.replace(":", "_").replace("@", "__")


def base_effector(eid: str) -> str:
    """`ycbg:<asset>@<variant>` -> `ycb:<asset>`; other ids unchanged."""
    return "ycb:" + eid[len("ycbg:"):].split("@")[0] if eid.startswith("ycbg:") else eid


def effector_index(eid: str) -> int:
    """Index of an effector in the model's descriptor table (Phase 1 ids 0-2; library effectors appended in sorted order)."""
    if eid in EFFECTOR_IDS:
        return EFFECTOR_IDS.index(eid)
    eid = base_effector(eid)                                                   # grasp variants share the base tool's slot
    ensure_registered(eid)
    lib = sorted(k for k in EFFECTORS if k.startswith("ycb:"))
    return len(EFFECTOR_IDS) + lib.index(eid)


def all_effector_ids() -> list:
    ensure_registered("ycb:004_sugar_box")
    return list(EFFECTOR_IDS) + sorted(k for k in EFFECTORS if k.startswith("ycb:"))


def grip_qpos(width_m: float | None) -> float:
    """drive_joint value (rad) that displays a jaw opening of `width_m` (linear proxy of the parallelogram)."""
    if width_m is None:
        return 0.85
    return float(np.clip(0.85 * (1.0 - width_m / GRIPPER_MAX_WIDTH), 0.0, 0.85))


def ensure_registered(eid: str):
    """Library effectors `ycb:<id>` are added to EFFECTORS on first use (Phase 2)."""
    if eid not in EFFECTORS and eid.startswith("ycb:"):
        from opportunistic_play.envs.effector_library import register_ycb_effectors
        register_ycb_effectors()
    if eid not in EFFECTORS and eid.startswith("ycb:"):
        # Phase 3.2: a physically held tool that the welded-jaw library marked unusable (e.g. protrusion > 220 mm): register it for the physical-tool
        # mode only, mass by the library rule (density x hull volume, an estimate); the welded mount fields are placeholders, never used physically
        lib = json.loads((REPO / "configs/oplay/effector_library.json").read_text()).get(eid[4:])
        if lib is not None:
            EFFECTORS[eid] = dict(label=f"YCB {eid[4:]} (physical-tool mode only)", asset=eid[4:], mass=float(lib["mass"]), R_tcp_tool=np.eye(3).tolist(), t_tcp_tool=[0.0, 0.0, 0.0], grip_width=float(min(lib["extents"])), physical_only=True)
    if eid not in EFFECTORS and eid.startswith("ycbg:"):
        from opportunistic_play.envs.effector_library import register_grasp_variant
        register_grasp_variant(eid)
    if eid not in EFFECTORS:
        raise KeyError(f"unknown effector {eid}")


def _tool_dir(eid: str) -> Path:
    return ROBOT_DIR / f"oplay_{_safe(eid)}"


def tool_meshes(eid: str):
    """(collision hull, visual mesh) of a held effector in the TCP frame (trimesh), building the asset files once."""
    import trimesh
    spec = EFFECTORS[eid]; src = YCB_MODELS / spec["asset"]
    d = _tool_dir(eid); d.mkdir(exist_ok=True)
    T = np.eye(4); T[:3, :3] = np.asarray(spec["R_tcp_tool"]); T[:3, 3] = np.asarray(spec["t_tcp_tool"])
    col = trimesh.load(src / "collision.ply", force="mesh").convex_hull; col.apply_transform(T)
    if not (d / "collision.obj").exists():
        col.export(d / "collision.obj")
    vis = trimesh.load(src / "textured.obj", force="mesh")
    if not (d / "visual.obj").exists():
        v2 = vis.copy(); v2.apply_transform(T)
        v2.export(d / "visual.obj")            # texture: trimesh writes an .mtl + png next to it when the material survives
        for f in ("texture_map.png", "material_0.png"):
            if (src / f).exists() and not (d / f).exists():
                shutil.copy(src / f, d / f)
    vis.apply_transform(T)
    meta = dict(asset=spec["asset"], asset_collision_sha=file_sha(src / "collision.ply"), mass=spec["mass"],
                R_tcp_tool=spec["R_tcp_tool"], t_tcp_tool=spec["t_tcp_tool"], hull_volume_cm3=float(col.volume * 1e6),
                bbox_tcp=col.bounds.tolist(), protrusion_m=float(col.bounds[1, 2]), grip_width=spec["grip_width"])
    (d / "meta.json").write_text(json.dumps(meta, indent=1))
    return col, vis, meta


def effector_agent_uid(eid: str) -> str:
    """Register (once per process) the robot agent carrying effector `eid` and return its uid."""
    from mani_skill.agents.registration import REGISTERED_AGENTS, register_agent
    from bdex.contact_redistribution.robot import XArm7CR
    ensure_registered(eid)
    if eid == "jaw":
        return "xarm7_cr"
    uid = f"xarm7_oplay_{_safe(eid)}"
    if uid in REGISTERED_AGENTS:
        return uid
    col, _, meta = tool_meshes(eid)
    m = float(meta["mass"]); e = np.ptp(col.vertices, 0); com = col.center_mass
    I = [m / 12 * (e[1] ** 2 + e[2] ** 2), m / 12 * (e[0] ** 2 + e[2] ** 2), m / 12 * (e[0] ** 2 + e[1] ** 2)]
    sub = f"oplay_{_safe(eid)}"
    link = (f'<link name="tool"><inertial><origin xyz="{com[0]:.4f} {com[1]:.4f} {com[2]:.4f}"/><mass value="{m:.4f}"/>'
            f'<inertia ixx="{I[0]:.2e}" ixy="0" ixz="0" iyy="{I[1]:.2e}" iyz="0" izz="{I[2]:.2e}"/></inertial>'
            f'<collision><origin xyz="0 0 0" rpy="0 0 0"/><geometry><mesh filename="{sub}/collision.obj"/></geometry></collision>'
            f'<visual><origin xyz="0 0 0" rpy="0 0 0"/><geometry><mesh filename="{sub}/visual.obj"/></geometry></visual></link>'
            '<joint name="tool_fix" type="fixed"><parent link="tcp"/><child link="tool"/><origin xyz="0 0 0" rpy="0 0 0"/></joint>')
    base = (ROBOT_DIR / "xarm7_xarm_gripper.urdf").read_text()
    path = ROBOT_DIR / f"xarm7_oplay_{_safe(eid)}.urdf"
    tmp = path.with_suffix(".urdf.tmp"); tmp.write_text(base.replace("</robot>", link + "</robot>")); tmp.replace(path)
    srdf = ROBOT_DIR / "xarm7_xarm_gripper.srdf"
    if srdf.exists():
        shutil.copy(srdf, ROBOT_DIR / f"xarm7_oplay_{_safe(eid)}.srdf")
    cfg = dict(XArm7CR.urdf_config)
    cfg = dict(_materials=dict(cfg["_materials"], tool=dict(static_friction=0.6, dynamic_friction=0.6, restitution=0.0)),
               link=dict(cfg["link"], tool=dict(material="tool")))
    cls = type(f"XArm7OPlay_{_safe(eid).replace('-', '_')}", (XArm7CR,), dict(uid=uid, urdf_path=str(path), urdf_config=cfg, disable_self_collisions=True))
    register_agent()(cls)
    return uid


def _box_surface(lo, hi, n_per_face=16, rng=None):
    rng = rng or np.random.default_rng(0)
    P, N = [], []
    for ax in range(3):
        for sgn in (-1, 1):
            u = rng.uniform(lo, hi, (n_per_face, 3)); u[:, ax] = hi[ax] if sgn > 0 else lo[ax]
            n = np.zeros((n_per_face, 3)); n[:, ax] = sgn
            P.append(u); N.append(n)
    return np.concatenate(P), np.concatenate(N)


class EffectorGeometry:
    """Geometry descriptor of one effector in the TCP frame."""

    def __init__(self, eid: str, n_surface: int = 96, seed: int = 0):
        ensure_registered(eid)
        self.eid = eid; self.spec = EFFECTORS[eid]
        rng = np.random.default_rng(seed)
        g = json.loads(GRIPPER_GEOM.read_text()) if GRIPPER_GEOM.exists() else {}
        body = [self._grid(FINGER_LO, FINGER_HI)]
        for lo, hi in g.get("gripper_aabbs", []):
            body.append(self._grid(np.asarray(lo), np.asarray(hi), spacing=0.02))
        self.fixed_aperture = None
        if eid == "jaw":
            P, N = _box_surface(FINGER_LO, FINGER_HI, n_surface // 6, rng)
            hi, lo = FINGER_HI, FINGER_LO; zf = hi[2] - 0.012
            self.faces = [("tip", [0, 0, hi[2]], [0, 0, 1.0]), ("side+y", [0, hi[1], zf], [0, 1.0, 0]), ("side-y", [0, lo[1], zf], [0, -1.0, 0]),
                          ("side+x", [hi[0], 0, zf], [1.0, 0, 0]), ("side-x", [lo[0], 0, zf], [-1.0, 0, 0])]
            self.bbox = np.stack([FINGER_LO, FINGER_HI]); self.mass = 0.0; self.protrusion = float(FINGER_HI[2]); self.meta = {}
        else:
            import trimesh
            col, _, meta = tool_meshes(eid); self.meta = meta
            pts, fi = trimesh.sample.sample_surface(col, n_surface, seed=seed)
            P, N = np.asarray(pts), col.face_normals[fi]
            body.append(np.asarray(trimesh.sample.sample_surface(col, 600, seed=seed + 1)[0]))
            self.bbox = col.bounds.copy(); self.mass = float(meta["mass"]); self.protrusion = float(col.bounds[1, 2])
            self.fixed_aperture = grip_qpos(self.spec["grip_width"])
            if eid == "box":
                c = col.bounds.mean(0); h = 0.5 * np.ptp(col.bounds, 0)
                self.faces = [("end", [c[0], c[1], col.bounds[1, 2]], [0, 0, 1.0])]
                for ax, nm in ((0, "x"), (1, "y")):
                    for sgn in (1, -1):
                        p = c.copy(); p[ax] = c[ax] + sgn * h[ax]; p[2] = c[2] + 0.4 * h[2]      # lower half of the long faces
                        n = np.zeros(3); n[ax] = sgn
                        self.faces.append((f"side{'+-'[sgn < 0]}{nm}", p.tolist(), n.tolist()))
            else:   # apple: far hemisphere directions
                c = col.bounds.mean(0); r = 0.5 * np.ptp(col.bounds, 0).mean()
                self.faces = [("tip", (c + r * np.array([0, 0, 1.0])).tolist(), [0, 0, 1.0])]
                for d in ([1, 0, 0.6], [-1, 0, 0.6], [0, 1, 0.6], [0, -1, 0.6]):
                    n = np.asarray(d, float); n /= np.linalg.norm(n)
                    self.faces.append((f"side{d[0]:+.0f}{d[1]:+.0f}", (c + r * n).tolist(), n.tolist()))
        self.surface_p = np.asarray(P, float); self.surface_n = np.asarray(N, float)
        self.body = np.concatenate(body, 0)
        self.faces = [dict(name=f[0], p=np.asarray(f[1], float), n=np.asarray(f[2], float)) for f in self.faces]

    @staticmethod
    def _grid(lo, hi, n=4, spacing=0.01):
        g = [np.linspace(lo[k], hi[k], max(n, int(np.ceil((hi[k] - lo[k]) / spacing)) + 1)) for k in range(3)]
        P = np.stack(np.meshgrid(*g, indexing="ij"), -1).reshape(-1, 3)
        on = (np.isclose(P, lo) | np.isclose(P, hi)).any(1)
        return P[on]

    def descriptor(self) -> np.ndarray:
        """(N, 6) surface points + normals in the TCP frame: the world model's geometry input."""
        return np.concatenate([self.surface_p, self.surface_n], 1).astype(np.float32)

    def curvature(self, k: int = 8) -> np.ndarray:
        """(N,) local curvature proxy per surface sample: 1 - mean cosine between a point's normal and its k nearest neighbours' normals
        (0 on flat faces, large on edges / small-radius surfaces). Used by the contact-centric conditioning."""
        P, N = self.surface_p, self.surface_n
        d = np.linalg.norm(P[:, None] - P[None], axis=-1); idx = np.argsort(d, 1)[:, 1:k + 1]
        cos = np.einsum("ij,ikj->ik", N, N[idx]); return np.clip(1.0 - cos.mean(1), 0, 2).astype(np.float32)

    def tcp_from_face(self, face: dict, p_w: np.ndarray, d_w: np.ndarray, psi: float = 0.0, prefer=np.array([0, 0, -1.0])):
        """TCP pose (p, R) placing effector face `face` at world point p_w with its outward normal along d_w (into the cube),
        rotated by psi about d_w from the orientation whose approach axis is closest to `prefer` (down)."""
        e_n, e_p = face["n"], face["p"]
        R0 = _align(e_n, d_w)
        a = R0.apply([0, 0, 1.0]); a = a - (a @ d_w) * d_w; b = prefer - (prefer @ d_w) * d_w
        best = float(np.arctan2(d_w @ np.cross(a, b), a @ b)) if np.linalg.norm(a) > 1e-6 and np.linalg.norm(b) > 1e-6 else 0.0
        Rt = R.from_rotvec((best + psi) * d_w) * R0
        return p_w - Rt.apply(e_p), Rt

    def summary(self) -> dict:
        return dict(effector=self.eid, label=self.spec["label"], mass_kg=self.mass, bbox_tcp=self.bbox.tolist(),
                    protrusion_m=self.protrusion, n_surface=len(self.surface_p), faces=[f["name"] for f in self.faces],
                    fixed_aperture_qpos=self.fixed_aperture, **{k: v for k, v in self.meta.items() if k not in ("bbox_tcp", "protrusion_m")})


def _align(a, b) -> R:
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b)
    v = np.cross(a, b); c = float(a @ b)
    if np.linalg.norm(v) < 1e-8:
        if c > 0:
            return R.identity()
        p = np.cross(a, [1.0, 0, 0]) if abs(a[0]) < 0.9 else np.cross(a, [0, 1.0, 0])
        return R.from_rotvec(np.pi * p / np.linalg.norm(p))
    return R.from_rotvec(v / np.linalg.norm(v) * np.arctan2(np.linalg.norm(v), c))
