"""Phase 5.5 full simulator snapshots (PLAN_55 §3.2). The Phase 5.4 'canonical' restore (`restore_canonical_v1`) restores the ManiSkill state
dict and then RESETS the arm / gripper controllers, which re-targets the joint drives to the current posture; live execution instead keeps the
drive targets left by the last command. This module also saves and restores the controller internals and the articulation drive targets, so that
a branch simulated from the snapshot starts in the same controller state as uninterrupted execution (the PhysX contact warm start is the only
state not captured; its effect is measured by scripts/v55/gate0_55.py).
  snap = full_snapshot(u); ...; full_restore(u, snap)"""
from __future__ import annotations

import copy

import numpy as np
import torch

CTRL_KEYS = ("_target_qpos", "_target_pose", "_start_qpos", "_step", "_step_size", "_target_qvel")


def _to_np(x):
    if torch.is_tensor(x):
        return x.detach().cpu().clone()
    if hasattr(x, "raw_pose"):                                                                    # ManiSkill Pose
        return ("pose", x.raw_pose.detach().cpu().clone())
    return copy.deepcopy(x)


def _controllers(u):
    c = u.agent.controller
    return dict(getattr(c, "controllers", {"_": c}))


def full_snapshot(u):
    """State dict + articulation drive targets / velocity targets + every controller's internal targets."""
    from play36gr import to_np
    st = to_np(u.get_state_dict()); rob = u.agent.robot
    ctrl = {}
    for name, c in _controllers(u).items():
        ctrl[name] = {k: _to_np(getattr(c, k)) for k in CTRL_KEYS if hasattr(c, k) and getattr(c, k) is not None}
    return dict(state=st, drive_targets=rob.get_drive_targets().detach().cpu().clone(), drive_vel=rob.get_drive_velocities().detach().cpu().clone(), ctrl=ctrl, jaw_cmd=float(getattr(u, "jaw_cmd", 0.0)))


def full_restore(u, snap):
    """Restore the state dict, then the controller internals and the drive targets (no controller reset)."""
    from play36gr import to_torch
    u.set_state_dict(to_torch(snap["state"], u.get_state_dict())); rob = u.agent.robot; dev = rob.get_qpos().device
    for name, c in _controllers(u).items():
        for k, v in snap["ctrl"].get(name, {}).items():
            if isinstance(v, tuple) and v[0] == "pose":
                from mani_skill.utils.structs.pose import Pose
                setattr(c, k, Pose.create(v[1].to(dev)))
            elif torch.is_tensor(v):
                setattr(c, k, v.to(dev).clone())
            else:
                setattr(c, k, copy.deepcopy(v))
    if "jaw_cmd" in snap and hasattr(u, "jaw_cmd"):
        u.jaw_cmd = float(snap["jaw_cmd"])
    rob.set_joint_drive_targets(snap["drive_targets"].to(dev), joints=rob.active_joints); rob.set_joint_drive_velocity_targets(snap["drive_vel"].to(dev), joints=rob.active_joints)


def canonical_restore(u, state):
    """The Phase 5.4 convention (restore_canonical_v1): state dict + controller reset."""
    from play36gr import to_torch
    u.set_state_dict(to_torch(state, u.get_state_dict())); u.agent.controller.reset()
