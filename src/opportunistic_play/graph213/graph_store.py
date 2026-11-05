"""Directed contact-transition multigraph of one context, and the frozen library of such graphs used for transfer (Phase 2.13).

An edge is one *executed* branch: source node (bins + fine quantities at the decision state), the contact action in canonical object
coordinates (so it can be mapped to another box-like object and instantiated for any held tool), the realised multi-label contact trace,
the settled destination node, charged ticks, force and the replay pointer (scene / record / tick log). Proposals that were not executed stay in a
separate ledger (funnel). Parallel edges and stochastic successors are kept as separate records; nothing is averaged away.
The library is a list of frozen per-context graphs; `shuffle=True` permutes the source-cell labels across a graph's edges (same edges, wrong
states), the negative control for transfer."""
from __future__ import annotations

import hashlib, json, os
from pathlib import Path

import numpy as np

from opportunistic_play.graph213.binning import canon_perm, from_canon, to_canon, unsigned_cell

NF = 12


def atomic_json(obj, path):
    tmp = Path(str(path) + ".tmp"); tmp.write_text(json.dumps(obj, default=lambda x: x.item() if hasattr(x, "item") else (x.tolist() if hasattr(x, "tolist") else str(x)))); os.replace(tmp, path)


def theta_to_canon(th, perm, half_c, size):
    """Object-frame contact parameters -> canonical normalised coordinates (point / canonical half extents, directions in canonical axes, lengths / size)."""
    o = {}
    for k in ("s", "s2"):
        if th.get(k) is not None:
            o[k] = (to_canon(th[k], perm) / np.maximum(half_c, 1e-3)).round(4).tolist()
    for k in ("a", "v", "w", "v2"):
        if th.get(k) is not None:
            o[k] = to_canon(th[k], perm).round(4).tolist()
    for k in ("delta", "ms", "phi", "psi", "leg2"):
        if th.get(k) is not None:
            o[k] = th[k]
    o["L"] = float(th.get("L", 0.05)) / max(size, 1e-3); o["L2"] = float(th.get("L2", 0.0) or 0.0) / max(size, 1e-3)
    if th.get("arc"):
        a = th["arc"]; o["arc"] = dict(q=(to_canon(a["q"], perm) / np.maximum(half_c, 1e-3)).round(4).tolist(), u=to_canon(a["u"], perm).round(4).tolist(), Phi=float(a["Phi"]))
    return o


def cell_signs(cell):
    """Per canonical axis: +1 / -1 for the axes named in a cell label, 0 otherwise."""
    s = np.zeros(3)
    for i in range(3):
        if f"+c{i}" in cell:
            s[i] = 1.0
        elif f"-c{i}" in cell:
            s[i] = -1.0
    return s


def align_flip(src_cell, dst_cell):
    """Axis signs (+1 / -1 per canonical axis) of the 180-degree rotation that carries the source gravity cell onto the destination cell: every axis
    whose gravity sign differs is flipped; if that leaves an odd number of flips, one horizontal axis (zero in both cells) is flipped too so the map is a
    proper rotation (a box is symmetric under it). None when nothing differs."""
    a, b = cell_signs(src_cell), cell_signs(dst_cell); f = np.ones(3)
    for i in range(3):
        if a[i] != 0 and b[i] != 0 and a[i] != b[i]:
            f[i] = -1.0
    if int((f < 0).sum()) % 2 == 1:
        free = [i for i in range(3) if a[i] == 0 and b[i] == 0]
        if free:
            f[free[0]] = -1.0
    return None if (f > 0).all() else f


