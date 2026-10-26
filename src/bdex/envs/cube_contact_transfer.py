"""CubeContactTransfer-v0: xArm7 + jaw gripper (or a grasped YCB tool) reorients a rectangular cuboid on a table next
to a wall. Batched (physx_cpu or physx_cuda). Everything that moves the cuboid is contact; nothing is teleported in an
episode. Reset places the robot (and a held tool) in a preflight-settled state (configs/contact_redistribution/
preflight_<effector>.json); the cuboid is placed upright on the table from the episode seed.

Success (measured state only): |yaw error| <= yaw_tol, xy inside the goal region, tilt <= tilt_tol, still, no robot
contact, held `hold_time`. Diagnostics: strict yaw, yaw progress, contact forces jaw/tool/wall/table, physics gates
(explosion, max contact force, depenetration cap).
"""

from __future__ import annotations

import os

import json
from pathlib import Path

import numpy as np
import sapien
import torch
import yaml
from transforms3d.euler import euler2quat

from mani_skill.envs.sapien_env import BaseEnv
from mani_skill.sensors.camera import CameraConfig
from mani_skill.utils import sapien_utils
from mani_skill.utils.registration import register_env
from mani_skill.utils.structs.actor import Actor
from mani_skill.utils.structs.pose import Pose
from mani_skill.utils.structs.types import GPUMemoryConfig, SceneConfig, SimConfig

from bdex.contact_redistribution.robot import XArm7CR  # noqa: F401  (registers the agent)

REPO = Path(__file__).resolve().parents[3]
CFG_DIR = REPO / "configs" / "contact_redistribution"
YCB_TOOLS = REPO / "assets" / "ycb_tools"
YCB_MS = Path.home() / ".maniskill/data/assets/mani_skill2_ycb/models"
GRIP_LINKS = ["left_finger", "right_finger", "left_inner_knuckle", "right_inner_knuckle", "left_outer_knuckle",
              "right_outer_knuckle", "xarm_gripper_base_link"]
ARM_LINKS = ["link1", "link2", "link3", "link4", "link5", "link6", "link7"]


def load_config(path=None) -> dict:
    """path, else $BDEX_CONFIG (scene variants; inherited by spawned pool workers), else cube_v0.yaml."""
    return yaml.safe_load(Path(path or os.environ.get("BDEX_CONFIG") or CFG_DIR / "cube_v0.yaml").read_text())


def quat_to_euler_zyx(q: torch.Tensor):
    """yaw (about z), pitch, roll from wxyz quaternions (batched)."""
    w, x, y, z = q.unbind(-1)
    yaw = torch.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
    sp = (2 * (w * y - z * x)).clamp(-1, 1)
    pitch = torch.asin(sp)
    roll = torch.atan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y))
    return yaw, pitch, roll


def _qmul(a, b):
    """Hamilton product of wxyz quaternions (batched)."""
    w1, x1, y1, z1 = a.unbind(-1); w2, x2, y2, z2 = b.unbind(-1)
    return torch.stack([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2], -1)


def wrap(a):
    return torch.atan2(torch.sin(a), torch.cos(a))


def _mat(c):
    return sapien.pysapien.physx.PhysxMaterial(c["static_friction"], c["dynamic_friction"], c.get("restitution", 0.0))


