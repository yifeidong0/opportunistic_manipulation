"""Object-motion primitives shared by the teacher programs and the student planner. Each primitive maps a stable start pose
to a pose path; the contacts that realise it (who drives, what pivots, what supports) are chosen elsewhere.

  pivot(P, a, angle)   rotation about the line through P with direction a (a support or fixture edge stays in place)
  slide(dxy, dyaw)     planar motion on the current support
  carry(p1, R1, lift)  free motion (needs a grasp): lift, move and turn, lower
  roll(d, dist)        a sphere rolling without slip

Helpers find the edge an object tips over in a horizontal direction (the support points extreme along it, or a fixture
edge in front of it), the angle at which it lands on its next face, and whether that landing is a rest. Geometry comes from
the object's hull points; the planner also passes dense surface samples (line contacts between hull points, rest checks).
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


def pivot_chain_path(p0, R0, chain, n):
    """Consecutive pivots [(P, a, angle)], each about its edge after the previous ones are done (a plate tipped past its
    balance point falls on over its next edge), with one min-jerk progress over the total angle: no stop in between."""
    th = min_jerk(np.linspace(0, 1, n)) * sum(g for _, _, g in chain); c = 0.0
    p = np.tile(np.asarray(p0, float), (n, 1)); Rr = R.identity(n)
    for P, a, g in chain:
        a = np.asarray(a, float) / np.linalg.norm(a)
        Rk = R.from_rotvec(np.outer(np.clip(th - c, 0, g), a)); c += g
        p = Rk.apply(p - P) + P; Rr = Rk * Rr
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


def support_mask(X, fixtures=(), tol=0.004, table_only=False):
    """Points resting on the table (lowest band) or on a fixture top (within 3 mm of it, inside its footprint).
    table_only: the lowest band counts only at table height (an object on a platform that overhangs its edge is carried by
    the platform top alone, not by its lowest points in the air)."""
    m = X[:, 2] <= X[:, 2].min() + tol
    if table_only:
        m &= X[:, 2] <= tol
    for f in fixtures:
        c, h = np.asarray(f["center"], float), np.asarray(f["half"], float); top = c[2] + h[2]
        m |= (np.abs(X[:, 2] - top) < 0.005) & (np.abs(X[:, 0] - c[0]) <= h[0] + 0.003) & (np.abs(X[:, 1] - c[1]) <= h[1] + 0.003)
    return m


def contact_mask(X, fixtures=(), tol=0.0015):
    """Points touching the table (z <= tol) or any fixture box (within tol of its surface, top or side, or inside it)."""
    m = X[:, 2] <= tol
    for f in fixtures:
        c, h = np.asarray(f["center"], float), np.asarray(f["half"], float); y = f.get("yaw", 0.0)
        Rz = np.array([[np.cos(y), -np.sin(y), 0], [np.sin(y), np.cos(y), 0], [0, 0, 1]])
        m |= np.linalg.norm(np.maximum(np.abs((X - c) @ Rz) - h, 0), axis=1) <= tol
    return m


def _flat(S):
    """Fewer than 3 support points or all on one line (an edge resting on the table, a face leaning on a fixture edge)."""
    if len(S) < 3:
        return True
    Q = S[:, :2] - S[:, :2].mean(0)
    return np.ptp(Q @ np.linalg.svd(Q, full_matrices=False)[2][1]) < 1e-3       # width across the principal axis < 1 mm


def rest_margin(obj, p, Rm, fixtures, pts, d=None, tol=0.0015, min_deg=5.0):
    """Static check of a landing pose reached by tipping toward d. Support = dense samples within tol of the table or a
    fixture (0.5 mm settle gap + 1 mm). Returns (stable, slack): slack = max(support . d) - com . d - m with
    m = max(2 mm, h tan(min_deg)) (h: COM height over the lowest contact), < 0: the object arrives with momentum along d
    and keeps toppling (a plate balanced on its 8 mm edge is not a rest). Stable: slack >= 0 and the COM's ground projection
    inside the support's convex hull by >= 1 mm (sideways only that: a line contact on a fixture edge is sampled by a few
    points, so the sampled hull is smaller than the true one). Without d: inside by >= m."""
    from scipy.spatial import ConvexHull
    X = Rm.apply(pts) + np.asarray(p); C = X[contact_mask(X, fixtures, tol)]; com = Rm.apply(obj.com) + np.asarray(p)
    if len(C) == 0:
        return False, -np.inf
    m_req = max(0.002, (com[2] - C[:, 2].min()) * np.tan(np.deg2rad(min_deg)))
    slack = np.inf if d is None else float((C @ d).max() - com @ d) - m_req
    if _flat(C):
        return False, slack
    try:
        h = ConvexHull(C[:, :2])
    except Exception:
        return False, slack
    inside = float(-(h.equations[:, :2] @ com[:2] + h.equations[:, 2]).max())          # distance to the nearest hull edge
    return (inside >= m_req if d is None else inside >= 0.001 and slack >= 0), slack


def support_points(obj, p, Rm, fixtures=(), tol=0.004, pts=None):
    """World support points. Default (teacher programs): the hull points in the support band. With pts (object-frame dense
    surface samples, the planner): the lowest band counts only on the table, and when the hull points give no support
    polygon (a box leaning on a stop touches it along a line in the middle of a face, between its 8 corners) the dense
    samples touching the table or a fixture are the support."""
    X = world_hull(obj, p, Rm); S = X[support_mask(X, fixtures, tol, table_only=pts is not None)]
    if pts is not None and _flat(S):
        Xd = Rm.apply(pts) + np.asarray(p); C = Xd[contact_mask(Xd, fixtures)]
        if (len(C) >= 3 and not _flat(C)) or (len(S) == 0 and len(C)):
            return C, True
        if len(S) == 0:                          # touching nothing: the lowest band, as for the teacher
            return X[support_mask(X, fixtures, tol)], False
    return S, False


def _hull_edges(S):
    """Edges (i, j, outward horizontal normal) of the support points' convex hull in xy, at least 1 cm long."""
    from scipy.spatial import ConvexHull
    Q = S[:, :2]
    try:
        h = ConvexHull(Q)
    except Exception:
        return []
    c = Q[h.vertices].mean(0); out = []
    for i, j in h.simplices:
        e = Q[j] - Q[i]
        if np.linalg.norm(e) < 0.01:
            continue
        nrm = np.array([e[1], -e[0]]) / np.linalg.norm(e)
        out.append((i, j, nrm if nrm @ (0.5 * (Q[i] + Q[j]) - c) >= 0 else -nrm))
    return out


