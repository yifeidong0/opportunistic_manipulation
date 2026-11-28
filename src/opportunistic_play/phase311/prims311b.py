"""Phase 3.11 repertoire repair v2 (development, 2026-11-17 15:48), written from the partial G1 diagnosis while the gate run continued with
the v1 pool (prims311.py, unchanged): on the smoke cells seen so far (i) broad flat objects resting on a large face never changed support face
under any table pivot, (ii) the edge flip offered from interior starts aborted with 'no_overhang' after its bounded pushes (the object
never reached the edge: no transport primitive existed), (iii) yaw residuals remained after flips at the depth limit.
pool 'new2' = the v1 'new' pool with two changes, both geometry-only:
  * 'to_edge' transport: Prim38 slides toward the reachable edge (push direction -y, contact on the object's +y side at 20-50 % height,
    three x offsets), travel L = clip(gap - target, 3, 15 cm) where gap = distance from the object's footprint to the edge and target in
    {1.0, 2.5} cm; the slide executor stops on contact loss / workspace limit; the edge-aware costs do not apply to these pushes;
  * the v4 edge flip is replaced by edge flip v5 (phase311/edge311: yaw alignment of a chosen side face toward the table, longer
    transport, then v4's lift), one candidate per support-polygon edge direction, offered within 30 cm of the edge.
Executors are unchanged (prims38 slide, yaw311, edge310d)."""
from __future__ import annotations

import numpy as np

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.phase310.edge310 import EDGE_Y
from opportunistic_play.phase311 import prims311 as P
from opportunistic_play.phase38.prims38 import PRIMS38_SHA, Prim38

EDGE_OFFER_M = 0.06
_POOL_V1 = P.pool                                                       # the v1 pool function, kept even if a caller swaps P.pool


def gap_to_edge(m, obj):
    Rc = wxyz_to_R(m["q"]); V = obj.world_vertices(Rc, np.asarray(m["p"], float)); return float(V[:, 1].min()) - EDGE_Y, V


def to_edge(m, g, obj, bx, u_env, rng):
    gap, V = gap_to_edge(m, obj); out = []; rej = {}
    if gap < 0.02:
        return out, {"at_edge": 1}
    Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); inv = Rc.inv(); z0, z1 = float(V[:, 2].min()), float(V[:, 2].max()); H = z1 - z0
    band = V[(V[:, 2] > z0 + 0.2 * H) & (V[:, 2] < z0 + 0.5 * H)]; band = band if len(band) else V; com = p + Rc.apply(np.asarray(obj.hull.center_mass, float))
    xs = np.unique(np.round(np.clip(com[0] + np.array([0.0, -0.3, 0.3]) * float(np.ptp(band[:, 0])), band[:, 0].min() + 0.005, band[:, 0].max() - 0.005), 3))
    for x in xs:
        near = band[np.abs(band[:, 0] - x) < 0.01]; near = near if len(near) else band; y_back = float(near[:, 1].max())
        for target in (0.01, 0.025):
            L = float(np.clip(gap - target, 0.03, 0.15)); s_w = np.array([x, y_back, z0 + 0.35 * H]); a_w = np.array([0.0, -1.0, 0.0])
            uu = dict(family="slide", tag="to_edge", s=inv.apply(s_w - p), a=inv.apply(a_w), d=inv.apply(a_w), psi=float(rng.uniform(-np.pi, np.pi)), delta=0.005, ms=0.5, Phi=0.0, L=L, version=PRIMS38_SHA)
            pr = Prim38(uu, g, obj, bx); ok, why = P._ok(u_env, pr, m)
            if ok:
                out.append((uu, pr))
            else:
                rej[why] = rej.get(why, 0) + 1
    return out, rej


def eflip5s(m, g, obj, bx, u_env, rng):
    """Edge flip v5 proposals (phase311/edge311): one per support-polygon edge direction, entry and IK-walk checked."""
    from opportunistic_play.phase311.edge311 import EdgeFlip311, propose_eflip5
    from opportunistic_play.phase38.exec38 import kin_walk
    out = []; rej = {}
    for uu in propose_eflip5(m, g, obj, bx, rng):
        pr = EdgeFlip311(dict(uu), g, obj, bx, u_env); ok, why = pr.prepare(m)
        if ok and getattr(pr, "wps", None) and not kin_walk(u_env, pr.wps, m):
            ok, why = False, "kin"
        if ok:
            out.append((uu, pr))
        else:
            rej[why.split(":")[0]] = rej.get(why.split(":")[0], 0) + 1
    return out, rej


def pool_v2(planner, m, agg, rng, kind="new2"):
    if kind != "new2":
        return _POOL_V1(planner, m, agg, rng, kind=kind)
    mt, old = planner.pool(m, agg); cands = [(dict(uu, tag=uu.get("tag", "old")), pr) for uu, pr in old]; stats = dict(old=len(old), rej={})
    gap, _ = gap_to_edge(m, planner.obj)
    fns = [("dirpiv", P.dir_pivots), ("yaw", P.yaw_pushes), ("yawarc", P.yaw_arcs), ("to_edge", to_edge), ("eflip5", eflip5s)]
    for name, fn in fns:
        c, r = fn(m, planner.g, planner.obj, planner.bx, planner.u, rng); cands += c; stats[name] = len(c); stats["rej"][name] = r
    stats["edge_gap_m"] = round(gap, 4); return cands, stats
