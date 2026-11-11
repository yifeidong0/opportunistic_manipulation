"""Phase 2.10 planner: the Phase 2.9 primitive MPC with one masked goal for reorientation, reposition and repose, plus options behind flags.

Goal: GoalSpec (bench210/goals210.py), p = planar COM target or None, R = orientation or None. Every score uses the same normalised error
e = mask_R * geodesic(R, R*) + 600 deg/m * mask_p * |com_xy - p*|  (5 cm weighs as 30 deg). Without an orientation target the rotation plumbing of the
parent planner gets the measured orientation as its "goal", and no rotation term enters any score (strict mask).

Flags (all off = "Phase 2.9 frozen controller with the 2.10 goal interface", the baseline):
  twist_geo   geometric samples ranked by how well the quasi-static planar twist of a push (force along the push, yaw from its lever arm about the
              centre of mass) matches the required twist, translation and rotation together; replaces the torque-only ranking.
  mix210      proposal mixture from the goal's geometry instead of a fixed 70 % rotation-following share: full share when the gravity direction must
              change, half for a turn about the vertical, none without an orientation target; the rest go to twist-ranked samples.
  fix_sweep   the held tool's body is swept along the whole waypoint path (travel and contact legs) and a proposal whose tool would sink more than
              3 mm into a fixture box is dropped; logged as rejected.
  cem         bounded local refinement: the n_elite best proposals are perturbed (contact point on the surface, approach, push direction and length,
              depth, arc angle) for cem_rounds rounds of cem_n samples each, filtered like proposals, and scored with the same normalisation as the
              first batch. cem_budget=True takes the refined samples out of the first batch so the number of scored proposals stays equal.
Inputs: measured state, goal, scene boxes, tool and object geometry. No name, no task class, no simulator state."""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import geodesic_deg, wxyz_to_R
from opportunistic_play.planning.cem_mpc import goal_error_deg, stage_cost
from opportunistic_play.planning.mpc28 import tilt_yaw
from opportunistic_play.planning.mpc29 import MPC29

DEG_PER_M = 600.0


