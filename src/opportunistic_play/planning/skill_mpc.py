"""Skill-level model-predictive control (Phase 2.1). Candidates are whole contact primitives from the play generator (approach-push,
press-drag over an edge, step-assisted flip, sweep, twist ...), each carrying its waypoints and a declared expected outcome. The chosen
primitive is executed as a persistent intention (waypoints re-targeted from the current pose every tick, like in play) until its
completion rule, a stall, a timeout or a prediction-violation abort; then the planner chooses again. Selection modes:
  model    : ensemble rollout over the primitive's full duration, contact-constrained TCP, pessimistic (worst members) reach-and-hold cost
  template : the primitive's geometric expected outcome only (no learned model) -- control for "does the model add anything?"
  random   : uniform choice among feasible primitives (no model, no template) -- control for the primitive set itself
  oracle   : the real simulator rolls each primitive out (diagnostic upper bound)
The goal enters only through the cost; nothing here reads tool names or object identities."""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import geodesic_deg, wxyz_to_R
from opportunistic_play.envs.robot_controller import robot_force
from opportunistic_play.models.features import state_from_measure
from opportunistic_play.planning.cem_mpc import goal_error_deg, stage_cost

FAMILY_PROBS_MPC = dict(approach=0.40, press_drag=0.34, step_climb=0.05, env_push=0.03, sweep=0.10, twist=0.02, tangential=0.03, radial=0.03)
INTENT_TIMEOUT = dict(approach=36, press_drag=70, env_push=50, step_climb=55, sweep=50, tangential=16, radial=12, twist=12, screw=60)
DEFAULT = dict(candidates=24, horizon=30, execute=2, w_R=1.0, w_p=2.0, w_risk=3.0, w_U=0.15, w_prox=0.5, hold_penalty=0.3, cvar_frac=0.4, risk_mode="cvar",
               abort_deg=25.0, abort_after=8, stall_ticks=6, done_deg=12.0, w_noprog=1.0, noprog_deg=3.0, w_template=0.0, w_library=1.0, frac_retrieval=0.5, frac_random=0.3, frac_opt=0.0, progress_abort_ticks=0, progress_abort_deg=3.0, refine_top=0, refine_n=4, refine_scale=0.15, recovery_ticks=0)
# w_template > 0 ("hybrid" policy): the geometric expected outcome of each primitive is added as a prior to the model cost
# w_noprog: penalty for candidates predicted NOT to reduce the goal error (otherwise a zero-risk do-nothing primitive wins every decision)


