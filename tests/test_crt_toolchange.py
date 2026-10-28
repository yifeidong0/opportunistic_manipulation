"""Toolbox students (bdex.crt.toolchange): effector assignment with a switch penalty, stage split of a plan, validation
cost, toolbox registration. No simulation."""
import numpy as np

from bdex.crt import toolchange as TC
from bdex.crt.student import STUDENTS, TOOLBOXES


def test_assignment_switches_only_when_it_pays():
    inf = np.inf
    # action 0 validated only with effector 1, action 1 only with effector 0: one change beats two failed actions
    C = np.array([[1.0, 0.0], [0.0, 1.0]])
    best = TC.assignments(C, keep=3, w_switch=0.5)
    assert best[0] == (0.5, (1, 0)) and all(np.isfinite(c) for c, _ in best)
    # both validated with effector 0: no change
    C = np.array([[0.0, 0.0], [0.0, 1.0]])
    assert TC.assignments(C, keep=1)[0][1] == (0, 0)
    # an infeasible (inf) action / effector is never assigned
    C = np.array([[inf, 0.0], [0.0, inf]])
    assert [a for _, a in TC.assignments(C, keep=4)] == [(1, 0)]
    assert TC.assignments(np.array([[inf, inf]]), keep=2) == []


def test_split_stages_and_cost():
    plan = dict(s=3.0, segments=[dict(kind="push", t0=0.0, t1=1.0), dict(kind="push", t0=1.0, t1=2.0), dict(kind="grasp", t0=2.0, t1=3.0)])
    st = TC.split_stages(plan, ["tool:spatula_wide", "tool:spatula_wide", "jaw"])
    assert [(k, len(p["segments"]), a) for k, p, a in st] == [("tool:spatula_wide", 2, [0, 1]), ("jaw", 1, [2])]
    assert st[0][1]["s"] == 3.0 and len(plan["segments"]) == 3          # the input plan is not changed
    assert TC.action_cost([]) == np.inf
    assert 0.0 <= TC.action_cost([(True, 0.01, 2.0), (False, 0.2, 90.0)]) <= 0.1
    assert TC.action_cost([(True, 0.01, 2.0, True)]) > TC.action_cost([(True, 0.03, 5.0, False)])
    assert 1.0 <= TC.action_cost([(False, 0.05, 30.0)]) <= 1.1
    assert TC.worst("unsafe_force", "not_at_rest") == "not_at_rest" and TC.worst("", "unsafe_force") == "unsafe_force"


def test_toolboxes_registered():
    for k, v in TOOLBOXES.items():
        s = STUDENTS["toolbox_" + k]
        assert s["effector"] == "toolbox" and s["effectors"] == v["effectors"] and "label" in s and "fixtures" in s
