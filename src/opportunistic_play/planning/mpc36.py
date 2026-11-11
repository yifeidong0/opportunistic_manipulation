"""Phase 3.6 planner: MPC33 (world-model MPC with the Phase 2.10b candidate generator) with an EXPLICIT, instrumented candidate pre-filter and a
scene-geometry edge risk. Everything below is off unless the controller config names it; a2rk's behaviour is reproduced when none is set.

Pre-filter order (cfg keys, all explicit; every stage logs proposals seen / rejected / kept and its latency in `stats`):
  1. pre_score = "geo"  deterministic geometry pre-score (no learned model): proposals with contact parameters are ordered by the agreement of the
                        push with the goal (translation: push direction toward the goal; rotation: sign of the moment of the push about the COM along the
                        goal rotation axis; face change: contact high on the object) plus a reachability term (contact point 0.25-0.70 m from the robot
                        base); memory/retry proposals keep their place first; only the head (fixed + pre_keep x K, default 2.5 K) goes on.
  2. ws_guard = true    every waypoint of the tool path inside the TCP workspace box (robot_controller.WORKSPACE) by ws_margin (3 cm).
  3. fix_sweep = true   the whole tool body along the path outside every fixture box (MPC210._sweep_ok).
  4. kin = true         inverse-kinematics walk of the path in controller-sized steps (MPC28._kin_ok); the first K feasible proposals are kept.
  strict = true         a stage that rejects every proposal returns NONE (counted as f_empty / f_<stage>_empty) instead of restoring the rejected set
                        (the legacy `keep or cands` / `out or cands[:K]` fallbacks); the planner then holds still for one decision (SkillMPC.plan returns
                        zero actions when there are no candidates) and replans from the measured state. strict = false keeps the legacy fallbacks but
                        counts their use (f_fallback_<stage>).
Edge risk (cfg w_edge36 > 0): J += w_edge36 * risk(predicted member-mean COM at the end of the rollout), where risk is the distance outside the declared
  reach region divided by 0.05 m: reach = the object-lost radius robot_controller.CUBE_LOST["xy"] (0.42 m, the evaluator's `cube_lost` criterion) and the
  TCP workspace box in x / y, both shrunk by edge_margin (default 0.08 m); plus 10 x the distance outside the physical table (half size 1.0 m, never
  reached in this scene; reported for completeness). The legacy MPC33 term `w_edge_wm` (fixed box x[-0.30,0.10], y +-0.24) stays available separately.
"""
import time

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.planning.mpc33 import MPC33
from opportunistic_play.planning.skill_mpc import wxyz_to_R

TABLE_HALF = 1.0


