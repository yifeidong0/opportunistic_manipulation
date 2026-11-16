"""Phase 3.8 hierarchical MPC over the v38 primitive library.
High level (ours38): route-balanced proposals (direct table pivot / seat-then-high-edge pivot / poke / slide / stop) with a per-family quota,
scored by the geometry-conditioned macro model L2-38 as a depth-2 contact-primitive sequence: member k's predicted endpoint of the first
primitive is composed into a predicted start state (object pose, velocities, TCP pose, contact flags recomputed from the prediction, joints by
IK reconstruction, failures recorded) from which second-level proposals are drawn and scored by the same member (particles keep their member
identity; no mean collapse). Sequence cost = terminal goal error + duration + loss / abort risk along milestones + calibrated spread; a
preparation primitive may win although its immediate goal error is poor. Low level: L1 closed-loop imagination (imagine38) re-scores the
shortlisted first primitives and three parameter variants; the chosen primitive is executed closed-loop to its event termination, then the planner
re-plans from measurements. Matched comparators share proposals, executor, filters, staging and L1: flat38 = L1 single-primitive cost only;
longflat38 = L1 two-primitive imagination (second proposals from the member-mean imagined endpoint) at the same candidate budget."""
from __future__ import annotations

import time

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import R_to_wxyz, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX, contact_tokens
from opportunistic_play.phase38.exec38 import kin_walk
from opportunistic_play.phase38.imagine38 import endpoint_summary, imagine
from opportunistic_play.phase38.prims38 import PRIMS38_SHA, Prim38, propose, step_dir, u_vec

PI = PAIR_IDX
QUOTA = dict(tpivot=6, hpivot=4, seat=3, poke=3, slide=4)
DEFAULT = dict(w_time=0.1, w_risk=1.0, w_spread=0.3, w_l1=1.0, w_l2=1.0, n_first=6, n_second=4, variants=2, H=160, max_cands=24, tol_hold=0.8, w_edge=0.0, edge_margin=0.08)


def _unit(v):
    v = np.asarray(v, float); n = np.linalg.norm(v); return v / n if n > 1e-9 else v


