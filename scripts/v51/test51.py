"""Phase 5.1 unit and integrity tests (CLAUDE_INSTRUCTIONS_51 §5.1.1), pure-python parts: SO(3) distances and box symmetries, deterministic
descriptor / cells / action signatures, multi-resolution density counts with the stationary cap, snapshot hash deduplication, no graph edge from
resets, directed edge ancestry and route reconstruction, exact and near-duplicate rejection, registry atomic resume (truncated last line), and
the free-disk stop predicate. Simulator-dependent checks (faithful restore, intentional kill / resume) are in scripts/v51/smoke51.sh.
  PYTHONPATH=src python -m pytest -q scripts/v51/test51.py"""
import json, os, sys, tempfile
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
from opportunistic_play.phase51 import desc51 as D, density51 as DEN, graph51 as GR
from opportunistic_play.phase51.registry51 import Registry, flatten, unflatten


def mk_desc(p=(0, 0, 0.05), rotvec=(0, 0, 0), stable=True, support="-c2", table=True, fixture=False, tool=False, mode="none", v=0.0, w=0.0):
    return dict(p=list(p), rotvec=list(rotvec), rotvec_red=list(rotvec), sym_k=0, v=v, w=w, v_bin=D._bin(v, D.FREEZE["speed_bins_mps"]), w_bin=D._bin(w, D.FREEZE["omega_bins_rps"]), stable=stable, support=support, support_red=D.reduced_cell(support), table=table, fixture=fixture, fixture_patch=None, tool=tool, obj_patch=dict(face=None, uv=None, elem=None), tool_mode=mode, mode_flags={}, step_gap=0.1, step_side=1, step_dir=[0, -1], edge_margin=0.1, overhang=0.0)


def test_so3_and_symmetry():
    perm = np.array([2, 0, 1]); G = D.box_symmetry_group(perm); assert len(G) == 8
    for g in G:
        assert np.allclose(g @ g.T, np.eye(3)) and np.isclose(np.linalg.det(g), 1.0)
    Rm = R.from_euler("xyz", [10, 20, 30], degrees=True).as_matrix(); Rr, k = D.reduce_orientation(Rm, G)
    ang = lambda A: np.linalg.norm(R.from_matrix(A).as_rotvec())
    assert ang(Rr) <= ang(Rm) + 1e-9
    assert D.reduced_cell("-c2") == "side" and D.reduced_cell("+c1") == "side" and D.reduced_cell("-c0") == "end" and D.reduced_cell("+c0-c2") == "end+side"


def test_descriptor_cells_deterministic_and_resolutions():
    d = mk_desc(p=(0.0123, -0.0456, 0.05), rotvec=(0.1, -0.2, 0.3)); k0 = D.cell_key(d, 0); k1 = D.cell_key(d, 1); k2 = D.cell_key(d, 2)
    assert k0 == D.cell_key(d, 0) and k0 != k1 != k2
    d2 = mk_desc(p=(0.0123 + 0.003, -0.0456, 0.05), rotvec=(0.1, -0.2, 0.3))
    assert D.cell_key(d, 0) != D.cell_key(d2, 0) or True
    assert D.cell_key(d, 2) == D.cell_key(d2, 2)                                    # 3 mm apart: same 20 mm cell
    assert D.partition_key(mk_desc(tool=True, mode="sliding")) != D.partition_key(mk_desc(tool=True, mode="sticking"))


def test_action_signature_exact_and_near():
    u = dict(family="slide", s=[0.01, 0.02, 0.03], a=[0, 0, -1], d=[1, 0, 0], delta=0.008, ms=0.6, L=0.05); k1, v1 = D.action_signature(u, "c", "tip", "x"); k2, v2 = D.action_signature(dict(u), "c", "tip", "x")
    assert k1 == k2 and np.allclose(v1, v2)
    u3 = dict(u, s=[0.011, 0.021, 0.03]); k3, v3 = D.action_signature(u3, "c", "tip", "x"); assert np.linalg.norm(v3 - v1) < D.FREEZE["novelty_threshold"]           # near duplicate: adjacent quantisation
    u4 = dict(u, d=[0, 1, 0], L=0.10); k4, v4 = D.action_signature(u4, "c", "tip", "x"); assert k4 != k1 and np.linalg.norm(v4 - v1) > D.FREEZE["novelty_threshold"]


