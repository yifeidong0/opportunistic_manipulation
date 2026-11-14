"""OPlayCube-v0: xArm7 + prescribed effector, a horizontal table (z = 0), one rigid manipulated object and optional box fixtures.
CPU PhysX, one env per process. The object is only ever moved by contact.

The object is any `ObjectModel` spec: a cuboid (`kind: box`, default the 57 mm six-colour cube: faces rendered in Rubik colours
following common.FACE_AXES with 3x3 stickers, visual only) or a mesh (`kind: mesh`, a YCB or Google Scanned Objects scan). Mesh collision
(`object_collision`, default from OPLAY_OBJ_COLLISION, else "decomp"): "decomp" = the scan's convex decomposition (objdecomp.py; mass at the
spec's value, centre of mass and inertia of the pieces); "hull" = one convex hull with hull inertia, as every run before 2026-11-14 used
(kept to reproduce those results). The visual is always the textured scan at the spec's scale. Fixtures: a list of static boxes.
"""
from __future__ import annotations

import os
import numpy as np
import sapien
import torch
from mani_skill.envs.sapien_env import BaseEnv
from mani_skill.sensors.camera import CameraConfig
from mani_skill.utils import sapien_utils
from mani_skill.utils.registration import register_env
from mani_skill.utils.structs.pose import Pose
from mani_skill.utils.structs.types import SceneConfig, SimConfig

from opportunistic_play.common import AXIS_VEC, FACE_AXES, FACE_RGB, wxyz_to_R
from opportunistic_play.envs.effectors import EFFECTORS, effector_agent_uid, grip_qpos
from opportunistic_play.objects import ObjectModel

BASE = np.array([-0.56, 0.0, 0.0])
START_QPOS = [-0.10053, -0.40703, -0.16404, 0.75197, -0.07073, 1.15503, -0.22276]   # top-down TCP at (-0.22, -0.10, 0.22)
SIM_FREQ, CTRL_FREQ = 500, 10
CUBE_EDGE = 0.057
CUBE_MASS = 0.100
CUBE_MU = 0.6
TABLE_MU = 0.6
DEFAULT_STEP = dict(height=0.015, half_x=0.08, half_y=0.03, center_xy=[-0.10, 0.11], mu=0.6, jitter_y=0.01)
DEFAULT_CAM = ([0.17, -0.40, 0.30], [-0.11, 0.0, 0.03])


def cube_vertices_body(edge=CUBE_EDGE):
    h = edge / 2
    return np.array([[sx * h, sy * h, sz * h] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])


def object_collision_mode() -> str:
    """Mesh-object collision used when the caller does not choose: OPLAY_OBJ_COLLISION ("decomp" | "hull"), default "decomp" (2026-11-14 on)."""
    return os.environ.get("OPLAY_OBJ_COLLISION", "decomp")