@register_env("CubeContactTransfer-v0", max_episode_steps=200)
class CubeContactTransferEnv(BaseEnv):
    SUPPORTED_ROBOTS = ["xarm7_cr"]
    SUPPORTED_REWARD_MODES = ["sparse", "dense", "none"]

    def __init__(self, *args, config: dict | str | None = None, cuboid: str | None = None, wall: str | None = None,
                 effector: str = "jaw", goal_yaw_deg: float | None = None, goal: str | None = None, heldout: bool = False,
                 small_gpu_mem: bool = False, robot_uids="xarm7_cr", render_size=(512, 384), camera: str = "iso",
                 **kwargs):
        self.cfg = load_config(config) if not isinstance(config, dict) else config
        c = self.cfg
        self.cuboid_id = cuboid or c["task"]["cuboid"]
        self.cub = c["cuboids"][self.cuboid_id]
        self.wall_variant = wall or c["wall"]["variant"]
        self.effector = effector
        self.tool_id = effector.split(":", 1)[1] if effector.startswith("tool:") else None
        self.goal_yaw = np.deg2rad(c["task"]["goal_yaw_deg"] if goal_yaw_deg is None else goal_yaw_deg)
        # goal: "yaw" (rotation about the vertical by goal_yaw, object stays upright) or "flip:<axis>:<deg>" (rotation about a
        # body axis x|y by <deg>, e.g. tumble over an edge; success = full orientation error <= yaw_tol)
        self.goal_type, self.goal_axis = "yaw", np.array([0, 0, 1.0])
        if goal and goal.startswith("flip"):
            _, ax, deg = goal.split(":")
            self.goal_type = "flip"
            self.goal_axis = {"x": np.array([1.0, 0, 0]), "y": np.array([0, 1.0, 0]), "z": np.array([0, 0, 1.0])}[ax]
            self.goal_yaw = np.deg2rad(float(deg))
        self.heldout = heldout
        self.small_gpu_mem = small_gpu_mem
        self.render_size = render_size
        self.camera_name = camera
        self.hold_steps = int(round(c["success"]["hold_time"] * c["sim"]["control_freq"]))
        pf = CFG_DIR / f"preflight_{'jaw' if self.tool_id is None else self.tool_id}.json"
        self.preflight = json.loads(pf.read_text()) if pf.exists() else None
        if self.tool_id:
            meta = YCB_TOOLS / self.tool_id / "meta.json"
            self.tool_meta = json.loads(meta.read_text()) if meta.exists() else None
        XArm7CR.ee_pos_step = c["robot"]["ee_pos_step"]
        XArm7CR.ee_rot_step = c["robot"]["ee_rot_step"]
        # pressing tasks need a compliant arm: the default PD (1e4 / 1e3) loads about 40 N per mm of commanded penetration, so a
        # vertical press jumps past the 80 N limit within one control step; orientation goals use the soft gains from the config
        comp = c["robot"].get("compliant", {})
        self.compliant = self.goal_type == "flip" and bool(comp)
        XArm7CR.arm_stiffness = float(comp["stiffness"]) if self.compliant else 1e4
        XArm7CR.arm_damping = float(comp["damping"]) if self.compliant else 1e3
        super().__init__(*args, robot_uids=robot_uids, **kwargs)

    # ------------------------------------------------------------------ configuration
    @property
    def _default_sim_config(self):
        s = self.cfg["sim"]
        gpu = (GPUMemoryConfig(max_rigid_contact_count=2 ** 17, max_rigid_patch_count=2 ** 16, found_lost_pairs_capacity=2 ** 21,
                               temp_buffer_capacity=2 ** 22, heap_capacity=2 ** 24) if self.small_gpu_mem else
               GPUMemoryConfig(max_rigid_contact_count=2 ** 20, max_rigid_patch_count=2 ** 18, found_lost_pairs_capacity=2 ** 25,
                               temp_buffer_capacity=2 ** 25, heap_capacity=2 ** 26))
        return SimConfig(sim_freq=s["sim_freq"], control_freq=s["control_freq"], spacing=4,
                         scene_config=SceneConfig(solver_position_iterations=s["solver_position_iterations"],
                                                  solver_velocity_iterations=s["solver_velocity_iterations"]),
                         gpu_memory_config=gpu)

    @property
    def _default_sensor_configs(self):
        return []

    DEMO_CAM = None            # (eye, target) for camera="demo"; set by scripts (demo video) before make_env

    @property
    def _default_human_render_camera_configs(self):
        w, h = self.render_size
        cams = dict(iso=([0.45, -0.55, 0.55], [-0.08, 0.06, 0.05]), top=([-0.08, 0.06, 0.9], [-0.08, 0.0601, 0.0]),
                    side=([-0.1, -0.8, 0.35], [-0.1, 0.05, 0.05]), demo=self.DEMO_CAM or ([0.45, -0.55, 0.55], [-0.08, 0.06, 0.05]))
        eye, tgt = cams[self.camera_name]
        return CameraConfig("render_camera", pose=sapien_utils.look_at(eye=eye, target=tgt), width=w, height=h, fov=0.9,
                            near=0.01, far=10)

    def _load_agent(self, options: dict):
        r = self.cfg["robot"]
        super()._load_agent(options, sapien.Pose(p=r["base_pos"], q=euler2quat(0, 0, np.deg2rad(r["base_yaw_deg"]))))

    def _load_scene(self, options: dict):
        c = self.cfg
        gx, gy = c["ground"]["size_xy"]
        b = self.scene.create_actor_builder()
        b.add_box_collision(half_size=[gx / 2, gy / 2, 0.05], material=_mat(c["ground"]))
        b.add_box_visual(half_size=[gx / 2, gy / 2, 0.05], material=sapien.render.RenderMaterial(base_color=[0.86, 0.86, 0.84, 1]))
        b.initial_pose = sapien.Pose(p=[0, 0, -0.05])
        self.ground = b.build_static(name="ground")
        self.fixtures = {"table": self.ground}
        w = c["wall"]
        self.wall = self.corner = None
        if self.wall_variant in ("wall", "corner", "ledge"):
            height = w["ledge_height"] if self.wall_variant == "ledge" else w["height"]
            thick = w.get("ledge_thickness", w["thickness"]) if self.wall_variant == "ledge" else w["thickness"]
            hs = [w["length"] / 2, thick / 2, height / 2]
            b = self.scene.create_actor_builder()
            b.add_box_collision(half_size=hs, material=_mat(w))
            b.add_box_visual(half_size=hs, material=sapien.render.RenderMaterial(base_color=[0.55, 0.58, 0.62, 1]))
            b.initial_pose = sapien.Pose(p=[w["x_center"], w["y_wall"] + hs[1], hs[2]])
            self.wall = b.build_static(name="wall")
            self.fixtures["wall"] = self.wall
        if self.wall_variant == "corner":
            hs = [w["thickness"] / 2, 0.25, w["height"] / 2]
            b = self.scene.create_actor_builder()
            b.add_box_collision(half_size=hs, material=_mat(w))
            b.add_box_visual(half_size=hs, material=sapien.render.RenderMaterial(base_color=[0.55, 0.58, 0.62, 1]))
            b.initial_pose = sapien.Pose(p=[w["corner_x"] + hs[0], w["y_wall"] - 0.25, hs[2]])
            self.corner = b.build_static(name="corner_wall")
            self.fixtures["corner_wall"] = self.corner
        if self.render_mode is not None:      # visual-only backdrop (no collision); self-lit so that it reads light grey from every camera
            b = self.scene.create_actor_builder()
            b.add_box_visual(half_size=[2.5, 0.01, 1.6], material=sapien.render.RenderMaterial(base_color=[0.93, 0.93, 0.95, 1], emission=[0.55, 0.55, 0.57, 1]))
            b.initial_pose = sapien.Pose(p=[0.0, 1.2, 0.95])
            b.build_static(name="backdrop")

        # cuboid: per-env friction sampled once (fixed seed, held-out set uses its own seed)
        cub = self.cub
        self.dims = np.array([cub["L"], cub["W"], cub["H"]], dtype=np.float32)
        half = self.dims / 2
        fr = c["task"]["friction_range"]
        rng = np.random.RandomState(777 if not self.heldout else 999)
        mu = rng.uniform(fr[0], fr[1], size=self.num_envs)
        self.cub_mu = torch.as_tensor(mu, dtype=torch.float32)
        m = cub["mass"]
        I = m / 12.0 * np.array([cub["W"] ** 2 + cub["H"] ** 2, cub["L"] ** 2 + cub["H"] ** 2, cub["L"] ** 2 + cub["W"] ** 2])
        mk = c["cuboids"]["marker"]
        cubes = []
        for i in range(self.num_envs):
            b = self.scene.create_actor_builder()
            mat = sapien.pysapien.physx.PhysxMaterial(float(mu[i]), float(mu[i] * cub["dynamic_friction"] / cub["static_friction"]), 0.0)
            if cub.get("shape") == "cylinder":          # lying cylinder, axis along the object x (SAPIEN's cylinder axis)
                r = float(cub["radius"]); hl = float(cub["L"]) / 2
                b.add_cylinder_collision(radius=r, half_length=hl, material=mat)
                b.add_cylinder_visual(radius=r, half_length=hl, material=sapien.render.RenderMaterial(base_color=cub["color"]))
                b.add_box_visual(sapien.Pose(p=[hl * 0.6, 0.0, r + mk["half"][2]]), half_size=mk["half"], material=sapien.render.RenderMaterial(base_color=mk["color"]))
                I = m * np.array([0.5 * r ** 2, (3 * r ** 2 + (2 * hl) ** 2) / 12, (3 * r ** 2 + (2 * hl) ** 2) / 12])
            else:
                b.add_box_collision(half_size=half.tolist(), material=mat)
                b.add_box_visual(half_size=half.tolist(), material=sapien.render.RenderMaterial(base_color=cub["color"]))
                b.add_box_visual(sapien.Pose(p=[mk["offset_frac"][0] * half[0], mk["offset_frac"][1] * half[1], half[2] + mk["half"][2]]),
                                 half_size=mk["half"], material=sapien.render.RenderMaterial(base_color=mk["color"]))
            b.set_mass_and_inertia(m, sapien.Pose(), I.tolist())
            b.initial_pose = sapien.Pose(p=[0.3, -0.4, half[2]])
            b.set_scene_idxs([i])
            cubes.append(b.build(name=f"cuboid_{i}"))
        self.cube = Actor.merge(cubes, name="cuboid")
        for body in self.cube._bodies:
            body.max_depenetration_velocity = c["sim"]["max_depenetration_velocity"]

        self.tool = None
        if self.tool_id:
            self.tool = self._build_tool()
            for body in self.tool._bodies:
                body.max_depenetration_velocity = c["sim"]["max_depenetration_velocity"]

    def _build_tool(self):
        d = YCB_TOOLS / self.tool_id
        b = self.scene.create_actor_builder()
        mat = sapien.pysapien.physx.PhysxMaterial(0.6, 0.5, 0.0)
        if (d / "meta.json").exists():     # fine convex proxies (basketball-step build_tool_assets.py)
            for f in sorted(d.glob("collision_*.obj")):
                b.add_convex_collision_from_file(str(f), material=mat, density=self.tool_meta["density"])
            b.add_visual_from_file(str(d / "visual.obj"), material=sapien.render.RenderMaterial(base_color=[0.2, 0.2, 0.22, 1]))
        else:                               # ManiSkill YCB convex decomposition
            md = YCB_MS / self.tool_id
            info = json.loads((YCB_MS.parent / "info_pick_v0.json").read_text())[self.tool_id]
            b.add_multiple_convex_collisions_from_file(str(md / "collision.ply"), material=mat, density=info["density"])
            b.add_visual_from_file(str(md / "textured.obj"))
        b.initial_pose = sapien.Pose(p=[0.0, -1.0, 0.3])
        return b.build(name="tool")

    def _after_reconfigure(self, options):
        n = self.num_envs
        z = lambda dt=torch.float32: torch.zeros(n, device=self.device, dtype=dt)
        self.hold_count = z(torch.int32)
        self.boom, self.slam, self.fell, self.dropped = z(torch.bool), z(torch.bool), z(torch.bool), z(torch.bool)
        self.yaw0, self.yaw_goal, self.xy0 = z(), z(), torch.zeros(n, 2, device=self.device)
        self.q_goal = torch.zeros(n, 4, device=self.device); self.q_goal[:, 0] = 1.0
        self.best_yaw_err = z() + 10.0
        self.wall_contacted, self.n_transitions = z(torch.bool), z(torch.int32)
        self._contact_prev = torch.zeros(n, 3, dtype=torch.bool, device=self.device)
        # debounced contact transitions: a contact change counts only when the new state persists for DB_STEPS control steps
        # (a grasped tool chatters on and off a surface; the raw count then measures chatter, not contact-mode changes)
        self._db_state = torch.zeros(n, 3, dtype=torch.bool, device=self.device); self._db_count = torch.zeros(n, 3, dtype=torch.int32, device=self.device)
        self.n_transitions_db = torch.zeros(n, dtype=torch.int32, device=self.device)
        self.cub_mu = self.cub_mu.to(self.device)
        self.max_f_robot, self.max_f_wall = z(), z()
        self.prev_action = torch.zeros(n, 7, device=self.device)
        self._in_step = False
        self._failed_prev = z(torch.bool)
        self.prev_phi = z()
        self.T_tcp_tool = None
        # reset bank (AlphaNIST-style intermediate-state resets from validated demonstrations); None = original starts only
        self.bank = None
        self.bank_mode = "uniform"
        self.bank_frac = 0.0
        self.bank_eps = 0.1
        self.bank_id = torch.full((n,), -1, dtype=torch.long, device=self.device)
        self.bank_rng = np.random.default_rng(0)
        if self.tool is not None and self.preflight is not None:
            g = self.preflight["grasp"]
            self.T_tcp_tool = Pose.create_from_pq(torch.tensor(g["T_tcp_tool"][:3]), torch.tensor(g["T_tcp_tool"][3:]))

    # ------------------------------------------------------------------ reset bank
    def set_reset_bank(self, bank: dict | None, mode: str = "uniform", frac: float = 0.5, eps: float = 0.1):
        """bank: dict of tensors (N, ...) with keys cube_p, cube_q, cube_v, cube_w, qpos, qvel, yaw0, yaw_goal, xy0.
        A fraction `frac` of resets draws an entry (uniform, or success-guided: q_i ~ eps + sqrt(p_i (1 - p_i)))."""
        self.bank = None if bank is None else {k: torch.as_tensor(v, device=self.device, dtype=torch.float32 if k != "n" else torch.float32) for k, v in bank.items()}
        self.bank_mode, self.bank_frac, self.bank_eps = mode, frac, eps
        if self.bank is not None:
            N = self.bank["cube_p"].shape[0]
            self.bank_n = np.zeros(N); self.bank_s = np.zeros(N)

    def update_bank_stats(self, ids: torch.Tensor, success: torch.Tensor):
        ids = ids.cpu().numpy(); succ = success.float().cpu().numpy()
        for i, s_ in zip(ids, succ):
            if i >= 0:
                self.bank_n[i] += 1; self.bank_s[i] += s_

    def bank_probs(self):
        p = (self.bank_s + 1.0) / (self.bank_n + 2.0)
        if self.bank_mode == "guided":
            q = self.bank_eps + np.sqrt(p * (1 - p))
        else:
            q = np.ones_like(p)
        return q / q.sum(), p

    # ------------------------------------------------------------------ episode
    def start_qpos(self) -> np.ndarray:
        if self.preflight is not None:
            return np.asarray(self.preflight["qpos"], dtype=np.float32)
        return self.agent.qpos_from(np.array([0.0, -0.4, 0.0, 0.6, 0.0, 1.0, 0.0]), 0.85).numpy()

    def _initialize_episode(self, env_idx: torch.Tensor, options: dict):
        with torch.device(self.device):
            b = len(env_idx)
            t = self.cfg["task"]
            rng = self._batched_episode_rng[env_idx]
            nz = np.broadcast_to(np.asarray(t["start_xy_noise"], float), (2,))      # scalar or per-axis [x, y]
            xy = torch.as_tensor(rng.uniform(-1, 1, size=(2,)), dtype=torch.float32).reshape(b, 2) * torch.as_tensor(nz, dtype=torch.float32)
            yaw = torch.as_tensor(rng.uniform(-1, 1), dtype=torch.float32).reshape(b) * np.deg2rad(t["start_yaw_noise_deg"])
            yaw = yaw + np.deg2rad(t["start_yaw_deg"])
            p = torch.zeros(b, 3)
            p[:, 0] = t["start_xy"][0] + xy[:, 0]
            p[:, 1] = t["start_xy"][1] + xy[:, 1]
            p[:, 2] = float(self.dims[2] / 2) + 0.0005
            q = torch.stack([torch.cos(yaw / 2), torch.zeros(b), torch.zeros(b), torch.sin(yaw / 2)], -1)
            v = torch.zeros(b, 3); w = torch.zeros(b, 3)
            qpos = torch.as_tensor(self.start_qpos(), dtype=torch.float32).repeat(b, 1)
            qvel = torch.zeros_like(qpos)
            yaw_goal = wrap(yaw + self.goal_yaw)
            xy0 = p[:, :2].clone()
            bank_id = torch.full((b,), -1, dtype=torch.long)
            if self.bank is not None and self.bank_frac > 0:
                use = torch.as_tensor(self.bank_rng.random(b) < self.bank_frac)
                if use.any():
                    probs, _ = self.bank_probs()
                    ids = torch.as_tensor(self.bank_rng.choice(len(probs), size=int(use.sum()), p=probs))
                    bank_id[use] = ids
                    B = self.bank
                    p[use] = B["cube_p"][ids]; q[use] = B["cube_q"][ids]; v[use] = B["cube_v"][ids]; w[use] = B["cube_w"][ids]
                    qpos[use] = B["qpos"][ids]; qvel[use] = B["qvel"][ids]
                    yaw[use] = B["yaw0"][ids]; yaw_goal[use] = B["yaw_goal"][ids]; xy0[use] = B["xy0"][ids]
            self.bank_id[env_idx] = bank_id.to(self.device)
            self.cube.set_pose(Pose.create_from_pq(p, q))
            self.cube.set_linear_velocity(v)
            self.cube.set_angular_velocity(w)
            self.agent.reset(qpos)
            self.agent.robot.set_qvel(qvel)
            if self.tool is not None:
                tp = torch.as_tensor(self.preflight["tool_pose"] if self.preflight else [0.0, -1.0, 0.3, 1, 0, 0, 0], dtype=torch.float32)
                self.tool.set_pose(Pose.create_from_pq(tp[:3].repeat(b, 1), tp[3:].repeat(b, 1)))
                self.tool.set_linear_velocity(torch.zeros(b, 3))
                self.tool.set_angular_velocity(torch.zeros(b, 3))
            self.yaw0[env_idx] = yaw
            self.yaw_goal[env_idx] = yaw_goal
            if self.goal_type == "flip":      # goal orientation = start orientation composed with a body-frame rotation
                ha = 0.5 * float(self.goal_yaw)
                qb = torch.tensor([np.cos(ha), *(np.sin(ha) * self.goal_axis)], dtype=torch.float32).repeat(b, 1)
                self.q_goal[env_idx] = _qmul(q, qb).to(self.device)
            self.xy0[env_idx] = xy0
            self.hold_count[env_idx] = 0
            for name in ("boom", "slam", "fell", "dropped", "wall_contacted", "_failed_prev"):
                getattr(self, name)[env_idx] = False
            self.best_yaw_err[env_idx] = abs(float(self.goal_yaw))
            self.n_transitions[env_idx] = 0
            self._contact_prev[env_idx] = False
            self._db_state[env_idx] = False; self._db_count[env_idx] = 0; self.n_transitions_db[env_idx] = 0
            self.max_f_robot[env_idx] = 0.0
            self.max_f_wall[env_idx] = 0.0
            self.prev_action[env_idx] = 0.0
            self.prev_phi[env_idx] = 0.0

    def step(self, action):
        self._in_step = True
        try:
            out = super().step(action)
            a = action if isinstance(action, torch.Tensor) else torch.as_tensor(action, device=self.device)
            self.prev_action = a.reshape(self.num_envs, -1).float().clone()
            return out
        finally:
            self._in_step = False

    # ------------------------------------------------------------------ measurements
    def _force(self, a, b):
        """Contact force ON a BY b (N, last physics substep)."""
        return self.scene.get_pairwise_contact_forces(a, b)

    def _measure(self) -> dict:
        cube = self.cube
        lm = self.agent.robot.links_map
        n = self.num_envs
        f_table = self._force(cube, self.ground)
        f_wall = self._force(cube, self.wall) if self.wall is not None else torch.zeros(n, 3, device=self.device)
        f_corner = self._force(cube, self.corner) if self.corner is not None else torch.zeros(n, 3, device=self.device)
        f_fingers = [self._force(cube, lm["left_finger"]), self._force(cube, lm["right_finger"])]
        f_grip = sum(self._force(cube, lm[k]) for k in GRIP_LINKS) + self._force(cube, lm["link7"])
        f_tool = self._force(cube, self.tool) if self.tool is not None else torch.zeros(n, 3, device=self.device)
        arm_f = self.agent.robot.get_net_contact_forces(ARM_LINKS)
        m = dict(p=cube.pose.p, q=cube.pose.q, v=cube.linear_velocity, w=cube.angular_velocity, f_table=f_table, f_wall=f_wall,
                 f_corner=f_corner, f_grip=f_grip, f_tool=f_tool, f_lf=f_fingers[0], f_rf=f_fingers[1],
                 arm_force=torch.linalg.norm(arm_f, dim=-1).max(dim=-1).values)
        if self.tool is not None:
            m["f_tl"] = torch.linalg.norm(self._force(self.tool, lm["left_finger"]), dim=-1)
            m["f_tr"] = torch.linalg.norm(self._force(self.tool, lm["right_finger"]), dim=-1)
            if self.T_tcp_tool is not None:
                T_rel = self.agent.tcp.pose.inv() * self.tool.pose
                m["slip_t"] = torch.linalg.norm(T_rel.p - self.T_tcp_tool.p.to(self.device), dim=-1)
                dq = (T_rel.q * self.T_tcp_tool.q.to(self.device)).sum(-1).abs().clamp(max=1.0)
                m["slip_r"] = 2 * torch.arccos(dq)
        return m

    def evaluate(self) -> dict:
        c = self.cfg
        m = self._measure()
        self._m = m
        s = c["success"]
        yaw, pitch, roll = quat_to_euler_zyx(m["q"])
        if self.goal_type == "flip":
            # orientation error = geodesic angle to the goal orientation; "tilt" = angle between the body axis that should
            # point up at the goal and the world vertical (so the same tolerances apply)
            dq = (m["q"] * self.q_goal).sum(-1).abs().clamp(max=1.0)
            yaw_err = 2 * torch.arccos(dq)
            from bdex.contact_redistribution.geometry import quat_to_mat_torch
            Rg = quat_to_mat_torch(self.q_goal); Rc = quat_to_mat_torch(m["q"])
            up_body = Rg[:, 2, :]                                   # body axis that is world-up at the goal (row of R_goal)
            up_now = (Rc @ up_body[..., None]).squeeze(-1)
            tilt = torch.arccos(up_now[:, 2].clamp(-1, 1))
        else:
            yaw_err = wrap(yaw - self.yaw_goal)
            tilt = torch.sqrt(pitch ** 2 + roll ** 2)
        d_xy = torch.linalg.norm(m["p"][:, :2] - self.xy0, dim=-1)
        f_robot = torch.linalg.norm(m["f_grip"], dim=-1) + torch.linalg.norm(m["f_tool"], dim=-1)
        still = (torch.linalg.norm(m["v"], dim=-1) < s["v_max"]) & (torch.linalg.norm(m["w"], dim=-1) < s["w_max"])
        in_region = d_xy <= (c["task"]["goal_region_radius"] if self.goal_type == "yaw" else c["task"].get("goal_region_radius_flip", 0.12))
        upright = tilt <= np.deg2rad(s["tilt_tol_deg"])
        yaw_ok = yaw_err.abs() <= np.deg2rad(s["yaw_tol_deg"])
        yaw_strict = yaw_err.abs() <= np.deg2rad(s["yaw_tol_strict_deg"])
        free = f_robot < s["robot_contact_max"]
        goal_now = yaw_ok & in_region & upright & still & free
        boom = torch.linalg.norm(m["v"], dim=-1) > c["sim"]["explosion_speed"]
        fmax = c["sim"]["max_contact_force"]
        slam = (f_robot > fmax) | (torch.linalg.norm(m["f_wall"], dim=-1) > fmax) | (torch.linalg.norm(m["f_corner"], dim=-1) > fmax)
        fell = (m["p"][:, 2] < 0.3 * float(self.dims.min())) | ((tilt > np.deg2rad(45)) if self.goal_type == "yaw" else torch.zeros_like(boom)) | (m["p"][:, 0].abs() > 0.6) | (m["p"][:, 1].abs() > 0.6)
        wall_c = torch.linalg.norm(m["f_wall"], dim=-1) > 0.5
        contacts = torch.stack([f_robot > 0.5, wall_c, torch.linalg.norm(m["f_corner"], dim=-1) > 0.5], -1)
        if self._in_step:
            self.hold_count = torch.where(goal_now, self.hold_count + 1, torch.zeros_like(self.hold_count))
            self.boom |= boom
            self.slam |= slam
            self.fell |= fell
            self.best_yaw_err = torch.minimum(self.best_yaw_err, yaw_err.abs())
            self.wall_contacted |= wall_c
            self.n_transitions += (contacts != self._contact_prev).sum(-1).int()
            self._contact_prev = contacts
            diff = contacts != self._db_state
            self._db_count = torch.where(diff, self._db_count + 1, torch.zeros_like(self._db_count))
            flip = self._db_count >= 5
            self.n_transitions_db += flip.sum(-1).int()
            self._db_state = torch.where(flip, contacts, self._db_state); self._db_count = torch.where(flip, torch.zeros_like(self._db_count), self._db_count)
            self.max_f_robot = torch.maximum(self.max_f_robot, f_robot)
            self.max_f_wall = torch.maximum(self.max_f_wall, torch.linalg.norm(m["f_wall"], dim=-1))
            if self.tool is not None and "slip_t" in m:
                self.dropped |= (m["slip_t"] > 0.05) | (m["slip_r"] > np.deg2rad(30))
        success = (self.hold_count >= self.hold_steps) & ~self.slam & ~self.boom     # v3: an unsafe impulse or a physics violation is never a success
        fail = (self.boom | self.slam | self.fell | self.dropped) & ~success
        info = dict(success=success, fail=fail, goal_now=goal_now, yaw_err=yaw_err, yaw_err_deg=torch.rad2deg(yaw_err.abs()),
                    yaw_strict=yaw_strict, yaw_progress=1 - self.best_yaw_err / max(abs(float(self.goal_yaw)), 1e-6),
                    tilt_deg=torch.rad2deg(tilt), d_xy=d_xy, in_region=in_region, upright=upright, still=still, free=free,
                    physics_violation=self.boom.clone(), unsafe_impulse=self.slam.clone(), fell=self.fell.clone(),
                    tool_dropped=self.dropped.clone(), wall_contacted=self.wall_contacted.clone(),
                    n_transitions=self.n_transitions.clone(), n_transitions_db=self.n_transitions_db.clone(), max_f_robot=self.max_f_robot.clone(), max_f_wall=self.max_f_wall.clone(),
                    f_robot=f_robot, f_wall=torch.linalg.norm(m["f_wall"], dim=-1), f_table=torch.linalg.norm(m["f_table"], dim=-1),
                    hold_count=self.hold_count.clone(), cube_x=m["p"][:, 0], cube_y=m["p"][:, 1], cube_yaw=yaw, bank_id=self.bank_id.clone())
        return info

    # ------------------------------------------------------------------ observations
    def _get_obs_extra(self, info: dict):
        m = self._m
        n = self.num_envs
        tcp = self.agent.tcp
        c = self.cfg
        yaw_err = info["yaw_err"]
        wall_y = c["wall"]["y_wall"] if self.wall is not None else 1.0
        corner_x = c["wall"]["corner_x"] if self.corner is not None else 1.0
        scene = torch.tensor([*self.dims.tolist(), self.cub["mass"], wall_y, corner_x], device=self.device).expand(n, 6)
        obs = dict(
            tcp_pose=tcp.pose.raw_pose, tcp_vel=torch.cat([tcp.linear_velocity, tcp.angular_velocity], -1),
            cube_pose=torch.cat([m["p"], m["q"]], -1), cube_vel=torch.cat([m["v"], m["w"]], -1),
            cube_to_tcp=tcp.pose.p - m["p"], goal=torch.stack([torch.cos(self.yaw_goal), torch.sin(self.yaw_goal), yaw_err], -1),
            goal_xy=self.xy0 - m["p"][:, :2], scene=scene, mu=self.cub_mu.unsqueeze(-1),
            wall_gap=(wall_y - m["p"][:, 1]).unsqueeze(-1),
            forces=torch.cat([m["f_grip"], m["f_tool"], m["f_wall"], m["f_table"]], -1) / 10.0,
            prev_action=self.prev_action,
        )
        if self.tool is not None:
            T_rel = tcp.pose.inv() * self.tool.pose
            obs.update(tool_flag=torch.ones(n, 1, device=self.device), tool_pose=self.tool.pose.raw_pose, tool_in_tcp=T_rel.raw_pose,
                       f_jaw_tool=torch.stack([m["f_tl"], m["f_tr"]], -1) / 10.0)
        else:
            z = lambda k: torch.zeros(n, k, device=self.device)
            obs.update(tool_flag=z(1), tool_pose=z(7), tool_in_tcp=z(7), f_jaw_tool=z(2))
        return obs

    # ------------------------------------------------------------------ rewards
    def reward_terms(self, info, action) -> dict:
        a = action if isinstance(action, torch.Tensor) else torch.as_tensor(action, device=self.device)
        newly_failed = info["fail"] & ~self._failed_prev
        phi = -info["yaw_err"].abs() / max(abs(float(self.goal_yaw)), 1e-6) - 2.0 * info["d_xy"]
        progress = phi - self.prev_phi
        self.prev_phi = phi
        return dict(success=(self.hold_count == self.hold_steps).float(), fail=newly_failed.float(),
                    action=(a[:, :6] ** 2).sum(-1), progress=progress, goal_now=info["goal_now"].float())

    def compute_sparse_reward(self, obs, action, info):
        t = self.reward_terms(info, action)
        self._failed_prev = info["fail"].clone()
        for k, v in t.items():
            info[f"r_{k}"] = v
        return 10.0 * t["success"] - 1.0 * t["fail"] - 0.01 * t["action"]

    def compute_dense_reward(self, obs, action, info):
        t = self.reward_terms(info, action)
        self._failed_prev = info["fail"].clone()
        for k, v in t.items():
            info[f"r_{k}"] = v
        return 10.0 * t["success"] - 1.0 * t["fail"] - 0.01 * t["action"] + 5.0 * t["progress"] + 0.05 * t["goal_now"]

    def compute_normalized_dense_reward(self, obs, action, info):
        return self.compute_dense_reward(obs, action, info)


def make_env(num_envs=1, backend="physx_cpu", render=False, control_mode="pd_ee_delta_pose", reward_mode="sparse", **kw):
    """render=False: no render system at all (works on machines without a usable Vulkan GPU). render=True: the render
    backend follows the physics backend unless BDEX_RENDER_BACKEND is set (e.g. sapien_cpu + VK_ICD_FILENAMES=lavapipe)."""
    import gymnasium as gym
    import os
    rb = "none" if not render else os.environ.get("BDEX_RENDER_BACKEND", "sapien_cuda" if backend == "physx_cuda" else "sapien_cpu")
    kw.setdefault("render_backend", rb)
    return gym.make("CubeContactTransfer-v0", num_envs=num_envs, obs_mode="state", control_mode=control_mode, reward_mode=reward_mode,
                    sim_backend=backend, render_mode="rgb_array" if render else None, **kw)
