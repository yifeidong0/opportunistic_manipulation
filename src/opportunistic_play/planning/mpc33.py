"""Phase 3.3 planner: the Phase 2.10/3.2 primitive MPC (MPC210) with options for physically held tools, each behind a flag (all off = MPC210).
  wm_settle   release-aware world-model scoring: each proposal's rollout continues after its last waypoint with the tool backing off and the
              object left alone for wm_settle ticks; with settle_terminal the cost is the masked goal error over the last 5 ticks of that
              rollout, so a tilt that falls back when released is not counted as progress (MPC28 had this for rotation goals; MPC210 dropped it).
  commit      commit-through execution: when a contact leg ends while the measured goal error is still falling AND the object is still
              moving (not at rest), the same motion is extended from the measured pose (up to `commit` extensions); a partial tip falls back.
  d2w         depth-2 world-model lookahead: the d2_first best proposals are rolled to their predicted end state (tool backed off, object at rest);
              a fresh proposal set (rotation-following, fixture affordances, straight pushes toward a position target) is drawn there and scored by
              the same model and cost; a first move is worth min(own cost, best follow-up + d2_cost). A preparatory move (e.g. pushing the object
              against a box before tipping it) has no gain of its own and is invisible to a one-primitive horizon. d2_face_only: only for goals that
              still need a support-face change (> 25 deg), where preparatory moves matter; costs ~2x planning time.
  face_sub    stable-face subgoal: when the goal's down direction (body frame) is more than sub_deg from the current one (a two-tip flip), pursue
              first the pure tilt onto an intermediate stable resting face of the hull (adjacent to both, smallest larger tilt); recomputed at every
              decision from the measured pose, so the final goal takes over once the object rests on that face. Hull faces only, no names.
  retry_scales  measured-response retry (Phase 2.9 retry: a contact that gained >= 10 deg and lost it when the tool left is repeated longer):
              the length / arc-angle scales of the repeats (default (1.4, 1.9)) and the arc cap retry_phi_max (default 120 deg).
  wU_face     ensemble-disagreement weight used for goals that need a support-face change (default: w_U as for every goal).
  arc_tip     (generator flag, read here too) follow-through of a rotation-following contact rotates the material point and keeps the TCP's
              offset to it (as the servo does), instead of rotating the TCP position about the pivot (wrong by the tool offset, 10-20 cm).
  w_edge_wm   workspace keeping on the world-model rollout: the member-mean predicted end position of the object beyond |x + 0.10| > 0.20 m or
              |y| > 0.24 m costs w_edge_wm per 5 cm (objects pushed off the reachable table are lost; Phase 2.10b w_edge, outcome-model only there).
  ts_stuck    no measured progress for ts_ticks: rank by one randomly drawn ensemble member instead of the risk-averse aggregate (rare events).
Inputs: measured state, goal, scene boxes, tool and object geometry. No name, no task class, no simulator state."""
from __future__ import annotations

import numpy as np

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.planning.cem_mpc import goal_error_deg, stage_cost
from opportunistic_play.planning.mpc210 import MPC210


