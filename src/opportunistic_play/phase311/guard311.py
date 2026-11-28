"""Phase 3.11 development (self-improvement loop, ITERATION_311.md I1): boundary direction guard for the MPC36 local planner.
Diagnosis (DEV311 anchor, 19 of 93 valid trials lost the object): 17 of the 19 losses happened while MPC36 was acting (no route primitive
active); 9 fell off the real table edge (y = -0.22 m), 10 were pushed past the 0.42 m object-loss radius. The existing scene-edge terms
are soft costs on the tick model's predicted end position (Phase 3.10 showed that raising them trades successes for fewer losses).
This guard is a hard pre-filter on the MEASURED state, independent of any learned model: when the object's centre of mass lies within
`bguard_dist` of a loss boundary (x = +-0.42, y = +0.42, or the declared table edge y = edge_y), proposals whose push direction (world xy) has
an outward component above `bguard_cos` with respect to that boundary are rejected. Proposals without contact parameters (memory / retry)
are kept. If every parametrised proposal would be rejected, the original set is kept and the event is counted (no silent fallback).
Geometry only; no object, tool or task names. Enabled per controller by planner36 keys: bguard (bool), bguard_dist (m, default 0.08),
bguard_cos (default 0.34, i.e. pushes within ~70 deg of the outward normal)."""
from __future__ import annotations

import numpy as np

_DONE = {}
TRIAL = dict(active=0, rejected=0, fallback=0, decisions=0)   # per-trial counters (one trial at a time per process); eval311g writes and resets them


def boundaries(com_xy, edge_y, r_lost=0.42):
    """(outward normal, distance of the COM to the boundary) for the four loss boundaries; the -y side is the nearer of the table edge and -r_lost."""
    x, y = float(com_xy[0]), float(com_xy[1]); y_lo = max(-r_lost, float(edge_y))
    return [(np.array([1.0, 0.0]), r_lost - x), (np.array([-1.0, 0.0]), x + r_lost), (np.array([0.0, 1.0]), r_lost - y), (np.array([0.0, -1.0]), y - y_lo)]


def outward(v_xy, com_xy, edge_y, dist=0.08, cos_thr=0.34):
    """True if the push direction v_xy points outward (cos > cos_thr) toward a boundary nearer than dist."""
    n = float(np.linalg.norm(v_xy))
    if n < 1e-9:
        return False
    u = np.asarray(v_xy, float) / n
    return any(d < dist and float(u @ nrm) > cos_thr for nrm, d in boundaries(com_xy, edge_y))


def install(edge_y):
    if _DONE.get("ok"):
        return
    from opportunistic_play.common import wxyz_to_R
    from opportunistic_play.planning import mpc36
    orig = mpc36.MPC36._filters

    def _filters(self, cands, m, R_goal, K):
        if self.c.get("bguard") and cands:
            st = self.stats; Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); com = p + Rc.apply(np.asarray(self.obj.hull.center_mass, float))
            dist = float(self.c.get("bguard_dist", 0.08)); ct = float(self.c.get("bguard_cos", 0.34))
            TRIAL["decisions"] += 1
            if any(d < dist for _, d in boundaries(com[:2], edge_y)):
                st["bg_active"] = st.get("bg_active", 0) + 1; TRIAL["active"] += 1; keep = []; n_par = 0
                for c in cands:
                    th = c["meta"].get("theta")
                    if th is None:
                        keep.append(c); continue
                    n_par += 1; v_w = Rc.apply(np.asarray(th["v"], float))
                    if not outward(v_w[:2], com[:2], edge_y, dist, ct):
                        keep.append(c)
                n_rej = len(cands) - len(keep)
                if n_par and n_rej == n_par:
                    st["bg_fallback"] = st.get("bg_fallback", 0) + 1; TRIAL["fallback"] += 1
                else:
                    st["bg_rej"] = st.get("bg_rej", 0) + n_rej; TRIAL["rejected"] += n_rej; cands = keep
        return orig(self, cands, m, R_goal, K)

    mpc36.MPC36._filters = _filters; _DONE["ok"] = True
