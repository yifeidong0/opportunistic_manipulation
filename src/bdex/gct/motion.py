"""Object motion, contact modes and teacher-student similarity, computed the same way for teacher and student.

V: object pose trajectory. M: per-frame contact-mode signature (support state, manipulator contact, rotation class).
W: manipulator wrench = all contact wrenches on the object except the support surface (teacher: the hand; student: robot,
tool and fixtures), world axes, about the object's COM. Teacher and student are aligned by DTW on the poses; M and W
are compared on the same aligned frames.
"""

from __future__ import annotations

import numpy as np
from scipy.signal import savgol_filter
from scipy.spatial.transform import Rotation as R

G = np.array([0, 0, -9.81])
SUPPORT_NAMES = ["airborne", "stick", "slide", "pivot/roll"]
ROT_NAMES = ["still", "vertical axis", "horizontal axis"]


def wxyz_to_R(q):
    q = np.asarray(q, float)
    return R.from_quat(np.concatenate([q[..., 1:], q[..., :1]], -1))


def R_to_wxyz(r: R):
    x = r.as_quat()
    return np.concatenate([x[..., 3:], x[..., :3]], -1)


def kinematics(t, pos, quat, win_s=0.1):
    """Smoothed linear/angular velocity and acceleration (world). Angular velocity from incremental rotations, so
    rotations beyond 180 deg are fine."""
    t = np.asarray(t, float); dt = float(np.median(np.diff(t)))
    n = len(t); w = max(5, int(round(win_s / dt)) | 1)
    w = min(w, n - (1 - n % 2)) if n >= 5 else 0
    Rs = wxyz_to_R(quat)
    dR = (Rs[1:] * Rs[:-1].inv()).as_rotvec() / dt
    om = np.concatenate([dR[:1], 0.5 * (dR[1:] + dR[:-1]), dR[-1:]], 0)
    if w >= 5:
        v = savgol_filter(pos, w, 2, deriv=1, delta=dt, axis=0); a = savgol_filter(pos, w, 2, deriv=2, delta=dt, axis=0)
        om = savgol_filter(om, w, 2, axis=0); al = savgol_filter(om, w, 2, deriv=1, delta=dt, axis=0)
    else:
        v = np.gradient(pos, dt, axis=0); a = np.gradient(v, dt, axis=0); al = np.gradient(om, dt, axis=0)
    return v, om, a, al


def support_points(Rs, pos, hull_pts, z_table=0.0, tol=0.004):
    """Per frame: indices of hull points within tol of the support plane (lowest band)."""
    W = np.einsum("tij,mj->tmi", Rs.as_matrix(), hull_pts) + pos[:, None]
    zmin = W[..., 2].min(1)
    return W, zmin, W[..., 2] <= (np.maximum(zmin, z_table) + tol)[:, None]


def mode_labels(t, pos, quat, hull_pts, manip, support=None, z_table=0.0, tol=0.004):
    """(T,3) ints: support state (0 airborne, 1 stick, 2 slide, 3 pivot/roll), manipulator contact (0/1), rotation class
    (0 still, 1 about the vertical, 2 about a horizontal axis). `support` (T,) overrides the table-contact test (measured
    force for the student, palm support for the video teacher)."""
    Rs = wxyz_to_R(quat)
    v, om, _, _ = kinematics(t, pos, quat)
    W, zmin, band = support_points(Rs, pos, hull_pts, z_table, tol)
    on = (zmin <= z_table + tol) if support is None else np.asarray(support, bool)
    rel = W - pos[:, None]
    vp = v[:, None] + np.cross(om[:, None], rel)                      # velocity of every hull point
    vt = np.linalg.norm(vp[..., :2], axis=-1)
    slide = np.array([vt[i][band[i]].max() if band[i].any() else 0.0 for i in range(len(t))]) > 0.02
    w_h = np.linalg.norm(om[:, :2], axis=1); w_z = np.abs(om[:, 2])
    sup = np.where(~on, 0, np.where(w_h > 0.5, 3, np.where(slide, 2, 1)))
    rot = np.where(np.maximum(w_h, w_z) < 0.3, 0, np.where(w_z >= w_h, 1, 2))
    return np.stack([sup, np.asarray(manip, int), rot], 1)


def wrench_about(points, forces, com):
    """Total wrench [F, tau] of point forces about com (all world)."""
    points = np.asarray(points).reshape(-1, 3); forces = np.asarray(forces).reshape(-1, 3)
    if len(points) == 0:
        return np.zeros(6)
    return np.concatenate([forces.sum(0), np.cross(points - com, forces).sum(0)])


def _resample(t, X, n):
    ti = np.linspace(t[0], t[-1], n)
    return ti, np.stack([np.interp(ti, t, X[:, k]) for k in range(X.shape[1])], 1)