class SkillMPC:
    def __init__(self, wm, geometry, generator, archive, obj, step_geom, cfg=None, rng=None, mask_jaw=False, mode="model", env=None, record=False):
        self.wm, self.g, self.gen, self.archive, self.obj, self.step_geom = wm, geometry, generator, archive, obj, step_geom
        self.c = dict(DEFAULT, **(cfg or {})); self.rng = rng or np.random.default_rng(0); self.mask_jaw = mask_jaw; self.mode = mode
        self.env = env; self.record = record; self.trace = []; self.intent = None; self.n_decisions = 0; self.n_aborts = 0; self.t = 0; self.failed = set(); self.th_log = []
        for k in ("speed_scale", "delta_scale", "p_fixture"):                 # generic execution knobs passed to the generator (Phase 2.4 sweeps)
            if k in self.c and hasattr(generator, "cfg"):
                generator.cfg[k] = self.c[k]
        if mode == "model" and wm is not None and hasattr(wm, "tcp_mode"):
            wm.tcp_mode = self.c.get("tcp_mode", "projected")

    def reset(self):
        self.intent = None; self.trace = []; self.n_decisions = 0; self.n_aborts = 0; self.t = 0; self.failed = set(); self.th_log = []

    # ------------------------------------------------------------------ candidate scoring
    def _fix_dist(self, p):
        """Surface distance object -> first fixture box (m), from scene geometry only; None without a fixture."""
        sg = self.step_geom
        if sg is None:
            return None
        c, h = np.asarray(sg["center"], float), np.asarray(sg["half"], float); p = np.asarray(p, float)
        q = np.clip(p, c - h, c + h); return np.maximum(np.linalg.norm(q - p, axis=-1) - 0.5 * self.obj.size, 0.0)

    def _brace_cost(self, cands, Rc, R_goal, p_now, p_end=None):
        """Generic multi-stage prior (Phase 2.4 R8): a rotation about a horizontal axis needs an external brace, so while the object is
        away from every fixture, candidates whose predicted end position stays far from the fixture pay w_brace * clipped distance.
        Reads only fixture geometry and the candidates' predicted translation (model rollout or library dp_b); no object or tool names."""
        w = float(self.c.get("w_brace", 0.0))
        if w <= 0 or self.step_geom is None:
            return 0.0
        rv = (R_goal * Rc.inv()).as_rotvec()
        if np.degrees(np.linalg.norm(rv[:2])) < float(self.c.get("brace_deg", 30.0)):
            return 0.0
        d_now = float(self._fix_dist(p_now))
        if d_now < 0.01:
            return 0.0
        if p_end is None:
            p_end = np.stack([p_now + Rc.apply(np.asarray(c["expected"].get("dp_b", [0, 0, 0]), float)) if c["expected"].get("kind") == "effect" else p_now for c in cands])
        d_end = self._fix_dist(p_end); scale = float(self.c.get("brace_scale", 0.08))
        return w * np.clip(d_end, 0.0, scale) / scale

    def _expected_R(self, c, Rc):
        e = c["expected"]
        if e["kind"] == "effect":                      # generic primitive: kNN-predicted effect from the library (empirical prior)
            rv = np.asarray(e["rotvec_b"], float); ang = float(np.linalg.norm(rv))
            return R.from_rotvec(Rc.apply(rv / ang) * ang) * Rc if ang > 1e-6 else Rc
        if e["kind"] == "none" and c["family"] == "screw":
            return None
        if e["kind"] == "flip" and "edge" in e:
            return self.obj.roll_rotation(Rc, dict(dir=np.asarray(e["edge"]["dir"]), new_down=e["edge"]["new_down"]))
        if e["kind"] == "yaw":
            if "sign" in e:
                return R.from_euler("z", e["sign"] * e.get("deg", 30.0), degrees=True) * Rc
            return None                     # sign unknown from geometry (twist): template mode scores the better of the two 30-deg yaws
        return Rc

    def _score(self, cands, m, agg, modes, R_goal, eff_index):
        if getattr(self, "is28", False):                                          # Phase 2.8 scoring (planning/mpc28.py)
            return self._score28(cands, m, agg, modes, R_goal, eff_index)
        K = len(cands); Rc = wxyz_to_R(m["q"]); Rg = R_goal.as_matrix(); th_now = geodesic_deg(Rc, R_goal)
        A = np.stack([c["actions"] for c in cands]).astype(np.float32)
        if self.mask_jaw:
            A[..., 6] = 0.0
        info = dict(th_pred=[None] * K, dis=np.zeros(K))
        # model rollouts start AFTER free-space navigation (which cannot move the object): TCP at the first post-navigation waypoint
        from opportunistic_play.envs.robot_controller import waypoint_actions
        core = np.zeros_like(A); tp0 = np.zeros((K, 3), np.float32); tR0 = np.zeros((K, 3, 3), np.float32)
        for i, c in enumerate(cands):
            nn = int(c["meta"].get("n_nav", 0)) if c["wps"] is not None else 0
            if nn > 0 and self.mode != "oracle":
                p0, R0 = c["wps"][nn][0], c["wps"][nn][1]
                core[i] = waypoint_actions(p0, R0, c["wps"][nn:], A.shape[1], c["jaw"], gain=1.0); tp0[i] = p0; tR0[i] = R0.as_matrix()
            else:
                core[i] = A[i]; tp0[i] = m["tcp_p"]; tR0[i] = wxyz_to_R(m["tcp_q"]).as_matrix()
        if self.mask_jaw:
            core[..., 6] = 0.0
        if self.mode == "random":
            return self.rng.random(K), A, info
        def template_cost():
            J = np.zeros(K)
            for i, c in enumerate(cands):
                Re = self._expected_R(c, Rc)
                if Re is None and c["family"] == "screw":
                    J[i] = th_now / 30.0 + 0.5                                  # unknown effect: no promised progress
                elif Re is None:
                    J[i] = min(geodesic_deg(R.from_euler("z", s * 30, degrees=True) * Rc, R_goal) for s in (-1, 1)) / 30.0
                else:
                    J[i] = geodesic_deg(Re, R_goal) / 30.0
                    if c["expected"]["kind"] == "effect":                      # weight the promised gain by the predicted probability of moving at all
                        J[i] = (c["expected"]["p_move"] * J[i] + (1 - c["expected"]["p_move"]) * th_now / 30.0)
                        J[i] += self.c.get("w_force", 1.0) * max(0.0, c["expected"].get("force", 0.0) - 50.0) / 30.0   # library neighbours ended near the 80 N safety limit
                        J[i] += self.c.get("w_unsafe", 1.5) * c["expected"].get("p_unsafe", 0.0)                      # learned effect model: probability of an unsafe-force stop
                J[i] += 0.02 * self.rng.random() + self.c["w_noprog"] * (J[i] * 30.0 > th_now - self.c["noprog_deg"])
            return J + self._brace_cost(cands, Rc, R_goal, np.asarray(m["p"], float))
        if self.mode == "template":
            return template_cost(), A, info
        st = state_from_measure(m, agg, modes, self.g, self.step_geom, eff_index)
        if self.mode == "oracle":
            J, th_list = self._oracle_closed_loop(cands, R_goal)
            info["th_pred"] = th_list
            return J, A, info
        if self.mode == "sim":
            # Simulator-dynamics MPC baseline (Phase 2.5): identical proposals and identical cost terms, the learned ensemble replaced by
            # open-loop SAPIEN rollouts of the full action sequences from the saved state (single "member": no CVaR, no disagreement)
            ro = self.wm.rollout(st, A)
        else:
            ro = self._rollout_core(st, core, tp0, tR0)
        th = goal_error_deg(ro["cube_R"], Rg)                                                 # (K,H) member-mean / oracle
        if self.mode == "model" and self.c["risk_mode"] == "cvar" and "cube_R_members" in ro:
            thm = goal_error_deg(ro["cube_R_members"], Rg); Jm = stage_cost(thm, ro["cube_p_members"], self.c)
            n_w = max(1, int(round(self.c["cvar_frac"] * Jm.shape[0]))); J = np.sort(Jm, 0)[-n_w:].mean(0)
        else:
            J = stage_cost(th, ro["cube_p"], self.c)
        J = J + self.c["w_U"] * ro["disagreement"].mean(1) / 0.1 + self.c["w_prox"] * np.linalg.norm(ro["tcp_p"][:, -1] - ro["cube_p"][:, -1], axis=1)
        J = J + self.c["w_noprog"] * (th.min(1) > th_now - self.c["noprog_deg"])
        J = J + self._brace_cost(cands, Rc, R_goal, np.asarray(m["p"], float), p_end=np.asarray(ro["cube_p"])[:, -1])
        w_prior = self.c.get("w_library", 0.0) if getattr(self.gen, "FAMILY", None) == "screw" else self.c.get("w_template", 0.0)
        if w_prior > 0:
            J = J + w_prior * template_cost()
        info["th_pred"] = [th[i] for i in range(K)]; info["dis"] = ro["disagreement"].mean(1)
        return J, A, info

    def _err(self, Rc, R_goal):
        return float(geodesic_deg(Rc, R_goal))

    def _goal_err(self, m, Rc, R_goal):
        """Distance to the goal in degrees; a position target, when the goal has one, adds through GoalSpec.deg_per_m."""
        e = float(geodesic_deg(Rc, R_goal)); g = getattr(self, "p_goal", None)
        if g is not None:
            com = np.asarray(m["p"], float) + Rc.apply(np.asarray(self.obj.hull.center_mass, float)); e += 600.0 * float(np.linalg.norm(com[:len(g)] - np.asarray(g, float)))
        return e

    def _oracle_closed_loop(self, cands, R_goal):
        """DIAGNOSTIC upper bound: execute every candidate as a closed-loop intention in the live simulator from the saved state (same rules
        as the real execution), score the realised reach-and-hold cost, restore the state. Returns per-candidate cost and error traces."""
        import torch
        from opportunistic_play.contacts.extract import PAIR_IDX, aggregate_pairs
        env = self.env; u = env.unwrapped; saved = u.get_state_dict(); Rg = R_goal.as_matrix()
        J = np.zeros(len(cands)); traces = []
        for i, c in enumerate(cands):
            u.set_state_dict(saved); m = u.measure(); agg = aggregate_pairs(m)
            it = dict(wps=c["wps"], until=c["until"], jaw=c["jaw"], family=c["family"], expected=c["expected"], target_patch=c["target_patch"], meta=c["meta"], ticks=0, k=0, trail=[], actions=np.asarray(c["actions"]))
            th = []; ps = []; T = int(self.c.get("intent_timeout", INTENT_TIMEOUT.get(c["family"], 40))); q0_c = np.asarray(m["q"], float).copy(); p0_c = np.asarray(m["p"], float).copy(); n_rc = 0; env_c = False; fmax = 0.0
            tl = None
            if getattr(self, "traj", None) is not None:                           # practice: keep the tick-level trajectory of every labelled proposal for the world model
                from opportunistic_play.contacts.extract import label_modes
                from opportunistic_play.play.collector import EpisodeLog
                from opportunistic_play.envs.robot_controller import DT
                tl = EpisodeLog(self.obj); pv_ = agg; md_, cf_ = label_modes(None, agg, m["w"], DT); tl.add_state(m, agg, md_, cf_, 0)
            while it["ticks"] < T:
                in_c = bool(agg["active"][PAIR_IDX["robot"]])
                if it["wps"] is not None:
                    self._progress(it, m, in_c)
                    cc = self.gen.from_waypoints(m, it["wps"][it["k"]:], it["jaw"], it["family"], it["expected"], it["until"], it["target_patch"], it["meta"])
                    if cc is None or self._done(it, m):
                        break
                    acts = cc["actions"][:2]
                else:
                    if it["ticks"] >= len(it["actions"]):
                        break
                    acts = it["actions"][it["ticks"]: it["ticks"] + 2]
                for a in acts:
                    a = np.asarray(a, np.float32).copy()
                    if self.mask_jaw:
                        a[6] = 0.0
                    env.step(torch.as_tensor(a)[None]); m = u.measure(); agg = aggregate_pairs(m); it["ticks"] += 1
                    if tl is not None:
                        md_, cf_ = label_modes(pv_, agg, m["w"], DT); pv_ = agg; tl.add_action(a, "practice", "contact", 0.0); tl.add_state(m, agg, md_, cf_, it["ticks"])
                    it["touch_n"] = it.get("touch_n", 0) + 1 if bool(agg["active"][PAIR_IDX["robot"]]) else 0
                    th.append(float(self._err(wxyz_to_R(m["q"]), R_goal))); ps.append(np.asarray(m["p"], float))
                    n_rc += int(bool(agg["active"][PAIR_IDX["robot"]])); env_c = env_c or bool(agg["active"][PAIR_IDX["step"]]); fmax = max(fmax, float(robot_force(m)))
                it["trail"].append(np.asarray(m["tcp_p"]).copy()); nb = max(1, self.c["stall_ticks"] // 2)
                if len(it["trail"]) > nb and np.linalg.norm(it["trail"][-1] - it["trail"][-1 - nb]) < 0.003 and (it["wps"] is None or it["k"] == len(it["wps"]) - 1):
                    break
            if not th:
                th = [float(self._err(wxyz_to_R(m["q"]), R_goal))]; ps = [np.asarray(m["p"], float)]
            tha = np.asarray(th)[None]; pa = np.asarray(ps)[None]
            if tl is not None and len(tl.actions) >= 8:
                self.traj.append(dict(tl.arrays()))
            if getattr(self, "cf", None) is not None and c["meta"].get("theta") is not None:                  # practice: every simulated candidate becomes a record of the proposal distribution
                from opportunistic_play.play.effect_library import THETA_KEYS
                from opportunistic_play.common import R_to_wxyz
                t_ = c["meta"]["theta"]; nn = int(c["meta"].get("n_nav", 0)); wp = c["wps"][min(nn, len(c["wps"]) - 1)]; sg = self.step_geom
                self.cf.append(dict(eff=self.g.eid, source=c["meta"].get("source"), theta={k: (np.asarray(t_[k]).tolist() if isinstance(t_.get(k), (list, tuple, np.ndarray)) else t_.get(k)) for k in THETA_KEYS if k in t_},
                                    effect=dict(contact=n_rc, env=env_c, force=fmax, ticks=int(it["ticks"]), status="practice"),
                                    graph=dict(q0=q0_c.tolist(), p0=p0_c.tolist(), q1=np.asarray(m["q"], float).tolist(), p1=np.asarray(m["p"], float).tolist(), pre_p=np.asarray(wp[0], float).tolist(), pre_q=np.asarray(R_to_wxyz(wp[1]), float).tolist(), fix_c=(np.asarray(sg["center"], float).tolist() if sg is not None else None), fix_h=(np.asarray(sg["half"], float).tolist() if sg is not None else None), q_goal=np.asarray(R_to_wxyz(R_goal), float).tolist())))
            J[i] = float(stage_cost(tha, pa, self.c)[0]) + self.c["w_noprog"] * (tha.min() > th[0] - self.c["noprog_deg"] if False else 0.0)
            traces.append(np.asarray(th))
        u.set_state_dict(saved)
        return J, traces

    def _rollout_core(self, st, core, tp0, tR0):
        """Ensemble rollout of K core sequences, each from its own post-navigation TCP pose (object state shared)."""
        import torch
        from opportunistic_play.models import so3
        from opportunistic_play.models.features import expand, to_torch
        wm = self.wm; wm.net.eval(); K, H, _ = core.shape; M = wm.n_members
        s = expand(to_torch(st), M * K)
        s["tp"] = torch.as_tensor(np.tile(tp0, (M, 1))); s["tR"] = torch.as_tensor(np.tile(tR0, (M, 1, 1)))
        s["tv"] = torch.zeros_like(s["tv"]); s["tw"] = torch.zeros_like(s["tw"])
        A_mb = torch.as_tensor(core).repeat(M, 1, 1)
        cR = torch.zeros(M, K, H, 3, 3); cp = torch.zeros(M, K, H, 3); tp = torch.zeros(M, K, H, 3); pr = torch.zeros(M, K, H, 3, 8)
        with torch.no_grad():
            for h in range(H):
                s, probs, _ = wm.step_members(s, A_mb[:, h])
                cR[:, :, h] = s["cR"].reshape(M, K, 3, 3); cp[:, :, h] = s["cp"].reshape(M, K, 3); tp[:, :, h] = s["tp"].reshape(M, K, 3); pr[:, :, h] = probs.reshape(M, K, 3, 8)
        Rm = so3.mean_rotation(cR, 0); dis = so3.geodesic(cR, Rm[None].expand_as(cR)).mean(0)
        pm = pr.mean(0)
        return dict(cube_R=Rm.numpy(), cube_p=cp.mean(0).numpy(), tcp_p=tp.mean(0).numpy(), disagreement=dis.numpy(), contact_prob=(1 - pm[..., 0, 0] - pm[..., 0, 6]).numpy(),
                    cube_R_members=cR.numpy(), cube_p_members=cp.numpy())

    # ------------------------------------------------------------------ intention handling (same rules as play)
    def _progress(self, it, m, in_contact):
        if getattr(self, "is28", False) and self.c.get("servo", False) and (it["meta"].get("theta") or {}).get("arc"):
            self._servo(it, m)
        wps = it["wps"]; tcp_R = wxyz_to_R(m["tcp_q"]); tk = it["meta"].get("touch_k"); nn = int(it["meta"].get("n_nav", 0)) if self.c.get("fly_turn", False) else 0   # fly_turn: the tool keeps turning during free travel instead of waiting at a travel waypoint
        while it["k"] < len(wps) - 1 and ((np.linalg.norm(wps[it["k"]][0] - m["tcp_p"]) < (0.006 if it["k"] == tk else 0.012) and (it["k"] < nn or (wps[it["k"]][1] * tcp_R.inv()).magnitude() < 0.15))
                                          or (it.get("touch_n", 0) >= 3 and tk is not None and it["k"] == tk)):
            it["k"] += 1

    def _done(self, it, m):
        return it["k"] == len(it["wps"]) - 1 and np.linalg.norm(m["tcp_p"] - it["wps"][-1][0]) < 0.012

    def plan(self, m, agg, modes, R_goal: R, eff_index=0):
        acts, info = self._plan(m, agg, modes, R_goal, eff_index)
        self.t += len(acts)                                   # env ticks issued so far (for recorded decision times)
        return acts, info

    def _plan(self, m, agg, modes, R_goal: R, eff_index=0):
        from opportunistic_play.contacts.extract import PAIR_IDX
        E = self.c["execute"]; Rc = wxyz_to_R(m["q"]); th_now = self._goal_err(m, Rc, R_goal)
        in_c = bool(agg["active"][PAIR_IDX["robot"]])
        at_rest = np.linalg.norm(m["w"]) < 0.3 and np.linalg.norm(m["v"]) < 0.02
        it = self.intent
        if th_now <= self.c["done_deg"] and self.c.get("hold_at_goal", True):      # at the goal: stop the running intention and hold still
            if it is not None and self.record and self.trace:
                self.trace[-1]["end"] = "goal"; self.trace[-1]["ticks"] = it["ticks"]; self.trace[-1]["th_end"] = float(th_now); self.trace[-1]["tick_end"] = int(self.t)
            self.intent = it = None
            return np.zeros((E, 7), np.float32), dict(J=0.0, th_pred=None, disagreement=0.0)
        if it is not None:                                       # continue, or end the intention
            it["ticks"] += E; it["touch_n"] = it.get("touch_n", 0) + E if in_c else 0
            self._progress(it, m, in_c)
            cc = self.gen.from_waypoints(m, it["wps"][it["k"]:], it["jaw"], it["family"], it["expected"], it["until"], it["target_patch"], it["meta"]) if it["wps"] is not None else None
            it.setdefault("th_tr", []).append(float(th_now))
            it["trail"].append(m["tcp_p"].copy()); nb = max(1, self.c["stall_ticks"] // E)
            stalled = len(it["trail"]) > nb and np.linalg.norm(it["trail"][-1] - it["trail"][-1 - nb]) < 0.003 and (it["wps"] is None or it["k"] == len(it["wps"]) - 1)
            if it["wps"] is not None and it["k"] < len(it["wps"]) - 1 and self.c.get("stall_any", True) and not in_c:
                # genuinely stuck before an unreached waypoint: the residual (position + 0.1 * rotation) to the CURRENT waypoint stops decreasing
                wp = it["wps"][it["k"]]; res = float(np.linalg.norm(wp[0] - m["tcp_p"]) + 0.1 * (wp[1] * wxyz_to_R(m["tcp_q"]).inv()).magnitude())
                if it.get("k_prev") != it["k"]:
                    it["k_prev"] = it["k"]; it["res_hist"] = []
                it["res_hist"].append(res)
                if len(it["res_hist"]) > nb + 1 and it["res_hist"][-1 - nb] - it["res_hist"][-1] < 0.002:
                    stalled = True
            end = None
            if it["wps"] is None:
                end = "done" if it["ticks"] >= len(it["actions"]) else None
            elif cc is None:
                end = "infeasible"
            elif self._done(it, m):
                end = None if (getattr(self, "is28", False) and self._follow_through(it, m, Rc, th_now, in_c)) else "done"
            if end is None and (it["ticks"] > int(self.c.get("intent_timeout", INTENT_TIMEOUT.get(it["family"], 40))) or stalled):
                end = "stalled" if stalled else "timeout"
            nn = int(it["meta"].get("n_nav", 0)) if it["wps"] is not None else 0
            it["core_ticks"] = it.get("core_ticks", 0) + (E if it["k"] >= nn else 0)
            if end is None and self.mode == "model" and it.get("th_pred") is not None and it["core_ticks"] >= self.c["abort_after"]:
                k = min(it["core_ticks"] - 1, len(it["th_pred"]) - 1)
                if abs(float(it["th_pred"][k]) - th_now) > self.c["abort_deg"]:
                    end = "abort"; self.n_aborts += 1
            if end is None and th_now <= self.c["done_deg"] and at_rest and it["family"] not in ("approach",):
                end = "goal"
            if end is None and self.c.get("progress_abort_ticks", 0) and it["core_ticks"] >= self.c["progress_abort_ticks"] and at_rest and \
               (it.get("th_start", th_now) - th_now) < self.c.get("progress_abort_deg", 3.0):
                end = "noprog"; self.n_aborts += 1                     # contact phase ran long enough and the object is at rest without progress: replan
            if end is not None:
                if self.record:
                    self.trace[-1]["end"] = end; self.trace[-1]["ticks"] = it["ticks"]; self.trace[-1]["th_end"] = float(th_now); self.trace[-1]["tick_end"] = int(self.t); self.trace[-1]["core_ticks"] = int(it.get("core_ticks", 0))
                if getattr(self, "is28", False):
                    self._note_end(it, m, th_now); e_ = self.stats.setdefault("ends", {}); k_ = f"{it['meta'].get('source')}:{end}"; e_[k_] = e_.get(k_, 0) + 1
                    self.stats.setdefault("log", []).append((it["meta"].get("source"), end, int(it["ticks"]), int(it["k"]), len(it["wps"]) if it["wps"] is not None else 0, int(it["meta"].get("n_nav", 0)), round(float(it.get("th_start", th_now)), 1), round(float(th_now), 1)))
                if it["meta"].get("rec_id") is not None and abs(th_now - it.get("th_start", th_now)) < 3.0:
                    self.failed.add(int(it["meta"]["rec_id"]))                        # this library record did nothing from here: do not retrieve it again in this episode
                    if getattr(self, "is28", False) and self.lib is not None:
                        self.lib.excl[int(it["meta"]["rec_id"])] = True
                self.intent = it = None
            else:
                acts = cc["actions"][:E] if cc is not None else it["actions"][it["ticks"] - E: it["ticks"]]
                return self._out(acts, it)
        if th_now <= self.c["done_deg"] and at_rest:              # at the goal: hold still (the goal is known to the controller)
            return np.zeros((E, 7), np.float32), dict(J=0.0, th_pred=None, disagreement=0.0)
        self.gen.H = self.c["horizon"] if self.mode != "oracle" else self.c["horizon"] + 20
        self.gen.mpc_mode = True
        self.th_log.append((self.t, float(th_now)))
        stagnant = False
        if self.c.get("recovery_ticks", 0):
            past = [th for (t, th) in self.th_log if t <= self.t - int(self.c["recovery_ticks"])]
            stagnant = bool(past) and (min(past) - th_now) < 3.0
        n_cand = int(self.c["candidates"]) * (2 if stagnant else 1)
        if getattr(self, "is28", False):
            self.gen.env_contact_normal = agg["n_w"][PAIR_IDX["step"]].copy() if bool(agg["active"][PAIR_IDX["step"]]) else None
            cands = self._filters(self._propose28(m, agg, R_goal, Rc, n_cand + int(self.c.get("kin_extra", 12))), m, R_goal, n_cand) if self.c.get("kin", False) else self._propose28(m, agg, R_goal, Rc, n_cand)
        elif getattr(self.gen, "FAMILY", None) == "screw":                                   # Phase 2.2 generic proposals: retrieval + random theta
            env_now = bool(agg["active"][PAIR_IDX["step"]]); self.gen.env_contact_normal = agg["n_w"][PAIR_IDX["step"]].copy() if env_now else None
            fix_rel = None
            if self.c.get("contact_match", False) and self.step_geom is not None:
                c0, h0 = np.asarray(self.step_geom["center"], float), np.asarray(self.step_geom["half"], float); pq = np.clip(m["p"], c0 - h0, c0 + h0); v = pq - np.asarray(m["p"], float)
                fix_rel = dict(dir_b=Rc.inv().apply(v / max(np.linalg.norm(v), 1e-9)), dist=max(float(np.linalg.norm(v)) - 0.5 * self.obj.size, 0.0), tilt=int(self.obj.pose_bin(Rc)[2]))
            fr_ret = self.c.get("frac_retrieval", 0.5) * (0.5 if stagnant else 1.0); fr_rnd = min(0.8, self.c.get("frac_random", 0.3) + (0.3 if stagnant else 0.0))
            brace_dir = None
            if float(self.c.get("frac_brace", 0.0)) > 0 and self.step_geom is not None:
                rv = (R_goal * Rc.inv()).as_rotvec(); d_now = float(self._fix_dist(np.asarray(m["p"], float)))
                if np.degrees(np.linalg.norm(rv[:2])) >= float(self.c.get("brace_deg", 30.0)) and d_now > 0.01:
                    c0, h0 = np.asarray(self.step_geom["center"], float), np.asarray(self.step_geom["half"], float); v = np.clip(m["p"], c0 - h0, c0 + h0) - np.asarray(m["p"], float); v[2] = 0.0
                    brace_dir = v / max(np.linalg.norm(v), 1e-9)
            cands = self.gen.propose_goal(m, agg, self.gen.lib, n_cand, R_goal, fr_ret, fr_rnd, exclude=self.failed, env_now=env_now, frac_opt=self.c.get("frac_opt", 0.0), flip_boost=bool(self.c.get("flip_boost", False)), frac_moment=float(self.c.get("frac_moment", 0.0)), per_bin=int(self.c.get("per_bin", 0)), fix_rel=fix_rel, brace_dir=brace_dir, frac_brace=float(self.c.get("frac_brace", 0.0)))
        else:
            cands = self.gen.propose(m, agg, self.archive, self.c["candidates"], FAMILY_PROBS_MPC)
            cands = [c for c in cands if c["expected"].get("kind") != "press"] or cands    # a top press cannot rotate the object
        if not cands:
            return np.zeros((E, 7), np.float32), dict(J=np.nan, th_pred=None, disagreement=np.nan)
        J, A, info = self._score(cands, m, agg, modes, R_goal, eff_index)
        if int(self.c.get("refine_top", 0)) > 0 and getattr(self.gen, "FAMILY", None) == "screw":
            # retrieve-and-refine (Phase 2.4 R3): perturb the parameters of the best-scored candidates and re-score; keep the global best set
            top = np.argsort(J)[: int(self.c["refine_top"])]; extra = []
            for i in top:
                th0 = cands[i]["meta"].get("theta")
                if th0 is None:
                    continue
                for _ in range(int(self.c.get("refine_n", 4))):
                    th = self.gen.perturb_theta(self.gen._theta_from_record(dict(theta=th0, face=th0.get("face"))), float(self.c.get("refine_scale", 0.15)))
                    cc = self.gen.instantiate(m, th, source="refined", pred=(self.gen.lib.predict(th, self.gen._g_b(m), self.gen.shape, self.gen.effector) if self.gen.lib is not None and len(self.gen.lib) else None))
                    if cc is not None:
                        extra.append(cc)
            if extra:
                J2, A2, info2 = self._score(extra, m, agg, modes, R_goal, eff_index)
                cands = cands + extra; J = np.concatenate([J, J2]); A = np.concatenate([A, A2]); info = dict(th_pred=list(info["th_pred"]) + list(info2["th_pred"]), dis=np.concatenate([np.asarray(info["dis"]), np.asarray(info2["dis"])]))
        if self.c.get("log_oracle", False) and self.env is not None and self.mode != "oracle" and self.record:
            Jo, th_o = self._oracle_closed_loop(cands, R_goal)                       # DIAGNOSTIC ONLY: never used for the choice
            self._dual = dict(J_model=[float(x) for x in J], th_model_end=[(float(np.asarray(t)[-1]) if t is not None else None) for t in info["th_pred"]],
                              th_oracle_end=[(float(np.asarray(t)[-1]) if t is not None else None) for t in th_o], J_oracle=[float(x) for x in Jo])
        else:
            self._dual = None
        k = int(np.argmin(J)); c = cands[k]; self.n_decisions += 1
        it = dict(wps=c["wps"], until=c["until"], jaw=c["jaw"], family=c["family"], expected=c["expected"], target_patch=c["target_patch"], meta=c["meta"],
                  ticks=0, k=0, trail=[], actions=A[k], th_pred=info["th_pred"][k], dis=float(info["dis"][k]), J=float(J[k]), th_start=float(th_now), R_start=Rc)
        self.intent = it
        if self.record:
            def _curve(x):
                return None if x is None else [round(float(v), 2) for v in np.asarray(x).ravel()]
            self.trace.append(dict(tick=int(self.t), th_now=float(th_now), k=k, dual=getattr(self, "_dual", None), chosen=dict(family=c["family"], expected=c["expected"].get("kind"), J=it["J"], th_pred=_curve(it["th_pred"]), dis=it["dis"]),
                                   candidates=[dict(family=cc["family"], expected=cc["expected"].get("kind"), source=cc["meta"].get("source"), J=float(J[i]), n_nav=int(cc["meta"].get("n_nav", 0)) if cc["wps"] is not None else 0,
                                                    th_end=(float(info["th_pred"][i][-1]) if info["th_pred"][i] is not None else None), th_pred=_curve(info["th_pred"][i]),
                                                    dis=float(info["dis"][i])) for i, cc in enumerate(cands)]))
        it["ticks"] = 0
        acts = A[k][:E]
        return self._out(acts, it)

    def _out(self, acts, it):
        acts = np.asarray(acts, np.float32).reshape(-1, 7)
        if self.mask_jaw:
            acts[:, 6] = 0.0
        tp = None
        if it.get("th_pred") is not None:
            t0 = it.get("core_ticks", 0); tp = np.asarray(it["th_pred"])[t0: t0 + len(acts)]
        return acts, dict(J=it["J"], th_pred=tp, disagreement=it["dis"], family=it["family"])