def _facing_edge(S, d, max_rise=0.003):
    """Pivot line on the support polygon's side facing d: the hull edge whose normal is closest to d (> 0.98), refit to all
    support points within 0.5 mm of it (a hull edge between two sampled points is skewed by ~0.5 deg, enough to sink the far
    end of a 20 cm plate). Returns (P, unit horizontal direction) or None (also when the side rises by > max_rise: a box
    leaning on a stop has sides from the table up to the stop edge, it would roll about a tilted axis, not modelled)."""
    E = _hull_edges(S); b = max(E, key=lambda x: x[2] @ d[:2], default=None)
    if b is None or b[2] @ d[:2] <= 0.98:
        return None
    L = S[np.abs((S[:, :2] - S[b[0], :2]) @ b[2]) < 0.0005]
    if np.ptp(L[:, 2]) > max_rise:
        return None
    u = np.linalg.svd(L[:, :2] - L[:, :2].mean(0), full_matrices=False)[2][0]; t = L[:, :2] @ u
    n = np.array([u[1], -u[0]]); n = n if n @ b[2] > 0 else -n
    P = np.append(L[:, :2].mean(0) + (0.5 * (t.min() + t.max()) - t.mean()) * u, L[:, 2].min())
    P[:2] += ((S[:, :2] @ n).max() - P[:2] @ n) * n                    # on the outermost line
    return P, np.array([u[0], u[1], 0.0])


