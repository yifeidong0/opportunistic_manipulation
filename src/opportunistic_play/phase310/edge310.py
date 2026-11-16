"""Phase 3.10 table-edge extension (user request 2026-11-17 00:10): a finite table with one REAL, reachable edge, and the edge-flip
primitive (push the object until part of it overhangs the edge, then push the overhanging part up from below so that the object tips about
its inner bottom edge on the table and turns over onto another face).

Scene (install_edge_scene, opt-in per process; nothing changes unless it is called): the table top is the half-plane y >= EDGE_Y (default
-0.22 m) within x in [-1, 1] (box 2 m x (1 - EDGE_Y) m x 0.10 m, top at z = 0), so its -y edge lies inside the arm's reach (base at
(-0.56, 0, 0); the region under an overhang is about 0.55 m from the base). The TCP workspace is unchanged except that z may go down to
-0.08 m where y < EDGE_Y - 0.01 (outside the table footprint); object loss is unchanged (|x|, |y| > 0.42 m or z < -0.03 m), so falling off
the edge is a failure. All comparisons in the edge scene use the same scene for every arm.

Geometry only: the primitive reads the object's convex pieces / hull vertices, its pose and the edge line; it never reads names or labels."""
from __future__ import annotations

import inspect
import os
import textwrap

import numpy as np

EDGE_Y = float(os.environ.get("OPLAY_TABLE_EDGE_Y", "-0.22"))
Z_BELOW = -0.08
_INSTALLED = {}


def in_workspace_edge(p) -> bool:
    from opportunistic_play.envs.robot_controller import WORKSPACE
    p = np.asarray(p, float)
    if not (WORKSPACE["x"][0] <= p[0] <= WORKSPACE["x"][1] and WORKSPACE["y"][0] <= p[1] <= WORKSPACE["y"][1] and p[2] <= WORKSPACE["z"][1]):
        return False
    return p[2] >= (Z_BELOW if p[1] < EDGE_Y - 0.01 else WORKSPACE["z"][0])


def install_edge_scene(edge_y: float | None = None):
    """Patch (in this process only) the scene builder to a finite table with its -y edge at edge_y, and every module-level in_workspace
    reference to the edge-aware check. Idempotent."""
    global EDGE_Y
    if edge_y is not None:
        EDGE_Y = float(edge_y)
    if _INSTALLED.get("edge_y") == EDGE_Y:
        return EDGE_Y
    import opportunistic_play.envs.cube_scene as CS
    src = textwrap.dedent(inspect.getsource(CS.OPlayCubeEnv._load_scene)) if "orig_load_scene" not in _INSTALLED else _INSTALLED["orig_src"]
    _INSTALLED.setdefault("orig_src", src); _INSTALLED.setdefault("orig_load_scene", CS.OPlayCubeEnv._load_scene)
    old = ['b.add_box_collision(half_size=[1.0, 1.0, 0.05], material=mat(self.table_mu))',
           'b.add_box_visual(half_size=[1.0, 1.0, 0.05], material=sapien.render.RenderMaterial(base_color=[0.82, 0.82, 0.80, 1]))',
           'b.initial_pose = sapien.Pose(p=[0, 0, -0.05]); self.table = b.build_static(name="table")']
    hy, cy = (1.0 - EDGE_Y) / 2.0, (1.0 + EDGE_Y) / 2.0
    new = [f'b.add_box_collision(half_size=[1.0, {hy!r}, 0.05], material=mat(self.table_mu))',
           f'b.add_box_visual(half_size=[1.0, {hy!r}, 0.05], material=sapien.render.RenderMaterial(base_color=[0.82, 0.82, 0.80, 1]))',
           f'b.initial_pose = sapien.Pose(p=[0, {cy!r}, -0.05]); self.table = b.build_static(name="table"); self.table_edge_y = {EDGE_Y!r}']
    for a, b in zip(old, new):
        assert src.count(a) == 1, f"edge310: scene anchor not found exactly once: {a[:60]!r}"
        src = src.replace(a, b)
    ns = dict(CS.__dict__); exec(compile(src, f"{CS.__file__} [edge310 finite table]", "exec"), ns)
    CS.OPlayCubeEnv._load_scene = ns["_load_scene"]
    import importlib
    for mod in ("opportunistic_play.envs.robot_controller", "opportunistic_play.phase38.prims38", "opportunistic_play.planning.mpc28", "opportunistic_play.planning.mpc33",
                "opportunistic_play.play.generic_primitives", "opportunistic_play.play.candidate_generator"):
        M = importlib.import_module(mod)
        if hasattr(M, "in_workspace"):
            M.in_workspace = in_workspace_edge
    _INSTALLED["edge_y"] = EDGE_Y
    return EDGE_Y


