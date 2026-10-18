"""Insertion precision of held objects: take each groove option's object at its grasp, go to the pre-insertion pose
(12 mm above the groove) and measure where the working part actually is versus where the planner put it.
No contact with B happens; the result is a property of (object, grasp), not of task outcomes.

  python scripts/measure_tip_error.py --task coin_lock --seeds 0 1 2 3 -> results/precision/<task>.jsonl
"""
import argparse, json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bdex.affordances.candidates import T_tcp_tool  # noqa: E402
from bdex.envs.base import make_env  # noqa: E402
from bdex.envs.tasks import TASKS  # noqa: E402
from bdex.eval.episode import candidates_for, tool_table  # noqa: E402
from bdex.execution.controller import Executor  # noqa: E402
from bdex.execution.rollout import transit  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--task", default="coin_lock")
ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3])
a = ap.parse_args()
out = Path("results/precision") / f"{a.task}.jsonl"
out.parent.mkdir(parents=True, exist_ok=True)
for seed in a.seeds:
    spec = TASKS[a.task][0](seed)
    env = make_env(spec)
    env.reset(seed=seed)
    ex = Executor(env)
    ex.hold(10)
    s0 = env.unwrapped.get_state_dict()
    tools = tool_table(spec)
    C = [c for c in candidates_for(spec, ex, 1) if c.feasible and c.mode == "slot"]
    seen = set()
    for c in C:
        k = (c.tool_id, c.grasp.grasp_id)
        if k in seen:
            continue
        seen.add(k)
        env.unwrapped.set_state_dict(s0)
        ex = Executor(env)
        ex.hold(2)
        idx, tool = tools[c.tool_id]
        ex.take_tool(c.tool_id, T_tcp_tool(c.grasp, c.flip), idx, tool)
        ok = transit(ex, c.path[0][0]) and ex.move_tool(c.path[1][0], speed=0.05, phase="approach")
        ex.hold(10)
        box = tool.shape.boxes[c.tool_patch.box]
        pb = np.array([*box.pos, 1.0])
        pb[2] -= box.half[2]                                    # rough part bottom (tool frame)
        planned = (c.path[1][0] @ pb)[:3]
        actual = (ex.tool_T(c.tool_id) @ pb)[:3]
        Mt = np.linalg.inv(ex.tcp()) @ ex.tool_T(c.tool_id)
        lever = float(np.linalg.norm((c.path[1][0] @ pb)[:3] - (c.path[1][0] @ np.linalg.inv(T_tcp_tool(c.grasp, c.flip)))[:3, 3]))
        r = dict(task=a.task, seed=seed, tool=c.tool_id, grasp=c.grasp.grasp_id, reached=bool(ok),
                 lateral_err_mm=float(np.linalg.norm(actual[:2] - planned[:2]) * 1000),
                 vertical_err_mm=float((actual[2] - planned[2]) * 1000), grasp_drift_mm=ex.grasp_drift() * 1000,
                 grasp_rot_drift_deg=ex.grasp_rot_drift(), tip_lever_mm=lever * 1000,
                 half_clearance_mm=float(c.features["fit_clear"] / 2 * 1000))
        print(json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}), flush=True)
        with out.open("a") as f:
            f.write(json.dumps(r) + "\n")
    env.close()
