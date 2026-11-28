"""Phase 5.1 behavioral descriptor, hierarchical cells, box symmetry and state–action signatures (CLAUDE_INSTRUCTIONS_51 §4, §5.2).
Everything is computed from the measured state `m` (object pose / twist, TCP pose), the aggregated contact pairs (contacts.extract.aggregate_pairs),
the contact modes (label_modes), the object hull and the scene boxes; no name-based logic. Frozen constants are exported in FREEZE for the registry.

phi(s) (raw): COM p (3), orientation as rotation vector (3), |v|, |omega| and their bins, stable flag, support cell (graph213 gravity cell, raw
and symmetry-reduced), table / fixture / tool contact flags, fixture patch (top / side / end / edge), object contact patch (face id, local uv,
element class interior / edge band / corner), tool contact mode flags (stick / slide / pivot / separating / impact), step gap and signed
direction, table-edge margin and overhang fraction.
Cells: partition = (stable, support cell, table, fixture, tool, tool-mode) ; within a partition translation bins of the COM xy at 5 / 10 / 20 mm
and orientation bins = rotation-vector components at 5 / 15 / 30 deg (a rotation-vector cube approximates an SO(3) geodesic ball; registered).
Symmetry: the box is nearly square in cross-section (canonical half extents c0 > c1 ~ c2): the registered symmetry set is the 8 proper
rotations {identity, 180 deg about c0 / c1 / c2, +-90 deg about c0, 180 deg about c0 composed with +-90 deg} ; the reduced orientation is the
group image closest to the reference, the reduced support cell identifies +-c1 and +-c2 ("side") and +-c0 ("end").
Action signature: exact key = (source cell at the 10 mm / 15 deg resolution, family, object patch face + uv (20 mm), tool patch, approach cone
(azimuth 45 deg, elevation 30 deg), push-direction azimuth bin (45 deg), preload bin, speed bin, duration class, executor version);
continuous vector for the novelty distance = standardized (s_b, a, d, delta, ms, L, Phi)."""
from __future__ import annotations

import hashlib, json
import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import MODES, PAIR_IDX as PI
from opportunistic_play.graph213.binning import canon_perm, from_canon, gravity_cell, to_canon

FREEZE = dict(
    version="desc51_v1",
    trans_scales_m=(0.005, 0.010, 0.020), rot_scales_deg=(5.0, 15.0, 30.0), node_res_index=1,
    speed_bins_mps=(0.01, 0.05, 0.2), omega_bins_rps=(0.05, 0.3, 1.0), stable_v=0.02, stable_w=0.15,
    patch_uv_m=0.020, edge_band_m=0.008, fixture_face_tol_m=0.003,
    cone_az_deg=45.0, cone_el_deg=30.0, dir_az_deg=45.0, preload_bins_m=(0.006, 0.012), speed_classes=(0.5, 0.8), length_bins_m=(0.04, 0.08), phi_bins_deg=(60.0, 95.0),
    novelty_scales=dict(s_b=0.02, a=0.5, d=0.5, delta=0.005, ms=0.3, L=0.03, Phi=0.5), novelty_threshold=1.0,
    continuous_scales=dict(p=0.05, rot=0.5, logv=1.0, logw=1.0, gap=0.05, margin=0.05, overhang=0.5, flag=1.0),
    symmetry="box8: identity, 180deg about c0/c1/c2, +-90deg about c0, 180deg(c1)*+-90deg(c0)",
)
FAMILIES = ("slide", "poke", "yawarc", "seat", "hpivot", "tpivot", "recontact", "to_edge", "eflip5", "rand")


def _unit(v):
    v = np.asarray(v, float); n = np.linalg.norm(v); return v / n if n > 1e-9 else v


def _bin(x, edges):
    return int(np.searchsorted(np.asarray(edges, float), float(x), side="right"))


