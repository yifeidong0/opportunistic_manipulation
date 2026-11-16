"""Phase 3.10 route-planning modes on top of planning/mpc38.Planner38 (the route planner of the Phase 3.9 anchor; nothing in mpc38 changes):
  * plan_routes_c  — the anchor's learned route choice (L2 depth-2 sequence cost, top-n shortlist, L1 closed-loop imagination), on a GIVEN
                     candidate pool, so that a shadow audit sees exactly the pool the controller chose from;
  * plan_routes_flat — matched flat planner (flat310): the same pool, every candidate scored by L1 closed-loop imagination only; no macro
                     model, no uncertainty gate (sigma = 0);
  * plan_routes_shadow — anchor choice unchanged, plus a PRIVILEGED same-state audit for diagnosis only: every candidate of the same pool is
                     executed in the simulator from the saved state with the deployed executor, then the state is restored (object, robot,
                     tool, velocities; restore checked in scripts/v310/restore310.py). The audit never influences the choice.
Selection rule everywhere as the anchor: minimise e38 + 30 x risk, e38 = terminal goal error in MPC36 units (deg + 600 x m)."""
from __future__ import annotations

import time

import numpy as np

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import contact_tokens
from opportunistic_play.planning.mpc38 import Planner38

FAIL = ("lost", "safety", "aborted", "timeout", "no_contact")


