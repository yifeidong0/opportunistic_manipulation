"""Receding-horizon CEM-MPC over the learned ensemble. The goal (R_goal) enters ONLY here. Candidates are seeded from archived
play snippets, geometry-feasible contact actions and Gaussian perturbations of the previous solution. Cost uses the
min-over-horizon orientation error plus action, risk and uncertainty penalties; closed loop on the REAL simulator."""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.models.features import state_from_measure

DEFAULT = dict(horizon=15, execute=2, candidates=64, elites=12, iterations=3, w_R=1.0, w_p=2.0, w_a=0.02, w_risk=3.0, w_U=0.5, w_prox=2.0, sigma0=0.5,
               frac_snippets=0.25, frac_geometric=0.25, hold_penalty=0.3, risk_mode="mean", cvar_frac=0.4)
# risk_mode: "mean" (Phase 1/2: cost of the member-MEAN trajectory) | "cvar" (Phase 2.1: per-member costs, mean of the worst cvar_frac members)


def goal_error_deg(cube_R, Rg):
    """Geodesic error (deg) of rotations (..., 3, 3) to the goal matrix."""
    M = np.einsum("...ji,jl->...il", cube_R, Rg)
    tr = np.clip((M[..., 0, 0] + M[..., 1, 1] + M[..., 2, 2] - 1) / 2, -1, 1)
    return np.degrees(np.arccos(tr))


def stage_cost(th, cube_p, c):
    """Reach-and-hold orientation cost of trajectories th (..., H) deg and positions (..., H, 3): min over the horizon + tail + risk."""
    H = th.shape[-1]
    oob = (np.abs(cube_p[..., 0]) > c.get("xy_lim", 0.35)) | (np.abs(cube_p[..., 1]) > c.get("xy_lim", 0.35))
    stage = c["w_R"] * th / 30.0 + c["w_p"] * oob
    k_best = stage.argmin(-1)
    J = np.take_along_axis(stage, k_best[..., None], -1)[..., 0]
    mask = np.arange(H) >= k_best[..., None]
    tail = (th * mask).sum(-1) / mask.sum(-1) / 30.0
    risk = (cube_p[..., 2] > c.get("z_hi", 0.12)).any(-1) | (cube_p[..., 2] < -0.02).any(-1)
    return J + c["hold_penalty"] * tail + c["w_risk"] * risk


