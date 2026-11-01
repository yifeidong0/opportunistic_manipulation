"""Rotation-following contact (Phase 2.8): the tool moves along the arc its contact point would trace if the object rotated rigidly about a feasible pivot.
The pivot is found by geometry only: among the centre-of-mass projection and the current support points, the axis position that keeps the rotated hull above the
table with the least centre-of-mass motion. A vertical axis therefore lands at the centre of mass and a horizontal axis at the support boundary, with no threshold,
no goal class and no object knowledge. Contact points are surface points whose normal opposes the arc velocity, so the tool pushes instead of pulling."""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R


def verts(obj, n=96):
    V = np.asarray(obj.hull.vertices, float)
    return V[np.linspace(0, len(V) - 1, n).astype(int)] if len(V) > n else V


def pivot_for(obj, Rc, p, u_w, probe=np.radians(10.0), step=None):
    """Point on the axis (world) for a rotation about unit vector u_w. Candidates: the centre-of-mass projection, the current support points and, with a fixture in the scene,
    the fixture points the object is close to. Cost: penetration of the table and the fixture after a small rotation, then centre-of-mass travel. Returns q_w."""
    com_b = np.asarray(obj.hull.center_mass, float); W = Rc.apply(verts(obj)) + np.asarray(p, float); com = Rc.apply(com_b) + np.asarray(p, float); z0 = W[:, 2].min()
    S = W[W[:, 2] < z0 + 0.004]
    if len(S) > 16:
        S = S[np.linspace(0, len(S) - 1, 16).astype(int)]
    cand = [np.array([com[0], com[1], z0])] + list(S); bc = bh = None
    for box in ([] if step is None else step if isinstance(step, (list, tuple)) else [step]):
        bc = np.asarray(box["center"], float); bh = np.asarray(box["half"], float); q_ = np.clip(W, bc - bh, bc + bh); d = np.linalg.norm(q_ - W, axis=1)
        cand += list(q_[np.argsort(d)[:6]][d[np.argsort(d)[:6]] < 0.02])
    Rp = R.from_rotvec(np.asarray(u_w) * probe); best = None
    for q in cand:
        Wr = Rp.apply(W - q) + q; low = z0 - Wr[:, 2].min(); comr = Rp.apply(com - q) + q; move = float(np.linalg.norm(comr - com)); cost = 50.0 * max(0.0, low - 0.0015) + move
        if bc is not None:
            ins = np.abs(Wr - bc) - bh; pen = float(np.clip(-ins.max(1), 0, None).max()); cost += 50.0 * max(0.0, pen - 0.0015)
        if best is None or cost < best[0]:
            best = (cost, q)
    return best[1]


def balance(obj, Rc, p, q_w, u_w):
    """For a rotation about a non-vertical axis: horizontal distance of the centre of mass from the axis, its height above the axis, and the angle at which it stands over the axis."""
    com = Rc.apply(np.asarray(obj.hull.center_mass, float)) + np.asarray(p, float); r = com - q_w; r = r - (r @ u_w) * u_w; wg = float(np.linalg.norm(r[:2])); hc = float(max(r[2], 1e-4)); return wg, hc, float(np.arctan2(wg, hc))


def contacts(obj, Rc, p, q_w, u_w, rng, n=1, min_push=0.2, w_drive=0.7, mu=0.6):
    """Surface samples the tool can move the object through, reachable from above / the side, chance proportional to squared lever arm. Two mechanisms: pushing (normal against the arc
    velocity) and friction drive (an upward-facing surface moving tangentially: the tool presses and drags, which also raises the friction at the support).
    For a tip the object must turn before it slides: a side push at height h can do that when mu h exceeds the distance from the centre of mass to the axis, so such contacts are preferred. Returns indices."""
    P = Rc.apply(obj.surface_p) + np.asarray(p, float); N = Rc.apply(obj.surface_n); V = np.cross(u_w, P - q_w); sp = np.linalg.norm(V, axis=1); Vh = V / np.maximum(sp[:, None], 1e-9); nv = (N * Vh).sum(1); far = sp > 0.25 * float(np.median(sp))
    push = (nv < -min_push) & (N[:, 2] > -0.5) & far; drive = (N[:, 2] > 0.5) & (np.abs(nv) < 0.5) & far; w = (sp ** 2) * (push + w_drive * (drive & ~push))
    if abs(u_w[2]) < 0.7:
        wg, _, _ = balance(obj, Rc, p, q_w, u_w); w = w * (0.1 + (mu * (P[:, 2] - q_w[2]) > wg))
    if w.sum() <= 0:
        return [], Vh
    w = w / w.sum(); return list(rng.choice(len(P), size=min(n, int((w > 0).sum())), replace=False, p=w)), Vh