def box_symmetry_group(perm):
    """The 8 registered symmetry rotations as body-frame rotation matrices (canonical axes c0 longest, c1 ~ c2)."""
    ax = [from_canon(e, perm) for e in np.eye(3)]; G = [np.eye(3)]
    for i in range(3):
        G.append(R.from_rotvec(np.pi * ax[i]).as_matrix())
    for s in (0.5, -0.5):
        g = R.from_rotvec(s * np.pi * ax[0]).as_matrix(); G.append(g); G.append(R.from_rotvec(np.pi * ax[1]).as_matrix() @ g)
    return G


def reduce_orientation(Rm, G, ref=np.eye(3)):
    """Symmetry-reduced rotation: the image Rm @ g (g in the body-frame group) closest to `ref`; returns (R_reduced, group index)."""
    best = None
    for k, g in enumerate(G):
        Rk = np.asarray(Rm) @ g; ang = float(np.linalg.norm(R.from_matrix(Rk @ ref.T).as_rotvec()))
        if best is None or ang < best[0]:
            best = (ang, Rk, k)
    return best[1], best[2]


def reduced_cell(cell):
    """'+c1' / '-c2' -> 'side', '+c0' -> 'end'; edges / corners keep the count of side and end components ('side+side', 'end+side', ...)."""
    parts = [cell[i:i + 3] for i in range(0, len(cell), 3)]; kinds = sorted("end" if p.endswith("c0") else "side" for p in parts); return "+".join(kinds)


def object_patch(x_b, half, perm):
    """Contact point in the body frame -> (face id 0-5 by canonical axis and sign, local uv in m, element class)."""
    xc = to_canon(x_b, perm); h = np.asarray(half, float); r = np.abs(xc) / np.maximum(h, 1e-6); ax = int(np.argmax(r)); sgn = int(xc[ax] < 0); face = 2 * ax + sgn
    others = [i for i in range(3) if i != ax]; uv = np.array([xc[others[0]], xc[others[1]]]); d_edge = np.array([h[others[0]] - abs(uv[0]), h[others[1]] - abs(uv[1])]); n_edge = int((d_edge < FREEZE["edge_band_m"]).sum())
    return face, uv, ("corner" if n_edge >= 2 else "edge" if n_edge == 1 else "interior")


def fixture_patch(x_w, box):
    """Contact point on the step box -> 'top' / 'side' / 'end' / 'edge' (within fixture_face_tol of two faces)."""
    c = np.asarray(box["center"], float); h = np.asarray(box["half"], float); yaw = float(box.get("yaw", 0.0)); Rz = R.from_euler("z", yaw); d = Rz.inv().apply(np.asarray(x_w, float) - c)
    near = [abs(h[i] - abs(d[i])) < FREEZE["fixture_face_tol_m"] for i in range(3)]
    if sum(near) >= 2:
        return "edge"
    if near[2] and d[2] > 0:
        return "top"
    return "end" if (near[0] and h[0] >= h[1]) or (near[1] and h[1] > h[0]) else "side"


