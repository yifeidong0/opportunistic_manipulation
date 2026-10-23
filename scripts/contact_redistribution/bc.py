"""Behaviour cloning from the planner demonstrations into the PPO Agent (actor: MSE on clipped actions of counted
successful episodes; critic: Monte-Carlo returns of the sparse reward; log-std -1.5). Closed-loop evaluation of the
BC policy from the ORIGINAL start distribution is done by train_student_rl.py --total-timesteps 0.

  python bc.py --demos results/contact_redistribution/demos/cuboid_01_jaw --out results/contact_redistribution/rl/bc/bc.pt
"""
import argparse
import glob
import json
from pathlib import Path

import numpy as np
import torch

from train_student_rl import Agent


def load(demo_dir, gamma=0.99, reward_scale=0.1, split="train"):
    O, A, G = [], [], []
    n = 0
    for f in sorted(glob.glob(str(Path(demo_dir) / "ep_*.npz"))):
        d = np.load(f)
        if str(d["split"]) != split:
            continue
        rew = d["rew"]; T = len(rew)
        g = np.zeros(T, np.float32); acc = 0.0
        for t in reversed(range(T)):
            acc = rew[t] * reward_scale + gamma * acc; g[t] = acc
        O.append(d["obs"]); A.append(np.clip(d["act"], -1, 1)); G.append(g); n += 1
    if not O:
        return np.zeros((0, 1), np.float32), np.zeros((0, 7), np.float32), np.zeros(0, np.float32), 0
    return np.concatenate(O), np.concatenate(A), np.concatenate(G), n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--demos", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--iters", type=int, default=4000)
    ap.add_argument("--batch", type=int, default=2048)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    torch.manual_seed(a.seed); np.random.seed(a.seed)
    O, A, G, n_tr = load(a.demos)
    Ov, Av, Gv, n_va = load(a.demos, split="val")
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    O, A, G, Ov, Av = (torch.as_tensor(x, device=dev) for x in (O, A, G, Ov, Av))
    agent = Agent(O.shape[1], A.shape[1]).to(dev)
    opt = torch.optim.Adam(agent.parameters(), lr=a.lr)
    log = []
    for it in range(a.iters):
        i = torch.randint(0, len(O), (a.batch,), device=dev)
        la = ((agent.actor_mean(O[i]) - A[i]) ** 2).mean()
        lc = ((agent.critic(O[i]).view(-1) - G[i]) ** 2).mean()
        opt.zero_grad(); (la + lc).backward(); opt.step()
        if it % 500 == 0 or it == a.iters - 1:
            with torch.no_grad():
                lv = ((agent.actor_mean(Ov) - Av) ** 2).mean().item() if len(Ov) and Ov.shape[1] == O.shape[1] else float("nan")
            log.append(dict(it=it, actor_mse=float(la), critic_mse=float(lc), val_actor_mse=lv)); print(log[-1], flush=True)
    with torch.no_grad():
        agent.actor_logstd.fill_(-1.5)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    torch.save(agent.state_dict(), a.out)
    Path(a.out).with_suffix(".json").write_text(json.dumps(dict(n_train_eps=n_tr, n_val_eps=n_va, steps_train=int(len(O)), steps_val=int(len(Ov)), log=log), indent=1))
