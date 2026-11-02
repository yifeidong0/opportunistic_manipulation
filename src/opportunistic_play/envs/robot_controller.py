"""Common bounded TCP action interface, kinematic action prediction, workspace / collision screens and the safety monitor.

Action a in [-1, 1]^7 = (delta_xyz / POS_STEP, delta_rotvec / ROT_STEP, jaw) per control tick (CTRL_FREQ = 10 Hz):
POS_STEP = 0.03 m, ROT_STEP = 0.15 rad (0.3 m/s, 1.5 rad/s commanded). jaw: -1 open ... +1 closed (masked = held constant for the box / apple).
ManiSkill's PDEEPose controller multiplies the normalized rotation by rot_lower (negative) -> ROT_SIGN = -1 (measured earlier).
"""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import wxyz_to_R

POS_STEP, ROT_STEP, ROT_SIGN = 0.03, 0.15, -1.0
DT = 0.1
REALIZE = 0.6                                                              # fraction of a commanded delta the arm PD realizes within one 10 Hz tick (measured)
WORKSPACE = dict(x=(-0.42, 0.18), y=(-0.36, 0.36), z=(0.0, 0.45))        # TCP position box (m)
TABLE_CLEARANCE = 0.002
F_UNSAFE = 80.0                                                            # N, sustained robot force on the cube
CUBE_LOST = dict(xy=0.42, z_hi=0.30, z_lo=-0.03)


def delta_action(tcp_p, tcp_R: R, goal_p, goal_R: R, jaw: float, gain: float = 1.0) -> np.ndarray:
    dp = np.clip((np.asarray(goal_p) - np.asarray(tcp_p)) / POS_STEP * gain, -1, 1)
    rv = (goal_R * tcp_R.inv()).as_rotvec() / ROT_STEP * gain
    rv = rv / max(1.0, float(np.linalg.norm(rv))) * ROT_SIGN
    return np.concatenate([dp, rv, [float(np.clip(jaw, -1, 1))]]).astype(np.float32)


def predict_tcp(tcp_p, tcp_R: R, a) -> tuple[np.ndarray, R]:
    """Commanded TCP pose after one tick if the controller realized the delta fully (world-frame translation; rotation applied
    in the world frame, as PDEEPose 'root_translation:root_aligned_body_rotation' does)."""
    a = np.asarray(a, float)
    p = np.asarray(tcp_p, float) + np.clip(a[:3], -1, 1) * POS_STEP * REALIZE
    rv = np.clip(a[3:6], -1, 1) * ROT_STEP * ROT_SIGN * REALIZE
    return p, R.from_rotvec(rv) * tcp_R


def predict_sequence(tcp_p, tcp_R: R, actions) -> list[tuple[np.ndarray, R]]:
    out = []; p, Rr = np.asarray(tcp_p, float), tcp_R
    for a in actions:
        p, Rr = predict_tcp(p, Rr, a); out.append((p, Rr))
    return out


def waypoint_actions(tcp_p, tcp_R: R, waypoints, H: int, jaw: float, gain: float = 1.0) -> np.ndarray:
    """Open-loop H-tick action sequence that drives the (kinematically predicted) TCP through `waypoints` [(p, R[, max_step]), ...];
    an optional third element limits the normalized translation command toward that waypoint (gentle presses / drags)."""
    p, Rr = np.asarray(tcp_p, float), tcp_R; acts = []; k = 0
    while k < len(waypoints) - 1 and np.linalg.norm(waypoints[k][0] - p) < 0.012 and (waypoints[k][1] * Rr.inv()).magnitude() < 0.1:
        k += 1                                           # skip waypoints already reached (re-planning every few ticks)
    for _ in range(H):
        if k >= len(waypoints):
            acts.append(np.array([0, 0, 0, 0, 0, 0, jaw], np.float32)); continue
        gp, gR = waypoints[k][0], waypoints[k][1]; ms = np.asarray(waypoints[k][2] if len(waypoints[k]) > 2 else 1.0, float)
        a = delta_action(p, Rr, gp, gR, jaw, gain)
        if ms.ndim == 0:                                 # scalar limit: scale the translation uniformly (keeps the path direction, e.g. a drag slope)
            dp = (np.asarray(gp, float) - p) / POS_STEP * gain; n = np.linalg.norm(dp)
            a[:3] = dp * min(1.0, float(ms) / max(n, 1e-9))
        else:                                            # per-axis limit: a small vertical command = a gentle press
            a[:3] = np.clip(a[:3], -ms, ms)
        acts.append(a); p, Rr = predict_tcp(p, Rr, a)
        if np.linalg.norm(gp - p) < 0.004 and (gR * Rr.inv()).magnitude() < 0.05:
            k += 1
    return np.stack(acts)


