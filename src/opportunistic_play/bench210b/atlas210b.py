"""H1: geometry-aware contact-effect atlas (Phase 2.10b). Source events from goal-free play of training tools; transfer to a new held tool B by
canonical interaction geometry and contact-mode transition, with B-specific realisation calibration.

Event = (canonical contact geometry f, realised contact-mode transition m, effect, provenance). f is object- and tool-agnostic (no identity, no
body-frame coordinates), so events transfer across target objects as well as tools:
  0 h_ratio    contact height above the table / object height at the current pose
  1 n_up       vertical component of the inward contact direction (approach): pressing from above vs from the side
  2 v_up       vertical component of the push direction
  3 v_in       horizontal push component toward the centre of mass (through-COM push vs off-centre)
  4 yaw_arm    vertical moment arm of the push about the COM / footprint radius (turning tendency)
  5 tip        log(contact height / distance from the COM projection to the support edge along the push) (tipping tendency)
  6 aspect     object height / footprint radius at the current pose
  7 com_h      COM height / footprint radius
  8 has_fix    a fixture is in the scene
  9 fix_ahead  gap from the object footprint to the fixture ahead of the push / object size (3 when none ahead)
 10 fix_h      fixture height / object height (0 when none)
 11 push_len   commanded push length / object size
Mode transition (from the realised settled motion; overlapping causes resolved by priority): tip (support face changes, settled tilt >= 25 deg)
> fixture (moved while touching a fixture) > pivot (turn >= 15 deg with < 3 cm travel) > slide (>= 1 cm or >= 5 deg) > none.
Transfer score of a candidate contact a for B:  T(a) = sum_m p(m | f(a)) * r_B(m) * u_B(m), where p blends the source kernel estimate with B's
own labelled outcomes (weight 3 per B event), r_B(m) = (realised + 1) / (attempted + 2) is B's realisation rate of mode m when it was the
predicted mode (negative transfer lowers it), and u_B(m) = 1 / sqrt(1 + n_B(m)) favours modes B has rarely produced (0.1 x for `none`)."""
from __future__ import annotations

import numpy as np
from scipy.spatial import ConvexHull, cKDTree
from scipy.spatial.transform import Rotation as R

MODES = ("none", "slide", "pivot", "fixture", "tip")
NF = 12


def _ray_exit(P, o, d):
    """Distance from o along unit d (2D) to the boundary of convex polygon P (o inside; 0 if outside)."""
    best = np.inf
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]; e = b - a; M = np.array([[d[0], -e[0]], [d[1], -e[1]]]); det = np.linalg.det(M)
        if abs(det) < 1e-12:
            continue
        t, s = np.linalg.solve(M, a - o)
        if t >= 0 and 0 <= s <= 1:
            best = min(best, t)
    return 0.0 if not np.isfinite(best) else float(best)


def _box_outline(b):
    hx, hy = float(b["half"][0]), float(b["half"][1]); c, s = np.cos(b["yaw"]), np.sin(b["yaw"]); P = np.array([[-hx, -hy], [hx, -hy], [hx, hy], [-hx, hy]])
    return P @ np.array([[c, s], [-s, c]]) + np.asarray(b["center"][:2], float)


def features(theta, Rc, p_origin, V_body, com_b, size, fixtures=()):
    """Canonical features (module note) of a contact theta (body-frame s, a, v, L) on an object at orientation Rc, origin p_origin."""
    V = Rc.apply(V_body) + np.asarray(p_origin, float); zmin, zmax = V[:, 2].min(), V[:, 2].max(); H = max(zmax - zmin, 1e-3)
    com = Rc.apply(com_b) + np.asarray(p_origin, float); c = Rc.apply(np.asarray(theta["s"], float)) + np.asarray(p_origin, float)
    a_w = Rc.apply(np.asarray(theta["a"], float)); v_w = Rc.apply(np.asarray(theta["v"], float)); v_w = v_w / max(np.linalg.norm(v_w), 1e-9)
    foot = V[:, :2]; hull = foot[ConvexHull(foot).vertices]; Rf = max(float(np.linalg.norm(hull - com[:2], axis=1).max()), 1e-3)
    sup = V[V[:, 2] < zmin + 0.003][:, :2]
    try:
        S = sup[ConvexHull(sup).vertices] if len(sup) >= 3 else hull
    except Exception:
        S = hull
    vh = v_w[:2]; nvh = float(np.linalg.norm(vh)); dh = vh / nvh if nvh > 1e-6 else np.array([1.0, 0.0])
    to_com = com[:2] - c[:2]; v_in = float(dh @ (to_com / max(np.linalg.norm(to_com), 1e-6))) * nvh
    yaw_arm = float(np.cross(c - com, v_w)[2]) / Rf
    d_edge = _ray_exit(S, com[:2], dh); tip = float(np.log(max(c[2] - zmin, 1e-3) / max(d_edge, 2e-3)))
    has_fix, fix_ahead, fix_h = 0.0, 3.0, 0.0
    for b in fixtures or ():
        has_fix = 1.0; O = _box_outline(b); ctr = np.asarray(b["center"][:2], float)
        if (ctr - com[:2]) @ dh > 0:
            from opportunistic_play.bench210.fixtures210 import poly_gap
            fix_ahead = min(fix_ahead, max(0.0, poly_gap(hull, O)) / max(size, 1e-3))
        fix_h = max(fix_h, 2.0 * float(b["half"][2]) / H)
    return np.array([(c[2] - zmin) / H, -a_w[2], v_w[2], v_in, yaw_arm, tip, H / Rf, (com[2] - zmin) / Rf, has_fix, min(fix_ahead, 3.0), fix_h,
                     float(theta.get("L", 0.05)) / max(size, 1e-3)], np.float32)