class Planner38:
    def __init__(self, env, u, geom, obj, bx, goal, wm, l2, feat, mode, cfg=None, rng=None, split_entry=None):
        self.env, self.u, self.g, self.obj, self.bx, self.goal, self.wm, self.l2, self.feat, self.mode = env, u, geom, obj, bx, goal, wm, l2, feat, mode
        self.c = dict(DEFAULT, **(cfg or {})); self.rng = rng or np.random.default_rng(0); self.com_b = np.asarray(obj.hull.center_mass, float); self.sg = u.fixture_geometry() if hasattr(u, "fixture_geometry") else None
        self.trace = []; self.n_decisions = 0; self.ik_fail = 0; self.ik_checks = 0; self.plan_s = []; self.stats = dict(ends={}, log=[]); self.p_keep = None; self.R_keep = None; self.dpm = None
        if self.feat is not None:
            if obj.name not in self.feat.wm.obj_ids:
                self.feat.wm.add_object(obj.name, obj)
            self.feat.wm.add_tool(u.tool_id); self.feat.wm._stack(); self.oid = np.array([self.feat.wm.obj_ids[obj.name]]); self.tid = np.array([self.feat.wm.tool_ids[u.tool_id]])

    def set_goal(self, goal):
        self.goal = goal

    # ------------------------------------------------------------------ goal geometry
    def _goal_dirs(self, m):
        Rc = wxyz_to_R(m["q"]); com = np.asarray(m["p"], float) + Rc.apply(self.com_b); d_fall = None; d_pos = None
        self.yaw_sign = 0.0
        if self.goal.R is not None and self.goal.mask_R:
            rv = (self.goal.R * Rc.inv()).as_rotvec(); uh = np.array([rv[0], rv[1], 0.0])
            if np.linalg.norm(uh) > 0.2:
                d_fall = _unit(np.cross(_unit(uh), [0, 0, 1.0]))
            if abs(rv[2]) > 0.15:
                self.yaw_sign = float(np.sign(rv[2]))                                       # residual yaw: pushes tangential to the COM give the torque about z
        if self.goal.p is not None and self.goal.mask_p:
            dp = np.asarray(self.goal.p, float)[:2] - com[:2]
            if np.linalg.norm(dp) > 0.01:
                d_pos = _unit([dp[0], dp[1], 0.0])
        return d_fall, d_pos, com, Rc

    def _err(self, com, Rc):
        eR, ep = self.goal.errors(com, Rc); return float(eR / max(self.goal.tol_deg, 1e-3) * self.goal.mask_R + ep / max(self.goal.tol_m, 1e-3) * self.goal.mask_p) + self._edge(com)

    def _edge(self, com):
        """Physical workspace risk (as MPC36's scene-edge term, applied to the predicted object position): penalty when the predicted COM lies within edge_margin of the object-loss boundary (|x|, |y| = 0.42 m)."""
        if self.c["w_edge"] <= 0.0:
            return 0.0
        d = 0.42 - float(np.max(np.abs(np.asarray(com, float)[:2]))); return self.c["w_edge"] * max(0.0, (self.c["edge_margin"] - d) / self.c["edge_margin"])

    # ------------------------------------------------------------------ proposals with a per-family quota
    def _proposals(self, m):
        d_fall, d_pos, com, Rc = self._goal_dirs(m); sd, gap = step_dir(self.obj, Rc, m["p"], self.bx); out = []
        for fam, n in QUOTA.items():
            if fam == "hpivot" and (sd is None or gap > 0.008):
                continue
            if fam == "seat" and (sd is None or gap > 0.2 or gap <= 0.004 or d_fall is None):
                continue
            if fam in ("tpivot", "hpivot", "poke") and d_fall is None and self.goal.mask_R and not self.goal.mask_p:
                continue
            dw = d_fall if fam in ("tpivot", "hpivot", "poke") else (d_pos if d_pos is not None else d_fall)
            # quota_mult (added 2026-11-16 for the Phase 3.10 post-hoc pool-coverage arm; default 1.0 keeps the same counts and RNG draws)
            n_ = int(round((n + (4 if fam in ("slide", "poke") and d_fall is None else 0)) * float(self.c.get("quota_mult", 1.0))))
            for uu in propose(fam, m, self.g, self.obj, self.bx, self.rng, n=n_, d_w=dw):
                if fam in ("slide", "poke") and self.yaw_sign != 0.0 and (d_pos is None or self.rng.random() < 0.5):
                    uu = self._yaw_push(uu, m, com, Rc)                                        # yaw goals: tangential push with a lever arm about the vertical through the COM
                pr = Prim38(uu, self.g, self.obj, self.bx); ok, why = pr.prepare(m)
                if ok and kin_walk(self.u, pr.wps, m):
                    out.append((uu, pr))
            if len(out) >= self.c["max_cands"]:
                break
        return out

    def _yaw_push(self, uu, m, com, Rc):
        s_w = Rc.apply(np.asarray(uu["s"], float)) + np.asarray(m["p"], float); r = s_w - com; r[2] = 0.0
        if np.linalg.norm(r) < 0.015:
            return uu
        d = _unit(np.cross([0, 0, 1.0], _unit(r))) * self.yaw_sign; a_w = Rc.apply(np.asarray(uu["a"], float))
        if a_w @ d < 0.0:                                                                  # the approach must push along the tangent, not against it: mirror the contact point through the COM
            return uu
        return dict(uu, d=Rc.inv().apply(_unit(0.8 * d + 0.2 * np.array([a_w[0], a_w[1], 0.0]))))

    # ------------------------------------------------------------------ L2 scoring (per member) and composition
    def _x_row(self, m, uu):
        """seg38 feature row (157) from a measurement and primitive parameters."""
        Rc = wxyz_to_R(m["q"]); p0 = np.asarray(m["p"], float); Rt = wxyz_to_R(m["tcp_q"]); Rtl = wxyz_to_R(m["tool_q"]); tok = np.asarray(m.get("tokens", np.zeros((3, 17), np.float32))).reshape(-1); fx = self.bx[:1]
        fxv = np.concatenate([np.asarray(fx[0]["center"]) - p0, fx[0]["half"], [np.sin(fx[0].get("yaw", 0.0)), np.cos(fx[0].get("yaw", 0.0)), 1.0]]) if fx else np.zeros(9)
        return np.concatenate([Rc.as_matrix().ravel(), [p0[2]], m["v"], m["w"], np.asarray(m["tcp_p"]) - p0, Rt.as_matrix().ravel(), m["tcp_v"], m["tcp_w"], np.asarray(m["tool_p"]) - p0, Rtl.as_matrix().ravel(), np.pad(np.asarray(m["qpos"], float)[:13], (0, max(0, 13 - len(np.asarray(m["qpos"])[:13])))), tok, np.asarray(m["T_GT"], float).reshape(16), fxv, u_vec(uu)]).astype(np.float32)

    def _l2_cost(self, m, cands):
        """Returns per-candidate (M,) costs, endpoints and predictions."""
        X = np.stack([self._x_row(m, uu) for uu, _ in cands]); P = self.l2.predict(X, np.repeat(self.oid, len(X)), np.repeat(self.tid, len(X))); M = P["mu"].shape[0]; Rc = wxyz_to_R(m["q"]); p0 = np.asarray(m["p"], float); J = np.zeros((M, len(cands))); ends = []
        for i in range(len(cands)):
            e_i = []
            for k in range(M):
                mu = P["mu"][k, i]; R2 = Rc * R.from_rotvec(mu[6:9]); p2 = p0 + Rc.apply(mu[9:12]); com2 = p2 + R2.apply(self.com_b); ep = P["ep"][k, i]; risk = float(ep[2] + ep[4] + ep[5] + ep[6] + 0.5 * ep[7])
                J[k, i] = self._err(com2, R2) + self.c["w_time"] * np.expm1(mu[24]) / 100.0 + self.c["w_risk"] * risk; e_i.append(dict(R=R2, p=p2, mu=mu, fl=P["fl"][k, i], ep=ep))
            ends.append(e_i)
        return J, ends, P

    def _compose_m(self, m, uu, e):
        """Predicted start measurement after primitive uu ended at member endpoint e (object pose, velocities, TCP pose, contact flags; joints by IK)."""
        Rc = wxyz_to_R(m["q"]); p0 = np.asarray(m["p"], float); mu = e["mu"]; Rt0 = wxyz_to_R(m["tcp_q"]); tcp = np.asarray(m["tcp_p"], float) + Rc.apply(mu[12:15]); Rt = Rt0 * R.from_rotvec(mu[15:18]); T_GT = np.asarray(m["T_GT"], float)
        T_WG = np.eye(4); T_WG[:3, :3] = Rt.as_matrix(); T_WG[:3, 3] = tcp; T_WT = T_WG @ T_GT; fl = e["fl"]; tok = np.zeros((3, 17), np.float32); tok[0, 0] = float(fl[2] > 0.5); tok[1, 0] = float(fl[4] > 0.5); tok[2, 0] = float(fl[3] > 0.5)
        self.ik_checks += 1; q, ok = self.u.ik_arm(T_WG, q_init=np.asarray(m["qpos"], float)[:7])
        if not ok:
            self.ik_fail += 1; q = np.asarray(m["qpos"], float)[:7]
        qpos = np.concatenate([q, np.asarray(m["qpos"], float)[7:]]) if len(np.asarray(m["qpos"])) > 7 else q
        return dict(p=p0 + Rc.apply(mu[9:12]), q=R_to_wxyz(e["R"]), v=Rc.apply(mu[18:21]), w=Rc.apply(mu[21:24]), tcp_p=tcp, tcp_q=R_to_wxyz(Rt), tcp_v=np.zeros(3), tcp_w=np.zeros(3), tool_p=T_WT[:3, 3], tool_q=R_to_wxyz(R.from_matrix(T_WT[:3, :3])), qpos=qpos, T_GT=T_GT, tokens=tok, jaw_cmd=m.get("jaw_cmd", 1.0), contacts=[]), bool(ok)

    def _l2_sequence(self, m, cands, J1, ends1):
        """Depth-2: for the n_first best first primitives (quota: at least the best of every family), second-level proposals from every member's composed state, scored by that member. Returns (M, n) sequence costs (min over second choices, incl. 'stop after first')."""
        M, n = J1.shape; Jm = J1.mean(0); order = list(np.argsort(Jm)[:self.c["n_first"]])
        for fam in QUOTA:
            ii = [i for i in range(n) if cands[i][0]["family"] == fam]
            if ii and not any(i in order for i in ii):
                order.append(min(ii, key=lambda i: Jm[i]))
        Jseq = J1.copy(); second = {}
        for i in order:
            best = J1[:, i].copy(); sec = []
            for k in range(M):
                m2, ik_ok = self._compose_m(m, cands[i][0], ends1[i][k]); sd, gap = step_dir(self.obj, wxyz_to_R(m2["q"]), m2["p"], self.bx); c2 = []
                for fam in QUOTA:
                    if fam == "hpivot" and (sd is None or gap > 0.008):
                        continue
                    if fam == "seat":
                        continue
                    d_fall, d_pos, _, _ = self._goal_dirs(m2); dw = d_fall if fam in ("tpivot", "hpivot", "poke") else (d_pos if d_pos is not None else d_fall)
                    if dw is None and fam != "slide":
                        continue
                    c2 += [(uu, None) for uu in propose(fam, m2, self.g, self.obj, self.bx, self.rng, n=max(1, self.c["n_second"] // 2), d_w=dw)]
                if not c2:
                    continue
                X2 = np.stack([self._x_row(m2, uu) for uu, _ in c2]); P2 = self.l2.predict(X2, np.repeat(self.oid, len(X2)), np.repeat(self.tid, len(X2))); Rc2 = wxyz_to_R(m2["q"]); p02 = np.asarray(m2["p"], float); Jk = []
                for j in range(len(c2)):
                    mu = P2["mu"][k, j]; R3 = Rc2 * R.from_rotvec(mu[6:9]); p3 = p02 + Rc2.apply(mu[9:12]); ep = P2["ep"][k, j]; risk = float(ep[2] + ep[4] + ep[5] + ep[6] + 0.5 * ep[7])
                    Jk.append(self._err(p3 + R3.apply(self.com_b), R3) + self.c["w_time"] * (np.expm1(ends1[i][k]["mu"][24]) + np.expm1(mu[24])) / 100.0 + self.c["w_risk"] * (risk + float(ends1[i][k]["ep"][2] + ends1[i][k]["ep"][4] + ends1[i][k]["ep"][5] + ends1[i][k]["ep"][6])) + (0.0 if ik_ok else 0.5))
                jb = int(np.argmin(Jk)); best[k] = min(best[k], Jk[jb]); sec.append(dict(member=k, family=c2[jb][0]["family"], J=float(Jk[jb]), ik_ok=ik_ok))
            Jseq[:, i] = best; second[i] = sec
        return Jseq, second

    # ------------------------------------------------------------------ L1 scoring
    def _l1_cost(self, m, cands, depth2=False):
        J = np.full(len(cands), np.inf); risk = np.zeros(len(cands)); ends_all = []
        for i, (uu, pr) in enumerate(cands):
            ends, info = imagine(self.wm, m, self.sg, uu, self.g, self.obj, self.bx, H=self.c["H"])
            if ends is None:
                ends_all.append(None); continue
            es = [e for e in ends if e is not None]; errs = []; rk = []
            for e in es:
                Rk = wxyz_to_R(e["m"]["q"]); com = np.asarray(e["m"]["p"]) + Rk.apply(self.com_b); errs.append(self._err(com, Rk) + self.c["w_time"] * e["t"] / 100.0); rk.append(float(e["endpoint"] in ("lost", "safety", "aborted", "timeout", "no_contact")))
            J[i] = float(np.mean(errs)) + self.c["w_risk"] * float(np.mean(rk)) + self.c["w_spread"] * float(np.std(errs)); risk[i] = float(np.mean(rk)); ends_all.append(es)
            if depth2 and es:
                e0 = es[int(np.argsort(errs)[len(errs) // 2])]["m"]; d_fall, d_pos, _, _ = self._goal_dirs(e0); c2 = []
                for fam in ("tpivot", "poke", "slide"):
                    dw = d_fall if fam != "slide" else (d_pos if d_pos is not None else d_fall)
                    if dw is None and fam != "slide":
                        continue
                    c2 += propose(fam, e0, self.g, self.obj, self.bx, self.rng, n=1, d_w=dw)
                for uu2 in c2[: self.c["n_second"]]:
                    ends2, _ = imagine(self.wm, e0, self.sg, uu2, self.g, self.obj, self.bx, H=self.c["H"])
                    if ends2 is None:
                        continue
                    e2 = [e for e in ends2 if e is not None]; er2 = [self._err(np.asarray(e["m"]["p"]) + wxyz_to_R(e["m"]["q"]).apply(self.com_b), wxyz_to_R(e["m"]["q"])) + self.c["w_time"] * (e["t"] + np.mean([x["t"] for x in es])) / 100.0 for e in e2]
                    if er2:
                        J[i] = min(J[i], float(np.mean(er2)) + self.c["w_risk"] * (risk[i] + float(np.mean([e["endpoint"] in ("lost", "safety", "aborted", "timeout", "no_contact") for e in e2]))))
        return J, risk, ends_all

    # ------------------------------------------------------------------ decision
    def plan(self, m, agg):
        t0 = time.time(); self.n_decisions += 1; Rc = wxyz_to_R(m["q"]); com = np.asarray(m["p"], float) + Rc.apply(self.com_b); m = dict(m, tokens=contact_tokens(agg, np.zeros(3, int)))
        if self._err(com, Rc) <= self.c["tol_hold"]:
            self.trace.append(dict(dec=self.n_decisions, choice="hold")); return None, dict(choice="hold")
        cands = self._proposals(m)
        if not cands:
            self.trace.append(dict(dec=self.n_decisions, choice="none")); return None, dict(choice="none")
        rec = dict(dec=self.n_decisions, n_cands=len(cands), families=[uu["family"] for uu, _ in cands]); J = None
        if self.mode == "ours38":
            J2, ends1, P = self._l2_cost(m, cands); Jseq, second = self._l2_sequence(m, cands, J2, ends1); Jm = Jseq.mean(0) + self.c["w_spread"] * Jseq.std(0)
            top = list(np.argsort(Jm)[: self.c["n_first"]]); sub = [cands[i] for i in top]
            # parameter variants of the shortlisted first primitives (speed / preload), scored by L1 closed-loop imagination
            var = []
            for i in top:
                uu = cands[i][0]
                for s_ in (0.7, 1.3)[: self.c["variants"]]:
                    u2 = dict(uu, ms=float(np.clip(uu["ms"] * s_, 0.3, 1.0)), delta=float(np.clip(uu["delta"] * s_, 0.003, 0.02))); pr = Prim38(u2, self.g, self.obj, self.bx); ok, _ = pr.prepare(m)
                    if ok:
                        var.append((u2, pr, i))
            allc = [(cands[i][0], cands[i][1], i) for i in top] + var; J1, risk1, _ = self._l1_cost(m, [(uu, pr) for uu, pr, _ in allc])
            Jtot = np.array([self.c["w_l2"] * Jm[i] + self.c["w_l1"] * J1[j] for j, (_, _, i) in enumerate(allc)]); jb = int(np.argmin(Jtot)); uu, pr, i0 = allc[jb]
            rec.update(J2_single=J2.mean(0).round(3).tolist(), J_seq=Jm.round(3).tolist(), top=[int(i) for i in top], second={int(i): second[i] for i in second}, J1=J1.round(3).tolist(), chosen=dict(family=uu["family"], idx=int(i0), J=float(Jtot[jb]), variant=jb >= len(top)), prep=bool(Jm[i0] < J2.mean(0)[i0] - 1e-6))
        else:
            J1, risk1, _ = self._l1_cost(m, cands, depth2=(self.mode == "longflat38")); jb = int(np.argmin(J1)); uu, pr = cands[jb]; rec.update(J1=J1.round(3).tolist(), chosen=dict(family=uu["family"], idx=jb, J=float(J1[jb])))
        rec["plan_s"] = round(time.time() - t0, 2); self.plan_s.append(rec["plan_s"]); self.trace.append(rec); self.stats["log"].append((self.n_decisions, uu["family"], rec["chosen"]["J"]))
        return pr, rec

    # ------------------------------------------------------------------ route planning for the hybrid controller (hyb38): L2 depth-2 routes, L1 imagination on the shortlist
    def plan_routes(self, m, agg, n_top=2):
        """Returns (prim, rec) for the best v38 route candidate with rec['e38'] = mean imagined terminal goal error in MPC36 units (deg + 600 x m) and
        rec['sigma'] = member std of its L2 sequence cost (uncertainty gate), or (None, rec) when no route candidate exists."""
        t0 = time.time(); m = dict(m, tokens=contact_tokens(agg, np.zeros(3, int))); cands = self._proposals(m)
        if not cands or self.l2 is None:
            return None, dict(choice="none", n_cands=len(cands))
        J2, ends1, P = self._l2_cost(m, cands); Jseq, second = self._l2_sequence(m, cands, J2, ends1); Jm = Jseq.mean(0); Js = Jseq.std(0); top = list(np.argsort(Jm)[:n_top])
        J1, risk1, ends_all = self._l1_cost(m, [cands[i] for i in top]); best = None
        for j, i in enumerate(top):
            es = ends_all[j]
            if not es:
                continue
            errs = []
            for e in es:
                Rk = wxyz_to_R(e["m"]["q"]); com = np.asarray(e["m"]["p"]) + Rk.apply(self.com_b); eR, ep = self.goal.errors(com, Rk); errs.append(eR * self.goal.mask_R + 600.0 * ep * self.goal.mask_p)
            risk = float(np.mean([e["endpoint"] in ("lost", "safety", "aborted", "timeout", "no_contact") for e in es])); e38 = float(np.mean(errs))
            if best is None or e38 + 30.0 * risk < best[0]:
                best = (e38 + 30.0 * risk, i, e38, risk, float(Js[i]), float(Jm[i]))
        if best is None:
            return None, dict(choice="none", n_cands=len(cands))
        _, i, e38, risk, sig, jm = best; uu, pr = cands[i]
        return pr, dict(choice=uu["family"], idx=int(i), e38=e38, risk=risk, sigma=sig, J_seq=jm, n_cands=len(cands), prep=bool(jm < J2.mean(0)[i] - 1e-6), plan_s=round(time.time() - t0, 2))

    def plan_routes_oracle(self, m, agg):
        """PRIVILEGED diagnostic for the hybrid (hybrid flag 'oracle', controller hyb38b_orc): the same route proposal pool as plan_routes, every
        candidate executed in the simulator from the saved state with the same executor; returns (prim, rec) in plan_routes' format with
        rec['e38'] = measured terminal goal error in MPC36 units (deg + 600 x m), rec['risk'] = measured failure endpoint, rec['sigma'] = 0.
        Selection as plan_routes (e38 + 30 x risk). Not deployable."""
        from opportunistic_play.phase38.exec38 import run_primitive
        t0 = time.time(); m = dict(m, tokens=contact_tokens(agg, np.zeros(3, int))); cands = self._proposals(m)
        if not cands:
            return None, dict(choice="none", n_cands=0)
        saved = self.u.get_state_dict(); best = None; outs = []
        for i, (uu, pr) in enumerate(cands):
            rec, _, _ = run_primitive(self.env, self.u, self.g, self.obj, self.bx, uu, saved, log=False)
            if rec["endpoint"] == "entry_fail":
                outs.append(None); continue
            R2 = wxyz_to_R(rec["graph"]["q2"]); com2 = np.asarray(rec["graph"]["p2"]) + R2.apply(self.com_b); eR, ep = self.goal.errors(com2, R2)
            e38 = float(eR * self.goal.mask_R + 600.0 * ep * self.goal.mask_p); risk = float(rec["endpoint"] in ("lost", "safety", "aborted", "timeout", "no_contact")); outs.append([uu["family"], rec["endpoint"], round(e38, 1)])
            if best is None or e38 + 30.0 * risk < best[0]:
                best = (e38 + 30.0 * risk, i, e38, risk)
        self.u.set_state_dict(saved); self.u.agent.controller.reset()
        learned = self._learned_scores(m, cands) if self.c.get("log_learned") and self.l2 is not None else None
        if best is None:
            return None, dict(choice="none", n_cands=len(cands), oracle=outs, learned=learned)
        _, i, e38, risk = best; uu, _ = cands[i]; pr = Prim38(uu, self.g, self.obj, self.bx); pr.prepare(self.u.measure())
        return pr, dict(choice=uu["family"], idx=int(i), e38=e38, risk=risk, sigma=0.0, n_cands=len(cands), oracle=outs, learned=learned, plan_s=round(time.time() - t0, 2))

    def _learned_scores(self, m, cands):
        """D2 diagnostic (planner flag log_learned): the learned scores plan_routes would use, for every candidate of the same pool at the same state —
        L2 depth-2 sequence cost mean / member std (shortlist and uncertainty gate) and L1 closed-loop imagination terminal error in MPC36 units
        (deg + 600 x m) with its failure-endpoint rate, for all candidates rather than the top 2. Simulator state is not touched (kinematic IK only)."""
        J2, ends1, P = self._l2_cost(m, cands); Jseq, _ = self._l2_sequence(m, cands, J2, ends1); Jm = Jseq.mean(0); Js = Jseq.std(0); _, _, ends_all = self._l1_cost(m, cands); e1 = []; r1 = []
        for es in ends_all:
            if not es:
                e1.append(None); r1.append(None); continue
            errs = []
            for e in es:
                Rk = wxyz_to_R(e["m"]["q"]); com = np.asarray(e["m"]["p"]) + Rk.apply(self.com_b); eR, ep = self.goal.errors(com, Rk); errs.append(eR * self.goal.mask_R + 600.0 * ep * self.goal.mask_p)
            e1.append(round(float(np.mean(errs)), 2)); r1.append(round(float(np.mean([e["endpoint"] in ("lost", "safety", "aborted", "timeout", "no_contact") for e in es])), 3))
        return dict(Jm=np.round(Jm, 3).tolist(), Js=np.round(Js, 3).tolist(), top2=[int(k) for k in np.argsort(Jm)[:2]], e38_l1=e1, risk_l1=r1)

    # ------------------------------------------------------------------ privileged diagnostic: rank the same proposals by executing them in the simulator
    def plan_oracle(self, m, agg):
        """orc38 (PRIVILEGED, diagnostic only): every proposal of the same pool is executed in the simulator from the saved state with the same executor; the candidate with the lowest measured goal error (+ duration + loss) is chosen and re-executed. Not deployable."""
        from opportunistic_play.phase38.exec38 import run_primitive
        t0 = time.time(); self.n_decisions += 1; Rc = wxyz_to_R(m["q"]); com = np.asarray(m["p"], float) + Rc.apply(self.com_b); m = dict(m, tokens=contact_tokens(agg, np.zeros(3, int)))
        if self._err(com, Rc) <= self.c["tol_hold"]:
            self.trace.append(dict(dec=self.n_decisions, choice="hold")); return None, dict(choice="hold")
        cands = self._proposals(m)
        if not cands:
            self.trace.append(dict(dec=self.n_decisions, choice="none")); return None, dict(choice="none")
        saved = self.u.get_state_dict(); J = np.full(len(cands), np.inf); outs = []
        for i, (uu, pr) in enumerate(cands):
            rec, _, _ = run_primitive(self.env, self.u, self.g, self.obj, self.bx, uu, saved, log=False)
            if rec["endpoint"] == "entry_fail":
                outs.append(None); continue
            R2 = wxyz_to_R(rec["graph"]["q2"]); com2 = np.asarray(rec["graph"]["p2"]) + R2.apply(self.com_b); J[i] = self._err(com2, R2) + self.c["w_time"] * rec["charged"] / 100.0 + self.c["w_risk"] * float(rec["endpoint"] in ("lost", "safety", "aborted", "timeout", "no_contact")); outs.append(dict(endpoint=rec["endpoint"], J=float(J[i])))
        self.u.set_state_dict(saved); self.u.agent.controller.reset()
        if not np.isfinite(J).any():
            self.trace.append(dict(dec=self.n_decisions, choice="none")); return None, dict(choice="none")
        jb = int(np.argmin(J)); uu, pr = cands[jb]; pr = Prim38(uu, self.g, self.obj, self.bx); pr.prepare(self.u.measure())
        rec = dict(dec=self.n_decisions, n_cands=len(cands), families=[c[0]["family"] for c in cands], J_oracle=[None if o is None else o["J"] for o in outs], ep_oracle=[None if o is None else o["endpoint"] for o in outs], chosen=dict(family=uu["family"], idx=jb, J=float(J[jb])), plan_s=round(time.time() - t0, 2))
        if self.c.get("log_l1"):                                                           # paired L1 imagination cost of the same candidates (diagnostic)
            J1, risk1, ends1 = self._l1_cost(m, cands); rec["J_l1"] = [None if not np.isfinite(v) else float(v) for v in J1]; rec["risk_l1"] = risk1.round(3).tolist(); rec["l1_pick"] = int(np.argmin(J1)) if np.isfinite(J1).any() else None
            rec["ep_l1"] = [None if e is None else [x["endpoint"] for x in e] for e in ends1]; rec["plan_s"] = round(time.time() - t0, 2)
        self.plan_s.append(rec["plan_s"]); self.trace.append(rec); return pr, rec
