"""Graph-informed proposals for the Phase 2.10b MPC (Phase 2.13, H3). The planner, world model (c5w), outcome model, scored-candidate count and
closed-loop rules stay exactly those of the frozen `ours210` controller; the only change is that, at every decision, up to `k` candidates mapped from
verified graph edges are put at the head of the proposal list (the inverse-kinematics filter keeps the first K feasible, so they replace the tail of
the generator's own samples: the scored count is unchanged). Edges are retrieved from a frozen library of play graphs (G1 seed 1 of the 27 training
contexts) by the current object configuration (canonical gravity cell x gap bin, with the same flip / swap alignment as in play) and ranked by whether
their realised destination cell, mapped into the current frame, is the goal's gravity cell (face-change goals), then by rare modes. No simulator
oracle, no goal label of the trial is used. `shuffle=True` is the control with the source cells permuted."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.graph213.binning import canon_perm, gravity_cell, node_of, to_canon
from opportunistic_play.graph213.graph_store import Graph, Library, align_matrix, cell_signs, theta_from_canon


def load_library(root, contexts, shuffle=False, seed=0):
    G = []
    for c in contexts:
        f = Path(root) / c / "graph.json"; idx = Path(root) / c / "index.json"
        if f.exists() and idx.exists() and json.loads(idx.read_text()).get("status") == "COMPLETE":
            G.append(Graph.load(json.loads(f.read_text())))
    lib = Library(G, shuffle=shuffle, seed=seed); T = {}                        # unsigned cell-type transition counts over tool-contact edges: P(reach cell type g | from cell type d) for 2-step ranking
    for gi, c, e in lib._src:
        if e["labels"]["contact"]:
            a = c.replace("+", "").replace("-", ""); b = e["dst"]["ucell"]; T.setdefault(a, {}); T[a][b] = T[a].get(b, 0) + 1
    lib.trans = T; return lib, [g.ctx for g in G]


def p_next(lib, d_ucell, g_ucell):
    row = getattr(lib, "trans", {}).get(d_ucell, {}); n = sum(row.values()); return row.get(g_ucell, 0) / n if n else 0.0


def mapped_dst_cell(e, M):
    g = cell_signs(e["dst"]["cell"]); g = g / max(np.linalg.norm(g), 1e-9); return gravity_cell(g if M is None else M @ g)


def graph_candidates(pl, m, lib, perm, half_c, k, rng, stats):
    """Candidates for the current state: retrieve 3k aligned edges, rank by goal relevance, instantiate the best k with the held tool."""
    obj = pl.obj; boxes = [dict(center=b["center"], half=b["half"], yaw=float(b.get("yaw", 0.0))) for b in (pl.step_geom or [])] if isinstance(pl.step_geom, list) else ([pl.step_geom] if pl.step_geom else [])
    node = node_of(obj, m, boxes, perm); goal = getattr(pl, "goal", None); Rg = goal.R if goal is not None else None
    gcell = gravity_cell(to_canon(Rg.inv().apply([0, 0, -1.0]), perm)) if Rg is not None else None; need_face = gcell is not None and gcell != node["cell"]
    E = lib.retrieve(node["cell"], node["gap_bin"], 3 * k, rng); stats["graph_retrieved"] = stats.get("graph_retrieved", 0) + len(E); out = []
    gu = gcell.replace("+", "").replace("-", "") if gcell else None
    def rank(e):
        M = align_matrix(e["src"]["cell"], node["cell"]); md = mapped_dst_cell(e, M); hit = need_face and md == gcell; L = e["labels"]; two = p_next(lib, md.replace("+", "").replace("-", ""), gu) if (need_face and not hit) else 0.0
        return (-(3.0 * hit + 1.5 * (L["face_change"] and L["contact"] and need_face) + 1.0 * two + 0.5 * (e["mode"] in ("slide", "fixture") and not need_face) + 0.3 * L["env"] + rng.random() * 0.1))
    for e in sorted(E, key=rank):
        if len(out) >= k:
            break
        M = align_matrix(e["src"]["cell"], node["cell"]); md = mapped_dst_cell(e, M); th = theta_from_canon(e["theta_c"], obj, perm, half_c, float(obj.size), flip=M); hit = bool(need_face and md == gcell)
        c = pl.gen.instantiate(m, th, source="graph", meta_extra=dict(g_from=e["eid"], g_mode=e["mode"], g_hit=hit, g_two=round(p_next(lib, md.replace("+", "").replace("-", ""), gu), 3) if (need_face and not hit) else 0.0, g_verified=bool(hit and e["labels"]["face_change"] and e["labels"]["contact"])))
        if c is not None:
            out.append(c); stats["graph"] = stats.get("graph", 0) + 1
    stats["graph_decisions"] = stats.get("graph_decisions", 0) + 1; stats["graph_need_face"] = stats.get("graph_need_face", 0) + int(need_face)
    return out


def wrap_planner(pl, lib, k=6, trust=False):
    """Monkeypatch: graph candidates first, then the planner's own proposals (unchanged). trust=True (M3): when a goal needs a face change and a scored
    candidate maps a *verified* face-change edge whose destination is the goal cell, that candidate is executed regardless of the world model's cost
    (the Phase 2.9/2.10 retry rule applied to graph evidence: a measured outcome in a matched state outranks the prediction), at most once per decision."""
    perm, half_c = canon_perm(pl.obj.hull); orig = pl._propose28; rng = np.random.default_rng(int(pl.rng.integers(1 << 31)))
    if trust:
        orig_score = pl._score28

        def score(cands, m, agg, modes, R_goal, eff_index):
            J, A, info = orig_score(cands, m, agg, modes, R_goal, eff_index); V = [i for i, c in enumerate(cands) if c["meta"].get("g_verified")]
            if V:
                J = np.array(J, float); i = V[int(np.argmin(J[V]))]; J[i] = float(np.min(J)) - 1.0; pl.stats["graph_trusted"] = pl.stats.get("graph_trusted", 0) + 1
            return J, A, info
        pl._score28 = score

    def propose(m, agg, R_goal, Rc, n_cand):
        own = orig(m, agg, R_goal, Rc, n_cand)
        if not own and getattr(pl, "_waited", 0):
            return own                                                          # the planner is waiting for the object to settle
        try:
            g = graph_candidates(pl, m, lib, perm, half_c, k, rng, pl.stats)
        except Exception as ex:                                                 # never let the proposal hook kill a trial; count it
            pl.stats["graph_error"] = pl.stats.get("graph_error", 0) + 1; g = []
        return g + own
    pl._propose28 = propose; return pl
