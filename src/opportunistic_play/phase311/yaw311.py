"""Phase 3.11 contact-closed yaw primitive ('yawarc'; CLAUDE_INSTRUCTIONS_311 §6 'Yaw'). Added 2026-11-17 after the interface smoke test of
the coverage oracle (cell s311_1_20_0): after a successful tip the remaining error was a 150-170 deg rotation about the vertical, and the
open-loop eccentric pushes of the pool turn the object only tens of degrees per execution.

Executor: Prim38's PIVOT controller with the rotation axis set to the world vertical through the centre of mass (sign = desired yaw
direction): the contact is acquired on a side face at a horizontal lever arm, the commanded contact point follows the object-anchored
contact under the MEASURED rotation about the vertical plus a bounded tangential lead and a normal preload; moment-sign check about the
vertical, stall -> more preload then release, slide-without-rotation -> release, release when the measured yaw reaches Phi, then settle.
No post-critical release (th_crit = inf). Support face is preserved by construction of the contact (20-60 % height, horizontal push).
Proposer: side points whose inward horizontal normal gives the requested torque sign with a large lever arm; Phi in {35, 70, 110} deg."""
from __future__ import annotations

import numpy as np

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.phase38.prims38 import PRIMS38_SHA, Prim38

Z = np.array([0.0, 0.0, 1.0])


def _unit(v):
    v = np.asarray(v, float); n = float(np.linalg.norm(v)); return v / n if n > 1e-12 else v


class YawArc311(Prim38):
    VERSION = "yawarc_v1"

    def __init__(self, u, geom, obj, bx, cfg=None):
        u = dict(u); u.setdefault("Phi", np.radians(70.0)); super().__init__(dict(u, family="tpivot"), geom, obj, bx, dict(dict(slide_max_mm=120.0, stall_win=10), **(cfg or {})))
        self.u = dict(u, family="yawarc"); self.fam = "yawarc"; self.sign = float(u.get("yaw_sign", 1.0))

    def _start_core(self, m, agg):
        Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); self.R_ref = Rc; self.p_ref = p.copy(); self.t_phase = 0; self.hist = []
        self.x0 = self._fp(m); self.n_in = self.a_w; self.lead_d = 0.0; self.cmd_s = 0.0; self.x_prev = self.x0.copy()
        com = p + Rc.apply(np.asarray(self.obj.hull.center_mass, float)); self.q_w = np.array([com[0], com[1], self.x0[2]]); self.u_w = self.sign * Z; self.th_crit = np.inf
        r = self.x0 - self.q_w; r[2] = 0.0; d = _unit(np.cross(self.u_w, r)) if np.linalg.norm(r) > 1e-4 else _unit(np.array([self.d_w[0], self.d_w[1], 0.0]))
        Rb = Rc.inv(); self.x0_b = Rb.apply(self.x0 - p); self.q_b = Rb.apply(self.q_w - p); self.u_b = Rb.apply(self.u_w); self.d_b = Rb.apply(d); self.n_b = Rb.apply(self.n_in)
        V = self.obj.world_vertices(Rc, p); self.piv_ref = V[np.argsort(V[:, 2])[:6]].mean(0); self.phase = "PIVOT"; self._ev(f"yawarc:sign={self.sign:+.0f}:lever={1000 * np.linalg.norm(r):.0f}mm")


def propose_yawarc(m, g, obj, bx, rng, signs=(1.0, -1.0), per_sign=2, phis_deg=(35.0, 70.0, 110.0)):
    """Contact on a side face (|n_z| < 0.35, 20-60 % height) whose inward horizontal normal d gives torque sign(r x d)_z = sign with a lever
    arm in the top sixth; approach along the inward normal; push direction = the inward normal."""
    Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); Rb = Rc.inv(); P, N = obj.surface_p, obj.surface_n; Pw = Rc.apply(P) + p; Nw = Rc.apply(N)
    com = p + Rc.apply(np.asarray(obj.hull.center_mass, float)); z0 = float(Pw[:, 2].min()); H = float(Pw[:, 2].max()) - z0
    ok = np.where((np.abs(Nw[:, 2]) < 0.35) & (Pw[:, 2] > z0 + 0.2 * H) & (Pw[:, 2] < z0 + 0.6 * H))[0]; out = []
    if not len(ok):
        return out
    dn = -Nw[ok].copy(); dn[:, 2] = 0.0; dn = dn / np.maximum(np.linalg.norm(dn, axis=1, keepdims=True), 1e-9); r = Pw[ok] - com; r[:, 2] = 0.0; tz = np.cross(r, dn)[:, 2]
    for sign in signs:
        good = ok[sign * tz > 0]; tzg = (sign * tz)[sign * tz > 0]
        if not len(good):
            continue
        cand = good[np.argsort(-tzg)][: max(3, len(good) // 6)]
        for i in rng.choice(cand, size=min(per_sign, len(cand)), replace=False):
            d = -Nw[i].copy(); d[2] = 0.0; d = _unit(d); a_w = _unit(-Nw[i] + rng.normal(0, 0.05, 3)); a_w[2] = min(a_w[2], 0.2)
            out.append(dict(family="yawarc", tag="yawarc", yaw_sign=float(sign), s=P[i].copy(), a=Rb.apply(_unit(a_w)), d=Rb.apply(d), psi=float(rng.uniform(-np.pi, np.pi)), delta=float(rng.uniform(0.004, 0.010)), ms=0.5,
                            Phi=float(np.radians(rng.choice(phis_deg))), L=0.0, version=YawArc311.VERSION, prims38=PRIMS38_SHA))
    return out
