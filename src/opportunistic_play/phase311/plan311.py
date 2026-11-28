"""Phase 3.11 route planner (BA-H2MPC high level; CLAUDE_INSTRUCTIONS_311 §10) on top of phase310/plan310.Planner310 (the Phase 3.9/3.10
anchor's route step; nothing there changes):
  pool       measured-state proposals: the anchor's per-family quota pool ('old') plus, for pool='new', direction-diverse table pivots, eccentric
             yaw pushes, contact-closed yaw arcs and (edge=True) transport to the edge and the table-edge flip v5.1 (yaw alignment + transport +
             lift; one per support-polygon edge direction), each entry/IK-walk filtered (= the G1-confirmation pool new2, prims311b);
  L2         Macro311 (u_vec311) or Macro38 for old-pool arms: depth-2 sequences, second-level proposals drawn from the composed predicted
             state with the same family set (so a second tip / yaw arc / edge flip can follow a first tip in the search);
  L1         closed-loop imagination of the shortlisted candidates with their own executors (exec311.make_prim; edge flips imagined for up to
             420 ticks, others 160);
  oracle     PRIVILEGED same-pool measured outcomes (Simulator-H), executed with exec311.run_prim_full from the saved state.
Selection rule: as the anchor (min e38 + 30 x risk on the L1 shortlist); the hybrid gate (use the route if e38 + margin < MPC36's predicted
error and the L2 spread <= sigma_max) stays in the controller."""
from __future__ import annotations

import time

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import R_to_wxyz, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX, contact_tokens
from opportunistic_play.models.wm28 import OUT
from opportunistic_play.phase310.plan310 import FAIL, Planner310
from opportunistic_play.phase311.exec311 import make_prim, run_prim_full, u_vec311
from opportunistic_play.phase38.imagine38 import measure_from_state
from opportunistic_play.phase38.prims38 import propose, step_dir
from opportunistic_play.planning.mpc38 import QUOTA

H_FAM = dict(eflip=420, eflip5=760)


@torch.no_grad()
def imagine311(wm, m0, step_geom, u, geom, obj, bx, u_env, H=160):
    """imagine38.imagine with the v311 executor of u's family (one copy per ensemble member, each fed by its own predicted state)."""
    wm.net.eval(); d = wm.dev; M = wm.n_members; st = wm.state_from_measure(m0, step_geom); s = {k: v[None].expand(M, *v.shape).clone() for k, v in st.items()}
    com_b = np.asarray(wm.O["com"][int(st["oid"])], float); T_GT = np.asarray(m0["T_GT"], float); prims = []; why = None
    for k in range(M):
        pr = make_prim(u, geom, obj, bx, u_env); ok, why = pr.prepare(m0); prims.append(pr if ok else None)
    if all(p is None for p in prims):
        return None, dict(why=why)
    pc = np.zeros((M, 3)); pf = np.zeros(M); done = [p is None for p in prims]; ends = [None] * M; m_k = [m0] * M; agg_k = [None] * M; z = dict(active=np.zeros(3, bool), J=np.zeros(3), x_w=np.full((3, 3), np.nan), n_w=np.full((3, 3), np.nan), v_rel_t=np.zeros(3)); h = 0
    for h in range(H):
        acts = np.zeros((M, 7), np.float32)
        for k, pr in enumerate(prims):
            if pr is None or done[k]:
                continue
            a, info = pr.step(m_k[k], agg_k[k] if h > 0 else z)
            if pr.done:
                done[k] = True; ends[k] = dict(info, m=m_k[k]); continue
            acts[k] = a
        if all(done):
            break
        s, y = wm.step_members(s, torch.as_tensor(acts, device=d), hard=True); pc = torch.sigmoid(y[:, OUT["contact"][0]:OUT["contact"][1]]).cpu().numpy(); pf = y[:, OUT["force"][0]].cpu().numpy()
        for k, pr in enumerate(prims):
            if pr is None or done[k]:
                continue
            if not hasattr(pr, "fp_tcp"):
                pr.fp_tcp = np.zeros(3); pr.a_w = np.array([0.0, 0.0, 1.0])
            m_k[k], agg_k[k] = measure_from_state(s, k, com_b, T_GT, pr, pc, pf, m0)
    for k, pr in enumerate(prims):
        if pr is not None and not done[k]:
            pr._finish("timeout", "imagine_H"); ends[k] = dict(pr.info(), m=m_k[k])
    return ends, dict(H=h + 1)


