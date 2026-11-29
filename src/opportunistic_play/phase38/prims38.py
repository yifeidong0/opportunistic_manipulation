"""Phase 3.8 primitive library v38: parameterised CLOSED-LOOP physical operations with entry checks, phases, event termination and bounded
recovery. ONE library is used by play collection, by the learned macro model (its segments are executions of these objects) and by the MPC
(execution and L1 imagination), so training and deployment share the executor contract. The version hash PRIMS38_SHA (sha256 of this file)
is written into every record, model config and controller.

Families (ids describe operations, never objects or outcomes):
  tpivot   direct table pivot: push high on the object so it rotates about its support edge on the table in the fall direction d;
           the contact point follows the measured rotation (rigid arc of the initial contact about the geometric pivot) with a bounded
           lead and a normal preload; moment-sign check tau = u . ((x_c - q) x F) with the simulated contact force; stall -> more preload,
           then abort; release after the centre of mass passes the pivot vertical (post-critical), then settle.
  hpivot   high-edge push with step support: the same controller with the pivot at the object's lower edge that touches the step; entry
           requires the object within 8 mm of the step on the side opposite the push (a 'seat' establishes it); support slide / loss events.
  seat     translate the object against the step until object-step contact and rest (active-contact handoff, no release).
  poke     short localized push (2-6 cm) at a surface point, then release and settle.
  slide    longer push at mid height along a horizontal direction (yaw / position refinement), then release and settle.
  recontact  lift, move above a new surface point, acquire, short push (bounded re-establishment of a lost contact).
Parameters u (object body frame unless stated): family, s (contact point), a (approach direction into the object), psi (tool roll about the
approach axis), delta (preload depth m), ms (speed cap, normalised command), d (fall / push direction, body frame), Phi (target rotation rad,
pivots), L (push length m, pushes), face (tool working face name chosen at preparation), version.
Executor state machine: NAV -> ACQ -> {PIVOT | SEAT | PUSH} -> RELEASE -> SETTLE -> DONE, with per-phase tick limits. step(m, agg) returns the
7-dim action and an info dict (phase, events, done, endpoint). The same step() runs on L1-predicted observations inside the planner."""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX
from opportunistic_play.envs.fixtures import boxes as fx_boxes, nearest_point
from opportunistic_play.envs.robot_controller import POS_STEP, REALIZE, WORKSPACE, body_clearance, delta_action, in_workspace
from opportunistic_play.play.arc import balance, contacts as arc_contacts, pivot_for

PRIMS38_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]
FAMILIES = ("tpivot", "hpivot", "seat", "poke", "slide", "recontact")
FAM_IDX = {f: i for i, f in enumerate(FAMILIES)}
PI = PAIR_IDX
STANDOFF = 0.025
LIMITS = dict(nav=45, acq=30, pivot=110, seat=70, push=60, release=10, settle=22, total=200)
Z = np.array([0.0, 0.0, 1.0])
INCLINED = 0.0   # collection v3 (DECISIONS_61 DW4): probability of an inclined upper-rim contact (approach 30-60 deg below horizontal) for slide / poke / tpivot proposals; 0 = unchanged
ENDPOINTS = ("released_settled", "handoff", "lost", "stalled", "aborted", "timeout", "safety", "no_contact")


def _unit(v):
    v = np.asarray(v, float); n = np.linalg.norm(v); return v / n if n > 1e-9 else v


def _inclined(h, rng):
    """Approach direction from above: horizontal heading h tilted down by 30-60 deg (v3 inclined contacts)."""
    h = np.array([h[0], h[1], 0.0]); h = _unit(h) if np.linalg.norm(h) > 0.2 else np.array([np.cos(t := rng.uniform(-np.pi, np.pi)), np.sin(t), 0.0])
    th = np.radians(rng.uniform(30, 60)); return _unit(np.cos(th) * h - np.sin(th) * Z)


def _perp(a, rng):
    t = np.cross(a, rng.normal(size=3)); n = np.linalg.norm(t)
    return t / n if n > 1e-9 else _unit(np.cross(a, [1.0, 0, 0]))


