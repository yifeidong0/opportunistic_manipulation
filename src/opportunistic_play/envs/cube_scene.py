"""OPlayCube-v0: xArm7 + prescribed effector, a horizontal table (z = 0), one rigid 57 mm six-colour cube and an optional
low step. CPU PhysX, one env per process. The cube is only ever moved by contact.

The cube is ONE rigid body (box collision). Its six faces are rendered in Rubik colours following common.FACE_AXES
(+z white, -z yellow, +x red, -x orange, +y blue, -y green) with 3x3 stickers and dark grid lines (visual only).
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

from opportunistic_play.common import AXIS_VEC, FACE_AXES, FACE_RGB, wxyz_to_R
from opportunistic_play.envs.effectors import EFFECTORS, effector_agent_uid, grip_qpos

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


@register_env("OPlayCube-v0", max_episode_steps=10 ** 6)
class OPlayCubeEnv(BaseEnv):
    SUPPORTED_ROBOTS = ["xarm7_cr"]

    def __init__(self, *args, effector="jaw", step=False, step_spec=None, cube_edge=CUBE_EDGE, cube_mass=CUBE_MASS,
                 cube_mu=CUBE_MU, table_mu=TABLE_MU, render_size=(640, 480), cam=None, stiffness=2000.0, damping=200.0,
                 robot_uids=None, **kw):
        assert effector in EFFECTORS, effector
        self.effector = effector
        self.has_step = bool(step)
        self.step_spec = dict(DEFAULT_STEP, **(step_spec or {}))
        self.cube_edge, self.cube_mass, self.cube_mu, self.table_mu = float(cube_edge), float(cube_mass), float(cube_mu), float(table_mu)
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
        self.step_actor = None
        if self.has_step:
            s = self.step_spec; hz = s["height"] / 2
            b = self.scene.create_actor_builder()
            b.add_box_collision(half_size=[s["half_x"], s["half_y"], hz], material=mat(s["mu"]))
            b.add_box_visual(half_size=[s["half_x"], s["half_y"], hz], material=sapien.render.RenderMaterial(base_color=[0.45, 0.47, 0.52, 1]))
            b.initial_pose = sapien.Pose(p=[s["center_xy"][0], s["center_xy"][1], hz])
            self.step_actor = b.build_kinematic(name="step")      # kinematic: fixed in the episode, re-placed (jitter) at reset
        if self.render_mode is not None:
            for p, half in (([0.0, 1.2, 0.95], [2.5, 0.01, 1.6]), ([-1.6, 0.0, 0.95], [0.01, 2.5, 1.6]), ([1.6, 0.0, 0.95], [0.01, 2.5, 1.6])):
                b = self.scene.create_actor_builder()
                b.add_box_visual(half_size=half, material=sapien.render.RenderMaterial(base_color=[0.95, 0.95, 0.96, 1], emission=[0.45, 0.45, 0.47, 1]))
                b.initial_pose = sapien.Pose(p=p); b.build_static(name=f"backdrop_{len(self.scene.actors)}")
        self._build_cube(mat(self.cube_mu))

    def _build_cube(self, material):
        h = self.cube_edge / 2
        b = self.scene.create_actor_builder()
        b.add_box_collision(half_size=[h, h, h], material=material)
        dark = sapien.render.RenderMaterial(base_color=[0.07, 0.07, 0.08, 1])
        b.add_box_visual(half_size=[h - 0.0004, h - 0.0004, h - 0.0004], material=dark)      # body: shows as grid lines
        s = h / 3; inset = 0.88 * s; t = 0.0007
        for ax_name, colour in FACE_AXES.items():
            n = np.asarray(AXIS_VEC[ax_name], float); ax = int(np.argmax(np.abs(n)))
            rgb = FACE_RGB[colour]
            rm = sapien.render.RenderMaterial(base_color=[*rgb, 1.0], roughness=0.5)
            others = [k for k in range(3) if k != ax]
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    c = n * (h + t / 2)
                    c[others[0]] = 2 * s * i; c[others[1]] = 2 * s * j
                    half = np.full(3, inset); half[ax] = t / 2
                    b.add_box_visual(sapien.Pose(p=c.tolist()), half_size=half.tolist(), material=rm)
        m = self.cube_mass; I = m * (2 * h) ** 2 / 6
        b.set_mass_and_inertia(m, sapien.Pose(), [I, I, I])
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

    def set_start(self, p, q, step_dy: float = 0.0):
        """Cube start pose (p xyz, q wxyz); the cube is rested on the table from this orientation. step_dy: step jitter."""
        self.start_pose = (np.asarray(p, float), np.asarray(q, float)); self.step_dy = float(step_dy)

    def _initialize_episode(self, env_idx, options):
        with torch.device(self.device):
            p, q = self.start_pose
            z = -(wxyz_to_R(q).apply(cube_vertices_body(self.cube_edge))[:, 2]).min() + 0.0005
            self.cube.set_pose(Pose.create_from_pq(torch.tensor([[p[0], p[1], z]], dtype=torch.float32), torch.tensor([q / np.linalg.norm(q)], dtype=torch.float32)))
            self.cube.set_linear_velocity(torch.zeros(1, 3)); self.cube.set_angular_velocity(torch.zeros(1, 3))
            if self.step_actor is not None:
                s = self.step_spec
                self.step_actor.set_pose(Pose.create_from_pq(torch.tensor([[s["center_xy"][0], s["center_xy"][1] + self.step_dy, s["height"] / 2]], dtype=torch.float32)))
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
    def step_geometry(self):
        """Step box (center xyz, half extents) in the world, or None."""
        if self.step_actor is None:
            return None
        s = self.step_spec
        return dict(center=np.array([s["center_xy"][0], s["center_xy"][1] + self.step_dy, s["height"] / 2]),
                    half=np.array([s["half_x"], s["half_y"], s["height"] / 2]))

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
            pair = "table" if other == "table" else ("step" if other == "step" else "robot")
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


def make_env(effector="jaw", step=False, render=False, render_size=(640, 480), cam=None, step_spec=None, **kw):
    """Single CPU env, `pd_ee_delta_pose` control. render=True enables the rgb_array camera (needs Vulkan)."""
    import gymnasium as gym
    return gym.make("OPlayCube-v0", effector=effector, step=step, step_spec=step_spec, num_envs=1, obs_mode="state",
                    control_mode="pd_ee_delta_pose", sim_backend="physx_cpu", render_mode="rgb_array" if render else None,
                    render_backend="sapien_cpu" if render else "none", render_size=render_size, cam=cam, **kw)