class CEMPlanner:
    def __init__(self, wm, geometry, generator, archive, cube_edge, step_geom, cfg=None, rng=None, mask_jaw=False, record_candidates=False):
        self.wm, self.g, self.gen, self.archive = wm, geometry, generator, archive
        self.edge, self.step_geom = cube_edge, step_geom
        self.c = dict(DEFAULT, **(cfg or {})); self.rng = rng or np.random.default_rng(0); self.mask_jaw = mask_jaw
        self.mean = None; self.record = record_candidates; self.trace = []

    def reset(self):
        self.mean = None; self.trace = []

    def _seed_population(self, m, agg, K, H):
        pop = []
        n_s = int(self.c["frac_snippets"] * K); n_g = int(self.c["frac_geometric"] * K)
        if self.archive is not None and self.archive.snippets:
            for _ in range(n_s):
                s = self.archive.snippets[int(self.rng.integers(len(self.archive.snippets)))]["actions"]
                a = np.concatenate([s, np.repeat(s[-1:], max(0, H - len(s)), 0)])[:H] if len(s) else np.zeros((H, 7))
                pop.append(np.clip(a + self.rng.normal(0, 0.15, a.shape), -1, 1))
        H_gen = self.gen.H; self.gen.H = H
        cands = self.gen.propose(m, agg, self.archive, n_g, dict(approach=0.5, tangential=0.15, radial=0.1, twist=0.1, sweep=0.1, retract=0.05))
        self.gen.H = H_gen
        pop += [c["actions"] for c in cands]
        return pop

    def cost(self, ro, R_goal, A):
        K, H = ro["disagreement"].shape
        Rg = R_goal.as_matrix()
        if self.c.get("risk_mode", "mean") == "cvar" and "cube_R_members" in ro:
            thm = goal_error_deg(ro["cube_R_members"], Rg)                                          # (M,K,H)
            Jm = stage_cost(thm, ro["cube_p_members"], self.c)                                       # (M,K)
            n_w = max(1, int(round(self.c["cvar_frac"] * Jm.shape[0])))
            J = np.sort(Jm, 0)[-n_w:].mean(0)
            J = J + self.c["w_a"] * (A ** 2).sum((1, 2)) / H + self.c["w_prox"] * np.linalg.norm(ro["tcp_p"][:, -1] - ro["cube_p"][:, -1], axis=1)
            J = J + self.c["w_U"] * ro["disagreement"].mean(1) / 0.1
            return J, goal_error_deg(ro["cube_R"], Rg)
        M = np.einsum("khij,ik->khjk", ro["cube_R"], Rg) if False else np.einsum("khji,jl->khil", ro["cube_R"], Rg)   # R^T R_goal
        tr = np.clip((M[..., 0, 0] + M[..., 1, 1] + M[..., 2, 2] - 1) / 2, -1, 1)
        th = np.degrees(np.arccos(tr))
        oob = (np.abs(ro["cube_p"][..., 0]) > 0.35) | (np.abs(ro["cube_p"][..., 1]) > 0.35)
        stage = self.c["w_R"] * th / 30.0 + self.c["w_p"] * oob
        k_best = stage.argmin(1)
        J = stage[np.arange(K), k_best]
        # hold: the error after the best step must not shoot back up (reach AND hold)
        tail = np.array([th[k, k_best[k]:].mean() for k in range(K)]) / 30.0
        J = J + self.c["hold_penalty"] * tail
        J = J + self.c["w_a"] * (A ** 2).sum((1, 2)) / H
        # approach shaping (goal-agnostic): predicted effector-object distance at the horizon end; breaks the tie when no candidate is
        # predicted to move the object (a 1.5 s horizon cannot cover the approach from the start pose)
        J = J + self.c["w_prox"] * np.linalg.norm(ro["tcp_p"][:, -1] - ro["cube_p"][:, -1], axis=1)
        risk = (ro["cube_p"][..., 2] > 0.12).any(1) | (ro["cube_p"][..., 2] < -0.02).any(1)
        J = J + self.c["w_risk"] * risk + self.c["w_U"] * ro["disagreement"].mean(1) / 0.1
        return J, th

    def plan(self, m, agg, modes, R_goal: R, eff_index=0):
        H, K, E = self.c["horizon"], self.c["candidates"], self.c["elites"]
        st = state_from_measure(m, agg, modes, self.g, self.step_geom, eff_index)
        if self.mean is None:
            mean = np.zeros((H, 7)); std = np.full((H, 7), self.c["sigma0"])
        else:
            mean = np.concatenate([self.mean[self.c["execute"]:], np.repeat(self.mean[-1:], self.c["execute"], 0)]); std = np.full((H, 7), self.c["sigma0"] * 0.6)
        seeds = self._seed_population(m, agg, K, H)
        if self.c["sigma0"] == 0.0:                       # play-proposal mode: the population is made of play proposals only
            while len(seeds) < K:
                more = self._seed_population(m, agg, K, H)
                if not more:
                    break
                seeds += more
            seeds = seeds[:K]
        best = None; rec = []
        for it in range(self.c["iterations"]):
            n_gauss = max(0, K - (len(seeds) if it == 0 else 0))
            A = np.clip(mean[None] + std[None] * self.rng.normal(size=(n_gauss, H, 7)), -1, 1) if n_gauss else np.zeros((0, H, 7))
            if it == 0 and seeds:
                A = np.concatenate([np.stack(seeds), A])
            if self.mask_jaw:
                A[..., 6] = 0.0
            ro = self.wm.rollout(st, A)
            J, th = self.cost(ro, R_goal, A)
            order = np.argsort(J); el = A[order[:E]]
            mean = el.mean(0); std = el.std(0) + 0.02
            if best is None or J[order[0]] < best[0]:
                best = (float(J[order[0]]), A[order[0]].copy(), th[order[0]].copy(), ro["cube_R"][order[0]].copy(), ro["cube_p"][order[0]].copy(), float(ro["disagreement"][order[0]].mean()))
            if self.record and it == self.c["iterations"] - 1:
                for k in order[:5]:
                    rec.append(dict(J=float(J[k]), th=th[k].tolist(), cube_p=ro["cube_p"][k].tolist(), tcp_p=ro["tcp_p"][k].tolist(), actions=A[k].tolist()))
        self.mean = best[1]
        if self.record:
            self.trace.append(dict(candidates=rec, selected=dict(J=best[0], th=best[2].tolist(), cube_p=best[4].tolist(), disagreement=best[5])))
        return best[1][: self.c["execute"]], dict(J=best[0], th_pred=best[2], disagreement=best[5], predicted_R=best[3])


