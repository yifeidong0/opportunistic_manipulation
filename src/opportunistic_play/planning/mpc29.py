"""Phase 2.9 planner: Phase 2.8's closed-loop primitive MPC with three additions, each behind a flag so ablations stay one config away.
  * proposals: fixture affordances (planning/affordances29.py) join the pool, frac_fix of the candidates; a larger pool goes through the outcome model, which is cheap, before the world model sees the best (pool_keep);
  * outcome scoring: settled expected error from the two-sided outcome model (models/om29.py): tip with probability p_tip and its rotation, otherwise stay. A goal that needs a tip gains from it, a goal that keeps the support pays for it, with one formula;
  * second stage (depth2): from each promising first move, roll to its predicted settled pose, propose there, score there. A first move with no gain of its own gets the value of its best continuation at a small cost.
Stage count and pool sizes are config. Planner inputs: measured state, goal rotation, scene boxes, tool and object geometry. No name, no goal class, no simulator state."""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import R_to_wxyz, geodesic_deg, wxyz_to_R
from opportunistic_play.planning.affordances29 import fixture_thetas
from opportunistic_play.planning.mpc28 import MPC28


class MPC29(MPC28):
    def _pres(self, cands):
        def pre(c):
            w = c["wps"][min(int(c["meta"].get("n_nav", 0)), len(c["wps"]) - 1)]; return (w[0], w[1])
        return [pre(c) for c in cands]

    def _om(self, m, Rc, thetas, pres, R_goal=None):
        com = np.asarray(m["p"], float) + Rc.apply(np.asarray(self.obj.hull.center_mass, float)); return self.pom.predict(self.obj, self.g.eid, Rc, com, thetas, pres, self.step_geom, R_goal=R_goal), com

    def _settled_err(self, o, Rc, R_goal, th_now):
        """Expected settled goal error per member and candidate (deg): tip, or stay and move, or stay still."""
        M, K = o["p_tip"].shape; es = np.zeros((M, K)); et = np.zeros((M, K))
        for i in range(M):
            es[i] = np.degrees((R_goal * (R.from_rotvec(o["rv_stay"][i]) * Rc).inv()).magnitude()); et[i] = np.degrees((R_goal * (R.from_rotvec(o["rv_tip"][i]) * Rc).inv()).magnitude())
        e = o["p_tip"] * et + (1 - o["p_tip"]) * (o["p_move"] * es + (1 - o["p_move"]) * th_now)
        if "e_q" in o:                                                        # goal head: the outcome of a push has separate modes, the goal picks one
            w = float(self.c.get("w_q", 1.0)); eq = (1 - o["p_reach"]) * o["e_q"] if self.c.get("q_reach", False) else o["e_q"]; e = (1 - w) * e + w * eq
        return e, es, et

    def reset(self):
        super().reset(); self.retry = []

    def _note_end(self, it, m, th_now):
        """A contact that moved the object toward the goal and then lost the gain when the tool left found something the models did not: this object responds there. Remember it, measured, to push further next time. Reads the measured goal error only."""
        super()._note_end(it, m, th_now); tr = it.get("th_tr", []); th = it["meta"].get("theta")
        if self.c.get("retry", False) and th is not None and tr:
            best = float(min(tr)); gain = float(it.get("th_start", th_now)) - best
            if gain >= float(self.c.get("retry_min", 10.0)) and th_now - best >= float(self.c.get("retry_back", 5.0)):
                self.retry.append(dict(th=th, gain=gain, n=0)); self.stats["retry_seen"] = self.stats.get("retry_seen", 0) + 1

    def _plan(self, m, agg, modes, R_goal, eff_index=0):
        n0 = len(self.trace) if self.record else 0
        out = super()._plan(m, agg, modes, R_goal, eff_index)
        if self.record and len(self.trace) > n0 and getattr(self, "_viz", None) is not None:      # logging only: what each proposal looked like to the planner at this decision
            self.trace[-1]["viz"] = self._viz
        self._viz = None
        return out

    def _score28(self, cands, m, agg, modes, R_goal, eff_index):
        J, A, info = super()._score28(cands, m, agg, modes, R_goal, eff_index)
        if self.record:
            ro = getattr(self, "_ro", None); K = len(cands); v = dict(J=[float(x) for x in J], source=[c["meta"].get("source") for c in cands], paths=[[[round(float(u), 4) for u in w[0]] for w in (c["wps"] or [])] for c in cands], n_nav=[int(c["meta"].get("n_nav", 0)) for c in cands])
            if ro is not None and ro[1].shape[1] == K:                         # world-model rollouts of this decision: goal error per tick (member mean) and predicted end pose
                v["th_pred"] = [[round(float(x), 1) for x in r] for r in ro[1].mean(0)]; v["end_R"] = [np.round(r, 4).tolist() for r in ro[0]["cube_R"][:, -1]]; v["end_com"] = [np.round(p, 4).tolist() for p in ro[0]["cube_p"][:, -1]]
            self._viz = v
        R_ = [i for i, c in enumerate(cands) if c["meta"].get("source") == "retry"]
        if R_:                                                                 # measured response outranks prediction, for a bounded number of tries
            lo = float(np.min(J)); J = np.array(J, float); J[R_[int(self.rng.integers(len(R_)))]] = lo - 1.0
        return J, A, info

    def _retry_cands(self, m, Rc, th_now):
        out = []
        for e in sorted(self.retry, key=lambda x: -x["gain"])[:2]:
            if e["n"] >= int(self.c.get("retry_max", 2)):
                continue
            e["n"] += 1
            for sc in (1.4, 1.9):
                t = dict(e["th"], L=float(e["th"]["L"]) * sc)
                if t.get("arc"):
                    t["arc"] = dict(t["arc"], Phi=min(float(t["arc"]["Phi"]) * sc, float(np.radians(120.0))))
                c = self.gen.instantiate(m, t, source="retry", meta_extra=dict(mem_err=max(th_now - 1.5 * e["gain"], 5.0), v=th_now))
                if c is not None:
                    out.append(c); self.stats["retry"] = self.stats.get("retry", 0) + 1
        return out

    def _propose28(self, m, agg, R_goal, Rc, n_cand):
        lim = int(self.c.get("wait_settle", 0))                               # decide on a resting object: an object still falling is about to be somewhere else. No proposal means hold still for two ticks
        if lim and getattr(self, "_waited", 0) < lim and (np.linalg.norm(m["w"]) > 0.25 or np.linalg.norm(m["v"]) > 0.015):
            self._waited = getattr(self, "_waited", 0) + 2; self.stats["waits"] = self.stats.get("waits", 0) + 1; return []
        self._waited = 0; K = int(n_cand); ff = float(self.c.get("frac_fix", 0.0)); out = self._retry_cands(m, Rc, float(geodesic_deg(Rc, R_goal))) if self.c.get("retry", False) else []
        if ff > 0 and self.step_geom is not None:
            for t in fixture_thetas(self.obj, Rc, np.asarray(m["p"], float), self.step_geom, self.rng, n=2 * int(round(ff * K))):
                src = t.pop("src"); c = self.gen.instantiate(m, t, source=src)
                if c is not None:
                    out.append(c); self.stats[src] = self.stats.get(src, 0) + 1
                if len(out) >= int(round(ff * K)):
                    break
        return out + super()._propose28(m, agg, R_goal, Rc, K - len(out))

    def _filters(self, cands, m, R_goal, K):
        """With a large pool (kin_extra) and pool_keep set: rank by the outcome model first, which is cheap, then let the arm's inverse kinematics take the best that it can carry out. pool_keep random proposals stay in the order, so the model cannot close the search on itself."""
        pk = int(self.c.get("pool_keep", 0))
        if pk <= 0 or len(cands) <= K or not getattr(self.pom, "is_om29", False):
            return super()._filters(cands, m, R_goal, K)
        Rc = wxyz_to_R(m["q"]); o, _ = self._om(m, Rc, [c["meta"]["theta"] for c in cands], self._pres(cands), R_goal); e, _, _ = self._settled_err(o, Rc, R_goal, float(geodesic_deg(Rc, R_goal))); order = list(np.argsort(e.mean(0))); head = order[:2 * K]; rest = order[2 * K:]; self.rng.shuffle(rest); mix = [int(i) for i in head[:K - pk]] + [int(i) for i in rest[:pk]] + [int(i) for i in head[K - pk:]]
        return super()._filters([cands[i] for i in mix], m, R_goal, K)

    def _score_pom(self, cands, m, R_goal, th_now, Jl, Jv, A, info):
        if not getattr(self.pom, "is_om29", False):
            return super()._score_pom(cands, m, R_goal, th_now, Jl, Jv, A, info)
        Rc = wxyz_to_R(m["q"]); K = len(cands)
        if "w_wm_tilt" in self.c:                                              # scoring weight from the geometry of the goal: when the gravity direction must change, prediction of a tip matters most
            from opportunistic_play.planning.mpc28 import tilt_yaw
            self.c["w_wm"] = float(self.c["w_wm_tilt"]) if float(tilt_yaw(Rc, R_goal)[0][0]) > 15.0 else float(self.c["w_wm_flat"])
        o, com = self._om(m, Rc, [c["meta"]["theta"] for c in cands], self._pres(cands), R_goal); err, es, et = self._settled_err(o, Rc, R_goal, th_now); M = err.shape[0]
        for i, c in enumerate(cands):
            if "mem_err" in c["meta"]:
                err[:, i] = np.minimum(err[:, i], float(c["meta"]["mem_err"]) + float(self.c.get("mem_margin", 8.0)))
        n_w = max(1, int(round(self.c["cvar_frac"] * M))); cv = np.sort(err, 0)[-n_w:].mean(0); J = cv / 30.0 + float(self.c.get("w_lost", 1.0)) * o["p_lost"].mean(0) + np.maximum(0.0, o["force"] - 60.0) / 60.0 * float(self.c.get("w_force", 0.5))
        pt = o["p_tip"].mean(0); end = com + (pt[:, None] * o["dp_tip"].mean(0) + (1 - pt[:, None]) * o["dp_stay"].mean(0)); lost = (np.abs(end[:, 0]) > 0.33) | (np.abs(end[:, 1]) > 0.33); J = J + 3.0 * lost + self.c["w_noprog"] * (cv > th_now - self.c["noprog_deg"]) * (Jv > th_now / 30.0 - 0.05) + self._tabu_cost(cands) + 0.01 * self.rng.random(K)
        if self.c.get("depth2", False):
            J = self._chain29(cands, m, Rc, com, R_goal, o, J, th_now)
        return J, A, dict(th_pred=[None] * K, dis=err.std(0), pm=o["p_move"].mean(0))

    def _chain29(self, cands, m, Rc, com, R_goal, o, J, th_now):
        """Second stage over the outcome model. Each first move is rolled to the settled pose of its likelier branch; a fresh proposal set is drawn there, with the fixture affordances, and scored by the same model."""
        com_b = np.asarray(self.obj.hull.center_mass, float); order = [int(i) for i in np.argsort(J)[:int(self.c.get("d2_first", 8))] if o["p_move"].mean(0)[int(i)] > 0.3]; n2 = int(self.c.get("d2_second", 6)); J2 = J.copy(); ptm = o["p_tip"].mean(0); pmm = o["p_move"].mean(0); rng = self.rng; self.stats["d2"] = self.stats.get("d2", 0) + len(order)
        for i in order:
            tip = ptm[i] > 0.5; rv = (o["rv_tip"] if tip else o["rv_stay"]).mean(0)[i]; dp = (o["dp_tip"] if tip else o["dp_stay"]).mean(0)[i]; R1 = R.from_rotvec(rv) * Rc; com1 = com + dp; p1 = com1 - R1.apply(com_b); wl = cands[i]["wps"][-1]; pb = ptm[i] if tip else (1 - ptm[i]) * pmm[i]
            m2 = dict(m, q=np.asarray(R_to_wxyz(R1), float), p=p1, tcp_p=np.asarray(wl[0], float), tcp_q=np.asarray(R_to_wxyz(wl[1]), float)); rv2 = (R_goal * R1.inv()).as_rotvec(); th1 = float(np.degrees(np.linalg.norm(rv2))); Ths = list(self._arc_pool(m2, R1, R_goal, rv2, n2, rng))[:3 * n2]
            if self.step_geom is not None:
                Ths = fixture_thetas(self.obj, R1, p1, self.step_geom, rng, n=n2) + Ths
            C = []
            for t in Ths:
                t.pop("src", None); c = self.gen.instantiate(m2, t, source="d2")
                if c is not None:
                    C.append(c)
                if len(C) >= 2 * n2:
                    break
            if not C:
                continue
            o2, _ = self._om(m2, R1, [c["meta"]["theta"] for c in C], self._pres(C), R_goal); e2, _, _ = self._settled_err(o2, R1, R_goal, th1); best = float(e2.mean(0).min()); v = float(pb) * best + (1 - float(pb)) * th_now; J2[i] = min(J[i], v / 30.0 + float(self.c.get("d2_cost", 0.25)))
            if J2[i] < J[i] - 1e-6:
                self.stats["d2_used"] = self.stats.get("d2_used", 0) + 1
        return J2
