"""Phase 3.5 shared geometry helpers (no outcome labels)."""
import numpy as np
from scipy.spatial.transform import Rotation as R


def fall_direction(q_start_xyzw, q_goal_xyzw):
    """Unit horizontal direction along which the object's top must move to bring the goal's down-vector down, and the needed angle (deg)."""
    Rs = R.from_quat(q_start_xyzw); Rg = R.from_quat(q_goal_xyzw); d_g = Rs.apply(Rg.inv().apply([0, 0, -1.0])); ang = float(np.degrees(np.arccos(np.clip(-d_g[2], -1, 1))))
    u = np.array([d_g[0], d_g[1], 0.0]); n = np.linalg.norm(u); return (u / n if n > 1e-6 else None), ang


def blocker_angle(task, com_w=None):
    """Angle (deg) between the fall direction and the direction to the nearest fixture point, and the distance; None without fixture / face change."""
    u, ang = fall_direction(task["q_start_xyzw"], task["q_goal_xyzw"]) if task.get("q_goal_xyzw") else (None, 0.0)
    boxes = task.get("boxes") or []
    if u is None or not boxes or ang < 25.0:
        return None
    com = np.array([*task["origin_xy"], 0.03]) if com_w is None else np.asarray(com_w, float); best = None
    for b in boxes:
        c = np.asarray(b["center"], float); h = np.asarray(b["half"], float); Rb = R.from_euler("z", float(b.get("yaw", 0.0))); d_l = Rb.inv().apply(com - c); q_l = np.clip(d_l, -h, h); near = c + Rb.apply(q_l); dv = near - com; dv[2] = 0; dist = float(np.linalg.norm(dv))
        if dist < 1e-6:
            continue
        a = float(np.degrees(np.arccos(np.clip(dv / dist @ u, -1, 1))))
        if best is None or dist < best[1]:
            best = (a, dist, b.get("type"))
    return best
