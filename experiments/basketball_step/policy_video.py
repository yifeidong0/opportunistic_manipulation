"""Render one deterministic policy rollout (PPO / BC / BC->PPO checkpoint) on either PhysX backend to mp4.

  python policy_video.py --condition bare_gripper --ckpt results/bare_gripper_bc_dart/bc.pt --seed 100003 --backend cpu \
      --tag "BC (DART demos)" --out results/videos/bc_bare_cpu_seed100003.mp4
"""
import argparse
import json
from pathlib import Path

import gymnasium as gym
import numpy as np
import torch

import bstep.env as E
from eval import label, write_mp4
from train_ppo import Agent

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition", required=True)
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--backend", default="gpu", choices=["cpu", "gpu"])
    ap.add_argument("--tag", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    env = gym.make("BasketballStep-v0", condition=a.condition, num_envs=1, obs_mode="state", control_mode="pd_ee_delta_pose",
                   reward_mode="dense", render_mode="rgb_array", sim_backend="physx_cpu" if a.backend == "cpu" else "physx_cuda",
                   small_gpu_mem=True)
    agent = Agent(112, 7).cuda()
    agent.load_state_dict(torch.load(a.ckpt, map_location="cuda"))
    agent.eval()
    obs, _ = env.reset(seed=a.seed)
    frames, outcome, peak, t_end = [], "timeout (no stable landing)", 0.0, None
    with torch.no_grad():
        for t in range(E.TASK["sim"]["max_episode_steps"]):
            act = agent.get_action(torch.as_tensor(obs, dtype=torch.float32, device="cuda"), deterministic=True).clamp(-1, 1)
            obs, r, term, trunc, info = env.step(act.to(env.unwrapped.device))
            peak = max(peak, float(info["peak_h"][0]))
            if t_end is None and (bool(info["success"][0]) or bool(info["fail"][0])):
                outcome = "SUCCESS (stable landing)" if bool(info["success"][0]) else (
                    "tool dropped" if bool(info["tool_dropped"][0]) else "failure")
                t_end = t
            f = env.render()[0].cpu().numpy().astype(np.uint8)
            frames.append(label(f, [f"{a.condition} | {a.tag} | {'CPU' if a.backend == 'cpu' else 'GPU'} PhysX | held-out seed {a.seed}",
                                    f"t={t / 20:.2f}s  ball h={float(info['h'][0]):.3f} m  peak={peak:.3f} m", f"outcome: {outcome}"]))
            if t_end is not None and t > t_end + 15:
                break
    write_mp4(Path(a.out), frames)
    Path(a.out).with_suffix(".json").write_text(json.dumps(dict(seed=a.seed, backend=a.backend, ckpt=a.ckpt, outcome=outcome, peak_h=peak, steps=len(frames)), indent=1))
    print(a.out, outcome, peak)
