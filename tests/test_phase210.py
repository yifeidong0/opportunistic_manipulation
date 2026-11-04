"""Phase 2.10 tests: split disjointness and leakage, fixture bins, goal gate, and that the masked-goal planner scores a rotation-only goal exactly like
the frozen Phase 2.9 planner.  python -m pytest tests/test_phase210.py"""
import json
from pathlib import Path

import numpy as np
import pytest
from scipy.spatial.transform import Rotation as R

D = Path("docs/cross_effector_wm_2_10")


def splits():
    return json.loads((D / "SPLITS_210.json").read_text())


def test_tool_and_target_splits_disjoint():
    S = splits(); assert len(S["tools"]["train"]) == 10 and len(S["tools"]["test"]) == 4 and not set(S["tools"]["train"]) & set(S["tools"]["test"])
    assert len(S["targets"]["train"]) == 21 and len(S["targets"]["test"]) == 15 and not set(S["targets"]["train"]) & set(S["targets"]["test"]) and not set(S["targets"]["dev"]) & set(S["targets"]["test"])


def test_test_tools_absent_from_training_play():
    S = splits(); test = {t.split(":")[1] for t in S["tools"]["test"]}
    roots = [Path("results/oplay28c/play/a"), *[Path("results/oplay29/play") / r for r in ("f1", "c1", "f2", "g", "u1")], *sorted(Path("results/oplay210/play").glob("*/*"))]
    for r in roots:
        if r.exists():
            for obj in r.iterdir():
                if obj.is_dir():
                    assert not test & {p.name for p in obj.iterdir()}, (r, obj)


def test_fixture_recipes_bins_and_disjoint():
    from opportunistic_play.bench210.fixtures210 import in_bins, signature
    F = splits()["fixtures"]; assert len(F["train"]) == 600 and len(F["val"]) == 100 and len(F["ood"]) == 200
    assert {r["n"] for r in F["train"] + F["val"] + F["ood"]} == {1, 2}
    assert sum(r["n"] == 2 for r in F["train"]) == 300 and sum(r["n"] == 2 for r in F["ood"]) == 100
    assert all(in_bins(r) and not r["ood"] for r in F["train"] + F["val"]) and all(in_bins(r) and r["ood"] for r in F["ood"])
    H = [r["hash"] for r in F["train"] + F["val"] + F["ood"]]; assert len(set(H)) == len(H)
    T = np.array([signature(r) for r in F["train"] if r["n"] == 1]); V = np.array([signature(r) for r in F["val"] if r["n"] == 1])
    assert np.linalg.norm(T[:, None] - V[None], axis=-1).min() >= F.get("min_dist", 0.08) - 1e-9 if "min_dist" in F else True
    for r in F["ood"]:                                                        # every OOD fixture turned beyond the training range
        assert all(abs(f["turn_deg"]) >= 35.0 for f in r["fixtures"])
    for r in F["train"] + F["val"]:
        assert all(abs(f["turn_deg"]) <= 35.0 for f in r["fixtures"])


def test_manifests_respect_firewall():
    S = splits()
    ood_h = {r["hash"] for r in S["fixtures"]["ood"]}; val_h = {r["hash"] for r in S["fixtures"]["val"]}
    for v in ("", "_v2"):
        dev = json.loads((D / f"MANIFEST_dev{v}.json").read_text())
        for c in dev["cells"].values():
            for t in c["trials"]:
                assert t["asset"] not in S["targets"]["test"] and t["tool"] in S["tools"]["train"] and t["recipe"] not in ood_h and t["recipe"] not in val_h and t["n_fix"] <= 2
                if t["asset"] in S["targets"]["train"]:
                    assert t["entry_k"] >= 16
        off = json.loads((D / f"MANIFEST_official{v}.json").read_text())
        for c in off["cells"].values():
            for t in c["trials"]:
                assert t["n_fix"] <= 2 and t["entry_k"] < 16
                assert (t["recipe"] in ood_h) == (c["fixtures"] == "ood") and (t["recipe"] in val_h) == (c["fixtures"] == "id")


def test_goal_gate():
    from opportunistic_play.bench210.goals210 import GoalSpec, Gate
    g = GoalSpec(p=np.array([0.0, 0.0]), R=R.identity()); gate = Gate(g)
    m = dict(v=np.zeros(3), w=np.zeros(3), p=np.zeros(3), contacts=[dict(pair="table")])
    for k in range(3):
        gate.update(k + 1, np.array([0.04, 0.0, 0.02]), R.from_euler("z", 20, degrees=True), m, True)
    assert gate.t1 == 3 and gate.t2 is None
    gate = Gate(g); m2 = dict(m, v=np.array([0.05, 0, 0]))                    # moving through the goal is not a success
    for k in range(5):
        gate.update(k + 1, np.zeros(3), R.identity(), m2, True)
    assert gate.t1 is None
    gate = Gate(GoalSpec(p=np.array([0.0, 0.0])))                             # position only: orientation ignored
    for k in range(3):
        gate.update(k + 1, np.zeros(3), R.from_euler("x", 90, degrees=True), m, True)
    assert gate.t1 == 3