class Planner311(Planner310):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw); self.pool_kind = self.c.get("pool", "new"); self.edge_on = bool(self.c.get("edge", True)); self.prng = np.random.default_rng(int(self.c.get("pool_seed", 311)))
        from opportunistic_play.phase311.macro311 import Macro311
        self.l2_311 = isinstance(self.l2, Macro311); self.pool_stats = []

    # ---------------------------------------------------------------- pool
    def _new_props(self, m):
        from opportunistic_play.phase311 import prims311 as P, prims311b as P2
        out = []; st = {}
        fns = [("dirpiv", P.dir_pivots), ("yaw", P.yaw_pushes), ("yawarc", P.yaw_arcs)] + ([("to_edge", P2.to_edge), ("eflip5", P2.eflip5s)] if self.edge_on else [])
        for name, fn in fns:
            c, r = fn(m, self.g, self.obj, self.bx, self.u, self.prng)
            if name == "yawarc":                                                 # execute with the frozen v2 executor (yaw arc v1b, exec311), as collection and the oracles do
                c2 = []
                for uu, _ in c:
                    pr = make_prim(uu, self.g, self.obj, self.bx, self.u); ok, why = pr.prepare(m)
                    if ok:
                        c2.append((uu, pr))
                c = c2
            out += c; st[name] = len(c)
        return out, st

    def pool(self, m, agg):
        m = dict(m, tokens=contact_tokens(agg, np.zeros(3, int))); old = [(dict(uu, tag="old"), pr) for uu, pr in self._proposals(m)]; st = dict(old=len(old))
        if self.pool_kind == "new":
            new, s2 = self._new_props(m); st.update(s2); old += new
        self.pool_stats.append(st); return m, old

    # ---------------------------------------------------------------- L2 rows
    def _x_row(self, m, uu):
        if not self.l2_311:
            return super()._x_row(m, uu)
        # the first 135 columns (state, contacts, T_GT, fixture) do not depend on the primitive: build them with a neutral placeholder for every family
        x = super()._x_row(m, dict(family="slide", s=[0, 0, 0], a=[0, 0, 0], d=[0, 0, 0], psi=0.0, delta=0.0, ms=0.5, Phi=0.0, L=0.0))
        return np.concatenate([x[:135], u_vec311(uu)]).astype(np.float32)

    def _second_props(self, m2):
        """Second-level proposals at a composed predicted state: the anchor's families (goal-direction biased, as Planner38) plus, for the new
        pool, two direction-diverse pivots, a yaw arc per sign and an edge flip."""
        sd, gap = step_dir(self.obj, wxyz_to_R(m2["q"]), m2["p"], self.bx); c2 = []; d_fall, d_pos, _, _ = self._goal_dirs(m2)
        for fam in QUOTA:
            if fam == "hpivot" and (sd is None or gap > 0.008):
                continue
            if fam == "seat":
                continue
            dw = d_fall if fam in ("tpivot", "hpivot", "poke") else (d_pos if d_pos is not None else d_fall)
            if dw is None and fam != "slide":
                continue
            c2 += [(uu, None) for uu in propose(fam, m2, self.g, self.obj, self.bx, self.rng, n=max(1, self.c["n_second"] // 2), d_w=dw)]
        if self.pool_kind == "new":
            from opportunistic_play.phase311.yaw311 import propose_yawarc
            th0 = float(self.prng.uniform(0, 2 * np.pi))
            for k in range(2):
                th = th0 + np.pi * k; c2 += [(dict(uu, tag="dirpiv"), None) for uu in propose("tpivot", m2, self.g, self.obj, self.bx, self.prng, n=1, d_w=np.array([np.cos(th), np.sin(th), 0.0]))]
            c2 += [(uu, None) for uu in propose_yawarc(m2, self.g, self.obj, self.bx, self.prng, per_sign=1)]
            if self.edge_on:
                from opportunistic_play.phase311.edge311 import propose_eflip5
                c2 += [(uu, None) for uu in propose_eflip5(m2, self.g, self.obj, self.bx, self.prng, max_n=2)]
        return c2

    def _l2_sequence(self, m, cands, J1, ends1):
        M, n = J1.shape; Jm = J1.mean(0); order = list(np.argsort(Jm)[:self.c["n_first"]])
        fams = sorted({uu["family"] + ":" + uu.get("tag", "") for uu, _ in cands})
        for fam in fams:
            ii = [i for i in range(n) if cands[i][0]["family"] + ":" + cands[i][0].get("tag", "") == fam]
            if ii and not any(i in order for i in ii):
                order.append(min(ii, key=lambda i: Jm[i]))
        Jseq = J1.copy(); second = {}
        for i in order:
            best = J1[:, i].copy(); sec = []
            for k in range(M):
                m2, ik_ok = self._compose_m(m, cands[i][0], ends1[i][k]); c2 = self._second_props(m2)
                if not c2:
                    continue
                X2 = np.stack([self._x_row(m2, uu) for uu, _ in c2]); P2 = self.l2.predict(X2, np.repeat(self.oid, len(X2)), np.repeat(self.tid, len(X2))); Rc2 = wxyz_to_R(m2["q"]); p02 = np.asarray(m2["p"], float); Jk = []
                for j in range(len(c2)):
                    mu = P2["mu"][k, j]; R3 = Rc2 * R.from_rotvec(mu[6:9]); p3 = p02 + Rc2.apply(mu[9:12]); ep = P2["ep"][k, j]; risk = float(ep[2] + ep[4] + ep[5] + ep[6] + 0.5 * ep[7])
                    Jk.append(self._err(p3 + R3.apply(self.com_b), R3) + self.c["w_time"] * (np.expm1(ends1[i][k]["mu"][24]) + np.expm1(mu[24])) / 100.0 + self.c["w_risk"] * (risk + float(ends1[i][k]["ep"][2] + ends1[i][k]["ep"][4] + ends1[i][k]["ep"][5] + ends1[i][k]["ep"][6])) + (0.0 if ik_ok else 0.5))
                jb = int(np.argmin(Jk)); best[k] = min(best[k], Jk[jb]); sec.append(dict(member=k, family=c2[jb][0]["family"], tag=c2[jb][0].get("tag"), J=float(Jk[jb]), ik_ok=ik_ok))
            Jseq[:, i] = best; second[i] = sec
        return Jseq, second

    # ---------------------------------------------------------------- L1 imagination with the family's own executor
    def _l1_cost(self, m, cands, depth2=False):
        J = np.full(len(cands), np.inf); risk = np.zeros(len(cands)); ends_all = []
        for i, (uu, pr) in enumerate(cands):
            ends, info = imagine311(self.wm, m, self.sg, uu, self.g, self.obj, self.bx, self.u, H=H_FAM.get(uu["family"], self.c["H"]))
            if ends is None:
                ends_all.append(None); continue
            es = [e for e in ends if e is not None]; errs = []; rk = []
            for e in es:
                Rk = wxyz_to_R(e["m"]["q"]); com = np.asarray(e["m"]["p"]) + Rk.apply(self.com_b); errs.append(self._err(com, Rk) + self.c["w_time"] * e["t"] / 100.0); rk.append(float(e["endpoint"] in FAIL))
            J[i] = float(np.mean(errs)) + self.c["w_risk"] * float(np.mean(rk)) + self.c["w_spread"] * float(np.std(errs)); risk[i] = float(np.mean(rk)); ends_all.append(es)
        return J, risk, ends_all

    # ---------------------------------------------------------------- flat comparator (Flat-G2): L1 only, uncertainty gate kept
    def plan_routes_flat(self, m, cands):
        """Every candidate scored by L1 closed-loop imagination (no L2); selection as the anchor (min e38 + 30 x risk). Unlike Phase 3.10's
        flat310, the uncertainty gate is NOT disabled: sigma = the L1 members' spread of the chosen candidate's normalised terminal error
        (the same units as the L2 sequence-cost spread the hierarchical arms are gated on)."""
        t0 = time.time()
        if not cands:
            return None, dict(choice="none", n_cands=0)
        J1, risk1, ends_all = self._l1_cost(m, cands); best = None; l1 = []
        for i, es in enumerate(ends_all):
            if not es:
                l1.append(None); continue
            e38, risk = self._e38_of(es); errs = [self._err(np.asarray(e["m"]["p"]) + wxyz_to_R(e["m"]["q"]).apply(self.com_b), wxyz_to_R(e["m"]["q"])) for e in es]; sig = float(np.std(errs)); l1.append([round(e38, 2), round(risk, 3), round(sig, 3)])
            if best is None or e38 + 30.0 * risk < best[0]:
                best = (e38 + 30.0 * risk, i, e38, risk, sig)
        if best is None:
            return None, dict(choice="none", n_cands=len(cands), l1_all=l1)
        _, i, e38, risk, sig = best; uu, pr = cands[i]
        return pr, dict(choice=uu["family"], tag=uu.get("tag"), idx=int(i), e38=e38, risk=risk, sigma=sig, n_cands=len(cands), l1_all=l1, families=[c[0]["family"] for c in cands], plan_s=round(time.time() - t0, 2))

    # ---------------------------------------------------------------- PRIVILEGED same-pool oracle with the v311 executors
    def audit(self, cands):
        saved = self.u.get_state_dict(); outs = []
        for uu, pr in cands:
            if self.primer:
                self.prime(saved)
            rec, _, _ = run_prim_full(self.env, self.u, self.g, self.obj, self.bx, uu, saved, log=False)
            if rec["endpoint"] == "entry_fail":
                outs.append(None); continue
            R2 = wxyz_to_R(rec["graph"]["q2"]); com2 = np.asarray(rec["graph"]["p2"]) + R2.apply(self.com_b); eR, ep = self.goal.errors(com2, R2)
            outs.append([uu["family"], rec["endpoint"], round(float(eR * self.goal.mask_R + 600.0 * ep * self.goal.mask_p), 2), round(float(rec["effect"]["tilt_settled"]), 1), int(rec["charged"])])
        self.u.set_state_dict(saved); self.u.agent.controller.reset(); return outs

    def plan_routes_oracle_c(self, m, cands):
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
        _, i, e38, risk = best; uu, _ = cands[i]; pr = make_prim(uu, self.g, self.obj, self.bx, self.u); pr.prepare(self.u.measure())
        return pr, dict(choice=uu["family"], tag=uu.get("tag"), idx=int(i), e38=e38, risk=risk, sigma=0.0, n_cands=len(cands), oracle=outs, families=[c[0]["family"] for c in cands], plan_s=round(time.time() - t0, 2))
