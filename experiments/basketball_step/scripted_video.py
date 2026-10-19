"""Render a scripted-plan rollout (fallback stage A) to mp4 with a label overlay.

  python scripted_video.py --condition bare_gripper --seed 100003 --backend cpu --params "dict(...)" --out results/videos/x.mp4
"""
import argparse
import json
from pathlib import Path

import gymnasium as gym
import numpy as np
import torch

import bstep.env as E
from eval import label, write_mp4
from scripted import PlanParams, ScriptedPlan

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--backend", default="cpu", choices=["cpu", "gpu"])
    ap.add_argument("--params", required=True)
    ap.add_argument("--tag", default="scripted plan (fallback A)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    env = gym.make("BasketballStep-v0", condition=a.condition, num_envs=1, obs_mode="state", control_mode="pd_ee_delta_pose",
                   reward_mode="dense", render_mode="rgb_array", sim_backend="physx_cpu" if a.backend == "cpu" else "physx_cuda",
                   small_gpu_mem=True)
    obs, _ = env.reset(seed=a.seed)
    plan = ScriptedPlan(env, PlanParams(**eval(a.params)))
    frames, outcome, peak, t_end = [], "timeout", 0.0, None
    for t in range(E.TASK["sim"]["max_episode_steps"]):
        obs, r, term, trunc, info = env.step(plan(obs))
        peak = max(peak, float(info["peak_h"][0]))
        if outcome == "timeout" and (bool(info["success"][0]) or bool(info["fail"][0])):
            outcome = "SUCCESS (stable landing)" if bool(info["success"][0]) else "failure"
            t_end = t
        f = env.render()[0].cpu().numpy().astype(np.uint8)
        frames.append(label(f, [f"{a.condition} | {a.tag} | {'CPU' if a.backend == 'cpu' else 'GPU'} PhysX | held-out seed {a.seed}",
                                f"t={t / 20:.2f}s  ball h={float(info['h'][0]):.3f} m  peak={peak:.3f} m  phase {int(plan.phase[0])}",
                                f"outcome: {outcome}"]))
        if t_end is not None and t > t_end + 15:
            break
    write_mp4(Path(a.out), frames)
    Path(a.out).with_suffix(".json").write_text(json.dumps(dict(seed=a.seed, backend=a.backend, outcome=outcome, peak_h=peak,
                                                                 steps=len(frames)), indent=1))
    print(a.out, outcome, peak)
