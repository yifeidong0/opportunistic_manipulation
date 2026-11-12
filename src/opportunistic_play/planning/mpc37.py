"""Phase 3.7 hierarchical learned-dynamics MPC: the frozen Phase 3.6 planner (MPC36: geometry pre-score, strict kinematic / sweep / workspace
pre-filter, tick-level world-model rollouts = L1, scene-edge risk, staged goals) plus a depth-2 search over primitive sequences scored by the
primitive-conditioned macro model L2 (scripts/v37/macro37.py; ensemble MLP or conditional diffusion), used ONLY as an additional cost term:
  J37(c) = J_L1(c) + w_macro * min( seq_cost(c), min_{c2 in second(c)} seq_cost(c, c2) )
  seq_cost = E[g_terminal] + lambda_tail * CVaR_alpha(g_terminal) + lambda_time * E[ticks] / 100 + lambda_viol * (P(lost) + edge risk)
             + lambda_epi * between-member spread (deg / 30)
g_terminal = combined goal error (deg / 30, same normalisation as the L1 stage cost) of the SETTLED object pose predicted after the sequence;
risk is accumulated over the sequence (an early edge excursion is not erased by a safe endpoint). The second primitive's candidates are drawn by
the inherited generators (rotation-following arcs, fixture contacts, rising pushes) from the imagined settled state (object pose + TCP pose
predicted by L2; joint configuration and contact tokens copied from the measured start with the tool-contact row cleared), instantiated and
sweep-checked with the same geometry filter. Only the first primitive is executed (bounded prefix = the inherited `execute` ticks), then replan.
No simulator access inside the planner. Macro-model inference runs on the worker's CPU (OPLAY_DEVICE=cpu) unless a GPU is given.
Config keys (CONTROLLERS_37.json, planner block): l2 (model dir name), l2_steps (diffusion), w_macro, m_first, m_second, lam_tail, cvar_alpha,
lam_time, lam_viol, lam_epi, n_samples."""
from __future__ import annotations
import json, sys, time
import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import R_to_wxyz, wxyz_to_R
from opportunistic_play.contacts.extract import contact_tokens
from opportunistic_play.planning.cem_mpc import goal_error_deg
from opportunistic_play.planning.mpc36 import MPC36

sys.path.insert(0, "scripts/v37")


