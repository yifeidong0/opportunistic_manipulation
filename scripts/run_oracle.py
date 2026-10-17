"""Run a two-stage episode with explicitly chosen stage candidates (oracle feasibility demos).

  python scripts/run_oracle.py <task> <seed> <stage1 cid-prefix> <stage2 cid-prefix> [--video out.mp4]
A cid prefix like "hook_thin_long|top-34mm" picks the first geometrically feasible candidate matching it.
"""
import argparse, json, sys, time
from pathlib import Path

import imageio
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bdex.assets.tools import grasp_set  # noqa: E402
from bdex.envs.base import make_env  # noqa: E402
from bdex.envs.tasks import TASKS, planner_for, stage_motion  # noqa: E402
from bdex.execution.controller import Executor  # noqa: E402
from bdex.execution.rollout import run_stage  # noqa: E402
from bdex.geometry import T_pq, quat_yaw  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("task"); ap.add_argument("seed", type=int); ap.add_argument("c1"); ap.add_argument("c2", nargs="?")
ap.add_argument("--video"); ap.add_argument("--verbose", action="store_true"); ap.add_argument("--every", type=int, default=3)
a = ap.parse_args()
make, ev = TASKS[a.task]
spec = make(a.seed)
env = make_env(spec)
env.reset(seed=a.seed)
ex = Executor(env, record_every=a.every if a.video else 0)
ex.hold(10)
tools = {t.tool_id: (i, t) for i, t in enumerate(spec.tools)}
res = []
for stage, pref in ((1, a.c1), (2, a.c2)):
    if not pref:
        break
    p, q = T_pq(ex.target_T())
    pl = planner_for(spec)
    req = stage_motion(spec, stage, (p[0], p[1], quat_yaw(q)))
    tid = pref.split("|")[0]
    t0 = time.time()
    C = [c for c in pl.enumerate([tools[tid][1]], grasp_set(3), req) if c.cid.startswith(pref)]
    feas = [c for c in C if c.feasible]
    print(f"stage {stage}: {len(C)} matching, {len(feas)} feasible ({time.time() - t0:.1f}s)", flush=True)
    if not feas:
        print(" reasons:", sorted({c.reason for c in C})[:6]); break
    c = feas[0]
    out = run_stage(ex, c, tools[tid][1], tools[tid][0], verbose=a.verbose)
    p, q = T_pq(ex.target_T())
    e = ev(spec, p, q)
    out.update(cid=c.cid, features=c.features, eval=e)
    res.append(out)
    print(json.dumps({k: v for k, v in out.items() if k not in ("features",)}, default=float))
if a.video and ex.log.frames:
    Path(a.video).parent.mkdir(parents=True, exist_ok=True)
    imageio.mimsave(a.video, ex.log.frames, fps=20 // a.every * 2)
    print("video", a.video, len(ex.log.frames))
