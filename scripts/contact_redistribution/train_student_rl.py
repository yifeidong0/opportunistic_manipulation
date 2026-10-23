"""Gate 5 / 9.2 — fixed-effector PPO on CubeContactTransfer-v0 (CleanRL-style, ported from the basketball-step
trainer = ManiSkill v3.0.1 baseline). Variants of the plan's ablation matrix:
  A  --init none        --bank none                          from-scratch reference
  B  --init bc.pt       --bank none                          value of the optimizer demonstrations
  C  --init bc.pt       --bank bank.npz --bank-mode uniform  reset coverage
  D  --init bc.pt       --bank bank.npz --bank-mode guided   AlphaNIST-style success-guided reset sampling
  F  any of the above with --reward dense                    sparse vs shaped
Primary reward: sparse binary success (+10) with a small action regularizer and a failure penalty; evaluation ALWAYS
from the original held-out start distribution (heldout friction set, seeds 100000+), never from bank resets.

  python train_student_rl.py --variant B --init results/contact_redistribution/rl/bc/bc.pt --out results/contact_redistribution/rl/B_seed1
"""

from __future__ import annotations

import json
import os
import random
import time
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

import gymnasium as gym
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import tyro
from torch.distributions.normal import Normal

from mani_skill.utils import gym_utils
from mani_skill.vector.wrappers.gymnasium import ManiSkillVectorEnv

import bdex.envs.cube_contact_transfer as E


@dataclass
class Args:
    variant: str = "A"
    cuboid: str = "cuboid_01"
    effector: str = "jaw"
    wall: str = "wall"
    reward: str = "sparse"
    init: Optional[str] = None
    bank: Optional[str] = None
    bank_mode: str = "uniform"
    bank_frac: float = 0.5
    seed: int = 1
    out: str = "results/contact_redistribution/rl/run"
    total_timesteps: int = 1_500_000
    learning_rate: float = 3e-4
    num_envs: int = 256
    num_eval_envs: int = 50
    num_steps: int = 50
    gamma: float = 0.99
    gae_lambda: float = 0.95
    num_minibatches: int = 8
    update_epochs: int = 4
    norm_adv: bool = True
    clip_coef: float = 0.2
    ent_coef: float = 0.0
    vf_coef: float = 0.5
    max_grad_norm: float = 0.5
    target_kl: float = 0.1
    reward_scale: float = 0.1
    eval_milestones: tuple = (0, 250_000, 500_000, 1_000_000, 1_500_000, 2_000_000, 3_000_000)


def layer_init(layer, std=np.sqrt(2), bias_const=0.0):
    torch.nn.init.orthogonal_(layer.weight, std)
    torch.nn.init.constant_(layer.bias, bias_const)
    return layer


class Agent(nn.Module):
    def __init__(self, n_obs, n_act):
        super().__init__()
        self.critic = nn.Sequential(layer_init(nn.Linear(n_obs, 256)), nn.Tanh(), layer_init(nn.Linear(256, 256)), nn.Tanh(),
                                    layer_init(nn.Linear(256, 256)), nn.Tanh(), layer_init(nn.Linear(256, 1)))
        self.actor_mean = nn.Sequential(layer_init(nn.Linear(n_obs, 256)), nn.Tanh(), layer_init(nn.Linear(256, 256)), nn.Tanh(),
                                        layer_init(nn.Linear(256, 256)), nn.Tanh(), layer_init(nn.Linear(256, n_act), std=0.01 * np.sqrt(2)))
        self.actor_logstd = nn.Parameter(torch.ones(1, n_act) * -0.5)
        with torch.no_grad():                       # jaw dimension starts closed with low noise (pushing effector)
            self.actor_mean[-1].bias[-1] = 1.0
            self.actor_logstd[0, -1] = -1.5

    def get_value(self, x):
        return self.critic(x)

    def get_action(self, x, deterministic=False):
        mean = self.actor_mean(x)
        if deterministic:
            return mean
        return Normal(mean, torch.exp(self.actor_logstd.expand_as(mean))).sample()

    def get_action_and_value(self, x, action=None):
        mean = self.actor_mean(x)
        probs = Normal(mean, torch.exp(self.actor_logstd.expand_as(mean)))
        if action is None:
            action = probs.sample()
        return action, probs.log_prob(action).sum(1), probs.entropy().sum(1), self.critic(x)