@pytest.mark.slow
def test_masked_planner_equals_phase29_on_rotation_goals():
    import torch
    from opportunistic_play.bench210.eval210 import load_ctrl
    from opportunistic_play.bench210.goals210 import GoalSpec
    from opportunistic_play.common import wxyz_to_R
    from opportunistic_play.contacts.extract import aggregate_pairs, label_modes
    from opportunistic_play.envs.cube_scene import make_env
    from opportunistic_play.envs.effectors import EffectorGeometry
    from opportunistic_play.envs.robot_controller import DT
    from opportunistic_play.planning.eval28 import object_spec, settle
    from opportunistic_play.planning.mpc28 import make_planner
    S = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); asset = "008_pudding_box"; tool = "ycb:031_spoon"; tr = S["objects"][asset]["trials"][2]
    C, wm, pom = load_ctrl("base29"); env = make_env(tool, step=False, object_spec=object_spec(S, asset)); u = env.unwrapped; wm.set_object(u.obj); g = EffectorGeometry(tool)
    u.set_start(np.array([*tr["origin_xy"], 0.03]), np.r_[R.from_quat(tr["q_start_xyzw"]).as_quat()[[3, 0, 1, 2]]], 0.0); env.reset(seed=1)
    settle(env, u); m = u.measure(); agg = aggregate_pairs(m); modes, _ = label_modes(None, agg, m["w"], DT); Rg = R.from_rotvec(tr["rotvec_goal_w"]) * wxyz_to_R(m["q"]); out = []
    for flag in ("mpc29", "mpc210"):
        st = u.get_state_dict(); pl = make_planner("pom", env, u, g, u.obj, tool, wm, None, dict(C["planner"], mpc29=True, mpc210=(flag == "mpc210")), rng=np.random.default_rng(5), mask=g.fixed_aperture is not None, pom=pom)
        if flag == "mpc210":
            pl.set_goal(GoalSpec(R=Rg))
        pl.reset(); wm.ensure_effector(tool); rs = np.random.get_state(); torch.manual_seed(0)
        cands = pl._filters(pl._propose28(m, agg, Rg, wxyz_to_R(m["q"]), 24 + 12), m, Rg, 24); J, _, _ = pl._score28(cands, m, agg, modes, Rg, 0); out.append((len(cands), np.asarray(J))); u.set_state_dict(st)
    env.close()
    assert out[0][0] == out[1][0] and np.allclose(out[0][1], out[1][1], atol=1e-6)


def test_poly_gap_sees_thin_box_between_hull_vertices():
    """Regression (2026-11-04 audit): a 2 cm rail across the middle of a 20 x 10 cm footprint has no footprint vertex inside it, so the v1
    vertex-in-box test passed it; the polygon gap must report the overlap."""
    from opportunistic_play.bench210.fixtures210 import box_outline, footprint, poly_gap
    from opportunistic_play.envs.fixtures import depth
    V = np.array([[x, y, z] for x in (-0.10, 0.10) for y in (-0.05, 0.05) for z in (0.0, 0.05)]); rail = dict(center=[0.0, 0.0, 0.02], half=[0.01, 0.20, 0.02], yaw=0.0)
    assert depth(V, dict(rail, half=np.asarray(rail["half"]) + 0.005)).max() == 0                       # the v1 check misses it
    assert poly_gap(footprint(V), box_outline(rail)) < -0.005
    far = dict(rail, center=[0.16, 0.0, 0.02]); assert abs(poly_gap(footprint(V), box_outline(far)) - 0.05) < 1e-9
    turned = dict(center=[0.0, 0.12, 0.02], half=[0.05, 0.01, 0.02], yaw=np.pi / 2)                       # 2 cm x 10 cm box turned upright, 7 cm above the footprint
    assert abs(poly_gap(footprint(V), box_outline(turned)) - 0.02) < 1e-9


def test_manifest_v2_goals_clear_fixtures():
    """Benchmark v2: every position goal with fixtures has its footprint clear of every box by max(4 cm, 0.25 x extent), a free 5 cm success disc
    and a straight start-to-goal sweep that cuts into no box; no start or goal footprint overlaps a box."""
    from opportunistic_play.bench210.fixtures210 import box_outline, footprint, poly_gap
    from opportunistic_play.envs.scenes29 import world_hull
    import sys
    sys.path.insert(0, "scripts/v210"); from make_manifest import V2, hull
    for name in ("official_v2", "dev_v2"):
        M = json.loads((D / f"MANIFEST_{name}.json").read_text()); n = 0
        for c in M["cells"].values():
            for t in c["trials"]:
                if not t.get("boxes"):
                    continue
                V, com_b = hull(t["asset"]); Rs = R.from_quat(t["q_start_xyzw"]); xy = np.array(t["origin_xy"]); d = np.array(t["d_goal"] or [0.0, 0.0])
                Rg = R.from_rotvec(t["rotvec_goal_w"]) * Rs if t["rotvec_goal_w"] else Rs; Fs = footprint(world_hull(V, Rs, xy)); Fg = footprint(world_hull(V, Rg, xy + d))
                O = [box_outline(b) for b in t["boxes"]]; assert min(min(poly_gap(Fs, o), poly_gap(Fg, o)) for o in O) >= V2["start_gap"] - 1e-9, t["id"]
                if t["family"] == "reorientation":
                    continue
                g = (Rs.apply(com_b) + np.r_[xy, 0])[:2] + d; a = np.linspace(0, 2 * np.pi, 24, endpoint=False); disc = g + 0.05 * np.stack([np.cos(a), np.sin(a)], 1)
                gap = max(V2["goal_gap"], V2["goal_gap_ext"] * float(np.ptp(Fs, axis=0).max())); sweep = footprint(np.r_[Fs, Fs + d, Fg])
                for o in O:
                    assert poly_gap(Fg, o) >= gap - 1e-9 and poly_gap(disc, o) >= 0 and poly_gap(sweep, o) >= V2["corridor_gap"] - 1e-9, t["id"]
                n += 1
        assert n > 0