def tip_edge(obj, p, Rm, d, fixtures=(), tol=0.004, pts=None):
    """Edge the object tips over when its top is pushed along horizontal direction d: the support points extreme along d.
    Returns (P on the edge, unit axis a such that a positive rotation about a moves the top toward d). pts: see
    support_points (the planner passes dense samples; the teacher programs keep the hull points)."""
    d = np.asarray(d, float); d[2] = 0; d /= np.linalg.norm(d)
    if obj.radius is not None:
        return np.asarray(p) - [0, 0, obj.radius], np.cross(Z, d)
    S, dense = support_points(obj, p, Rm, fixtures, tol, pts)
    if dense:                                    # contact bands are mm wide: the support polygon's edge facing d, at its lowest
        e = _facing_edge(S, d)
        if e is not None:
            P, a = e
            return P, (a if a @ np.cross(Z, d) > 0 else -a)
    pr = S @ d; E = S[pr >= pr.max() - tol]
    P = E.mean(0); a = np.cross(Z, d)
    if len(E) >= 2:
        u, s_, vt = np.linalg.svd(E - E.mean(0)); e = vt[0]; e[2] = 0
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


def landing_angle(obj, p, Rm, P, a, fixtures=(), max_deg=185.0, step_deg=1.0, pts=None, tight=False):
    """Rotation about (P, a) at which the object touches the support or a fixture again (its next resting contact), in
    rad. pts: object-frame surface samples (default the hull points). tight (planner): for a pivot on the support itself,
    the next face lands when it comes within 0.2 mm below the object's current lowest level, not 1 mm below the support
    (the 0.5 mm settle gap + 0.5 mm tolerance turn an 8 mm plate 97 deg instead of 90, a 2.8 cm bar 92: the over-rotated
    rests were tilted and the tilt accumulated over consecutive tips)."""
    from bdex.gct.planner import in_boxes
    a = np.asarray(a, float) / np.linalg.norm(a)
    S = obj.hull_pts if pts is None else pts
    X0 = Rm.apply(S) + np.asarray(p); z_sup = support_height(X0, fixtures)
    z_land = X0[:, 2].min() - 0.0002 if tight and abs(P[2] - z_sup) < 0.003 else z_sup - 0.0005
    far = np.linalg.norm(np.cross(X0 - P, a), axis=1) > 0.001          # everything but the axis itself
    for deg in np.arange(5.0, max_deg, step_deg):
        X = R.from_rotvec(np.deg2rad(deg) * a).apply(X0 - P) + P
        if (X[far, 2] < z_land).any() or (fixtures and in_boxes(X[far], fixtures, -0.0005).any()):
            return np.deg2rad(deg - step_deg)                            # the last angle before the next face penetrates
    return np.deg2rad(max_deg)


def support_directions(obj, p, Rm, tol=0.004, fixtures=(), pts=None):
    """Outward horizontal normals of the support polygon's edges (the directions the object can tip in). pts: see
    support_points (dense support: only sides that are horizontal pivot lines, see _facing_edge)."""
    S, dense = support_points(obj, p, Rm, fixtures, tol, pts)
    if len(S) < 3:
        return []
    uniq = []
    for _, _, nrm in _hull_edges(S):
        v = np.array([nrm[0], nrm[1], 0.0])
        if dense and _facing_edge(S, v) is None:
            continue
        if all(v @ u < 0.98 for u in uniq):
            uniq.append(v)
    return uniq


def up_axis_error(Rm, up_body):
    """Angle (deg) between the body axis that should point up and the world vertical."""
    u = Rm.apply(np.asarray(up_body, float)); return float(np.degrees(np.arccos(np.clip(u[2], -1, 1))))
