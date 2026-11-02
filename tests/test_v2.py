"""Regression tests for benchmark v2 and the generic interfaces: python -m pytest tests/test_v2.py"""
import importlib.util, sys
import numpy as np
import pytest, torch
from scipy.spatial.transform import Rotation as R
sys.path[:0] = ["src", "scripts"]
from opportunistic_play.planning.goalspec import GoalSpec


def test_goalspec_rotation_only():
    g = GoalSpec(R_goal=R.from_euler("z", 90, degrees=True)); assert abs(float(g.error(R.identity(), np.zeros(3))) - 90) < 1e-6; assert not g.satisfied(R.identity(), np.zeros(3)); assert g.satisfied(R.from_euler("z", 70, degrees=True), np.zeros(3))


def test_goalspec_translation_and_rotation():
    g = GoalSpec(R_goal=R.identity(), p_goal=np.array([0.1, 0.0])); assert abs(float(g.error(R.identity(), np.array([0.05, 0, 0]))) - 30) < 1e-6; assert not g.satisfied(R.identity(), np.zeros(3)); assert g.satisfied(R.identity(), np.array([0.09, 0, 0.02]))


def _wm():
    from opportunistic_play.models.wm28 import GeomWM, N_OUT
    return GeomWM(2, 32, 2)


def test_fixture_set_equals_single_box():
    """One box in the list form gives the same features as the old single-box form, and an absent second box changes nothing."""
    from opportunistic_play.models import wm28
    wm = _wm(); B = 3; N = 96; rng = torch.Generator().manual_seed(0); wm.Ot = dict(pts=torch.rand(1, N, 3, generator=rng) * 0.1, nor=torch.rand(1, N, 3, generator=rng), curv=torch.zeros(1, N), A=torch.eye(3).repeat(1, 32, 1)[:, :96], B=torch.ones(1, 96) * 0.05, com=torch.zeros(1, 3), mass=torch.ones(1) * 0.1, half=torch.ones(1, 3) * 0.05); wm.Tt = dict(pts=torch.rand(1, 64, 3, generator=rng) * 0.05, nor=torch.rand(1, 64, 3, generator=rng), curv=torch.zeros(1, 64))
    st = dict(com=torch.rand(B, 3, generator=rng), cR=torch.eye(3).repeat(B, 1, 1), cv=torch.zeros(B, 3), cw=torch.zeros(B, 3), tp=torch.rand(B, 3, generator=rng), tR=torch.eye(3).repeat(B, 1, 1), tv=torch.zeros(B, 3), tw=torch.zeros(B, 3), oid=torch.zeros(B, dtype=torch.long), tid=torch.zeros(B, dtype=torch.long)); a = torch.zeros(B, 7); f = torch.tensor([1, -0.1, 0.11, 0.0075, 0.08, 0.03, 0.0075]).repeat(B, 1)
    _, s1, e1, _ = wm.prep(dict(st, fix=f), a); _, s2, e2, _ = wm.prep(dict(st, fix=torch.stack([f, 0 * f], 1)), a); assert torch.allclose(s1, s2); assert torch.allclose(e1["fix"], e2["fix"])


def test_split_v2_audit():
    spec = importlib.util.spec_from_file_location("check_split", "scripts/v2/check_split.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


def test_planner_modules_import():
    """A broken planner module fails whole job queues silently: catch it before launching."""
    import opportunistic_play.planning.mpc28, opportunistic_play.planning.eval28, opportunistic_play.play.practice28, opportunistic_play.models.train28


def test_fixture_geometry():
    from opportunistic_play.envs.fixtures import depth, inside, nearest_point
    b = dict(center=[0, 0, 0], half=[0.1, 0.02, 0.01]); r = dict(b, yaw=np.pi / 2); P = np.array([[0.0, 0.05, 0.0], [0.05, 0.0, 0.0]])
    assert inside(P[1:], b).all() and not inside(P[:1], b).any(); assert inside(P[:1], r).all() and not inside(P[1:], r).any(); q, d = nearest_point(P, [b, r]); assert np.allclose(d, 0.0); assert depth(np.array([[0.0, 0.0, 0.0]]), b)[0] == pytest.approx(0.01); assert np.isinf(nearest_point(P, None)[1]).all()


def test_rotated_fixture_in_world_model():
    """A yaw of zero in the eight-column form gives the same features as the seven-column form; a yaw changes them."""
    wm = _wm(); B = 3; N = 96; rng = torch.Generator().manual_seed(1); wm.Ot = dict(pts=torch.rand(1, N, 3, generator=rng) * 0.1, nor=torch.rand(1, N, 3, generator=rng), curv=torch.zeros(1, N), A=torch.eye(3).repeat(1, 32, 1)[:, :96], B=torch.ones(1, 96) * 0.05, com=torch.zeros(1, 3), mass=torch.ones(1) * 0.1, half=torch.ones(1, 3) * 0.05); wm.Tt = dict(pts=torch.rand(1, 64, 3, generator=rng) * 0.05, nor=torch.rand(1, 64, 3, generator=rng), curv=torch.zeros(1, 64))
    st = dict(com=torch.rand(B, 3, generator=rng), cR=torch.eye(3).repeat(B, 1, 1), cv=torch.zeros(B, 3), cw=torch.zeros(B, 3), tp=torch.rand(B, 3, generator=rng), tR=torch.eye(3).repeat(B, 1, 1), tv=torch.zeros(B, 3), tw=torch.zeros(B, 3), oid=torch.zeros(B, dtype=torch.long), tid=torch.zeros(B, dtype=torch.long)); a = torch.zeros(B, 7); f = torch.tensor([1, -0.1, 0.11, 0.0075, 0.08, 0.03, 0.0075]).repeat(B, 1); f8 = torch.cat([f, torch.zeros(B, 1)], 1); f9 = torch.cat([f, torch.ones(B, 1) * 0.5], 1)
    _, s1, e1, _ = wm.prep(dict(st, fix=f), a); _, s2, e2, _ = wm.prep(dict(st, fix=f8[:, None]), a); _, s3, e3, _ = wm.prep(dict(st, fix=f9[:, None]), a); assert torch.allclose(e1["fix"], e2["fix"], atol=1e-5); assert not torch.allclose(e1["fix"], e3["fix"], atol=1e-4)