def make_env(args, n, ignore_terminations, heldout=False):
    env = gym.make("CubeContactTransfer-v0", num_envs=n, obs_mode="state", control_mode="pd_ee_delta_pose", reward_mode=args.reward,
                   sim_backend="physx_cuda", cuboid=args.cuboid, effector=args.effector, wall=args.wall, heldout=heldout, small_gpu_mem=n <= 64)
    return ManiSkillVectorEnv(env, n, ignore_terminations=ignore_terminations, record_metrics=True)


KEYS = ("success", "fail", "yaw_err_deg", "d_xy", "tilt_deg", "physics_violation", "unsafe_impulse", "fell", "wall_contacted", "n_transitions",
        "max_f_robot", "yaw_progress", "yaw_strict")


def classify(end, i):
    if end["success"][i] > 0.5:
        return "success"
    if end["physics_violation"][i] > 0.5:
        return "physics_violation"
    if end["unsafe_impulse"][i] > 0.5:
        return "unsafe_impulse"
    if end["fell"][i] > 0.5:
        return "fell_or_left_workspace"
    if end["yaw_err_deg"][i] <= 10:
        return "yaw_ok_not_settled"
    if end["yaw_progress"][i] > 0.5:
        return "partial_rotation"
    return "no_rotation"


@torch.no_grad()
def evaluate(agent, eval_envs, seeds, max_steps):
    n = len(seeds)
    obs, info = eval_envs.reset(seed=list(seeds))
    done = torch.zeros(n, dtype=torch.bool, device=obs.device)
    ep_len = torch.full((n,), max_steps, device=obs.device)
    frozen = {k: torch.zeros(n, device=obs.device) for k in KEYS}
    ret = torch.zeros(n, device=obs.device)
    for t in range(max_steps):
        a = agent.get_action(obs, deterministic=True)
        obs, rew, term, trunc, info = eval_envs.step(torch.clamp(a, -1, 1))
        if "final_info" in info:
            m = info["_final_info"]
            info = {k: (torch.where(m.view(-1, *([1] * (v.dim() - 1))), info["final_info"][k], v)
                        if torch.is_tensor(v) and k in info["final_info"] and torch.is_tensor(info["final_info"][k])
                        and info["final_info"][k].shape == v.shape else v) for k, v in info.items()}
        live = ~done
        ret += rew * live
        for k in KEYS:
            frozen[k] = torch.where(live, info[k].float(), frozen[k])
        newly = live & (info["success"] | info["fail"])
        ep_len = torch.where(newly, torch.full_like(ep_len, t + 1), ep_len)
        done |= newly
        if bool(done.all()):
            break
    end = {k: v.cpu().numpy() for k, v in frozen.items()}
    classes = [classify(end, i) for i in range(n)]
    per_env = [dict(seed=int(s), outcome=c, yaw_err_deg=float(end["yaw_err_deg"][i]), d_xy=float(end["d_xy"][i]), ep_len=int(ep_len[i]), ret=float(ret[i]),
                    max_f_robot=float(end["max_f_robot"][i]), wall=bool(end["wall_contacted"][i] > 0.5)) for i, (s, c) in enumerate(zip(seeds, classes))]
    summary = dict(success_rate=float(np.mean(end["success"])), strict_yaw_rate=float(np.mean(end["yaw_strict"])), fail_rate=float(np.mean(end["fail"])),
                   yaw_err_deg_mean=float(np.mean(end["yaw_err_deg"])), yaw_err_deg_median=float(np.median(end["yaw_err_deg"])),
                   d_xy_mean=float(np.mean(end["d_xy"])), tilt_deg_mean=float(np.mean(end["tilt_deg"])), wall_used_rate=float(np.mean(end["wall_contacted"])),
                   n_transitions_mean=float(np.mean(end["n_transitions"])), max_f_robot_max=float(np.max(end["max_f_robot"])),
                   ep_len_mean=float(ep_len.float().mean()), return_mean=float(ret.mean()), outcomes={c: classes.count(c) for c in sorted(set(classes))})
    return summary, per_env