def dtw(cost):
    """Classic DTW on a cost matrix (n, m); returns (path [(i, j)], mean cost along the path)."""
    n, m = cost.shape
    D = np.full((n + 1, m + 1), np.inf); D[0, 0] = 0.0
    for i in range(1, n + 1):
        ci = cost[i - 1]
        for j in range(1, m + 1):
            D[i, j] = ci[j - 1] + min(D[i - 1, j], D[i - 1, j - 1], D[i, j - 1])
    i, j, path = n, m, []
    while i > 0 and j > 0:
        path.append((i - 1, j - 1))
        k = np.argmin([D[i - 1, j - 1], D[i - 1, j], D[i, j - 1]])
        i, j = (i - 1, j - 1) if k == 0 else ((i - 1, j) if k == 1 else (i, j - 1))
    path = path[::-1]
    return np.array(path), float(np.mean([cost[a, b] for a, b in path]))


def pose_cost(p_a, q_a, p_b, q_b, s_pos=0.02, s_rot=np.deg2rad(15)):
    dp = np.linalg.norm(p_a[:, None] - p_b[None], axis=-1)
    dq = np.abs(np.einsum("ik,jk->ij", q_a, q_b)).clip(max=1.0)
    return dp / s_pos + 2 * np.arccos(dq) / s_rot, dp, 2 * np.arccos(dq)


def similarity(T: dict, S: dict, n=120):
    """T, S: dicts with t, pos, quat, modes (T,3), W (T,6), active (T,) [optional]. Teacher already retargeted into the
    student's world. Returns scalar scores and the aligned per-frame series used by the result videos."""
    out = {}
    tt, Tp = _resample(T["t"], np.concatenate([T["pos"], T["quat"]], 1), n)
    ts, Sp = _resample(S["t"], np.concatenate([S["pos"], S["quat"]], 1), n)
    Tq = Tp[:, 3:] / np.linalg.norm(Tp[:, 3:], axis=1, keepdims=True); Sq = Sp[:, 3:] / np.linalg.norm(Sp[:, 3:], axis=1, keepdims=True)
    C, dp, dr = pose_cost(Sp[:, :3], Sq, Tp[:, :3], Tq)
    path, _ = dtw(C)
    ep = np.array([dp[i, j] for i, j in path]); er = np.array([dr[i, j] for i, j in path])
    out.update(pos_err_cm=100 * float(ep.mean()), rot_err_deg=float(np.degrees(er.mean())),
               final_pos_cm=100 * float(dp[-1, -1]), final_rot_deg=float(np.degrees(dr[-1, -1])),
               max_pos_cm=100 * float(ep.max()), max_rot_deg=float(np.degrees(er.max())))
    out["V_score"] = float(np.exp(-out["pos_err_cm"] / 3.0) * np.exp(-out["rot_err_deg"] / 30.0))
    # per-frame nearest originals for M and W on the aligned path
    it = np.searchsorted(T["t"], tt[path[:, 1]]).clip(0, len(T["t"]) - 1)
    is_ = np.searchsorted(S["t"], ts[path[:, 0]]).clip(0, len(S["t"]) - 1)
    mT, mS = np.asarray(T["modes"])[it], np.asarray(S["modes"])[is_]
    agree = (mT == mS).mean(0)
    out.update(M_support=float(agree[0]), M_manip=float(agree[1]), M_rot=float(agree[2]), M_score=float(agree.mean()))
    WT, WS = np.asarray(T["W"])[it], np.asarray(S["W"])[is_]
    L = 0.05                                                         # torque scale: N m -> N at 5 cm
    def cos(a, b):
        na, nb = np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1)
        c = (a * b).sum(1) / np.maximum(na * nb, 1e-9)
        return np.where((na > 0.3) & (nb > 0.3), c, np.where((na <= 0.3) & (nb <= 0.3), 1.0, 0.0))
    cF, cT = cos(WT[:, :3], WS[:, :3]), cos(WT[:, 3:] / L, WS[:, 3:] / L)
    out.update(W_cosF=float(cF.mean()), W_cosTau=float(cT.mean()), W_score=float(0.25 * (cF.mean() + 1) + 0.25 * (cT.mean() + 1)))
    out["series"] = dict(t_teacher=T["t"][it].tolist(), t_student=S["t"][is_].tolist(), pos_err=ep.tolist(), rot_err=er.tolist(),
                         modes_teacher=mT.tolist(), modes_student=mS.tolist(), W_teacher=WT.tolist(), W_student=WS.tolist())
    return out


def tracking_success(sim: dict, failed=False):
    return (not failed and sim["pos_err_cm"] <= 3.0 and sim["rot_err_deg"] <= 20.0 and sim["final_pos_cm"] <= 3.0
            and sim["final_rot_deg"] <= 15.0)
