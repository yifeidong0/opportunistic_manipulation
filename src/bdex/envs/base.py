"""Generic ManiSkill environment for object-as-effector tasks.

A task supplies a `SceneSpec` (pure geometry: static fixtures, the dynamic target B, a tool inventory, cameras). The
environment builds it with real collision shapes, the Panda arm (parallel jaw), and nothing else: no joints between
B and fixtures, no invisible forces, no state changes conditioned on progress. Success predicates live in the task
module and only read measured state.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import sapien
import torch

from mani_skill.envs.sapien_env import BaseEnv
from mani_skill.sensors.camera import CameraConfig
from mani_skill.utils import sapien_utils
from mani_skill.utils.scene_builder.table import TableSceneBuilder
from mani_skill.utils.structs.types import SceneConfig, SimConfig

import bdex.robots.xarm7_gripper  # noqa: F401  (registers the agent)
from bdex.geometry import Compound

ROBOT_BASE = (-0.615, 0.0, 0.0)
READY_ARM = np.array([0.0, -0.4, 0.0, 0.6, 0.0, 1.0, 0.0])  # gripper pointing down in front of the base
PARK_X = 0.40          # tools not in use lie in a row behind the task area (the inventory), handle along x


@dataclass
class Part:
    name: str
    shape: Compound
    pose: tuple            # (p, q) world pose of the part frame
    color: tuple = (0.6, 0.6, 0.6, 1.0)
    friction: float = 0.5
    density: float = 700.0


@dataclass
class SceneSpec:
    task: str
    fixtures: list[Part]
    target: Part
    tools: list            # list[bdex.assets.tools.Tool]
    goal: dict = field(default_factory=dict)          # task-specific measured-state goal parameters
    cameras: list = field(default_factory=list)       # list of (name, eye, look_at)
    params: dict = field(default_factory=dict)


def _material(scene, mu):
    return sapien.pysapien.physx.PhysxMaterial(static_friction=mu, dynamic_friction=mu, restitution=0.0)


def build_part(scene, part: Part, kind: str, extra_color=None):
    b = scene.create_actor_builder()
    mat = _material(scene, part.friction)
    col = sapien.render.RenderMaterial(base_color=list(extra_color or part.color))
    for bx in part.shape.boxes:
        pose = sapien.Pose(p=list(bx.pos), q=list(bx.quat))
        if kind == "static":
            b.add_box_collision(pose=pose, half_size=list(bx.half), material=mat)
        else:
            b.add_box_collision(pose=pose, half_size=list(bx.half), material=mat, density=part.density)
        b.add_box_visual(pose=pose, half_size=list(bx.half), material=col)
    b.initial_pose = sapien.Pose(p=list(part.pose[0]), q=list(part.pose[1]))
    return b.build_static(name=part.name) if kind == "static" else b.build(name=part.name)


TOOL_COLORS = [(0.85, 0.45, 0.15, 1), (0.2, 0.55, 0.85, 1), (0.3, 0.7, 0.35, 1), (0.75, 0.3, 0.6, 1),
               (0.9, 0.75, 0.2, 1), (0.45, 0.45, 0.8, 1), (0.6, 0.35, 0.25, 1), (0.35, 0.65, 0.65, 1)]


def park_pose(i: int, tool=None):
    """Inventory slot i: behind the task area, handle along x."""
    lo_z = tool.shape.aabb()[0][2] if tool is not None else -0.01
    return np.array([PARK_X, -0.36 + 0.07 * i, -lo_z + 0.002]), np.array([1.0, 0, 0, 0])


class EffectorEnv(BaseEnv):
    SUPPORTED_ROBOTS = ["xarm7_xarm_gripper"]
    SUPPORTED_REWARD_MODES = ["none", "sparse"]

    def __init__(self, *args, spec: SceneSpec, robot_uids="xarm7_xarm_gripper", **kwargs):
        self.sspec = spec
        super().__init__(*args, robot_uids=robot_uids, **kwargs)

    @property
    def _default_sim_config(self):
        return SimConfig(sim_freq=500, control_freq=20,
                         scene_config=SceneConfig(solver_position_iterations=50, solver_velocity_iterations=4))

    @property
    def _default_sensor_configs(self):
        return []

    @property
    def _default_human_render_camera_configs(self):
        cams = self.sspec.cameras or [("main", (0.35, -0.45, 0.45), (0.0, 0.05, 0.02))]
        w, h = self.sspec.params.get("cam_size", (640, 400))
        fov = self.sspec.params.get("cam_fov", 0.9)
        return [CameraConfig(n, sapien_utils.look_at(list(e), list(t)), w, h, fov, 0.01, 10) for n, e, t in cams]

    def _load_agent(self, options: dict):
        super()._load_agent(options, sapien.Pose(p=list(ROBOT_BASE)))

    def _load_scene(self, options: dict):
        self.table_scene = TableSceneBuilder(self, robot_init_qpos_noise=0.0)
        self.table_scene.build()
        self.fixtures = {f.name: build_part(self.scene, f, "static") for f in self.sspec.fixtures}
        self.target = build_part(self.scene, self.sspec.target, "dynamic")
        self.tools = {}
        for i, t in enumerate(self.sspec.tools):
            p, q = park_pose(i, t)
            part = Part(t.tool_id, t.shape, (p, q), TOOL_COLORS[i % len(TOOL_COLORS)], t.friction, t.density)
            self.tools[t.tool_id] = build_part(self.scene, part, "dynamic")

    def _initialize_episode(self, env_idx: torch.Tensor, options: dict):
        self.table_scene.initialize(env_idx)
        self.agent.robot.set_qpos(self.agent.qpos_from(READY_ARM)[None])
        self.agent.robot.set_pose(sapien.Pose(p=list(ROBOT_BASE)))
        p, q = self.sspec.target.pose
        self.target.set_pose(sapien.Pose(p=list(p), q=list(q)))
        for i, t in enumerate(self.sspec.tools):
            pp, qq = park_pose(i, t)
            self.tools[t.tool_id].set_pose(sapien.Pose(p=list(pp), q=list(qq)))

    def evaluate(self):
        return dict(success=torch.zeros(1, dtype=torch.bool))

    def _get_obs_extra(self, info):
        return dict()


def make_env(spec: SceneSpec, render: bool = True):
    import gymnasium as gym

    from mani_skill.utils.registration import REGISTERED_ENVS, register_env

    if "BDexEffector-v0" not in REGISTERED_ENVS:
        register_env("BDexEffector-v0", max_episode_steps=100000)(EffectorEnv)
    return gym.make("BDexEffector-v0", spec=spec, obs_mode="state", control_mode="pd_joint_pos", sim_backend="physx_cpu",
                    render_backend="cpu", render_mode="rgb_array" if render else None, reward_mode="none")
