"""xArm7 + UFACTORY xArm Gripper (G1) agent for the basketball-step mini test.

Subclass of the bdex port (src/bdex/robots/xarm7_gripper.py) with three changes, all documented in the README:
  * arm joint force limits are the URDF effort limits (50, 50, 30, 30, 30, 20, 20 N m) instead of 100 N m everywhere;
  * the finger torsional-friction patch radius is 0.015 m (about the pad half-width) instead of 0.1 m;
  * one shared action interface: bounded EE delta pose (3 translation + 3 rotation, normalized to [-1, 1]) plus one
    normalized absolute jaw command (-1 = fully open, +1 = fully closed drive target).
The gripper drive keeps the bdex calibration (4 N m on the outer knuckle, ~70 N per finger at 55 mm). ManiSkill
disables gravity on robot links (gravity-compensation emulation), as in every ManiSkill robot.
"""

from __future__ import annotations

from copy import deepcopy

from mani_skill.agents.controllers import (PassiveControllerConfig, PDEEPoseControllerConfig,
                                           PDJointPosControllerConfig, PDJointPosMimicControllerConfig,
                                           deepcopy_dict)
from mani_skill.agents.registration import register_agent

from bdex.robots.xarm7_gripper import (ACTIVE_FINGER_JOINTS, ARM_JOINTS, GRIPPER_CLOSED, GRIPPER_OPEN,
                                       PASSIVE_FINGER_JOINTS, XArm7XArmGripper)

URDF_EFFORT = [50.0, 50.0, 30.0, 30.0, 30.0, 20.0, 20.0]


@register_agent()
class XArm7BStep(XArm7XArmGripper):
    uid = "xarm7_bstep"
    urdf_config = dict(
        _materials=dict(gripper=dict(static_friction=2.0, dynamic_friction=2.0, restitution=0.0)),
        link=dict(
            left_finger=dict(material="gripper", patch_radius=0.015, min_patch_radius=0.015),
            right_finger=dict(material="gripper", patch_radius=0.015, min_patch_radius=0.015),
        ),
    )
    ee_pos_step = 0.02
    ee_rot_step = 0.08

    @property
    def _controller_configs(self):
        arm_kw = dict(stiffness=self.arm_stiffness, damping=self.arm_damping, force_limit=URDF_EFFORT,
                      friction=self.arm_friction)
        arm_ee = PDEEPoseControllerConfig(
            joint_names=ARM_JOINTS, pos_lower=-self.ee_pos_step, pos_upper=self.ee_pos_step,
            rot_lower=-self.ee_rot_step, rot_upper=self.ee_rot_step, ee_link=self.ee_link_name,
            urdf_path=self.urdf_path, **arm_kw)
        arm_joint = PDJointPosControllerConfig(ARM_JOINTS, lower=None, upper=None, normalize_action=False, **arm_kw)
        mimic = dict(right_outer_knuckle_joint=dict(joint="drive_joint", multiplier=1.0, offset=0.0))
        jaw = PDJointPosMimicControllerConfig(
            ACTIVE_FINGER_JOINTS, lower=GRIPPER_OPEN, upper=GRIPPER_CLOSED, stiffness=self.gripper_stiffness,
            damping=self.gripper_damping, force_limit=self.gripper_force_limit, friction=self.gripper_friction,
            normalize_action=True, mimic=mimic)
        jaw_abs = deepcopy(jaw)
        jaw_abs.normalize_action = False
        jaw_abs.lower, jaw_abs.upper = None, None
        passive = PassiveControllerConfig(joint_names=PASSIVE_FINGER_JOINTS, damping=0, friction=0)
        return deepcopy_dict(dict(
            pd_ee_delta_pose=dict(arm=arm_ee, gripper_active=jaw, gripper_passive=passive),
            pd_joint_pos=dict(arm=arm_joint, gripper_active=jaw_abs, gripper_passive=passive),
        ))
