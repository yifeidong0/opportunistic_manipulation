"""Phase 2.13 unit tests: symmetry-aware bins, canonical mapping round trips, shuffled-source control, library retrieval, state flattening, charged ticks."""
import json, sys
from pathlib import Path

import numpy as np
import pytest
from scipy.spatial.transform import Rotation as R

from opportunistic_play.graph213.binning import canon_perm, from_canon, gravity_cell, support_and_tip_ease, to_canon, unsigned_cell
from opportunistic_play.graph213.graph_store import Graph, Library, align_flip, align_matrix, theta_from_canon, theta_to_canon


def test_gravity_cells_faces_edges_corners():
    assert gravity_cell([0, 0, -1]) == "-c2" and gravity_cell([1, 0, 0]) == "+c0"
    assert gravity_cell([0, 0.5, -0.86]) == "+c1-c2"                       # 30 deg tilt about c0: an edge cell
    assert gravity_cell([0.6, 0.6, -0.55]) == "+c0+c1-c2"
    assert gravity_cell([0, 0.3, -0.95]) == "-c2"                           # 17 deg: still the face
    assert unsigned_cell("+c0-c2") == "c0c2"


def test_yaw_does_not_change_cell():
    g = np.array([0, 0, -1.0])
    for yaw in np.linspace(-np.pi, np.pi, 13):
        Rc = R.from_euler("z", yaw); assert gravity_cell(Rc.inv().apply(g)) == "-c2"


def test_canon_round_trip():
    perm = np.array([2, 0, 1]); v = np.array([0.1, 0.2, 0.3]); assert np.allclose(from_canon(to_canon(v, perm), perm), v)


def test_tip_ease_flat_vs_standing():
    box = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], float) * np.array([0.025, 0.095, 0.115])   # the flat Wrigley box
    flat = box[:, [2, 1, 0]].copy(); flat[:, 2] += 0.025; e_flat, d = support_and_tip_ease(flat, np.array([0, 0, 0.025]))      # lying on the 19 x 23 cm face
    stand = box.copy(); stand[:, 2] += 0.115; e_stand, _ = support_and_tip_ease(stand, np.array([0, 0, 0.115]))                 # standing on the 5 x 19 cm edge face
    assert e_flat < 0.4 and e_stand > 3.0


class _Obj:
    def __init__(self):
        self.surface_p = np.array([[sx * 0.05, sy * 0.05, sz * 0.1] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], float); self.size = 0.2


def test_theta_canon_round_trip_same_object():
    perm = np.array([2, 0, 1]); half = np.array([0.1, 0.05, 0.05]); o = _Obj(); th = dict(s=np.array([0.05, -0.05, 0.1]), a=np.array([0, 0, -1.0]), v=np.array([1.0, 0, 0]), L=0.08, delta=0.01, ms=0.5, w=np.array([0, 0, 1.0]), phi=0.0, psi=0.3, leg2="none", v2=None, L2=0.0, s2=None)
    c = theta_to_canon(th, perm, half, 0.2); back = theta_from_canon(c, o, perm, half, 0.2)
    assert np.allclose(back["s"], th["s"]) and np.allclose(back["a"], th["a"]) and np.allclose(back["v"], th["v"]) and abs(back["L"] - 0.08) < 1e-9


def _edge(cell, dst="-c2", mode="slide", fc=False):
    return dict(src=dict(key=f"{cell}|near|0", cell=cell, ucell=unsigned_cell(cell), gap_bin="near"), dst=dict(key=f"{dst}|near|0", cell=dst, tip_ease=1.0), mode=mode, labels=dict(contact=True, env=False, face_change=fc, tip_onset=fc), f=[0.0] * 12, theta_c={}, ticks=10)


def test_shuffled_library_keeps_edges_moves_cells():
    g = Graph("x")
    for c in ["-c2"] * 6 + ["+c0-c2"] * 3:
        g.add_edge(_edge(c))
    L = Library([g]); Ls = Library([g], shuffle=True, seed=3)
    assert len(L) == len(Ls) == 9 and sorted(c for _, c, _ in L._src) == sorted(c for _, c, _ in Ls._src)
    assert [c for _, c, _ in L._src] != [c for _, c, _ in Ls._src]
    rng = np.random.default_rng(0); got = L.retrieve("+c0-c2", "near", 3, rng); assert len(got) == 3 and all(e["src"]["cell"] == "+c0-c2" for e in got)


