"""xArm7 + UFACTORY xArm Gripper (G1) as a ManiSkill agent (ported from the ccom-dev branch; docs/decisions.md D-02).

URDF: ``assets/robots/xarm7_xarm_gripper/xarm7_xarm_gripper.urdf`` (built on the ccom-dev branch by scripts/build_xarm7_gripper_urdf.py).
The gripper is a parallelogram linkage. Following ManiSkill's ``xarm6_robotiq`` agent:
  * the two outer knuckles are driven by one mimic PD controller (1 action dim),
  * fingers and inner knuckles are passive joints,
  * each loop is closed with a SAPIEN drive between the inner-knuckle tip and the finger pin.

Loop-closure anchors (from the xacro geometry, at q = 0):
  left  inner-knuckle tip in inner-knuckle frame = (0,  0.035465, 0.042039); same point in finger frame = (0, -0.015, 0.015)
  right inner-knuckle tip in inner-knuckle frame = (0, -0.035465, 0.042039); same point in finger frame = (0,  0.015, 0.015)
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path

import numpy as np
import sapien
import torch

from mani_skill.agents.base_agent import BaseAgent, Keyframe
from mani_skill.agents.controllers import (PassiveControllerConfig, PDEEPoseControllerConfig,
                                           PDJointPosControllerConfig, PDJointPosMimicControllerConfig,
                                           deepcopy_dict)
from mani_skill.agents.registration import register_agent
from mani_skill.utils import sapien_utils

REPO = Path(__file__).resolve().parents[3]
URDF = REPO / "assets" / "robots" / "xarm7_xarm_gripper" / "xarm7_xarm_gripper.urdf"

ARM_JOINTS = [f"joint{i}" for i in range(1, 8)]
ACTIVE_FINGER_JOINTS = ["drive_joint", "right_outer_knuckle_joint"]
PASSIVE_FINGER_JOINTS = ["left_finger_joint", "right_finger_joint", "left_inner_knuckle_joint",
                         "right_inner_knuckle_joint"]
GRIPPER_LINKS = ["xarm_gripper_base_link", "left_outer_knuckle", "left_finger", "left_inner_knuckle",
                 "right_outer_knuckle", "right_finger", "right_inner_knuckle", "link7"]
GRIPPER_OPEN = 0.0  # drive_joint value (rad); 0.85 = fully closed
GRIPPER_CLOSED = 0.85
GRIPPER_MAX_WIDTH_M = 0.085

# arm "ready" pose: gripper pointing down in front of the base
READY_ARM_QPOS = np.array([0.0, -0.4, 0.0, 0.6, 0.0, 1.0, 0.0])


@register_agent()
class XArm7XArmGripper(BaseAgent):
    uid = "xarm7_xarm_gripper"
    urdf_path = str(URDF)
    urdf_config = dict(
        _materials=dict(gripper=dict(static_friction=2.0, dynamic_friction=2.0, restitution=0.0)),
        link=dict(
            left_finger=dict(material="gripper", patch_radius=0.1, min_patch_radius=0.1),
            right_finger=dict(material="gripper", patch_radius=0.1, min_patch_radius=0.1),
        ),
    )
    keyframes = dict(rest=Keyframe(qpos=np.zeros(13), pose=sapien.Pose()))

    arm_stiffness = 1e4
    arm_damping = 1e3
    arm_friction = 0.1
    arm_force_limit = 100.0

    gripper_stiffness = 1e3
    gripper_damping = 1e2
    gripper_force_limit = 4.0  # N*m on the outer knuckle (~70 N/finger at 55 mm); needed vs torsional slip of the headset
    gripper_friction = 0.05
    ee_link_name = "tcp"

    @property
    def _controller_configs(self):
        arm_pd_joint_pos = PDJointPosControllerConfig(
            ARM_JOINTS, lower=None, upper=None, stiffness=self.arm_stiffness, damping=self.arm_damping,
            force_limit=self.arm_force_limit, friction=self.arm_friction, normalize_action=False)
        arm_pd_joint_delta_pos = PDJointPosControllerConfig(
            ARM_JOINTS, lower=-0.1, upper=0.1, stiffness=self.arm_stiffness, damping=self.arm_damping,
            force_limit=self.arm_force_limit, friction=self.arm_friction, use_delta=True)
        arm_pd_ee_delta_pose = PDEEPoseControllerConfig(
            joint_names=ARM_JOINTS, pos_lower=-0.1, pos_upper=0.1, rot_lower=-0.1, rot_upper=0.1,
            stiffness=self.arm_stiffness, damping=self.arm_damping, force_limit=self.arm_force_limit,
            friction=self.arm_friction, ee_link=self.ee_link_name, urdf_path=self.urdf_path)

        passive = PassiveControllerConfig(joint_names=PASSIVE_FINGER_JOINTS, damping=0, friction=0)
        mimic = dict(right_outer_knuckle_joint=dict(joint="drive_joint", multiplier=1.0, offset=0.0))
        gripper_pos = PDJointPosMimicControllerConfig(
            ACTIVE_FINGER_JOINTS, lower=None, upper=None, stiffness=self.gripper_stiffness,
            damping=self.gripper_damping, force_limit=self.gripper_force_limit, friction=self.gripper_friction,
            normalize_action=False, mimic=mimic)

        configs = dict(
            pd_joint_pos=dict(arm=arm_pd_joint_pos, gripper_active=gripper_pos, gripper_passive=passive),
            pd_joint_delta_pos=dict(arm=arm_pd_joint_delta_pos, gripper_active=gripper_pos,
                                    gripper_passive=passive),
            pd_ee_delta_pose=dict(arm=arm_pd_ee_delta_pose, gripper_active=gripper_pos, gripper_passive=passive),
        )
        return deepcopy_dict(configs)

    def _after_loading_articulation(self):
        for side, p_knuckle, p_finger in (
            ("left", [0.0, 0.035465, 0.042039], [0.0, -0.015, 0.015]),
            ("right", [0.0, -0.035465, 0.042039], [0.0, 0.015, 0.015]),
        ):
            inner = self.robot.links_map[f"{side}_inner_knuckle"]
            finger = self.robot.links_map[f"{side}_finger"]
            drive = self.scene.create_drive(inner, sapien.Pose(p_knuckle), finger, sapien.Pose(p_finger))
            drive.set_limit_x(0, 0)
            drive.set_limit_y(0, 0)
            drive.set_limit_z(0, 0)
        # disable gripper-internal collisions (the linkage overlaps by design)
        for name in GRIPPER_LINKS:
            self.robot.links_map[name].set_collision_group_bit(group=2, bit_idx=31, bit=1)

    def _after_init(self):
        self.finger1_link = sapien_utils.get_obj_by_name(self.robot.get_links(), "left_finger")
        self.finger2_link = sapien_utils.get_obj_by_name(self.robot.get_links(), "right_finger")
        self.tcp = sapien_utils.get_obj_by_name(self.robot.get_links(), self.ee_link_name)

    # --- helpers -------------------------------------------------------------------------------------

    def joint_index(self, names: list[str]) -> list[int]:
        active = [j.name for j in self.robot.get_active_joints()]
        return [active.index(n) for n in names]

    def qpos_from(self, arm_qpos, gripper: float = GRIPPER_OPEN) -> torch.Tensor:
        """Full qpos vector (active-joint order) for an arm configuration and gripper opening."""
        q = torch.zeros(self.robot.max_dof)
        q[self.joint_index(ARM_JOINTS)] = torch.as_tensor(np.asarray(arm_qpos), dtype=torch.float32)
        for n in ACTIVE_FINGER_JOINTS + PASSIVE_FINGER_JOINTS:
            q[self.joint_index([n])] = gripper
        return q

    def finger_gap_m(self) -> float:
        """Distance between the two finger links' origins projected on the gripper's y axis (opening proxy)."""
        T = self.robot.links_map["xarm_gripper_base_link"].pose.to_transformation_matrix()[0]
        y = T[:3, 1]
        pl = self.finger1_link.pose.p[0]
        pr = self.finger2_link.pose.p[0]
        return float(torch.dot(pl - pr, y))

    def is_grasping(self, obj, min_force: float = 0.5) -> torch.Tensor:
        lf = torch.linalg.norm(self.scene.get_pairwise_contact_forces(self.finger1_link, obj), axis=1)
        rf = torch.linalg.norm(self.scene.get_pairwise_contact_forces(self.finger2_link, obj), axis=1)
        return torch.logical_and(lf >= min_force, rf >= min_force)

    @property
    def tcp_pose(self):
        return self.tcp.pose