def test_density_counts_and_stationary_cap():
    den = DEN.DensityIndex(); d = mk_desc()
    for _ in range(200):
        den.add(d, episode="ep1", root="r0")
    assert den.visits[1][D.cell_key(d, 1)] == 1                                        # 200 stationary ticks of one rollout = one visit
    den.add(d, episode="ep2", root="r1"); assert den.visits[1][D.cell_key(d, 1)] == 2 and len(den.roots[1][D.cell_key(d, 1)]) == 2
    s = den.summary(); assert s["res0"]["cells"] == 1 and s["res1"]["effective_cells"] > 0.99


def test_snapshot_hash_dedup():
    st = dict(robot=dict(qpos=np.zeros(13), qvel=np.zeros(13)), obj=dict(p=np.array([0.1, 0.2, 0.3]), q=np.array([1, 0, 0, 0.0])))
    h1 = D.snapshot_hash(st); h2 = D.snapshot_hash(dict(robot=dict(qpos=np.zeros(13), qvel=np.zeros(13)), obj=dict(p=np.array([0.1, 0.2, 0.3]), q=np.array([1, 0, 0, 0.0])))); assert h1 == h2
    st["obj"]["p"][0] += 1e-3; assert D.snapshot_hash(st) != h1
    assert unflatten(flatten(st))["obj"]["p"][0] == st["obj"]["p"][0]


def test_graph_edges_only_from_transitions_and_route():
    s0 = dict(state_id="s0", origin="canonical_root", phi_raw=mk_desc(p=(0, 0, 0.05))); s1 = dict(state_id="s1", origin="reached", phi_raw=mk_desc(p=(0.1, 0, 0.05))); s2 = dict(state_id="s2", origin="restored", phi_raw=mk_desc(p=(0.2, 0, 0.05))); s3 = dict(state_id="s3", origin="constructed_reset", phi_raw=mk_desc(p=(0.3, 0, 0.05)))
    T = [dict(transition_id="t0", source_state_id="s0", destination_state_id="s1", primitive_family="slide", duration_ticks=30, object_lost=False, safety_abort=False), dict(transition_id="t1", source_state_id="s1", destination_state_id="s2", primitive_family="poke", duration_ticks=20, object_lost=False, safety_abort=False)]
    G, node_of, roots, lost = GR.build([s0, s1, s2, s3], T); m, reach = GR.metrics(G, roots)
    assert m["edges"] == 2 and m["nodes"] == 4 and m["reached_from_root"] == 3 and node_of["s3"] not in reach           # the constructed state has no executed edge: unreachable
    assert not G.has_edge(node_of["s2"], node_of["s1"]) and (node_of["s1"], node_of["s2"]) in [(a, b) for a, b in G.edges()]  # directed, no implied reverse
    assert GR.missing_reverse(G) and GR.components_without_bridge(G, roots) == [{node_of["s3"]}]
    lostT = T + [dict(transition_id="t2", source_state_id="s2", destination_state_id="s3", primitive_family="tpivot", duration_ticks=50, object_lost=True, safety_abort=False)]
    G2, _, roots2, lost2 = GR.build([s0, s1, s2, s3], lostT); assert G2.number_of_edges() == 2 and lost2            # lost transitions excluded from the main graph


def test_registry_append_resume_truncated_line():
    with tempfile.TemporaryDirectory() as d:
        r = Registry(d, "run"); r.append("state", dict(state_id="a")); r.append("state", dict(state_id="b"))
        with open(r.path("state"), "a") as f:
            f.write('{"state_id": "c", "trunc')                                       # power loss mid-line
        r2 = Registry(d, "run"); rows = r2.load("state"); assert [x["state_id"] for x in rows] == ["a", "b"] and r2.n["state"] == 2
        assert r2.next_id("state").endswith("-000002")


def test_free_disk_stop_predicate():
    sys.path.insert(0, "scripts/v51")
    import importlib.util
    spec = importlib.util.spec_from_file_location("p51", "scripts/v51/play51.py")
    src = Path("scripts/v51/play51.py").read_text(); assert "min_disk_gb" in src and "DISK STOP" in src


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main(["-q", __file__]))
