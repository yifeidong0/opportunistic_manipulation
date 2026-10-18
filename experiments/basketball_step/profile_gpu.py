"""Profile GPU-vectorized simulation throughput and memory for num_envs in {64, 128, 256, 512} (sec. 5).

  python profile_gpu.py --condition skillet --num-envs 64 128 256 512 --out results/profile.json
Each size runs in a fresh subprocess (PhysX GPU memory is not released inside one process).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path


def one(condition, n, steps):
    import gymnasium as gym
    import numpy as np
    import pynvml
    import torch
    import os
    import bstep.env  # noqa: F401
    env = gym.make("BasketballStep-v0", num_envs=n, obs_mode="state", control_mode="pd_ee_delta_pose", reward_mode="dense",
                   sim_backend="physx_cuda", condition=condition)
    env.reset(seed=0)
    a = torch.zeros(n, 7, device="cuda")
    a[:, -1] = 1.0
    for _ in range(5):
        env.step(a)
    torch.cuda.synchronize()
    t = time.time()
    for _ in range(steps):
        a[:, :6] = torch.rand(n, 6, device="cuda") * 2 - 1
        obs, r, term, trunc, info = env.step(a)
    torch.cuda.synchronize()
    dt = time.time() - t
    pynvml.nvmlInit()
    h = pynvml.nvmlDeviceGetHandleByIndex(0)
    mem = sum(p.usedGpuMemory or 0 for p in pynvml.nvmlDeviceGetComputeRunningProcesses(h) if p.pid == os.getpid()) / 2 ** 30
    finite = bool(torch.isfinite(obs).all())
    print(json.dumps(dict(condition=condition, num_envs=n, sps=n * steps / dt, gpu_mem_gb=mem, obs_finite=finite,
                          ball_z_mean=float(info["ball_z"].mean()))), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition", default="skillet")
    ap.add_argument("--num-envs", type=int, nargs="+", default=[64, 128, 256, 512])
    ap.add_argument("--steps", type=int, default=60)
    ap.add_argument("--out", default=None)
    ap.add_argument("--child", type=int, default=None)
    a = ap.parse_args()
    if a.child is not None:
        one(a.condition, a.child, a.steps)
        sys.exit(0)
    rows = []
    for n in a.num_envs:
        r = subprocess.run([sys.executable, __file__, "--condition", a.condition, "--child", str(n), "--steps", str(a.steps)],
                           capture_output=True, text=True)
        line = [l for l in r.stdout.splitlines() if l.startswith("{")]
        rows.append(json.loads(line[-1]) if line else dict(num_envs=n, error=r.stderr[-800:]))
        print(rows[-1], flush=True)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(rows, indent=1))