def main():
    args = tyro.cli(Args)
    out = Path(args.out)
    for d in ("checkpoints", "config", "metrics"):
        (out / d).mkdir(parents=True, exist_ok=True)
    batch_size = args.num_envs * args.num_steps
    minibatch_size = batch_size // args.num_minibatches
    num_iterations = args.total_timesteps // batch_size
    random.seed(args.seed); np.random.seed(args.seed); torch.manual_seed(args.seed)
    device = torch.device("cuda")
    envs = make_env(args, args.num_envs, ignore_terminations=False)
    eval_envs = make_env(args, args.num_eval_envs, ignore_terminations=True, heldout=True)
    u = envs.unwrapped
    if args.bank:
        b = np.load(args.bank)
        u.set_reset_bank({k: b[k] for k in ("cube_p", "cube_q", "cube_v", "cube_w", "qpos", "qvel", "yaw0", "yaw_goal", "xy0")}, args.bank_mode, args.bank_frac)
        u.bank_rng = np.random.default_rng(args.seed)
    max_steps = gym_utils.find_max_episode_steps_value(envs._env)
    ev = u.cfg["eval"]
    eval_seeds = list(range(ev["heldout_seeds_start"], ev["heldout_seeds_start"] + min(ev["heldout_num"], args.num_eval_envs)))
    cfg = dict(args=asdict(args), task=u.cfg, obs_dim=int(envs.single_observation_space.shape[0]), act_dim=int(envs.single_action_space.shape[0]),
               max_episode_steps=max_steps, eval_seeds=[eval_seeds[0], eval_seeds[-1]], bank_entries=int(u.bank["cube_p"].shape[0]) if u.bank is not None else 0)
    (out / "config" / "config.json").write_text(json.dumps(cfg, indent=1, default=str))
    mlog = open(out / "metrics" / "metrics.jsonl", "a")

    def log(rec):
        mlog.write(json.dumps(rec) + "\n"); mlog.flush()

    agent = Agent(envs.single_observation_space.shape[0], envs.single_action_space.shape[0]).to(device)
    if args.init:
        agent.load_state_dict(torch.load(args.init, map_location=device))
    optimizer = optim.Adam(agent.parameters(), lr=args.learning_rate, eps=1e-5)
    obs = torch.zeros((args.num_steps, args.num_envs) + envs.single_observation_space.shape, device=device)
    actions = torch.zeros((args.num_steps, args.num_envs) + envs.single_action_space.shape, device=device)
    logprobs = torch.zeros((args.num_steps, args.num_envs), device=device)
    rewards, dones, values = torch.zeros_like(logprobs), torch.zeros_like(logprobs), torch.zeros_like(logprobs)
    global_step = 0
    start = time.time()
    next_obs, _ = envs.reset(seed=args.seed)
    next_done = torch.zeros(args.num_envs, device=device)
    milestones = sorted(set([m for m in args.eval_milestones if m <= args.total_timesteps] + [args.total_timesteps]))
    next_ms = 0
    ep_stats = defaultdict(list)

    def run_eval(tag_step):
        t0 = time.time()
        summ, per_env = evaluate(agent, eval_envs, eval_seeds, max_steps)
        summ.update(step=tag_step, wall_s=time.time() - start, eval_s=time.time() - t0)
        (out / "metrics" / f"eval_{tag_step}.json").write_text(json.dumps(dict(summary=summ, per_env=per_env), indent=1))
        torch.save(agent.state_dict(), out / "checkpoints" / f"ckpt_{tag_step}.pt")
        log(dict(kind="eval", **summ))
        print(f"[eval {tag_step}] success {summ['success_rate']:.2f} strict {summ['strict_yaw_rate']:.2f} yaw {summ['yaw_err_deg_mean']:.1f} fail {summ['fail_rate']:.2f} {summ['outcomes']}", flush=True)

    for iteration in range(1, num_iterations + 1):
        while next_ms < len(milestones) and global_step >= milestones[next_ms]:
            agent.eval(); run_eval(milestones[next_ms]); next_ms += 1
        agent.eval()
        final_values = torch.zeros((args.num_steps, args.num_envs), device=device)
        t_roll = time.time()
        for step in range(args.num_steps):
            global_step += args.num_envs
            obs[step] = next_obs; dones[step] = next_done
            with torch.no_grad():
                action, logprob, _, value = agent.get_action_and_value(next_obs)
                values[step] = value.flatten()
            actions[step] = action; logprobs[step] = logprob
            next_obs, reward, term, trunc, infos = envs.step(torch.clamp(action, -1, 1))
            next_done = torch.logical_or(term, trunc).to(torch.float32)
            rewards[step] = reward.view(-1) * args.reward_scale
            if "final_info" in infos:
                fi, mask = infos["final_info"], infos["_final_info"]
                for k, v in fi["episode"].items():
                    ep_stats[k].append(v[mask].float().mean().item())
                for k in ("success", "fail", "yaw_err_deg", "wall_contacted"):
                    ep_stats[k].append(fi[k][mask].float().mean().item())
                orig = fi["bank_id"][mask] < 0
                if orig.any():
                    ep_stats["success_original_starts"].append(fi["success"][mask][orig].float().mean().item())
                if u.bank is not None:
                    u.update_bank_stats(fi["bank_id"][mask], fi["success"][mask])
                with torch.no_grad():
                    final_values[step, torch.arange(args.num_envs, device=device)[mask]] = agent.get_value(infos["final_observation"][mask]).view(-1)
        t_roll = time.time() - t_roll
        with torch.no_grad():
            next_value = agent.get_value(next_obs).reshape(1, -1)
            advantages = torch.zeros_like(rewards)
            lastgaelam = 0
            for t in reversed(range(args.num_steps)):
                if t == args.num_steps - 1:
                    next_not_done, nextvalues = 1.0 - next_done, next_value
                else:
                    next_not_done, nextvalues = 1.0 - dones[t + 1], values[t + 1]
                real_next_values = next_not_done * nextvalues + final_values[t]
                delta = rewards[t] + args.gamma * real_next_values - values[t]
                advantages[t] = lastgaelam = delta + args.gamma * args.gae_lambda * next_not_done * lastgaelam
            returns = advantages + values
        b_obs = obs.reshape((-1,) + envs.single_observation_space.shape)
        b_logprobs, b_actions = logprobs.reshape(-1), actions.reshape((-1,) + envs.single_action_space.shape)
        b_adv, b_ret, b_val = advantages.reshape(-1), returns.reshape(-1), values.reshape(-1)
        agent.train()
        b_inds = np.arange(batch_size)
        clipfracs = []
        for epoch in range(args.update_epochs):
            np.random.shuffle(b_inds)
            for s0 in range(0, batch_size, minibatch_size):
                mb = b_inds[s0:s0 + minibatch_size]
                _, newlogprob, entropy, newvalue = agent.get_action_and_value(b_obs[mb], b_actions[mb])
                logratio = newlogprob - b_logprobs[mb]
                ratio = logratio.exp()
                with torch.no_grad():
                    approx_kl = ((ratio - 1) - logratio).mean()
                    clipfracs.append(((ratio - 1.0).abs() > args.clip_coef).float().mean().item())
                if args.target_kl is not None and approx_kl > args.target_kl:
                    break
                mb_adv = b_adv[mb]
                if args.norm_adv:
                    mb_adv = (mb_adv - mb_adv.mean()) / (mb_adv.std() + 1e-8)
                pg_loss = torch.max(-mb_adv * ratio, -mb_adv * torch.clamp(ratio, 1 - args.clip_coef, 1 + args.clip_coef)).mean()
                v_loss = 0.5 * ((newvalue.view(-1) - b_ret[mb]) ** 2).mean()
                entropy_loss = entropy.mean()
                loss = pg_loss - args.ent_coef * entropy_loss + v_loss * args.vf_coef
                optimizer.zero_grad(); loss.backward()
                nn.utils.clip_grad_norm_(agent.parameters(), args.max_grad_norm)
                optimizer.step()
            if args.target_kl is not None and approx_kl > args.target_kl:
                break
        sps = global_step / (time.time() - start)
        rec = dict(kind="train", step=global_step, iter=iteration, sps=sps, rollout_fps=batch_size / t_roll, v_loss=v_loss.item(), pg_loss=pg_loss.item(),
                   entropy=entropy_loss.item(), approx_kl=approx_kl.item(), clipfrac=float(np.mean(clipfracs)) if clipfracs else 0.0,
                   logstd=agent.actor_logstd.detach().cpu().numpy().round(3).tolist()[0], torch_mem_gb=torch.cuda.max_memory_allocated() / 2 ** 30)
        if u.bank is not None:
            _, p = u.bank_probs()
            rec["bank_p_mean"] = float(p.mean()); rec["bank_p_min"] = float(p.min()); rec["bank_p_max"] = float(p.max())
        for k, v in ep_stats.items():
            rec[f"ep_{k}"] = float(np.mean(v))
        ep_stats.clear()
        log(rec)
        if iteration % 5 == 1:
            print(f"it {iteration}/{num_iterations} step {global_step} sps {sps:.0f} ret {rec.get('ep_return', float('nan')):.2f} succ {rec.get('ep_success', float('nan')):.3f} "
                  f"succ_orig {rec.get('ep_success_original_starts', float('nan')):.3f} yaw {rec.get('ep_yaw_err_deg', float('nan')):.1f} kl {rec['approx_kl']:.4f}", flush=True)
    while next_ms < len(milestones):
        agent.eval(); run_eval(milestones[next_ms]); next_ms += 1
    torch.save(agent.state_dict(), out / "checkpoints" / "final.pt")
    log(dict(kind="done", step=global_step, wall_s=time.time() - start))
    envs.close(); eval_envs.close()


if __name__ == "__main__":
    main()
