"""Module 4 (execution): contact-anchored reference tracking on the bounded EE-delta action interface.

A plan is a sequence of contact segments over the teacher's (retargeted) object trajectory X_ref(tau). In a push segment
the effector face is placed at an object-frame contact point c (from the atlas, shifted on the surface) and the TCP target
is the pose that puts the face at X_ref(tau + lead) c, pressed `depth` along the push direction d = R(-n + a t1 + b t2):
the object is driven along the teacher's motion through that one contact; a lag of the object adds penetration (force).
In a grasp segment the TCP follows X_ref(tau) T_obj_tcp with the jaw closed. Between segments the effector releases,
retreats above everything and re-approaches; the reference clock tau stops during transitions and slows down when the
object lags (it never runs ahead of the object). Each segment re-anchors the reference on the measured object pose and
hands back to the absolute reference by the end of the segment.
"""

from __future__ import annotations

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R, Slerp

from bdex.contact_redistribution.executor import ROT_SIGN, TRACK_GAIN
from bdex.gct.motion import R_to_wxyz, wxyz_to_R

POS_STEP, ROT_STEP = 0.02, 0.08
DT = 0.05
SLIDE_PITCH, SLIDE_LEN = np.deg2rad(12.0), 0.10          # slide-under approach: ramp pitch of the working face, insertion length
COMPLY_F, COMPLY_BACK = (20.0, 40.0), 0.003              # compliance: force band (N) and back-off at the upper limit (m)


def _act(p_now, R_now, p_goal, R_goal, jaw, gain=TRACK_GAIN):
    dp = np.clip((p_goal - p_now) / POS_STEP * gain, -1, 1)
    rv = (R_goal * R_now.inv()).as_rotvec() / ROT_STEP * gain
    rv = rv / max(1.0, np.linalg.norm(rv)) * ROT_SIGN
    return np.concatenate([dp, rv, [jaw]])


class RefTraj:
    def __init__(self, ref):
        self.t = np.asarray(ref["t"], float); self.pos = np.asarray(ref["pos"], float)
        self.slerp = Slerp(self.t, wxyz_to_R(ref["quat"]))
        self.T = float(self.t[-1])

    def __call__(self, tau):
        tau = float(np.clip(tau, 0, self.T))
        p = np.array([np.interp(tau, self.t, self.pos[:, k]) for k in range(3)])
        return p, self.slerp([tau])[0]


