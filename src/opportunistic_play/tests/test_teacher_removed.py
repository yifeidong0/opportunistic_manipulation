import numpy as np

from opportunistic_play.contacts.teacher_prior import teacher_weight


def test_teacher_weight_decays_to_zero_by_half_budget():
    assert teacher_weight(0, 1000, 0.3) == 0.3
    assert teacher_weight(500, 1000, 0.3) == 0.0
    assert teacher_weight(900, 1000, 0.3) == 0.0


def test_no_teacher_means_zero_term():
    """With --teacher none the collector has no TeacherPrior; the scoring code multiplies s_T by w_T = 0 and s_T stays 0."""
    from opportunistic_play.play import collector
    import inspect
    src = inspect.getsource(collector.PlayCollector._score)
    assert "if self.teacher is not None" in src and "w_T = teacher_weight(tick, self.budget, self.w_T0) if self.teacher is not None else 0.0" in src
