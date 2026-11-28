"""Phase 3.11 S1-CL (development only; ITERATION_311.md): targeted tipping candidates in the route-level proposal pool.

Evidence (S1, results/phase_3_11/analysis/second311.json): from real post-first-flip states, tpivot candidates whose pivot edge is chosen from
the target face's normal reached the target face in 31 / 144 executions (frozen repertoire 13 / 239) and lost 2 objects (22). This module adds
such candidates to Planner311's route pool when the goal needs a support change. Geometry only (object surface samples, resting-face
normals, current and goal rotation); no names.

Target faces (object-frame resting-face normals n_k, current rotation Rc, goal rotation R_g, both object -> world):
  f0 = face down now, fg = face down at the goal (obj.pose_bin); no candidates when fg == f0 or the goal does not score orientation.
  fg near-horizontal now (|(Rc n_fg)_z| < 0.5): target fg with n_direct candidates (one tip away).
  otherwise (more than one tip away): every near-horizontal face k != f0 with |n_k . n_fg| < 0.5 (a face adjacent to the goal face), n_inter each.
The same rule adds up to n_second candidates at the composed second-level state of the route sequence (scored by L2 only, as every
second-level proposal).
Candidates (tip_candidates): tpivot along d = horizontal part of Rc n_C; contact points = surface samples that a rotation about the pivot edge
pushes into the object (push side), one per cell of three height bands (45-90 % of the height) x three lateral thirds, largest lever arm
first; tool roll psi in four steps; two approach elevations; filtered by entry preparation and the kinematic walk (prims311._ok), as the
direction-diverse pivots are. Tag 'tgt'.
Flag: planner config key 'tgt' = dict(n_direct, n_inter, n_second); absent = off (frozen behaviour). install() patches Planner311 in the
development evaluator only (scripts/v311/eval311g.py)."""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

TGT311_VERSION = "tgt311-v1.1"   # v1.1 (06:32): + rejection-reason counters (rej_<why>, gen_<why>); behaviour unchanged
TRIAL = dict(calls=0, calls_eligible=0, props=0, props_rej=0, second=0, chosen=0)