def overhang(obj, Rc, p, edge_y=None):
    """Overhang of the object beyond the edge (m, >= 0: how far its vertices reach past the edge along -y), the COM margin (COM y minus the
    edge y; must stay > 0 for support) and the object's extent along y."""
    ey = EDGE_Y if edge_y is None else float(edge_y); V = obj.world_vertices(Rc, p); com = np.asarray(p, float) + Rc.apply(np.asarray(obj.hull.center_mass, float))
    return float(max(0.0, ey - V[:, 1].min())), float(com[1] - ey), float(V[:, 1].max() - V[:, 1].min())


# ---------------------------------------------------------------------------------------------------------------------------- edge flip
EF_CFG = dict(com_margin=0.015, overhang_frac=0.35, min_overhang=0.025, max_pushes=4, push_step=0.02, push_ms=0.3, lift_ms=0.5, lead_deg=8.0, preload=0.006, standoff=0.02,
              out_clear=0.04, z_cap=-0.075, lim_nav=90, lim_acq=40, lim_lift=170, lim_release=12, lim_settle=25, stall_win=15, stall_deg=1.0, abort_margin=0.004, total=420)


def _unit(v):
    v = np.asarray(v, float); n = float(np.linalg.norm(v)); return v / n if n > 1e-12 else v