def u_vec(u):
    """Fixed-length numeric encoding of a primitive parameter dict (body frame): family one-hot(6), s(3), a(3), d(3), psi sin/cos, delta, ms, Phi, L = 22."""
    out = np.zeros(22, np.float32); out[FAM_IDX[u["family"]]] = 1.0
    out[6:9] = u["s"]; out[9:12] = u["a"]; out[12:15] = u.get("d", [0, 0, 0]); out[15] = np.sin(u["psi"]); out[16] = np.cos(u["psi"]); out[17] = u["delta"] / 0.01; out[18] = u["ms"]; out[19] = u.get("Phi", 0.0); out[20] = u.get("L", 0.0) / 0.1; out[21] = 1.0
    return out


def u_json(u):
    return {k: (np.asarray(v, float).round(6).tolist() if isinstance(v, (list, tuple, np.ndarray)) else v) for k, v in u.items()}


# ---------------------------------------------------------------------------- geometry helpers
def step_dir(obj, Rc, p, bx):
    """Horizontal unit direction from the object's centre of mass to the nearest fixture point, and the hull-fixture gap (m); (None, inf) without a fixture."""
    if not bx:
        return None, np.inf
    V = obj.world_vertices(Rc, p); q, d = nearest_point(V, bx); k = int(np.argmin(d)); com = Rc.apply(np.asarray(obj.hull.center_mass, float)) + np.asarray(p, float)
    v = q[k] - com; v[2] = 0.0; return _unit(v) if np.linalg.norm(v) > 1e-6 else None, float(d[k])


def pivot_geometry(obj, Rc, p, d_w, bx=None):
    """Axis (q_w, u_w) of a rotation that tips the object in the horizontal direction d_w, by the Phase 2.8 geometric rule (support boundary, least COM travel), and the critical angle."""
    u_w = _unit(np.cross(Z, d_w)); q_w = pivot_for(obj, Rc, p, u_w, step=(bx[0] if bx else None)); wg, hc, th_c = balance(obj, Rc, p, q_w, u_w)
    return q_w, u_w, float(th_c)


