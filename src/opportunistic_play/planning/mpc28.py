"""Phase 2.8 goal-agnostic contact-sequence MPC. Same closed-loop intention execution as the skill-level MPC, new proposals and scoring:
  * proposals: retargeted library records (direct), first links of depth-2 record chains, and torque-aligned geometric samples; no flip rule, no brace prior,
    no first-fixture direction; the only fixture knowledge is the geometry the library's precondition matching reads;
  * scoring: learned model rollout (or the library prediction, or the simulator) + value of the best follow-up record from the predicted end state;
  * height limits relative to the object's resting height. Planner inputs: measured state, goal rotation, scene geometry, tool and object geometry."""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R
from opportunistic_play.common import R_to_wxyz, geodesic_deg, wxyz_to_R
from opportunistic_play.planning.cem_mpc import SimOracleModel, goal_error_deg, stage_cost
from opportunistic_play.planning.skill_mpc import SkillMPC

BASE = dict(candidates=24, horizon=40, execute=2, frac_chain=0.25, frac_direct=0.4, n_geo=96, w_library=0.3, w_chain=0.5, w_U=0.15, w_prox=0.0, abort_deg=90.0, cvar_frac=0.4, risk_mode="cvar", contact_match=False, w_brace=0.0, frac_brace=0.0, done_deg=12.0, beam=32, intent_timeout=90, frac_arc=0.0)


def tilt_yaw(Rc: R, R_goal: R):
    """Split the orientation error at gravity: tilt = angle between the body-frame gravity directions, yaw = what remains after the shortest correction of the tilt (deg).
    Also returns the world rotation vector of that shortest correction. Rc may hold many rotations."""
    g = np.array([0, 0, -1.0]); dc = np.atleast_2d(Rc.inv().apply(g)); dg = R_goal.inv().apply(g); cr = np.cross(dc, dg); n = np.linalg.norm(cr, axis=1); ang = np.arctan2(n, dc @ dg)
    ax = cr / np.maximum(n[:, None], 1e-9); ax[n < 1e-9] = 0.0; Ral = R.from_rotvec(ax * ang[:, None]); Rt = Rc * Ral.inv(); yaw = (R_goal.inv() * Rt).magnitude()
    return np.degrees(ang), np.degrees(np.atleast_1d(yaw)), -np.atleast_2d(Rc.apply(ax * ang[:, None]))