@register_env("OPlayCube-v0", max_episode_steps=10 ** 6)
class OPlayCubeEnv(BaseEnv):
    SUPPORTED_ROBOTS = ["xarm7_cr"]

    def __init__(self, *args, effector="jaw", step=False, step_spec=None, object_spec=None, fixtures=None, cube_edge=CUBE_EDGE, cube_mass=CUBE_MASS,
                 cube_mu=CUBE_MU, table_mu=TABLE_MU, render_size=(640, 480), cam=None, stiffness=2000.0, damping=200.0,
                 robot_uids=None, markers=None, ghosts=None, object_collision=None, **kw):
        self.marker_specs = [dict(m) for m in (markers or [])]                   # render-only goal markers on the table: dict(xy, radius, color); no collision, built only with rendering on
        self.ghost_specs = [dict(g) for g in (ghosts or [])]                     # render-only goal ghosts of the target object: dict(q_xyzw, p (object origin), color with alpha); no collision
        self.object_collision = object_collision or object_collision_mode()
        if self.object_collision not in ("decomp", "hull"):
            raise ValueError(f"object_collision must be 'decomp' or 'hull', got {self.object_collision!r}")
        self.object_parts = None                                                 # objdecomp metadata of the simulated pieces (mesh objects, decomp mode)
        from opportunistic_play.envs.effectors import ensure_registered
        ensure_registered(effector)
        self.effector = effector
        self.object_spec = dict(object_spec) if object_spec else dict(kind="box", size=[float(cube_edge)] * 3, mass=float(cube_mass), mu=float(cube_mu), name="cube")
        self.obj = ObjectModel.from_spec(self.object_spec)
        # fixtures: list of box specs; `step=True` is the one-fixture shortcut (the default low step)
        self.fixture_specs = [dict(f) for f in (fixtures or [])]
        if step and not self.fixture_specs:
            s_ = dict(DEFAULT_STEP, **(step_spec or {}))
            self.fixture_specs = [dict(name="step", half=[s_["half_x"], s_["half_y"], s_["height"] / 2], center=[s_["center_xy"][0], s_["center_xy"][1], s_["height"] / 2], mu=s_["mu"], jitter_y=s_.get("jitter_y", 0.01))]
        self.has_step = bool(self.fixture_specs)
        self.step_spec = dict(DEFAULT_STEP, **(step_spec or {}))
        self.cube_edge, self.cube_mass, self.cube_mu, self.table_mu = self.obj.size, self.obj.mass, self.obj.mu, float(table_mu)
        self.render_size = render_size; self.cam = cam or DEFAULT_CAM
        self.start_pose = (np.array([-0.10, 0.0, self.cube_edge / 2]), np.array([1.0, 0, 0, 0]))
        self.step_dy = 0.0
        from bdex.contact_redistribution.robot import XArm7CR
        XArm7CR.arm_stiffness, XArm7CR.arm_damping = stiffness, damping
        XArm7CR.ee_pos_step, XArm7CR.ee_rot_step = 0.03, 0.15
        uid = effector_agent_uid(effector)
        self.SUPPORTED_ROBOTS = [uid]
        self._q_start = None
        super().__init__(*args, robot_uids=uid, **kw)

    # ------------------------------------------------------------------ ManiSkill plumbing
    @property
    def _default_sim_config(self):
        return SimConfig(sim_freq=SIM_FREQ, control_freq=CTRL_FREQ,
                         scene_config=SceneConfig(solver_position_iterations=15, solver_velocity_iterations=1))

    @property
    def _default_sensor_configs(self):
        return []

    @property
    def _default_human_render_camera_configs(self):
        w, h = self.render_size
        cams = [CameraConfig("render_camera" if i == 0 else f"render_camera_{i // 2 + 1}",
                             pose=sapien_utils.look_at(eye=self.cam[i], target=self.cam[i + 1]), width=w, height=h, fov=0.85, near=0.01, far=10)
                for i in range(0, len(self.cam), 2)]
        return cams

    def _load_agent(self, options: dict):
        super()._load_agent(options, sapien.Pose(p=BASE.tolist()))

    def _load_scene(self, options: dict):
        mat = lambda mu: sapien.pysapien.physx.PhysxMaterial(mu, 0.9 * mu, 0.0)
        b = self.scene.create_actor_builder()
        b.add_box_collision(half_size=[1.0, 1.0, 0.05], material=mat(self.table_mu))
        b.add_box_visual(half_size=[1.0, 1.0, 0.05], material=sapien.render.RenderMaterial(base_color=[0.82, 0.82, 0.80, 1]))
        b.initial_pose = sapien.Pose(p=[0, 0, -0.05]); self.table = b.build_static(name="table")
        self.step_actor = None; self.fixture_actors = []
        for i, f in enumerate(self.fixture_specs):
            b = self.scene.create_actor_builder()
            b.add_box_collision(half_size=f["half"], material=mat(f.get("mu", 0.6)))
            b.add_box_visual(half_size=f["half"], material=sapien.render.RenderMaterial(base_color=f.get("color", [0.45, 0.47, 0.52, 1])))
            y_ = float(f.get("yaw", 0.0)); b.initial_pose = sapien.Pose(p=list(f["center"]), q=[float(np.cos(y_ / 2)), 0.0, 0.0, float(np.sin(y_ / 2))])
            a = b.build_kinematic(name="step" if i == 0 else f"fx_{i}")   # kinematic: fixed in the episode, re-placed (jitter) at reset
            self.fixture_actors.append(a)
        self.step_actor = self.fixture_actors[0] if self.fixture_actors else None
        if self.render_mode is not None:
            for p, half in (([0.0, 1.2, 0.95], [2.5, 0.01, 1.6]), ([-1.6, 0.0, 0.95], [0.01, 2.5, 1.6]), ([1.6, 0.0, 0.95], [0.01, 2.5, 1.6])):
                b = self.scene.create_actor_builder()
                b.add_box_visual(half_size=half, material=sapien.render.RenderMaterial(base_color=[0.95, 0.95, 0.96, 1], emission=[0.45, 0.45, 0.47, 1]))
                b.initial_pose = sapien.Pose(p=p); b.build_static(name=f"backdrop_{len(self.scene.actors)}")
        if self.render_mode is not None:
            for mk in getattr(self, "marker_specs", []):                        # goal position: a flat ring on the table surface, drawn by the renderer so objects occlude it
                r = float(mk.get("radius", 0.05)); w = float(mk.get("width", 0.005)); col = list(mk.get("color", [0.15, 0.45, 0.95, 1.0])); x, y = mk["xy"]
                qv = [0.7071068, 0.0, -0.7071068, 0.0]                         # cylinder axis (x) turned to the vertical
                b = self.scene.create_actor_builder()
                b.add_cylinder_visual(sapien.Pose(p=[0, 0, 0.0006], q=qv), radius=r, half_length=0.0005, material=sapien.render.RenderMaterial(base_color=col))
                b.add_cylinder_visual(sapien.Pose(p=[0, 0, 0.0009], q=qv), radius=r - w, half_length=0.0005, material=sapien.render.RenderMaterial(base_color=[0.82, 0.82, 0.80, 1]))
                b.add_cylinder_visual(sapien.Pose(p=[0, 0, 0.0012], q=qv), radius=0.006, half_length=0.0005, material=sapien.render.RenderMaterial(base_color=col))
                b.initial_pose = sapien.Pose(p=[float(x), float(y), 0.0]); b.build_static(name=f"goal_marker_{len(self.scene.actors)}")
        if self.render_mode is not None and getattr(self, "ghost_specs", []) and getattr(self.obj, "hull", None) is not None:
            import tempfile, os
            o = self.obj; hp = os.path.join(tempfile.gettempdir(), f"oplay_hull_{o.name}.obj")
            if not os.path.exists(hp):
                o.hull.export(hp)
            from scipy.spatial.transform import Rotation as _R
            H = o.hull; ang = np.asarray(H.face_adjacency_angles); E = np.asarray(H.face_adjacency_edges)[ang > np.radians(12.0)]   # feature edges of the hull
            Vh = np.asarray(H.vertices, float); E = E[np.argsort(-np.linalg.norm(Vh[E[:, 0]] - Vh[E[:, 1]], axis=1))][:240]
            for gs in self.ghost_specs:                                         # the object at the goal pose as a wireframe: the scan's feature edges (mesh objects) or the hull's (boxes, style="hull"); depth-tested, never hides the live object
                b = self.scene.create_actor_builder(); q = gs["q_xyzw"]; mtl = sapien.render.RenderMaterial(base_color=list(gs.get("color", [0.1, 0.85, 0.35, 1.0])), emission=list(gs.get("emission", [0.05, 0.4, 0.15, 1.0])))
                Vg, Eg = Vh, E
                if o.kind == "mesh" and gs.get("style", "scan") == "scan":    # the scan's own feature edges (cavities included), not the hull's outline
                    from opportunistic_play.objdecomp import outline_edges
                    sc = getattr(o, "scale", 1.0); Vg, Eg = outline_edges(o.asset, sc if np.ndim(sc) == 0 else list(sc))
                for i, j in Eg:
                    a_, b_ = Vg[i], Vg[j]; d = b_ - a_; L = float(np.linalg.norm(d))
                    if L < 1e-4:
                        continue
                    rot = _R.align_vectors([d / L], [[1.0, 0.0, 0.0]])[0].as_quat()
                    b.add_capsule_visual(sapien.Pose(p=((a_ + b_) / 2).tolist(), q=[float(rot[3]), float(rot[0]), float(rot[1]), float(rot[2])]), radius=float(gs.get("radius", 0.0012)), half_length=L / 2, material=mtl)
                b.initial_pose = sapien.Pose(p=[float(x) for x in gs["p"]], q=[float(q[3]), float(q[0]), float(q[1]), float(q[2])]); b.build_static(name=f"goal_ghost_{len(self.scene.actors)}")
        self._build_object(mat(self.cube_mu))

    def _build_object(self, material):
        o = self.obj
        b = self.scene.create_actor_builder()
        if o.kind == "box":
            hx, hy, hz = (o.size_xyz / 2).tolist()
            b.add_box_collision(half_size=[hx, hy, hz], material=material)
            dark = sapien.render.RenderMaterial(base_color=[0.07, 0.07, 0.08, 1])
            b.add_box_visual(half_size=[hx - 0.0004, hy - 0.0004, hz - 0.0004], material=dark)      # body: shows as grid lines
            t = 0.0007
            for fi, f in enumerate(o.faces):                        # coloured 3x3 stickers per face (display only)
                n = f["n"]; ax = int(np.argmax(np.abs(n))); others = [k for k in range(3) if k != ax]
                rm = sapien.render.RenderMaterial(base_color=[*o.rgb[fi], 1.0], roughness=0.5)
                s0, s1 = (o.size_xyz[others[0]] / 2) / 3, (o.size_xyz[others[1]] / 2) / 3
                for i in (-1, 0, 1):
                    for j in (-1, 0, 1):
                        c = n * (o.size_xyz[ax] / 2 + t / 2); c = c.copy(); c[others[0]] = 2 * s0 * i; c[others[1]] = 2 * s1 * j
                        half = np.zeros(3); half[others[0]] = 0.88 * s0; half[others[1]] = 0.88 * s1; half[ax] = t / 2
                        b.add_box_visual(sapien.Pose(p=c.tolist()), half_size=half.tolist(), material=rm)
            m = o.mass; sx, sy, sz = o.size_xyz
            I = [m / 12 * (sy ** 2 + sz ** 2), m / 12 * (sx ** 2 + sz ** 2), m / 12 * (sx ** 2 + sy ** 2)]
            b.set_mass_and_inertia(m, sapien.Pose(), I)
        else:
            from opportunistic_play.objdecomp import asset_dir, object_parts, parts_mass_properties
            s = getattr(o, "scale", 1.0); s3 = [float(s)] * 3 if np.ndim(s) == 0 else [float(x) for x in s]; m = o.mass
            if self.object_collision == "decomp":
                P = object_parts(o.asset); self.object_parts = {k: P[k] for k in ("asset", "method", "n_parts", "parts_sha", "hull_fill", "version")}
                for piece in P["pieces"]:                                       # one convex shape per piece (the multi-convex loader crashed on two figures)
                    b.add_convex_collision_from_file(piece, scale=s3, material=material)
                mp = parts_mass_properties(P["path"], s3, m); lam, Q = np.linalg.eigh(mp["inertia"])
                if np.linalg.det(Q) < 0:
                    Q[:, 0] = -Q[:, 0]
                from scipy.spatial.transform import Rotation as _R
                qx = _R.from_matrix(Q).as_quat()
                b.set_mass_and_inertia(m, sapien.Pose(p=mp["com"].tolist(), q=[float(qx[3]), float(qx[0]), float(qx[1]), float(qx[2])]), np.maximum(lam, 1e-9).tolist())
            else:                                                               # legacy: one convex hull (all runs before 2026-11-14)
                import tempfile
                hull_path = os.path.join(tempfile.gettempdir(), f"oplay_hull_{o.name}.obj")
                if not os.path.exists(hull_path):
                    o.hull.export(hull_path)
                b.add_convex_collision_from_file(hull_path, material=material)
                b.set_mass_and_inertia(m, sapien.Pose(p=o.hull.center_mass.tolist()), (m * np.diag(o.hull.moment_inertia) / (o.hull.volume * o.hull.density)).tolist())
            vis = asset_dir(o.asset) / "textured.obj"
            if not vis.exists():
                raise FileNotFoundError(f"no textured visual for object {o.asset}: {vis}")
            b.add_visual_from_file(str(vis), scale=s3)
        b.initial_pose = sapien.Pose(p=[-0.1, 0, 0.1])
        self.cube = b.build(name="cube")
        for body in self.cube._bodies:
            body.max_depenetration_velocity = 0.5

    def _start_qpos(self):
        if self._q_start is None:
            prot = 0.0
            from opportunistic_play.envs.effectors import EffectorGeometry
            if self.effector != "jaw":
                prot = EffectorGeometry(self.effector).protrusion
            if prot < 0.03:
                self._q_start = list(START_QPOS)
            else:
                art = self.agent.robot._objs[0]; pin = art.create_pinocchio_model()
                tcp_idx = [l for l in art.links].index(self.agent.tcp._objs[0])
                q0 = np.array(START_QPOS + [0.85] * 6, np.float64)
                pin.compute_forward_kinematics(q0); P = pin.get_link_pose(tcp_idx)
                mask = np.array([1] * 7 + [0] * (len(q0) - 7), dtype=np.int32)
                sol, ok, _ = pin.compute_inverse_kinematics(tcp_idx, sapien.Pose(p=P.p + np.array([0, 0, prot]), q=P.q), initial_qpos=q0,
                                                            active_qmask=mask, max_iterations=500)
                self._q_start = [float(x) for x in np.asarray(sol)[:7]] if ok else list(START_QPOS)
        return self._q_start

    def set_start(self, p, q, step_dy: float = 0.0, step_dx: float = 0.0):
        """Cube start pose (p xyz, q wxyz); the cube is rested on the table from this orientation. step_dy / step_dx: fixture pose jitter."""
        self.start_pose = (np.asarray(p, float), np.asarray(q, float)); self.step_dy = float(step_dy); self.step_dx = float(step_dx)

    def _initialize_episode(self, env_idx, options):
        with torch.device(self.device):
            p, q = self.start_pose
            z = -(wxyz_to_R(q).apply(np.asarray(self.obj.hull.vertices))[:, 2]).min() + 0.0005
            self.cube.set_pose(Pose.create_from_pq(torch.tensor([[p[0], p[1], z]], dtype=torch.float32), torch.tensor([q / np.linalg.norm(q)], dtype=torch.float32)))
            self.cube.set_linear_velocity(torch.zeros(1, 3)); self.cube.set_angular_velocity(torch.zeros(1, 3))
            for f, a in zip(self.fixture_specs, self.fixture_actors):
                c = list(f["center"]); c[1] += self.step_dy if (f.get("jitter_y", 0) or self.step_dy) else 0.0; c[0] += getattr(self, "step_dx", 0.0)
                y_ = float(f.get("yaw", 0.0)); a.set_pose(Pose.create_from_pq(torch.tensor([c], dtype=torch.float32), torch.tensor([[float(np.cos(y_ / 2)), 0.0, 0.0, float(np.sin(y_ / 2))]], dtype=torch.float32)))
            jaw = grip_qpos(EFFECTORS[self.effector]["grip_width"]) if self.effector != "jaw" else 0.85
            qpos = torch.tensor([self._start_qpos() + [jaw] * 6], dtype=torch.float32)
            self.agent.reset(qpos); self.agent.robot.set_qvel(torch.zeros_like(qpos))

    def evaluate(self):
        return {}

    def _get_obs_extra(self, info):
        return {}

    def compute_dense_reward(self, obs, action, info):
        return torch.zeros(1)

    def compute_normalized_dense_reward(self, obs, action, info):
        return torch.zeros(1)

    # ------------------------------------------------------------------ geometry queries
    def fixture_geometry(self):
        """List of fixture boxes (center xyz, half extents) in the world at their current (jittered) pose."""
        out = []
        for f in self.fixture_specs:
            c = np.array(f["center"], float); c[1] += self.step_dy if (f.get("jitter_y", 0) or getattr(self, "step_dy", 0.0)) else 0.0; c[0] += getattr(self, "step_dx", 0.0)
            out.append(dict(center=c, half=np.array(f["half"], float), yaw=float(f.get("yaw", 0.0))))
        return out

    def step_geometry(self):
        """First fixture (center xyz, half extents) or None (the world-model feature slot and the play heuristics use the nearest/first)."""
        fx = self.fixture_geometry(); return fx[0] if fx else None

    # ------------------------------------------------------------------ measurement (CPU, single env)
    def measure(self) -> dict:
        """Cube state, TCP state, jaw opening and the list of cube contacts at this control step.
        Contact: pair in {robot, table, step}, world point, unit normal INTO the cube, normal impulse (N s) per point and
        the other body's velocity at the point (robot links from their rigid-body velocities; table/step 0)."""
        c = self.cube
        p = c.pose.p[0].cpu().numpy().astype(float); q = c.pose.q[0].cpu().numpy().astype(float)
        v = c.linear_velocity[0].cpu().numpy().astype(float); w = c.angular_velocity[0].cpu().numpy().astype(float)
        cube_names = {b.entity.name for b in c._bodies}
        contacts = []
        for ct in self.scene.px.get_contacts():
            names = [b.entity.name for b in ct.bodies]
            if names[0] in cube_names:
                oi, sgn = 1, 1.0
            elif names[1] in cube_names:
                oi, sgn = 0, -1.0
            else:
                continue
            other = names[oi]; other = other.split("_", 1)[1] if other.startswith("scene-") else other
            pair = "table" if other == "table" else ("step" if other == "step" or other.startswith("fx_") else "robot")
            ob = ct.bodies[oi]
            try:
                ov = np.asarray(ob.linear_velocity, float); ow = np.asarray(ob.angular_velocity, float); op = np.asarray(ob.pose.p, float)
            except Exception:
                ov = np.zeros(3); ow = np.zeros(3); op = np.zeros(3)
            for cp in ct.points:
                imp = sgn * np.asarray(cp.impulse, float); J = float(np.linalg.norm(imp))
                if J < 1e-7:
                    continue
                x = np.asarray(cp.position, float)
                n = sgn * np.asarray(cp.normal, float)
                if n @ imp < 0:
                    n = -n
                v_other = ov + np.cross(ow, x - op) if pair == "robot" else np.zeros(3)
                contacts.append(dict(pair=pair, link=other, x=x, n=n / max(np.linalg.norm(n), 1e-9), J=J, sep=float(cp.separation), v_other=v_other))
        tcp = self.agent.tcp.pose
        out = dict(p=p, q=q, v=v, w=w, tcp_p=tcp.p[0].cpu().numpy().astype(float), tcp_q=tcp.q[0].cpu().numpy().astype(float),
                   gap=float(self.agent.finger_gap_m()), qpos=self.agent.robot.get_qpos()[0].cpu().numpy().astype(float), contacts=contacts)
        try:
            lv = self.agent.tcp.linear_velocity[0].cpu().numpy().astype(float); av = self.agent.tcp.angular_velocity[0].cpu().numpy().astype(float)
        except Exception:
            lv, av = np.zeros(3), np.zeros(3)
        out["tcp_v"], out["tcp_w"] = lv, av
        return out