class RandomCandidatePolicy:
    """Baseline: same proposal families, one candidate chosen uniformly at random, no model."""

    def __init__(self, generator, archive, rng, execute=2, horizon=15, mask_jaw=False):
        self.gen, self.archive, self.rng, self.E, self.H, self.mask_jaw = generator, archive, rng, execute, horizon, mask_jaw

    def reset(self):
        pass

    def plan(self, m, agg, modes, R_goal, eff_index=0):
        self.gen.H = self.H
        cands = self.gen.propose(m, agg, self.archive, 8, dict(approach=0.5, tangential=0.15, radial=0.1, twist=0.1, sweep=0.1, retract=0.05))
        if self.archive is not None and self.archive.snippets and self.rng.random() < 0.3:
            s = self.archive.snippets[int(self.rng.integers(len(self.archive.snippets)))]["actions"]
            a = np.concatenate([s, np.repeat(s[-1:], max(0, self.H - len(s)), 0)])[: self.H]
        elif cands:
            a = cands[int(self.rng.integers(len(cands)))]["actions"]
        else:
            a = np.zeros((self.H, 7), np.float32)
        a = np.array(a, np.float32)
        if self.mask_jaw:
            a[:, 6] = 0.0
        return a[: self.E], dict(J=np.nan, th_pred=None, disagreement=np.nan)


class StaticPolicy:
    def reset(self):
        pass

    def plan(self, m, agg, modes, R_goal, eff_index=0):
        return np.zeros((2, 7), np.float32), dict(J=np.nan, th_pred=None, disagreement=np.nan)


class SimOracleModel:
    """DIAGNOSTIC ONLY (never the headline method): the real simulator used as the 'model' inside CEM, to measure what the planner's
    proposals can physically achieve when prediction error is zero. Rolls each candidate out in the live env from a saved state
    and restores the state afterwards. Same rollout API as the ensemble (no disagreement)."""

    def __init__(self, env, obj):
        self.env, self.u, self.obj = env, env.unwrapped, obj; self.n_members = 1; self.edge = obj.size

    def rollout(self, state, actions):
        import torch
        from opportunistic_play.common import wxyz_to_R
        A = np.asarray(actions, np.float32); K, H, _ = A.shape
        saved = self.env.unwrapped.get_state_dict()
        cR = np.zeros((K, H, 3, 3)); cp = np.zeros((K, H, 3)); tp = np.zeros((K, H, 3)); contact = np.zeros((K, H))
        for k in range(K):
            self.env.unwrapped.set_state_dict(saved)
            for h in range(H):
                self.env.step(torch.as_tensor(A[k, h])[None]); m = self.u.measure()
                cR[k, h] = wxyz_to_R(m["q"]).as_matrix(); cp[k, h] = m["p"]; tp[k, h] = m["tcp_p"]; contact[k, h] = float(any(c["pair"] == "robot" for c in m["contacts"]))
        self.env.unwrapped.set_state_dict(saved)
        return dict(cube_R=cR, cube_p=cp, tcp_p=tp, disagreement=np.zeros((K, H)), disagreement_p=np.zeros((K, H)), contact_prob=contact, modes=np.zeros((K, H, 3), int))
