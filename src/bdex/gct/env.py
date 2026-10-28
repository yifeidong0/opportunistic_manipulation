"""GCT-v0: geometry-general contact-transfer scene. xArm7 + gripper (closed-jaw pushes, open-jaw grasps, or a tool mounted
on the TCP), any object from bdex.gct.objects (convex parts), any fixture boxes (walls, corners, stops), table z = 0.
CPU PhysX, one env per process (the planner runs a pool of these). The object is only moved by contact.

Per control step `measure()` returns the object state and the contact wrenches on the object about its COM (world):
support (table), robot (links + mounted tool) and fixtures, plus the contact points used for the overlays. Additive detail
for the crt contact roles: per-category contact normals n_*, the robot wrench per side (W_robot_l / _r / _o), the fixture
wrench per fixture (W_fxs, spec order) and split into the student's own fixtures (W_sfix: specs with "student": True) and the
task's (W_tfix); W_fixture stays the total.
"""

from __future__ import annotations

import numpy as np
import sapien
import torch

from mani_skill.envs.sapien_env import BaseEnv
from mani_skill.sensors.camera import CameraConfig
from mani_skill.utils import sapien_utils
from mani_skill.utils.registration import register_env
from mani_skill.utils.structs.pose import Pose
from mani_skill.utils.structs.types import SceneConfig, SimConfig

from bdex.contact_redistribution.robot import XArm7CR  # noqa: F401  (registers xarm7_cr)
from bdex.gct.effectors import tool_agent_uid
from bdex.gct.objects import load_object

BASE = np.array([-0.56, 0.0, 0.0])
START_QPOS = [-0.10053, -0.40703, -0.16404, 0.75197, -0.07073, 1.15503, -0.22276]   # top-down TCP at (-0.22, -0.10, 0.22)
START_LIFT_LARGE = 0.22      # large mesh tools (effectors.YCB_TOOLS) start this much higher (same orientation, IK) to clear the scene
SIM_FREQ, CTRL_FREQ = 500, 20