class Planner310(Planner38):
    primer = False

    def prime(self, saved):
        """Equalise PhysX's hidden per-contact solver state before a same-state rollout: restore, one zero-action control tick, restore again
        (run_primitive restores once more). Without it, a candidate's outcome depends on the previous rollout's contact cache (restore310)."""
        import torch
        if self.primer == "lift":
            # break every object contact for one tick (object 1 m above the table, at rest) so that PhysX drops the persistent contact pairs
            lifted = {k: ({kk: vv.clone() for kk, vv in v.items()} if isinstance(v, dict) else v) for k, v in saved.items()}; lifted["actors"]["cube"][..., 2] += 1.0; lifted["actors"]["cube"][..., 7:] = 0.0
            self.u.set_state_dict(lifted); self.u.agent.controller.reset(); self.env.step(torch.zeros(1, 7))
        else:
            self.u.set_state_dict(saved); self.u.agent.controller.reset(); self.env.step(torch.zeros(1, 7))
        self.u.set_state_dict(saved); self.u.agent.controller.reset()

    def _e38_of(self, es):
        errs = []
        for e in es:
            Rk = wxyz_to_R(e["m"]["q"]); com = np.asarray(e["m"]["p"]) + Rk.apply(self.com_b); eR, ep = self.goal.errors(com, Rk); errs.append(eR * self.goal.mask_R + 600.0 * ep * self.goal.mask_p)
        return float(np.mean(errs)), float(np.mean([e["endpoint"] in FAIL for e in es]))

    def pool(self, m, agg):
        m = dict(m, tokens=contact_tokens(agg, np.zeros(3, int))); return m, self._proposals(m)

    def plan_routes_c(self, m, cands, n_top=2):
        t0 = time.time()
        if not cands or self.l2 is None:
            return None, dict(choice="none", n_cands=len(cands))
        J2, ends1, P = self._l2_cost(m, cands); Jseq, second = self._l2_sequence(m, cands, J2, ends1); Jm = Jseq.mean(0); Js = Jseq.std(0); top = list(np.argsort(Jm)[:n_top])
        J1, risk1, ends_all = self._l1_cost(m, [cands[i] for i in top]); best = None; l1 = {}
        for j, i in enumerate(top):
            es = ends_all[j]
            if not es:
                continue
            e38, risk = self._e38_of(es); l1[int(i)] = [round(e38, 2), round(risk, 3)]
            if best is None or e38 + 30.0 * risk < best[0]:
                best = (e38 + 30.0 * risk, i, e38, risk, float(Js[i]), float(Jm[i]))
        if best is None:
            return None, dict(choice="none", n_cands=len(cands), Jm=np.round(Jm, 3).tolist(), top=[int(k) for k in top])
        _, i, e38, risk, sig, jm = best; uu, pr = cands[i]
        return pr, dict(choice=uu["family"], idx=int(i), e38=e38, risk=risk, sigma=sig, J_seq=jm, n_cands=len(cands), prep=bool(jm < J2.mean(0)[i] - 1e-6), Jm=np.round(Jm, 3).tolist(), Js=np.round(Js, 3).tolist(), top=[int(k) for k in top], l1_top=l1, families=[c[0]["family"] for c in cands], plan_s=round(time.time() - t0, 2))

    def plan_routes_flat(self, m, cands):
        t0 = time.time()
        if not cands:
            return None, dict(choice="none", n_cands=0)
        _, _, ends_all = self._l1_cost(m, cands); best = None; l1 = []
        for i, es in enumerate(ends_all):
            if not es:
                l1.append(None); continue
            e38, risk = self._e38_of(es); l1.append([round(e38, 2), round(risk, 3)])
            if best is None or e38 + 30.0 * risk < best[0]:
                best = (e38 + 30.0 * risk, i, e38, risk)
        if best is None:
            return None, dict(choice="none", n_cands=len(cands), l1_all=l1)
        _, i, e38, risk = best; uu, pr = cands[i]
        return pr, dict(choice=uu["family"], idx=int(i), e38=e38, risk=risk, sigma=0.0, n_cands=len(cands), l1_all=l1, families=[c[0]["family"] for c in cands], plan_s=round(time.time() - t0, 2))

    def audit(self, cands):
        """PRIVILEGED: measured outcome of every candidate from the current state (deployed executor), state restored afterwards. Row = [family,
        endpoint, e38, settled tilt of the support direction (deg; >= 45 = support-face change), charged ticks] or None (entry failure)."""
        from opportunistic_play.phase38.exec38 import run_primitive
        saved = self.u.get_state_dict(); outs = []
        for uu, pr in cands:
            if self.primer:
                self.prime(saved)
            rec, _, _ = run_primitive(self.env, self.u, self.g, self.obj, self.bx, uu, saved, log=False)
            if rec["endpoint"] == "entry_fail":
                outs.append(None); continue
            R2 = wxyz_to_R(rec["graph"]["q2"]); com2 = np.asarray(rec["graph"]["p2"]) + R2.apply(self.com_b); eR, ep = self.goal.errors(com2, R2)
            outs.append([uu["family"], rec["endpoint"], round(float(eR * self.goal.mask_R + 600.0 * ep * self.goal.mask_p), 2), round(float(rec["effect"]["tilt_settled"]), 1), int(rec["charged"])])
        self.u.set_state_dict(saved); self.u.agent.controller.reset(); return outs

    def plan_routes_oracle_c(self, m, cands):
        """oracle310 (PRIVILEGED same-pool ranking): the anchor's pool, every candidate executed from the saved state, choice by measured e38 + 30 x risk."""
        from opportunistic_play.phase38.exec38 import run_primitive
        from opportunistic_play.phase38.prims38 import Prim38
        t0 = time.time()
        if not cands:
            return None, dict(choice="none", n_cands=0)
        outs = self.audit(cands); best = None
        for i, o in enumerate(outs):
            if o is None:
                continue
            sc = o[2] + 30.0 * float(o[1] in FAIL)
            if best is None or sc < best[0]:
                best = (sc, i, o[2], float(o[1] in FAIL))
        if best is None:
            return None, dict(choice="none", n_cands=len(cands), oracle=outs)
        _, i, e38, risk = best; uu, _ = cands[i]; pr = Prim38(uu, self.g, self.obj, self.bx); pr.prepare(self.u.measure())
        return pr, dict(choice=uu["family"], idx=int(i), e38=e38, risk=risk, sigma=0.0, n_cands=len(cands), oracle=outs, families=[c[0]["family"] for c in cands], plan_s=round(time.time() - t0, 2))