# ---------------------------------------------------------------------------- proposers (geometry only, goal-free unless a direction is given)
def propose(family, m, geom, obj, bx, rng, n=4, d_w=None):
    """n parameter sets of one family at the measured state. d_w: preferred horizontal direction (fall / push), world; random when None."""
    Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); Rb = Rc.inv(); out = []; P, N = obj.surface_p, obj.surface_n; Nw = Rc.apply(N); Pw = Rc.apply(P) + p
    z0 = float(Pw[:, 2].min()); H = float(Pw[:, 2].max()) - z0; sd, gap = step_dir(obj, Rc, p, bx)
    for _ in range(6 * n):
        if len(out) >= n:
            break
        if family in ("tpivot", "hpivot"):
            if family == "hpivot":
                if sd is None:
                    return out
                d = sd if rng.random() < 0.85 else _unit(sd + 0.5 * rng.normal(size=3) * np.array([1, 1, 0]))
            else:
                d = d_w if d_w is not None and rng.random() < 0.8 else np.array([np.cos(t := rng.uniform(-np.pi, np.pi)), np.sin(t), 0.0])
            q_w, u_w, th_c = pivot_geometry(obj, Rc, p, d, bx if family == "hpivot" else None)
            idx, Vh = arc_contacts(obj, Rc, p, q_w, u_w, rng, n=1)
            if not idx:
                continue
            i = int(idx[0]); n_w = Nw[i]; a_w = _unit(-n_w + 0.3 * Vh[i] + rng.normal(0, 0.12, 3)); incl = INCLINED > 0 and rng.random() < INCLINED
            if incl:
                a_w = _inclined(a_w, rng)
            if a_w[2] > 0.2 or a_w[2] < (-0.87 if incl else -0.5) or Pw[i, 2] < z0 + 0.45 * H or Pw[i, 2] > z0 + 0.85 * H:
                continue
            out.append(dict(family=family, s=P[i].copy(), a=Rb.apply(a_w), d=Rb.apply(d), psi=float(rng.uniform(-np.pi, np.pi)), delta=float(rng.uniform(0.004, 0.015)), ms=float(rng.choice([0.4, 0.6, 0.9])), Phi=float(np.radians(rng.uniform(75, 110))), L=0.0, th_crit=th_c, version=PRIMS38_SHA))
        elif family == "seat":
            if sd is None:
                return out
            d = sd; ok = np.where((Nw @ d < -0.5) & (Nw[:, 2] > -0.3) & (Pw[:, 2] > z0 + 0.15 * H) & (Pw[:, 2] < z0 + 0.6 * H))[0]
            if not len(ok):
                return out
            i = int(rng.choice(ok)); a_w = _unit(-Nw[i] + rng.normal(0, 0.1, 3))
            if a_w[2] > 0.45:
                continue
            out.append(dict(family=family, s=P[i].copy(), a=Rb.apply(a_w), d=Rb.apply(d), psi=float(rng.uniform(-np.pi, np.pi)), delta=float(rng.uniform(0.003, 0.010)), ms=float(rng.choice([0.3, 0.4, 0.5])), Phi=0.0, L=float(min(0.15, gap + rng.uniform(0.02, 0.05))), version=PRIMS38_SHA))
        else:
            ok = np.where(Nw[:, 2] > -0.5)[0]
            if family == "slide":
                ok = np.where((Nw[:, 2] > -0.5) & (np.abs(Nw[:, 2]) < 0.6) & (Pw[:, 2] > z0 + 0.2 * H) & (Pw[:, 2] < z0 + 0.7 * H))[0]
                if not len(ok):
                    ok = np.where(Nw[:, 2] > -0.5)[0]
            i = int(rng.choice(ok)); a_w = _unit(-Nw[i] + rng.normal(0, 0.15, 3))
            if INCLINED > 0 and rng.random() < INCLINED:                                            # v3: touch the upper rim from above (low objects, bulky tools)
                up = np.where((Pw[:, 2] > z0 + 0.6 * H) & (Nw[:, 2] > -0.2))[0]
                if len(up):
                    i = int(rng.choice(up)); a_w = _inclined(-Nw[i], rng)
            if a_w[2] > 0.45:
                continue
            if d_w is not None and rng.random() < 0.8:
                d = _unit(np.array([d_w[0], d_w[1], 0.0]))
            else:
                t = _perp(a_w, rng); d = _unit(0.5 * a_w + 0.5 * t) if family != "slide" else _unit(np.array([t[0], t[1], 0.0]) if np.linalg.norm(t[:2]) > 0.1 else [1.0, 0, 0])
                if family == "slide" and (d @ a_w) < 0:
                    d = -d
            if family == "slide" and (d @ a_w) < 0.1:
                d = _unit(d + 0.4 * np.array([a_w[0], a_w[1], 0.0]))
            L = float(rng.uniform(0.02, 0.06)) if family in ("poke", "recontact") else float(rng.uniform(0.04, 0.12))
            out.append(dict(family=family, s=P[i].copy(), a=Rb.apply(a_w), d=Rb.apply(d), psi=float(rng.uniform(-np.pi, np.pi)), delta=float(rng.uniform(0.003, 0.015)), ms=float(rng.choice([0.4, 0.6, 1.0])), Phi=0.0, L=L, version=PRIMS38_SHA))
    return out