class MPC37(MPC36):
    def _macro_init(self):
        if getattr(self, "_l2", None) is not None:
            return
        from macro37 import load_model, point_estimate, predict
        from seg37 import SOURCES, theta_vec
        self._l2 = load_model(self.c["l2"]); self._pe = point_estimate; self._pf = predict; self._tv = theta_vec; self._src = SOURCES
        cnt = json.load(open("results/phase_3_7/segments/seg37.json"))["counts"]; self._oids = cnt["oids"]; self._tids = cnt["tids"]
        for k in ("macro_evals", "macro_seq", "macro_ms", "macro_used"):
            self.stats.setdefault(k, 0)
        self._tok = np.zeros((3, 17), np.float32); self._tok[:, 7] = 1.0

    def _plan(self, m, agg, modes, R_goal, eff_index=0):
        self._tok = contact_tokens(agg, modes); return super()._plan(m, agg, modes, R_goal, eff_index)

    # ------------------------------------------------------------------ features of (state, primitive) in the seg37 layout (188)
    def _x(self, m, tok, c, src=None):
        R0 = wxyz_to_R(m["q"]); p0 = np.asarray(m["p"], float); Rt0 = wxyz_to_R(m["tcp_q"]); tp0 = np.asarray(m["tcp_p"], float)
        boxes = self.step_geom if isinstance(self.step_geom, (list, tuple)) else ([self.step_geom] if self.step_geom else []); b = boxes[0] if boxes else None
        fxv = np.concatenate([np.asarray(b["center"], float) - p0, np.asarray(b["half"], float), [np.sin(b.get("yaw", 0.0)), np.cos(b.get("yaw", 0.0)), 1.0]]) if b else np.zeros(9)
        src = src or c["meta"].get("source"); src1 = np.eye(len(self._src))[self._src.index(src)] if src in self._src else np.zeros(len(self._src))
        th = c["meta"].get("theta") or {}; nn = int(c["meta"].get("n_nav", 0)); wp = c["wps"][nn]; pre = np.concatenate([np.asarray(wp[0], float) - p0, wp[1].as_matrix().ravel()])
        tool_p = np.asarray(m.get("tool_p", tp0), float); tool_q = m.get("tool_q", m["tcp_q"]); qpos = np.asarray(m.get("qpos", np.zeros(13)), float).reshape(-1)[:13]; T_GT = np.asarray(m["T_GT"], float).reshape(16)
        x = np.concatenate([R0.as_matrix().ravel(), [p0[2]], np.asarray(m["v"], float), np.asarray(m["w"], float), tp0 - p0, Rt0.as_matrix().ravel(), tool_p - p0, wxyz_to_R(tool_q).as_matrix().ravel(), np.pad(qpos, (0, 13 - len(qpos))),
                            np.asarray(tok, float).ravel(), T_GT, fxv, src1, self._tv(th), pre]).astype(np.float32)
        if self._l2["cfg"].get("plan8"):
            from opportunistic_play.envs.robot_controller import waypoint_actions
            p0_, R0_ = (wp[0], wp[1]) if nn > 0 else (tp0, Rt0); a8 = waypoint_actions(p0_, R0_, list(c["wps"][nn:]), 8, c["jaw"], gain=1.0)[:8]; x = np.concatenate([x, np.asarray(a8, np.float32).reshape(-1)[:56]])
        assert x.shape[0] + (3 if self._l2["cfg"].get("frame", "world") == "body" else 0) == self._l2["cfg"]["n_x"], (x.shape, self._l2["cfg"]["n_x"])
        return x

    def _zscores(self, X):
        """Diagnostic: largest |z-score| of each feature block against the training normalisation (feature-mismatch guard)."""
        from macro37 import body_frame
        n = self._l2["norm"]; Xr = body_frame(X) if self._l2["cfg"].get("frame", "world") == "body" else X; z = np.abs((Xr - n.xm) / n.xs)
        blocks = dict(R0=(0, 9), pz=(9, 10), vw=(10, 16), tcp=(16, 28), tool=(28, 40), qpos=(40, 53), tok=(53, 104), T_GT=(104, 120), fx=(120, 129), src=(129, 137), theta=(137, 176), pre=(176, 188))
        return {k: round(float(z[:, a:b].max()), 1) for k, (a, b) in blocks.items()}

    def _pred(self, X):
        oid = self._oids.get(getattr(self.obj, "name", ""), 0); tid = self._tids.get(getattr(self, "tool_name", ""), 0)
        S, fl, rs, _ = self._pf(self._l2, X, np.full(len(X), oid), np.full(len(X), tid), steps=int(self.c.get("l2_steps", 25)), n_s=int(self.c.get("n_samples", 16)))
        return S, fl, rs, self._pe(S)

    def _costs(self, m, S, rs, Rg):
        """Per-sample terminal goal cost (deg / 30) of the predicted settled pose, per-candidate loss probability, epistemic spread, ticks, edge risk."""
        R0 = wxyz_to_R(m["q"]).as_matrix(); p0 = np.asarray(m["p"], float); com_b = np.asarray(self.obj.hull.center_mass, float); Sn, B = S.shape[:2]
        Rh = R.from_rotvec(S[..., 6:9].reshape(-1, 3)).as_matrix().reshape(Sn, B, 3, 3) @ R0; com = p0 + S[..., 9:12] + np.einsum("sbij,j->sbi", Rh, com_b)
        eR = goal_error_deg(Rh, Rg) * float(getattr(self, "mask_R", True)); ep = self._pos_err_deg(com[..., :2], self._pw(m)); g = self._comb(eR, ep) / 30.0
        nm = len(self._l2["nets"]) if self._l2["cfg"]["family"] == "mlp" else Sn; mag = np.degrees(np.linalg.norm(S[:nm, :, 6:9], axis=-1)); dis = mag.std(0) / 30.0
        lost = (rs[:, 1] + rs[:, 2]) if rs is not None else np.zeros(B); ticks = np.expm1(np.clip(S[..., 24].mean(0), 0, 7)); edge = self.edge_risk(com.mean(0)[:, :2])
        return g, lost, dis, ticks, edge

    def _seq_cost(self, g, lost, dis, ticks, edge):
        a = float(self.c.get("cvar_alpha", 0.25)); k = max(1, int(round(a * len(g)))); tail = np.sort(g)[-k:].mean()
        return float(g.mean() + self.c.get("lam_tail", 0.5) * tail + self.c.get("lam_time", 0.1) * ticks / 100.0 + self.c.get("lam_viol", 1.0) * (lost + edge) + self.c.get("lam_epi", 0.3) * dis)

    def _imagine(self, m, P):
        R0 = wxyz_to_R(m["q"]); p0 = np.asarray(m["p"], float); R2 = R.from_rotvec(P[6:9]) * R0; p2 = p0 + P[9:12]; Rt0 = wxyz_to_R(m["tcp_q"]); tp0 = np.asarray(m["tcp_p"], float)
        Rt2 = R.from_rotvec(P[21:24]) * Rt0; tp2 = tp0 + P[18:21]; off = Rt0.inv().apply(np.asarray(m.get("tool_p", tp0), float) - tp0); z3 = np.zeros(3)
        m2 = dict(m, q=np.asarray(R_to_wxyz(R2), float), p=p2, v=z3, w=z3, tcp_p=tp2, tcp_q=np.asarray(R_to_wxyz(Rt2), float), tcp_v=z3, tcp_w=z3, tool_p=tp2 + Rt2.apply(off), tool_q=np.asarray(R_to_wxyz(Rt2 * Rt0.inv() * wxyz_to_R(m.get("tool_q", m["tcp_q"]))), float), contacts=[])
        tok2 = np.asarray(self._tok, np.float32).copy(); tok2[0] = 0.0; tok2[0, 7] = 1.0
        return m2, tok2

    def _second(self, m2, n2, rng):
        from opportunistic_play.planning.affordances29 import fixture_thetas
        from opportunistic_play.play.arc import rising_push
        R1 = wxyz_to_R(m2["q"]); p1 = np.asarray(m2["p"], float); com1 = p1 + R1.apply(np.asarray(self.obj.hull.center_mass, float)); R_goal = R.from_matrix(self._Rg); out = []
        rv2 = (R_goal * R1.inv()).as_rotvec() if getattr(self, "mask_R", True) else np.zeros(3); Ths = []
        if np.degrees(np.linalg.norm(rv2)) > 10.0:
            Ths += [(t, "arc") for t in list(self._arc_pool(m2, R1, R_goal, rv2, n2, rng))[:2 * n2]]
        if self.step_geom:
            Ths = [(t, "geo") for t in fixture_thetas(self.obj, R1, p1, self.step_geom, rng, n=n2)] + Ths
        if getattr(self, "p_goal", None) is not None:
            d = np.asarray(self.p_goal, float) - com1[:2]; nd = float(np.linalg.norm(d))
            if nd > 0.02:
                Ths += [(dict(t, L=float(min(0.16, nd + 0.02))), "rise") for t in rising_push(self.obj, R1, p1, np.array([d[0] / nd, d[1] / nd, 0.0]), rng, n=max(2, n2 // 3), zmin=0.2)]
        for t, s in Ths:
            t = dict(t); t.pop("src", None); c = self.gen.instantiate(m2, t, source="d2")
            if c is not None and c["wps"] is not None and (not self.c.get("fix_sweep", False) or self._sweep_ok(c, m2)):
                out.append((c, s))
            if len(out) >= n2:
                break
        return out

    def _wm_cost(self, cands, m, A, Rg, th_now, c_):
        J = super()._wm_cost(cands, m, A, Rg, th_now, c_); wmac = float(self.c.get("w_macro", 0.0))
        if wmac <= 0 or len(cands) < 2:
            return J
        self._macro_init(); self._Rg = np.asarray(Rg, float); t0 = time.time(); n1 = int(self.c.get("m_first", 6)); n2 = int(self.c.get("m_second", 8))
        order = [int(i) for i in np.argsort(J)[:n1] if cands[int(i)]["wps"] is not None]
        if not order:
            return J
        X1 = np.stack([self._x(m, self._tok, cands[i]) for i in order]); S1, fl1, rs1, P1 = self._pred(X1); self._zdiag = self._zscores(X1); g1, lost1, dis1, t1, edge1 = self._costs(m, S1, rs1, self._Rg); Jm = np.full(len(cands), np.nan); trace = []
        for k, i in enumerate(order):
            stop = self._seq_cost(g1[:, k], lost1[k], dis1[k], t1[k], edge1[k]); best = stop; best_j = -1
            m2, tok2 = self._imagine(m, P1[k]); C2 = self._second(m2, n2, self.rng)
            if C2:
                X2 = np.stack([self._x(m2, tok2, c, s) for c, s in C2]); S2, fl2, rs2, P2 = self._pred(X2); g2, lost2, dis2, t2, edge2 = self._costs(m2, S2, rs2, self._Rg)
                for j in range(len(C2)):
                    v = self._seq_cost(g2[:, j], lost1[k] + lost2[j], dis1[k] + dis2[j], t1[k] + t2[j], edge1[k] + edge2[j])
                    if v < best:
                        best = v; best_j = j
                self.stats["macro_seq"] += len(C2)
            Jm[i] = best; trace.append(dict(i=i, src=cands[i]["meta"].get("source"), J1=round(float(J[i]), 3), stop=round(stop, 3), best=round(best, 3), second=(C2[best_j][1] if best_j >= 0 else None), n2=len(C2), g1=round(float(g1[:, k].mean()), 3), lost=round(float(lost1[k]), 3), dis=round(float(dis1[k]), 3)))
            if best_j >= 0:
                self.stats["macro_used"] += 1
        Jm[np.isnan(Jm)] = np.nanmax(Jm)
        self.stats["macro_evals"] += len(order); self.stats["macro_ms"] += 1000.0 * (time.time() - t0); self._macro_trace = dict(z=self._zdiag, trace=trace)
        return J + wmac * Jm
