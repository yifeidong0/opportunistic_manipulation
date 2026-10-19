"""BasketballStep-v0: xArm7 + jaw gripper moves a basketball from the floor onto a vertical step of height 2R.

One scene for all four conditions (skillet, spatula, plate, bare_gripper); a condition only chooses the tool actor and
its preflight grasp. The ball is a dynamic body moved only by contact; the tool is held only by jaw contact forces
(reset places robot + tool in the preflight-settled grasp state, see README "Reset"). Success comes from measured ball
state and contact forces (reward.landed_now), held for `success.hold_time`.
"""

from __future__ import annotations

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

from bstep import reward as R
from bstep.robot import XArm7BStep  # noqa: F401  (registers the agent)

REPO = Path(__file__).resolve().parents[2]
EXP = REPO / "experiments" / "basketball_step"
TASK = yaml.safe_load((EXP / "task_config.yaml").read_text())
TOOLS = REPO / "assets" / "ycb_tools"
CONDITIONS = {"skillet": "027_skillet", "spatula": "033_spatula", "plate": "029_plate", "bare_gripper": None}
GRIP_LINKS = ["left_finger", "right_finger", "left_inner_knuckle", "right_inner_knuckle", "xarm_gripper_base_link"]
ARM_LINKS = ["link2", "link3", "link4", "link5", "link6", "link7"]
XArm7BStep.ee_pos_step = TASK["robot"]["ee_pos_step"]
XArm7BStep.ee_rot_step = TASK["robot"]["ee_rot_step"]
TOOL_MATERIAL = dict(static_friction=0.5, dynamic_friction=0.4, restitution=0.1)


def load_condition(condition: str) -> dict:
    return yaml.safe_load((EXP / "configs" / f"{condition}.yaml").read_text())


def load_preflight() -> dict:
    f = EXP / "grasp_preflight.json"
    return json.loads(f.read_text()) if f.exists() else {}


