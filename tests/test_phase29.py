"""Phase 2.9 regression tests: python -m pytest tests/test_phase29.py"""
import json, sys
import numpy as np
import pytest, torch
from scipy.spatial.transform import Rotation as R
sys.path[:0] = ["src", "scripts"]
from opportunistic_play.envs.fixtures import depth, nearest_point
from opportunistic_play.envs.scenes29 import _overlap, load_cfg, sample_scene

V = np.array([[sx * 0.05, sy * 0.03, sz * 0.02] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], float)
E = dict(poses=[dict(q_xyzw=[0, 0, 0, 1.0], prob=1.0)], valid_yaw=[0])


def test_scene_is_a_function_of_its_seed():
    a = sample_scene(5, V, E); b = sample_scene(5, V, E); assert a == b; assert sample_scene(6, V, E) != a


@pytest.mark.parametrize("n", [0, 1, 2, 3])
def test_scene_count_and_no_overlap(n):
    for s in range(40):
        sc = sample_scene(s, V, E, n=n); B = sc["fixtures"]; assert len(B) == n
        Rs = R.from_quat(sc["q_start_xyzw"]); W = Rs.apply(V); W = W - [0, 0, W[:, 2].min()]; W = W + [sc["xy"][0], sc["xy"][1], 0]
        for i, b in enumerate(B):
            assert depth(W, b).max() == 0; assert b["half"][2] * 2 <= 0.1; assert all(not _overlap(b, c) for c in B[i + 1:])


def test_holdout_bins_never_in_training_scenes():
    cfg = load_cfg(); h = cfg["holdout"]
    for s in range(300):
        sc = sample_scene(s, V, E, cfg=cfg); x, y = sc["xy"]; assert not (x < h["start_x_below"] or y > h["start_y_above"])
        for b in sc["fixtures"]:
            if b["type"] == "wall":
                assert 2 * b["half"][2] <= max(h["wall_height_H_above"] * 0.04, cfg["types"]["wall"]["height_abs"][0]) + 1e-9


def test_fixture_features_permutation_invariant_and_empty():
    from opportunistic_play.models.om29 import fix_set
    rng = np.random.default_rng(0); O = rng.normal(size=(96, 3)) * 0.03; N = rng.normal(size=(96, 3)); com = np.array([-0.1, 0, 0.03]); Rf = np.eye(3); A = dict(center=[0.0, 0.1, 0.02], half=[0.1, 0.01, 0.02], yaw=0.3); B = dict(center=[-0.2, -0.1, 0.01], half=[0.03, 0.05, 0.01], yaw=0.0)
    assert np.allclose(fix_set(O, N, com, Rf, [A, B]), fix_set(O, N, com, Rf, [B, A])); assert (fix_set(O, N, com, Rf, []) == 0).all()


def test_median_reflex_ignores_a_spike_and_reacts_to_sustained_force():
    from opportunistic_play.envs.robot_controller import MedianReflex
    m = lambda J: dict(contacts=[dict(pair="robot", J=J, n=np.array([1.0, 0, 0]), x=np.zeros(3))], tcp_p=np.array([0, 0, 0.1]), p=np.zeros(3)); r = MedianReflex(); a = np.ones(7, np.float32)
    assert (r(a, m(0.01)) == a).all(); assert (r(a, m(0.5)) == a).all(); assert (r(a, m(0.01)) == a).all(); r = MedianReflex(); r(a, m(0.5)); out = r(a, m(0.5)); assert out[2] > 0 and out[0] == 0


def test_expected_error_mixes_branches():
    from opportunistic_play.models.om29 import expected_error, N_Y
    y = torch.zeros(1, 1, N_Y); P = torch.zeros(1, 1, 62); req = torch.tensor([[[1.0, 0, 0]]]); y[..., 17] = 20.0; y[..., 11] = 0.5; assert abs(float(expected_error(y, P, req))) < 1e-4; y[..., 17] = -20.0; y[..., 6] = -20.0; assert abs(float(expected_error(y, P, req)) - 1.0) < 1e-4


def test_mirror_keeps_shapes_and_flips_tip_rotation():
    from opportunistic_play.models.om29 import mirror29, N_Y, D_FIX
    P = torch.rand(2, 3, 62); SO = torch.rand(2, 3, 96, 8); ST = torch.rand(2, 3, 64, 7); SF = torch.rand(2, 3, 8, D_FIX); Y = torch.rand(2, 3, N_Y); p, so, st, sf, y = mirror29(P, SO, ST, SF, Y); assert sf.shape == SF.shape and y.shape == Y.shape; assert torch.allclose(y[..., 11], -Y[..., 11]) and torch.allclose(y[..., 12], Y[..., 12]) and torch.allclose(y[..., 15], -Y[..., 15]); assert torch.allclose(sf[..., 8:], SF[..., 8:])


def test_play_refuses_sealed_objects():
    txt = open("src/opportunistic_play/play/play29.py").read(); assert 'assert a.asset in split["train"] + split.get("dev_exposed", [])' in txt; S = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); assert not set(S["train"]) & set(S["test"])


def test_tip_lever_feature():
    from opportunistic_play.models.om29 import qinput
    SO = torch.zeros(1, 4, 8); SO[0, :, 0] = torch.tensor([-0.5, 0.5, 0.2, 0.3]); SO[0, :, 7] = torch.tensor([0.0, 0.0, 1.0, 1.0]); P = torch.zeros(1, 62); P[0, 42] = 0.5; P[0, 24] = 0.5; g = torch.tensor([[0.0, 1.0, 0.0, 1.0]]); x = qinput(P, SO, g)[0, 62 + 4:]
    assert abs(float(x[0]) * 3 - 0.6 * 0.1 / 0.05) < 1e-5 and abs(float(x[1]) - 1.0) < 1e-5 and abs(float(x[3]) - 1.0) < 1e-5
