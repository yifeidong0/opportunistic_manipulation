"""Physics-aware grounding model (pure numpy)."""
import numpy as np

from bdex.affordances.physics import grasp_limits, press_feasibility, transmissible_force
from bdex.execution.controller import top_down


def test_longer_vertical_lever_lowers_transmissible_force():
    lim = grasp_limits(0.6)
    T = top_down((0, 0, 0.3), 0.0)                    # TCP pointing down, jaws along world y
    d = np.array([1.0, 0, 0])                          # push along world x (in the pad plane)
    f_short, _ = transmissible_force(T, np.array([0.05, 0, 0.29]), d, lim)
    f_long, k = transmissible_force(T, np.array([0.05, 0, 0.20]), d, lim)
    assert f_long < f_short and k == "twist"


def test_press_and_drag_needs_grippier_tool_than_floor():
    phys = dict(mass=0.18, mu_B=0.4, mu_floor=0.45)
    ok_steel, _ = press_feasibility(0.5, phys)       # mu(tool,B)=0.45 vs mu(B,floor)=0.425 -> barely
    ok_rubber, n_rubber = press_feasibility(1.1, phys)
    ok_fork, _ = press_feasibility(0.3, phys)
    assert ok_rubber and not ok_fork and n_rubber < 5.0
    assert press_feasibility(0.5, dict(phys, mu_floor=0.7))[0] is False and ok_steel


def test_grasp_limits_scale_with_friction():
    assert grasp_limits(1.1)["tau_y"] > grasp_limits(0.3)["tau_y"]
