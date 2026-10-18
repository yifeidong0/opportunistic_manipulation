"""Cartesian execution with a grasped tool on the xArm7 + UFACTORY gripper (pd_joint_pos + CLIK IK), with telemetry.

Tool acquisition is abstracted by a *tool changer* (decisions D-03): between stages the held tool is returned to
its inventory slot and the next tool is placed between the open jaws at the selected grasp, the jaws close and the
grasp settles physically before anything touches B. B itself is never moved by anything but contact.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import sapien
import torch

from bdex.envs.base import park_pose
from bdex.geometry import T, T_pq, inv, mat_to_quat, quat_to_mat

GRIP_OPEN, GRIP_CLOSED = 0.0, 0.85     # xArm Gripper drive_joint target (rad)


def _pose_to_T(pose) -> np.ndarray:
    p = pose.p.reshape(-1)[:3]
    q = pose.q.reshape(-1)[:4]
    p = p.numpy() if hasattr(p, "numpy") else np.asarray(p)
    q = q.numpy() if hasattr(q, "numpy") else np.asarray(q)
    return T(p, q)


def slerp(q0, q1, t):
    d = float(np.dot(q0, q1))
    if d < 0:
        q1, d = -q1, -d
    if d > 0.9995:
        q = q0 + t * (q1 - q0)
        return q / np.linalg.norm(q)
    th = np.arccos(d)
    return (np.sin((1 - t) * th) * q0 + np.sin(t * th) * q1) / np.sin(th)


@dataclass
class Log:
    t: list = field(default_factory=list)
    target_pose: list = field(default_factory=list)       # B (x, y, z, qw, qx, qy, qz)
    tool_in_tcp: list = field(default_factory=list)       # held tool pose in TCP frame (x, y, z, yaw-ish drift)
    f_tool_target: list = field(default_factory=list)     # |contact force| tool <-> B (N)
    f_tool_fixture: list = field(default_factory=list)    # max |contact force| tool <-> any fixture
    f_robot_target: list = field(default_factory=list)    # robot links <-> B (bare-gripper contact)
    f_robot_fixture: list = field(default_factory=list)
    fixture_hit: list = field(default_factory=list)       # name of the fixture with the largest tool contact force
    f_B_fixture: list = field(default_factory=list)       # max |contact force| B <-> any fixture (jamming)
    phase: list = field(default_factory=list)
    ik_fail: int = 0
    frames: list = field(default_factory=list)


class Executor:
    def __init__(self, env, record_every: int = 0, camera: str | None = None):
        self.env = env
        self.u = env.unwrapped
        self.robot = self.u.agent.robot
        art = self.robot._objs[0]
        self.pin = art.create_pinocchio_model()
        tcp_obj = self.u.agent.tcp._objs[0]
        self.tcp_idx = [l for l in art.links].index(tcp_obj)
        self.T_world_root = _pose_to_T(self.robot.pose)
        self.qmask = np.array([1] * 7 + [0] * (len(self.qpos()) - 7), dtype=np.int32)
        self.held: str | None = None
        self.bare = False
        self.T_tcp_tool: np.ndarray | None = None
        self.grip = GRIP_OPEN
        self.log = Log()
        self.record_every = record_every
        self.camera = camera
        self.step_i = 0
        self.phase = "init"
        self.links = list(self.robot.links)
        self.lim = np.array([[-6.28, 6.28], [-2.059, 2.0944], [-6.28, 6.28], [-0.19198, 3.927], [-6.28, 6.28],
                             [-1.69297, 3.1416], [-6.28, 6.28]])

    # ---------------------------------------------------------------- state
    def qpos(self) -> np.ndarray:
        return self.robot.get_qpos()[0].numpy().astype(np.float64)

    def tcp(self) -> np.ndarray:
        return _pose_to_T(self.u.agent.tcp.pose)

    def target_T(self) -> np.ndarray:
        return _pose_to_T(self.u.target.pose)

    def tool_T(self, tid: str) -> np.ndarray:
        return _pose_to_T(self.u.tools[tid].pose)

    # ---------------------------------------------------------------- IK
    def ik(self, T_world_tcp: np.ndarray, q_seed: np.ndarray | None = None) -> np.ndarray | None:
        q_seed = self.qpos() if q_seed is None else q_seed
        M = inv(self.T_world_root) @ T_world_tcp
        p, q = T_pq(M)
        sol, ok, err = self.pin.compute_inverse_kinematics(self.tcp_idx, sapien.Pose(p=p, q=q), initial_qpos=q_seed,
                                                           active_qmask=self.qmask, max_iterations=200)
        if not ok:
            return None
        sol = np.asarray(sol)[:7]
        if np.any(sol < self.lim[:, 0] - 1e-3) or np.any(sol > self.lim[:, 1] + 1e-3):
            return None
        return sol

    # ---------------------------------------------------------------- stepping
    def _forces(self, a, bs) -> float:
        best = 0.0
        for b in bs:
            f = self.u.scene.get_pairwise_contact_forces(a, b)
            best = max(best, float(torch.linalg.norm(f.reshape(-1, 3), dim=-1).max()))
        return best

    def _step(self, q_arm: np.ndarray):
        act = np.concatenate([q_arm, [self.grip]]).astype(np.float32)
        self.env.step(act)
        self.step_i += 1
        L = self.log
        L.t.append(self.step_i)
        L.phase.append(self.phase)
        tp = self.target_T()
        p, q = T_pq(tp)
        L.target_pose.append(np.concatenate([p, q]).round(5).tolist())
        fix = list(self.u.fixtures.values())
        if self.held:
            tool = self.u.tools[self.held]
            Mt = inv(self.tcp()) @ self.tool_T(self.held)
            L.tool_in_tcp.append(np.concatenate([Mt[:3, 3], mat_to_quat(Mt[:3, :3])]).round(5).tolist())
            L.f_tool_target.append(self._forces(tool, [self.u.target]))
            ff = {n: self._forces(tool, [a]) for n, a in self.u.fixtures.items()}
            nm = max(ff, key=ff.get)
            L.f_tool_fixture.append(ff[nm])
            L.fixture_hit.append(nm if ff[nm] > 1.0 else "")
        else:
            L.tool_in_tcp.append(None)
            L.f_tool_target.append(0.0)
            L.f_tool_fixture.append(0.0)
            L.fixture_hit.append("")
        L.f_B_fixture.append(self._forces(self.u.target, fix))
        L.f_robot_target.append(self._forces(self.u.target, self.links))
        L.f_robot_fixture.append(0.0)
        if self.record_every and self.step_i % self.record_every == 0:
            img = self.env.render()
            img = img[0].numpy() if hasattr(img, "numpy") else np.asarray(img)[0]
            L.frames.append(img.astype(np.uint8))

    def hold(self, n: int = 5):
        q = self.qpos()[:7]
        for _ in range(n):
            self._step(q)

    def move(self, T_goal: np.ndarray, speed: float = 0.15, rot_speed: float = 1.5, phase: str = "move",
             settle: int = 2) -> bool:
        """Straight-line TCP motion (position lerp + slerp) at `speed` m/s; IK per control step seeded by the
        previous solution. Returns False if IK fails anywhere on the path (the robot then stops)."""
        self.phase = phase
        T0 = self.tcp()
        p0, q0 = T_pq(T0)
        p1, q1 = T_pq(T_goal)
        dt = 1.0 / self.u.control_freq
        dist = np.linalg.norm(p1 - p0)
        ang = 2 * np.arccos(min(1.0, abs(float(np.dot(q0, q1)))))
        n = max(1, int(np.ceil(max(dist / (speed * dt), ang / (rot_speed * dt)))))
        seed = self.qpos()
        for i in range(1, n + 1):
            s = i / n
            Ti = T(p0 + s * (p1 - p0), slerp(q0, q1, s))
            q = self.ik(Ti, seed)
            if q is None:
                self.log.ik_fail += 1
                return False
            seed = np.concatenate([q, seed[7:]])
            self._step(q)
        for _ in range(settle):
            self._step(seed[:7])
        return True

    def reachable(self, T_world_tcp: np.ndarray) -> bool:
        """Kinematic screen used by the planner: IK from the ready configuration (and one perturbed seed)."""
        from bdex.envs.base import READY_ARM
        base = np.concatenate([READY_ARM, np.zeros(len(self.qpos()) - 7)])
        if self.ik(T_world_tcp, base) is not None:
            return True
        b2 = base.copy()
        b2[:7] += np.array([0.3, 0.3, -0.3, 0.3, 0.3, -0.3, 0.3])
        return self.ik(T_world_tcp, b2) is not None

    def ik_multi(self, T_world_tcp: np.ndarray):
        from bdex.envs.base import READY_ARM
        seeds = [self.qpos()]
        base = np.concatenate([READY_ARM, self.qpos()[7:]])
        seeds.append(base)
        rng = np.random.default_rng(0)
        for _ in range(6):
            s = base.copy()
            s[:7] += rng.normal(0, 0.5, 7)
            seeds.append(s)
        best = None
        for sd in seeds:
            q = self.ik(T_world_tcp, sd)
            if q is not None:
                d = np.abs(q - self.qpos()[:7]).max()
                if best is None or d < best[0]:
                    best = (d, q)
        return None if best is None else best[1]

    def move_joint(self, T_goal: np.ndarray, max_joint_speed: float = 1.0, phase: str = "transit", settle: int = 2) -> bool:
        """Free-space move: joint-space interpolation to an IK solution of T_goal (several seeds tried)."""
        self.phase = phase
        qg = self.ik_multi(T_goal)
        if qg is None:
            self.log.ik_fail += 1
            return False
        q0 = self.qpos()[:7]
        n = max(1, int(np.ceil(np.abs(qg - q0).max() / (max_joint_speed / self.u.control_freq))))
        for i in range(1, n + 1):
            self._step(q0 + (qg - q0) * i / n)
        for _ in range(settle):
            self._step(qg)
        return True

    def move_tool(self, T_world_tool: np.ndarray, **kw) -> bool:
        """Move so that the held tool reaches T_world_tool (computed through the grasp transform)."""
        return self.move(T_world_tool @ inv(self.T_tcp_tool), **kw)

    def tool_goal_reachable(self, T_world_tool: np.ndarray) -> bool:
        return self.ik(T_world_tool @ inv(self.T_tcp_tool)) is not None

    # ---------------------------------------------------------------- tool changer
    def take_tool(self, tid: str, T_tcp_tool: np.ndarray, tool_index: int, tool=None, settle: int = 12):
        """Tool changer: place tool `tid` in the open jaws at grasp T_tcp_tool, close, settle physically.
        tid == "bare_gripper": no tool, the closed fingers are the effector."""
        if self.held is not None:
            self.return_tool()
        # canonical wrist configuration before every tool change: a change after a flipped (yaw + 180 deg) grasp
        # otherwise leaves the wrist near a joint limit and the next tool swings in the jaws during transit (D-21)
        from bdex.envs.base import READY_ARM
        self.phase = "tool_change"
        q0 = self.qpos()[:7]
        n = max(1, int(np.ceil(np.abs(READY_ARM - q0).max() / (1.0 / self.u.control_freq))))
        for i in range(1, n + 1):
            self._step(q0 + (READY_ARM - q0) * i / n)
        if tid == "bare_gripper":
            self.phase = "tool_change"
            self.grip = GRIP_CLOSED
            self.hold(10)
            self.held, self.T_tcp_tool, self.bare = None, T_tcp_tool, True
            return
        self.phase = "tool_change"
        actor = self.u.tools[tid]
        self.grip = GRIP_OPEN
        self.hold(4)
        if tool is not None:      # raise the TCP so the new tool's lowest point clears the table and fixtures
            lo = min(float((self.tcp() @ T_tcp_tool @ np.r_[c, 1.0])[2]) for c in tool.shape.corners())
            if lo < 0.12:
                up = self.tcp()
                up[2, 3] += 0.12 - lo
                up[0, 3] = max(up[0, 3], -0.30)
                if not self.move(up, speed=0.3, phase="tool_change"):
                    self.move_joint(up, phase="tool_change")
        Tw = self.tcp() @ T_tcp_tool
        p, q = T_pq(Tw)
        self.grip = GRIP_CLOSED
        for _ in range(16):       # keep the tool in place while the jaws close (no gravity drop)
            actor.set_pose(sapien.Pose(p=p, q=q))
            actor.set_linear_velocity(torch.zeros(1, 3))
            actor.set_angular_velocity(torch.zeros(1, 3))
            self._step(self.qpos()[:7])
        self.held, self.T_tcp_tool = tid, T_tcp_tool
        self.hold(settle)
        self._tool_index = tool_index
        self._tool = tool

    def return_tool(self):
        self.phase = "tool_change"
        if self.held is None:
            self.bare, self.T_tcp_tool = False, None
            self.grip = GRIP_OPEN
            return
        tid = self.held
        self.grip = GRIP_OPEN
        self.hold(4)
        pp, qq = park_pose(self._tool_index, self._tool)
        self.u.tools[tid].set_pose(sapien.Pose(p=list(pp), q=list(qq)))
        self.u.tools[tid].set_linear_velocity(torch.zeros(1, 3))
        self.u.tools[tid].set_angular_velocity(torch.zeros(1, 3))
        self.held, self.T_tcp_tool = None, None
        self.hold(2)

    def release_in_place(self, lift: float = 0.10):
        """Open the jaws and lift the hand straight up, leaving the held tool where it is (used as a prop)."""
        self.phase = "release"
        self.grip = GRIP_OPEN
        self.hold(10)
        left = self.held
        self.held, self.T_tcp_tool = None, None
        self.left_tools = getattr(self, "left_tools", []) + ([left] if left else [])
        up = self.tcp()
        up[2, 3] += lift
        self.move(up, speed=0.05, phase="release") or self.move_joint(up, phase="release")
        self.hold(15)

    def grasp_drift(self) -> float:
        """Translation of the held tool relative to the TCP since it was grasped (m)."""
        if not self.held:
            return 0.0
        Mt = inv(self.tcp()) @ self.tool_T(self.held)
        return float(np.linalg.norm(Mt[:3, 3] - self.T_tcp_tool[:3, 3]))

    def grasp_rot_drift(self) -> float:
        if not self.held:
            return 0.0
        Mt = inv(self.tcp()) @ self.tool_T(self.held)
        R = self.T_tcp_tool[:3, :3].T @ Mt[:3, :3]
        return float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))


def top_down(p, yaw: float = 0.0) -> np.ndarray:
    """TCP pose pointing straight down with jaw-frame yaw (TCP x = world (cos yaw, sin yaw, 0))."""
    c, s = np.cos(yaw), np.sin(yaw)
    M = np.eye(4)
    # columns: tcp x = (c, s, 0), tcp y = (s, -c, 0), tcp z = (0, 0, -1)
    M[:3, :3] = np.array([[c, s, 0.0], [s, -c, 0.0], [0.0, 0.0, -1.0]])
    M[:3, 3] = p
    return M


def tool_pose_world(p, yaw: float) -> np.ndarray:
    """Tool resting-orientation pose (tool z up) at position p with yaw about world z."""
    R = np.array([[np.cos(yaw), -np.sin(yaw), 0], [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1.0]])
    return T(p, mat_to_quat(R))


__all__ = ["Executor", "top_down", "tool_pose_world", "quat_to_mat"]