class MPC36(MPC33):
    def reset(self):
        super().reset()
        for k in ("f_proposed", "f_prescore", "f_ws_rej", "f_sweep_rej", "f_kin_seen", "f_kin_rej", "f_kept", "f_empty", "f_ws_empty", "f_sweep_empty", "f_kin_empty", "f_fallback_ws", "f_fallback_sweep", "f_fallback_kin", "f_calls", "f_ms", "edge_hits"):
            self.stats[k] = 0

    # ------------------------------------------------------------------ geometry pre-score
    def _geo_score(self, cands, m, R_goal):
        Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); com = p + Rc.apply(np.asarray(self.obj.hull.center_mass, float)); V = self.obj.world_vertices(Rc, p); z0 = float(V[:, 2].min()); H = max(float(np.ptp(V[:, 2])), 1e-3)
        base = np.array([-0.56, 0.0, 0.0]); g = self.goal; s = np.zeros(len(cands))
        rv = (R_goal * Rc.inv()).as_rotvec() if (R_goal is not None and getattr(self, "mask_R", True)) else np.zeros(3); ang = float(np.linalg.norm(rv)); ax = rv / ang if ang > 1e-6 else None
        tilt = float(np.degrees(np.linalg.norm(rv[:2]))) if ax is not None else 0.0
        d_goal = None
        if getattr(g, "p", None) is not None and getattr(g, "mask_p", True):
            d = np.asarray(g.p, float) - com[:2]
            if np.linalg.norm(d) > 0.01:
                d_goal = d / np.linalg.norm(d)
        for i, c in enumerate(cands):
            th = c["meta"].get("theta")
            if th is None:
                continue
            s_w = Rc.apply(np.asarray(th["s"], float)) + p; v_w = Rc.apply(np.asarray(th["v"], float)); v_w = v_w / max(np.linalg.norm(v_w), 1e-9); sc = 0.0
            if d_goal is not None:
                sc += float(v_w[:2] @ d_goal)
            if ax is not None:
                mom = np.cross(s_w - com, v_w); sc += float(np.sign(mom @ ax)) * min(ang / np.radians(60), 1.0)
            if tilt > 25.0:
                sc += float((s_w[2] - z0) / H > 0.5)
            r = float(np.linalg.norm(s_w - base)); sc -= 2.0 * max(0.0, r - 0.70) / 0.1 + 2.0 * max(0.0, 0.25 - r) / 0.1
            s[i] = sc
        return s

    def _prescore(self, cands, m, R_goal, K):
        it = [i for i, c in enumerate(cands) if c["meta"].get("theta") is not None]; fixed = [i for i in range(len(cands)) if i not in it]
        if not it:
            return cands
        sc = self._geo_score(cands, m, R_goal); order = fixed + [int(i) for i in np.argsort(-sc) if int(i) in set(it)]; n = len(fixed) + int(round(float(self.c.get("pre_keep", 2.5)) * K))
        self.stats["f_prescore"] += 1
        return [cands[i] for i in order[:n]]

    # ------------------------------------------------------------------ explicit filter chain
    def _filters(self, cands, m, R_goal, K):
        t0 = time.time(); st = self.stats; strict = bool(self.c.get("strict", False)); st["f_calls"] += 1; st["f_proposed"] += len(cands); K = self._filters_budget(K)
        if self.c.get("pre_score") == "geo" and len(cands) > K:
            cands = self._prescore(cands, m, R_goal, K)
        if self.c.get("ws_guard", False) and cands:
            from opportunistic_play.envs.robot_controller import WORKSPACE
            mg = float(self.c.get("ws_margin", 0.03)); ok = lambda q: all(WORKSPACE[k][0] + mg <= q[i] <= WORKSPACE[k][1] - mg for i, k in enumerate("xy")) and q[2] <= WORKSPACE["z"][1] - mg
            keep = [c for c in cands if c["wps"] is None or all(ok(np.asarray(w[0], float)) for w in c["wps"])]; st["f_ws_rej"] += len(cands) - len(keep); st["ws_rej"] = st.get("ws_rej", 0) + len(cands) - len(keep)
            if not keep:
                st["f_ws_empty"] += 1
                if not strict:
                    st["f_fallback_ws"] += 1
            cands = keep if strict else (keep or cands)
        if self.c.get("fix_sweep", False) and self.step_geom and cands:
            keep = [c for c in cands if self._sweep_ok(c, m)]; self.rej["seen"] += len(cands); self.rej["sweep"] += len(cands) - len(keep); st["sweep_rej"] = self.rej["sweep"]; st["f_sweep_rej"] += len(cands) - len(keep)
            if not keep:
                st["f_sweep_empty"] += 1
                if not strict:
                    st["f_fallback_sweep"] += 1
            cands = keep if strict else (keep or cands)
        out = self._kin36(cands, m, K, strict) if cands else []
        st["f_kept"] += len(out); st["f_ms"] += int(1000 * (time.time() - t0))
        if not out:
            st["f_empty"] += 1
        return out

    def _kin36(self, cands, m, K, strict):
        if not self.c.get("kin", True):
            return cands[:K]
        u = self.env.unwrapped; ctrl = u.agent.controller.controllers["arm"]; rob = u.agent.robot; q0 = rob.get_qpos().clone(); lim = rob.get_qlimits()[0, :7].cpu().numpy(); p0 = np.asarray(m["tcp_p"], float); R0 = wxyz_to_R(m["tcp_q"]); out = []; seen = 0
        for c in cands:
            if len(out) >= K:
                break
            seen += 1
            if c["wps"] is None or self._kin_ok(c, ctrl, q0, lim, p0, R0):
                out.append(c)
        self.stats["kin_seen"] = self.stats.get("kin_seen", 0) + seen; self.stats["kin_kept"] = self.stats.get("kin_kept", 0) + len(out); self.stats["f_kin_seen"] += seen; self.stats["f_kin_rej"] += seen - len(out)
        if not out:
            self.stats["f_kin_empty"] += 1
            if not strict:
                self.stats["f_fallback_kin"] += 1; return cands[:K]
        return out

    # ------------------------------------------------------------------ edge risk from the declared scene geometry
    def edge_risk(self, end_xy):
        from opportunistic_play.envs.robot_controller import WORKSPACE, CUBE_LOST
        mg = float(self.c.get("edge_margin", 0.08)); e = np.asarray(end_xy, float); r_lost = float(CUBE_LOST["xy"]) - mg
        risk = np.clip(np.abs(e).max(1) - r_lost, 0, None) / 0.05
        risk += (np.clip(e[:, 0] - (WORKSPACE["x"][1] - mg), 0, None) + np.clip(WORKSPACE["x"][0] + mg - e[:, 0], 0, None) + np.clip(np.abs(e[:, 1]) - (WORKSPACE["y"][1] - mg), 0, None)) / 0.05
        risk += 10.0 * np.clip(np.abs(e).max(1) - TABLE_HALF, 0, None) / 0.05
        return risk

    def _wm_cost(self, cands, m, A, Rg, th_now, c_):
        J = super()._wm_cost(cands, m, A, Rg, th_now, c_); we = float(self.c.get("w_edge36", 0.0))
        if we > 0 and getattr(self, "_ro", None) is not None:
            end = np.asarray(self._ro[0]["cube_p"], float)[:, -1]
            if len(end) == len(J):
                risk = self.edge_risk(end[:, :2]); self.stats["edge_hits"] += int((risk > 0).sum()); J = J + we * risk
        return J
