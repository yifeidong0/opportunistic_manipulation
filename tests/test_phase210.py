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
    dev = json.loads((D / "MANIFEST_dev.json").read_text()); ood_h = {r["hash"] for r in S["fixtures"]["ood"]}; val_h = {r["hash"] for r in S["fixtures"]["val"]}
    for c in dev["cells"].values():
        for t in c["trials"]:
            assert t["asset"] not in S["targets"]["test"] and t["tool"] in S["tools"]["train"] and t["recipe"] not in ood_h and t["recipe"] not in val_h and t["n_fix"] <= 2
            if t["asset"] in S["targets"]["train"]:
                assert t["entry_k"] >= 16
    off = json.loads((D / "MANIFEST_official.json").read_text())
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