class MPC210(MPC29):
    def set_goal(self, goal):
        self.goal = goal; self.p_goal = None if goal.p is None else [float(goal.p[0]), float(goal.p[1])]; self.mask_R = goal.R is not None
        self.dpm = float(getattr(goal, "deg_per_m", DEG_PER_M))                # deg per metre of position error: 600 (5 cm) in 2.10, 1000 (3 cm) in 2.10b

    def reset(self):
        super().reset(); self.rej = dict(sweep=0, seen=0)

    # ------------------------------------------------------------------ goal plumbing
    def _plan(self, m, agg, modes, R_goal, eff_index=0):
        if getattr(self, "goal", None) is not None and self.goal.R is not None:      # gravity-direction change still needed (deg), from the measured and goal orientations
            Rc_ = wxyz_to_R(m["q"]); a_ = Rc_.inv().apply([0, 0, -1.0]); b_ = self.goal.R.inv().apply([0, 0, -1.0]); self._need_tilt = float(np.degrees(np.arccos(np.clip(a_ @ b_, -1.0, 1.0))))
        else:
            self._need_tilt = 0.0
        ht = float(self.c.get("hold_tol", 0.0))
        if ht > 0 and getattr(self, "goal", None) is not None:                 # inside hold_tol x the task tolerance in every masked part: stop and let the object come to rest
            Rc = wxyz_to_R(m["q"]); eR, ep = self.goal.errors(self._com(m, Rc), Rc)
            if eR <= ht * float(getattr(self.goal, "tol_deg", 30.0)) and ep <= ht * float(getattr(self.goal, "tol_m", 0.05)):
                if self.intent is not None:
                    self.stats["holds"] = self.stats.get("holds", 0) + 1
                self.intent = None; E = int(self.c["execute"]); return np.zeros((E, 7), np.float32), dict(J=0.0, th_pred=None, disagreement=0.0)
        if not getattr(self, "mask_R", True):
            R_goal = wxyz_to_R(m["q"])                                          # no orientation target: the parent's rotation plumbing sees no rotation to do
        return super()._plan(m, agg, modes, R_goal, eff_index)

    def _com(self, m, Rc):
        return np.asarray(m["p"], float) + Rc.apply(np.asarray(self.obj.hull.center_mass, float))

    def _pos_err_deg(self, com_xy, w=1.0):
        if self.p_goal is None:
            return 0.0 * np.asarray(com_xy)[..., 0]
        return w * getattr(self, "dpm", DEG_PER_M) * np.linalg.norm(np.asarray(com_xy)[..., :2] - np.asarray(self.p_goal, float), axis=-1)

    def _pw(self, m=None):
        """Weight of the position part in the scores. seq_rot (joint goals only): while the measured orientation error is above 0.8 x tolerance the
        position part counts w_seq (pushes through the centre of mass keep an orientation, turns and tips move the object, so the part that is hard to
        keep is done first); 1 otherwise and for one-part goals."""
        ws = float(self.c.get("w_seq", 0.0))
        if ws <= 0 or not getattr(self, "mask_R", True) or self.p_goal is None or m is None or getattr(self, "goal", None) is None:
            return 1.0
        Rc = wxyz_to_R(m["q"]); eR, _ = self.goal.errors(self._com(m, Rc), Rc); return ws if eR > 24.0 else 1.0

    def _comb(self, eR, ep):
        """Joint error of the two normalised parts (deg). joint = sum (default): eR + ep. joint = max: the worse part plus a quarter of the other, so
        progress on one part cannot hide a loss on the other; identical to sum when the goal has only one part (the other is zero)."""
        if self.c.get("joint", "sum") == "max":
            return np.maximum(eR, ep) + 0.25 * np.minimum(eR, ep)
        return eR + ep

    def _goal_err(self, m, Rc, R_goal):
        e = float(geodesic_deg(Rc, R_goal)) if getattr(self, "mask_R", True) else 0.0
        return float(self._comb(e, float(self._pos_err_deg(self._com(m, Rc)[:2]))))

    def _err(self, Rc, R_goal):
        """Orientation part only, unless the simulator oracle is labelling (then the masked error at the last measured state, position included)."""
        m = getattr(self, "_oracle_m", None)
        if m is not None:
            return float(self._goal_err(m(), Rc, R_goal))
        return float(geodesic_deg(Rc, R_goal)) if getattr(self, "mask_R", True) else 0.0

    def _oracle_closed_loop(self, cands, R_goal):
        """PRIVILEGED DIAGNOSTIC (simulator ranking, never a deployable method): the parent's closed-loop execution of every candidate from the saved
        state, with the masked goal error (position included) read from the live simulator."""
        u = self.env.unwrapped; self._oracle_m = u.measure
        try:
            return super()._oracle_closed_loop(cands, R_goal)
        finally:
            self._oracle_m = None

    # ------------------------------------------------------------------ proposals
    def _need(self, m, Rc, R_goal):
        """Required planar displacement (m, world xy) and rotation vector (world); zero where the goal has no target."""
        d = np.zeros(2) if self.p_goal is None else np.asarray(self.p_goal, float) - self._com(m, Rc)[:2]
        rv = (R_goal * Rc.inv()).as_rotvec() if getattr(self, "mask_R", True) else np.zeros(3)
        return d, rv

    def _geo_thetas(self, m, Rc, rv_w, n, rng):
        if not self.c.get("twist_geo", False):
            return super()._geo_thetas(m, Rc, rv_w, n, rng)
        com_b = np.asarray(self.obj.hull.center_mass, float); pool = [self.gen.sample_theta(m, rng) for _ in range(n)]; d, rv = self._need(m, Rc, getattr(self, "_Rg", Rc))
        s = np.stack([p["s"] for p in pool]) - com_b; v = np.stack([p["v"] for p in pool]); a = np.stack([p["a"] for p in pool]); r_w = Rc.apply(s); f_w = Rc.apply(0.5 * v + 0.5 * a)
        rho = max(0.5 * float(self.obj.size), 0.02)
        tw = np.concatenate([f_w, np.cross(r_w, f_w) / rho], 1)                                    # quasi-static twist direction of each push: (force, moment / radius of gyration)
        ang = float(np.linalg.norm(rv)); dn = float(np.linalg.norm(d))
        want = np.concatenate([np.r_[d / max(dn, 1e-9), 0.0] * min(1.0, getattr(self, "dpm", DEG_PER_M) * dn / 30.0), rv / max(ang, 1e-9) * min(1.0, np.degrees(ang) / 30.0)])
        if np.linalg.norm(want) < 1e-6:
            return pool
        sc = (tw @ want) / (np.linalg.norm(tw, axis=1) * np.linalg.norm(want) + 1e-9) + rng.normal(0, 0.05, n)
        return [pool[i] for i in np.argsort(-sc)]

    def _propose28(self, m, agg, R_goal, Rc, n_cand):
        self._Rg = R_goal; fa = self.c.get("frac_arc", 0.0); changed = False
        if not getattr(self, "mask_R", True):
            self.c["frac_arc"] = 0.0; changed = True                            # a rotation-following contact needs a rotation to follow
        elif self.c.get("mix210", False):
            ti = float(tilt_yaw(Rc, R_goal)[0][0]); self.c["frac_arc"] = fa if ti > 15.0 else 0.5 * fa; changed = True
        try:
            return super()._propose28(m, agg, R_goal, Rc, n_cand)
        finally:
            if changed:
                self.c["frac_arc"] = fa

    def _sweep_ok(self, c, m):
        """Tool body along the whole path (5 samples per leg) stays outside every fixture box grown by -3 mm."""
        from opportunistic_play.envs.fixtures import inside
        if c["wps"] is None or not self.step_geom:
            return True
        B = self.g.body
        if len(B) > 60:
            B = B[np.linspace(0, len(B) - 1, 60).astype(int)]
        p = np.asarray(m["tcp_p"], float); Rr = wxyz_to_R(m["tcp_q"])
        for w in c["wps"]:
            pw = np.asarray(w[0], float); rv = (w[1] * Rr.inv()).as_rotvec()
            for f in (0.2, 0.4, 0.6, 0.8, 1.0):
                P = (R.from_rotvec(rv * f) * Rr).apply(B) + p + f * (pw - p)
                if inside(P, self.step_geom, -0.003).any():
                    return False
            p, Rr = pw, w[1]
        return True

    # ------------------------------------------------------------------ Phase 2.10b H2 options (off unless set): value-guided proposal pre-ranking and terminal value
    def _vnet(self):
        if getattr(self, "_vn", None) is None:
            from opportunistic_play.bench210b.value210b import VNet, tool_extents
            self._vn = VNet.load(self.c["value_path"]); self._te = tool_extents(getattr(self, "tool_name", None) or "ycb:004_sugar_box")
        return self._vn

    def _V(self, Rl, Cl, hi=1):
        """Reachability V_h (h = value210b.HS[hi], default within 2 primitives) and ensemble std for states (lists of Rotation, COM) and the current goal."""
        from opportunistic_play.bench210b.value210b import vfeat
        vn = self._vnet(); sg = self._near_box(np.asarray(Cl[0], float)) if self.step_geom else None
        fx = [dict(center=sg["center"], half=sg["half"], yaw=float(sg.get("yaw", 0.0)))] if sg is not None else []
        Vb = np.asarray(self.obj.hull.vertices, float); cb = np.asarray(self.obj.hull.center_mass, float); g = self.goal
        X = np.stack([vfeat(Vb, cb, float(self.obj.size), self._te, Rr, np.asarray(cc, float), g.R, g.p, fx) for Rr, cc in zip(Rl, Cl)]); P, S = vn.predict(X)
        return P[:, hi], S[:, hi]

    def _prerank(self, cands, m, R_goal, K):
        """prerank = geo (M2: outcome-model successor, masked goal error), value (M3: outcome-model successor -> V, minus half its ensemble std) or
        random (control). Expected over the outcome model's move probability. Proposals without contact parameters (memory, retry) keep their place
        first; 80 % of the walk order by score, the rest random, then the inverse-kinematics filter keeps the first K feasible."""
        mode = self.c["prerank"]; Rc = wxyz_to_R(m["q"]); com = self._com(m, Rc); it = [i for i, c in enumerate(cands) if c["meta"].get("theta") is not None]; fixed = [i for i in range(len(cands)) if i not in it]
        score = np.full(len(cands), -np.inf)
        if mode == "random" or not it:
            score[it] = self.rng.random(len(it))
        else:
            sub = [cands[i] for i in it]; sg = self._near_box(com)
            rv, dp, pm, pe, force, pf = self.pom.predict(self.obj, self.g.eid, Rc, com, [c["meta"]["theta"] for c in sub], self._pres(sub), (sg["center"] if sg is not None else None), (sg["half"] if sg is not None else None))
            rvm, dpm, pmm = rv.mean(0), dp.mean(0), pm.mean(0); Rn = [R.from_rotvec(rvm[i]) * Rc for i in range(len(sub))]; cn = [com + dpm[i] for i in range(len(sub))]
            if mode == "geo":
                eR = np.array([float(geodesic_deg(x, R_goal)) for x in Rn]) * float(getattr(self, "mask_R", True))
                e = self._comb(eR, self._pos_err_deg(np.stack(cn)[:, :2], self._pw(m))); s_ = -(pmm * e + (1 - pmm) * float(self._goal_err(m, Rc, R_goal)))
            else:
                v1, sd1 = self._V(Rn, cn); v0, _ = self._V([Rc], [com]); s_ = pmm * (v1 - 0.5 * sd1) + (1 - pmm) * float(v0[0])
            score[it] = s_
        order = fixed + [int(i) for i in np.argsort(-score) if int(i) not in fixed]; nh = len(fixed) + int(round(0.8 * K)); rest = order[nh:]; self.rng.shuffle(rest)
        self.stats["prerank"] = self.stats.get("prerank", 0) + 1
        return [cands[i] for i in (order[:nh] + rest)[:len(fixed) + int(2.5 * K)]]      # only the head of the order goes on to the fixture sweep and the IK walk (cost)

    def _filters(self, cands, m, R_goal, K):
        if self.c.get("prerank") and len(cands) > K:
            cands = self._prerank(cands, m, R_goal, K)
        return self._filters210(cands, m, R_goal, K)

    def _filters210(self, cands, m, R_goal, K):
        K = self._filters_budget(K)
        if self.c.get("ws_guard", False):                                       # Phase 2.10b post-freeze option: keep every waypoint of the tool 3 cm inside the TCP workspace (the safety stop's box)
            from opportunistic_play.envs.robot_controller import WORKSPACE
            mg = 0.03; ok = lambda p: all(WORKSPACE[k][0] + mg <= p[i] <= WORKSPACE[k][1] - mg for i, k in enumerate("xy")) and p[2] <= WORKSPACE["z"][1] - mg
            keep = [c for c in cands if c["wps"] is None or all(ok(np.asarray(w[0], float)) for w in c["wps"])]; self.stats["ws_rej"] = self.stats.get("ws_rej", 0) + len(cands) - len(keep); cands = keep or cands
        if self.c.get("fix_sweep", False) and self.step_geom:
            keep = [c for c in cands if self._sweep_ok(c, m)]; self.rej["seen"] += len(cands); self.rej["sweep"] += len(cands) - len(keep); self.stats["sweep_rej"] = self.rej["sweep"]
            cands = keep or cands
        return super()._filters(cands, m, R_goal, K)

    # ------------------------------------------------------------------ scoring with the masked goal
    def _wm_cost(self, cands, m, A, Rg, th_now, c_):
        from opportunistic_play.envs.robot_controller import waypoint_actions
        K = len(cands); H = A.shape[1]; core = np.zeros((K, H, A.shape[2]), np.float32); tp0 = np.zeros((K, 3), np.float32); tR0 = np.zeros((K, 3, 3), np.float32)
        for i, c in enumerate(cands):
            nn = int(c["meta"].get("n_nav", 0)) if c["wps"] is not None else 0
            if nn > 0:
                p0, R0 = c["wps"][nn][0], c["wps"][nn][1]; core[i] = waypoint_actions(p0, R0, list(c["wps"][nn:]), H, c["jaw"], gain=1.0); tp0[i] = p0; tR0[i] = R0.as_matrix()
            else:
                core[i] = A[i]; tp0[i] = m["tcp_p"]; tR0[i] = wxyz_to_R(m["tcp_q"]).as_matrix()
        if self.mask_jaw:
            core[..., 6] = 0.0
        ro = self.wm.rollout_core(self.wm.state_from_measure(m, self.step_geom), core, tp0, tR0)
        thm = self._comb(goal_error_deg(ro["cube_R_members"], Rg) * float(getattr(self, "mask_R", True)), self._pos_err_deg(ro["cube_p_members"][..., :2], self._pw(m)))
        pk = getattr(self, "p_keep", None)
        if pk is not None:
            g_k, r_k = np.asarray(pk[0], float), float(pk[1]); thm = thm + float(getattr(self, "dpm", DEG_PER_M)) * np.clip(np.linalg.norm(ro["cube_p_members"][..., :2] - g_k[:2], axis=-1) - r_k, 0.0, None)
        rk = getattr(self, "R_keep", None)
        if rk is not None:
            thm = thm + np.clip(goal_error_deg(ro["cube_R_members"], np.asarray(rk[0], float)) - float(rk[1]), 0.0, None)
        Jm = stage_cost(thm, ro["cube_p_members"], c_); self._ro = (ro, thm, Jm)
        w_g = float(self.c.get("w_tilt_guard", 0.0))                           # (post hoc option, off in the frozen controller) the goal keeps the support: tilt predicted by the two most pessimistic members counts against the proposal
        if w_g > 0:
            Rc_ = wxyz_to_R(m["q"])
            if (not getattr(self, "mask_R", True)) or float(tilt_yaw(Rc_, R.from_matrix(Rg))[0][0]) <= 15.0:
                dn = ro["cube_R_members"][..., 2, :]; d0 = Rc_.as_matrix()[2]; tl = np.degrees(np.arccos(np.clip(dn @ d0, -1.0, 1.0))).max(-1)
                Jm = Jm + w_g * np.clip(np.sort(tl, 0)[-2:].mean(0) - 10.0, 0.0, None)[None] / 30.0
        return self._agg(Jm) + self.c["w_U"] * ro["disagreement"].mean(1) / 0.1

    def _agg(self, X):
        """Aggregate over ensemble members (axis 0). risk = cvar (Phase 2.9: mean of the worst cvar_frac), mean, or opt (mean of the best cvar_frac:
        a proposal that some members expect to work is tried, which matters when failure is cheap and the needed event is rare)."""
        r = self.c.get("risk", "cvar"); n_w = max(1, int(round(self.c["cvar_frac"] * X.shape[0]))); S = np.sort(X, 0)
        if self.c.get("risk_face") and getattr(self, "_need_tilt", 0.0) > 25.0:  # post-freeze option: goals that need a support-face change use this aggregation (a tip is a rare event)
            r = self.c["risk_face"]
        return S[-n_w:].mean(0) if r == "cvar" else (X.mean(0) if r == "mean" else S[:n_w].mean(0))

    def _pom_cost(self, cands, m, Rc, R_goal, th_now, Jv):
        """MPC28._score_pom with the masked error: per member the predicted end pose, expected over move / stay, risk-averse over members."""
        com = self._com(m, Rc); K = len(cands); sg = self._near_box(com); thetas = [c["meta"]["theta"] for c in cands]
        rv, dp, pm, pe, force, pf = self.pom.predict(self.obj, self.g.eid, Rc, com, thetas, self._pres(cands), (sg["center"] if sg is not None else None), (sg["half"] if sg is not None else None))
        M = rv.shape[0]; err = np.zeros((M, K)); mR = float(getattr(self, "mask_R", True)); pw = self._pw(m)
        for mi in range(M):
            err[mi] = self._comb(mR * np.degrees((R_goal * (R.from_rotvec(rv[mi]) * Rc).inv()).magnitude()), self._pos_err_deg(com[None, :2] + dp[mi][:, :2], pw))
        th_now_s = th_now if pw == 1.0 else float(self._comb(mR * float(geodesic_deg(Rc, R_goal)), float(self._pos_err_deg(com[:2], pw))))
        err = pm * err + (1 - pm) * th_now_s
        for i, c in enumerate(cands):
            if "mem_err" in c["meta"]:
                err[:, i] = np.minimum(err[:, i], float(c["meta"]["mem_err"]) + float(self.c.get("mem_margin", 8.0)))
        cv = self._agg(err); J = cv / 30.0 + self.c["w_U"] * np.degrees(np.linalg.norm(rv - rv.mean(0), axis=2)).mean(0) / 10.0
        J = J + np.maximum(0.0, force - 60.0) / 60.0 * float(self.c.get("w_force", 0.5))
        end = com + dp.mean(0); lost = (np.abs(end[:, 0]) > 0.33) | (np.abs(end[:, 1]) > 0.33); J = J + 3.0 * lost
        if self.c.get("ws_guard", False):                                       # post-freeze option: predicted end near the table edge costs (objects drifting off the table, 64 official failures)
            J = J + float(self.c.get("w_edge", 1.0)) * (np.clip(np.abs(end[:, 0] + 0.10) - 0.20, 0, None) + np.clip(np.abs(end[:, 1]) - 0.24, 0, None)) / 0.05 + self.c["w_noprog"] * (cv > th_now_s - self.c["noprog_deg"]) * (Jv > th_now / 30.0 - 0.05)
        return J + self._tabu_cost(cands) + 0.01 * self.rng.random(K), pm

    def _time_raw(self, cands, m):
        T = np.zeros(len(cands)); p0 = np.asarray(m["tcp_p"], float); R0 = wxyz_to_R(m["tcp_q"])
        for i, c in enumerate(cands):
            p, Rr = p0, R0
            for x in (c["wps"] or []):
                T[i] += max(np.linalg.norm(np.asarray(x[0], float) - p) / 0.019, (x[1] * Rr.inv()).magnitude() / 0.095); p, Rr = np.asarray(x[0], float), x[1]
        return T

    def _score210(self, cands, m, R_goal, zs=None):
        """Outcome model and world model blended after normalisation, plus time. zs: normalisation of an earlier batch of the same decision (refinement)."""
        Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); th_now = self._goal_err(m, Rc, R_goal); K = len(cands)
        A = np.stack([c["actions"] for c in cands]).astype(np.float32)
        if self.mask_jaw:
            A[..., 6] = 0.0
        if self.z_rest is None:
            self.z_rest = float(p[2])
        c_ = dict(self.c, z_hi=float(self.z_rest or p[2]) + 0.06, xy_lim=0.3)
        Jv = np.array([float(c["meta"].get("v", th_now)) / 30.0 for c in cands]); Jp, pm = self._pom_cost(cands, m, Rc, R_goal, th_now, Jv); w = float(self.c.get("w_wm", 0.0)); T = self._time_raw(cands, m)
        Jw = self._wm_cost(cands, m, A, R_goal.as_matrix(), th_now, c_) if (w > 0 and self.wm is not None) else np.zeros(K)
        if zs is None:
            zs = dict(p=(Jp.mean(), max(float(Jp.std()), 1e-6)), w=(Jw.mean(), max(float(Jw.std()), 1e-6)), t=(T.mean(), max(float(T.std()), 1e-6)))
        z = lambda x, k: (x - zs[k][0]) / zs[k][1]
        J = (1 - w) * z(Jp, "p") + w * z(Jw, "w") + float(self.c.get("w_time", 0.0)) * z(T, "t")
        lam = float(self.c.get("term_v", 0.0))
        if lam > 0 and w > 0 and self.wm is not None and getattr(self, "_ro", None) is not None:   # Phase 2.10b M4/M5: terminal reachability of each world-model member's end state
            ro = self._ro[0]; Re = ro["cube_R_members"][:, :, -1]; Pe = ro["cube_p_members"][:, :, -1]; Mm, Kk = Pe.shape[:2]
            v, _ = self._V([R.from_matrix(Re[a, b]) for a in range(Mm) for b in range(Kk)], [Pe[a, b] for a in range(Mm) for b in range(Kk)]); v = v.reshape(Mm, Kk); Jt = -(v.mean(0) - 0.5 * v.std(0))
            if "v" not in zs:
                zs["v"] = (Jt.mean(), max(float(Jt.std()), 1e-6))
            J = J + lam * z(Jt, "v")
        return J, A, dict(th_pred=[None] * K, dis=np.zeros(K), pm=pm.mean(0)), zs

    def _refine(self, cands, J, m, R_goal, n_new):
        """Perturbations of the best proposals, instantiated and filtered like proposals; returns new candidates (at most n_new)."""
        out = []; rng = self.rng; ne = int(self.c.get("cem_elite", 4)); order = [int(i) for i in np.argsort(J)[:ne] if cands[int(i)]["meta"].get("theta") is not None]; sc = float(self.c.get("cem_scale", 0.2))
        if not order:
            return out
        tries = 0
        while len(out) < n_new and tries < 4 * n_new:
            tries += 1; c0 = cands[order[tries % len(order)]]; th = self.gen.perturb_theta(dict(c0["meta"]["theta"]), sc, rng)
            if th.get("arc"):
                th["arc"] = dict(th["arc"], Phi=float(np.clip(float(th["arc"]["Phi"]) * np.exp(rng.normal(0, 0.25 * sc / 0.2)), np.radians(10), np.radians(120))))
            th["face"] = c0["meta"]["theta"].get("face"); c = self.gen.instantiate(m, th, source="cem", meta_extra=dict(parent=c0["meta"].get("source")))
            if c is not None and (not self.c.get("fix_sweep", False) or self._sweep_ok(c, m)):
                out.append(c)
        return self._kin_filter(out, m, n_new) if (out and self.c.get("kin", False)) else out

    def _score28(self, cands, m, agg, modes, R_goal, eff_index):
        if self.mode != "pom" or getattr(self.pom, "is_om29", False):
            return super()._score28(cands, m, agg, modes, R_goal, eff_index)
        J, A, info, zs = self._score210(cands, m, R_goal)
        n_cem = int(self.c.get("cem_n", 0)) * int(self.c.get("cem_rounds", 0))
        if n_cem > 0:
            for r in range(int(self.c["cem_rounds"])):
                ext = self._refine(cands, J, m, R_goal, int(self.c["cem_n"]))
                if not ext:
                    break
                J2, A2, info2, _ = self._score210(ext, m, R_goal, zs); cands.extend(ext); J = np.concatenate([J, J2]); A = np.concatenate([A, A2]); info = dict(th_pred=info["th_pred"] + info2["th_pred"], dis=np.concatenate([info["dis"], info2["dis"]]), pm=np.concatenate([info["pm"], info2["pm"]]))
                self.stats["cem"] = self.stats.get("cem", 0) + len(ext)
            self.stats["cem_win"] = self.stats.get("cem_win", 0) + int(cands[int(np.argmin(J))]["meta"].get("source") == "cem")
        R_ = [i for i, c in enumerate(cands) if c["meta"].get("source") == "retry"]
        if R_:                                                                 # measured response outranks prediction, for a bounded number of tries (as Phase 2.9)
            J = np.array(J, float); J[R_[int(self.rng.integers(len(R_)))]] = float(np.min(J)) - 1.0
        if self.record:
            ro = getattr(self, "_ro", None); v = dict(J=[float(x) for x in J], source=[c["meta"].get("source") for c in cands], paths=[[[round(float(u), 4) for u in w[0]] for w in (c["wps"] or [])] for c in cands], n_nav=[int(c["meta"].get("n_nav", 0)) for c in cands])
            if ro is not None and ro[1].shape[1] == len(cands):
                v["th_pred"] = [[round(float(x), 1) for x in r] for r in ro[1].mean(0)]; v["end_R"] = [np.round(r, 4).tolist() for r in ro[0]["cube_R"][:, -1]]; v["end_com"] = [np.round(p, 4).tolist() for p in ro[0]["cube_p"][:, -1]]
            self._viz = v
        return J, A, info

    def _filters_budget(self, K):
        return K - (int(self.c.get("cem_n", 0)) * int(self.c.get("cem_rounds", 0)) if self.c.get("cem_budget", False) else 0)
