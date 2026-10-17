"""Render each task's initial scene (smoke test): python scripts/smoke_scene.py <task> <seed>"""
import sys
from pathlib import Path

import imageio
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bdex.envs.base import make_env  # noqa: E402
from bdex.envs.tasks import TASKS  # noqa: E402

task, seed = sys.argv[1], int(sys.argv[2])
spec = TASKS[task][0](seed)
env = make_env(spec)
env.reset(seed=seed)
for _ in range(10):
    env.step(np.concatenate([env.unwrapped.agent.robot.get_qpos()[0, :7].numpy(), [1.0]]))
out = Path("results/smoke"); out.mkdir(parents=True, exist_ok=True)
img = env.render()[0].numpy()
imageio.imwrite(out / f"{task}_{seed}.png", img)
print(TASKS[task][1](spec, env.unwrapped.target.pose.p[0].numpy(), env.unwrapped.target.pose.q[0].numpy()))
print({k: round(float(v), 4) if isinstance(v, float) else v for k, v in spec.params.items()})