def test_library_prefers_rare_modes():
    g = Graph("x"); [g.add_edge(_edge("-c2")) for _ in range(20)]; g.add_edge(_edge("-c2", dst="+c0-c2", mode="tip", fc=True))
    rng = np.random.default_rng(1); hits = sum(any(e["mode"] == "tip" for e in Library([g]).retrieve("-c2", "near", 2, rng, prefer=lambda e: e["labels"]["face_change"])) for _ in range(200))
    assert hits > 25


def test_charged_ticks_accumulate():
    g = Graph("x"); [g.add_edge(_edge("-c2")) for _ in range(5)]; assert sum(e["ticks"] for e in g.edges) == 50 and len(g.edges) == 5 and g.edges[0]["eid"] == "x:00000"


def test_state_flatten_round_trip():
    import torch
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts" / "v213"))
    if not Path("results/phase_2_13/DESIGN_213.json").exists():
        pytest.skip("design not frozen here")
    from play213 import flat_state, nest_state
    sd = dict(actors=dict(cube=torch.arange(13.0)[None]), articulations=dict(arm=torch.zeros(1, 26)))
    back = nest_state(flat_state(sd)); assert torch.allclose(back["actors"]["cube"], sd["actors"]["cube"]) and back["articulations"]["arm"].shape == (1, 26)


def test_align_flip_is_a_proper_rotation_and_moves_gravity():
    f = align_flip("-c2", "+c2"); assert f is not None and f[2] == -1 and int((f < 0).sum()) == 2            # 180 deg about a horizontal axis
    assert np.allclose(np.array([0, 0, -1.0]) * f, [0, 0, 1.0]) and align_flip("-c2", "-c2") is None
    f2 = align_flip("+c0-c2", "-c0-c2"); assert f2 is not None and f2[0] == -1 and int((f2 < 0).sum()) == 2
    o = _Obj(); perm = np.array([0, 1, 2]); half = np.array([0.05, 0.05, 0.1]); c = dict(s=[0.5, -0.5, 1.0], a=[0, 0, -1.0], v=[1.0, 0, 0], L=0.4, delta=0.01, ms=0.5, phi=0.0, psi=0.0, leg2="none")
    th = theta_from_canon(c, o, perm, half, 0.2, flip=f); assert th["a"][2] > 0.99 and th["s"][2] < 0                     # an approach from above the -c2 rest becomes one from above the +c2 rest


def test_align_matrix_swap_is_proper_and_carries_gravity():
    M = align_matrix("-c2", "-c1"); assert M is not None and abs(np.linalg.det(M) - 1) < 1e-9 and np.allclose(M @ np.array([0, 0, -1.0]), [0, -1.0, 0])
    M2 = align_matrix("-c2", "+c0"); assert abs(np.linalg.det(M2) - 1) < 1e-9 and np.allclose(M2 @ np.array([0, 0, -1.0]), [1.0, 0, 0])
    assert align_matrix("-c2", "+c0-c1") is None and np.allclose(align_matrix("-c2", "+c2"), np.diag(align_flip("-c2", "+c2")))
    o = _Obj(); th = theta_from_canon(dict(s=[0.5, -0.5, 1.0], a=[0, 0, -1.0], v=[1.0, 0, 0], L=0.4, delta=0.01, ms=0.5, phi=0.0, psi=0.0, leg2="none"), o, np.array([0, 1, 2]), np.array([0.05, 0.05, 0.1]), 0.2, flip=M)
    assert th["a"][1] < -0.99                                                                                       # the approach (along gravity) now points along -c1: from above the -c1 rest


def test_iteration_arm_routing():
    """Iteration round 1 (2026-11-06): GS = atlas parent + graph labelled set + graph continuation; G0c = continuation only; G0l = labelled set only."""
    import importlib.util, sys
    spec = importlib.util.spec_from_file_location("play213", Path(__file__).resolve().parents[3] / "scripts" / "v213" / "play213.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.PARENT["GS"] == "E" and m.PARENT["G0c"] == "A" and m.PARENT["G0l"] == "A"
    assert "GS" in m.GRAPH_ARMS and "GS" in m.CONT_ARMS
    assert "G0c" not in m.GRAPH_ARMS and "G0c" in m.CONT_ARMS
    assert "G0l" in m.GRAPH_ARMS and "G0l" not in m.CONT_ARMS
    assert "G0" in m.GRAPH_ARMS and "G0" in m.CONT_ARMS and "U" not in m.GRAPH_ARMS and "U" not in m.CONT_ARMS
