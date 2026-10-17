"""Execute one stage candidate in the simulator and measure what happened to B."""

from __future__ import annotations

import numpy as np

from bdex.affordances.candidates import Candidate, T_tcp_tool
from bdex.geometry import T_pq, inv


def transit(ex, M_tool_first: np.ndarray):
    """Lift the TCP to the corridor's transit height (the first corridor point already has the tool's lowest point
    at Z_SAFE), move above the first corridor point, then onto it."""
    Tc = ex.tcp()
    Tgoal0 = M_tool_first @ inv(ex.T_tcp_tool)
    z_tcp_safe = Tgoal0[2, 3]
    up = Tc.copy()
    up[2, 3] = max(Tc[2, 3], z_tcp_safe)
    ok = ex.move(up, speed=0.25, phase="transit") or ex.move_joint(up)
    Tgoal = M_tool_first @ inv(ex.T_tcp_tool)
    above = Tgoal.copy()
    above[2, 3] = max(Tgoal[2, 3], z_tcp_safe)
    ok = ok and (ex.move(above, speed=0.25, phase="transit") or ex.move_joint(above))
    ok = ok and (ex.move(Tgoal, speed=0.2, phase="transit") or ex.move_joint(Tgoal))
    return ok


def run_stage(ex, cand: Candidate, tool, tool_index: int, settle: int = 6, verbose: bool = False) -> dict:
    """Take the candidate's tool at its grasp (tool changer), follow the corridor, push, retreat."""
    Ttt = T_tcp_tool(cand.grasp, cand.flip)
    same = (ex.held == cand.tool_id) or (cand.tool_id == "bare_gripper" and ex.bare)
    if not same or ex.T_tcp_tool is None or not np.allclose(ex.T_tcp_tool, Ttt):
        ex.take_tool(cand.tool_id, Ttt, tool_index, tool)
    start_step = ex.step_i
    p0, q0 = T_pq(ex.target_T())
    checkpoint = None
    ok = transit(ex, cand.path[0][0])
    if verbose:
        print("transit", ok, "tool", ex.tool_T(cand.tool_id)[:3, 3].round(3), "F_fix", round(max(ex.log.f_tool_fixture[-30:]), 1))
    reached = ok
    if ok:
        for M, phase, v in cand.path[1:]:
            ok_i = ex.move_tool(M, speed=v, phase=phase)
            if phase == "push_ck":
                ex.hold(3)
                pc, qc = T_pq(ex.target_T())
                checkpoint = np.concatenate([pc, qc]).round(5).tolist()
            if verbose:
                print(phase, ok_i, "tool target", M[:3, 3].round(3), "actual", ex.tool_T(cand.tool_id)[:3, 3].round(3),
                      "B", ex.target_T()[:3, 3].round(3), "F_fix", round(max(ex.log.f_tool_fixture[-20:]), 1), set(ex.log.fixture_hit[-20:]) - {""},
                      "F_B_fix", round(max(ex.log.f_B_fixture[-20:]), 1))
            if not ok_i:
                reached = False
                break
    ex.hold(settle)
    if ok and getattr(cand, "leave_tool", False):
        ex.release_in_place()
    for M, phase, v in (cand.retreat if ok else []):
        ok_i = ex.move_tool(M, speed=v, phase=phase)
        if verbose:
            print(phase, ok_i, "tool target", M[:3, 3].round(3), "actual", ex.tool_T(cand.tool_id)[:3, 3].round(3),
                  "B", ex.target_T()[:3, 3].round(3), "F_fix", round(max(ex.log.f_tool_fixture[-20:]), 1))
        if not ok_i:
            break
    up = ex.tcp()
    up[2, 3] = max(up[2, 3], 0.22)
    ex.move(up, speed=0.25, phase="transit") or ex.move_joint(up)
    ex.hold(settle)
    p1, q1 = T_pq(ex.target_T())
    L = ex.log
    sl = slice(start_step, ex.step_i)
    return dict(path_executed=bool(reached), checkpoint_B=checkpoint, ik_fail=L.ik_fail, steps=ex.step_i - start_step,
                max_f_tool_B=float(max(L.f_tool_target[sl], default=0.0)),
                max_f_tool_fixture=float(max(L.f_tool_fixture[sl], default=0.0)),
                max_f_robot_B=float(max(L.f_robot_target[sl], default=0.0)),
                max_f_B_fixture=float(max(L.f_B_fixture[sl], default=0.0)),
                fixtures_hit=sorted(set(L.fixture_hit[sl]) - {""}),
                grasp_drift_m=ex.grasp_drift(), grasp_rot_drift_deg=ex.grasp_rot_drift(),
                B_before=np.concatenate([p0, q0]).round(5).tolist(), B_after=np.concatenate([p1, q1]).round(5).tolist())
