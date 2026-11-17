"""Edge flip v2 (RESULTS §17; 2026-11-17 01:20, after the v1 feasibility batch on the 102 development face-change trials): EdgeFlip310
(edge310.py, frozen v1, used by edge_eflip310) with three changes motivated by v1's failures:
  * push contact: tries heights 25 / 40 / 55 % and approach yaw 0 / +-15 deg until the library slide accepts a tool pose (v1: 36 of 102
    runs found no tool pose for the single 25 % contact; 9 more never touched);
  * lift release: the post-critical rule requires >= 75 deg (v1 released at 51-69 deg in 6 runs and the object fell back);
  * stall: upward preload ramps to 35 mm (v1: 25 mm; 11 runs stalled at 1-8 deg) and the lift speed cap is 0.7 (v1: 0.5);
  * the scripted runner uses y_frac 0.75 for v2 (lift contact at 75 % of the overhang from the edge; the v1 batch ran with 0.6)."""
from __future__ import annotations

import numpy as np

from opportunistic_play.phase310 import edge310 as E1
from opportunistic_play.phase310.edge310 import EdgeFlip310, overhang  # noqa: F401


class EdgeFlip310b(EdgeFlip310):
    VERSION = "eflip_v2"

    def __init__(self, u, geom, obj, bx, env_u, cfg=None):
        super().__init__(u, geom, obj, bx, env_u, dict(dict(lift_ms=0.7), **(cfg or {}))); self.u["version"] = self.VERSION

    def _slide(self, m):
        from opportunistic_play.phase38.prims38 import Prim38, PRIMS38_SHA
        Rc, p, oh, cm, ext, V = self._state(m); z0, z1 = float(V[:, 2].min()), float(V[:, 2].max()); H = z1 - z0
        com = p + Rc.apply(np.asarray(self.obj.hull.center_mass, float)); L = min(self._target_overhang(ext) - oh, cm - self.c["com_margin"], self.c["push_step"]) + 0.003
        if L < 0.006:
            return None, "no_safe_push"
        why = "no_tool_pose"; inv = Rc.inv()
        for hf in (0.25, 0.40, 0.55):
            band = V[(V[:, 2] > z0 + (hf - 0.1) * H) & (V[:, 2] < z0 + (hf + 0.1) * H)]
            band = band if len(band) else V
            for yaw in (0.0, 15.0, -15.0):
                c_, s_ = np.cos(np.radians(yaw)), np.sin(np.radians(yaw)); a_w = np.array([-s_, -c_, 0.0])
                s_w = np.array([com[0], float(band[:, 1].max()), z0 + hf * H])
                uu = dict(family="slide", s=inv.apply(s_w - p), a=inv.apply(a_w), d=inv.apply(np.array([0.0, -1.0, 0.0])), psi=0.0, delta=0.005, ms=float(self.c["push_ms"]), Phi=0.0, L=float(L), version=PRIMS38_SHA)
                pr = Prim38(uu, self.g, self.obj, self.bx); ok, why = pr.prepare(m)
                if ok:
                    self.u.update(push_height_frac=hf, push_yaw_deg=yaw); return pr, why
        return None, why

    def _lift(self, m, Rc, in_c, F):
        th = self._rot_about_axis(Rc); self.theta = th; self.theta_max = max(self.theta_max, th); self.hist.append(th)
        phi = float(self.u.get("Phi", np.radians(100.0))); com = np.asarray(m["p"], float) + Rc.apply(np.asarray(self.obj.hull.center_mass, float))
        if th >= phi:
            self._release(m, "phi"); return self._cmd(m, self.rel_target, 1.0)
        if th > np.radians(75.0) and com[1] > self.q_w[1] + 0.005:
            self._release(m, "post_critical"); return self._cmd(m, self.rel_target, 1.0)
        if self.t_phase > self.c["lim_lift"]:
            self._release(m, "lift_timeout"); return self._cmd(m, self.rel_target, 1.0)
        stalled = len(self.hist) > self.c["stall_win"] and self.hist[-1] - self.hist[-1 - self.c["stall_win"]] < np.radians(self.c["stall_deg"]) and th < np.radians(20.0)
        if stalled:
            self.extra = min(getattr(self, "extra", 0.0) + 0.0015, 0.029)
            if self.extra >= 0.029 and self.t_phase > 5 * self.c["stall_win"]:
                self._release(m, "stall"); return self._cmd(m, self.rel_target, 1.0)
        from scipy.spatial.transform import Rotation as R
        ang = max(th, 0.0) + np.radians(self.c["lead_deg"]); Rot = R.from_rotvec(self.ax * ang); x = self.q_w + Rot.apply(self.x0 - self.q_w)
        n_up = E1._unit(Rot.apply(np.array([0.0, 0.0, 1.0]))); x = x + (self.c["preload"] + getattr(self, "extra", 0.0)) * n_up
        return self._cmd(m, x, float(self.u.get("lift_ms", self.c["lift_ms"])))