def align_matrix(src_cell, dst_cell):
    """3 x 3 signed permutation (a proper rotation of the canonical box) carrying the source gravity cell onto the destination cell: diagonal flips when
    the cells name the same axes (align_flip); for two *face* cells on different axes, the axis swap i <-> j with signs chosen so gravity matches and
    det = +1 (a 90-degree turn of the box: the contact role is kept, the face geometry changes). None when the cells are incompatible."""
    a, b = cell_signs(src_cell), cell_signs(dst_cell)
    if (a != 0).tolist() == (b != 0).tolist():
        f = align_flip(src_cell, dst_cell); return None if f is None else np.diag(f)
    ia, ib = np.flatnonzero(a), np.flatnonzero(b)
    if len(ia) != 1 or len(ib) != 1:
        return None
    i, j = int(ia[0]), int(ib[0]); k = 3 - i - j; M = np.zeros((3, 3)); M[j, i] = b[j] * a[i]; M[i, j] = -b[j] * a[i]; M[k, k] = 1.0      # e_i -> +-e_j, e_j -> -+e_i, e_k fixed: det = +1
    return M


def theta_from_canon(o, obj, perm, half_c, size, flip=None):
    """Canonical parameters -> object frame of `obj`: points scaled by its canonical half extents and snapped to its sampled surface, directions
    rotated into its body axes, lengths scaled by its size; `flip` (align_flip) is applied first in the canonical frame so that the source's
    gravity cell lands on the destination's. The held tool is not involved: instantiation (tool-specific waypoints) does that."""
    th = {}; M = np.eye(3) if flip is None else (np.diag(flip) if np.ndim(flip) == 1 else np.asarray(flip, float)); A = lambda v: M @ np.asarray(v, float)
    P = np.asarray(obj.surface_p, float)
    for k in ("s", "s2"):
        if o.get(k) is not None:
            p = from_canon(A(o[k]) * half_c, perm); j = int(np.argmin(np.linalg.norm(P - p, axis=1))); th[k] = P[j].copy()
    for k in ("a", "v", "w", "v2"):
        if o.get(k) is not None:
            v = from_canon(A(o[k]), perm); th[k] = v / max(np.linalg.norm(v), 1e-9)
    for k in ("delta", "ms", "phi", "psi"):
        th[k] = float(o.get(k, {"delta": 0.01, "ms": 0.5, "phi": 0.0, "psi": 0.0}[k]))
    th["L"] = float(np.clip(o.get("L", 1.0) * size, 0.02, 0.18)); th["L2"] = float(o.get("L2", 0.0) * size); th["leg2"] = o.get("leg2", "none"); th["face"] = None
    if "v2" not in th:
        th["v2"] = None
    if "s2" not in th:
        th["s2"] = None
    if o.get("arc"):
        a = o["arc"]; uu = from_canon(A(a["u"]), perm); th["arc"] = dict(q=from_canon(A(a["q"]) * half_c, perm).tolist(), u=(uu / max(np.linalg.norm(uu), 1e-9)).tolist(), Phi=float(a["Phi"]))
    return th


class Graph:
    """Edges of one context (append-only list of dicts), node visit counts and per-cell outcome statistics."""

    def __init__(self, ctx, meta=None):
        self.ctx = ctx; self.meta = meta or {}; self.edges = []; self.visits = {}; self.cells = {}

    def add_node_visit(self, node):
        self.visits[node["key"]] = self.visits.get(node["key"], 0) + 1

    def add_edge(self, e):
        e = dict(e); e["eid"] = f"{self.ctx}:{len(self.edges):05d}"; self.edges.append(e); c = self.cells.setdefault(e["src"]["cell"], dict(n=0, tip=0, fix=0, new=0))
        c["n"] += 1; c["tip"] += int(e["labels"]["face_change"]); c["fix"] += int(e["labels"]["env"]); return e["eid"]

    def features(self):
        return np.asarray([e["f"] for e in self.edges], np.float32).reshape(-1, NF)

    def state(self):
        return dict(ctx=self.ctx, meta=self.meta, edges=self.edges, visits=self.visits, cells=self.cells)

    @classmethod
    def load(cls, d):
        g = cls(d["ctx"], d.get("meta")); g.edges = list(d["edges"]); g.visits = dict(d.get("visits", {})); g.cells = dict(d.get("cells", {})); return g

    def summary(self):
        E = self.edges; ex = [e for e in E]
        return dict(ctx=self.ctx, edges=len(ex), nodes=len(self.visits), cells={k: v for k, v in self.cells.items()}, tips=sum(e["labels"]["face_change"] and e["labels"]["contact"] for e in ex),
                    fixture_tips=sum(e["labels"]["face_change"] and e["labels"]["contact"] and e["labels"]["env"] for e in ex), modes={})