class EdgeFlip310:
    """Edge flip ('eflip'): PUSH (Prim38 'slide' toward the edge, normal -y, at most max_pushes pushes, until the overhang reaches
    min(overhang_frac x extent, extent / 2 - com_margin - 5 mm) with the COM at least com_margin inside the edge) -> LIFT_NAV (lift, move out
    beyond the edge, descend outside the table, slide horizontally under the overhang) -> LIFT_ACQ (rise until contact) -> LIFT (the contact
    point follows the arc about the object's inner bottom edge, axis -x, with a lead and an upward preload, until the measured rotation
    reaches Phi) -> RELEASE (down and out) -> SETTLE -> DONE. Abort at any time if the COM comes within abort_margin of the edge or the object
    drops below the table plane. Parameters u: family 'eflip', Phi (rad), overhang_frac, y_frac (push point: fraction of the overhang from
    the edge), lift_ms. Uses the same Prim38 slide executor for the push, so the push is exactly the library's slide."""

    def __init__(self, u, geom, obj, bx, env_u, cfg=None):
        self.u = dict(u, family="eflip"); self.g = geom; self.obj = obj; self.bx = bx; self.eu = env_u; self.c = dict(EF_CFG, **(cfg or {}))
        self.phase = "INIT"; self.t = 0; self.t_phase = 0; self.events = []; self.done = False; self.endpoint = None; self.reason = None; self.prepared = False
        self.theta = 0.0; self.theta_max = 0.0; self.pushes = 0; self.slide = None; self.wps = []; self.F_max = 0.0; self.jaw = 1.0; self.hist = []

    # -------------------------------------------------------------- geometry
    def _state(self, m):
        from opportunistic_play.common import wxyz_to_R
        Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); oh, cm, ext = overhang(self.obj, Rc, p); V = self.obj.world_vertices(Rc, p); return Rc, p, oh, cm, ext, V

    def _target_overhang(self, ext):
        return max(self.c["min_overhang"], min(float(self.u.get("overhang_frac", self.c["overhang_frac"])) * ext, ext / 2.0 - self.c["com_margin"] - 0.005))

    def _slide(self, m):
        """Prim38 slide toward the edge (-y): contact on the object's +y side at 30-60 % height, approach and push direction -y."""
        from opportunistic_play.phase38.prims38 import Prim38, PRIMS38_SHA
        Rc, p, oh, cm, ext, V = self._state(m); z0, z1 = float(V[:, 2].min()), float(V[:, 2].max()); H = z1 - z0
        band = V[(V[:, 2] > z0 + 0.15 * H) & (V[:, 2] < z0 + 0.35 * H)]
        band = band if len(band) else V
        com = p + Rc.apply(np.asarray(self.obj.hull.center_mass, float)); s_w = np.array([com[0], float(band[:, 1].max()), z0 + 0.25 * H])
        L = min(self._target_overhang(ext) - oh, cm - self.c["com_margin"], self.c["push_step"]) + 0.003
        if L < 0.006:
            return None, "no_safe_push"
        a_w = np.array([0.0, -1.0, 0.0]); inv = Rc.inv()
        uu = dict(family="slide", s=inv.apply(s_w - p), a=inv.apply(a_w), d=inv.apply(a_w), psi=0.0, delta=0.005, ms=float(self.c["push_ms"]), Phi=0.0, L=float(L), version=PRIMS38_SHA)
        pr = Prim38(uu, self.g, self.obj, self.bx); ok, why = pr.prepare(m)
        return (pr if ok else None), why

    def prepare(self, m):
        self.jaw = float(m.get("jaw_cmd", 1.0)); Rc, p, oh, cm, ext, V = self._state(m)
        if cm < self.c["com_margin"]:
            return False, "com_near_edge"
        if oh >= self.c["min_overhang"]:
            ok, why = self._prep_lift(m)
            if not ok:
                return False, why
            self.phase = "LIFT_NAV"; self.prepared = True; return True, "ok"
        self.slide, why = self._slide(m)
        if self.slide is None:
            return False, why
        self.wps = list(self.slide.wps); self.pushes = 1; self.phase = "PUSH"; self.prepared = True; self._ev("push"); return True, "ok"

    def _prep_lift(self, m):
        from opportunistic_play.common import wxyz_to_R
        Rc, p, oh, cm, ext, V = self._state(m); z0 = float(V[:, 2].min()); bottom = V[V[:, 2] <= z0 + 0.004]
        com = p + Rc.apply(np.asarray(self.obj.hull.center_mass, float)); y_out = float(V[:, 1].min())
        y_t = EDGE_Y - float(self.u.get("y_frac", 0.75)) * (EDGE_Y - y_out); self.s_w = np.array([com[0], y_t, z0])
        y_in = float(bottom[:, 1].max()); self.q_w = np.array([com[0], y_in, z0]); self.ax = np.array([-1.0, 0.0, 0.0])
        tcp_p, tcp_R = np.asarray(m["tcp_p"], float), wxyz_to_R(m["tcp_q"]); opts = []; rej = dict(gripper_up=0, workspace=0, z_cap=0, table=0, object=0)
        for beta in np.radians([0.0, 30.0, 50.0]):
            a_w = np.array([0.0, np.sin(beta), np.cos(beta)])
            for f in self.g.faces:
                for k in range(12):
                    psi = 2 * np.pi * k / 12; p0, R0 = self.g.tcp_from_face(f, self.s_w - self.c["standoff"] * a_w, a_w, psi)
                    if R0.apply([0, 0, 1.0])[2] > 0.5:
                        rej["gripper_up"] += 1; continue
                    if not in_workspace_edge(p0):
                        rej["workspace"] += 1; continue
                    if p0[2] < self.c["z_cap"]:
                        rej["z_cap"] += 1; continue
                    B = R0.apply(self.g.body) + p0
                    if (B[(B[:, 1] > EDGE_Y - 0.004)][:, 2] < 0.003).any():
                        rej["table"] += 1; continue
                    opts.append((p0, R0, f, psi, a_w))
        self.lift_rej = rej
        if not opts:
            return False, "no_lift_pose:" + ",".join(f"{k}={v}" for k, v in rej.items() if v)
        from opportunistic_play.phase38.exec38 import kin_walk
        top = float(V[:, 2].max()); n_ws = n_ik = 0
        for p0, Rt, face, psi, a_w in sorted(opts, key=lambda o: ((o[1] * tcp_R.inv()).magnitude(), -o[4][2]))[:16]:
            z_safe = max(top + 0.05 + float(self.g.protrusion), float(tcp_p[2]))
            B = Rt.apply(self.g.body); out_y = EDGE_Y - (EDGE_Y - y_out) - self.c["out_clear"] - max(0.0, float(B[:, 1].max()))
            w1 = tcp_p.copy(); w1[2] = z_safe; w2 = np.array([p0[0], out_y, z_safe]); w3 = np.array([p0[0], out_y, p0[2]]); wps = [(w1, tcp_R), (w2, Rt), (w3, Rt), (p0, Rt)]
            if not all(in_workspace_edge(w[0]) for w in wps):
                n_ws += 1; continue
            if not kin_walk(self.eu, wps, m):
                n_ik += 1; continue
            self.Rt = Rt; self.fp_tcp = np.asarray(face["p"], float); self.a_lift = a_w; self.u.update(face=face["name"], psi=float(psi), lift_tilt_deg=float(np.degrees(np.arccos(a_w[2])))); self.wps = wps
            self.k = 0; self.t_phase = 0; return True, "ok"
        return False, f"lift_ik:opts={len(opts)},ws={n_ws},ik={n_ik}"

    # -------------------------------------------------------------- control helpers
    def _fp(self, m):
        from opportunistic_play.common import wxyz_to_R
        return np.asarray(m["tcp_p"], float) + wxyz_to_R(m["tcp_q"]).apply(self.fp_tcp)

    def _cmd(self, m, x_face, ms):
        from opportunistic_play.common import wxyz_to_R
        from opportunistic_play.envs.robot_controller import delta_action
        goal_p = np.asarray(x_face, float) - self.Rt.apply(self.fp_tcp); goal_p[2] = max(goal_p[2], self.c["z_cap"] if goal_p[1] < EDGE_Y - 0.01 else 0.0)
        a = delta_action(np.asarray(m["tcp_p"], float), wxyz_to_R(m["tcp_q"]), goal_p, self.Rt, self.jaw, 1.0); n = float(np.linalg.norm(a[:3]))
        if n > ms:
            a[:3] *= ms / n
        return a

    def _ev(self, e):
        self.events.append((int(self.t), e))

    def _finish(self, endpoint, reason):
        self.done = True; self.endpoint = endpoint; self.reason = reason; self.phase = "DONE"; self._ev(f"end:{endpoint}:{reason}")

    def _release(self, m, why):
        self._ev("release:" + why); self.phase = "RELEASE"; self.t_phase = 0; fp = self._fp(m); self.rel_target = fp + np.array([0.0, -0.06, -0.03])

    def _rot_about_axis(self, Rc):
        """Rotation since the lift began (geodesic angle; the object may be yawed relative to the edge, so no projection on the edge axis)."""
        return float((Rc * self.R_ref.inv()).magnitude())

    # -------------------------------------------------------------- one control tick
    def step(self, m, agg):
        from opportunistic_play.common import wxyz_to_R
        from opportunistic_play.contacts.extract import PAIR_IDX
        from opportunistic_play.envs.robot_controller import delta_action
        z7 = np.array([0, 0, 0, 0, 0, 0, self.jaw], np.float32)
        if not self.prepared or self.done:
            return z7, self.info()
        self.t += 1; self.t_phase += 1; Rc, p, oh, cm, ext, V = self._state(m); in_c = bool(agg["active"][PAIR_IDX["robot"]]); F = float(agg["J"][PAIR_IDX["robot"]]); self.F_max = max(self.F_max, F)
        if self.t > self.c["total"]:
            self._finish("timeout", "total_ticks"); return z7, self.info()
        if float(V[:, 2].min()) < -0.01 or (cm < self.c["abort_margin"] and self.phase in ("PUSH", "LIFT_NAV", "LIFT_ACQ")):
            if self.phase in ("PUSH",) and self.slide is not None and not self.slide.done:
                pass
            self._finish("aborted", "edge_risk"); return z7, self.info()
        if self.phase == "PUSH":
            if self.slide.phase in ("ACQ", "PUSH"):
                if not hasattr(self, "R_push"):
                    self.R_push = Rc
                tilt = float(np.degrees((Rc * self.R_push.inv()).magnitude()))
                if cm < self.c["com_margin"] + 0.002 or tilt > 8.0:
                    self._ev(f"push_stop:cm={cm:.3f}:tilt={tilt:.0f}"); self.slide._to_release(m, "edge_margin" if tilt <= 8.0 else "tilt")
            else:
                self.__dict__.pop("R_push", None)
            a, inf = self.slide.step(m, agg)
            if self.slide.done:
                self._ev(f"push_end:{self.slide.endpoint}:oh={oh:.3f}:cm={cm:.3f}")
                if self.slide.endpoint not in ("released_settled", "timeout"):
                    self._finish("aborted", "push_" + str(self.slide.endpoint)); return z7, self.info()
                if oh >= self.c["min_overhang"] - 0.003:
                    ok, why = self._prep_lift(m)
                    if ok:
                        self.phase = "LIFT_NAV"; self._ev("lift_nav"); return z7, self.info()
                    self._finish("aborted", why); return z7, self.info()
                if self.pushes < self.c["max_pushes"]:
                    self.slide, why = self._slide(m); self.pushes += 1
                    if self.slide is None:
                        self._finish("aborted", why)
                    return z7, self.info()
                self._finish("aborted", "no_overhang"); return z7, self.info()
            return a, self.info()
        if self.phase == "LIFT_NAV":
            gp, gR = self.wps[self.k]; tcp_p, tcp_R = np.asarray(m["tcp_p"], float), wxyz_to_R(m["tcp_q"])
            if np.linalg.norm(gp - tcp_p) < 0.012 and (gR * tcp_R.inv()).magnitude() < 0.1:
                self.k += 1
                if self.k >= len(self.wps):
                    self.phase = "LIFT_ACQ"; self.t_phase = 0; self._ev("lift_acq"); self.x_acq = self._fp(m)
                return z7, self.info()
            if self.t_phase > self.c["lim_nav"]:
                self._finish("aborted", "lift_nav_timeout"); return z7, self.info()
            return delta_action(tcp_p, tcp_R, gp, gR, self.jaw, 1.0), self.info()
        if self.phase == "LIFT_ACQ":
            if in_c:
                self.phase = "LIFT"; self.t_phase = 0; self.R_ref = Rc; self.x0 = self._fp(m); self.hist = []; self._ev("lift"); return self._lift(m, Rc, in_c, F), self.info()
            if self.t_phase > self.c["lim_acq"]:
                self._finish("no_contact", "lift_acq_timeout"); return z7, self.info()
            x = self.x_acq + min(0.08, 0.004 * self.t_phase) * self.a_lift; return self._cmd(m, x, 0.4), self.info()
        if self.phase == "LIFT":
            return self._lift(m, Rc, in_c, F), self.info()
        if self.phase == "RELEASE":
            fp = self._fp(m); a = self._cmd(m, self.rel_target, 1.0)
            if np.linalg.norm(self.rel_target - fp) < 0.01 or self.t_phase >= self.c["lim_release"]:
                self.phase = "SETTLE"; self.t_phase = 0; self.calm = 0
            return a, self.info()
        if self.phase == "SETTLE":
            v, w = np.linalg.norm(m["v"]), np.linalg.norm(m["w"]); self.calm = self.calm + 1 if (v < 0.01 and w < 0.05) else 0
            if self.calm >= 3 or self.t_phase >= self.c["lim_settle"]:
                self._finish("released_settled" if self.calm >= 3 else "timeout", "settled" if self.calm >= 3 else "settle_timeout")
            return z7, self.info()
        return z7, self.info()

    def _lift(self, m, Rc, in_c, F):
        th = self._rot_about_axis(Rc); self.theta = th; self.theta_max = max(self.theta_max, th); self.hist.append(th)
        phi = float(self.u.get("Phi", np.radians(100.0))); com = np.asarray(m["p"], float) + Rc.apply(np.asarray(self.obj.hull.center_mass, float))
        if th >= phi:
            self._release(m, "phi"); return self._cmd(m, self.rel_target, 1.0)
        if th > np.radians(30.0) and com[1] > self.q_w[1] + 0.005:
            self._release(m, "post_critical"); return self._cmd(m, self.rel_target, 1.0)
        if self.t_phase > self.c["lim_lift"]:
            self._release(m, "lift_timeout"); return self._cmd(m, self.rel_target, 1.0)
        stalled = len(self.hist) > self.c["stall_win"] and self.hist[-1] - self.hist[-1 - self.c["stall_win"]] < np.radians(self.c["stall_deg"]) and th < np.radians(20.0)
        if stalled:
            self.extra = min(getattr(self, "extra", 0.0) + 0.001, 0.019)
            if self.extra >= 0.019 and self.t_phase > 4 * self.c["stall_win"]:
                self._release(m, "stall"); return self._cmd(m, self.rel_target, 1.0)
        from scipy.spatial.transform import Rotation as R
        ang = max(th, 0.0) + np.radians(self.c["lead_deg"]); Rot = R.from_rotvec(self.ax * ang); r0 = self.x0 - self.q_w; x = self.q_w + Rot.apply(r0)
        n_up = _unit(Rot.apply(np.array([0.0, 0.0, 1.0]))); x = x + (self.c["preload"] + getattr(self, "extra", 0.0)) * n_up
        return self._cmd(m, x, float(self.u.get("lift_ms", self.c["lift_ms"])))

    def info(self):
        return dict(phase=self.phase, done=self.done, endpoint=self.endpoint, reason=self.reason, t=self.t, events=self.events, theta_deg=float(np.degrees(self.theta)), theta_max_deg=float(np.degrees(self.theta_max)), pushes=self.pushes)