def tip_candidates(m, obj, face_c, n):
    """Up to n tpivot parameter dicts that tip the object at state m onto resting face face_c (same construction as S1's targeted generator,
    scripts/v311/second311.targeted). Returns (list, why)."""
    from opportunistic_play.common import wxyz_to_R
    from opportunistic_play.phase38.prims38 import PRIMS38_SHA, pivot_geometry
    Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); Rb = Rc.inv(); nC = Rc.apply(np.asarray(obj.face_normals[face_c], float)); d = np.array([nC[0], nC[1], 0.0])
    if np.linalg.norm(d) < 1e-6:
        return [], "C not horizontal"
    d /= np.linalg.norm(d); q_w, u_w, th_c = pivot_geometry(obj, Rc, p, d, None)
    Pw = Rc.apply(obj.surface_p) + p; Nw = Rc.apply(obj.surface_n); z0 = float(Pw[:, 2].min()); H = max(float(Pw[:, 2].max()) - z0, 1e-3)
    V = np.cross(u_w, Pw - q_w); sp = np.linalg.norm(V, axis=1); Vh = V / np.maximum(sp[:, None], 1e-9); nv = (Nw * Vh).sum(1)
    push = (nv < -0.2) & (Nw[:, 2] > -0.5) & (sp > 0.25 * float(np.median(sp))); hf = (Pw[:, 2] - z0) / H
    com = p + Rc.apply(np.asarray(obj.hull.center_mass, float)); lat = (Pw - com) @ u_w; lw = max(float(np.ptp(lat[push])) if push.any() else 0.0, 1e-3); lo = float(lat[push].min()) if push.any() else 0.0
    pts = []
    for h0, h1 in ((0.45, 0.6), (0.6, 0.75), (0.75, 0.9)):
        for k in range(3):
            sel = np.where(push & (hf >= h0) & (hf < h1) & (lat >= lo + k * lw / 3 - 1e-9) & (lat <= lo + (k + 1) * lw / 3 + 1e-9))[0]
            if len(sel):
                pts.append(int(sel[np.argmax(sp[sel])]))
    if not pts:
        return [], "no push point"
    out = []; psis = (0.0, np.pi / 2, np.pi, -np.pi / 2); j = 0
    while len(out) < n and j < 4 * len(pts) * 2:
        i = pts[j % len(pts)]; psi = psis[(j // len(pts)) % 4]; steep = (j // (len(pts) * 4)) % 2 == 1; j += 1
        a_w = -Nw[i] + 0.3 * Vh[i]; a_w = a_w / np.linalg.norm(a_w)
        if steep:
            a_w = R.from_rotvec(0.3 * np.cross(a_w, [0, 0, 1.0]) / max(np.linalg.norm(np.cross(a_w, [0, 0, 1.0])), 1e-9)).apply(a_w)
        if a_w[2] > 0.2 or a_w[2] < -0.7:
            continue
        out.append(dict(family="tpivot", tag="tgt", s=obj.surface_p[i].copy(), a=Rb.apply(a_w), d=Rb.apply(d), psi=float(psi), delta=0.010, ms=0.6, Phi=float(np.radians(95.0)), L=0.0, th_crit=th_c, version=PRIMS38_SHA,
                        face_c=int(face_c)))
    return out, ("ok" if out else "no approach in band")


def target_faces(obj, goal, m, cfg, second=False):
    """[(face, n)] per the module rule; [] when no support change is needed."""
    from opportunistic_play.common import wxyz_to_R
    if goal.R is None or not goal.mask_R:
        return []
    Rc = wxyz_to_R(m["q"]); f0 = obj.pose_bin(Rc)[0]; fg = obj.pose_bin(goal.R)[0]
    if fg == f0:
        return []
    N = np.asarray(obj.face_normals, float); nz = Rc.apply(N)[:, 2]; horiz = [k for k in range(len(N)) if k != f0 and abs(float(nz[k])) < 0.5]
    if fg in horiz:
        return [(fg, int(cfg.get("n_second", 4) if second else cfg.get("n_direct", 6)))]
    k_adj = [k for k in horiz if abs(float(N[k] @ N[fg])) < 0.5]
    n_each = int(cfg.get("n_second", 4) if second else cfg.get("n_inter", 3))
    return [(k, n_each) for k in k_adj]


def install():
    """Patch Planner311 (development evaluator only). Inactive unless the planner config has 'tgt'."""
    from opportunistic_play.phase38.prims38 import Prim38
    from opportunistic_play.phase311 import plan311, prims311
    P = plan311.Planner311
    if getattr(P, "_tgt311", False):
        return
    o_new, o_sec, o_routes = P._new_props, P._second_props, P.plan_routes_c

    def _new_props(self, m):
        out, st = o_new(self, m); cfg = self.c.get("tgt")
        if not cfg:
            return out, st
        TRIAL["calls"] += 1; tf = target_faces(self.obj, self.goal, m, cfg); add = 0
        if tf:
            TRIAL["calls_eligible"] += 1
        for f, n in tf:
            cc, why = tip_candidates(m, self.obj, f, n)
            if not cc:
                TRIAL["gen_" + why.replace(" ", "_")] = TRIAL.get("gen_" + why.replace(" ", "_"), 0) + 1
            for uu in cc:
                pr = Prim38(uu, self.g, self.obj, self.bx); ok, why = prims311._ok(self.u, pr, m)
                if ok:
                    out.append((uu, pr)); add += 1
                else:
                    TRIAL["props_rej"] += 1; kw = "rej_" + str(why).split(":")[0][:40]; TRIAL[kw] = TRIAL.get(kw, 0) + 1
        TRIAL["props"] += add; st["tgt"] = add; return out, st

    def _second_props(self, m2):
        c2 = o_sec(self, m2); cfg = self.c.get("tgt")
        if not cfg or int(cfg.get("n_second", 0)) <= 0:
            return c2
        for f, n in target_faces(self.obj, self.goal, m2, cfg, second=True):
            c2 += [(uu, None) for uu in tip_candidates(m2, self.obj, f, n)[0]]; TRIAL["second"] += 1
        return c2

    def plan_routes_c(self, m, cands, n_top=2):
        # the record gains the chosen candidate's tag and every candidate's tag (aligned with rec['Jm']), so the rank of the targeted
        # candidates under the L2 sequence cost can be measured from the trace
        pr, rec = o_routes(self, m, cands, n_top)
        if self.c.get("tgt") and rec.get("idx") is not None:
            tag = cands[int(rec["idx"])][0].get("tag"); rec = dict(rec, tag=tag, tags=[c[0].get("tag") for c in cands])
            if tag == "tgt" and pr is not None:
                TRIAL["chosen"] += 1
        return pr, rec

    P._new_props = _new_props; P._second_props = _second_props; P.plan_routes_c = plan_routes_c; P._tgt311 = True