def in_workspace(p) -> bool:
    return all(WORKSPACE[k][0] <= p[i] <= WORKSPACE[k][1] for i, k in enumerate("xyz"))


def body_clearance(body_tcp: np.ndarray, tcp_p, tcp_R: R, step=None) -> float:
    """Minimum signed clearance of effector body points above the table (and outside the step box if present)."""
    P = tcp_R.apply(body_tcp) + np.asarray(tcp_p)
    clr = float(P[:, 2].min())
    if step is not None:
        from opportunistic_play.envs.fixtures import depth
        dp = depth(P, step); pos = dp[dp > 0]
        if len(pos):
            clr = min(clr, float(-pos.min()))
    return clr


class SafetyMonitor:
    """Episode-level safety: cube lost (off table / flew / fell), sustained unsafe robot force, TCP out of the workspace."""

    def __init__(self, f_unsafe=F_UNSAFE, n_sustain=5):
        self.f_unsafe, self.n_sustain = f_unsafe, n_sustain; self.n_hi = 0; self.reason = None

    def reset(self):
        self.n_hi = 0; self.reason = None

    def check(self, m: dict) -> str | None:
        p = m["p"]
        if abs(p[0]) > CUBE_LOST["xy"] or abs(p[1]) > CUBE_LOST["xy"] or p[2] < CUBE_LOST["z_lo"]:
            self.reason = "cube_lost"
        elif p[2] > CUBE_LOST["z_hi"]:
            self.reason = "cube_flew"
        elif not in_workspace(m["tcp_p"]):
            self.reason = "tcp_out_of_workspace"
        else:
            F = sum(c["J"] for c in m["contacts"] if c["pair"] == "robot") * 500.0     # impulse per 1/500 s substep ~ force
            self.n_hi = self.n_hi + 1 if F > self.f_unsafe else 0
            if self.n_hi >= self.n_sustain:
                self.reason = "unsafe_force"
        return self.reason


class MedianReflex:
    """Force reflex on the median of the last n control ticks. Phase 2.9 audit: the measured force is the impulse of the last physics substep, stiff contact makes it spike well above the sustained push, and the plain reflex then backs the tool off from pushes that would have tipped the object. A sustained force still triggers it, and the safety stop is unchanged."""

    def __init__(self, n=3, f_soft=None):
        self.n = n; self.f_soft = F_SOFT if f_soft is None else f_soft; self.h = []

    def reset(self):
        self.h = []

    def __call__(self, a, m):
        self.h = (self.h + [robot_force(m)])[-self.n:]
        F = float(sorted(self.h)[(len(self.h) - 1) // 2])
        if F <= self.f_soft:
            return a
        a = np.array(a, np.float32); d = np.asarray(m["tcp_p"], float) - np.asarray(m["p"], float); n = np.linalg.norm(d); a[:3] = np.clip(d / n * 0.25 * min(2.0, F / self.f_soft), -1, 1) if n > 1e-6 else 0.0
        return a


F_SOFT = 45.0                                                              # N: above this the execution reflex backs the tool off (generic, reads contacts only)


def force_reflex(a, m: dict, f_soft: float = F_SOFT, retreat: float = 0.25) -> np.ndarray:
    """Generic execution-level safety reflex: when the measured robot force on the object exceeds f_soft, replace the commanded
    translation by a small retreat away from the object (TCP -> object direction) and keep the rotation / jaw command. Prevents the
    80 N safety stop without any task or effector knowledge."""
    F = robot_force(m)
    if F <= f_soft:
        return a
    a = np.array(a, np.float32); d = np.asarray(m["tcp_p"], float) - np.asarray(m["p"], float); n = np.linalg.norm(d)
    if n > 1e-6:
        a[:3] = np.clip(d / n * retreat * min(2.0, F / f_soft), -1, 1)
    else:
        a[:3] = 0.0
    return a


def robot_force(m: dict) -> float:
    """Robot normal force on the cube (N) estimated from the per-substep normal impulses reported at the control tick."""
    return sum(c["J"] for c in m["contacts"] if c["pair"] == "robot") * 500.0