class Tracker:
    """Single-env plan executor (numpy). `step(m)` takes the measurement dict of GCTEnv.measure() and returns the action."""

    def __init__(self, env, eff, obj, ref, plan, fixtures=()):
        if plan.get("fixed_frame"):                     # oct29 opt-in: a sphere's contact frame does not roll (constant orientation)
            ref = dict(ref, quat=np.repeat(np.asarray(ref["quat"], float)[:1], len(ref["quat"]), 0))
        self.u, self.eff, self.obj, self.ref = env, eff, obj, RefTraj(ref)
        self.plan = plan
        self.segs = [s for s in plan["segments"]]
        self.s = float(plan.get("s", 3.0)); self.lead = float(plan.get("lead", 0.1)); self.kfb = float(plan.get("k_fb", 0.5))
        self.fx_top = max([f["center"][2] + f["half"][2] for f in fixtures] + [0.0])
        self.k = 0; self.phase = "start"; self.tau = 0.0; self.wps = []; self.cnt = 0; self.jaw = 1.0
        self.done = False; self.settle = 0
        # force-regulated pushes (plan["force_ctl"]): the penetration is an integrator that holds the measured robot force along
        # the push direction at the segment's target force f_target (N); otherwise the penetration depth is the plan parameter
        self.force_ctl = bool(plan.get("force_ctl", False)); self.pen = 0.003; self.k_pen = 1e-4
        # contact recovery (plan["recover"]): a contact segment whose object lags (> 2 cm or 15 deg) with no robot force for 0.5 s is
        # restarted from the current reference time: re-anchor on the measured pose, re-approach the same contact (at most twice)
        self.recover = bool(plan.get("recover", False)); self.lost = 0; self.n_recover = 0; self.recoveries = 0
        self.body_min = {}
        self.fixtures = list(fixtures)
        self.slide = bool(plan.get("slide", False)); self.slides = 0      # plan["slide"]: slide-under approach for underside contacts
        # plan["comply"]: above COMPLY_F[0] N of robot force the lag compensation, the look-ahead, the press depth and the reference
        # clock fade out; at COMPLY_F[1] N the face backs off COMPLY_BACK along the push direction (a blocked object is not driven harder)
        self.comply = bool(plan.get("comply", False)); self.cw = 1.0

    # ------------------------------------------------------------------ helpers
    def _anchor(self, m, seg):
        """Re-anchoring at segment start: offset of the measured pose from the reference pose at t0."""
        self.p_r0, R_r0 = self.ref(seg["t0"])
        self.D_R = wxyz_to_R(m["q"]) * R_r0.inv(); self.D_p = m["p"] - self.p_r0

    def _ref_anch(self, tau, seg):
        """X'(tau): the reference re-anchored on the measured start pose of this segment, the anchor weight falling from 1
        at t0 to 0 at t1 (the displacement since t0 is rotated by the blended anchor rotation about the start position)."""
        p, Rr = self.ref(tau)
        w = 0.0 if seg["t1"] <= seg["t0"] else 1.0 - float(np.clip((tau - seg["t0"]) / (seg["t1"] - seg["t0"]), 0, 1))
        DR = R.from_rotvec(w * self.D_R.as_rotvec())
        return self.p_r0 + w * self.D_p + DR.apply(p - self.p_r0), DR * Rr

    def _push_target(self, tau, seg, m, lead=True):
        p_r, R_r = self._ref_anch(tau + ((self.cw if self.comply else 1.0) * self.lead if lead else 0.0), seg)
        c, n = np.asarray(seg["p_obj"]), np.asarray(seg["n_obj"])
        d = R_r.apply(np.asarray(seg["d_obj"]))
        pc = R_r.apply(c) + p_r
        w = self.cw if self.comply else 1.0                      # compliance weight (1 = free, 0 = at the force limit)
        if lead and self.kfb > 0:                                # lag compensation (object behind its reference)
            p0, R0 = self._ref_anch(tau, seg)
            pm = wxyz_to_R(m["q"]).apply(c) + m["p"]
            pc = pc + w * self.kfb * (R0.apply(c) + p0 - pm)
        face = self.eff.faces[seg["face"]]
        if not hasattr(self, "R_obj_tcp"):
            _, Rt = self.eff.tcp_from_contact(face, pc, d, seg.get("psi", 0.0))
            self.R_obj_tcp = R_r.inv() * Rt; self.R_fix = Rt
        beta = float(seg.get("beta", 0.5))
        Rf = R_r * self.R_obj_tcp
        Rt = Slerp([0, 1], R.concatenate([self.R_fix, Rf]))([beta])[0]
        p_face = pc + (w * (self.pen if self.force_ctl else seg.get("depth", 0.005)) - COMPLY_BACK * (1.0 - w)) * d
        return p_face - Rt.apply(face["p"]), Rt, d

    def _grasp_target(self, tau, seg):
        p_r, R_r = self._ref_anch(tau, seg)
        return R_r.apply(self.T_p) + p_r, R_r * self.T_R

    def _z_safe(self, m, Rt):
        top = float((wxyz_to_R(m["q"]).apply(self.obj.hull_pts)[:, 2] + m["p"][2]).max())
        low = float(Rt.apply(self.eff.body)[:, 2].min())
        return max(top, self.fx_top) + 0.04 - low

    def _slide_under(self, seg, m, g_p, g_R):
        """Slide-under approach for a contact on the object's underside while it rests on the table (world normal pointing
        down, contact within 1 cm of the table): the effector comes in edge-first along the table, pitched by SLIDE_PITCH so
        its leading edge touches the table first and its working face forms a ramp, and slides SLIDE_LEN under the object
        (toward the nearest fixture, which holds the object, if there is one). Returns waypoints or None."""
        Rm = wxyz_to_R(m["q"]); n_w = Rm.apply(seg["n_obj"]); c_w = Rm.apply(seg["p_obj"]) + m["p"]
        if n_w[2] > -0.7 or c_w[2] > 0.01:
            return None
        face = self.eff.faces[seg["face"]]
        h = g_R.apply(face["p"]); h[2] = 0.0
        if np.linalg.norm(h) < 0.03:                                # the face is not ahead of the TCP (e.g. the jaw tip): no slide
            return None
        h /= np.linalg.norm(h)
        if self.fixtures:                                           # turn about the vertical so the slide goes toward the nearest wall
            best = None
            for f in self.fixtures:
                c, hf = np.asarray(f["center"]), np.asarray(f["half"])
                q = np.clip(m["p"], c - hf, c + hf); v = q - m["p"]; v[2] = 0.0
                if np.linalg.norm(v) > 1e-6 and (best is None or np.linalg.norm(v) < np.linalg.norm(best)):
                    best = v
            if best is not None:
                w = best / np.linalg.norm(best)
                ang = np.arctan2(np.cross(h, w)[2], h @ w)
                Rz = R.from_rotvec([0, 0, ang]); g_R = Rz * g_R; g_p = c_w + Rz.apply(g_p - c_w); h = w
        a = np.cross(h, [0, 0, -1.0]); a /= np.linalg.norm(a)
        Rr = R.from_rotvec(SLIDE_PITCH * a) * g_R                   # leading edge (along h) dips toward the table
        fp = Rr.apply(face["p"]); B = Rr.apply(self.eff.body)
        tool = B[np.linalg.norm(self.eff.body, axis=1) > 0.05] if (np.linalg.norm(self.eff.body, axis=1) > 0.05).any() else B
        goal = np.array([c_w[0] - fp[0], c_w[1] - fp[1], 0.0015 - tool[:, 2].min()])
        # start clear of the object: the tool's reach ahead of the face plus the object's extent ahead of the contact, + margin
        X = Rm.apply(self.obj.hull_pts) + m["p"]
        L = max(SLIDE_LEN, float(((tool - fp) @ h).max()) + float(((X - c_w) @ h).max()) + 0.02)
        pre = goal - L * h
        return [(pre, Rr, 0.12, 50), (goal, Rr, 0.03, int(L / 0.03 / DT) + 40)], (pre, Rr)

    def _start_segment(self, m):
        seg = self.segs[self.k]
        for a in ("R_obj_tcp", "R_fix"):
            if hasattr(self, a):
                delattr(self, a)
        self._anchor(m, seg)
        self.tau = seg["t0"]; self.pen = 0.003
        if seg["kind"] == "none":
            self.phase = "track"; return
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        if seg["kind"] == "push":
            g_p, g_R, d = self._push_target(seg["t0"], seg, m, lead=False)
            pre = g_p - 0.03 * d
            eng = [(g_p, g_R, 0.04, 30)]
            sl = self._slide_under(seg, m, g_p, g_R) if self.slide else None
            if sl is not None:
                eng, (pre, g_R) = sl[0][1:] + eng, sl[1]
                self.slides += 1
        else:
            p_r, R_r = self._ref_anch(seg["t0"], seg)
            gp, gR = self.eff.tcp_grasp(R_r.apply(seg["p_obj"]) + p_r, R_r.apply(seg["axis_obj"]), seg.get("psi", 0.0))
            self.T_R = R_r.inv() * gR; self.T_p = R_r.inv().apply(gp - p_r)
            g_p, g_R = gp, gR
            pre = g_p - 0.06 * g_R.apply([0, 0, 1.0])
            eng = [(g_p, g_R, 0.04, 40)]
        zs = self._z_safe(m, g_R)
        up = tcp_p.copy(); up[2] = max(up[2], zs)
        above = pre.copy(); above[2] = max(pre[2], zs)
        self.wps = [(up, tcp_R, 0.25, 40), (above, g_R, 0.25, 60), (pre, g_R, 0.12, 50)] + eng
        self.jaw = -1.0 if seg["kind"] == "grasp" else 1.0
        self.phase = "approach"; self.cnt = 0

    # ------------------------------------------------------------------ main step
    def step(self, m):
        tcp_p, tcp_R = m["tcp_p"], wxyz_to_R(m["tcp_q"])
        if self.phase == "start":
            if self.k >= len(self.segs):
                self.phase = "settle"
            else:
                self._start_segment(m)
        if self.phase == "approach":
            p, Rg, speed, tmo = self.wps[0]
            dist = np.linalg.norm(p - tcp_p); ang = (Rg * tcp_R.inv()).magnitude()
            self.cnt += 1
            if (dist < 0.004 and ang < 0.05) or self.cnt > tmo:
                self.wps.pop(0); self.cnt = 0
                if not self.wps:
                    seg = self.segs[self.k]
                    self.phase = "close" if seg["kind"] == "grasp" else "track"
            sub = p if dist < speed * DT else tcp_p + (p - tcp_p) / dist * speed * DT
            return _act(tcp_p, tcp_R, sub, Rg, self.jaw)
        seg = self.segs[self.k] if self.k < len(self.segs) else None
        if self.phase == "close":
            self.jaw = 1.0; self.cnt += 1
            g_p, g_R = self._grasp_target(self.tau, seg)
            if self.cnt > 12:
                self.phase = "track"; self.cnt = 0
            return _act(tcp_p, tcp_R, g_p, g_R, self.jaw)
        if self.phase == "track":
            p_r, R_r = self._ref_anch(self.tau, seg)
            e = np.linalg.norm(m["p"] - p_r) / 0.02 + (wxyz_to_R(m["q"]) * R_r.inv()).magnitude() / 0.26
            if self.recover and seg["kind"] != "none":
                self.lost = self.lost + 1 if (e > 1.0 and np.linalg.norm(m["W_robot"][:3]) < 0.3) else 0
                if self.lost > 10 and self.n_recover < 2:
                    self.segs[self.k] = dict(seg, t0=float(self.tau)); self.n_recover += 1; self.recoveries += 1; self.lost = 0
                    self.phase = "release" if seg["kind"] == "grasp" else "start"; self.cnt = 0
                    self._recovering = True
                    return _act(tcp_p, tcp_R, tcp_p + np.array([0, 0, 0.01]), tcp_R, self.jaw)
            rate = float(np.clip(1.5 - 0.5 * e, 0.25, 1.0)) if seg["kind"] != "none" else 1.0
            if self.comply and seg["kind"] == "push":
                rate *= self.cw                                    # force at the limit: the reference clock waits
            self.tau = min(seg["t1"], self.tau + rate * DT / self.s)
            self.cnt += 1
            if self.tau >= seg["t1"] - 1e-9 or self.cnt > int(3.0 * (seg["t1"] - seg["t0"]) * self.s / DT) + 40:
                self.phase = "release"; self.cnt = 0
            if seg["kind"] == "push":
                if self.comply:                                    # blocked object (e.g. clamped on a wall): stop driving into it
                    F = float(np.linalg.norm(m["W_robot"][:3]))
                    self.cw = float(np.clip((COMPLY_F[1] - F) / (COMPLY_F[1] - COMPLY_F[0]), 0.0, 1.0))
                if self.force_ctl and hasattr(self, "last_d"):
                    f = float(np.asarray(m["W_robot"][:3]) @ self.last_d)
                    self.pen = float(np.clip(self.pen + self.k_pen * (seg.get("f_target", 8.0) - f), 0.0, 0.025))
                g_p, g_R, d = self._push_target(self.tau, seg, m)
                self.last_d = d
                return _act(tcp_p, tcp_R, g_p, g_R, 1.0)
            if seg["kind"] == "grasp":
                g_p, g_R = self._grasp_target(min(seg["t1"], self.tau + self.lead), seg)
                return _act(tcp_p, tcp_R, g_p, g_R, 1.0)
            return _act(tcp_p, tcp_R, tcp_p, tcp_R, self.jaw)        # none: hold still while the object moves on its own
        if self.phase == "release":
            self.cnt += 1
            if seg is not None and seg["kind"] == "grasp":
                self.jaw = -1.0
                back = tcp_p - 0.08 * tcp_R.apply([0, 0, 1.0]) if self.cnt > 10 else tcp_p
            elif seg is not None and seg["kind"] == "push":
                back = tcp_p - 0.04 * getattr(self, "last_d", np.zeros(3)) + np.array([0, 0, 0.01])
            else:
                back = tcp_p
            if self.cnt > 22 or (seg is not None and seg["kind"] == "none"):
                if getattr(self, "_recovering", False):
                    self._recovering = False
                else:
                    self.k += 1; self.n_recover = 0
                self.phase = "start"; self.cnt = 0
            sub = tcp_p + np.clip(back - tcp_p, -0.006, 0.006)
            return _act(tcp_p, tcp_R, sub, tcp_R, self.jaw)
        if self.phase == "settle":
            self.settle += 1
            up = tcp_p.copy(); up[2] = max(tcp_p[2], self._z_safe(m, tcp_R))
            if self.settle > 30:
                self.done = True
            return _act(tcp_p, tcp_R, tcp_p + np.clip(up - tcp_p, -0.01, 0.01), tcp_R, self.jaw)
        return np.zeros(7)