class Library:
    """Frozen source graphs for transfer. retrieve(): edges whose source cell aligns with the query cell (signed first, unsigned fallback),
    weighted by the context similarity, optionally preferring edges that reached rare cells or produced rare modes."""

    def __init__(self, graphs, sims=None, shuffle=False, seed=0):
        self.graphs = list(graphs); self.sims = list(sims) if sims is not None else [1.0] * len(self.graphs); self.shuffle = shuffle; self.seed = seed; self._src = []
        rng = np.random.default_rng(seed)
        for gi, g in enumerate(self.graphs):
            cells = [e["src"]["cell"] for e in g.edges]
            if shuffle and cells:                                                   # same edges, their source cells permuted across the graph: wrong-state control
                cells = [cells[i] for i in rng.permutation(len(cells))]
            for e, c in zip(g.edges, cells):
                self._src.append((gi, c, e))

    def __len__(self):
        return len(self._src)

    def retrieve(self, cell, gap_bin, k, rng, prefer=None):
        """k edges for a query (cell, gap bin): candidates with the same signed cell (then unsigned), same gap bin preferred; sampled by weight
        = context similarity x (2 if prefer(e)) x (1.5 if same gap bin)."""
        if not self._src:
            return []
        same = [(gi, e) for gi, c, e in self._src if c == cell]
        if len(same) < k:
            same += [(gi, e) for gi, c, e in self._src if c != cell and unsigned_cell(c) == unsigned_cell(cell)]
        if not same and len(cell_signs(cell).nonzero()[0]) == 1:                     # a face rest with no same-axis source: other face cells (axis swap alignment)
            same = [(gi, e) for gi, c, e in self._src if align_matrix(c, cell) is not None and len(cell_signs(c).nonzero()[0]) == 1]
        if not same:
            return []
        w = np.array([self.sims[gi] * (2.0 if (prefer is not None and prefer(e)) else 1.0) * (1.5 if e["src"]["gap_bin"] == gap_bin else 1.0) for gi, e in same], float); w /= w.sum()
        idx = rng.choice(len(same), size=min(k, len(same)), replace=False, p=w); return [same[int(i)][1] for i in idx]


def descriptor(obj, tool_geo, boxes):
    """Geometry/physics descriptor of a context (no names): canonical half extents, mass, COM height ratio; tool bbox, protrusion, mass; fixture kind (height / length / thickness), gap and turn."""
    perm, half = canon_perm(obj.hull); d = dict(obj=[*half.round(4).tolist(), float(getattr(obj, "mass", 0.0) or 0.0)], tool=[*np.asarray(tool_geo.bbox, float).ravel().round(4).tolist(), float(tool_geo.protrusion), float(tool_geo.mass or 0.0)])
    if boxes:
        b = boxes[0]; d["fix"] = [float(x) for x in b["half"]] + [float(b.get("mu", 0.6))]
    else:
        d["fix"] = [0.0, 0.0, 0.0, 0.0]
    return d


def ctx_distance(da, db):
    """Weighted normalised distance between two context descriptors (object, tool, fixture terms reported separately)."""
    o = float(np.linalg.norm(np.asarray(da["obj"][:3]) - np.asarray(db["obj"][:3])) / 0.1); t = float(np.linalg.norm(np.asarray(da["tool"]) - np.asarray(db["tool"])) / 0.1); f = float(np.linalg.norm(np.asarray(da["fix"]) - np.asarray(db["fix"])) / 0.05)
    return dict(obj=round(o, 3), tool=round(t, 3), fix=round(f, 3), total=round(o + t + f, 3))
