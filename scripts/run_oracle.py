"""Closed-loop two-stage episode with chosen stage tools/grasps (oracle feasibility demos).

  python scripts/run_oracle.py <task> <seed> <stage1 cid-prefix> [<stage2 cid-prefix>] [--video out.mp4]
"""
import argparse, json, sys
from pathlib import Path

import imageio

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bdex.envs.base import make_env  # noqa: E402
from bdex.envs.tasks import TASKS  # noqa: E402
from bdex.eval.episode import first_feasible, run_stage_closed_loop  # noqa: E402
from bdex.execution.controller import Executor  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("task"); ap.add_argument("seed", type=int); ap.add_argument("c1"); ap.add_argument("c2", nargs="?")
ap.add_argument("--video"); ap.add_argument("--verbose", action="store_true"); ap.add_argument("--every", type=int, default=3)
ap.add_argument("--budget", type=int, default=3)
a = ap.parse_args()
spec = TASKS[a.task][0](a.seed)
env = make_env(spec)
env.reset(seed=a.seed)
ex = Executor(env, record_every=a.every if a.video else 0)
ex.hold(10)
for stage, pref in ((1, a.c1), (2, a.c2)):
    if not pref:
        break
    R = run_stage_closed_loop(spec, ex, stage, first_feasible(pref), a.budget, a.verbose)
    print(f"stage {stage}: {R.n_feasible}/{R.n_candidates} feasible, success={R.success}, attempts={len(R.attempts)}")
    for at in R.attempts:
        print("  ", at.get("cid"), json.dumps(at.get("eval"), default=float), "F_fix", round(at.get("max_f_tool_fixture", 0), 1))
    if not R.success:
        break
if a.video and ex.log.frames:
    Path(a.video).parent.mkdir(parents=True, exist_ok=True)
    imageio.mimsave(a.video, ex.log.frames, fps=20 // a.every * 2)
    print("video", a.video, len(ex.log.frames))
