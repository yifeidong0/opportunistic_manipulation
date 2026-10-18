"""Closed-loop two-stage episodes: plan a stage from the *measured* B state, execute, verify from measured state,
re-plan and retry within a budget. Policies only choose among candidates; they never touch the simulator."""

from __future__ import annotations

import time
from dataclasses import dataclass, field

import numpy as np

from bdex.assets.tools import Grasp, bare_gripper, grasp_set
from bdex.envs.tasks import TASKS, planner_for, stage_motion
from bdex.execution.rollout import run_stage
from bdex.geometry import T_pq, quat_yaw


@dataclass
class StageResult:
    stage: int
    attempts: list = field(default_factory=list)      # per attempt: dict(cid, features, measured, eval)
    success: bool = False
    n_candidates: int = 0
    n_feasible: int = 0
    plan_time_s: float = 0.0


def measured_B(ex):
    p, q = T_pq(ex.target_T())
    return p, q, (float(p[0]), float(p[1]), quat_yaw(q))


def left_tool_obbs(spec, ex):
    """Tools resting in the scene away from their inventory slot (left behind as props): obstacles for planning."""
    from bdex.affordances.candidates import obbs_of
    from bdex.envs.base import park_pose
    out = []
    for i, t in enumerate(spec.tools):
        if t.tool_id == ex.held:
            continue
        M = ex.tool_T(t.tool_id)
        pp, _ = park_pose(i, t)
        if np.linalg.norm(M[:3, 3] - pp) > 0.03:
            out += obbs_of(t.shape.boxes, M)
    return out


def candidates_for(spec, ex, stage: int, tools=None, grasps=None, include_bare=True):
    p, q, b3 = measured_B(ex)
    pl = planner_for(spec, ex.reachable, left_tool_obbs(spec, ex))
    req = stage_motion(spec, stage, b3, B_T=ex.target_T())
    tl = tools if tools is not None else spec.tools
    gs = grasps or grasp_set(3, modes=tuple(spec.params.get("grasp_modes", ("top", "pencil"))))
    C = pl.enumerate([t for t in tl if t.tool_id != "bare_gripper"], gs, req)
    if include_bare and (tools is None or any(t.tool_id == "bare_gripper" for t in tools)):
        C += pl.enumerate([bare_gripper()], [Grasp(0.0, "bare", "bare")], req)
    return C


def tool_table(spec):
    """tool_id -> (inventory index, Tool); the bare gripper has no inventory slot."""
    d = {t.tool_id: (i, t) for i, t in enumerate(spec.tools)}
    d["bare_gripper"] = (-1, bare_gripper())
    return d


def run_stage_closed_loop(spec, ex, stage: int, choose, budget: int = 3, verbose=False) -> StageResult:
    """choose(candidates, attempt, previous_choice) -> Candidate | None (None = give up / safe stop)."""
    ev = TASKS[spec.task][1]
    tools = tool_table(spec)
    R = StageResult(stage)
    prev = None
    for k in range(budget):
        t0 = time.time()
        restrict = None
        if prev is not None:     # retries keep the stage's tool and grasp (re-plan contact from the measured state)
            restrict = ([tools[prev.tool_id][1]], [prev.grasp])
        C = candidates_for(spec, ex, stage, *(restrict or (None, None)))
        R.plan_time_s += time.time() - t0
        if k == 0:
            R.n_candidates = len(C)
            R.n_feasible = sum(c.feasible for c in C)
        c = choose(C, k, prev)
        if c is None:
            R.attempts.append(dict(cid=None, reason="no_feasible_candidate"))
            break
        out = run_stage(ex, c, tools[c.tool_id][1], tools[c.tool_id][0], verbose=verbose)
        p, q, _ = measured_B(ex)
        e = ev(spec, p, q)
        if out.get("checkpoint_B"):              # stage evaluated mid-motion (unstable intermediate state)
            ck = np.asarray(out["checkpoint_B"])
            e_ck = ev(spec, ck[:3], ck[3:])
            e[f"stage{stage}"] = bool(e_ck[f"stage{stage}"])
            e["checkpoint"] = e_ck
        out.update(cid=c.cid, tool=c.tool_id, grasp=c.grasp.grasp_id, flip=c.flip, features=c.features, eval=e)
        R.attempts.append(out)
        prev = c
        if e[f"stage{stage}"]:
            R.success = True
            break
    return R


def first_feasible(pref=None):
    """Choice rule for oracle demos: first feasible candidate whose cid starts with `pref` (same grasp on retries)."""
    mode = None
    if pref and "@" in pref:                 # "tool|grasp@press" selects a contact mode explicitly
        pref, mode = pref.split("@", 1)

    def choose(C, k, prev):
        F = [c for c in C if c.feasible and (pref is None or c.cid.startswith(pref) or k > 0)
             and (mode is None or c.mode == mode)]
        F.sort(key=lambda c: (-round(c.features.get("align", 0), 2), -c.features.get("engage", 0)))
        return F[0] if F else None
    return choose
