"""Geometric screen of all (tool, grasp, face, B-face) candidates for one stage: python scripts/probe_candidates.py task seed stage"""
import sys, time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bdex.assets.tools import grasp_set  # noqa: E402
from bdex.envs.tasks import TASKS, planner_for, stage_motion  # noqa: E402
from bdex.geometry import quat_yaw  # noqa: E402

task, seed, stage = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
spec = TASKS[task][0](seed)
p, q = spec.target.pose
pl = planner_for(spec)
req = stage_motion(spec, stage, (p[0], p[1], quat_yaw(np.asarray(q))))
t = time.time()
C = pl.enumerate(spec.tools, grasp_set(3, modes=tuple(spec.params.get("grasp_modes", ("top", "pencil")))), req)
print(len(C), "candidates", round(time.time() - t, 1), "s")
by = defaultdict(Counter)
for c in C:
    by[c.tool_id]["FEASIBLE" if c.feasible else c.reason.split(":")[0]] += 1
for k, v in by.items():
    print(f"{k:16s}", dict(v))
for c in C:
    if c.feasible:
        print(c.cid, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in c.features.items()})
        break