def run_episode(env, eff, obj, ref, plan, fixtures=(), max_steps=1200, f_unsafe=80.0, record=None, extra_keys=()):
    """Execute one plan; returns the per-step trace (object state, wrenches, contacts, tracker state). extra_keys: further
    GCTEnv.measure() keys to record (opt-in; the default trace is unchanged)."""
    u = env.unwrapped
    tr = Tracker(u, eff, obj, ref, plan, fixtures)
    keys = ("p", "q", "W_table", "W_robot", "W_fixture", "c_robot", "c_robot_l", "c_robot_r", "c_robot_o", "c_fixture", "c_table", "tcp_p", "tcp_q")
    keys = keys + tuple(k for k in extra_keys if k not in keys)
    trace = {k: [] for k in keys}; trace.update(tau=[], seg=[], phase=[], jaw=[])
    fail = ""
    fr, ff, w_unsafe = [], [], int(plan.get("unsafe_window", 1))
    # plan["degrade"] (opt-in, control-precision tests, scripts/crt/perturb.py): what the tracker sees and sends is degraded,
    # the simulation and the trace are not. blind: the object pose the tracker sees is its reference (no object feedback);
    # sigma_p (m) / sigma_deg: white noise on the seen object pose per control step; bias_p (m): constant offset of the seen
    # position; sigma_a: white noise on the normalised end-effector action (6 pose components, clipped to [-1, 1])
    dg = plan.get("degrade") or {}; rng = np.random.default_rng(int(dg.get("seed", 0)))

    fixed = bool(plan.get("fixed_frame"))              # oct29 opt-in (crt planner SPHERE_FIXED_FRAME): a sphere's contact frame
    q_fixed = R_to_wxyz(tr.ref(0.0)[1]) if fixed else None     # does not roll: the tracker sees the reference's constant orientation

    def seen(m):
        if fixed:
            m = dict(m); m["q"] = q_fixed
        if not dg:
            return m
        m = dict(m)
        if dg.get("blind"):
            p_r, R_r = tr.ref(tr.tau); m["p"], m["q"] = np.asarray(p_r, float), R_to_wxyz(R_r)
        if dg.get("bias_p") is not None:
            m["p"] = m["p"] + np.asarray(dg["bias_p"], float)
        if dg.get("sigma_p"):
            m["p"] = m["p"] + rng.normal(0.0, dg["sigma_p"], 3)
        if dg.get("sigma_deg"):
            m["q"] = R_to_wxyz(R.from_rotvec(rng.normal(0.0, np.deg2rad(dg["sigma_deg"]), 3)) * wxyz_to_R(m["q"]))
        return m
    m = u.measure()
    for t in range(max_steps):
        a = tr.step(seen(m))
        if dg.get("sigma_a"):
            a = a.copy(); a[:6] = np.clip(a[:6] + rng.normal(0.0, dg["sigma_a"], 6), -1, 1)
        env.step(torch.as_tensor(a[None], dtype=torch.float32))
        m = u.measure()
        for k in keys:
            trace[k].append(m[k])
        trace["tau"].append(tr.tau); trace["seg"].append(tr.k); trace["phase"].append(tr.phase); trace["jaw"].append(tr.jaw)
        if record is not None:
            record(u, m, tr)
        if np.linalg.norm(m["v"]) > 2.0 or not np.isfinite(m["p"]).all():
            fail = "explosion"; break
        # plan["unsafe_window"] = w > 1: the force averaged over the last w steps must exceed the limit (a one-step contact
        # impulse, e.g. the object hitting a wall, is not a sustained unsafe force); w = 1 is the original per-step check
        fr.append(np.linalg.norm(m["W_robot"][:3])); ff.append(np.linalg.norm(m["W_fixture"][:3]))
        if np.mean(fr[-w_unsafe:]) > f_unsafe or np.mean(ff[-w_unsafe:]) > 2 * f_unsafe:
            fail = "unsafe_force"
        if abs(m["p"][0]) > 0.7 or abs(m["p"][1]) > 0.7 or m["p"][2] < -0.05:
            fail = "fell"; break
        if tr.done:
            break
    out = {k: np.asarray(v) for k, v in trace.items() if k != "phase"}
    out["phase"] = np.asarray(trace["phase"]); out["fail"] = fail; out["steps"] = t + 1; out["slides"] = tr.slides
    out["t"] = np.arange(len(out["p"])) * DT
    return out
