"""Quasi-static contact model (Phase 2.8): a small physics predictor of one primitive, object-agnostic by construction. The tool's points move along the primitive's path; when one enters the
object's hull the object moves just enough to clear it. Three motions compete, as in planar pushing and tipping analysis:
  slide: planar motion on the support, limit-surface mapping from contact force to twist, sticking or sliding contact (Mason; Lynch and Mason);
  tip / roll: rotation about the support point farthest along the push, when the push can exceed the tipping moment before the support friction gives way; a fixture that blocks the slide gives the same pivot;
  stay: a contact pressing into the support transmits no planar motion.
After the path, gravity settles the object. Inputs are hull geometry, tool points and a handful of global parameters (friction, pressure spread) fitted from play data, so nothing depends on the identity of an object or tool."""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

DEF = dict(mu_tool=0.6, mu_table=0.6, c_scale=0.6, tip_scale=1.0, step=0.004, g_step=np.radians(6.0), n_press=0.5)


def rot(ax, ang):
    ax = np.asarray(ax, float); n = np.linalg.norm(ax)
    if n < 1e-12 or abs(ang) < 1e-12:
        return np.eye(3)
    x, y, z = ax / n; c, s = np.cos(ang), np.sin(ang); C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def tool_path(To, Rc, com, th, pre_p, spacing=0.004):
    """TCP path of a primitive relative to the initial centre of mass, resampled at equal spacing: approach, then the straight or arc leg, then a continued second leg."""
    com = np.asarray(com, float); a_w = Rc @ np.asarray(th["a"], float); pre = np.asarray(pre_p, float) - com; con = pre + (0.025 + float(th["delta"])) * a_w; arc = th.get("arc"); key = [pre, con]
    if arc:
        q = Rc @ (np.asarray(arc["q"], float) - To["com"]); u = Rc @ np.asarray(arc["u"], float); key += [q + rot(u, float(arc["Phi"]) * k / 8) @ (con - q) for k in range(1, 9)]
    else:
        v_w = Rc @ np.asarray(th["v"], float); end = con + float(th["L"]) * v_w; key.append(end)
        if th.get("leg2") == "continue" and th.get("v2") is not None and float(th.get("L2", 0)) > 0:
            key.append(end + float(th["L2"]) * (Rc @ np.asarray(th["v2"], float)))
    key = np.asarray(key); seg = np.linalg.norm(np.diff(key, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)]); n = max(2, int(s[-1] / spacing)); ss = np.linspace(0, s[-1], n)
    return np.stack([np.interp(ss, s, key[:, i]) for i in range(3)], 1)


def _support(Vw, band=0.003):
    z0 = Vw[:, 2].min(); return Vw[Vw[:, 2] < z0 + band], z0


def _inside(q, S):
    """Is q (2-D) inside the convex hull of support points S?"""
    if len(S) < 3:
        return False
    c = S.mean(0); a = np.arctan2(*(S - c).T[::-1]); P = S[np.argsort(a)]; e = np.roll(P, -1, 0) - P; d = q - P; return bool(((e[:, 0] * d[:, 1] - e[:, 1] * d[:, 0]) > -1e-4).all())


def _box_hit(Vw, bc, bh, m=0.0):
    ins = bh + m - np.abs(Vw - bc); pen = ins.min(1); i = int(pen.argmax()); return (float(pen[i]), i) if pen[i] > 0 else (0.0, -1)


def settle(Rm, x, V, z_table, P, fix=None):
    """Gravity after the push: while the centre of mass is outside the support, rotate about the support boundary toward the centre of mass."""
    for _ in range(40):
        Vw = V @ Rm.T + x; S, z0 = _support(Vw, 0.004); x = x + np.array([0, 0, z_table - z0]); Vw[:, 2] += z_table - z0; S = S + np.array([0, 0, z_table - z0]); c = S[:, :2].mean(0); q = x[:2]
        if _inside(q, S[:, :2]):
            break
        d = q - c; n = np.linalg.norm(d)
        if n < 1e-4:
            break
        d = np.array([d[0] / n, d[1] / n, 0.0]); e = S[np.argmax(S @ d)].copy(); a = np.cross([0, 0, 1.0], d); Q = rot(a, P["g_step"]); Rm = Q @ Rm; x = e + Q @ (x - e)
    return Rm, x


