"""Phase 5.1 executed-transition graph (CLAUDE_INSTRUCTIONS_51 §3, §9.2): a materialized view of the registry's transition records. Nodes =
descriptor cells at a registered tolerance (desc51.cell_key at resolution index `res`, with compatible support / contact labels and velocity
bins); directed edges only from executed transitions whose rollout started at the recorded source state (resets, restores and descriptor
proximity never create edges). Metrics: cells reachable from canonical roots (BFS over executed edges), largest weakly / strongly connected
components, distinct bridge transitions between partitions, landmark pairwise directed reachability and weighted shortest paths (cost =
executed ticks + loss-risk penalty), unreachable pairs reported separately."""
from __future__ import annotations

from collections import defaultdict

import networkx as nx
import numpy as np

from opportunistic_play.phase51 import desc51 as D

LOSS_PENALTY_TICKS = 300.0


def node_id(d, res=1, reduced=False):
    return D.cell_key(d, res, reduced=reduced, with_velocity=True)


def build(states, transitions, res=1, reduced=False, exclude_terminal=True):
    """states: list of StateRecords (with 'phi_raw', 'origin', 'state_id'); transitions: TransitionRecords. Returns (DiGraph, node_of_state, roots)."""
    node_of = {}; G = nx.DiGraph(); roots = set(); lost_nodes = set()
    for s in states:
        n = node_id(s["phi_raw"], res, reduced); node_of[s["state_id"]] = n
        if n not in G:
            G.add_node(n, origins=set(), states=set(), partition=D.partition_key(s["phi_raw"]))
        G.nodes[n]["origins"].add(s["origin"]); G.nodes[n]["states"].add(s["state_id"])
        if s["origin"] == "canonical_root":
            roots.add(n)
    for t in transitions:
        a = node_of.get(t["source_state_id"]); b = node_of.get(t["destination_state_id"])
        if a is None or b is None:
            continue
        if t.get("object_lost") or t.get("safety_abort"):
            lost_nodes.add(b)
            if exclude_terminal:
                G.nodes[a]["lost_out"] = G.nodes[a].get("lost_out", 0) + 1; continue
        if a == b:
            G.nodes[a]["self_loops"] = G.nodes[a].get("self_loops", 0) + 1; continue
        if G.has_edge(a, b):
            e = G.edges[a, b]; e["n"] += 1; e["ticks"] = min(e["ticks"], float(t["duration_ticks"])); e["families"].add(t["primitive_family"])
        else:
            G.add_edge(a, b, n=1, ticks=float(t["duration_ticks"]), families={t["primitive_family"]}, first=t["transition_id"])
    for a, b, e in G.edges(data=True):
        risk = G.nodes[a].get("lost_out", 0) / max(1, G.nodes[a].get("lost_out", 0) + sum(x["n"] for _, _, x in G.out_edges(a, data=True)))
        e["cost"] = e["ticks"] + LOSS_PENALTY_TICKS * risk
    return G, node_of, roots, lost_nodes


def metrics(G, roots, landmarks=None):
    reach = set()
    for r in roots:
        if r in G:
            reach |= nx.descendants(G, r) | {r}
    wcc = max((len(c) for c in nx.weakly_connected_components(G)), default=0); scc = max((len(c) for c in nx.strongly_connected_components(G)), default=0); n = G.number_of_nodes()
    bridges = {(G.nodes[a]["partition"], G.nodes[b]["partition"]) for a, b in G.edges() if G.nodes[a]["partition"] != G.nodes[b]["partition"]}
    out = dict(nodes=n, edges=G.number_of_edges(), roots=len(roots), reached_from_root=len(reach), reached_fraction=(len(reach) / n if n else 0.0), wcc_max=wcc, wcc_frac=(wcc / n if n else 0.0), scc_max=scc, scc_frac=(scc / n if n else 0.0), bridge_transitions=len(bridges))
    if landmarks:
        L = [l for l in landmarks if l in G]; pairs = 0; ok = 0; costs = []
        for a in L:
            lengths = nx.single_source_dijkstra_path_length(G, a, weight="cost")
            for b in L:
                if a == b:
                    continue
                pairs += 1
                if b in lengths:
                    ok += 1; costs.append(lengths[b])
        out.update(landmarks=len(L), landmark_pairs=pairs, landmark_reachable_pairs=ok, landmark_unreachable_pairs=pairs - ok, landmark_path_cost_median=(float(np.median(costs)) if costs else None))
    return out, reach


def reached_cells_over_ticks(states, transitions, res=1, reduced=False):
    """Canonical-root-reachable node count as a function of charged ticks (transitions sorted by their tick stamp)."""
    tr_sorted = sorted(transitions, key=lambda t: t.get("tick_at_end", 0)); ticks = []; counts = []; seen_states = {s["state_id"]: s for s in states}
    for i in range(1, len(tr_sorted) + 1):
        if i % max(1, len(tr_sorted) // 60) and i != len(tr_sorted):
            continue
        G, _, roots, _ = build(list(seen_states.values()), tr_sorted[:i], res, reduced); m, _ = metrics(G, roots); ticks.append(tr_sorted[i - 1].get("tick_at_end", 0)); counts.append(m["reached_from_root"])
    return np.array(ticks), np.array(counts)


def frontier_nodes(G, roots, max_out=3):
    """Reachable nodes with few distinct outgoing families (under-sampled outgoing actions), nearest to the frontier first."""
    _, reach = metrics(G, roots); out = []
    for n in reach:
        fams = set().union(*[e["families"] for _, _, e in G.out_edges(n, data=True)]) if G.out_degree(n) else set(); out.append((len(fams), n))
    return [n for k, n in sorted(out) if k <= max_out]


def components_without_bridge(G, roots):
    """Weakly connected components not containing a canonical root (bridge candidates), as sets of nodes."""
    return [c for c in nx.weakly_connected_components(G) if not (c & roots)]


def missing_reverse(G):
    """Edges (a, b) whose reverse (b, a) does not exist."""
    return [(a, b) for a, b in G.edges() if not G.has_edge(b, a)]
