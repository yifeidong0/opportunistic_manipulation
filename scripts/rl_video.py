"""Record the groove-turn episode of one held-out scene with the default and the CEM-learned execution parameters.

  python scripts/rl_video.py --task coin_lock --seed 201 -> results/rl/<task>/video_s<seed>_{default,learned}.mp4
"""
import argparse, json, sys
from pathlib import Path

import imageio

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bdex.affordances.candidates import evaluate_slot, find_slots  # noqa: E402
from bdex.assets.tools import grasp_set, tool_grasps  # noqa: E402
from bdex.envs.base import make_env  # noqa: E402
from bdex.envs.tasks import TASKS, planner_for, stage_motion  # noqa: E402
from bdex.eval.episode import left_tool_obbs, measured_B, tool_table  # noqa: E402
from bdex.execution.controller import Executor  # noqa: E402
from bdex.execution.rollout import run_stage  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--task", default="coin_lock")
ap.add_argument("--seed", type=int, default=201)
a = ap.parse_args()
d = Path("results/rl") / a.task
opt = json.loads((d / "options.json").read_text())[str(a.seed)]
learned = json.loads((d / "summary.json").read_text())["learned_skill"]
for arm, skill in (("default", {}), ("learned", learned)):
    spec = TASKS[a.task][0](a.seed)
    env = make_env(spec, render=True)
    env.reset(seed=a.seed)
    ex = Executor(env, record_every=3)
    ex.hold(10)
    _, _, b3 = measured_B(ex)
    pl = planner_for(spec, ex.reachable, left_tool_obbs(spec, ex))
    req = stage_motion(spec, 1, b3, B_T=ex.target_T(), skill=skill)
    idx, tool = tool_table(spec)[opt["tool"]]
    g = [g for g in tool_grasps(tool, grasp_set(3, tuple(spec.params.get("grasp_modes", ("top", "pencil"))))) if g.grasp_id == opt["grasp"]][0]
    c = evaluate_slot(pl, tool, g, opt["flip"], opt["bi"], find_slots(pl.b_boxes)[opt["slot"]], req)
    run_stage(ex, c, tool, idx)
    p, q, _ = measured_B(ex)
    e = TASKS[a.task][1](spec, p, q)
    out = d / f"video_s{a.seed}_{arm}.mp4"
    imageio.mimsave(out, ex.log.frames, fps=13)
    (d / f"video_s{a.seed}_{arm}.json").write_text(json.dumps(dict(tool=opt["tool"], grasp=opt["grasp"], skill=skill,
                                                                  yaw_err_deg=e["yaw_err_deg"], success=bool(e["stage1"]))))
    print(arm, opt["tool"], round(e["yaw_err_deg"], 2), e["stage1"], out, flush=True)
    env.close()
