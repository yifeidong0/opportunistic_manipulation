"""Phase 5.1 hierarchical density index and coverage statistics (CLAUDE_INSTRUCTIONS_51 §4.3, §9.1). Operates on descriptor dicts (desc51.phi)
tagged with their episode (so a rollout contributes at most one visit per cell: the stationary-tick cap) and their origin (reached /
canonical_root / restored / constructed_reset). Counts: occupied cells per resolution (raw and symmetry-reduced), visit counts, unique-root
counts, kNN density in the standardized continuous descriptor (scipy cKDTree), state-visit entropy -> effective number of cells, distinct
support / contact-mode combinations and realised macro transitions (partition -> partition)."""
from __future__ import annotations

import math
from collections import defaultdict

import numpy as np
from scipy.spatial import cKDTree

from opportunistic_play.phase51 import desc51 as D


class DensityIndex:
    def __init__(self):
        self.visits = {r: defaultdict(int) for r in range(3)}; self.visits_red = {r: defaultdict(int) for r in range(3)}; self.roots = {r: defaultdict(set) for r in range(3)}; self.seen_ep = {r: set() for r in range(3)}
        self.vecs = []; self.tree = None; self.partitions = defaultdict(int); self.origins = defaultdict(int)

    def add(self, d, episode, root, origin="reached"):
        """One descriptor observation; `episode` caps repeated visits of the same cell by one rollout."""
        for r in range(3):
            k = D.cell_key(d, r); kr = D.cell_key(d, r, reduced=True)
            if (k, episode) not in self.seen_ep[r]:
                self.seen_ep[r].add((k, episode)); self.visits[r][k] += 1; self.visits_red[r][kr] += 1; self.roots[r][k].add(root)
        self.partitions[D.partition_key(d)] += 1; self.origins[origin] += 1; self.vecs.append(D.continuous_vector(d)); self.tree = None

    def knn_density(self, d, k=8):
        if len(self.vecs) < k + 1:
            return 0.0
        if self.tree is None:
            self.tree = cKDTree(np.stack(self.vecs))
        dist, _ = self.tree.query(D.continuous_vector(d), k=k + 1); return float(1.0 / max(float(dist[-1]), 1e-3))

    def cell_score(self, d, res=1):
        """Low-density score of the cell of `d`: inverse sqrt of unique-root occupancy + inverse kNN density (both standardized to [0, ~2])."""
        k = D.cell_key(d, res); n_root = len(self.roots[res].get(k, ())); return 1.0 / math.sqrt(1.0 + n_root) + 1.0 / (1.0 + self.knn_density(d))

    def summary(self):
        out = {}
        for r in range(3):
            v = np.array(list(self.visits[r].values()), float); p = v / max(v.sum(), 1.0); H = float(-(p * np.log(p + 1e-12)).sum())
            out[f"res{r}"] = dict(cells=len(self.visits[r]), cells_reduced=len(self.visits_red[r]), effective_cells=float(math.exp(H)), visits=int(v.sum()))
        out["partitions"] = len(self.partitions); out["origins"] = dict(self.origins); return out


def coverage_curve(states, charge_ticks, res=1, reduced=False, origins=None):
    """Occupied cells as a function of charged ticks: states = list of (descriptor, episode, origin, tick_at_record); returns arrays (ticks, cells)."""
    seen = set(); ticks = []; cells = []; seen_ep = set()
    for d, ep, origin, t in sorted(states, key=lambda x: x[3]):
        if origins is not None and origin not in origins:
            continue
        k = D.cell_key(d, res, reduced=reduced)
        if (k, ep) in seen_ep:
            continue
        seen_ep.add((k, ep)); seen.add(k); ticks.append(t); cells.append(len(seen))
    return np.array(ticks), np.array(cells)


def auc(ticks, cells, budget):
    """Area under the occupied-cell curve up to `budget` charged ticks (step function), normalised by the budget (= mean cells over the budget)."""
    if len(ticks) == 0:
        return 0.0
    t = np.concatenate([[0.0], np.asarray(ticks, float), [budget]]); c = np.concatenate([[0.0], np.asarray(cells, float), [cells[-1]]]); t = np.clip(t, 0, budget)
    return float(np.sum(np.diff(t) * c[:-1]) / budget)


def macro_transitions(transitions, desc_of):
    """Distinct realised macro transitions (partition(source) -> partition(destination)) among executed transitions."""
    S = set()
    for tr in transitions:
        a = desc_of.get(tr["source_state_id"]); b = desc_of.get(tr["destination_state_id"])
        if a is not None and b is not None:
            S.add((D.partition_key(a), D.partition_key(b)))
    return S