def mode_of(graph, effect):
    q0 = R.from_quat(np.asarray(graph["q0"], float)[[1, 2, 3, 0]]); q2 = R.from_quat(np.asarray(graph["q2"], float)[[1, 2, 3, 0]])
    dyaw = abs(float(np.degrees((q2 * q0.inv()).as_euler("zyx")[0]))); dxy = float(np.linalg.norm(np.asarray(graph["p2"])[:2] - np.asarray(graph["p0"])[:2]) * 100)
    tilt = float(effect.get("tilt_settled", 0.0)); moved = dxy >= 1.0 or dyaw >= 5.0
    if tilt >= 25.0:
        return "tip"
    if effect.get("env") and moved:
        return "fixture"
    if dyaw >= 15.0 and dxy < 3.0:
        return "pivot"
    return "slide" if moved else "none"


class Atlas:
    def __init__(self, X, modes, k=32):
        self.X = np.asarray(X, np.float32); self.m = np.array([MODES.index(x) for x in modes]); self.k = k
        self.sd = self.X.std(0) + 1e-3; self.tree = cKDTree(self.X / self.sd)
        self.bx, self.bm = [], []; self.tried = np.zeros(len(MODES)); self.real = np.zeros(len(MODES)); self.nB = np.zeros(len(MODES))

    @classmethod
    def load(cls, path, shuffle=False, seed=0):
        z = np.load(path, allow_pickle=True); modes = list(z["mode"])
        if shuffle:                                                           # P5 control: same events, mode labels permuted across them
            modes = list(np.random.default_rng(seed).permutation(modes))
        return cls(z["X"], modes)

    def p_mode(self, F):
        """Source-kernel mode probabilities blended with B's own outcomes (weight 3 per B event). F: (n, 12)."""
        F = np.atleast_2d(np.asarray(F, np.float32)); d, idx = self.tree.query(F / self.sd, k=self.k); w = np.exp(-0.5 * (d / 1.0) ** 2) + 1e-9
        P = np.zeros((len(F), len(MODES)))
        for j in range(len(MODES)):
            P[:, j] = (w * (self.m[idx] == j)).sum(1)
        W = w.sum(1, keepdims=True)
        if self.bx:
            Bx = np.asarray(self.bx, np.float32) / self.sd; Bm = np.asarray(self.bm); dB = np.linalg.norm(F[:, None, :] / self.sd - Bx[None], axis=-1); wB = 3.0 * np.exp(-0.5 * dB ** 2)
            for j in range(len(MODES)):
                P[:, j] += (wB * (Bm == j)[None]).sum(1)
            W = W + wB.sum(1, keepdims=True)
        return P / W, W[:, 0]

    def score(self, F):
        P, W = self.p_mode(F); r = (self.real + 1) / (self.tried + 2); u = 1.0 / np.sqrt(1.0 + self.nB); u[0] *= 0.1
        return (P * r * u).sum(1), P

    def update(self, f, intended, realised):
        """B's labelled outcome: realisation calibration of the intended (top predicted) mode and the B-local atlas."""
        j = MODES.index(realised); self.nB[j] += 1; self.bx.append(np.asarray(f, np.float32)); self.bm.append(j)
        if intended is not None:
            i = MODES.index(intended); self.tried[i] += 1; self.real[i] += float(i == j)

    def state(self):
        return dict(bx=[list(map(float, x)) for x in self.bx], bm=[int(x) for x in self.bm], tried=self.tried.tolist(), real=self.real.tolist(), nB=self.nB.tolist())

    def restore(self, s):
        if s:
            self.bx = [np.asarray(x, np.float32) for x in s["bx"]]; self.bm = list(s["bm"]); self.tried = np.asarray(s["tried"], float); self.real = np.asarray(s["real"], float); self.nB = np.asarray(s["nB"], float)
