"""Replay the selected plan of every method of a planning run on one CPU env and record a per-step trace
(yaw error, contact forces, phase/waypoint tags, cuboid and TCP positions) -> <run>/traces/<method>_trace.json.
Used by build_page.py for the contact-timeline figures. CPU replay with the current executor; the label says so.

  python trace_plan.py results/contact_redistribution/plans/<run> [more runs...]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import torch

from bdex.contact_redistribution.executor import PlanRunner
from bdex.envs.cube_contact_transfer import CFG_DIR, load_config, make_env, quat_to_euler_zyx


def trace(run: Path):
    d = json.loads((run / "plans.json").read_text())
    cfg = load_config()
    kw = dict(cuboid=d["cuboid"], effector=d["effector"], wall=d["wall"])
    if d.get("goal"):
        kw["goal"] = d["goal"]
    elif d.get("goal_yaw_deg"):
        kw["goal_yaw_deg"] = d["goal_yaw_deg"]
    env = make_env(1, "physx_cpu", render=False, **kw)
    u = env.unwrapped
    fg = json.loads((CFG_DIR / "finger_geometry.json").read_text())
    runner = PlanRunner(env, u.dims, fg)
    seed = cfg["eval"]["heldout_seeds_start"]
    steps = d.get("budget", {}).get("steps", 200)
    out = run / "traces"; out.mkdir(exist_ok=True)
    for m, r in d["methods"].items():
        P = np.array(r["P"], np.float32)
        env.reset(seed=seed); runner.set_plans(torch.as_tensor(P[None]))
        rows = []
        for t in range(steps):
            obs, rew, term, trunc, info, a = runner.step()
            yaw, _, _ = quat_to_euler_zyx(u.cube.pose.q)
            rows.append(dict(t=t / u.control_freq, yaw_err=float(info["yaw_err_deg"][0]), f_robot=float(info["f_robot"][0]), f_wall=float(info["f_wall"][0]),
                             f_table=float(info["f_table"][0]), phase=int(runner.phase[0]), tag=int(runner.fol.current_tag()[0]),
                             cube=[float(x) for x in u.cube.pose.p[0, :2]], yaw=float(yaw[0]), tcp=[float(x) for x in u.agent.tcp.pose.p[0]],
                             success=bool(info["success"][0]), fail=bool(info["fail"][0])))
        res = dict(method=m, graph=r["best_graph"], P=r["P"], seed=seed, steps=steps, final=dict(success=rows[-1]["success"], fail=rows[-1]["fail"], yaw_err=rows[-1]["yaw_err"]),
                   infeasible=runner.infeasible_in_phase[0].tolist(), timeouts=runner.timeout_in_phase[0].tolist(), rows=rows)
        (out / f"{m}_trace.json").write_text(json.dumps(res))
        print(run.name, m, res["final"], flush=True)
    env.close()


if __name__ == "__main__":
    for p in sys.argv[1:]:
        trace(Path(p))