def make_env(effector="jaw", step=False, render=False, render_size=(640, 480), cam=None, step_spec=None, object_spec=None, fixtures=None, **kw):
    """Single CPU env, `pd_ee_delta_pose` control. render=True enables the rgb_array camera (needs Vulkan)."""
    import gymnasium as gym
    env = gym.make("OPlayCube-v0", effector=effector, step=step, step_spec=step_spec, object_spec=object_spec, fixtures=fixtures, num_envs=1, obs_mode="state",
                   control_mode="pd_ee_delta_pose", sim_backend="physx_cpu", render_mode="rgb_array" if render else None,
                   render_backend="sapien_cpu" if render else "none", render_size=render_size, cam=cam, **kw)
    robust_ik(env)
    return env


def robust_ik(env):
    """Phase 2.8 audit: the stock solver reports failure on a full 30 mm step at some tilted tool poses and the controller then holds still, although a 12 mm step from the same state solves.
    The arm froze with no contact and no force, and every intention ended as stalled. A failed step is retried at a fraction of its length, so a command never silently vanishes."""
    import torch
    from mani_skill.utils.structs.pose import Pose
    k = env.unwrapped.agent.controller.controllers["arm"].kinematics; base = k.compute_ik; stats = dict(calls=0, retries=0, failed=0); env.unwrapped.ik_stats = stats

    def compute_ik(pose, q0, is_delta_pose=False, current_pose=None, **kw2):
        stats["calls"] += 1; r = base(pose, q0, is_delta_pose=is_delta_pose, current_pose=current_pose, **kw2)
        if r is not None or current_pose is None or not isinstance(pose, Pose):
            return r
        q_a, q_b = current_pose.q, pose.q; q_b = q_b * torch.sign((q_a * q_b).sum(-1, keepdim=True) + 1e-9)
        for f in (0.5, 0.25, 0.12):
            q = (1 - f) * q_a + f * q_b; P = Pose.create_from_pq((1 - f) * current_pose.p + f * pose.p, q / q.norm(dim=-1, keepdim=True)); r = base(P, q0, is_delta_pose=is_delta_pose, current_pose=current_pose, **kw2)
            if r is not None:
                stats["retries"] += 1; return r
        stats["failed"] += 1; return None
    k.compute_ik = compute_ik
