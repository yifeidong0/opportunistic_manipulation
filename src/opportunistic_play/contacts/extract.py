"""Per-control-tick contact records in the CUBE frame and inferred contact-mode labels.

Modes: none, impact, sticking, sliding, pivoting, rolling, release, unknown. The labels are inferred from kinematics (relative
velocity at the contact, cube angular speed, travel of the contact point over the cube surface) and the normal impulses PhysX
reports; friction forces are not available. Each label carries a confidence in [0, 1]; low-confidence frames are `unknown`.
Thresholds are config-driven (MODE_THRESH) and validated by video/diagnostics, not asserted as ground truth.
"""
from __future__ import annotations

import numpy as np

from opportunistic_play.common import wxyz_to_R

PAIRS = ("robot", "table", "step")
PAIR_IDX = {p: i for i, p in enumerate(PAIRS)}
MODES = ("none", "impact", "sticking", "sliding", "pivoting", "rolling", "release", "unknown")
MODE_IDX = {m: i for i, m in enumerate(MODES)}
MODE_THRESH = dict(J_min_N=0.3, slide_v=0.03, omega=0.5, point_still=0.03, travel=0.03, ambiguity=0.35)
SIM_FREQ = 500.0


def aggregate_pairs(m: dict) -> dict:
    """Impulse-weighted contact point / normal per pair, in the world and in the cube frame, plus relative velocities.
    Returns arrays over PAIRS: active (3,), J (3,) normal force estimate (N), x_w (3,3), n_w (3,3), x_c (3,3), n_c (3,3),
    v_rel_t (3,) tangential relative speed, v_pt (3,) speed of the cube's material point at the contact."""
    p, q, v, w = m["p"], m["q"], m["v"], m["w"]
    Rc = wxyz_to_R(q)
    out = dict(active=np.zeros(3, bool), J=np.zeros(3), x_w=np.full((3, 3), np.nan), n_w=np.full((3, 3), np.nan),
               x_c=np.full((3, 3), np.nan), n_c=np.full((3, 3), np.nan), v_rel_t=np.zeros(3), v_pt=np.zeros(3), n_pts=np.zeros(3, int))
    for pi, pair in enumerate(PAIRS):
        cs = [c for c in m["contacts"] if c["pair"] == pair]
        if not cs:
            continue
        Js = np.array([c["J"] for c in cs]); W = Js / Js.sum()
        x = (np.array([c["x"] for c in cs]) * W[:, None]).sum(0)
        n = (np.array([c["n"] for c in cs]) * W[:, None]).sum(0); n /= max(np.linalg.norm(n), 1e-9)
        vo = (np.array([c["v_other"] for c in cs]) * W[:, None]).sum(0)
        F = float(Js.sum() * SIM_FREQ)
        out["active"][pi] = F > MODE_THRESH["J_min_N"]; out["J"][pi] = F; out["n_pts"][pi] = len(cs)
        out["x_w"][pi] = x; out["n_w"][pi] = n
        out["x_c"][pi] = Rc.inv().apply(x - p); out["n_c"][pi] = Rc.inv().apply(n)
        v_pt = v + np.cross(w, x - p); v_rel = v_pt - vo
        out["v_pt"][pi] = float(np.linalg.norm(v_pt))
        out["v_rel_t"][pi] = float(np.linalg.norm(v_rel - (v_rel @ n) * n))
    return out


def label_modes(prev: dict | None, cur: dict, omega: np.ndarray, dt: float, th=MODE_THRESH):
    """Mode index and confidence per pair from the aggregates at t-1 (`prev`, may be None) and t (`cur`)."""
    modes = np.full(3, MODE_IDX["none"], int); conf = np.ones(3)
    om = float(np.linalg.norm(omega))
    for pi in range(3):
        a1 = bool(cur["active"][pi]); a0 = bool(prev["active"][pi]) if prev is not None else False
        if not a1 and not a0:
            continue
        if a1 and not a0:
            modes[pi] = MODE_IDX["impact"]; conf[pi] = min(1.0, cur["J"][pi] / (3 * th["J_min_N"])); continue
        if not a1 and a0:
            modes[pi] = MODE_IDX["release"]; continue
        vt, vpt = cur["v_rel_t"][pi], cur["v_pt"][pi]
        travel = float(np.linalg.norm(cur["x_c"][pi] - prev["x_c"][pi])) / dt if prev is not None and np.isfinite(prev["x_c"][pi]).all() else 0.0
        if vt > th["slide_v"]:
            modes[pi] = MODE_IDX["sliding"]; margin = (vt - th["slide_v"]) / th["slide_v"]
        elif om > th["omega"] and vpt < th["point_still"]:
            modes[pi] = MODE_IDX["pivoting"]; margin = min((om - th["omega"]) / th["omega"], (th["point_still"] - vpt) / th["point_still"])
        elif om > th["omega"] and travel > th["travel"]:
            modes[pi] = MODE_IDX["rolling"]; margin = min((om - th["omega"]) / th["omega"], (travel - th["travel"]) / th["travel"])
        else:
            modes[pi] = MODE_IDX["sticking"]; margin = min((th["slide_v"] - vt) / th["slide_v"], (th["omega"] - om) / th["omega"] if om < th["omega"] else 0.2)
        c = float(np.clip(margin, 0, 1)) * min(1.0, cur["J"][pi] / (3 * th["J_min_N"]))
        conf[pi] = c
        if c < th["ambiguity"]:
            modes[pi] = MODE_IDX["unknown"]
    return modes, conf