class MPC28(SkillMPC):
    is28 = True

    def _plan(self, m, agg, modes, R_goal, eff_index=0):
        return super()._plan(m, agg, modes, self._subgoal(m, R_goal) if self.c.get("tilt_plan", False) else R_goal, eff_index)

    def _subgoal(self, m, R_goal):
        """LABELLED VARIANT, handwritten, not part of the frozen method. An object that side pushes cannot tip needs a blocker: turn it until the required tilt direction points at a fixture face, push it there, then tip it with a rising push.
        Stateless: recomputed at every decision from the measured pose. Returns the orientation to aim for; self.forced holds the pushes to use when the object is already aligned."""
        from opportunistic_play.play.arc import balance, pivot_for
        self.forced = None; Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); ti, _, rv_t = tilt_yaw(Rc, R_goal); sg = self.step_geom
        if ti[0] < 30.0 or sg is None:
            return R_goal
        ax = rv_t[0] / max(np.linalg.norm(rv_t[0]), 1e-9); d = np.cross(ax, [0, 0, 1.0]); d = d / max(np.linalg.norm(d), 1e-9); q = pivot_for(self.obj, Rc, p, ax, step=None); wg = balance(self.obj, Rc, p, q, ax)[0]; V = self.obj.world_vertices(Rc, p); H = float(np.ptp(V[:, 2]))
        if 0.6 * H > wg:                                                      # friction lets a high side push tip it in place
            self.sub = R_goal; return R_goal
        c = np.asarray(sg["center"], float); h = np.asarray(sg["half"], float); P = p + Rc.apply(np.asarray(self.obj.hull.center_mass, float)); best = None
        for n_f, axis in ((np.array([0, -1.0, 0]), 0), (np.array([0, 1.0, 0]), 0), (np.array([-1.0, 0, 0]), 1), (np.array([1.0, 0, 0]), 1)):     # fixture side faces reachable by a straight push of the object
            if abs(P[axis] - c[axis]) > h[axis] + 0.01 or (P - c) @ n_f < 0:
                continue
            df = -n_f; psi = float(np.arctan2(d[0] * df[1] - d[1] * df[0], d @ df)); gap = float(((c + n_f * h) - P) @ df)
            if best is None or abs(psi) + gap < best[0]:
                best = (abs(psi) + gap, psi, df)
        if best is None:
            self.sub = R_goal; return R_goal
        _, psi, df = best
        if abs(psi) > np.radians(15.0):
            self.sub = R.from_euler("z", psi) * Rc; return self.sub
        self.forced = df; self.sub = R_goal; return R_goal

    def _forced_thetas(self, m, Rc, df, rng):
        """Aligned with the fixture: a straight push up to it, or a rising push into it."""
        from opportunistic_play.play.arc import rising_push
        p = np.asarray(m["p"], float); V = self.obj.world_vertices(Rc, p); sg = self.step_geom; f_c = np.asarray(sg["center"], float); f_h = np.asarray(sg["half"], float); face = float(((f_c - np.abs(df) * f_h * np.sign(df)) @ df)); gap = face - float((V @ df).max())
        if gap < 0.008:
            T = rising_push(self.obj, Rc, p, df, rng, n=12, zmin=0.6)
            for t in T:
                t["L"] = float(rng.uniform(0.12, 0.16)); t["ms"] = 0.3
            return T
        T = rising_push(self.obj, Rc, p, df, rng, n=12, zmin=0.3)
        for t in T:
            t["v"] = Rc.inv().apply(df); t["L"] = float(gap + 0.006); t["ms"] = 0.4
        return T

    def _err(self, Rc, R_goal):
        """Planner error: the rotation about gravity weighs less than the tilt. Goal-agnostic: the same formula for every goal and object; w_yaw = 1 is close to the plain geodesic."""
        wy = float(self.c.get("w_yaw", 1.0))
        if wy >= 1.0:
            return float(geodesic_deg(Rc, R_goal))
        ti, ya, _ = tilt_yaw(Rc, R_goal); return float(np.hypot(ti[0], wy * ya[0]))

    def __init__(self, wm, geometry, generator, archive, obj, step_geom, lib=None, cfg=None, pom=None, **kw):
        super().__init__(wm, geometry, generator, archive, obj, step_geom, cfg=dict(BASE, **(cfg or {})), **kw); self.c["xy_lim"] = 0.3
        self.lib = lib; self.pom = pom; self.z_rest = None; self.stats = dict(direct=0, chain=0, geo=0, picked_direct=0, picked_chain=0, picked_geo=0, miss=[])

    def reset(self):
        super().reset(); self.z_rest = None; self.tabu = []; self.mem = []
        if self.lib is not None:
            self.lib.excl[:] = False

    def _servo(self, it, m):
        """Closed loop on a rotation-following contact: from the measured object pose, the remaining waypoints are the rigid arc of the same material point about the same body-fixed pivot,
        for the part of the rotation not yet done. A slide of the object moves the arc with it. With contact gone for several ticks the intention ends and the planner decides again."""
        from opportunistic_play.play.arc import arc_points
        th = it["meta"]["theta"]; nn = int(it["meta"].get("n_nav", 0)); first = nn + 2; wps = it["wps"]
        if it["k"] < first:
            return
        touch = any(c["pair"] == "robot" for c in m["contacts"]); sv = it.get("sv"); Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); s_w = Rc.apply(np.asarray(th["s"], float)) + p
        if sv is None:
            if not touch:
                return
            sv = it["sv"] = dict(off=np.asarray(m["tcp_p"], float) - s_w, R0=Rc, gone=0, ms=wps[-1][2] if len(wps[-1]) > 2 else 0.5, Rt=wps[-1][1])
        sv["gone"] = 0 if touch else sv["gone"] + 1; a = th["arc"]; u_w = Rc.apply(np.asarray(a["u"], float)); q_w = Rc.apply(np.asarray(a["q"], float)) + p; done = float((Rc * sv["R0"].inv()).as_rotvec() @ u_w); rem = float(a["Phi"]) - done
        if sv["gone"] > 8 or rem < np.radians(4.0):
            it["wps"] = wps[:first] + [(np.asarray(m["tcp_p"], float).copy(), sv["Rt"], sv["ms"])]; it["k"] = first; it["meta"]["theta"] = dict(th, arc=None); return
        zf = self.gen._z_floor(sv["Rt"]); pts = []
        for pt in arc_points(s_w, q_w, u_w, rem, n=4):
            t = np.asarray(pt, float) + sv["off"]; t[2] = max(t[2], zf); pts.append((t, sv["Rt"], sv["ms"]))
        it["wps"] = wps[:first] + pts; it["k"] = first

    def _follow_through(self, it, m, Rc, th_now, in_c):
        """Keep going while it works: when a contact leg ends with the tool still touching and the goal error still falling, extend the same motion from the measured pose instead of leaving and coming back. A partial tilt falls back when released, and re-approaching costs a third of a primitive."""
        n = int(self.c.get("extend", 0)); tr = it.get("th_tr", [])
        if n <= 0 or it.get("n_ext", 0) >= n or not in_c or len(tr) < 4 or tr[-4] - th_now < float(self.c.get("extend_deg", 2.0)) or it["meta"].get("theta") is None:
            return False
        from opportunistic_play.play.arc import arc_points
        from opportunistic_play.envs.robot_controller import in_workspace
        th = it["meta"]["theta"]; p = np.asarray(m["p"], float); tcp = np.asarray(m["tcp_p"], float); Rl = it["wps"][-1][1]; ms = float(th["ms"]); floor = float(self.gen._z_floor(Rl))
        if th.get("arc"):
            pts = arc_points(tcp, Rc.apply(np.asarray(th["arc"]["q"], float)) + p, Rc.apply(np.asarray(th["arc"]["u"], float)), 0.5 * float(th["arc"]["Phi"]), n=3)
        else:
            pts = [tcp + 0.5 * float(th["L"]) * Rc.apply(np.asarray(th["v"], float))]
        new = []
        for q in pts:
            q = np.array(q, float); q[2] = max(q[2], floor)
            if not in_workspace(q):
                return False
            new.append((q, Rl, min(1.0, ms)))
        it["wps"] = list(it["wps"]) + new; it["k"] = len(it["wps"]) - len(new); it["n_ext"] = it.get("n_ext", 0) + 1; self.stats["ext"] = self.stats.get("ext", 0) + 1; return True

    def _note_end(self, it, m, th_now):
        """A primitive that left the orientation unchanged is remembered: the same contact and push direction are penalised in this episode (no name, no task knowledge)."""
        th = it["meta"].get("theta")
        if th is not None and abs(th_now - it.get("th_start", th_now)) < 4.0:
            self.tabu.append((np.asarray(th["s"], float), np.asarray(th["v"], float)))
        if th is not None and it["meta"].get("source") == "mem" and it.get("th_start", th_now) - th_now < 3.0:     # a remembered contact that stopped working is forgotten
            self.mem = [e for e in self.mem if not np.allclose(e["th"]["s"], th["s"])]
        if th is not None and it.get("R_start") is not None and it.get("th_start", th_now) - th_now >= float(self.c.get("mem_min", 8.0)):      # episodic memory: what worked on this object, in its body frame
            self.mem.append(dict(th=th, rv_b=(it["R_start"].inv() * wxyz_to_R(m["q"])).as_rotvec(), gain=float(it["th_start"] - th_now)))

    def _tabu_cost(self, cands):
        J = np.zeros(len(cands))
        if not self.tabu:
            return J
        S = np.stack([t[0] for t in self.tabu]); V = np.stack([t[1] for t in self.tabu])
        for i, c in enumerate(cands):
            th = c["meta"].get("theta")
            if th is None:
                continue
            near = (np.linalg.norm(S - np.asarray(th["s"], float), axis=1) < 0.025) & ((V @ np.asarray(th["v"], float)) > 0.6)
            J[i] = float(self.c.get("w_tabu", 0.7)) * min(int(near.sum()), 3)
        return J

    def _arc_thetas(self, m, Rc, rv_w, n, rng):
        """Rotation-following contacts toward the required rotation: pivot from hull feasibility, several step sizes, several contacts. Goal enters only as the rotation."""
        from opportunistic_play.play.arc import arc_theta, balance, contacts, pivot_for
        p = np.asarray(m["p"], float); ang = float(np.linalg.norm(rv_w)); u = rv_w / max(ang, 1e-9); out = []; q = pivot_for(self.obj, Rc, p, u, step=self.step_geom); bal = balance(self.obj, Rc, p, q, u)[2] if abs(u[2]) < 0.7 else 0.0
        for frac in rng.permutation([0.35, 0.6, 1.0]):
            Phi = float(np.clip(max(frac * ang, bal + np.radians(8)), np.radians(15), np.radians(110))); idx, Vh = contacts(self.obj, Rc, p, q, u, rng, n=max(1, n // 3))
            out += [arc_theta(self.obj, Rc, p, q, u, Phi, i, Vh, rng, ms=float(rng.choice(self.c.get("ms_choices", [0.4, 0.6, 0.9])))) for i in idx]
        return out

    # ------------------------------------------------------------------ proposals
    def _geo_thetas(self, m, Rc, rv_w, n, rng):
        """Fresh geometric samples ranked by how well the push torque about the centre of mass aligns with the required rotation."""
        com_b = np.asarray(self.obj.hull.center_mass, float); ax = rv_w / max(np.linalg.norm(rv_w), 1e-9); out = []; pool = [self.gen.sample_theta(m, rng) for _ in range(n)]
        s = np.stack([p["s"] for p in pool]) - com_b; v = np.stack([p["v"] for p in pool]); a = np.stack([p["a"] for p in pool]); r_w = Rc.apply(s); f_w = Rc.apply(0.5 * v + 0.5 * a); tq = np.cross(r_w, f_w) @ ax
        sc = tq / max(float(self.obj.size), 1e-3) + rng.normal(0, 0.05, n)
        return [pool[i] for i in np.argsort(-sc)]

    def _arc_pool(self, m, Rc, R_goal, rv_w, lim, rng):
        """Rotation-following candidates for the full rotation and, when the gravity direction is off, for its shortest correction alone."""
        pool = self._arc_thetas(m, Rc, rv_w, 3 * lim, rng); ti, _, rv_t = tilt_yaw(Rc, R_goal)
        if ti[0] > 15.0:
            A = self._arc_thetas(m, Rc, rv_t[0], 3 * lim, rng); pool = [x for pair in zip(A, pool) for x in pair] + A[len(pool):] + pool[len(A):]
            if self.c.get("rising", False):                                    # the same tilt as a rising straight push; a fixture in that direction acts as the pivot on its own
                from opportunistic_play.play.arc import rising_push
                ax = rv_t[0] / max(np.linalg.norm(rv_t[0]), 1e-9); d = np.cross(ax, [0, 0, 1.0]); d = d / max(np.linalg.norm(d), 1e-9); B = rising_push(self.obj, Rc, np.asarray(m["p"], float), d, rng, n=max(2, int(lim * float(self.c.get("rise_frac", 0.5))))); pool = [x for pair in zip(B, pool) for x in pair] + pool[len(B):]
        return pool

    def _propose28(self, m, agg, R_goal, Rc, n_cand):
        p = np.asarray(m["p"], float); K = int(n_cand); out = []; rng = self.rng; rv_w = (R_goal * Rc.inv()).as_rotvec(); miss_lim = float(self.c.get("miss_lim", 0.03))
        if self.z_rest is None:
            self.z_rest = float(p[2])
        def add(th, src, pred=None, meta=None):
            c = self.gen.instantiate(m, th, source=src, pred=pred, meta_extra=meta)
            if c is not None:
                out.append(c); self.stats[src] = self.stats.get(src, 0) + 1
            return c is not None
        if getattr(self, "forced", None) is not None:
            for th in self._forced_thetas(m, Rc, self.forced, rng):
                add(th, "plan")
            if out:
                return out
        self._chain = None
        if self.lib is not None and len(self.lib):
            ch = self.lib.chain(self.obj, Rc, p, R_goal, self.step_geom, beam=int(self.c["beam"])); self._chain = ch
            used = set(); nd = int(round(K * self.c["frac_direct"])); nc = int(round(K * self.c["frac_chain"])); n = 0; order = np.argsort(ch["score1"], axis=None)[:600]
            for f in order:                                                               # direct: best remaining error after the record, retargeted to this object
                i, j = np.unravel_index(f, ch["score1"].shape)
                if n >= nd or ch["score1"][i, j] >= ch["th_now"] - 2.0:
                    break
                if (int(i), int(j) // 2) in used:
                    continue
                th, miss = self.lib.retarget(int(i), int(j), self.obj, Rc, p)
                if th is None or miss > miss_lim:
                    continue
                if add(th, "direct", self.lib.predicted(int(i), int(j), Rc, miss), dict(rec_id=int(i), v=float(ch["score1"][i, j]))):
                    used.add((int(i), int(j) // 2)); n += 1
            n = 0
            for b in ch["beam"]:                                                          # chains: first links whose pair value beats their own direct value
                if n >= nc:
                    break
                if b["v2"] >= b["direct"] - 1.0 or (b["n"], b["j"] // 2) in used:
                    continue
                th, miss = self.lib.retarget(b["n"], b["j"], self.obj, Rc, p)
                if th is None or miss > miss_lim:
                    continue
                if add(th, "chain", self.lib.predicted(b["n"], b["j"], Rc, miss), dict(rec_id=b["n"], v=b["v2"], second=b["second"])):
                    used.add((b["n"], b["j"] // 2)); n += 1
        if self.c.get("mem", False):                                           # repeat what worked in this episode: the same body-frame contact, shortened when the full effect would overshoot
            th_now = float(geodesic_deg(Rc, R_goal))
            for e in sorted(self.mem, key=lambda x: -x["gain"])[:int(self.c.get("mem_k", 3))]:
                best = None
                for s_ in (1.0, 0.7, 0.45):
                    er = float(geodesic_deg(Rc * R.from_rotvec(e["rv_b"] * s_), R_goal))
                    if best is None or er < best[0]:
                        best = (er, s_)
                th = dict(e["th"], L=float(e["th"]["L"]) * best[1])
                if th.get("arc"):
                    th["arc"] = dict(th["arc"], Phi=float(th["arc"]["Phi"]) * best[1])
                if best[0] < th_now - 3.0:
                    add(th, "mem", None, dict(mem_err=best[0], v=best[0]))
        if getattr(self, "p_goal", None) is not None:                          # a position target: straight pushes along the required displacement, from the same contact sampler
            from opportunistic_play.play.arc import rising_push
            com = p + Rc.apply(np.asarray(self.obj.hull.center_mass, float)); d = (np.asarray(self.p_goal, float) - com[:len(self.p_goal)])[:2]; n_ = float(np.linalg.norm(d))
            if n_ > 0.02:
                for t in rising_push(self.obj, Rc, p, np.array([d[0] / n_, d[1] / n_, 0.0]), rng, n=max(2, K // 3), zmin=0.2):
                    add(dict(t, L=float(min(0.16, n_ + 0.02))), "push")
        if float(self.c.get("frac_wedge", 0.0)) > 0 and self.gen.step is not None:    # Phase 2.15: environment-constraint tipping candidates for support-face goals (opt-in)
            from opportunistic_play.play.wedge215 import goal_needs_face_change, wedge_pool
            if goal_needs_face_change(self.obj, Rc, R_goal):
                for th in wedge_pool(self.gen, m, rng, int(round(K * float(self.c["frac_wedge"]))), R_goal):
                    add(th, "wedge_" + th.get("wedge", "push"), None)
        if float(self.c.get("frac_arc", 0.0)) > 0:
            n = 0; lim = int(round(K * float(self.c["frac_arc"])))
            for th in self._arc_pool(m, Rc, R_goal, rv_w, lim, rng):
                if n >= lim:
                    break
                n += int(add(th, "arc" if th.get("arc") else "rise", None))
        tries = 0
        for th in self._geo_thetas(m, Rc, rv_w, int(self.c["n_geo"]), rng):               # fill with torque-aligned geometric samples
            if len(out) >= K or tries > 3 * K:
                break
            tries += 1; add(th, "geo", None)
        return out

    # ------------------------------------------------------------------ scoring
    def _score28(self, cands, m, agg, modes, R_goal, eff_index):
        from opportunistic_play.envs.robot_controller import waypoint_actions
        K = len(cands); Rc = wxyz_to_R(m["q"]); Rg = R_goal.as_matrix(); th_now = geodesic_deg(Rc, R_goal); p = np.asarray(m["p"], float); c_ = dict(self.c, z_hi=float(self.z_rest or p[2]) + 0.06, xy_lim=0.3)
        A = np.stack([c["actions"] for c in cands]).astype(np.float32); info = dict(th_pred=[None] * K, dis=np.zeros(K))
        if self.mask_jaw:
            A[..., 6] = 0.0
        # library prior from the candidates' expected effects
        Jl = np.zeros(K)
        for i, c in enumerate(cands):
            e = c["expected"]
            if e.get("kind") == "effect":
                rv = np.asarray(e["rotvec_b"], float); ang = float(np.linalg.norm(rv)); Re = R.from_rotvec(Rc.apply(rv)) * Rc if ang > 1e-6 else Rc
                Jl[i] = (e["p_move"] * geodesic_deg(Re, R_goal) + (1 - e["p_move"]) * th_now) / 30.0 + max(0.0, e.get("force", 0.0) - 60.0) / 60.0
            else:
                Jl[i] = th_now / 30.0 + 0.25
        Jv = np.array([float(c["meta"].get("v", th_now)) / 30.0 for c in cands])
        if self.mode == "template":
            return Jl * 0.6 + 0.4 * Jv + 0.02 * self.rng.random(K) + self._tabu_cost(cands), A, info
        if self.mode == "random":
            return self.rng.random(K), A, info
        if self.mode == "oracle":
            J, th_list = self._oracle_closed_loop(cands, R_goal); info["th_pred"] = th_list
            return J + float(self.c.get("oracle_noise", 0.0)) * self.rng.random(K), A, info
        if self.mode == "wm":                                                  # world model only: every future-state term comes from its rollouts; memory, tabu and time are measured, not predicted
            J = self._wm_cost(cands, m, A, Rg, th_now, c_)
            if self.c.get("shadow"):                                           # practice: the learned choice is executed, every proposal is labelled in the simulator from the saved state
                self._oracle_closed_loop(cands, R_goal)
            for i, c in enumerate(cands):
                if "mem_err" in c["meta"]:
                    J[i] = min(J[i], (float(c["meta"]["mem_err"]) + float(self.c.get("mem_margin", 8.0))) / 30.0)
            sd = max(float(J.std()), 1e-6); J = J + self._tabu_cost(cands) + sd * self._time_cost(cands, m) + 0.01 * self.rng.random(K)
            return J, A, info
        if self.mode == "comb":                                                # learned combiner over world-model rollouts and outcome-model predictions; memory, tabu and time as measured terms
            J = self._score_comb(cands, m, R_goal, th_now, A, Rg, c_)
            if self.c.get("shadow"):
                self._oracle_closed_loop(cands, R_goal)
            sd = max(float(J.std()), 1e-6); return J + self._tabu_cost(cands) * sd + sd * self._time_cost(cands, m) + 0.01 * sd * self.rng.random(K), A, info
        if self.mode == "pom":
            out = self._score_pom(cands, m, R_goal, th_now, Jl, Jv, A, info)
            if self.c.get("shadow"):                                           # diagnostic: every candidate also runs in the simulator, the learned choice is still the one executed
                J_o, tr = self._oracle_closed_loop(cands, R_goal); e2 = None
                if self.c.get("shadow") == 2:                                  # same candidates with a 1.5 mm offset of the tool path: how far a tiny execution difference changes the outcome
                    def jit(c):
                        d = self.rng.normal(0, 0.0015, 3); return dict(c, wps=[(w[0] + d, *w[1:]) for w in c["wps"]])
                    _, tr2 = self._oracle_closed_loop([jit(c) if c["wps"] is not None else c for c in cands], R_goal); e2 = [round(float(t[-1]), 1) for t in tr2]
                self.stats.setdefault("shadow", []).append(dict(th=th_now, src=[c["meta"].get("source") for c in cands], J=np.round(out[0], 3).tolist(), J_o=np.round(J_o, 3).tolist(), end=[round(float(t[-1]), 1) for t in tr], best=[round(float(t.min()), 1) for t in tr], pm=np.round(out[2]["pm"], 2).tolist(), end2=e2))
            if float(self.c.get("w_wm", 0.0)) > 0 and self.wm is not None:     # two learned views of the same proposals: whole-primitive outcome and tick-level rollout, normalised and averaged
                Jw = self._wm_cost(cands, m, A, Rg, th_now, c_); z = lambda x: (x - x.mean()) / max(float(x.std()), 1e-6); w = float(self.c["w_wm"]); return (1 - w) * z(out[0]) + w * z(Jw) + self._time_cost(cands, m), out[1], out[2]
            return out
        if self.mode == "sim":
            ro = self.wm.rollout(None, A); ro["cube_p"] = ro["cube_p"]
        else:
            core = np.zeros_like(A); tp0 = np.zeros((K, 3), np.float32); tR0 = np.zeros((K, 3, 3), np.float32)
            for i, c in enumerate(cands):
                nn = int(c["meta"].get("n_nav", 0)) if c["wps"] is not None else 0
                if nn > 0:
                    p0, R0 = c["wps"][nn][0], c["wps"][nn][1]
                    core[i] = waypoint_actions(p0, R0, c["wps"][nn:], A.shape[1], c["jaw"], gain=1.0); tp0[i] = p0; tR0[i] = R0.as_matrix()
                else:
                    core[i] = A[i]; tp0[i] = m["tcp_p"]; tR0[i] = wxyz_to_R(m["tcp_q"]).as_matrix()
            if self.mask_jaw:
                core[..., 6] = 0.0
            if getattr(self.wm, "is_wm28", False):
                ro = self.wm.rollout_core(self.wm.state_from_measure(m, self.step_geom), core, tp0, tR0)
            else:
                from opportunistic_play.models.features import state_from_measure
                ro = self._rollout_core(state_from_measure(m, agg, modes, self.g, self.step_geom, eff_index), core, tp0, tR0)
        th = goal_error_deg(ro["cube_R"], Rg)
        if self.mode == "model" and self.c["risk_mode"] == "cvar" and "cube_R_members" in ro:
            thm = goal_error_deg(ro["cube_R_members"], Rg); Jm = stage_cost(thm, ro["cube_p_members"], c_); n_w = max(1, int(round(self.c["cvar_frac"] * Jm.shape[0]))); J = np.sort(Jm, 0)[-n_w:].mean(0)
        else:
            J = stage_cost(th, ro["cube_p"], c_)
        J = J + self.c["w_U"] * ro["disagreement"].mean(1) / 0.1 + self.c["w_noprog"] * (th.min(1) > th_now - self.c["noprog_deg"]) * (Jv > th_now / 30.0 - 0.05)
        J = J + self.c["w_library"] * Jl + self.c["w_chain"] * np.minimum(Jv, th.min(1) / 30.0 + 0.2) + self._tabu_cost(cands)
        info["th_pred"] = [th[i] for i in range(K)]; info["dis"] = ro["disagreement"].mean(1)
        return J, A, info


    def _kin_ok(self, c, ctrl, q0, lim, p0, R0):
        """Walk the tool path with the arm's own inverse kinematics in controller-sized steps, seeded from the current joints. False when a step has no solution, needs a joint jump or ends at a joint limit: the arm would stop there, whatever the object does."""
        import torch
        from mani_skill.utils.structs.pose import Pose
        k = ctrl.kinematics; root = ctrl.root_link.pose.inv(); q = q0.clone(); p, Rr = p0, R0
        for x in c["wps"]:
            pw = np.asarray(x[0], float); rv = (x[1] * Rr.inv()).as_rotvec(); n = int(np.ceil(max(np.linalg.norm(pw - p) / 0.03, np.linalg.norm(rv) / 0.15, 1.0)))
            for i in range(1, n + 1):
                pi = p + (pw - p) * i / n; Ri = R.from_rotvec(rv * i / n) * Rr; sol = k.compute_ik(root * Pose.create_from_pq(torch.as_tensor(pi, dtype=torch.float32)[None], torch.as_tensor(R_to_wxyz(Ri), dtype=torch.float32)[None]), q)
                if sol is None:
                    return False
                a = sol[0, :7].cpu().numpy()
                if np.minimum(a - lim[:, 0], lim[:, 1] - a).min() < 0.03 or np.abs(a - q[0, :7].cpu().numpy()).max() > 0.6:
                    return False
                q[0, :7] = sol[0, :7]
            p, Rr = pw, x[1]
        return True

    def _tilt_focus(self, cands, m, Rc, R_goal):
        """When the gravity direction must change, try first the pushes that physics favours: high on the object, along the tilt direction, from the side. Measured on labelled proposals: 12.6 % gain over 35 deg against 7.7 % overall. Order only; nothing is dropped."""
        ti, _, rv = tilt_yaw(Rc, R_goal)
        if float(ti[0]) <= 15.0:
            return cands
        ax = rv[0] / max(float(np.linalg.norm(rv[0])), 1e-9); d = np.cross(ax, [0, 0, 1.0]); d = d / max(float(np.linalg.norm(d)), 1e-9); p = np.asarray(m["p"], float); V = self.obj.world_vertices(Rc, p); z0 = float(V[:, 2].min()); H = max(float(np.ptp(V[:, 2])), 1e-3)
        def g(c):
            th = c["meta"].get("theta")
            if th is None:
                return 0
            s_w = Rc.apply(np.asarray(th["s"], float)) + p; v = Rc.apply(np.asarray(th["v"], float)); a = Rc.apply(np.asarray(th["a"], float)); return int(v @ d > 0.5) + int(a[2] > -0.5) + int((s_w[2] - z0) / H > 0.5)
        return sorted(cands, key=lambda c: -g(c))

    def _filters(self, cands, m, R_goal, K):
        Rc = wxyz_to_R(m["q"])
        if self.c.get("keep_support", False):
            cands = self._keep_support(cands, m, Rc, R_goal)
        if self.c.get("tilt_focus", False):
            cands = self._tilt_focus(cands, m, Rc, R_goal)
        return self._kin_filter(cands, m, K)

    def _kin_filter(self, cands, m, K):
        """Proposals the arm can carry out, in proposal order, at most K; the outcome models know nothing about the arm. Falls back to all proposals when none passes."""
        if not cands:
            return cands
        u = self.env.unwrapped; ctrl = u.agent.controller.controllers["arm"]; rob = u.agent.robot; q0 = rob.get_qpos().clone(); lim = rob.get_qlimits()[0, :7].cpu().numpy(); p0 = np.asarray(m["tcp_p"], float); R0 = wxyz_to_R(m["tcp_q"]); out = []
        for c in cands:
            if len(out) >= K:
                break
            if c["wps"] is None or self._kin_ok(c, ctrl, q0, lim, p0, R0):
                out.append(c)
        self.stats["kin_seen"] = self.stats.get("kin_seen", 0) + len(cands); self.stats["kin_kept"] = self.stats.get("kin_kept", 0) + len(out)
        return out or cands[:K]

    def _score_comb(self, cands, m, R_goal, th_now, A, Rg, c_):
        """Predicted end error of every proposal: features as in scripts/v2/wm_shadow.py --features, then the combiner network."""
        import torch
        self._wm_cost(cands, m, A, Rg, th_now, c_); ro, thm, Jm = self._ro; Rc = wxyz_to_R(m["q"]); com = np.asarray(m["p"], float) + Rc.apply(np.asarray(self.obj.hull.center_mass, float)); K = len(cands); sg = self._near_box(com); th = [c["meta"]["theta"] for c in cands]; pres = []
        for c in cands:
            nn = int(c["meta"].get("n_nav", 0)); w = c["wps"][min(nn, len(c["wps"]) - 1)]; pres.append((w[0], w[1]))
        rv, dp, pm, pe, force, pf = self.pom.predict(self.obj, self.g.eid, Rc, com, th, pres, (sg["center"] if sg is not None else None), (sg["half"] if sg is not None else None))
        ep = np.stack([np.degrees((R_goal * (R.from_rotvec(rv[i]) * Rc).inv()).magnitude()) for i in range(rv.shape[0])]); pm2 = pm.mean(0); ep2 = pm2 * ep.mean(0) + (1 - pm2) * th_now; n_w = max(1, int(round(self.c["cvar_frac"] * Jm.shape[0]))); J0 = np.sort(Jm, 0)[-n_w:].mean(0); tm = thm.mean(0); ti0, ya0, _ = tilt_yaw(Rc, R_goal); ti1, ya1, _ = tilt_yaw(R.from_matrix(ro["cube_R"][:, -1]), R_goal)
        X = np.stack([np.full(K, th_now), tm.min(-1), tm[..., -1], tm[..., -5:].mean(-1), J0, Jm.std(0), ro["disagreement"].mean(1), ro["contact_prob"].mean(1), ep2, pm2, ep.std(0), pe, np.log1p(force), np.full(K, ti0[0]), np.full(K, ya0[0]), ti1, ya1, np.array([float(t["ms"]) for t in th]), np.array([float(t["L"]) for t in th]), np.array([float(bool(t.get("arc"))) for t in th]), np.array([float(c["meta"].get("source") == "rise") for c in cands]), np.array([float(c["meta"].get("source") == "mem") for c in cands])], 1)
        if getattr(self, "comb", None) is None:
            from opportunistic_play.models.combiner import load
            self.comb = load(self.c["combiner"])
        with torch.no_grad():
            J = self.comb(torch.as_tensor(X, dtype=torch.float32)).numpy() + th_now
        for i, c in enumerate(cands):
            if "mem_err" in c["meta"]:
                J[i] = min(J[i], float(c["meta"]["mem_err"]) + float(self.c.get("mem_margin", 8.0)))
        return J

    def _keep_support(self, cands, m, Rc, R_goal):
        """A goal that keeps the present support must not tip the object on the way. A push at height h tips the object before it slides when mu h exceeds the distance from the centre of mass to the support edge in the push direction, the same test that picks tilting contacts, read the other way. Such proposals are dropped when no tilt is needed; at least 8 remain."""
        if float(tilt_yaw(Rc, R_goal)[0][0]) > 15.0 or len(cands) <= 8:
            return cands
        p = np.asarray(m["p"], float); V = self.obj.world_vertices(Rc, p); z0 = float(V[:, 2].min()); S = V[V[:, 2] < z0 + 0.004]; com = p + Rc.apply(np.asarray(self.obj.hull.center_mass, float)); mu = float(self.c.get("mu_support", 0.6)); margin = float(self.c.get("support_margin", 0.8)); keep = []; risk = []
        for c in cands:
            th = c["meta"].get("theta")
            if th is None:
                keep.append(c); continue
            s_w = Rc.apply(np.asarray(th["s"], float)) + p; v = Rc.apply(np.asarray(th["v"], float)); h = float(np.linalg.norm(v[:2]))
            if h < 1e-3:
                keep.append(c); continue
            d = v[:2] / h; w = float(((S[:, :2] - com[:2]) @ d).max()) if len(S) else 0.0
            (risk if mu * (s_w[2] - z0) > margin * max(w, 1e-3) else keep).append(c)
        self.stats["tip_drop"] = self.stats.get("tip_drop", 0) + len(risk)
        return keep if len(keep) >= 8 else keep + risk[:8 - len(keep)]

    def _near_box(self, com):
        """The outcome model reads one fixture box: the nearest of a fixture set."""
        sg = self.step_geom
        if not isinstance(sg, (list, tuple)):
            return sg
        return min(sg, key=lambda b: float(np.linalg.norm(np.asarray(b["center"], float) - com))) if sg else None

    def _stuck(self, ticks=60, deg=5.0):
        """True when the goal error has not improved by `deg` over the last `ticks` control ticks."""
        L = self.th_log
        if len(L) < 2 or L[-1][0] - L[0][0] < ticks:
            return False
        old_ = min(th for t, th in L if t <= L[-1][0] - ticks) if any(t <= L[-1][0] - ticks for t, th in L) else None
        return old_ is not None and old_ - L[-1][1] < deg

    def _time_cost(self, cands, m):
        """Expected time to the goal is the ticks of this primitive plus what remains: of two moves with the same predicted outcome the quicker one leaves more of the budget. Ticks per leg = the larger of travel and turning at the arm's measured rates. Off when w_time = 0."""
        w = float(self.c.get("w_time", 0.0))
        if w <= 0:
            return 0.0
        T = np.zeros(len(cands)); p0 = np.asarray(m["tcp_p"], float); R0 = wxyz_to_R(m["tcp_q"])
        for i, c in enumerate(cands):
            p, Rr = p0, R0
            for x in (c["wps"] or []):
                T[i] += max(np.linalg.norm(np.asarray(x[0], float) - p) / 0.019, (x[1] * Rr.inv()).magnitude() / 0.095); p, Rr = np.asarray(x[0], float), x[1]
        return w * (T - T.mean()) / max(float(T.std()), 1e-6)

    def _wm_cost(self, cands, m, A, Rg, th_now, c_):
        """Tick-level model cost of the proposals, from each proposal's pre-contact pose. With wm_settle > 0 the rollout continues after the primitive: the tool backs off and the object is left alone, so a tilt that would fall back when released is not counted as progress. With terminal, the cost is the error at the end of that rollout."""
        from opportunistic_play.envs.robot_controller import waypoint_actions
        K = len(cands); s_ = int(self.c.get("wm_settle", 0)); H = A.shape[1] + s_; core = np.zeros((K, H, A.shape[2]), np.float32); tp0 = np.zeros((K, 3), np.float32); tR0 = np.zeros((K, 3, 3), np.float32); Rc_ = wxyz_to_R(m["q"])
        for i, c in enumerate(cands):
            nn = int(c["meta"].get("n_nav", 0)) if c["wps"] is not None else 0
            if nn > 0 or s_:
                p0, R0 = (c["wps"][nn][0], c["wps"][nn][1]) if nn > 0 else (np.asarray(m["tcp_p"], float), wxyz_to_R(m["tcp_q"])); W = list(c["wps"][nn:])
                if s_ and W:
                    rp = np.array(W[-1][0], float) - 0.05 * Rc_.apply(np.asarray(c["meta"]["theta"]["a"], float)); rp[2] += 0.03; W.append((rp, W[-1][1]))
                core[i] = waypoint_actions(p0, R0, W, H, c["jaw"], gain=1.0); tp0[i] = p0; tR0[i] = R0.as_matrix()
            else:
                core[i, :A.shape[1]] = A[i]; tp0[i] = m["tcp_p"]; tR0[i] = wxyz_to_R(m["tcp_q"]).as_matrix()
        if self.mask_jaw:
            core[..., 6] = 0.0
        ro = self.wm.rollout_core(self.wm.state_from_measure(m, self.step_geom), core, tp0, tR0); thm = goal_error_deg(ro["cube_R_members"], Rg)
        if getattr(self, "p_goal", None) is not None:
            g = np.asarray(self.p_goal, float); thm = thm + 600.0 * np.linalg.norm(ro["cube_p_members"][..., :len(g)] - g, axis=-1)
        pk = getattr(self, "p_keep", None)
        if pk is not None:
            g_k, r_k = np.asarray(pk[0], float), float(pk[1]); thm = thm + float(getattr(self, "dpm", 600.0)) * np.clip(np.linalg.norm(ro["cube_p_members"][..., :len(g_k)] - g_k, axis=-1) - r_k, 0.0, None)
        Jm = stage_cost(thm, ro["cube_p_members"], c_); self._ro = (ro, thm, Jm)
        if self.c.get("terminal", False):
            Jm = thm[..., -5:].mean(-1) / 30.0 + stage_cost(thm * 0.0, ro["cube_p_members"], c_)
        n_w = max(1, int(round(self.c["cvar_frac"] * Jm.shape[0])))
        w_g = float(self.c.get("w_tilt_guard", 0.0))
        if w_g > 0 and float(tilt_yaw(Rc_, R_goal_ := R.from_matrix(Rg))[0][0]) <= 15.0:      # the goal keeps the support: any ensemble member that predicts a tilt counts against the proposal, because a toppled object rarely recovers
            dn = ro["cube_R_members"][..., 2, :]; d0 = Rc_.as_matrix()[2]; tl = np.degrees(np.arccos(np.clip((dn @ d0), -1.0, 1.0))).max(-1); Jm = Jm + w_g * np.clip(np.sort(tl, 0)[-2:].mean(0) - 10.0, 0.0, None)[None] / 30.0
        if self.c.get("thompson", False) and self._stuck():                    # no progress for a while: the rare move that works is one the models disagree on, so follow one randomly drawn ensemble member instead of the cautious average
            self.stats["ts"] = self.stats.get("ts", 0) + 1; return Jm[int(self.rng.integers(Jm.shape[0]))]
        return np.sort(Jm, 0)[-n_w:].mean(0) + self.c["w_U"] * ro["disagreement"].mean(1) / 0.1

    def _chain_pom(self, cands, m, Rc, com, R_goal, rv, dp, pm, cv, J, th_now):
        """Depth-2 search over the outcome model. Every first move that probably moves the object is rolled to its predicted end pose; rotation-following follow-ups are proposed from there, with the fixture
        as a pivot when the predicted pose touches it, and scored by the same model. A move with no gain of its own gets the value of its best follow-up, at a small cost for the extra step."""
        from opportunistic_play.common import R_to_wxyz
        rvm = rv.mean(0); dpm = dp.mean(0); pmm = pm.mean(0); com_b = np.asarray(self.obj.hull.center_mass, float); order = np.argsort(J)[:int(self.c.get("d2_first", 12))]; order = [int(i) for i in order if pmm[i] > 0.4]; sg = self.step_geom; J2 = J.copy(); rng = self.rng; n2 = int(self.c.get("d2_second", 8)); self.stats["d2"] = self.stats.get("d2", 0) + len(order)
        for i in order:
            R1 = R.from_rotvec(rvm[i]) * Rc; com1 = com + dpm[i]; p1 = com1 - R1.apply(com_b); wl = cands[i]["wps"][-1]; m2 = dict(m, q=np.asarray(R_to_wxyz(R1), float), p=p1, tcp_p=np.asarray(wl[0], float), tcp_q=np.asarray(R_to_wxyz(wl[1]), float)); rv2 = (R_goal * R1.inv()).as_rotvec(); th1 = float(np.degrees(np.linalg.norm(rv2)))
            ths = [t for t in self._arc_pool(m2, R1, R_goal, rv2, n2, rng)][:3 * n2]; C = []
            for t in ths:
                c = self.gen.instantiate(m2, t, source="arc")
                if c is not None:
                    C.append(c)
                if len(C) >= n2:
                    break
            if not C:
                continue
            th2 = [c["meta"]["theta"] for c in C]; pr2 = [(c["wps"][min(int(c["meta"].get("n_nav", 0)), len(c["wps"]) - 1)][0], c["wps"][min(int(c["meta"].get("n_nav", 0)), len(c["wps"]) - 1)][1]) for c in C]
            r2, _, pm2, _, f2, _ = self.pom.predict(self.obj, self.g.eid, R1, com1, th2, pr2, (sg["center"] if sg is not None else None), (sg["half"] if sg is not None else None)); e2 = np.zeros(r2.shape[:2])
            for mi in range(r2.shape[0]):
                e2[mi] = np.degrees((R_goal * (R.from_rotvec(r2[mi]) * R1).inv()).magnitude())
            e2 = (pm2 * e2 + (1 - pm2) * th1).mean(0) + float(self.c.get("w_force", 0.5)) * 30.0 * np.maximum(0.0, f2 - 60.0) / 60.0; v = float(pmm[i]) * float(e2.min()) + (1 - float(pmm[i])) * th_now
            J2[i] = min(J[i], v / 30.0 + float(self.c.get("d2_cost", 0.25)))
            if J2[i] < J[i] - 1e-6:
                self.stats["d2_used"] = self.stats.get("d2_used", 0) + 1
        return J2

    def _score_pom(self, cands, m, R_goal, th_now, Jl, Jv, A, info):
        """Primitive outcome model: end orientation of every candidate per ensemble member, risk-averse goal error, disagreement, library follow-up value."""
        Rc = wxyz_to_R(m["q"]); com = np.asarray(m["p"], float) + Rc.apply(np.asarray(self.obj.hull.center_mass, float)); K = len(cands); sg = self._near_box(com)
        thetas = [c["meta"]["theta"] for c in cands]; pres = []
        for c in cands:
            nn = int(c["meta"].get("n_nav", 0)); wp = c["wps"][min(nn, len(c["wps"]) - 1)]; pres.append((wp[0], wp[1]))
        rv, dp, pm, pe, force, pf = self.pom.predict(self.obj, self.g.eid, Rc, com, thetas, pres, (sg["center"] if sg is not None else None), (sg["half"] if sg is not None else None))
        M = rv.shape[0]; Rg = R_goal; err = np.zeros((M, K)); wy = float(self.c.get("w_yaw", 1.0))
        for mi in range(M):
            Re = R.from_rotvec(rv[mi]) * Rc
            if wy >= 1.0:
                err[mi] = np.degrees(((Rg * Re.inv()).magnitude()))
            else:
                ti, ya, _ = tilt_yaw(Re, Rg); err[mi] = np.hypot(ti, wy * ya)
        err = pm * err + (1 - pm) * th_now                                     # expected error: either the predicted motion happens or the object stays
        for i, c in enumerate(cands):
            if "mem_err" in c["meta"]:
                err[:, i] = np.minimum(err[:, i], float(c["meta"]["mem_err"]) + float(self.c.get("mem_margin", 8.0)))      # an effect measured on this object minutes ago outweighs the prediction
        n_w = max(1, int(round(self.c["cvar_frac"] * M))); cv = np.sort(err, 0)[-n_w:].mean(0); J = cv / 30.0 + self.c["w_U"] * np.degrees(np.linalg.norm(rv - rv.mean(0), axis=2)).mean(0) / 10.0
        J = J + max(0.0, 1.0) * np.maximum(0.0, force - 60.0) / 60.0 * float(self.c.get("w_force", 0.5))
        end = com + dp.mean(0); lost = (np.abs(end[:, 0]) > 0.33) | (np.abs(end[:, 1]) > 0.33); J = J + 3.0 * lost + self.c["w_noprog"] * (cv > th_now - self.c["noprog_deg"]) * (Jv > th_now / 30.0 - 0.05)
        J = J + self.c["w_library"] * Jl + self.c["w_chain"] * np.minimum(Jv, cv / 30.0 + 0.2) + self._tabu_cost(cands) + 0.01 * self.rng.random(K)
        if self.c.get("depth2", False):                                        # general chaining: what could follow each first move, scored by the same model from its predicted end state
            J = self._chain_pom(cands, m, Rc, com, R_goal, rv, dp, pm, cv, J, th_now)
        return J, A, dict(th_pred=[None] * K, dis=np.degrees(np.linalg.norm(rv - rv.mean(0), axis=2)).mean(0), pm=pm.mean(0))


LEGACY_27 = dict(candidates=24, horizon=45, execute=2, risk_mode="cvar", cvar_frac=0.4, w_U=0.15, tcp_mode="projected", abort_deg=90.0, abort_after=8, w_template=1.0, w_library=0.3, frac_retrieval=0.5, frac_random=0.3, progress_abort_ticks=0, progress_abort_deg=3.0, contact_match=True, per_bin=2, w_brace=1.0, frac_brace=0.3)


def make_planner(policy, env, u, g, obj, tool, wm, library, planner, rng, mask, record=False, pom=None):
    from opportunistic_play.contacts.archive import ContactArchive
    from opportunistic_play.play.generic_primitives import GenericContactGenerator
    from opportunistic_play.play.effect_library import EffectLibrary
    if policy == "legacy":                                                 # labelled baseline: the Phase 2.7 hybrid planner with its brace prior and first-fixture branch, unchanged
        library.obj = obj; gen = GenericContactGenerator(g, obj, horizon=15, step=u.step_geometry(), rng=rng, lib=library)
        return SkillMPC(wm, g, gen, ContactArchive(obj), obj, u.step_geometry(), cfg=dict(LEGACY_27, **planner), rng=rng, mask_jaw=mask, mode="model", env=env, record=record)
    sg = (u.fixture_geometry() if planner.get("fixture_set") else u.step_geometry()) if u.fixture_specs else None
    gen = GenericContactGenerator(g, obj, horizon=int(planner.get("horizon", BASE["horizon"])), step=sg, rng=rng, lib=EffectLibrary(obj), cfg=dict(ms_choices=planner.get("ms_choices", [0.4, 0.6, 0.9]), p_fixture=planner.get("p_fixture", 0.5), L_rel=1.3, direct_nav=True, nav_turn=planner.get("nav_turn", True), min_turn=planner.get("min_turn", False), gentle=planner.get("gentle", 1.0), p_wedge=planner.get("p_wedge", 0.0)))
    mode = dict(sim="sim", oracle="oracle", hyb="model", model="model", lib="template", random="random", pom="pom", wm="wm", comb="comb")[policy]
    cfg = dict(planner)
    if policy == "model":
        cfg["w_library"] = 0.0; cfg["w_chain"] = 0.0
    model = SimOracleModel(env, obj) if mode in ("sim", "oracle") else wm
    if planner.get("mpc36"):
        from opportunistic_play.planning.mpc36 import MPC36 as cls
    elif planner.get("mpc33"):
        from opportunistic_play.planning.mpc33 import MPC33 as cls
    elif planner.get("mpc210"):
        from opportunistic_play.planning.mpc210 import MPC210 as cls
    elif planner.get("mpc29"):
        from opportunistic_play.planning.mpc29 import MPC29 as cls
    else:
        cls = MPC28
    return cls(model, g, gen, ContactArchive(obj), obj, sg, lib=library, cfg=cfg, pom=pom, rng=rng, mask_jaw=mask, mode=mode, env=env, record=record)