def arc_theta(obj, Rc, p, q_w, u_w, Phi, i, Vh, rng, ms=None, delta=None):
    """Theta for surface sample i, rotation angle Phi (rad, signed by u_w) about (q_w, u_w). All vectors in the body frame, arc stored with the pivot in the body frame."""
    Rb = Rc.inv(); n_w = Rc.apply(obj.surface_n[i]); s_b = obj.surface_p[i]; s_w = Rc.apply(s_b) + np.asarray(p, float); v_w = Vh[i]
    a_w = -n_w + 0.3 * v_w + rng.normal(0, 0.12, 3); a_w = a_w / np.linalg.norm(a_w); L = float(np.linalg.norm(np.cross(u_w, s_w - q_w)) * abs(Phi))
    return dict(s=s_b.copy(), a=Rb.apply(a_w), v=Rb.apply(v_w), L=L, delta=float(rng.uniform(0.004, 0.018) if delta is None else delta), ms=float(rng.choice([0.4, 0.6, 0.9]) if ms is None else ms), w=np.array([0, 0, 1.0]), phi=0.0, v2=None, L2=0.0, leg2="none", s2=None, psi=float(rng.uniform(-np.pi, np.pi)), face=None,
                arc=dict(q=Rb.apply(np.asarray(q_w) - np.asarray(p, float)).tolist(), u=Rb.apply(u_w).tolist(), Phi=float(abs(Phi))))


def arc_points(con_p, q_w, u_w, Phi, n=6):
    """Waypoints of the rigid rotation of the contact point, from the contact position."""
    return [q_w + R.from_rotvec(u_w * Phi * (k + 1) / n).apply(con_p - q_w) for k in range(n)]


def rising_push(obj, Rc, p, d_w, rng, n=4, zmin=0.45):
    """Straight push along the horizontal direction d_w with a rising slope, on a trailing face, in the upper part of the object. With nothing in the way it tips a tall object; against a blocker the
    object turns about the blocker, the tool rides under the rising edge and carries it past balance (measured: a flat can against the 15 mm step, 95 deg, settled). The blocker needs no special case."""
    P = Rc.apply(obj.surface_p) + np.asarray(p, float); N = Rc.apply(obj.surface_n); z0 = float(P[:, 2].min()); H = float(P[:, 2].max()) - z0; ok = ((N @ d_w) < -0.5) & (N[:, 2] > -0.3) & (N[:, 2] < 0.6) & (P[:, 2] > z0 + zmin * H)
    if not ok.any():
        return []
    Rb = Rc.inv(); out = []
    for i in rng.choice(np.where(ok)[0], size=min(n, int(ok.sum())), replace=False):
        slope = float(rng.choice([0.0, 0.2, 0.35])); v = d_w + np.array([0, 0, slope]); v = v / np.linalg.norm(v); a = d_w + np.array([0, 0, -0.1]); a = a / np.linalg.norm(a)
        out.append(dict(s=obj.surface_p[i].copy(), a=Rb.apply(a), v=Rb.apply(v), L=float(rng.uniform(0.08, 0.16)), delta=float(rng.uniform(0.004, 0.012)), ms=float(rng.choice([0.3, 0.4])), w=np.array([0, 0, 1.0]), phi=0.0, v2=None, L2=0.0, leg2="none", s2=None, psi=float(rng.uniform(-np.pi, np.pi)), face=None))
    return out
