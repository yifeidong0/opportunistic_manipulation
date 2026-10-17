"""Planner screening regressions (no simulator): geometry decides feasibility, names never used."""
import numpy as np

from bdex.assets.tools import grasp_set
from bdex.envs.tasks import TASKS, planner_for, stage_motion
from bdex.geometry import quat_yaw


def _cands(task, seed, stage, tools=None, sp=None):
    sp = sp or TASKS[task][0](seed)
    p, q = sp.target.pose
    pl = planner_for(sp)
    req = stage_motion(sp, stage, (p[0], p[1], quat_yaw(np.asarray(q))))
    tl = [t for t in sp.tools if tools is None or t.tool_id in tools]
    return pl.enumerate(tl, grasp_set(3), req)


def test_trench_extraction_needs_thin_long_hook():
    C = _cands("slot_extract_align", 0, 1, {"hook_thin_long", "hook_thick", "rod_thin", "spatula_wide"})
    ok = {c.tool_id for c in C if c.feasible}
    assert "hook_thin_long" in ok and "hook_thick" not in ok and "rod_thin" not in ok


def test_groove_detected_and_blade_fits():
    from bdex.affordances.candidates import find_slots
    sp = TASKS["recessed_dial_slide"][0](0)
    sl = find_slots(sp.target.shape.boxes)
    assert len(sl) == 1 and abs(sl[0].gap - sp.params["slot_w"]) < 1e-6


def test_renaming_tools_does_not_change_screen():
    sp = TASKS["slot_extract_align"][0](0)
    a = _cands("slot_extract_align", 0, 1, {"hook_thin_long"}, sp)
    for t in sp.tools:
        t.display_name, t.family = "zzz", "zzz"
    b = _cands("slot_extract_align", 0, 1, {"hook_thin_long"}, sp)
    assert [c.feasible for c in a] == [c.feasible for c in b]
