"""Phase 3.6 baseline B1: PDDM sampling MPC on our learned world model (Nagabandi, Konolige, Levine, Kumar, "Deep Dynamics Models for Learning
Dexterous Manipulation", CoRL 2019, arXiv:1909.11652, Alg. 1 / Sec. 3.2).

Kept from PDDM
  * temporally filtered action noise: n_t = beta * u_t + (1 - beta) * n_{t-1}, u_t ~ N(0, sigma^2), samples a = mu + n, clipped to the action box;
  * reward-weighted refinement of the mean sequence: mu <- sum_k exp(gamma * (R_k - R_max)) a_k / sum_k exp(...), with R = -J and `iters` rounds;
  * an ensemble dynamics model whose members are rolled out for every sample (ours: the same 5-member geometry-conditioned world model as the MPC);
  * closed-loop replanning with a warm start: the first `execute` actions of mu are executed, mu is shifted by `execute` and its tail repeated.
Adaptations (no PDDM element added, nothing of ours added beyond the shared interface)
  * embodiment / action: a 7-D bounded delta end-effector pose command per 0.1 s tick (xArm pd_ee_delta_pose, the jaw component held constant),
    not a 24-DoF hand torque; PDDM acts directly from the current TCP pose (no navigation, no contact primitives);
  * observation / model: the WM's own state (object pose and twist, TCP pose, fixture boxes) built with `state_from_measure`, exactly as the MPC's
    `_wm_cost`; the WM is the frozen checkpoint the MPC uses, PDDM trains nothing of its own (PDDM's model-learning loop is not reproduced);
  * cost: the MPC's goal cost without change (geodesic orientation error deg + deg_per_m x planar COM error, p_keep / R_keep terms, stage cost on the
    member trajectories, CVaR over members, w_U x member disagreement), plus one safety term the MPC gets from its IK / workspace filters instead:
    predicted TCP positions outside the controller's WORKSPACE box are penalised (ws_pen), since PDDM has no candidate filter;
  * hold rule: as the MPC (hold_tol), the planner outputs zero actions once every goal part is within hold_tol x tolerance.
Budget: N x H x members model transitions per refinement round (defaults 24 x 40 x 5 = 4,800 = the MPC's 24 candidates x 40 ticks x 5 members).
Interface: set_goal(GoalSpec), reset(), plan(m, agg, modes, R_plan, eff_id) -> (list of per-tick 7-D actions, info); attributes as eval35 expects."""
from __future__ import annotations

import time

import numpy as np

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.envs.robot_controller import WORKSPACE
from opportunistic_play.planning.cem_mpc import goal_error_deg, stage_cost

DEFAULT = dict(N=24, H=40, iters=1, beta=0.6, sigma=0.4, gamma=10.0, execute=2, cvar_frac=0.4, w_U=0.15, w_R=1.0, w_p=2.0, w_risk=3.0, hold_penalty=0.3, hold_tol=0.8,
               ws_pen=1.0, jaw=1.0, xy_lim=0.3, joint="sum", risk="cvar")
DEG_PER_M = 600.0


class _Gen:
    """Stand-in for the MPC's candidate generator: eval35 only touches `cfg` (pl.gen.cfg.update)."""

    def __init__(self):
        self.cfg = {}


