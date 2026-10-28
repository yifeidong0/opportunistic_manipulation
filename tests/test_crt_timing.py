"""Opt-in teacher timing variant (bdex.crt.teacher.TIMINGS): the default stays off, profiles merge per program, the
quintic time profile meets its boundary conditions. No simulation."""
import numpy as np

from bdex.crt import teacher as TT


def test_default_timing_is_off(monkeypatch):
    monkeypatch.delenv("CRT_TEACHER_TIMING", raising=False)
    assert TT.timing_profile() == (None, "default")
    assert TT.timing_profile("default", "tip_grasp") == (None, "default")
    assert TT.TIMING == 1.0


def test_env_and_program_overrides(monkeypatch):
    monkeypatch.setenv("CRT_TEACHER_TIMING", "fast")
    tm, name = TT.timing_profile(None, "roll_up")
    assert name == "fast" and tm["ff"] and tm["act"] == 1.0 and tm["blend"] is False
    assert tm["lead_in"] is True                          # act phases leave the path start smoothly (no lead step)
    tm2, _ = TT.timing_profile("fast", "turn_air")
    assert tm2["act"] == TT.TIMINGS["fast"]["act"]
    tm["act"] = 0.123                                     # a copy: the module profile is not changed
    assert TT.timing_profile("fast", "roll_up")[0]["act"] == 1.0


def test_quintic_profile():
    L, D, n = 0.3, 0.6, 15
    u = TT._quintic(L, 0.0, 0.0, D, n)                    # min-jerk: peak speed 1.875 L / D
    assert abs(u[-1] - L) < 1e-12 and np.all(np.diff(u) >= 0)
    v = np.diff(np.concatenate([[0.0], u])) / (D / n)
    assert abs(v.max() - 1.875 * L / D) < 0.05 * 1.875 * L / D
    u2 = TT._quintic(0.05, 0.25, 0.0, 1.7 * 0.05 / 0.25, 9)  # approach leg: from 0.25 m/s to rest
    assert abs(u2[-1] - 0.05) < 1e-12 and np.all(np.diff(u2) >= 0)