def phi(m, agg, modes, obj, boxes, edge_y, perm=None):
    """Raw descriptor dict of one measured state (all fields JSON-serialisable)."""
    if perm is None:
        perm, half = canon_perm(obj.hull)
    else:
        half = canon_perm(obj.hull)[1]
    Rc = wxyz_to_R(m["q"]); Rm = Rc.as_matrix(); p = np.asarray(m["p"], float); V = obj.world_vertices(Rc, p); com = Rc.apply(np.asarray(obj.hull.center_mass, float)) + p
    v = float(np.linalg.norm(m["v"])); w = float(np.linalg.norm(m["w"])); stable = bool(v < FREEZE["stable_v"] and w < FREEZE["stable_w"])
    g_c = to_canon(Rc.inv().apply([0, 0, -1.0]), perm); cell = gravity_cell(g_c); G = box_symmetry_group(perm); Rred, gk = reduce_orientation(Rm, G)
    act = [bool(x) for x in agg["active"]]; tool = act[PI["robot"]]; table = act[PI["table"]]; fix = act[PI["step"]]
    opatch = dict(face=None, uv=None, elem=None)
    if tool and np.isfinite(agg["x_w"][PI["robot"]]).all():
        x_b = Rc.inv().apply(np.asarray(agg["x_w"][PI["robot"]], float) - p); f, uv, el = object_patch(x_b, half, perm); opatch = dict(face=int(f), uv=[round(float(uv[0]), 4), round(float(uv[1]), 4)], elem=el)
    fpatch = fixture_patch(agg["x_w"][PI["step"]], boxes[0]) if (fix and boxes and np.isfinite(agg["x_w"][PI["step"]]).all()) else None
    mode = MODES[int(modes[PI["robot"]])] if tool else "none"; mflags = dict(stick=mode == "sticking", slide=mode == "sliding", pivot=mode in ("pivoting", "rolling"), separating=mode == "release", impact=mode == "impact")
    gap = None; sdir = None; dvec = None
    if boxes:
        from opportunistic_play.envs.fixtures import nearest_point
        q, d = nearest_point(V, boxes); k = int(np.argmin(d)); gap = float(d[k]); qn = np.asarray(q[k], float); dv = qn[:2] - com[:2]; dvec = (_unit(dv)).round(4).tolist() if np.linalg.norm(dv) > 1e-6 else [0.0, 0.0]
        c = np.asarray(boxes[0]["center"], float); sdir = int(np.sign(com[1] - c[1]))
    ymin = float(V[:, 1].min()); ymax = float(V[:, 1].max()); margin = ymin - float(edge_y) if edge_y is not None else None; overhang = float(np.clip((float(edge_y) - ymin) / max(ymax - ymin, 1e-6), 0.0, 1.0)) if edge_y is not None else None
    return dict(p=com.round(5).tolist(), rotvec=Rc.as_rotvec().round(5).tolist(), rotvec_red=R.from_matrix(Rred).as_rotvec().round(5).tolist(), sym_k=int(gk), v=round(v, 4), w=round(w, 4), v_bin=_bin(v, FREEZE["speed_bins_mps"]), w_bin=_bin(w, FREEZE["omega_bins_rps"]), stable=stable,
                support=cell, support_red=reduced_cell(cell), table=table, fixture=fix, fixture_patch=fpatch, tool=tool, obj_patch=opatch, tool_mode=mode, mode_flags=mflags,
                step_gap=(round(gap, 4) if gap is not None else None), step_side=sdir, step_dir=dvec, edge_margin=(round(margin, 4) if margin is not None else None), overhang=(round(overhang, 3) if overhang is not None else None))


def partition_key(d, with_mode=True):
    """Hierarchical partition: stable flag, support cell, contact flags (+ tool mode)."""
    k = f"{'S' if d['stable'] else 'T'}|{d['support']}|{'t' if d['table'] else '-'}{'f' if d['fixture'] else '-'}{'r' if d['tool'] else '-'}"
    return k + (f"|{d['tool_mode']}" if with_mode else "")


def cell_key(d, res, reduced=False, with_velocity=False):
    """Cell id at resolution index `res` (0 fine .. 2 coarse); reduced=True uses the symmetry-reduced support and orientation."""
    ts = FREEZE["trans_scales_m"][res]; rs = np.radians(FREEZE["rot_scales_deg"][res]); p = np.asarray(d["p"], float); rv = np.asarray(d["rotvec_red" if reduced else "rotvec"], float)
    part = partition_key(d, with_mode=False); sup = d["support_red"] if reduced else d["support"]; part = part.replace(f"|{d['support']}|", f"|{sup}|") if reduced else part
    k = f"{part}|r{res}|{int(np.floor(p[0] / ts))},{int(np.floor(p[1] / ts))}|{int(np.floor(rv[0] / rs))},{int(np.floor(rv[1] / rs))},{int(np.floor(rv[2] / rs))}"
    return k + (f"|v{d['v_bin']}w{d['w_bin']}" if with_velocity else "")


