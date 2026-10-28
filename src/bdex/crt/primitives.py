"""Object-motion primitives shared by the teacher programs and the student planner. Each primitive maps a stable start pose
to a pose path; the contacts that realise it (who drives, what pivots, what supports) are chosen elsewhere.

  pivot(P, a, angle)   rotation about the line through P with direction a (a support or fixture edge stays in place)
  slide(dxy, dyaw)     planar motion on the current support
  carry(p1, R1, lift)  free motion (needs a grasp): lift, move and turn, lower
  roll(d, dist)        a sphere rolling without slip

Helpers find the edge an object tips over in a horizontal direction (the support points extreme along it, or a fixture
edge in front of it) and the angle at which it lands on its next face. Geometry comes from the object's hull points only.
"""

from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R, Slerp

from bdex.gct.motion import R_to_wxyz, wxyz_to_R

Z = np.array([0, 0, 1.0])


def min_jerk(s):
    s = np.clip(s, 0, 1)
    return 10 * s ** 3 - 15 * s ** 4 + 6 * s ** 5


def _path(p, Rs):
    q = R_to_wxyz(Rs)
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0:
            q[i] = -q[i]
    return np.asarray(p, float), q


def pivot_path(p0, R0, P, a, angle, n):
    """Poses rotating (p0, R0) by `angle` (rad) about the line (P, a); min-jerk progress."""
    a = np.asarray(a, float) / np.linalg.norm(a); s = min_jerk(np.linspace(0, 1, n))
    Rr = R.from_rotvec(np.outer(s * angle, a))
    p = Rr.apply(np.asarray(p0) - P) + P
    return _path(p, Rr * R0)


def slide_path(p0, R0, dxy, dyaw, n):
    s = min_jerk(np.linspace(0, 1, n))
    p = np.asarray(p0, float) + np.outer(s, [dxy[0], dxy[1], 0.0])
    return _path(p, R.from_rotvec(np.outer(s * dyaw, Z)) * R0)


def carry_path(p0, R0, p1, R1, lift, n):
    """Up by `lift`, move and turn to (p1 + lift), down: three min-jerk legs (20 / 60 / 20 % of the samples)."""
    n1 = max(2, int(0.2 * n)); n3 = max(2, int(0.2 * n)); n2 = max(2, n - n1 - n3)
    up = np.asarray(p0) + [0, 0, lift]; top = np.asarray(p1) + [0, 0, lift]
    s1, s2, s3 = (min_jerk(np.linspace(0, 1, k)) for k in (n1, n2, n3))
    sl = Slerp([0, 1], R.concatenate([R0, R1]))
    P = np.concatenate([p0 + np.outer(s1, up - p0), up + np.outer(s2, top - up), top + np.outer(s3, np.asarray(p1) - top)])
    Rs = R.concatenate([R.concatenate([R0] * n1), sl(s2), R.concatenate([R1] * n3)])
    return _path(P, Rs)


def roll_path(p0, R0, radius, d, dist, n):
    d = np.asarray(d, float); d[2] = 0; d /= np.linalg.norm(d); a = np.cross(Z, d)
    s = min_jerk(np.linspace(0, 1, n))
    p = np.asarray(p0) + np.outer(s * dist, d)
    return _path(p, R.from_rotvec(np.outer(s * dist / radius, a)) * R0)


def concat(*paths):
    P = np.concatenate([p for p, _ in paths]); Q = np.concatenate([q for _, q in paths])
    for i in range(1, len(Q)):
        if Q[i] @ Q[i - 1] < 0:
            Q[i] = -Q[i]
    return P, Q


# ------------------------------------------------------------------------------------------------ stable-state geometry

def world_hull(obj, p, Rm):
    return Rm.apply(obj.hull_pts) + np.asarray(p)


def support_height(X, fixtures):
    """Height of the surface under the object's lowest points: the table (0) or a fixture top it rests on."""
    zmin = X[:, 2].min(); best = 0.0
    low = X[X[:, 2] < zmin + 0.004]
    for f in fixtures:
        c, h = np.asarray(f["center"]), np.asarray(f["half"]); top = c[2] + h[2]
        inside = (np.abs(low[:, 0] - c[0]) <= h[0] + 1e-3) & (np.abs(low[:, 1] - c[1]) <= h[1] + 1e-3)
        if inside.any() and abs(top - zmin) < 0.01:
            best = max(best, top)
    return best


def support_mask(X, fixtures=(), tol=0.004):
    """Points resting on the table (lowest band) or on a fixture top (within 3 mm of it, inside its footprint)."""
    m = X[:, 2] <= X[:, 2].min() + tol
    for f in fixtures:
        c, h = np.asarray(f["center"], float), np.asarray(f["half"], float); top = c[2] + h[2]
        m |= (np.abs(X[:, 2] - top) < 0.005) & (np.abs(X[:, 0] - c[0]) <= h[0] + 0.003) & (np.abs(X[:, 1] - c[1]) <= h[1] + 0.003)
    return m


