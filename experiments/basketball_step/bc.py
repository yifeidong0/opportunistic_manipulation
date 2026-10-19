"""Fallback stage B (part 1): behavior cloning from GPU-simulated scripted demonstrations.

Uses the PPO Agent architecture (train_ppo.Agent) so the result initializes BC -> PPO directly:
  * actor_mean: MSE regression to the demo actions (already in the PPO action representation, clipped to [-1, 1]) on
    successful episodes, up to the step where the episode ended;
  * critic: regression to Monte-Carlo discounted returns (reward_scale 0.1, gamma 0.99) on all demo steps, so PPO
    fine-tuning does not start from a random value function;
  * actor_logstd set to -1.5 (std 0.22) for every dimension, i.e. moderate exploration around the cloned behavior.

  python bc.py --demos results/demos_gpu/bare_gripper --out results/bare_gripper_bc/bc.pt
"""
import argparse
import glob
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

from train_ppo import Agent


def load(demo_dir, gamma=0.99, reward_scale=0.1):
    O, A, G, keep = [], [], [], []
    stats = dict(files=0, episodes=0, success_episodes=0)
    for f in sorted(glob.glob(str(Path(demo_dir) / "ep_*.npz"))):   # CPU-sim demos (make_demos.py): one episode per file
        d = np.load(f)
        rew = d["rew"]
        T = len(rew)
        success = bool(d["term"][-1]) and T < 300 and rew[-1] > 1.0
        g = np.zeros(T, dtype=np.float32)
        acc = 0.0
        for t in reversed(range(T)):
            acc = rew[t] * reward_scale + gamma * acc
            g[t] = acc
        O.append(d["obs"]); A.append(np.clip(d["act"], -1, 1)); G.append(g); keep.append(np.full(T, success))
        stats["files"] += 1; stats["episodes"] += 1; stats["success_episodes"] += int(success)
    for f in sorted(glob.glob(str(Path(demo_dir) / "gpu_*.npz"))):
        d = np.load(f)
        obs, act, rew, done = d["obs"], d["act"], d["rew"], d["done"]   # (n, T, ...) ; done = already ended BEFORE step t
        n, T = rew.shape
        stats["files"] += 1
        stats["episodes"] += n
        stats["success_episodes"] += int(d["success"].sum())
        for i in range(n):
            valid = ~done[i]
            Ti = int(valid.sum())
            g = np.zeros(Ti, dtype=np.float32)
            acc = 0.0
            for t in reversed(range(Ti)):
                acc = rew[i, t] * reward_scale + gamma * acc
                g[t] = acc
            O.append(obs[i, :Ti]); A.append(np.clip(act[i, :Ti], -1, 1)); G.append(g)
            keep.append(np.full(Ti, bool(d["success"][i])))
    return np.concatenate(O), np.concatenate(A), np.concatenate(G), np.concatenate(keep), stats


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--demos", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--iters", type=int, default=6000)
    ap.add_argument("--batch", type=int, default=4096)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--demos2", nargs="*", default=[], help="additional demo dirs")
    ap.add_argument("--all-steps", action="store_true", help="clone every step (DART data: labels are clean expert actions)")
    a = ap.parse_args()
    torch.manual_seed(a.seed); np.random.seed(a.seed)
    parts = [load(d) for d in [a.demos] + a.demos2]
    O, A, G, keep = (np.concatenate([p[k] for p in parts]) for k in range(4))
    stats = {k: sum(p[4][k] for p in parts) for k in parts[0][4]}
    if a.all_steps:
        keep = np.ones_like(keep)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    O, A, G, keep = (torch.as_tensor(x, device=dev) for x in (O, A, G, keep))
    agent = Agent(O.shape[1], A.shape[1]).to(dev)
    opt_a = torch.optim.Adam(agent.actor_mean.parameters(), lr=a.lr)
    opt_c = torch.optim.Adam(agent.critic.parameters(), lr=a.lr)
    Os, As = O[keep], A[keep]
    log = []
    for it in range(a.iters):
        i = torch.randint(0, len(Os), (a.batch,), device=dev)
        la = ((agent.actor_mean(Os[i]) - As[i]) ** 2).mean()
        opt_a.zero_grad(); la.backward(); opt_a.step()
        j = torch.randint(0, len(O), (a.batch,), device=dev)
        lc = ((agent.critic(O[j]).view(-1) - G[j]) ** 2).mean()
        opt_c.zero_grad(); lc.backward(); opt_c.step()
        if it % 500 == 0 or it == a.iters - 1:
            log.append(dict(it=it, actor_mse=float(la), critic_mse=float(lc)))
            print(log[-1], flush=True)
    with torch.no_grad():
        agent.actor_logstd.fill_(-1.5)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    torch.save(agent.state_dict(), a.out)
    Path(a.out).with_suffix(".json").write_text(json.dumps(dict(stats, steps_success=int(len(Os)), steps_all=int(len(O)), log=log), indent=1))