class MPC33(MPC210):
    def _plan(self, m, agg, modes, R_goal, eff_index=0):
        if self.c.get("face_sub", False) and getattr(self, "mask_R", True) and getattr(self, "goal", None) is not None and self.goal.R is not None:
            R_goal = self._face_sub(m, self.goal.R)
        return super()._plan(m, agg, modes, R_goal, eff_index)

    def _face_sub(self, m, R_goal):
        from scipy.spatial.transform import Rotation as R
        Rc = wxyz_to_R(m["q"]); down = np.array([0, 0, -1.0]); dc = Rc.inv().apply(down); dg = R_goal.inv().apply(down)
        ang = lambda a, b: float(np.degrees(np.arccos(np.clip(np.dot(a, b), -1.0, 1.0))))
        if ang(dc, dg) <= float(self.c.get("sub_deg", 120.0)):
            return R_goal
        best = None
        for f in self.obj.faces:
            if not f.get("stable", False):
                continue
            n = np.asarray(f["n"], float); n = n / max(np.linalg.norm(n), 1e-9); a1, a2 = ang(dc, n), ang(n, dg)
            if a1 < 30.0 or a2 < 30.0 or max(a1, a2) > ang(dc, dg) - 20.0:
                continue
            c = max(a1, a2) + 0.1 * (a1 + a2)
            if best is None or c < best[0]:
                best = (c, n)
        if best is None:
            return R_goal
        nw = Rc.apply(best[1]); ax = np.cross(nw, down); s_ = np.linalg.norm(ax); a = float(np.arctan2(s_, nw @ down))
        if s_ < 1e-9:
            return R_goal
        self.stats["face_sub"] = self.stats.get("face_sub", 0) + 1
        return R.from_rotvec(ax / s_ * a) * Rc

    def _wm_cost(self, cands, m, A, Rg, th_now, c_):
        wu = self.c["w_U"]
        if "wU_face" in self.c and getattr(self, "_need_tilt", 0.0) > 25.0:     # goals that need a support-face change: own disagreement weight (a tip is where members disagree)
            self.c["w_U"] = float(self.c["wU_face"])
        try:
            J = self._wm_cost1(cands, m, A, Rg, th_now, c_)
        finally:
            self.c["w_U"] = wu
        if self.c.get("ts_stuck", False) and self._stuck(int(self.c.get("ts_ticks", 80)), 5.0):
            ro, thm, Jm = self._ro; self.stats["ts"] = self.stats.get("ts", 0) + 1; J = Jm[int(self.rng.integers(Jm.shape[0]))] + self.c["w_U"] * ro["disagreement"].mean(1) / 0.1
        we = float(self.c.get("w_edge_wm", 0.0))
        if we > 0 and getattr(self, "_ro", None) is not None:              # workspace keeping: predicted end position of the object near the table edge costs (2.10b w_edge, now on the world-model rollout)
            end = np.asarray(self._ro[0]["cube_p"], float)[:, -1]
            if len(end) == len(J):
                J = J + we * (np.clip(np.abs(end[:, 0] + 0.10) - 0.20, 0, None) + np.clip(np.abs(end[:, 1]) - 0.24, 0, None)) / 0.05
        if self.c.get("d2w", False) and len(cands) > 1 and (not self.c.get("d2_face_only", False) or getattr(self, "_need_tilt", 0.0) > 25.0):
            J = self._depth2(cands, m, J, Rg, c_)
        return J

    def _depth2(self, cands, m, J, Rg, c_):
        from scipy.spatial.transform import Rotation as R
        from opportunistic_play.common import R_to_wxyz
        from opportunistic_play.planning.affordances29 import fixture_thetas
        from opportunistic_play.envs.robot_controller import waypoint_actions
        ro0 = self._ro[0]; com_b = np.asarray(self.obj.hull.center_mass, float); n1 = int(self.c.get("d2_first", 6)); n2 = int(self.c.get("d2_second", 8)); R_goal = R.from_matrix(Rg); J2 = np.array(J, float); rng = self.rng
        order = [int(i) for i in np.argsort(J)[:n1] if cands[int(i)]["wps"] is not None]; H = int(self.c.get("d2_h", 40)); self.stats["d2"] = self.stats.get("d2", 0) + len(order)
        for i in order:
            R1 = R.from_matrix(np.asarray(ro0["cube_R"][i, -1], float)); com1 = np.asarray(ro0["cube_p"][i, -1], float); p1 = com1 - R1.apply(com_b); wl = cands[i]["wps"][-1]
            th = cands[i]["meta"].get("theta"); tcp1 = np.array(wl[0], float)
            if th is not None:
                tcp1 = tcp1 - 0.05 * R1.apply(np.asarray(th["a"], float)); tcp1[2] += 0.03
            z3 = np.zeros(3); m2 = dict(m, q=np.asarray(R_to_wxyz(R1), float), p=p1, v=z3, w=z3, tcp_p=tcp1, tcp_q=np.asarray(R_to_wxyz(wl[1]), float), tcp_v=z3, tcp_w=z3, contacts=[])
            rv2 = (R_goal * R1.inv()).as_rotvec() if getattr(self, "mask_R", True) else np.zeros(3); Ths = []
            if np.degrees(np.linalg.norm(rv2)) > 10.0:
                Ths += list(self._arc_pool(m2, R1, R_goal, rv2, n2, rng))[:2 * n2]
            if self.step_geom:
                Ths = fixture_thetas(self.obj, R1, p1, self.step_geom, rng, n=n2) + Ths
            if getattr(self, "p_goal", None) is not None:
                from opportunistic_play.play.arc import rising_push
                d = np.asarray(self.p_goal, float) - com1[:2]; nd = float(np.linalg.norm(d))
                if nd > 0.02:
                    Ths += [dict(t, L=float(min(0.16, nd + 0.02))) for t in rising_push(self.obj, R1, p1, np.array([d[0] / nd, d[1] / nd, 0.0]), rng, n=max(2, n2 // 3), zmin=0.2)]
            C = []
            for t in Ths:
                t = dict(t); t.pop("src", None); c = self.gen.instantiate(m2, t, source="d2")
                if c is not None and c["wps"] is not None and (not self.c.get("fix_sweep", False) or self._sweep_ok(c, m2)):
                    C.append(c)
                if len(C) >= n2:
                    break
            if not C:
                continue
            core = np.zeros((len(C), H, 7), np.float32); tp0 = np.zeros((len(C), 3), np.float32); tR0 = np.zeros((len(C), 3, 3), np.float32)
            for k, c in enumerate(C):
                nn = int(c["meta"].get("n_nav", 0)); p0, R0 = c["wps"][nn][0], c["wps"][nn][1]; core[k] = waypoint_actions(p0, R0, list(c["wps"][nn:]), H, c["jaw"], gain=1.0); tp0[k] = p0; tR0[k] = R0.as_matrix()
            ro = self.wm.rollout_core(self.wm.state_from_measure(m2, self.step_geom), core, tp0, tR0)
            thm = self._comb(goal_error_deg(ro["cube_R_members"], Rg) * float(getattr(self, "mask_R", True)), self._pos_err_deg(ro["cube_p_members"][..., :2], self._pw(m)))
            Jm = stage_cost(thm, ro["cube_p_members"], c_); v = float((self._agg(Jm) + self.c["w_U"] * ro["disagreement"].mean(1) / 0.1).min()) + float(self.c.get("d2_cost", 0.25))
            if v < J2[i]:
                J2[i] = v; self.stats["d2_used"] = self.stats.get("d2_used", 0) + 1
        return J2

    def _wm_cost1(self, cands, m, A, Rg, th_now, c_):
        s_ = int(self.c.get("wm_settle", 0))
        if s_ <= 0:
            return super()._wm_cost(cands, m, A, Rg, th_now, c_)
        from opportunistic_play.envs.robot_controller import waypoint_actions
        K = len(cands); H = A.shape[1] + s_; core = np.zeros((K, H, A.shape[2]), np.float32); tp0 = np.zeros((K, 3), np.float32); tR0 = np.zeros((K, 3, 3), np.float32); Rc_ = wxyz_to_R(m["q"])
        for i, c in enumerate(cands):
            nn = int(c["meta"].get("n_nav", 0)) if c["wps"] is not None else 0
            if c["wps"] is not None:
                p0, R0 = (c["wps"][nn][0], c["wps"][nn][1]) if nn > 0 else (np.asarray(m["tcp_p"], float), wxyz_to_R(m["tcp_q"])); W = list(c["wps"][nn:])
                th = c["meta"].get("theta")
                if W and th is not None:
                    rp = np.array(W[-1][0], float) - 0.05 * Rc_.apply(np.asarray(th["a"], float)); rp[2] += 0.03; W.append((rp, W[-1][1]))
                core[i] = waypoint_actions(p0, R0, W, H, c["jaw"], gain=1.0); tp0[i] = p0; tR0[i] = R0.as_matrix()
            else:
                core[i, :A.shape[1]] = A[i]; tp0[i] = m["tcp_p"]; tR0[i] = wxyz_to_R(m["tcp_q"]).as_matrix()
        if self.mask_jaw:
            core[..., 6] = 0.0
        ro = self.wm.rollout_core(self.wm.state_from_measure(m, self.step_geom), core, tp0, tR0)
        thm = self._comb(goal_error_deg(ro["cube_R_members"], Rg) * float(getattr(self, "mask_R", True)), self._pos_err_deg(ro["cube_p_members"][..., :2], self._pw(m)))
        Jm = stage_cost(thm, ro["cube_p_members"], c_); self._ro = (ro, thm, Jm)
        if self.c.get("settle_terminal", True):
            Jm = thm[..., -5:].mean(-1) / 30.0 + stage_cost(thm * 0.0, ro["cube_p_members"], c_)
        return self._agg(Jm) + self.c["w_U"] * ro["disagreement"].mean(1) / 0.1

    def _follow_through(self, it, m, Rc, th_now, in_c):
        n = int(self.c.get("commit", 0))
        if n <= 0:
            if self.gen.cfg.get("arc_tip", False):
                return self._follow_through_tip(it, m, Rc, th_now, in_c)
            return super()._follow_through(it, m, Rc, th_now, in_c)
        moving = np.linalg.norm(m["w"]) > 0.3 or np.linalg.norm(m["v"]) > 0.02; tr = it.get("th_tr", [])
        if it.get("n_ext", 0) >= n or not in_c or not moving or len(tr) < 4 or tr[-4] - th_now < float(self.c.get("commit_deg", 1.0)) or it["meta"].get("theta") is None:
            return False
        old = self.c.get("extend", 0); self.c["extend"] = n
        try:
            return super()._follow_through(it, m, Rc, th_now, in_c)
        finally:
            self.c["extend"] = old

    def _retry_cands(self, m, Rc, th_now):
        sc_ = self.c.get("retry_scales")
        if not sc_:
            return super()._retry_cands(m, Rc, th_now)
        out = []; cap = float(np.radians(float(self.c.get("retry_phi_max", 120.0))))
        for e in sorted(self.retry, key=lambda x: -x["gain"])[:2]:
            if e["n"] >= int(self.c.get("retry_max", 2)):
                continue
            e["n"] += 1
            for sc in sc_:
                t = dict(e["th"], L=float(e["th"]["L"]) * float(sc))
                if t.get("arc"):
                    t["arc"] = dict(t["arc"], Phi=min(float(t["arc"]["Phi"]) * float(sc), cap))
                c = self.gen.instantiate(m, t, source="retry", meta_extra=dict(mem_err=max(th_now - 1.5 * e["gain"], 5.0), v=th_now))
                if c is not None:
                    out.append(c); self.stats["retry"] = self.stats.get("retry", 0) + 1
        return out

    def _follow_through_tip(self, it, m, Rc, th_now, in_c):
        """MPC28._follow_through with the arc applied to the contact point (material point of the theta) and the TCP offset kept."""
        n = int(self.c.get("extend", 0)); tr = it.get("th_tr", [])
        if n <= 0 or it.get("n_ext", 0) >= n or not in_c or len(tr) < 4 or tr[-4] - th_now < float(self.c.get("extend_deg", 2.0)) or it["meta"].get("theta") is None:
            return False
        from opportunistic_play.play.arc import arc_points
        from opportunistic_play.envs.robot_controller import in_workspace
        th = it["meta"]["theta"]; p = np.asarray(m["p"], float); tcp = np.asarray(m["tcp_p"], float); Rl = it["wps"][-1][1]; ms = float(th["ms"]); floor = float(self.gen._z_floor(Rl))
        if th.get("arc"):
            s_w = Rc.apply(np.asarray(th["s"], float)) + p; off = tcp - s_w
            pts = [np.asarray(x, float) + off for x in arc_points(s_w, Rc.apply(np.asarray(th["arc"]["q"], float)) + p, Rc.apply(np.asarray(th["arc"]["u"], float)), 0.5 * float(th["arc"]["Phi"]), n=3)]
        else:
            pts = [tcp + 0.5 * float(th["L"]) * Rc.apply(np.asarray(th["v"], float))]
        new = []
        for q in pts:
            q = np.array(q, float); q[2] = max(q[2], floor)
            if not in_workspace(q):
                return False
            new.append((q, Rl, min(1.0, ms)))
        it["wps"] = list(it["wps"]) + new; it["k"] = len(it["wps"]) - len(new); it["n_ext"] = it.get("n_ext", 0) + 1; self.stats["ext"] = self.stats.get("ext", 0) + 1; return True