@register_env("BasketballStep-v0", max_episode_steps=TASK["sim"]["max_episode_steps"])
class BasketballStepEnv(BaseEnv):
    SUPPORTED_ROBOTS = ["xarm7_bstep"]
    SUPPORTED_REWARD_MODES = ["dense", "normalized_dense", "none"]

    def __init__(self, *args, condition: str = "bare_gripper", w_contact: float | None = None, gamma: float = 0.99,
                 grasp: dict | None = None, start_qpos=None, ball_away: bool = False, robot_uids="xarm7_bstep",
                 small_gpu_mem: bool = False, **kwargs):
        self.small_gpu_mem = small_gpu_mem       # small PhysX GPU buffers for side processes (<= ~32 envs)
        self.condition = condition
        self.tool_id = CONDITIONS[condition]
        self.ccfg = load_condition(condition)
        self.w = dict(self.ccfg["reward"]["weights"])
        if w_contact is not None:
            self.w["contact"] = float(w_contact)
        self.gamma = gamma
        pre = load_preflight()
        self.start_qpos = np.asarray(start_qpos if start_qpos is not None else pre.get("start_qpos", np.zeros(13)),
                                     dtype=np.float32)
        self.grasp = grasp if grasp is not None else (pre.get("selected", {}).get(condition) if self.tool_id else None)
        self.ball_away = ball_away
        t = TASK
        self.R_ball, self.m_ball = t["ball"]["radius"], t["ball"]["mass"]
        self.geom = R.Geom(x_edge=t["step"]["x_edge"], H=t["step"]["height"], R=self.R_ball, y_t=t["ball"]["start_y"],
                           x_t=t["step"]["x_edge"] + self.R_ball + t["target"]["x_offset"], clear=t["target"]["clear_margin"])
        self.succ = t["success"]
        self.hold_steps = int(round(self.succ["hold_time"] * t["sim"]["control_freq"]))
        if self.tool_id:
            self.tool_meta = json.loads((TOOLS / self.tool_id / "meta.json").read_text())
        super().__init__(*args, robot_uids=robot_uids, **kwargs)

    # ------------------------------------------------------------------ configuration
    @property
    def _default_sim_config(self):
        s = TASK["sim"]
        return SimConfig(
            sim_freq=s["sim_freq"], control_freq=s["control_freq"], spacing=6,
            scene_config=SceneConfig(solver_position_iterations=s["solver_position_iterations"],
                                     solver_velocity_iterations=s["solver_velocity_iterations"],
                                     bounce_threshold=s["bounce_threshold"]),
            gpu_memory_config=GPUMemoryConfig(max_rigid_contact_count=2 ** 17, max_rigid_patch_count=2 ** 16,
                                              found_lost_pairs_capacity=2 ** 21, temp_buffer_capacity=2 ** 22,
                                              heap_capacity=2 ** 24) if self.small_gpu_mem else
            GPUMemoryConfig(max_rigid_contact_count=2 ** 21, max_rigid_patch_count=2 ** 19,
                            found_lost_pairs_capacity=2 ** 26, temp_buffer_capacity=2 ** 25, heap_capacity=2 ** 27))

    @property
    def _default_sensor_configs(self):
        return []

    @property
    def _default_human_render_camera_configs(self):
        pose = sapien_utils.look_at(eye=[0.22, 1.05, 0.80], target=[-0.12, -0.18, 0.22])
        return CameraConfig("render_camera", pose=pose, width=512, height=384, fov=0.95, near=0.01, far=10)

    def _load_agent(self, options: dict):
        r = TASK["robot"]
        super()._load_agent(options, sapien.Pose(p=r["base_pos"], q=euler2quat(0, 0, np.deg2rad(r["base_yaw_deg"]))))

    def _load_scene(self, options: dict):
        t = TASK
        mat = lambda c: sapien.pysapien.physx.PhysxMaterial(c["static_friction"], c["dynamic_friction"], c["restitution"])
        gx, gy = t["ground"]["size_xy"]
        b = self.scene.create_actor_builder()
        b.add_box_collision(half_size=[gx / 2, gy / 2, 0.05], material=mat(t["ground"]))
        b.add_box_visual(half_size=[gx / 2, gy / 2, 0.05], material=sapien.render.RenderMaterial(base_color=[0.82, 0.82, 0.8, 1]))
        b.initial_pose = sapien.Pose(p=[0, 0, -0.05])
        self.ground = b.build_static(name="ground")

        if self.render_mode is not None:   # visual-only backdrop for videos (no collision shape, no effect on physics)
            b = self.scene.create_actor_builder()
            b.add_box_visual(half_size=[1.6, 0.01, 1.0], material=sapien.render.RenderMaterial(base_color=[0.93, 0.94, 0.96, 1]))
            b.add_box_visual(sapien.Pose(p=[-1.4, 1.0, 0.0]), half_size=[0.01, 1.6, 1.0], material=sapien.render.RenderMaterial(base_color=[0.93, 0.94, 0.96, 1]))
            b.initial_pose = sapien.Pose(p=[0.0, -1.2, 0.95])
            b.build_static(name="backdrop")

        st = t["step"]
        hs = [st["depth"] / 2, st["width"] / 2, st["height"] / 2]
        b = self.scene.create_actor_builder()
        b.add_box_collision(half_size=hs, material=mat(st))
        b.add_box_visual(half_size=hs, material=sapien.render.RenderMaterial(base_color=[0.45, 0.55, 0.7, 1]))
        b.initial_pose = sapien.Pose(p=[st["x_edge"] + hs[0], 0, hs[2]])
        self.step_actor = b.build_static(name="step")

        bc = t["ball"]
        rng = np.random.RandomState(bc["physics_seed"])
        mu = rng.uniform(*bc["static_friction"], size=self.num_envs)
        self.ball_mu = torch.as_tensor(mu, dtype=torch.float32)
        I = (2.0 / 3.0 if bc["inertia"] == "shell" else 0.4) * bc["mass"] * bc["radius"] ** 2
        balls = []
        for i in range(self.num_envs):
            b = self.scene.create_actor_builder()
            m = sapien.pysapien.physx.PhysxMaterial(float(mu[i]), float(mu[i] * bc["dynamic_friction_ratio"]), bc["restitution"])
            b.add_sphere_collision(radius=bc["radius"], material=m)
            b.add_sphere_visual(radius=bc["radius"], material=sapien.render.RenderMaterial(base_color=[0.95, 0.42, 0.08, 1], roughness=0.7))
            b.set_mass_and_inertia(bc["mass"], sapien.Pose(), [I, I, I])
            b.initial_pose = sapien.Pose(p=[-0.4, 0.4 + 0.0 * i, bc["radius"]])
            b.set_scene_idxs([i])
            balls.append(b.build(name=f"ball_{i}"))
        self.ball = Actor.merge(balls, name="ball")
        for body in self.ball._bodies:
            body.linear_damping = bc["linear_damping"]
            body.angular_damping = bc["angular_damping"]
            body.max_depenetration_velocity = TASK["sim"]["max_depenetration_velocity"]

        self.tool = None
        if self.tool_id:
            d = TOOLS / self.tool_id
            b = self.scene.create_actor_builder()
            m = sapien.pysapien.physx.PhysxMaterial(**TOOL_MATERIAL)
            for f in sorted(d.glob("collision_*.obj")):
                b.add_convex_collision_from_file(str(f), material=m, density=self.tool_meta["density"])
            color = {"027_skillet": [0.15, 0.15, 0.17, 1], "029_plate": [0.92, 0.9, 0.85, 1],
                     "033_spatula": [0.1, 0.1, 0.1, 1]}[self.tool_id]
            b.add_visual_from_file(str(d / "visual.obj"), material=sapien.render.RenderMaterial(base_color=color))
            b.initial_pose = sapien.Pose(p=[0.0, -1.2, 0.3])
            self.tool = b.build(name="tool")
            for body in self.tool._bodies:
                body.max_depenetration_velocity = TASK["sim"]["max_depenetration_velocity"]
            fr = self.tool_meta["functional_region"]
            self.fr_c = torch.tensor(fr["center"], dtype=torch.float32)
            self.fr_n = torch.tensor(fr["normal"], dtype=torch.float32)

    def _after_reconfigure(self, options):
        n = self.num_envs
        z = lambda dt=torch.float32: torch.zeros(n, device=self.device, dtype=dt)
        self.stable_count, self.no_contact = z(torch.int32), z(torch.int32)
        self.peak_h, self.h_sup_max, self.prev_goal, self.prev_h = z(), z(), z(), z()
        self.slip_t_max, self.slip_r_max = z(), z()
        self.crossed, self.dropped, self.out, self.boom = z(torch.bool), z(torch.bool), z(torch.bool), z(torch.bool)
        self.ball_mu = self.ball_mu.to(self.device)
        self.fr_c = self.fr_c.to(self.device) if self.tool is not None else None
        self.fr_n = self.fr_n.to(self.device) if self.tool is not None else None
        g = self.grasp or dict(T_tcp_tool=[0, 0, 0, 1, 0, 0, 0])
        self.T_tcp_tool = Pose.create_from_pq(torch.tensor(g["T_tcp_tool"][:3]), torch.tensor(g["T_tcp_tool"][3:]))
        self._in_step = False
        self._failed_prev = z(torch.bool)

    # ------------------------------------------------------------------ episode
    def _initialize_episode(self, env_idx: torch.Tensor, options: dict):
        with torch.device(self.device):
            b = len(env_idx)
            bc = TASK["ball"]
            xy = torch.as_tensor(self._batched_episode_rng[env_idx].uniform(-bc["start_xy_noise"], bc["start_xy_noise"], size=(2,)),
                                 dtype=torch.float32).reshape(b, 2)
            p = torch.zeros(b, 3)
            p[:, 0] = TASK["step"]["x_edge"] - bc["radius"] - bc["start_gap"] + xy[:, 0]
            p[:, 1] = bc["start_y"] + xy[:, 1]
            p[:, 2] = bc["radius"]
            if self.ball_away:
                p[:, 0], p[:, 1] = -1.0, 1.0
            q = torch.tensor([1.0, 0, 0, 0]).repeat(b, 1)
            self.ball.set_pose(Pose.create_from_pq(p, q))
            self.ball.set_linear_velocity(torch.zeros(b, 3))
            self.ball.set_angular_velocity(torch.zeros(b, 3))

            qpos = torch.as_tensor(self.grasp["qpos"] if self.grasp is not None else self.start_qpos, dtype=torch.float32)
            self.agent.reset(qpos.repeat(b, 1))
            if self.tool is not None:
                tp = torch.as_tensor(self.grasp["tool_pose"] if self.grasp is not None else [0.0, -1.2, 0.3, 1, 0, 0, 0],
                                     dtype=torch.float32)
                self.tool.set_pose(Pose.create_from_pq(tp[:3].repeat(b, 1), tp[3:].repeat(b, 1)))
                self.tool.set_linear_velocity(torch.zeros(b, 3))
                self.tool.set_angular_velocity(torch.zeros(b, 3))

            for name in ("stable_count", "no_contact"):
                getattr(self, name)[env_idx] = 0
            for name in ("peak_h", "h_sup_max", "slip_t_max", "slip_r_max"):
                getattr(self, name)[env_idx] = 0.0
            for name in ("crossed", "dropped", "out", "boom", "_failed_prev"):
                getattr(self, name)[env_idx] = False
            self.prev_goal[env_idx] = R.phi_goal(p, self.geom)
            self.prev_h[env_idx] = R.phi_height(p, self.geom)

    def step(self, action):
        self._in_step = True
        try:
            return super().step(action)
        finally:
            self._in_step = False

    # ------------------------------------------------------------------ measurements
    def _force(self, a, b) -> torch.Tensor:
        """Contact force exerted ON actor/link `a` BY `b` (N), from the last physics substep (sign verified in gates.py E4)."""
        return self.scene.get_pairwise_contact_forces(a, b)

    def _measure(self) -> dict:
        ball = self.ball
        lm = self.agent.robot.links_map
        f_step = self._force(ball, self.step_actor)
        f_ground = self._force(ball, self.ground)
        f_grip = sum(self._force(ball, lm[n]) for n in GRIP_LINKS) + self._force(ball, lm["link7"])
        zeros3 = torch.zeros_like(f_step)
        m = dict(p=ball.pose.p, q=ball.pose.q, v=ball.linear_velocity, w=ball.angular_velocity, f_step=f_step,
                 f_ground=f_ground, f_grip=f_grip, f_tool=zeros3, f_tl=zeros3[:, 0], f_tr=zeros3[:, 0])
        arm_f = self.agent.robot.get_net_contact_forces(ARM_LINKS)
        m["arm_force"] = torch.linalg.norm(arm_f, dim=-1).max(dim=-1).values
        if self.tool is not None:
            m["f_tool"] = self._force(ball, self.tool)
            m["f_tl"] = torch.linalg.norm(self._force(self.tool, lm["left_finger"]), dim=-1)
            m["f_tr"] = torch.linalg.norm(self._force(self.tool, lm["right_finger"]), dim=-1)
            T_rel = self.agent.tcp.pose.inv() * self.tool.pose          # tool pose in the TCP frame
            dp = torch.linalg.norm(T_rel.p - self.T_tcp_tool.p.to(self.device), dim=-1)
            dq = (T_rel.q * self.T_tcp_tool.q.to(self.device)).sum(-1).abs().clamp(max=1.0)
            m["slip_t"], m["slip_r"] = dp, 2 * torch.arccos(dq)
            T_tb = self.tool.pose.inv() * ball.pose                     # ball center in the tool frame
            m["ball_in_tool"] = T_tb.p
            rot = self.tool.pose.to_transformation_matrix()[:, :3, :3]
            m["fr_c_w"] = self.tool.pose.p + (rot @ self.fr_c)
            m["fr_n_w"] = rot @ self.fr_n
            m["tool_v"] = self.tool.linear_velocity
        return m

    def _functional_support(self, m: dict) -> torch.Tensor:
        """Supported-lift gate for the affordance term: measured upward force on the ball from the designated
        functional contact (tool region / gripper) plus a geometric gate on where the ball sits relative to it."""
        mg = self.m_ball * R.G
        fr = self.tool_meta["functional_region"] if self.tool is not None else None
        if self.tool is None:
            return m["f_grip"][:, 2] >= 0.3 * mg
        up = m["f_tool"][:, 2] >= 0.3 * mg
        rel = m["ball_in_tool"] - self.fr_c
        if fr["kind"] == "disc":
            gate = (torch.linalg.norm(rel[:, :2], dim=-1) <= fr["outer_radius"]) & (rel[:, 2] > 0)
            if self.tool_id == "027_skillet":   # ball stable relative to the pan
                gate &= torch.linalg.norm(m["v"] - m["tool_v"], dim=-1) < 0.3
            if self.tool_id == "029_plate":     # plate not tilted beyond 30 deg
                gate &= m["fr_n_w"][:, 2] >= np.cos(np.deg2rad(30))
        else:                                   # spatula blade: ball over the blade side, above its surface
            gate = (m["ball_in_tool"][:, 0] >= fr["x_min"]) & ((rel * self.fr_n).sum(-1) > 0)
        return up & gate

    def evaluate(self) -> dict:
        m = self._measure()
        self._m = m
        g, R_ = self.geom, self.R_ball
        lc = R.landed_now(m["p"], m["v"], m["w"], m["f_step"], m["f_tool"], m["f_grip"], g, self.succ, self.m_ball)
        h = m["p"][:, 2] - R_
        over = lc["c1_over"] & (h >= g.H - self.succ["z_tol"])
        jam = (m["p"][:, 0] < g.x_edge - R_ + 0.01) & (m["f_step"][:, 0].abs() > 1.0) & (h < g.H - self.succ["z_tol"])
        p = m["p"]
        boom = (torch.linalg.norm(m["v"], dim=-1) > TASK["sim"]["explosion_speed"]) | (torch.linalg.norm(m["w"], dim=-1) > 60.0)
        out = (p[:, 1].abs() > 0.8) | (p[:, 0] < -0.9) | (p[:, 0] > g.x_edge + TASK["step"]["depth"] + 0.1) | (p[:, 2] < 0.5 * R_)
        drop = torch.zeros_like(out)
        if self.tool is not None:
            lost = (m["f_tl"] < 0.5) & (m["f_tr"] < 0.5)
            drop = (m["slip_t"] > 0.05) | (m["slip_r"] > np.deg2rad(30))
        if self._in_step:  # trackers advance exactly once per control step (not on partial resets)
            self.stable_count = torch.where(lc["landed"], self.stable_count + 1, torch.zeros_like(self.stable_count))
            self.peak_h = torch.maximum(self.peak_h, h)
            self.crossed |= over
            self.out |= out
            self.boom |= boom
            if self.tool is not None:
                self.no_contact = torch.where(lost, self.no_contact + 1, torch.zeros_like(self.no_contact))
                self.dropped |= drop | (self.no_contact >= 5)
                self.slip_t_max = torch.maximum(self.slip_t_max, m["slip_t"])
                self.slip_r_max = torch.maximum(self.slip_r_max, m["slip_r"])
        success = self.stable_count >= self.hold_steps
        fail = (self.dropped | self.out | self.boom) & ~success
        info = dict(success=success, fail=fail, landed=lc["landed"], h=h, peak_h=self.peak_h.clone(), crossed=self.crossed.clone(),
                    jam=jam, tool_dropped=self.dropped.clone(), ball_out=self.out.clone(), physics_violation=self.boom.clone(), stable_count=self.stable_count.clone(),
                    slip_t_max=self.slip_t_max.clone(), slip_r_max=self.slip_r_max.clone(),
                    f_step_z=m["f_step"][:, 2], f_tool_n=torch.linalg.norm(m["f_tool"], dim=-1),
                    f_grip_n=torch.linalg.norm(m["f_grip"], dim=-1), arm_force=m["arm_force"],
                    ball_x=p[:, 0], ball_y=p[:, 1], ball_z=p[:, 2])
        for k in ("c1_over", "c2_level", "c3_still", "c4_platform", "c5_free"):
            info[k] = lc[k]
        return info

    # ------------------------------------------------------------------ observations
    def _get_obs_extra(self, info: dict):
        m = self._m
        n = self.num_envs
        tcp = self.agent.tcp
        tgt = torch.tensor(self.geom.target, device=self.device).expand(n, 3)
        consts = torch.tensor([self.geom.x_edge, self.geom.H, self.R_ball, TASK["step"]["depth"], TASK["step"]["width"]],
                              device=self.device).expand(n, 5)
        obs = dict(
            tcp_pose=tcp.pose.raw_pose, tcp_vel=torch.cat([tcp.linear_velocity, tcp.angular_velocity], -1),
            ball_pose=torch.cat([m["p"], m["q"]], -1), ball_vel=torch.cat([m["v"], m["w"]], -1),
            ball_to_tcp=tcp.pose.p - m["p"], scene=consts, target=tgt, ball_to_target=tgt - m["p"],
            wall_gap=(self.geom.x_edge - self.R_ball - m["p"][:, 0]).unsqueeze(-1),
            path_d=R.path_distance(m["p"], self.geom).unsqueeze(-1),
            f_ball=torch.cat([m["f_tool"], m["f_grip"], m["f_step"], m["f_ground"]], -1) / 10.0,
        )
        if self.tool is not None:
            T_rel = tcp.pose.inv() * self.tool.pose
            obs.update(tool_flag=torch.ones(n, 1, device=self.device), tool_pose=self.tool.pose.raw_pose,
                       tool_vel=torch.cat([self.tool.linear_velocity, self.tool.angular_velocity], -1),
                       tool_in_tcp=T_rel.raw_pose, region=torch.cat([m["fr_c_w"], m["fr_n_w"], m["p"] - m["fr_c_w"]], -1),
                       f_jaw_tool=torch.stack([m["f_tl"], m["f_tr"]], -1) / 10.0)
        else:
            z = lambda k: torch.zeros(n, k, device=self.device)
            obs.update(tool_flag=z(1), tool_pose=z(7), tool_vel=z(6), tool_in_tcp=z(7), region=z(9), f_jaw_tool=z(2))
        return obs

    # ------------------------------------------------------------------ reward
    def reward_terms(self, info: dict, action: torch.Tensor) -> dict:
        m, g = self._m, self.geom
        phi_g, phi_h = R.phi_goal(m["p"], g), R.phi_height(m["p"], g)
        goal = R.pbrs(phi_g, self.prev_goal, self.gamma)
        lift = R.pbrs(phi_h, self.prev_h, self.gamma)
        self.prev_goal, self.prev_h = phi_g, phi_h
        sup = self._functional_support(m)
        h_sup = torch.where(sup, phi_h, torch.zeros_like(phi_h))
        contact = (h_sup - self.h_sup_max).clamp(min=0.0)
        self.h_sup_max = torch.maximum(self.h_sup_max, h_sup)
        slam = torch.maximum(torch.linalg.norm(m["f_tool"], dim=-1), torch.linalg.norm(m["f_grip"], dim=-1)) > 60.0
        collision = ((m["arm_force"] > 10.0) | slam).float()
        newly_failed = info["fail"] & ~self._failed_prev
        a = action if isinstance(action, torch.Tensor) else torch.as_tensor(action, device=self.device)
        return dict(goal=goal, lift=lift, contact=contact, support=sup.float(),
                    success=(self.stable_count == self.hold_steps).float(), collision=collision,
                    drop=newly_failed.float(), action=(a[:, :6] ** 2).sum(-1))

    def compute_dense_reward(self, obs, action, info):
        terms = self.reward_terms(info, action)
        self._failed_prev = info["fail"].clone()
        r = R.total_reward(terms, self.w)
        for k, v in terms.items():
            info[f"r_{k}"] = v
        return r

    def compute_normalized_dense_reward(self, obs, action, info):
        return self.compute_dense_reward(obs, action, info)