def contact_tokens(agg: dict, modes: np.ndarray) -> np.ndarray:
    """(3, 17) per-pair token: active, point_c (3), normal_c (3), mode one-hot (8), tangential rel speed, log(1+F)."""
    T = np.zeros((3, 17), np.float32)
    for pi in range(3):
        if agg["active"][pi]:
            T[pi, 0] = 1.0; T[pi, 1:4] = agg["x_c"][pi]; T[pi, 4:7] = agg["n_c"][pi]
            T[pi, 15] = agg["v_rel_t"][pi]; T[pi, 16] = np.log1p(agg["J"][pi])
        T[pi, 7 + int(modes[pi])] = 1.0
    return T


def patch_index(x_c: np.ndarray, edge: float) -> int:
    """Cube-surface patch 0..53 of a cube-frame point: face (6) x 3x3 grid."""
    x = np.asarray(x_c, float); ax = int(np.argmax(np.abs(x))); sgn = 0 if x[ax] > 0 else 1
    face = 2 * ax + sgn
    others = [k for k in range(3) if k != ax]
    h = edge / 2
    u = int(np.clip(np.floor((x[others[0]] + h) / (2 * h) * 3), 0, 2)); v = int(np.clip(np.floor((x[others[1]] + h) / (2 * h) * 3), 0, 2))
    return face * 9 + u * 3 + v


def patch_center_normal(idx: int, edge: float):
    face, rem = divmod(idx, 9); u, v = divmod(rem, 3)
    ax, sgn = divmod(face, 2); h = edge / 2
    n = np.zeros(3); n[ax] = 1.0 if sgn == 0 else -1.0
    others = [k for k in range(3) if k != ax]
    c = n * h; c[others[0]] = -h + (u + 0.5) * (2 * h / 3); c[others[1]] = -h + (v + 0.5) * (2 * h / 3)
    return c, n


PATCH_FACE_NAMES = ("+x", "-x", "+y", "-y", "+z", "-z")


# ------------------------------------------------------------------------------------------------ cube pose bins
FACE_NAMES = ("+x", "-x", "+y", "-y", "+z", "-z")
N_YAW_BINS = 24                     # 15 deg
TILT_FLAT, TILT_EDGE = np.radians(12.0), np.radians(60.0)


def cube_pose_bin(Rc) -> tuple[int, int, int]:
    """Discrete cube orientation: (down face 0..5, yaw bin 0..23 of the face frame about world z, tilt class 0 flat / 1 tilted / 2 on edge or
    beyond). Flat bins (tilt 0) form a 6 x 24 = 144-cell cover of the resting orientations; a 'flip' is a change of the down face."""
    Rm = Rc.as_matrix() if hasattr(Rc, "as_matrix") else np.asarray(Rc)
    g_body = Rm.T @ np.array([0, 0, -1.0])                       # gravity direction in the body frame
    ax = int(np.argmax(np.abs(g_body))); down = 2 * ax + (0 if g_body[ax] > 0 else 1)
    tilt = float(np.arccos(np.clip(np.abs(g_body[ax]), -1, 1)))
    tilt_cls = 0 if tilt < TILT_FLAT else (1 if tilt < TILT_EDGE else 2)
    # yaw: direction of the first body axis that is not the down axis, projected on the table plane
    other = [k for k in range(3) if k != ax][0]
    v = Rm[:, other]; yaw = float(np.arctan2(v[1], v[0]))
    ybin = int(np.floor((yaw + np.pi) / (2 * np.pi) * N_YAW_BINS)) % N_YAW_BINS
    return down, ybin, tilt_cls


def front_face(Rc) -> int:
    Rm = Rc.as_matrix() if hasattr(Rc, "as_matrix") else np.asarray(Rc)
    f_body = Rm.T @ np.array([0, -1.0, 0]); ax = int(np.argmax(np.abs(f_body)))
    return 2 * ax + (0 if f_body[ax] > 0 else 1)
