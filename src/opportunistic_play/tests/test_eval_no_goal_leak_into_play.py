import inspect

from opportunistic_play.play import collector, candidate_generator, curriculum


def test_play_modules_never_mention_goals():
    for mod in (collector, candidate_generator, curriculum):
        src = inspect.getsource(mod)
        assert "R_goal" not in src and "goal_rotation" not in src and "geodesic_deg" not in src, mod.__name__


def test_eval_goal_set_is_fixed_and_held_out():
    from opportunistic_play.planning.evaluation import goal_set
    a = goal_set(10, seed=1234); b = goal_set(10, seed=1234)
    assert a == b and len(a) == 30
    yaws = {round(t["yaw_deg"], 3) for t in a}
    assert len(yaws) >= 10