def simulate(To, Tt, Rc, com, th, pre_p, pre_R, fix=None, params=None):
    """Predicted end pose of one primitive. Rc: rotation matrix; com: world centre of mass; pre_R: tool rotation (matrix). Everything inside is relative to the initial centre of mass.
    Returns rotation of the object (world rotvec), displacement, flags (touched, tipped, blocked)."""
    P = dict(DEF, **(params or {})); com = np.asarray(com, float); path = tool_path(To, Rc, com, th, pre_p, P["step"]); D = pre_R @ Tt["pts"].T; D = D.T; A = To["A"]; B = To["B"]; V = To["V"]; g = 9.81; m = float(To["mass"]); Rm = Rc.copy(); x = np.zeros(3); z_table = -com[2]; touched = tipped = blocked = jam = False; bc = bh = None
    if fix is not None:
        bc = np.asarray(fix[0], float) - com; bh = np.asarray(fix[1], float)
    for t in range(1, len(path)):
        X = path[t] + D; Xb = (X - x) @ Rm; S = Xb @ A.T - B; sd = S.max(1); k = int(sd.argmin())
        if sd[k] >= -1e-4:
            continue
        touched = True; depth = -float(sd[k]); i = int(S[k].argmax()); n = Rm @ A[i]; c = X[k]; r = c - x; v_tool = path[t] - path[t - 1]; nxy = n[:2]; nn = float(np.linalg.norm(nxy))
        if n[2] > P["n_press"]:                                              # the tool lands on an upward-facing surface: the support takes the load, the force limit stops the path (measured: long timeouts, no motion)
            jam = True; break
        if nn < 0.2:
            continue
        nh = -nxy / nn; Vw = V @ Rm.T + x; Sp, z0 = _support(Vw); cs = float(np.sqrt(np.mean(((Sp[:, :2] - x[:2]) ** 2).sum(1)) + 0.25 * np.mean(To["half"][:2]) ** 2)) * P["c_scale"] / 0.6; c2 = cs * cs
        rx, ry = r[0], r[1]; M = np.array([[1 + ry * ry / c2, -rx * ry / c2], [-rx * ry / c2, 1 + rx * rx / c2]]); need = depth / nn; vp = v_tool[:2].copy(); vn = float(vp @ nh)
        vp = vp * min(need / vn, 1.5) if vn > 1e-6 else nh * need
        f = np.linalg.solve(M, vp); fn = float(f @ nh); t_h = np.array([-nh[1], nh[0]]); ft = float(f @ t_h)
        if fn <= 0 or abs(ft) > P["mu_tool"] * fn:                            # outside the friction cone: slip along the cone edge
            e = nh + np.sign(ft if abs(ft) > 0 else 1.0) * P["mu_tool"] * t_h; f = e * (float(vp @ nh) / max(float((M @ e) @ nh), 1e-6))
        fl = float(np.linalg.norm(f)); d3 = np.array([f[0] / max(fl, 1e-9), f[1] / max(fl, 1e-9), 0.0]); e_i = int(np.argmax(Sp @ d3)); ep = Sp[e_i]; w = float((ep - x) @ d3); h = float(c[2] - z0); F_slide = P["mu_table"] * m * g; tip = P["tip_scale"] * F_slide * h > m * g * max(w, 0.0); hit = 0.0
        if bc is not None and not tip:                                        # a fixture that stops the slide becomes the pivot
            om = (rx * f[1] - ry * f[0]) / c2; Rt = rot([0, 0, 1.0], om); Vt = (V @ Rm.T) @ Rt.T + x + np.array([f[0], f[1], 0.0]); hit, vi = _box_hit(Vt, bc, bh)
            if hit > 0:
                ep = np.clip(Vt[vi], bc - bh, bc + bh); blocked = True; tip = float((c - ep)[2]) > 0.005
                if not tip:
                    continue
        if tip:
            a = np.cross([0, 0, 1.0], d3); rc = c - ep; lever = float(np.cross(a, rc) @ (-n))
            if lever > 1e-4:
                ang = min(depth / lever, 0.2); Q = rot(a, ang); Rm = Q @ Rm; x = ep + Q @ (x - ep); tipped = True; continue
        om = (rx * f[1] - ry * f[0]) / c2; Q = rot([0, 0, 1.0], om); Rm = Q @ Rm; x = x + np.array([f[0], f[1], 0.0])
    if touched and not jam:
        Rm, x = settle(Rm, x, V, z_table, P, fix)
    return R.from_matrix(Rm @ Rc.T).as_rotvec(), x, touched, tipped, blocked, jam