class PDDM36:
    def __init__(self, wm, geometry, obj, step_geom, cfg=None, rng=None, env=None, mask_jaw=False):
        self.wm, self.g, self.obj, self.step_geom, self.env = wm, geometry, obj, step_geom, env
        self.c = dict(DEFAULT, **(cfg or {})); self.rng = rng or np.random.default_rng(0); self.mask_jaw = mask_jaw
        self.gen = _Gen(); self.goal = None; self.p_goal = None; self.mask_R = True; self.dpm = DEG_PER_M; self.p_keep = None; self.R_keep = None
        self.tool_name = None; self.cf = None; self.traj = None; self.intent = None; self.n_decisions = 0
        self.reset()

    # ------------------------------------------------------------------ interface
    def set_goal(self, goal):
        self.goal = goal; self.p_goal = None if goal.p is None else [float(goal.p[0]), float(goal.p[1])]; self.mask_R = goal.R is not None
        self.dpm = float(getattr(goal, "deg_per_m", DEG_PER_M))

    def reset(self):
        self.mu = None; self.z_rest = None; self.intent = None; self.n_decisions = 0
        self.stats = dict(n_plans=0, model_transitions=0, wall_s=0.0, holds=0, iters=0, J_best=0.0, J_mu=0.0)

    def plan(self, m, agg, modes, R_plan, eff_id=0):
        t0 = time.time(); c = self.c; E = int(c["execute"]); H = int(c["H"]); N = int(c["N"]); jaw = 0.0 if self.mask_jaw else float(c["jaw"])
        Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float)
        if self.z_rest is None:
            self.z_rest = float(p[2])
        ht = float(c.get("hold_tol", 0.0))
        if ht > 0 and self.goal is not None:
            eR, ep = self.goal.errors(self._com(m, Rc), Rc)
            if eR <= ht * float(getattr(self.goal, "tol_deg", 30.0)) and ep <= ht * float(getattr(self.goal, "tol_m", 0.05)):
                self.stats["holds"] += 1; self.intent = None; acts = np.zeros((E, 7), np.float32); acts[:, 6] = jaw
                self.stats["n_plans"] += 1; self.stats["wall_s"] += time.time() - t0
                return [a for a in acts], dict(J=0.0, th_pred=None, disagreement=0.0)
        if self.mu is None:
            self.mu = np.zeros((H, 7), np.float32); self.mu[:, 6] = jaw
        Rg = (R_plan.as_matrix() if self.mask_R else Rc.as_matrix()).astype(np.float64)
        st = self.wm.state_from_measure(m, self.step_geom); tp0 = np.tile(np.asarray(m["tcp_p"], np.float32), (N, 1)); tR0 = np.tile(wxyz_to_R(m["tcp_q"]).as_matrix().astype(np.float32), (N, 1, 1))
        c_ = dict(c, z_hi=float(self.z_rest) + 0.06, xy_lim=float(c["xy_lim"])); M = int(self.wm.n_members); J_best = None
        for it in range(int(c["iters"])):
            A = self._sample(N, H, jaw)
            ro = self.wm.rollout_core(st, A, tp0, tR0); self.stats["model_transitions"] += N * H * M; self.stats["iters"] += 1
            J = self._cost(ro, Rg, m, c_)
            w = np.exp(-float(c["gamma"]) * (J - J.min())); w = w / w.sum()
            self.mu[:, :6] = np.clip(np.einsum("k,khd->hd", w, A[..., :6]), -1.0, 1.0).astype(np.float32); self.mu[:, 6] = jaw
            J_best = float(J.min()) if J_best is None else min(J_best, float(J.min()))
        acts = np.clip(self.mu[:E].copy(), -1.0, 1.0); acts[:, 6] = jaw
        self.mu = np.concatenate([self.mu[E:], np.repeat(self.mu[-1:], E, 0)], 0)
        self.intent = dict(meta=dict(source="pddm"), J=J_best, ticks=E); self.n_decisions += 1
        self.stats["n_plans"] += 1; self.stats["J_best"] = J_best; self.stats["wall_s"] += time.time() - t0
        return [a for a in acts], dict(J=J_best, th_pred=None, disagreement=float(ro["disagreement"].mean()))

    # ------------------------------------------------------------------ PDDM pieces
    def _sample(self, N, H, jaw):
        """N sequences around mu with temporally correlated noise (PDDM eq. 3): n_t = beta u_t + (1 - beta) n_{t-1}."""
        b = float(self.c["beta"]); u = self.rng.normal(0.0, float(self.c["sigma"]), (N, H, 6)); n = np.zeros_like(u)
        n[:, 0] = u[:, 0]
        for t in range(1, H):
            n[:, t] = b * u[:, t] + (1.0 - b) * n[:, t - 1]
        A = np.zeros((N, H, 7), np.float32); A[..., :6] = np.clip(self.mu[None, :, :6] + n, -1.0, 1.0); A[..., 6] = jaw
        return A

    # ------------------------------------------------------------------ the MPC's cost (MPC210._wm_cost) on the rollouts
    def _com(self, m, Rc):
        return np.asarray(m["p"], float) + Rc.apply(np.asarray(self.obj.hull.center_mass, float))

    def _pos_err_deg(self, com_xy):
        if self.p_goal is None:
            return 0.0 * np.asarray(com_xy)[..., 0]
        return self.dpm * np.linalg.norm(np.asarray(com_xy)[..., :2] - np.asarray(self.p_goal, float), axis=-1)

    def _comb(self, eR, ep):
        if self.c.get("joint", "sum") == "max":
            return np.maximum(eR, ep) + 0.25 * np.minimum(eR, ep)
        return eR + ep

    def _agg(self, X):
        r = self.c.get("risk", "cvar"); n_w = max(1, int(round(float(self.c["cvar_frac"]) * X.shape[0]))); S = np.sort(X, 0)
        return S[-n_w:].mean(0) if r == "cvar" else (X.mean(0) if r == "mean" else S[:n_w].mean(0))

    def _cost(self, ro, Rg, m, c_):
        thm = self._comb(goal_error_deg(ro["cube_R_members"], Rg) * float(self.mask_R), self._pos_err_deg(ro["cube_p_members"][..., :2]))
        pk = self.p_keep
        if pk is not None:
            g_k, r_k = np.asarray(pk[0], float), float(pk[1]); thm = thm + self.dpm * np.clip(np.linalg.norm(ro["cube_p_members"][..., :2] - g_k[:2], axis=-1) - r_k, 0.0, None)
        rk = self.R_keep
        if rk is not None:
            thm = thm + np.clip(goal_error_deg(ro["cube_R_members"], np.asarray(rk[0], float)) - float(rk[1]), 0.0, None)
        Jm = stage_cost(thm, ro["cube_p_members"], c_)
        J = self._agg(Jm) + float(self.c["w_U"]) * ro["disagreement"].mean(1) / 0.1
        wp = float(self.c.get("ws_pen", 0.0))
        if wp > 0:
            tp = ro["tcp_p"]; lo = np.array([WORKSPACE[k][0] for k in "xyz"]); hi = np.array([WORKSPACE[k][1] for k in "xyz"])
            out = np.clip(lo - tp, 0.0, None) + np.clip(tp - hi, 0.0, None); J = J + wp * out.sum((1, 2)) / 0.03
        return J


def make_pddm36(env, u, g, obj, tool, wm, planner, rng, mask=False):
    """Same scene inputs as mpc28.make_planner: fixture set (planner['fixture_set']) or first box, the frozen WM with the object and tool registered."""
    sg = (u.fixture_geometry() if planner.get("fixture_set") else u.step_geometry()) if u.fixture_specs else None
    pl = PDDM36(wm, g, obj, sg, cfg={k: v for k, v in planner.items() if k in DEFAULT}, rng=rng, env=env, mask_jaw=mask); pl.tool_name = tool; return pl
