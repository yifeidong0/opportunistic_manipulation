"""Gravity- and symmetry-aware state bins for the contact-transition graph (Phase 2.13).

A node is an *object configuration*, not a pose: the body-frame gravity direction binned on a cube map (6 faces, 12 edges, 8 corners), the
object's relation to the nearest fixture (gap bin and the object's yaw relative to the fixture face, folded by the 90-degree symmetry of a box
footprint), a coarse planar position bin, and whether the object is settled. Body axes are *canonical*: sorted by extent (c0 longest, c2
shortest), so cells of different box-like meshes align (the alignment used by graph transfer). Nothing here reads an object, tool or fixture
name; everything is computed from the hull in its measured pose and the scene boxes."""
from __future__ import annotations

import numpy as np
from scipy.spatial import ConvexHull

GAP_BINS = ((0.005, "touch"), (0.04, "near"), (np.inf, "far"))
CELL_T = 0.4            # a gravity component above this magnitude names the cell (edge / corner cells when several do)
POS_BIN = 0.04          # planar bin for position coverage (m)


def canon_perm(hull):
    """Permutation of body axes by decreasing extent, and the canonical half extents."""
    b = np.asarray(hull.bounds, float); ext = b[1] - b[0]; perm = np.argsort(-ext); return perm, 0.5 * ext[perm]


def to_canon(v, perm):
    return np.asarray(v, float)[list(perm)]


def from_canon(v, perm):
    out = np.zeros(3); out[list(perm)] = np.asarray(v, float); return out


def gravity_cell(g_c):
    """Cube-map cell of a canonical-frame unit gravity direction, e.g. '-c2' (resting on the face whose outward normal is -c2 ... i.e. the face
    toward which gravity points), '+c0-c2' (an edge), '+c0+c1-c2' (a corner)."""
    g = np.asarray(g_c, float); g = g / max(np.linalg.norm(g), 1e-9); big = np.abs(g) >= CELL_T
    if not big.any():
        big[int(np.argmax(np.abs(g)))] = True
    return "".join(f"{'+-'[int(g[i] < 0)]}c{i}" for i in range(3) if big[i])


def unsigned_cell(cell):
    return cell.replace("+", "").replace("-", "")


def support_and_tip_ease(V_w, com_w):
    """Support polygon (xy hull of the vertices within 3 mm of the lowest) and the tipping ease h / d_min: COM height over the smallest distance
    from the COM projection to a support edge (large = easy to tip; a flat wide box ~0.3, a box standing on an edge > 3). Geometry only."""
    V = np.asarray(V_w, float); z0 = V[:, 2].min(); S = V[V[:, 2] < z0 + 0.003][:, :2]
    try:
        S = S[ConvexHull(S).vertices] if len(S) >= 3 else S
    except Exception:
        pass
    h = float(com_w[2] - z0); c = np.asarray(com_w[:2], float)
    if len(S) < 3:
        return float(h / 1e-3), 0.0
    d = np.inf; inside = True
    for i in range(len(S)):
        a, b = S[i], S[(i + 1) % len(S)]; e = b - a; n = np.array([-e[1], e[0]]); n /= max(np.linalg.norm(n), 1e-9); t = np.clip((c - a) @ e / max(e @ e, 1e-12), 0, 1)
        d = min(d, float(np.linalg.norm(c - (a + t * e))))
    return float(h / max(d, 1e-3)), float(d)


def fixture_relation(V_w, com_w, Rc, perm, boxes):
    """Gap bin to the nearest box, the object's canonical-axis yaw relative to that box's face (deg, folded to [0, 45]), and the gap (m)."""
    from opportunistic_play.envs.fixtures import nearest_point
    if not boxes:
        return "none", -1, np.inf, None
    q, d = nearest_point(np.asarray(V_w, float), boxes); k = int(np.argmin(d)); gap = float(d[k])
    b = min(boxes, key=lambda bb: float(nearest_point(np.asarray(V_w, float), bb)[1].min()))
    gb = next(n for t, n in GAP_BINS if gap < t)
    ax = Rc.apply(from_canon([1.0, 0, 0], perm)); ax[2] = 0.0; ax = ax / max(np.linalg.norm(ax), 1e-9)                      # canonical longest axis on the table
    y = float(b.get("yaw", 0.0)); f = np.array([np.cos(y), np.sin(y), 0.0])                                             # the box's length direction (its face runs along it)
    ang = float(np.degrees(np.arccos(np.clip(abs(ax @ f), 0, 1)))); ang = min(ang, 90.0 - ang)                              # fold by the 90-degree box symmetry
    return gb, int(ang // 15), gap, b


def node_of(obj, m, boxes, perm=None, settled=True):
    """Node record of a measured object state: cell labels, fine quantities and the key used for coverage."""
    from opportunistic_play.common import wxyz_to_R
    if perm is None:
        perm, _ = canon_perm(obj.hull)
    Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); V = obj.world_vertices(Rc, p); com = Rc.apply(np.asarray(obj.hull.center_mass, float)) + p
    g_c = to_canon(Rc.inv().apply([0, 0, -1.0]), perm); cell = gravity_cell(g_c); gb, yb, gap, _ = fixture_relation(V, com, Rc, perm, boxes)
    ease, dmin = support_and_tip_ease(V, com); pos = (int(np.floor(com[0] / POS_BIN)), int(np.floor(com[1] / POS_BIN)))
    key = f"{cell}|{gb}|{yb}"
    return dict(key=key, cell=cell, ucell=unsigned_cell(cell), gap_bin=gb, yaw_bin=yb, gap=round(gap, 4) if np.isfinite(gap) else None, pos=list(pos), tip_ease=round(ease, 3), d_min=round(dmin, 4),
                com=[round(float(x), 4) for x in com], g_c=[round(float(x), 3) for x in g_c], settled=bool(settled))
