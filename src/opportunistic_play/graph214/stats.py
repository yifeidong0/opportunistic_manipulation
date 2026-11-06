"""Phase 2.14 second transfer study (user direction, 2026-11-06 17:50): transfer *statistics* of source graphs instead of actions.
A state class = (unsigned gravity cell, gap bin, tipping-ease bin: <1 / 1-2 / >=2). From the frozen source graphs (other contexts of the same
seed, never the destination) two tables are estimated with Laplace smoothing toward the pooled rate:
  value[class]           = P(useful | a branch starts in this class)           -> arm Gv: continuation value of a branch end (replaces hand-written terms)
  family[class, family]  = P(useful | class, proposal family)                   -> arm Gf: order / weight of the proposal pool
useful = the executed branch reached a node different from its source, or made a settled face change with tool contact.
Shuffled controls (Gvs, Gfs) permute the class labels of the tables (same marginals, no state-statistic relation)."""
import json
import math
from pathlib import Path

import numpy as np

EASE_BINS = (1.0, 2.0)


def state_class(node):
    e = float(node["tip_ease"]); eb = 0 if e < EASE_BINS[0] else (1 if e < EASE_BINS[1] else 2); return f"{node['ucell']}|{node['gap_bin']}|e{eb}"


def useful(e):
    return bool(e["labels"].get("face_change", False) and e["labels"].get("contact", False)) or e["dst"]["key"] != e["src"]["key"]


class Stats:
    def __init__(self, graphs, shuffle=False, seed=0, alpha=2.0):
        self.alpha = float(alpha); cnt = {}; fam = {}; n = 0; k = 0
        for g in graphs:
            for e in g["edges"]:
                c = state_class(e["src"]); u = useful(e); n += 1; k += u
                a = cnt.setdefault(c, [0, 0]); a[0] += u; a[1] += 1
                b = fam.setdefault((c, e.get("family")), [0, 0]); b[0] += u; b[1] += 1
        self.p0 = (k + 1.0) / (n + 2.0); self.n_edges = n
        self.value = {c: (a[0] + self.alpha * self.p0) / (a[1] + self.alpha) for c, a in cnt.items()}; self.count = {c: a[1] for c, a in cnt.items()}
        self.family = {cf: (b[0] + self.alpha * self.p0) / (b[1] + self.alpha) for cf, b in fam.items()}
        self.fam_marg = {}
        for (c, f), b in fam.items():
            m = self.fam_marg.setdefault(f, [0, 0]); m[0] += b[0]; m[1] += b[1]
        self.fam_marg = {f: (m[0] + self.alpha * self.p0) / (m[1] + self.alpha) for f, m in self.fam_marg.items()}
        if shuffle:                                                              # control: permute which class gets which statistic
            rng = np.random.default_rng(seed); keys = list(self.value); perm = rng.permutation(len(keys)); self.value = {keys[i]: self.value[keys[int(j)]] for i, j in enumerate(perm)}
            cls = sorted({c for c, _ in self.family}); pc = {c: cls[int(j)] for c, j in zip(cls, rng.permutation(len(cls)))}; self.family = {(pc[c], f): v for (c, f), v in self.family.items()}
        self.shuffle = shuffle

    def v(self, node):
        return self.value.get(state_class(node), self.p0)

    def f(self, node, family):
        c = state_class(node); return self.family.get((c, family), self.fam_marg.get(family, self.p0))

    def describe(self):
        return dict(n_edges=self.n_edges, p0=round(self.p0, 4), classes=len(self.value), shuffle=self.shuffle, top=sorted(((round(v, 3), c, self.count[c]) for c, v in self.value.items() if self.count[c] >= 20), reverse=True)[:6])


def load_stats(lib_dir, sources, shuffle=False, seed=0):
    G = []; used = []
    for s in sources:
        f = Path(lib_dir) / s / "graph.json"; idx = Path(lib_dir) / s / "index.json"
        if f.exists() and idx.exists() and json.loads(idx.read_text()).get("status") == "COMPLETE":
            G.append(json.loads(f.read_text())); used.append(s)
    return Stats(G, shuffle=shuffle, seed=seed), used
