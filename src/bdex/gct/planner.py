"""Modules 2-3: state-dependent contact feasibility and contact-mode sequence search (no physics).

For keyframes s_k of the retargeted reference (pose, twist, acceleration, all re-timed by the time scale) the object's
environment contacts are recomputed from the geometry (hull points within 4 mm of the table or a fixture face) and
classified from the reference velocity at each point: separating (no force), sliding (force on the friction-cone edge
opposite the slip) or sticking (full pyramid). A linear program per candidate robot contact c_i in the atlas asks whether
c_i (unilateral push, friction pyramid, force cap) or an antipodal grasp pair, together with those environment contacts,
can produce the wrench the reference motion requires (Newton-Euler: m(a_c - g), I alpha + w x I w). The LP is a
relaxation (no complementarity), used as a cheap screen. A geometric check per keyframe rejects contacts the arm cannot
reach or whose effector body would cut through the table, a fixture or the object.

Mode sequences: a Viterbi pass over keyframes with states {none} U {push (patch, face)} U {grasp pair}. Staying costs
nothing, switching to a new contact pauses the reference, so it is allowed only where the object is in static equilibrium
without the robot (static LP slack) and pays a switch cost. Top-B diverse sequences seed the CEM (module 4).
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import linprog

from bdex.gct.effectors import Effector, grasp_pairs
from bdex.gct.env import BASE
from bdex.gct.motion import G, wxyz_to_R

L_TAU = 0.05            # torque rows scaled by 1/L (N m -> N at 5 cm)
INF = 1e6


def fixture_faces(fixtures):
    """Planes of the table and fixture boxes: (point, inward-to-free-space normal, centre, R, half, is_table)."""
    out = [dict(p=np.zeros(3), n=np.array([0, 0, 1.0]), box=None)]
    for f in fixtures:
        c = np.asarray(f["center"], float); h = np.asarray(f["half"], float); y = f.get("yaw", 0.0)
        Rz = np.array([[np.cos(y), -np.sin(y), 0], [np.sin(y), np.cos(y), 0], [0, 0, 1]])
        for ax in range(3):
            for s in (1, -1):
                if ax == 2 and s < 0:
                    continue
                n = s * Rz[:, ax]
                out.append(dict(p=c + s * h[ax] * Rz[:, ax], n=n, box=(c, Rz, h), ax=ax))
    return out


def in_boxes(P, fixtures, margin=0.0):
    inside = np.zeros(len(P), bool)
    for f in fixtures:
        c = np.asarray(f["center"], float); h = np.asarray(f["half"], float) + margin; y = f.get("yaw", 0.0)
        Rz = np.array([[np.cos(y), -np.sin(y), 0], [np.sin(y), np.cos(y), 0], [0, 0, 1]])
        L = (P - c) @ Rz
        inside |= (np.abs(L) < h).all(1)
    return inside


def _pyramid(x, n, mu, com):
    t1 = np.cross(n, [0, 0, 1.0]) if abs(n[2]) < 0.9 else np.cross(n, [1.0, 0, 0])
    t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1)
    cols = []
    for t in (t1, -t1, t2, -t2):
        g = n + mu * t
        cols.append(np.concatenate([g, np.cross(x - com, g) / L_TAU]))
    return np.array(cols).T


def _soft_finger(x, d, mu, r, com):
    """Torsional-friction generators of a soft-finger contact (patch radius r): normal force d with a torque +-mu r about d."""
    base = np.cross(x - com, d)
    return np.stack([np.concatenate([d, (base + s * mu * r * d) / L_TAU]) for s in (1.0, -1.0)], 1)


def env_generators(obj, p, Rm, v, w, faces, com, mu=0.5, tol=0.004, static=False, max_pts=10):
    """Environment contact generators at one reference state. Returns (G (6, k), is_fixture (k,))."""
    X = Rm.apply(obj.hull_pts) + p
    cols, fix = [], []
    for fc in faces:
        d = (X - fc["p"]) @ fc["n"]
        sel = d <= max(d.min(), 0.0) + tol
        if fc["box"] is not None:                              # restrict to the face rectangle
            c, Rz, h = fc["box"]; Lc = (X - c) @ Rz
            other = [a for a in range(3) if a != fc["ax"]]
            sel &= (np.abs(Lc[:, other]) <= h[other] + 0.003).all(1) & (d > -0.01)
        sel &= d < 0.01
        if not sel.any():
            continue
        pts = X[sel]
        if len(pts) > max_pts:
            from bdex.gct.objects import _fps
            pts = _fps(pts, max_pts)
        for x in pts:
            vp = np.zeros(3) if static else v + np.cross(w, x - p)
            vn = vp @ fc["n"]
            if vn > 0.02:                                       # separating
                continue
            vt = vp - vn * fc["n"]
            if np.linalg.norm(vt) > 0.01:                       # sliding: friction opposes the slip
                g = fc["n"] - mu * vt / np.linalg.norm(vt)
                cols.append(np.concatenate([g, np.cross(x - com, g) / L_TAU])[:, None])
            else:
                cols.append(_pyramid(x, fc["n"], mu, com))
            fix += [fc["box"] is not None] * cols[-1].shape[1]
    if not cols:
        return np.zeros((6, 0)), np.zeros(0, bool)
    return np.concatenate(cols, 1), np.asarray(fix, bool)


def required_wrench(obj, p, Rm, v, w, a, al, static=False):
    Iw = Rm.as_matrix() @ obj.inertia @ Rm.as_matrix().T
    r = Rm.apply(obj.com)
    if static:
        a_c = np.zeros(3); tau = np.zeros(3)
    else:
        a_c = a + np.cross(al, r) + np.cross(w, np.cross(w, r))
        tau = Iw @ al + np.cross(w, Iw @ w)
    return np.concatenate([obj.mass * (a_c - G), tau / L_TAU]), p + r


def solve_lp(G_env, G_rob, W, f_max, fix_mask=None, W_match=None, w_match=0.3, drive=None):
    """min |residual|_1 (+ w_match |manipulator wrench - W_match|_1) + 1e-3 robot force, s.t. generator magnitudes >= 0,
    robot normal force <= f_max. drive = (unit twist xi, f_min): the robot's wrench must do positive work along the reference
    twist, W_rob . xi >= f_min (soft, slack counted in the residual): a contact has to drive a motion the object would not make
    on its own. Returns (residual, robot normal force, manipulator wrench)."""
    ne, nr = G_env.shape[1], G_rob.shape[1]
    nv = ne + nr + 12 + (12 if W_match is not None else 0) + (1 if drive is not None else 0)
    c = np.zeros(nv); c[ne:ne + nr] = 1e-3; c[ne + nr:ne + nr + 12] = 1.0
    A = np.zeros((6, nv)); A[:, :ne] = G_env; A[:, ne:ne + nr] = G_rob
    A[:, ne + nr:ne + nr + 6] = np.eye(6); A[:, ne + nr + 6:ne + nr + 12] = -np.eye(6)
    A_eq, b_eq = [A], [W]
    if W_match is not None:
        c[ne + nr + 12:ne + nr + 24] = w_match
        B = np.zeros((6, nv)); B[:, ne:ne + nr] = G_rob
        if fix_mask is not None and fix_mask.any():
            B[:, :ne] = G_env * fix_mask[None]
        B[:, ne + nr + 12:ne + nr + 18] = np.eye(6); B[:, ne + nr + 18:ne + nr + 24] = -np.eye(6)
        A_eq.append(B); b_eq.append(W_match)
    A_ub = np.zeros((1, nv)); A_ub[0, ne:ne + nr] = 1.0; b_ub = [f_max]
    if drive is not None:
        xi, fmin = drive
        c[-1] = 1.0
        row = np.zeros(nv); row[ne:ne + nr] = -(xi @ G_rob); row[-1] = -1.0
        A_ub = np.vstack([A_ub, row]); b_ub.append(-fmin)
        if W_match is not None:
            c[ne + nr + 12:ne + nr + 24] = w_match
    res = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=np.concatenate(A_eq), b_eq=np.concatenate(b_eq), bounds=(0, None), method="highs")
    if res.status != 0:
        return INF, 0.0, np.zeros(6)
    x = res.x
    resid = float(x[ne + nr:ne + nr + 12].sum()) + (float(x[-1]) if drive is not None else 0.0)
    Wm = G_rob @ x[ne:ne + nr] + ((G_env * fix_mask[None]) @ x[:ne] if fix_mask is not None and fix_mask.any() else 0)
    return resid, float(x[ne:ne + nr].sum()), Wm


class Screen:
    """Feasibility of every candidate contact at every keyframe of a retargeted reference, and the mode-sequence search."""

    def __init__(self, obj, eff: Effector, ref, fixtures, s=3.0, dt_key=0.1, max_keys=60, mu_env=0.5, f_push=25.0, f_grasp=60.0,
                 atlas=None, use_M=False, use_W=False, w_M=1.0, w_W=0.3):
        self.obj, self.eff, self.ref, self.fixtures, self.s = obj, eff, ref, list(fixtures), s
        # keyframes uniform in motion progress (1 cm, 6 deg or 0.4 s of teacher time each count as one unit), so that fast
        # parts of the demonstration (a 0.3 s flick) get as many keyframes as long rests
        t = ref["t"]; Rs = wxyz_to_R(ref["quat"])
        dprog = np.linalg.norm(np.diff(ref["pos"], axis=0), axis=1) / 0.01 + (Rs[1:] * Rs[:-1].inv()).magnitude() / np.deg2rad(6) + np.diff(t) / 0.4
        prog = np.concatenate([[0], np.cumsum(dprog)])
        n = int(min(max_keys, max(10, np.ceil(prog[-1]) + 1)))
        self.ki = np.unique(np.searchsorted(prog, np.linspace(0, prog[-1], n)).clip(0, len(t) - 1))
        self.kt = t[self.ki]
        self.atlas = atlas if atlas is not None else obj.atlas()
        self.pairs = grasp_pairs(self.atlas, obj) if eff.can_grasp else []
        self.faces = fixture_faces(fixtures)
        self.mu_env, self.f_push, self.f_grasp = mu_env, f_push, f_grasp
        self.use_M, self.use_W, self.w_M, self.w_W = use_M, use_W, w_M, w_W

    # ------------------------------------------------------------------ per keyframe
    def _state(self, k):
        i = self.ki[k]; r = self.ref; s = self.s
        return r["pos"][i], wxyz_to_R(r["quat"][i]), r["v"][i] / s, r["w"][i] / s, r["a"][i] / s ** 2, r["alpha"][i] / s ** 2

    def geometry_ok(self, p_tcp, R_tcp, face_p=None, extra_body=None, excl=0.012):
        """Reach, approach direction and effector-body collisions (table, fixtures, object at its keyframe pose)."""
        if R_tcp.apply([0, 0, 1.0])[2] > 0.35:                   # the wrist cannot approach from below
            return False
        if np.linalg.norm(p_tcp[:2] - BASE[:2]) > 0.68 or np.linalg.norm(p_tcp - BASE - [0, 0, 0.27]) > 0.78 or p_tcp[2] < -0.01:
            return False
        body = self.eff.body if extra_body is None else extra_body
        if face_p is not None:
            body = body[np.linalg.norm(body - face_p, axis=1) > excl]
        B = R_tcp.apply(body) + p_tcp
        if (B[:, 2] < -0.001).any():
            return False
        if self.fixtures and in_boxes(B, self.fixtures, -0.001).any():
            return False
        Rm, pm = self._cur
        return not self.obj.contains(Rm.inv().apply(B - pm), margin=-0.003).any()

    def run(self, verbose=False):
        nk, A = len(self.kt), self.atlas
        nrm = 4.0 / (self.obj.mass * 9.81)          # LP residuals in units of the object's weight, x4
        nP, nF, nG = len(A["p"]), len(self.eff.faces), len(self.pairs)
        self.push_cost = np.full((nk, nP, nF), INF); self.push_lp = np.full((nk, nP), INF)
        self.grasp_cost = np.full((nk, nG), INF); self.none_cost = np.full(nk, INF); self.static_cost = np.full(nk, INF)
        self.push_psi = np.zeros((nk, nP, nF)); self.grasp_psi = np.zeros((nk, nG)); self.ref_ok = np.ones(nk, bool)
        self.Wman_push = np.zeros((nk, nP, 6)); self.drive_needed = np.zeros(nk, bool)
        for k in range(nk):
            p, Rm, v, w, a, al = self._state(k)
            self._cur = (Rm, p)
            X = Rm.apply(self.obj.hull_pts) + p
            if self.fixtures and in_boxes(X, self.fixtures, -0.007).any():
                self.ref_ok[k] = False
            W, com = required_wrench(self.obj, p, Rm, v, w, a, al)
            Ge, fix = env_generators(self.obj, p, Rm, v, w, self.faces, com, self.mu_env)
            Wt = None
            if self.use_W:
                i = self.ki[k]; Wt = np.concatenate([self.ref["W"][i, :3], self.ref["W"][i, 3:] / L_TAU])
            Ws, _ = required_wrench(self.obj, p, Rm, v, w, a, al, static=True)
            Gs, _ = env_generators(self.obj, p, Rm, v, w, self.faces, com, self.mu_env, static=True)
            self.static_cost[k] = nrm * solve_lp(Gs, np.zeros((6, 0)), Ws, 0.0)[0]
            i_ = self.ki[k]; v0, w0 = self.ref["v"][i_], self.ref["w"][i_]          # teacher-time twist
            moving = np.linalg.norm(v0) > 0.01 or np.linalg.norm(w0) > 0.15
            drive = None
            if moving and self.static_cost[k] < 0.4:                                 # it would stay put without a driving contact
                xi = np.concatenate([v0 + np.cross(w0, com - p), w0 * L_TAU]); xi /= np.linalg.norm(xi)
                drive = (xi, 0.15 * self.obj.mass * 9.81)
            self.drive_needed[k] = drive is not None
            self.none_cost[k] = nrm * solve_lp(Ge, np.zeros((6, 0)), W, 0.0, drive=drive)[0]
            m_teacher = bool(self.ref["manip"][self.ki[k]])
            for i in range(nP):
                Rc = Rm if getattr(self, "contact_R", None) is None else self.contact_R      # oct29 opt-in: non-rolling sphere frame
                x = Rc.apply(A["p"][i]) + p; n = Rc.apply(A["n"][i])
                Gr = _pyramid(x, -n, self.eff.mu, com)
                if getattr(self.eff, "torsion_r", 0.0) > 0:
                    Gr = np.concatenate([Gr, _soft_finger(x, -n, self.eff.mu, self.eff.torsion_r, com)], 1)
                res, f, Wm = solve_lp(Ge, Gr, W, self.f_push, fix, Wt, self.w_W, drive)
                res *= nrm
                self.push_lp[k, i] = res; self.Wman_push[k, i] = Wm
                if res > 3.0:                            # cannot produce the wrench: skip the geometry
                    continue
                for j, face in enumerate(self.eff.faces):
                    best = None
                    for psi in (0.0, 1.2, -1.2, np.pi / 2, -np.pi / 2, np.pi):
                        pt, Rt = self.eff.tcp_from_contact(face, x, -n, psi)
                        if self.geometry_ok(pt, Rt, face["p"]):
                            best = psi; break
                    if best is not None:
                        self.push_psi[k, i, j] = best
                        self.push_cost[k, i, j] = res + 0.01 * f + (self.w_M * (not m_teacher) if self.use_M else 0.0)
            for g, pr in enumerate(self.pairs):
                wd = pr["w"]
                xi = Rm.apply(pr["p1"]) + p; xj = Rm.apply(pr["p2"]) + p
                ni = Rm.apply(pr["n1"]); nj = Rm.apply(pr["n2"])
                Gr = np.concatenate([_pyramid(xi, -ni, 1.0, com), _pyramid(xj, -nj, 1.0, com),
                                     _soft_finger(xi, -ni, 1.0, 0.015, com), _soft_finger(xj, -nj, 1.0, 0.015, com)], 1)
                res, f, _ = solve_lp(Ge, Gr, W, self.f_grasp, fix, Wt, self.w_W, drive)
                res *= nrm
                body = _open_jaw_body(self.eff, wd)
                for psi in (0.0, 1.0, -1.0, 2.0, -2.0, np.pi):
                    pt, Rt = self.eff.tcp_grasp(0.5 * (xi + xj), xj - xi, psi)
                    if self.geometry_ok(pt, Rt, None, body):
                        self.grasp_psi[k, g] = psi
                        self.grasp_cost[k, g] = res + 0.005 * f + (self.w_M * (not m_teacher) if self.use_M else 0.0)
                        break
            if self.use_M:
                self.none_cost[k] += self.w_M * m_teacher
            if verbose:
                print("key %d/%d t=%.2f none %.2f static %.2f push feasible %d grasp feasible %d" % (
                    k, nk, self.kt[k], self.none_cost[k], self.static_cost[k], (self.push_cost[k] < 1).sum(), (self.grasp_cost[k] < 1).sum()), flush=True)
        return self

    # ------------------------------------------------------------------ mode sequences
    def states(self):
        """Flattened state list: 0 = none, then push (i, f), then grasp g."""
        nP, nF = self.push_cost.shape[1:]
        S = [("none",)] + [("push", i, f) for i in range(nP) for f in range(nF)] + [("grasp", g) for g in range(len(self.pairs))]
        C = np.concatenate([self.none_cost[:, None], self.push_cost.reshape(len(self.kt), -1), self.grasp_cost], 1)
        return S, C

    def viterbi(self, C, w_sw=1.5, w_static=2.0):
        nk, nS = C.shape
        D = np.full((nk, nS), INF); bp = np.zeros((nk, nS), int)
        D[0] = C[0] + np.where(np.arange(nS) == 0, 0.0, w_sw + w_static * self.static_cost[0])
        for k in range(1, nk):
            prev = D[k - 1]; jb = int(np.argmin(prev))
            sw = prev[jb] + w_sw + w_static * self.static_cost[k]
            to_none = prev[jb] + 0.2
            stay = prev
            cand = np.where(np.arange(nS) == 0, np.minimum(stay, to_none), np.minimum(stay, sw))
            bp[k] = np.where(np.arange(nS) == 0, np.where(stay <= to_none, np.arange(nS), jb), np.where(stay <= sw, np.arange(nS), jb))
            D[k] = C[k] + cand
        j = int(np.argmin(D[-1])); path = [j]
        for k in range(nk - 1, 0, -1):
            j = int(bp[k, j]); path.append(j)
        return path[::-1], float(D[-1].min())

    def sequences(self, B=6, w_sw=1.5, w_static=2.0, penalty=0.6, min_seg=0.0):
        """Top-B diverse contact sequences: Viterbi, then penalise the contact states used and repeat; plus the best
        grasp-only and push-only sequences when they are different."""
        S, C0 = self.states()
        C0 = np.where(self.ref_ok[:, None], C0, C0 + 50.0)
        out, used = [], np.zeros(C0.shape[1])
        is_g = np.array([s[0] == "grasp" for s in S]); is_p = np.array([s[0] == "push" for s in S])
        variants = [None] * B + ["push"] + (["grasp"] if len(self.pairs) else [])
        patch = np.array([s[1] if s[0] == "push" else (-1 - s[1] if s[0] == "grasp" else -10 ** 6) for s in S])
        for v in variants:
            C = C0 + used[None]
            if v == "push":
                C = C + np.where(is_g, INF, 0)[None]
            if v == "grasp":
                C = C + np.where(is_p, INF, 0)[None]
            path, cost = self.viterbi(C, w_sw, w_static)
            if cost >= INF / 10 or all(S[j][0] == "none" for j in path):
                continue
            raw = float(sum(C0[k, j] for k, j in enumerate(path)))
            segs = self._segments(path, S)
            if min_seg > 0:
                segs = merge_short(segs, min_seg)
            key = tuple((sg["kind"], sg.get("state")) for sg in segs)
            if key not in [o["key"] for o in out]:
                out.append(dict(key=key, cost=raw, segments=segs, variant=v or "viterbi"))
            for j in set(path):                         # penalise every state on the same patch (all faces) / grasp pair
                if j != 0:
                    used[patch == patch[j]] += penalty
        out.sort(key=lambda o: o["cost"])
        return out[:B + 2]

    def _segments(self, path, S):
        segs, k0 = [], 0
        for k in range(1, len(path) + 1):
            if k == len(path) or path[k] != path[k0]:
                st = S[path[k0]]
                t0 = float(self.kt[k0]); t1 = float(self.kt[k]) if k < len(path) else float(self.kt[-1])
                sg = dict(kind=st[0], t0=t0, t1=t1, state=st[1:], k0=k0, k1=k - 1)
                A = self.atlas
                if st[0] == "push":
                    i, f = st[1], st[2]
                    sg.update(i=i, face=f, p_obj=A["p"][i].tolist(), n_obj=A["n"][i].tolist(), psi=float(self.push_psi[k0, i, f]),
                              spread=float(A["spread"][i]))
                elif st[0] == "grasp":
                    pr = self.pairs[st[1]]
                    sg.update(g=int(st[1]), i=pr["i"], width=pr["w"], p_obj=(0.5 * (pr["p1"] + pr["p2"])).tolist(), axis_obj=(pr["p2"] - pr["p1"]).tolist(),
                              psi=float(self.grasp_psi[k0, st[1]]))
                segs.append(sg); k0 = k
        if len(segs) > 1 and segs[-1]["t1"] - segs[-1]["t0"] < 1e-6:
            segs[-2]["t1"] = segs[-1]["t1"]; segs.pop()
        return segs


def merge_short(segs, min_dur):
    """Merge segments shorter than min_dur (teacher time) into a neighbour, keeping the neighbour's contact: every contact
    change costs a full re-approach, so a sequence of very short contacts never loads the object."""
    segs = [dict(g) for g in segs]
    while len(segs) > 1:
        dur = [g["t1"] - g["t0"] for g in segs]
        i = int(np.argmin(dur))
        if dur[i] >= min_dur:
            break
        # prefer the longer neighbour that is a contact
        cand = [j for j in (i - 1, i + 1) if 0 <= j < len(segs)]
        j = max(cand, key=lambda j: (segs[j]["kind"] != "none", dur[j]))
        if j < i:
            segs[j]["t1"] = segs[i]["t1"]
        else:
            segs[j]["t0"] = segs[i]["t0"]; segs[j]["k0"] = segs[i]["k0"]
        segs.pop(i)
    return segs


def _open_jaw_body(eff, width):
    """Body points of the open jaw for a grasp of `width` (fingers outside the object, gripper base behind)."""
    from bdex.gct.effectors import _grid_box
    o = width / 2 + 0.004
    fl = _grid_box(np.array([-0.016, o, -0.0644]), np.array([0.016, o + 0.012, 0.0025]))
    fr = fl * np.array([1, -1, 1])
    base = eff.body[eff.body[:, 2] < -0.0645]
    return np.concatenate([fl, fr, base])
