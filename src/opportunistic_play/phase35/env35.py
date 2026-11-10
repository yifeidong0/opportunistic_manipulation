"""Phase 3.5: a held tool rigidly attached to the gripper at a declared fixed transform T_GT from episode reset (no physical acquisition).

Conventions (as physical_tool.py): T_AB maps coordinates of frame B into frame A; G = gripper `tcp` link frame, T = tool body (YCB mesh) frame,
W = world; T_WT = T_WG T_GT. Simulator quaternions are wxyz.

Attachment: at reset the arm is at START_QPOS, the tool actor is placed at T_WG(START) T_GT and a SAPIEN drive between the tcp link and the
tool locks all six relative degrees of freedom (limits 0, stiff PD). Collisions between the tool and the gripper links (hand, knuckles, fingers)
are disabled by a shared collision-group-2 bit, so the attachment is the constraint alone (no finger contact, no acquisition, no slip). The
fingers close to the grasp width for display only. Tool-object, tool-table and tool-fixture collisions and the reaction forces through the drive
are preserved. This is an idealized attachment assumption, declared in Phase 3.5. `m["retained"]` is always True; `m["T_GT"]` is the measured
relative pose (drift against the declared transform is monitored by the caller and labelled a physics error above 2 mm / 2 deg).
"""
from __future__ import annotations

import numpy as np
import sapien
import torch
from mani_skill.utils.registration import register_env
from mani_skill.utils.structs.pose import Pose
from scipy.spatial.transform import Rotation as R

from opportunistic_play.envs.cube_scene import START_QPOS
from opportunistic_play.envs.effectors import GRIPPER_MAX_WIDTH
from opportunistic_play.envs.physical_tool import OPlayPhysToolEnv, T_of, pose_of, FINGER_LINKS, KNUCKLE_LINKS

GRIP_LINKS = set(FINGER_LINKS) | set(KNUCKLE_LINKS) | {"xarm_gripper_base_link", "link_tcp", "link_eef", "link7"}
NOCOLL_BIT = 1 << 29
STIFF = (2e6, 2e4)
INERTIA_FLOOR = 1e-3                                                            # attachment v2 (13:45): rotational-inertia floor, kg m^2; v1 (0.0) showed up to tens of degrees of angular drift under impact for slender tools


def _shapes(obj):
    out = []
    for b in getattr(obj, "_bodies", None) or getattr(obj, "_objs", None) or []:
        try:
            out.extend(b.get_collision_shapes())
        except Exception:
            pass
    return out


class OPlayRigidToolEnv(OPlayPhysToolEnv):
    """OPlayPhysToolEnv with attachment='rigid': tool locked to the TCP at T_GT from reset."""

    def __init__(self, *args, T_GT=None, grasp_width=0.02, **kw):
        kw["attachment"] = "rigid"
        self.T_GT_decl = np.eye(4) if T_GT is None else np.asarray(T_GT, float).reshape(4, 4)
        self.grasp_width = float(grasp_width)
        self._mounted = False
        super().__init__(*args, **kw)

    def _load_scene(self, options):
        OPlayPhysToolEnv._load_scene(self, options)
        if INERTIA_FLOOR > 0:                                                    # rotational-inertia floor (kg m^2) on the tool body: conditions the locked drive against impact torques; mass unchanged
            for body in self.tool._bodies:
                I = np.asarray(body.inertia, float) if hasattr(body, "inertia") else None
                if I is not None:
                    body.inertia = np.maximum(I, INERTIA_FLOOR).astype(np.float32)
        self._disable_gripper_collisions()

    def _disable_gripper_collisions(self):
        for s in _shapes(self.tool):
            g = list(s.get_collision_groups()); g[2] |= NOCOLL_BIT; s.set_collision_groups(g)
        for link in self.agent.robot.get_links():
            if link.name in GRIP_LINKS:
                for s in _shapes(link):
                    g = list(s.get_collision_groups()); g[2] |= NOCOLL_BIT; s.set_collision_groups(g)

    def set_grasp(self, T_GT, grasp_width=None):
        """Declare the transform for the next reset (the tool is re-mounted at reset)."""
        self.T_GT_decl = np.asarray(T_GT, float).reshape(4, 4).copy()
        if grasp_width is not None:
            self.grasp_width = float(grasp_width)

    def _initialize_episode(self, env_idx, options):
        super()._initialize_episode(env_idx, options)                            # object start, arm at START_QPOS, drive released, tool on the nest
        self.park_nest()
        with torch.device(self.device):
            tp = self.agent.tcp.pose; T_WG = T_of(tp.p[0].cpu().numpy(), tp.q[0].cpu().numpy()); T_WT = T_WG @ self.T_GT_decl
            p, q = pose_of(T_WT).p, pose_of(T_WT).q
            self.tool.set_pose(Pose.create_from_pq(torch.tensor([list(p)], dtype=torch.float32), torch.tensor([list(q)], dtype=torch.float32)))
            self.tool.set_linear_velocity(torch.zeros(1, 3)); self.tool.set_angular_velocity(torch.zeros(1, 3))
        self.jaw_cmd = float(np.clip(2.0 * (1.0 - self.grasp_width / GRIPPER_MAX_WIDTH) - 1.0, -1.0, 1.0))
        dw = self.scene.create_drive(self.agent.tcp, pose_of(self.T_GT_decl), self.tool, sapien.Pose())
        for d in (getattr(dw, "_objs", None) or [dw]):
            d.set_limit_x(0, 0); d.set_limit_y(0, 0); d.set_limit_z(0, 0); d.set_limit_twist(0, 0); d.set_limit_cone(0, 0)
            for f in (d.set_drive_property_x, d.set_drive_property_y, d.set_drive_property_z, d.set_drive_property_twist, d.set_drive_property_swing):
                f(STIFF[0], STIFF[1], 1e8)
        self.freeze_drive = dw; self.T_GT_frozen = self.T_GT_decl.copy(); self._mounted = True

    def measure(self):
        m = super().measure()
        m["retained"] = True; m["attachment"] = "rigid"
        dT = np.linalg.inv(self.T_GT_decl) @ m["T_GT"]
        m["mount_drift_mm"] = 1000.0 * float(np.linalg.norm(dT[:3, 3])); m["mount_drift_deg"] = float(np.degrees(np.linalg.norm(R.from_matrix(dT[:3, :3]).as_rotvec())))
        return m

    def gripper_tool_contacts(self):
        return [c for c in self.tool_contacts() if c["role"] in ("finger", "hand")]


register_env("OPlayRigidTool-v0", max_episode_steps=10_000)(OPlayRigidToolEnv)


def make_rigid_env(tool, T_GT, grasp_width=0.02, tool_collision="hull", render=False, render_size=(640, 480), cam=None, object_spec=None, fixtures=None, coacd_threshold=0.04, **kw):
    import gymnasium as gym
    from opportunistic_play.envs.cube_scene import robust_ik
    env = gym.make("OPlayRigidTool-v0", tool=tool, T_GT=np.asarray(T_GT, float), grasp_width=grasp_width, tool_collision=tool_collision, object_spec=object_spec, fixtures=fixtures, coacd_threshold=coacd_threshold,
                   num_envs=1, obs_mode="state", control_mode="pd_ee_delta_pose", sim_backend="physx_cpu", render_mode="rgb_array" if render else None, render_backend="sapien_cpu" if render else "none", render_size=render_size, cam=cam, **kw)
    robust_ik(env); return env