def tip_edge(obj, p, Rm, d, fixtures=(), tol=0.004):
    """Edge the object tips over when its top is pushed along horizontal direction d: the support points extreme along d.
    Returns (P on the edge, unit axis a such that a positive rotation about a moves the top toward d)."""
    d = np.asarray(d, float); d[2] = 0; d /= np.linalg.norm(d)
    X = world_hull(obj, p, Rm)
    S = X[support_mask(X, fixtures, tol)]
    if obj.radius is not None:
        return np.asarray(p) - [0, 0, obj.radius], np.cross(Z, d)
    pr = S @ d; E = S[pr >= pr.max() - tol]
    P = E.mean(0); a = np.cross(Z, d)
    if len(E) >= 2:
        u, s_, vt = np.linalg.svd(E - P); e = vt[0]; e[2] = 0
        if np.linalg.norm(e) > 1e-6 and s_[0] > 0.01:
            e /= np.linalg.norm(e); a = e if e @ a > 0 else -e
    return P, a


def fixture_pivots(obj, p, Rm, d, fixtures, reach=0.03):
    """Fixture top edges just ahead of the object in direction d (within `reach` of its footprint, lower than half its
    height): the object can tip over them (a stop becomes the pivot). Returns [(P, a)] like tip_edge."""
    d = np.asarray(d, float); d[2] = 0; d /= np.linalg.norm(d)
    X = world_hull(obj, p, Rm); front = (X @ d).max(); zc = 0.5 * (X[:, 2].min() + X[:, 2].max())
    out = []
    for e in fixture_edges(fixtures):
        if e["normal"] @ d > -0.9 or e["p"][2] > zc or e["p"][2] < 0.003:
            continue
        gap = (e["p"] @ d) - front
        if -0.002 <= gap <= reach:
            Pp = np.asarray(p, float) + ((e["p"] - p) @ d) * d; Pp[2] = e["p"][2]
            a = np.cross(Z, d); out.append((Pp, a, e["fixture"]))
    return out


def fixture_edges(fixtures):
    """Top edges of fixture boxes (yaw only): list of (point, unit direction, outward horizontal normal)."""
    out = []
    for f in fixtures:
        c, h = np.asarray(f["center"], float), np.asarray(f["half"], float); y = f.get("yaw", 0.0)
        Rz = R.from_euler("z", y); top = c[2] + h[2]
        for ax, other in ((0, 1), (1, 0)):
            for s in (1, -1):
                nrm = Rz.apply(np.eye(3)[ax] * s); e = Rz.apply(np.eye(3)[other])
                P = c + Rz.apply(np.eye(3)[ax] * s * h[ax]); P[2] = top
                out.append(dict(p=P, dir=e, normal=nrm, half_len=float(h[other]), fixture=f["name"]))
    return out


def landing_angle(obj, p, Rm, P, a, fixtures=(), max_deg=185.0, step_deg=1.0, pts=None):
    """Rotation about (P, a) at which the object touches the support or a fixture again (its next resting contact), in
    rad. pts: object-frame surface samples (default the hull points)."""
    from bdex.gct.planner import in_boxes
    a = np.asarray(a, float) / np.linalg.norm(a)
    S = obj.hull_pts if pts is None else pts
    X0 = Rm.apply(S) + np.asarray(p); z_sup = support_height(X0, fixtures)
    far = np.linalg.norm(np.cross(X0 - P, a), axis=1) > 0.001          # everything but the axis itself
    for deg in np.arange(5.0, max_deg, step_deg):
        X = R.from_rotvec(np.deg2rad(deg) * a).apply(X0 - P) + P
        if (X[far, 2] < z_sup - 0.0005).any() or (fixtures and in_boxes(X[far], fixtures, -0.0005).any()):
            return np.deg2rad(deg - step_deg)                            # the last angle before the next face penetrates
    return np.deg2rad(max_deg)


def support_directions(obj, p, Rm, tol=0.004, fixtures=()):
    """Outward horizontal normals of the support polygon's edges (the directions the object can tip in)."""
    X = world_hull(obj, p, Rm); S = X[support_mask(X, fixtures, tol)][:, :2]
    if len(S) < 3:
        return []
    from scipy.spatial import ConvexHull
    try:
        h = ConvexHull(S)
    except Exception:
        return []
    out = []
    c = S[h.vertices].mean(0)
    for i, j in h.simplices:
        e = S[j] - S[i]
        if np.linalg.norm(e) < 0.01:
            continue
        nrm = np.array([e[1], -e[0]]) / np.linalg.norm(e)
        if nrm @ (0.5 * (S[i] + S[j]) - c) < 0:
            nrm = -nrm
        out.append(np.array([nrm[0], nrm[1], 0.0]))
    uniq = []
    for v in out:
        if all(v @ u < 0.98 for u in uniq):
            uniq.append(v)
    return uniq


def up_axis_error(Rm, up_body):
    """Angle (deg) between the body axis that should point up and the world vertical."""
    u = Rm.apply(np.asarray(up_body, float)); return float(np.degrees(np.arccos(np.clip(u[2], -1, 1))))