# ---------------------------------------------------------------------------- executor
class Prim38:
    def __init__(self, u, geom, obj, bx, cfg=None):
        self.u = u; self.g = geom; self.obj = obj; self.bx = fx_boxes(bx); self.fam = u["family"]; self.c = dict(dict(lead_deg=6.0, lead_max=0.035, crit_margin_deg=6.0, stall_deg=1.0, stall_win=12, delta_step=0.003, delta_max=0.03, moment_n=4, f_min=3.0, max_adj=2, adj_dz=0.012, slide_max_mm=80.0, loss_n=3, reacq=10, retreat=0.05, lift=0.03), **(cfg or {}))
        self.phase = "INIT"; self.t = 0; self.t_phase = 0; self.events = []; self.done = False; self.endpoint = None; self.reason = None; self.settle_ticks = 0; self.prepared = False
        self.theta = 0.0; self.theta_max = 0.0; self.theta_rel = None; self.th_crit = None; self.delta = float(u["delta"]); self.stall = 0; self.wrong = 0; self.lost = 0; self.reacq = 0; self.touched = 0; self.hist = []; self.support_slide = 0.0; self.support_lost = 0; self.handoff = False; self.F_max = 0.0; self.jaw = 1.0; self.ws_hit = 0.0; self.step_seen = False

    # ------------------------------------------------------------------ preparation at the current state: tool pose, navigation waypoints
    def prepare(self, m):
        u = self.u; Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); self.Rc0, self.p0 = Rc, p.copy(); self.jaw = float(m.get("jaw_cmd", 1.0))
        s_w = Rc.apply(np.asarray(u["s"], float)) + p; a_w = Rc.apply(np.asarray(u["a"], float)); d_w = Rc.apply(np.asarray(u.get("d", [0, 0, 0]), float)); self.s_w, self.a_w, self.d_w = s_w, _unit(a_w), d_w
        if self.a_w[2] > 0.45:
            return False, "approach_from_below"
        if self.fam == "hpivot":
            sd, gap = step_dir(self.obj, Rc, p, self.bx)
            if sd is None or gap > 0.008:
                return False, "not_seated"
            if sd @ _unit(np.array([d_w[0], d_w[1], 0.0])) < 0.5:
                return False, "push_not_toward_step"
        if self.fam == "seat" and (not self.bx or step_dir(self.obj, Rc, p, self.bx)[1] > 0.2):
            return False, "no_step_in_reach"
        tcp_p, tcp_R = np.asarray(m["tcp_p"], float), wxyz_to_R(m["tcp_q"]); opts = []
        for f in self.g.faces:
            for psi in [u["psi"] + 2 * np.pi * i / 12 for i in range(12)]:
                p0, R0 = self.g.tcp_from_face(f, s_w - STANDOFF * self.a_w, self.a_w, psi)
                if R0.apply(Z)[2] > -0.7 or p0[2] < self._zf(R0) - 0.004 or not in_workspace(p0) or body_clearance(self.g.body, p0, R0, self.bx[0] if self.bx else None) < -0.002:
                    continue
                opts.append((p0, R0, f, psi))
        if not opts:
            return False, "no_tool_pose"
        pre_p, Rt, face, psi = min(opts, key=lambda o: (o[1] * tcp_R.inv()).magnitude()); self.pre_p, self.Rt, self.face = pre_p, Rt, dict(face); self.u = dict(u, face=face["name"], psi=float(psi))
        self.fp_tcp = np.asarray(face["p"], float)
        top = float(self.obj.world_vertices(Rc, p)[:, 2].max()); z_safe = max(float(pre_p[2]) + 0.03, top + 0.025 + float(self.g.protrusion)); wps = []
        if np.linalg.norm(pre_p[:2] - tcp_p[:2]) > 0.02:
            up = tcp_p.copy(); up[2] = max(z_safe, min(float(tcp_p[2]), z_safe + 0.05)); above = pre_p.copy(); above[2] = z_safe; wps = [(up, tcp_R), (above, Rt)]
        self.wps = wps + [(pre_p, Rt)]; self.k = 0
        for w in self.wps:
            if not in_workspace(w[0]):
                return False, "nav_out_of_workspace"
        self.phase = "NAV"; self.prepared = True; return True, "ok"

    def _zf(self, Rt):
        return 0.003 - float(Rt.apply(self.g.body)[:, 2].min())

    # ------------------------------------------------------------------ helpers
    def _fp(self, m):
        return np.asarray(m["tcp_p"], float) + wxyz_to_R(m["tcp_q"]).apply(self.fp_tcp)

    def _cmd(self, m, x_face, ms=1.0, cap=None):
        """Action carrying the tool face point to world x_face with the fixed tool orientation Rt; translation capped at ms (norm) or per axis (cap)."""
        goal_p = np.asarray(x_face, float) - self.Rt.apply(self.fp_tcp); goal_p[2] = max(goal_p[2], self._zf(self.Rt))
        g2 = np.array([np.clip(goal_p[i], WORKSPACE[k][0] + 0.012, WORKSPACE[k][1] - 0.012) for i, k in enumerate("xyz")]); self.ws_hit = float(np.linalg.norm(g2 - goal_p)); goal_p = g2
        a = delta_action(np.asarray(m["tcp_p"], float), wxyz_to_R(m["tcp_q"]), goal_p, self.Rt, self.jaw, 1.0)
        if cap is not None:
            a[:3] = np.clip(a[:3], -np.asarray(cap), np.asarray(cap))
        n = float(np.linalg.norm(a[:3]))
        if n > ms:
            a[:3] *= ms / n
        return a

    def _ev(self, e):
        self.events.append((int(self.t), e))

    def _finish(self, endpoint, reason):
        self.done = True; self.endpoint = endpoint; self.reason = reason; self.phase = "DONE"; self._ev(f"end:{endpoint}:{reason}")

    def _to_release(self, m, why):
        self._ev("release:" + why); self.theta_rel = float(self.theta); self.phase = "RELEASE"; self.t_phase = 0
        fp = self._fp(m); self.rel_target = fp - self.c["retreat"] * self.a_w + np.array([0, 0, self.c["lift"]])

    # ------------------------------------------------------------------ one control tick
    def step(self, m, agg):
        if not self.prepared or self.done:
            return np.array([0, 0, 0, 0, 0, 0, self.jaw], np.float32), self.info()
        self.t += 1; self.t_phase += 1; Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); in_c = bool(agg["active"][PI["robot"]]); F = float(agg["J"][PI["robot"]]); self.F_max = max(self.F_max, F)
        if self.t > LIMITS["total"]:
            self._finish("timeout", "total_ticks"); return np.array([0, 0, 0, 0, 0, 0, self.jaw], np.float32), self.info()
        a = np.array([0, 0, 0, 0, 0, 0, self.jaw], np.float32)
        if self.phase == "NAV":
            if self.k >= len(self.wps):
                self.phase = "ACQ"; self.t_phase = 0; self._ev("acq")
            else:
                gp, gR = self.wps[self.k]; tcp_p, tcp_R = np.asarray(m["tcp_p"], float), wxyz_to_R(m["tcp_q"])
                if np.linalg.norm(gp - tcp_p) < 0.012 and (gR * tcp_R.inv()).magnitude() < 0.1:
                    self.k += 1
                    return self.step_again(m, agg)
                a = delta_action(tcp_p, tcp_R, gp, gR, self.jaw, 1.0)
                if in_c and self.k == len(self.wps) - 1:
                    self.k += 1
                if self.t_phase > LIMITS["nav"]:
                    self._finish("aborted", "nav_timeout")
            return a, self.info()
        if self.phase == "ACQ":
            if in_c:
                self.touched += 1
                if self.touched >= 1:
                    self._start_core(m, agg); return self._core_action(m, agg, Rc, p, in_c, F), self.info()
            depth = min(STANDOFF + self.delta + 0.02 * min(1.0, self.t_phase / LIMITS["acq"]), STANDOFF + self.delta + 0.02)
            a = self._cmd(m, self.s_w + (depth - STANDOFF) * self.a_w, ms=0.5, cap=(0.5, 0.5, 0.25))
            if self.t_phase > LIMITS["acq"]:
                self._finish("no_contact", "acq_timeout")
            return a, self.info()
        if self.phase in ("PIVOT", "SEAT", "PUSH"):
            return self._core_action(m, agg, Rc, p, in_c, F), self.info()
        if self.phase == "RELEASE":
            fp = self._fp(m); a = self._cmd(m, self.rel_target, ms=1.0)
            if np.linalg.norm(self.rel_target - fp) < 0.01 or self.t_phase >= LIMITS["release"]:
                self.phase = "SETTLE"; self.t_phase = 0; self.calm = 0
            return a, self.info()
        if self.phase == "SETTLE":
            self.settle_ticks += 1; v, w = np.linalg.norm(m["v"]), np.linalg.norm(m["w"]); self.calm = self.calm + 1 if (v < 0.01 and w < 0.05) else 0
            if self.calm >= 3 or self.t_phase >= LIMITS["settle"]:
                self._finish("released_settled" if self.calm >= 3 else "timeout", "settled" if self.calm >= 3 else "settle_timeout")
            return a, self.info()
        return a, self.info()

    def step_again(self, m, agg):
        self.t -= 1; self.t_phase -= 1; return self.step(m, agg)

    # ------------------------------------------------------------------ family cores
    def _start_core(self, m, agg):
        Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); self.R_ref = Rc; self.p_ref = p.copy(); self.t_phase = 0; self.hist = []
        self.x0 = self._fp(m); self.n_in = self.a_w; self.lead_d = 0.0; self.cmd_s = 0.0; self.x_prev = self.x0.copy()
        if self.fam in ("tpivot", "hpivot"):
            d = _unit(np.array([self.d_w[0], self.d_w[1], 0.0])); self.q_w, self.u_w, self.th_crit = pivot_geometry(self.obj, Rc, p, d, self.bx if self.fam == "hpivot" else None); self.phase = "PIVOT"
            # object-anchored geometry: contact anchor, pivot point, axis, push direction and inward normal are stored in the object frame and
            # follow the object's actual motion (sliding included), so the arc and the moment test never use a stale world pivot
            Rb = Rc.inv(); self.x0_b = Rb.apply(self.x0 - p); self.q_b = Rb.apply(self.q_w - p); self.u_b = Rb.apply(self.u_w); self.d_b = Rb.apply(d); self.n_b = Rb.apply(self.n_in)
            V = self.obj.world_vertices(Rc, p); self.piv_ref = V[np.argsort(V[:, 2])[:6]].mean(0); self._ev(f"pivot:crit={np.degrees(self.th_crit):.0f}")
        elif self.fam == "seat":
            self.phase = "SEAT"; self.travel = 0.0; self.d_h = _unit(np.array([self.d_w[0], self.d_w[1], 0.0])); self.step_n = 0; self._ev("seat")
        else:
            self.phase = "PUSH"; self.travel = 0.0; self.dir = _unit(self.d_w); self._ev("push")

    def _core_action(self, m, agg, Rc, p, in_c, F):
        c = self.c
        if getattr(self, "ws_hit", 0.0) > 0.02 and self.phase in ("PIVOT", "PUSH", "SEAT"):
            self._ev("ws_limit")
            if self.phase == "SEAT":
                self._finish("handoff" if in_c else "lost", "ws_limit"); return np.array([0, 0, 0, 0, 0, 0, self.jaw], np.float32)
            self._to_release(m, "ws_limit"); return self._cmd(m, self.rel_target, ms=1.0)
        if self.phase == "PIVOT":
            rv = (Rc * self.R_ref.inv()).as_rotvec(); self.theta = float(rv @ self.u_w); self.theta_max = max(self.theta_max, self.theta); self.hist.append(self.theta)
            V = self.obj.world_vertices(Rc, p); piv = V[np.argsort(V[:, 2])[:6]].mean(0); self.support_slide = max(self.support_slide, 1000 * float(np.linalg.norm((piv - self.piv_ref)[:2])))
            if self.fam == "hpivot":
                st = bool(agg["active"][PI["step"]]); self.step_seen = getattr(self, "step_seen", False) or st
                self.support_lost = self.support_lost + 1 if (self.step_seen and not st) else 0
                if self.support_lost == 5:
                    self._ev("support_lost")
            q_now = Rc.apply(self.q_b) + p; u_now = _unit(Rc.apply(self.u_b)); d_now = _unit(np.array([*Rc.apply(self.d_b)[:2], 0.0])); n_in = _unit(Rc.apply(self.n_b)); x_pred = Rc.apply(self.x0_b) + p
            if in_c and F > c["f_min"]:
                x_c = np.asarray(agg["x_w"][PI["robot"]], float); n_w = np.asarray(agg["n_w"][PI["robot"]], float); tau = float(u_now @ np.cross(x_c - q_now, F * n_w))
                self.wrong = self.wrong + 1 if tau < 0 else 0
                if self.wrong >= c["moment_n"]:
                    self.wrong = 0; self.n_adj = getattr(self, "n_adj", 0) + 1
                    if self.n_adj > c["max_adj"]:
                        self._ev("wrong_moment"); self._to_release(m, "wrong_moment"); return self._cmd(m, self.rel_target, ms=1.0)
                    # the force turns the object the wrong way (typically the tool bears down on the top edge): lower the contact anchor and retry
                    self.x0_b = self.x0_b + Rc.inv().apply([0, 0, -c["adj_dz"]]); self.lead_d = 0.0; self._ev(f"adjust_down:{self.n_adj}")
            if self.support_slide > c["slide_max_mm"] and self.theta < np.radians(10.0):
                self._to_release(m, "slid"); return self._cmd(m, self.rel_target, ms=1.0)
            if self.theta >= self.th_crit + np.radians(c["crit_margin_deg"]) or self.theta >= float(self.u.get("Phi", np.pi / 2)):
                self._to_release(m, "post_critical" if self.theta < float(self.u.get("Phi", np.pi / 2)) else "target"); return self._cmd(m, self.rel_target, ms=1.0)
            if in_c:
                self.lost = 0
            else:
                self.lost += 1
                if self.lost >= c["loss_n"]:
                    self.reacq += 1
                    if self.reacq == 1:
                        self._ev("contact_lost")
                    if self.reacq > c["reacq"]:
                        self._to_release(m, "lost_contact"); return self._cmd(m, self.rel_target, ms=1.0)
            if len(self.hist) > c["stall_win"] and in_c and (self.hist[-1] - self.hist[-1 - c["stall_win"]]) < np.radians(c["stall_deg"]):
                self.stall += 1
                if self.stall % c["stall_win"] == 1:
                    self.delta = min(self.delta + c["delta_step"], c["delta_max"]); self._ev(f"stall:delta={1000 * self.delta:.0f}mm")
                if self.stall > 2 * c["stall_win"] + 6:
                    self._to_release(m, "stalled"); return self._cmd(m, self.rel_target, ms=1.0)
            else:
                self.stall = max(0, self.stall - 1)
            # feed-rate control anchored on the rigid arc: the material contact point predicted from the measured rotation, plus a tangential lead that
            # grows while the object does not rotate (bounded) and a normal preload; the arm's compliance turns the lead into push force
            v_t = d_now; prog = float((x_pred - self.x_prev) @ v_t); self.x_prev = x_pred; feed = float(self.u["ms"]) * POS_STEP * REALIZE
            self.lead_d = float(np.clip(self.lead_d + feed - max(prog, 0.0), 0.0, c["lead_max"]))
            x_des = x_pred + self.lead_d * v_t + (self.delta + (0.01 if self.lost else 0.0)) * n_in
            if self.t_phase > LIMITS["pivot"]:
                self._to_release(m, "pivot_timeout"); return self._cmd(m, self.rel_target, ms=1.0)
            return self._cmd(m, x_des, ms=float(self.u["ms"]))
        if self.phase == "SEAT":
            fp = self._fp(m); st = bool(agg["active"][PI["step"]]); self.step_n = self.step_n + 1 if st else 0; v = float(np.linalg.norm(m["v"]))
            if self.step_n >= 2 and v < 0.02:
                self.handoff = True; self._finish("handoff", "seated"); return np.array([0, 0, 0, 0, 0, 0, self.jaw], np.float32)
            if in_c:
                self.lost = 0; self.travel = float((fp - self.x0) @ self.d_h)
            else:
                self.lost += 1
                if self.lost > c["reacq"]:
                    self._finish("lost", "lost_contact"); return np.array([0, 0, 0, 0, 0, 0, self.jaw], np.float32)
            if self.travel >= float(self.u["L"]) or self.t_phase > LIMITS["seat"]:
                self._finish("handoff" if in_c else "lost", "seat_no_support" if self.travel >= float(self.u["L"]) else "seat_timeout"); return np.array([0, 0, 0, 0, 0, 0, self.jaw], np.float32)
            self.cmd_s = min(self.cmd_s + float(self.u["ms"]) * POS_STEP * REALIZE, float(self.u["L"]) + 0.02); x_des = self.x0 + self.cmd_s * self.d_h + self.delta * self.n_in; return self._cmd(m, x_des, ms=float(self.u["ms"]))
        if self.phase == "PUSH":
            fp = self._fp(m)
            if in_c:
                self.lost = 0; self.travel = float((fp - self.x0) @ self.dir)
            else:
                self.lost += 1
                if self.lost > c["reacq"]:
                    self._to_release(m, "lost_contact"); return self._cmd(m, self.rel_target, ms=1.0)
            if self.travel >= float(self.u["L"]) or self.t_phase > LIMITS["push"]:
                self._to_release(m, "length" if self.travel >= float(self.u["L"]) else "push_timeout"); return self._cmd(m, self.rel_target, ms=1.0)
            self.cmd_s = min(self.cmd_s + float(self.u["ms"]) * POS_STEP * REALIZE, float(self.u["L"]) + 0.02); x_des = self.x0 + self.cmd_s * self.dir + self.delta * self.n_in; return self._cmd(m, x_des, ms=float(self.u["ms"]))
        return np.array([0, 0, 0, 0, 0, 0, self.jaw], np.float32)

    def info(self):
        return dict(phase=self.phase, done=self.done, endpoint=self.endpoint, reason=self.reason, t=self.t, events=self.events, theta_deg=float(np.degrees(self.theta)), theta_max_deg=float(np.degrees(self.theta_max)), theta_rel_deg=(None if self.theta_rel is None else float(np.degrees(self.theta_rel))), th_crit_deg=(None if self.th_crit is None else float(np.degrees(self.th_crit))), delta=self.delta, support_slide_mm=self.support_slide, handoff=self.handoff, settle_ticks=self.settle_ticks, F_max=self.F_max, version=PRIMS38_SHA)