def continuous_vector(d):
    """Standardized continuous descriptor for kNN density, novelty audits and the common 2D embedding (frozen scales, not data-dependent)."""
    s = FREEZE["continuous_scales"]; p = np.asarray(d["p"], float); rv = np.asarray(d["rotvec"], float)
    return np.array([p[0] / s["p"], p[1] / s["p"], rv[0] / s["rot"], rv[1] / s["rot"], rv[2] / s["rot"], np.log1p(d["v"]) / s["logv"], np.log1p(d["w"]) / s["logw"],
                     (d["step_gap"] if d["step_gap"] is not None else 0.3) / s["gap"], (d["edge_margin"] if d["edge_margin"] is not None else 0.3) / s["margin"], (d["overhang"] or 0.0) / s["overhang"],
                     float(d["table"]) / s["flag"], float(d["fixture"]) / s["flag"], float(d["tool"]) / s["flag"], float(d["stable"]) / s["flag"]], float)


CONT_NAMES = ("x", "y", "rx", "ry", "rz", "logv", "logw", "step_gap", "edge_margin", "overhang", "table", "fixture", "tool", "stable")


def action_signature(u, src_cell, geom_face=None, executor_version=""):
    """Exact signature key and continuous vector of a primitive parameter set `u` (play38 / play311 schema) at a source cell."""
    fam = u.get("family", "?"); s = np.asarray(u.get("s", [0, 0, 0]), float); a = _unit(u.get("a", [0, 0, 0])); d = _unit(u.get("d", [0, 0, 0]))
    az = lambda vec, deg: int(np.floor((np.degrees(np.arctan2(vec[1], vec[0])) + 180.0) / deg)) if np.linalg.norm(vec[:2]) > 1e-6 else -1
    el = int(np.floor((np.degrees(np.arcsin(np.clip(a[2], -1, 1))) + 90.0) / FREEZE["cone_el_deg"]))
    delta = float(u.get("delta", 0.0)); ms = float(u.get("ms", 0.0)); L = float(u.get("L", 0.0) or 0.0); Phi = float(u.get("Phi", 0.0) or 0.0)
    key = "|".join([str(src_cell), fam, f"s{np.floor(s / FREEZE['patch_uv_m']).astype(int).tolist()}", str(geom_face), f"a{az(a, FREEZE['cone_az_deg'])}/{el}", f"d{az(d, FREEZE['dir_az_deg'])}", f"pre{_bin(delta, FREEZE['preload_bins_m'])}", f"sp{_bin(ms, FREEZE['speed_classes'])}",
                     f"L{_bin(L, FREEZE['length_bins_m'])}" if L > 0 else f"Phi{_bin(np.degrees(Phi), FREEZE['phi_bins_deg'])}", str(executor_version)])
    ns = FREEZE["novelty_scales"]; vec = np.concatenate([s / ns["s_b"], a / ns["a"], d / ns["d"], [delta / ns["delta"], ms / ns["ms"], L / ns["L"], Phi / ns["Phi"]]])
    return key, vec


def snapshot_hash(state_np):
    """Content hash of a flattened numpy snapshot dict (play36gr.flat output) rounded to 1e-6."""
    from opportunistic_play.phase51.registry51 import flatten
    flat = flatten(state_np); h = hashlib.sha256()
    for k in sorted(flat):
        h.update(k.encode()); h.update(np.round(np.asarray(flat[k], float), 6).tobytes())
    return h.hexdigest()[:16]


def freeze_record():
    return dict(FREEZE, families=list(FAMILIES), continuous_names=list(CONT_NAMES), sha=hashlib.sha256(json.dumps(FREEZE, sort_keys=True, default=str).encode()).hexdigest()[:16])