@register_env("GCT-v0", max_episode_steps=10 ** 6)
class GCTEnv(BaseEnv):
    SUPPORTED_ROBOTS = ["xarm7_cr"]

    def __init__(self, *args, obj="cube2", fixtures=(), effector="jaw", mu=None, stiffness=2000.0, damping=200.0,
                 render_size=(640, 480), cam=None, cam_sizes=None, backdrop_all_sides=False, robot_uids=None, mass_scale=1.0, **kw):
        self.obj = load_object(obj)
        self.mass_scale = float(mass_scale)         # simulated object mass and inertia x this (perturbation tests; the planner keeps obj.mass)
        self.fixture_specs = [dict(f) for f in fixtures]
        self.effector = effector
        self.mu = self.obj.mu if mu is None else float(mu)
        self.render_size = render_size
        self.cam = cam or ([0.25, -0.55, 0.45], [-0.08, 0.02, 0.05])
        self.cam_sizes = cam_sizes                  # opt-in: (w, h) per camera pair of `cam` (default: render_size for every camera)
        self.backdrop_all_sides = backdrop_all_sides    # opt-in: render-only backdrop also on the -y side (views from +y)
        self.start_pose = (np.array([-0.10, 0.0, 0.05]), np.array([1.0, 0, 0, 0]))
        XArm7CR.arm_stiffness, XArm7CR.arm_damping = stiffness, damping
        XArm7CR.ee_pos_step, XArm7CR.ee_rot_step = 0.02, 0.08
        uid = tool_agent_uid(effector.split(":", 1)[1]) if effector.startswith("tool:") else "xarm7_cr"
        self.SUPPORTED_ROBOTS = [uid]
        super().__init__(*args, robot_uids=uid, **kw)

    @property
    def _default_sim_config(self):
        return SimConfig(sim_freq=SIM_FREQ, control_freq=CTRL_FREQ, scene_config=SceneConfig(solver_position_iterations=15,
                                                                                            solver_velocity_iterations=1))

    @property
    def _default_sensor_configs(self):
        return []

    @property
    def _default_human_render_camera_configs(self):
        # cam = (eye, target[, eye2, target2, ...]): one render camera per pair, tiled horizontally by env.render()
        size = lambda i: tuple(self.cam_sizes[i // 2]) if self.cam_sizes is not None else tuple(self.render_size)
        cams = [CameraConfig("render_camera" if i == 0 else f"render_camera_{i // 2 + 1}", pose=sapien_utils.look_at(eye=self.cam[i], target=self.cam[i + 1]),
                             width=size(i)[0], height=size(i)[1], fov=0.9, near=0.01, far=10) for i in range(0, len(self.cam), 2)]
        return cams

    def _load_agent(self, options: dict):
        super()._load_agent(options, sapien.Pose(p=BASE.tolist()))

    def _load_scene(self, options: dict):
        mat = lambda mu: sapien.pysapien.physx.PhysxMaterial(mu, 0.9 * mu, 0.0)
        b = self.scene.create_actor_builder()
        b.add_box_collision(half_size=[1.0, 1.0, 0.05], material=mat(0.5))
        b.add_box_visual(half_size=[1.0, 1.0, 0.05], material=sapien.render.RenderMaterial(base_color=[0.86, 0.86, 0.84, 1]))
        b.initial_pose = sapien.Pose(p=[0, 0, -0.05]); self.ground = b.build_static(name="ground")
        self.fixtures = []
        for f in self.fixture_specs:
            b = self.scene.create_actor_builder()
            b.add_box_collision(half_size=f["half"], material=mat(f.get("mu", 0.5)))
            b.add_box_visual(half_size=f["half"], material=sapien.render.RenderMaterial(base_color=f.get("color", [0.55, 0.58, 0.62, 1])))
            q = [np.cos(f.get("yaw", 0) / 2), 0, 0, np.sin(f.get("yaw", 0) / 2)]
            b.initial_pose = sapien.Pose(p=f["center"], q=q); self.fixtures.append(b.build_static(name="fx_" + f["name"]))
        if self.render_mode is not None:
            b = self.scene.create_actor_builder()
            b.add_box_visual(half_size=[2.5, 0.01, 1.6], material=sapien.render.RenderMaterial(base_color=[0.93, 0.93, 0.95, 1], emission=[0.5, 0.5, 0.52, 1]))
            b.initial_pose = sapien.Pose(p=[0.0, 1.2, 0.95]); b.build_static(name="backdrop")
            for x_, nm in ((-1.6, "backdrop_x0"), (1.6, "backdrop_x1")):        # render only: no black sky behind side views
                b = self.scene.create_actor_builder()
                b.add_box_visual(half_size=[0.01, 2.5, 1.6], material=sapien.render.RenderMaterial(base_color=[0.93, 0.93, 0.95, 1], emission=[0.5, 0.5, 0.52, 1]))
                b.initial_pose = sapien.Pose(p=[x_, 0.0, 0.95]); b.build_static(name=nm)
            if self.backdrop_all_sides:                                         # render only: views from the +y side
                b = self.scene.create_actor_builder()
                b.add_box_visual(half_size=[2.5, 0.01, 1.6], material=sapien.render.RenderMaterial(base_color=[0.93, 0.93, 0.95, 1], emission=[0.5, 0.5, 0.52, 1]))
                b.initial_pose = sapien.Pose(p=[0.0, -1.2, 0.95]); b.build_static(name="backdrop_y0")
        o = self.obj
        b = self.scene.create_actor_builder()
        m = mat(self.mu); col = sapien.render.RenderMaterial(base_color=o.color)
        dark = sapien.render.RenderMaterial(base_color=[0.12, 0.12, 0.14, 1])
        if o.radius is not None:
            b.add_sphere_collision(radius=o.radius, material=m); b.add_sphere_visual(radius=o.radius, material=col)
            for k, d in enumerate([[1, 0, 0], [0, 1, 0], [0, 0, 1], [-1, 0, 0]]):        # surface markers so that spin is visible
                b.add_sphere_visual(sapien.Pose(p=(np.asarray(d) * o.radius * 0.93).tolist()), radius=0.007 if k else 0.011, material=dark)
            b.add_box_visual(sapien.Pose(p=[0, 0, 0]), half_size=[o.radius * 0.99, 0.0025, 0.0025], material=dark)
        else:
            for V, F in o.parts:
                b.add_convex_collision_from_file(self._part_file(V, F), material=m)
            b.add_visual_from_file(o.visual, material=col)
            ext = o.extents; top = float(max(V[:, 2].max() for V, _ in o.parts))
            if np.dot(o.color[:3], [0.3, 0.6, 0.1]) < 0.35:             # dark object (puck): light markers, plus a side stripe so a turn is visible
                dark = sapien.render.RenderMaterial(base_color=[0.95, 0.85, 0.30, 1]); bot = float(min(V[:, 2].min() for V, _ in o.parts))
                b.add_box_visual(sapien.Pose(p=[0.5 * ext[0] + 0.0008, 0, 0.5 * (top + bot)]), half_size=[0.001, 0.005, 0.45 * (top - bot)], material=dark)
            b.add_box_visual(sapien.Pose(p=[0.3 * ext[0], 0, top + 0.0015]), half_size=[0.008, 0.008, 0.0015], material=dark)
        w, v = np.linalg.eigh(o.inertia)
        qa = __import__("scipy.spatial.transform", fromlist=["Rotation"]).Rotation.from_matrix(v * np.sign(np.linalg.det(v))).as_quat()
        b.set_mass_and_inertia(o.mass * self.mass_scale, sapien.Pose(p=o.com.tolist(), q=[qa[3], qa[0], qa[1], qa[2]]), (np.maximum(w, 1e-7) * self.mass_scale).tolist())
        b.initial_pose = sapien.Pose(p=[-0.1, 0, 0.1])
        self.object = b.build(name="object")
        for body in self.object._bodies:
            body.max_depenetration_velocity = 0.5
            if o.radius is not None and o.radius > 0.1:       # large balls (crt ball_stairs): rolling resistance, as in the teacher scene
                body.linear_damping = 0.4; body.angular_damping = 2.0

    def _part_file(self, V, F):
        import hashlib, tempfile, trimesh, os
        h = hashlib.md5(V.tobytes()).hexdigest()[:12]
        p = os.path.join(tempfile.gettempdir(), f"gct_part_{h}.obj")
        if not os.path.exists(p):
            trimesh.Trimesh(V, F).export(p)
        return p

    def _start_qpos(self):
        from bdex.gct.effectors import YCB_TOOLS
        if not (self.effector.startswith("tool:") and self.effector.split(":", 1)[1] in YCB_TOOLS):
            return list(START_QPOS)
        if getattr(self, "_q_high", None) is None:
            art = self.agent.robot._objs[0]; pin = art.create_pinocchio_model()
            tcp_idx = [l for l in art.links].index(self.agent.tcp._objs[0])
            q0 = np.array(START_QPOS + [0.85] * 6, np.float64)
            pin.compute_forward_kinematics(q0); P = pin.get_link_pose(tcp_idx)
            mask = np.array([1] * 7 + [0] * (len(q0) - 7), dtype=np.int32)
            sol, ok, _ = pin.compute_inverse_kinematics(tcp_idx, sapien.Pose(p=P.p + np.array([0, 0, START_LIFT_LARGE]), q=P.q),
                                                        initial_qpos=q0, active_qmask=mask, max_iterations=500)
            self._q_high = [float(x) for x in np.asarray(sol)[:7]] if ok else list(START_QPOS)
        return self._q_high

    def set_start(self, p, q, keep_z=False):
        """Object start pose; keep_z: use p[2] as given (an object resting on a fixture), else rest it on the table."""
        self.start_pose = (np.asarray(p, float), np.asarray(q, float)); self.keep_z = bool(keep_z)

    def _initialize_episode(self, env_idx, options):
        with torch.device(self.device):
            p, q = self.start_pose
            from bdex.gct.motion import wxyz_to_R
            z = float(p[2]) if getattr(self, "keep_z", False) else -(wxyz_to_R(q).apply(self.obj.hull_pts)[:, 2]).min() + 0.0005
            self.object.set_pose(Pose.create_from_pq(torch.tensor([[p[0], p[1], z]], dtype=torch.float32), torch.tensor([q], dtype=torch.float32)))
            self.object.set_linear_velocity(torch.zeros(1, 3)); self.object.set_angular_velocity(torch.zeros(1, 3))
            qpos = torch.tensor([self._start_qpos() + [0.85] * 6], dtype=torch.float32)
            self.agent.reset(qpos); self.agent.robot.set_qvel(torch.zeros_like(qpos))

    def evaluate(self):
        return {}

    def _get_obs_extra(self, info):
        return {}

    def compute_dense_reward(self, obs, action, info):
        return torch.zeros(1)

    def compute_normalized_dense_reward(self, obs, action, info):
        return torch.zeros(1)

    # ------------------------------------------------------------------ measurement (CPU, single env)
    def measure(self):
        o = self.object
        p = o.pose.p[0].cpu().numpy().astype(float); q = o.pose.q[0].cpu().numpy().astype(float)
        from bdex.gct.motion import wxyz_to_R
        com = wxyz_to_R(q).apply(self.obj.com) + p
        obj_names = {b.entity.name for b in o._bodies}
        acc = {k: dict(F=np.zeros(3), T=np.zeros(3), pts=[], w=[]) for k in ("table", "robot", "fixture")}
        side = {k: dict(pts=[], w=[]) for k in ("l", "r", "o")}         # robot contacts split by finger (a grasp has two)
        # additive detail (crt roles; the keys above are unchanged): per-category force-weighted normals, robot force per
        # side, fixture force per fixture and split into the student's own fixtures (spec "student": True) and the task's
        new = lambda: dict(F=np.zeros(3), T=np.zeros(3), N=np.zeros(3), pts=[], w=[])
        det = {k: new() for k in ("table", "robot", "fixture", "robot_l", "robot_r", "robot_o", "sfix", "tfix")}
        fxs = [new() for _ in self.fixture_specs]; fx_i = {"fx_" + f["name"]: i for i, f in enumerate(self.fixture_specs)}
        sfix = {"fx_" + f["name"] for f in self.fixture_specs if f.get("student", False)}
        for ct in self.scene.px.get_contacts():
            names = [b.entity.name for b in ct.bodies]
            if names[0] in obj_names:
                other, sgn = names[1], 1.0
            elif names[1] in obj_names:
                other, sgn = names[0], -1.0
            else:
                continue
            other = other.split("_", 1)[1] if other.startswith("scene-") else other
            cat = "table" if other == "ground" else ("fixture" if other.startswith("fx_") else "robot")
            a = acc[cat]
            for cp in ct.points:
                f = sgn * np.asarray(cp.impulse, float) * SIM_FREQ
                m = float(np.linalg.norm(f))
                if m < 1e-6:
                    continue
                x = np.asarray(cp.position, float)
                a["F"] += f; a["T"] += np.cross(x - com, f); a["pts"].append(x); a["w"].append(m)
                sk = None
                if cat == "robot":
                    sk = "l" if other.startswith("left") else ("r" if other.startswith("right") else "o")
                    sd = side[sk]
                    sd["pts"].append(x); sd["w"].append(m)
                nrm = sgn * np.asarray(cp.normal, float)
                nrm = nrm if nrm @ f >= 0 else -nrm                         # unit normal into the object
                tgt = [det[cat]] + ([det["robot_" + sk]] if sk else [])
                if cat == "fixture":
                    tgt += [det["sfix" if other in sfix else "tfix"]] + ([fxs[fx_i[other]]] if other in fx_i else [])
                for d in tgt:
                    d["F"] += f; d["T"] += np.cross(x - com, f); d["N"] += m * nrm; d["pts"].append(x); d["w"].append(m)
        out = dict(p=p, q=q, v=o.linear_velocity[0].cpu().numpy().astype(float), w=o.angular_velocity[0].cpu().numpy().astype(float))
        for k, a in acc.items():
            out["W_" + k] = np.concatenate([a["F"], a["T"]])
            out["c_" + k] = (np.array(a["pts"]) * np.array(a["w"])[:, None]).sum(0) / sum(a["w"]) if a["w"] else np.full(3, np.nan)
        for k, sd in side.items():
            out["c_robot_" + k] = (np.array(sd["pts"]) * np.array(sd["w"])[:, None]).sum(0) / sum(sd["w"]) if sd["w"] else np.full(3, np.nan)
        cn = lambda d: ((np.array(d["pts"]) * np.array(d["w"])[:, None]).sum(0) / sum(d["w"]) if d["w"] else np.full(3, np.nan),
                        d["N"] / np.linalg.norm(d["N"]) if np.linalg.norm(d["N"]) > 1e-12 else np.full(3, np.nan))
        for k, d in det.items():                    # n_<k>: force-weighted contact normal; W_ / c_ only for the new categories
            c_, n_ = cn(d); out["n_" + k] = n_
            if k not in acc:
                out["W_" + k] = np.concatenate([d["F"], d["T"]])
                if k in ("sfix", "tfix"):
                    out["c_" + k] = c_
        out["W_fxs"] = np.array([np.concatenate([d["F"], d["T"]]) for d in fxs]).reshape(-1, 6)       # per fixture, spec order
        out["c_fxs"] = np.array([cn(d)[0] for d in fxs]).reshape(-1, 3); out["n_fxs"] = np.array([cn(d)[1] for d in fxs]).reshape(-1, 3)
        tcp = self.agent.tcp.pose
        out["tcp_p"] = tcp.p[0].cpu().numpy().astype(float); out["tcp_q"] = tcp.q[0].cpu().numpy().astype(float)
        return out
