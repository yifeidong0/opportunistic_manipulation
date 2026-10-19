"""State-based PPO for BasketballStep-v0, adapted from the official ManiSkill v3.0.1 baseline
(examples/baselines/ppo/ppo.py, CleanRL-style). Changes to the baseline, all condition-independent:
  * environment kwargs (condition, w_contact, gamma for the potential-based shaping) and pd_ee_delta_pose control;
  * gamma 0.99 / lambda 0.95 (300-step horizon; the baseline's 0.8 is tuned for 50-step tasks), reward_scale 0.1;
  * jaw action dimension initialized to "closed" (actor bias +1, log-std -1.5) for every condition, so random
    exploration does not open the jaws at t = 0 (the tool conditions start with the tool grasped);
  * evaluation on 100 fixed held-out scene seeds (task_config eval.seeds_start..) at the step milestones
    0, 0.25M, 0.5M, 1M, 2M (and final), deterministic actions, separate eval envs, no gradient; episode metrics
    (success, platform crossing, peak height, tool drop, failure type) are recorded per env until its first
    success/failure;
  * per-component reward logging, action-saturation fraction, GPU memory, metrics.jsonl next to tensorboard.

  python train_ppo.py --condition spatula --seed 1 --total-timesteps 2000000 --out results/spatula/seed1
"""

from __future__ import annotations

import json
import os
import random
import time
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Optional

import gymnasium as gym
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import tyro
from torch.distributions.normal import Normal
try:
    from torch.utils.tensorboard import SummaryWriter
except ImportError:          # tensorboard not installed: metrics.jsonl carries everything
    class SummaryWriter:
        def __init__(self, *a, **k): pass
        def add_scalar(self, *a, **k): pass

from mani_skill.utils import gym_utils
from mani_skill.vector.wrappers.gymnasium import ManiSkillVectorEnv

import bstep.env as E

H_STEP = E.TASK["step"]["height"]


@dataclass
class Args:
    condition: str = "bare_gripper"
    w_contact: Optional[float] = None
    seed: int = 1
    out: str = "results/run"
    torch_deterministic: bool = True
    total_timesteps: int = 2_000_000
    learning_rate: float = 3e-4
    num_envs: int = 256
    num_eval_envs: int = 100
    num_steps: int = 50
    gamma: float = 0.99
    gae_lambda: float = 0.95
    num_minibatches: int = 8
    update_epochs: int = 4
    norm_adv: bool = True
    clip_coef: float = 0.2
    clip_vloss: bool = False
    ent_coef: float = 0.0
    vf_coef: float = 0.5
    max_grad_norm: float = 0.5
    target_kl: float = 0.1
    reward_scale: float = 0.1
    eval_milestones: tuple = (0, 250_000, 500_000, 1_000_000, 2_000_000, 5_000_000, 10_000_000)
    init_checkpoint: Optional[str] = None
    """optional actor/critic initialization (fallback stage B: BC -> PPO); never used in PPO-from-scratch runs"""


def layer_init(layer, std=np.sqrt(2), bias_const=0.0):
    torch.nn.init.orthogonal_(layer.weight, std)
    torch.nn.init.constant_(layer.bias, bias_const)
    return layer


class Agent(nn.Module):
    def __init__(self, n_obs, n_act):
        super().__init__()
        self.critic = nn.Sequential(
            layer_init(nn.Linear(n_obs, 256)), nn.Tanh(), layer_init(nn.Linear(256, 256)), nn.Tanh(),
            layer_init(nn.Linear(256, 256)), nn.Tanh(), layer_init(nn.Linear(256, 1)))
        self.actor_mean = nn.Sequential(
            layer_init(nn.Linear(n_obs, 256)), nn.Tanh(), layer_init(nn.Linear(256, 256)), nn.Tanh(),
            layer_init(nn.Linear(256, 256)), nn.Tanh(), layer_init(nn.Linear(256, n_act), std=0.01 * np.sqrt(2)))
        self.actor_logstd = nn.Parameter(torch.ones(1, n_act) * -0.5)
        with torch.no_grad():                       # jaw dimension (last) starts closed, low noise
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


def make_env(args, n, ignore_terminations):
    env = gym.make("BasketballStep-v0", num_envs=n, obs_mode="state", control_mode="pd_ee_delta_pose", reward_mode="dense",
                   sim_backend="physx_cuda", condition=args.condition, w_contact=args.w_contact, gamma=args.gamma)
    return ManiSkillVectorEnv(env, n, ignore_terminations=ignore_terminations, record_metrics=True)


def classify(info_end: dict, i: int) -> str:
    if bool(info_end["success"][i]):
        return "success"
    if bool(info_end["tool_dropped"][i]):
        return "tool_dropped"
    if bool(info_end["physics_violation"][i]):
        return "physics_violation"
    if bool(info_end["ball_out"][i]):
        return "ball_out_of_workspace"
    if bool(info_end["crossed"][i]):
        return "over_platform_not_settled"
    peak = float(info_end["peak_h"][i])
    if bool(info_end["jam"][i]) and peak < H_STEP - 0.02:
        return "riser_jam"
    if peak >= 0.5 * H_STEP:
        return "lifted_then_fell"
    if peak >= 0.03:
        return "partial_lift"
    return "no_lift"


KEYS = ("success", "tool_dropped", "ball_out", "physics_violation", "crossed", "peak_h", "jam", "slip_t_max", "slip_r_max")


@torch.no_grad()
def evaluate(agent, eval_envs, seeds, max_steps, record_traj=False):
    """One episode per env from fixed seeds; each env's metrics freeze at its first success or failure."""
    n = len(seeds)
    obs, info = eval_envs.reset(seed=list(seeds))
    done = torch.zeros(n, dtype=torch.bool, device=obs.device)
    ep_len = torch.full((n,), max_steps, device=obs.device)
    frozen = {k: torch.zeros(n, device=obs.device) for k in KEYS}
    ret = torch.zeros(n, device=obs.device)
    comps = defaultdict(lambda: torch.zeros(n, device=obs.device))
    peak_path = torch.zeros(n, device=obs.device)
    traj = []
    for t in range(max_steps):
        a = agent.get_action(obs, deterministic=True)
        obs, rew, term, trunc, info = eval_envs.step(torch.clamp(a, -1, 1))
        if "final_info" in info:      # auto-reset at the time limit: use the finished episode's info, not the new one's
            m = info["_final_info"]
            info = {k: (torch.where(m.view(-1, *([1] * (v.dim() - 1))), info["final_info"][k], v)
                        if torch.is_tensor(v) and k in info["final_info"] and torch.is_tensor(info["final_info"][k])
                        and info["final_info"][k].shape == v.shape else v) for k, v in info.items()}
        live = ~done
        ret += rew * live
        for k, v in info.items():
            if k.startswith("r_"):
                comps[k] += v.float() * live
        if record_traj:
            traj.append(dict(ball=torch.stack([info["ball_x"], info["ball_y"], info["ball_z"]], -1).cpu().numpy()))
        for k in KEYS:
            frozen[k] = torch.where(live, info[k].float(), frozen[k])
        newly = live & (info["success"] | info["fail"])
        ep_len = torch.where(newly, torch.full_like(ep_len, t + 1), ep_len)
        done |= newly
        if bool(done.all()):
            break
    end = {k: v.cpu().numpy() for k, v in frozen.items()}
    end["success"] = end["success"] > 0.5
    for k in ("tool_dropped", "ball_out", "physics_violation", "crossed", "jam"):
        end[k] = end[k] > 0.5
    classes = [classify(end, i) for i in range(n)]
    per_env = [dict(seed=int(s), outcome=c, peak_h=float(end["peak_h"][i]), crossed=bool(end["crossed"][i]),
                    ep_len=int(ep_len[i]), ret=float(ret[i]), slip_t_max=float(end["slip_t_max"][i]))
               for i, (s, c) in enumerate(zip(seeds, classes))]
    summary = dict(
        success_rate=float(np.mean(end["success"])), crossing_rate=float(np.mean(end["crossed"])),
        peak_h_mean=float(np.mean(end["peak_h"])), peak_h_max=float(np.max(end["peak_h"])),
        peak_rel_step_top_max=float(np.max(end["peak_h"]) - H_STEP), tool_drop_rate=float(np.mean(end["tool_dropped"])),
        ep_len_mean=float(ep_len.float().mean()), return_mean=float(ret.mean()),
        reward_components={k: float(v.mean()) for k, v in comps.items()},
        outcomes={c: classes.count(c) for c in sorted(set(classes))})
    return summary, per_env, traj


def main():
    args = tyro.cli(Args)
    out = Path(args.out)
    (out / "checkpoints").mkdir(parents=True, exist_ok=True)
    (out / "config").mkdir(exist_ok=True)
    (out / "metrics").mkdir(exist_ok=True)
    batch_size = args.num_envs * args.num_steps
    minibatch_size = batch_size // args.num_minibatches
    num_iterations = args.total_timesteps // batch_size
    random.seed(args.seed); np.random.seed(args.seed); torch.manual_seed(args.seed)
    torch.backends.cudnn.deterministic = args.torch_deterministic
    device = torch.device("cuda")

    envs = make_env(args, args.num_envs, ignore_terminations=False)
    eval_envs = make_env(args, args.num_eval_envs, ignore_terminations=True)
    u = envs.unwrapped
    max_steps = gym_utils.find_max_episode_steps_value(envs._env)
    ev = E.TASK["eval"]
    eval_seeds = list(range(ev["seeds_start"], ev["seeds_start"] + min(ev["num_seeds"], args.num_eval_envs)))
    cfg = dict(args=asdict(args), task=E.TASK, condition_cfg=u.ccfg, weights=u.w, grasp=u.grasp,
               obs_dim=int(envs.single_observation_space.shape[0]), act_dim=int(envs.single_action_space.shape[0]),
               max_episode_steps=max_steps, eval_seeds=[eval_seeds[0], eval_seeds[-1]],
               train_seed_note="training episodes are seeded from args.seed via the ManiSkill main RNG (disjoint from eval seeds >= 100000 in practice)")
    (out / "config" / "config.json").write_text(json.dumps(cfg, indent=1, default=str))
    writer = SummaryWriter(str(out / "tb"))
    mlog = open(out / "metrics" / "metrics.jsonl", "a")

    def log(rec):
        mlog.write(json.dumps(rec) + "\n"); mlog.flush()

    agent = Agent(envs.single_observation_space.shape[0], envs.single_action_space.shape[0]).to(device)
    if args.init_checkpoint:
        agent.load_state_dict(torch.load(args.init_checkpoint, map_location=device))
    optimizer = optim.Adam(agent.parameters(), lr=args.learning_rate, eps=1e-5)

    obs = torch.zeros((args.num_steps, args.num_envs) + envs.single_observation_space.shape, device=device)
    actions = torch.zeros((args.num_steps, args.num_envs) + envs.single_action_space.shape, device=device)
    logprobs = torch.zeros((args.num_steps, args.num_envs), device=device)
    rewards = torch.zeros_like(logprobs)
    dones = torch.zeros_like(logprobs)
    values = torch.zeros_like(logprobs)

    global_step = 0
    start = time.time()
    next_obs, _ = envs.reset(seed=args.seed)
    next_done = torch.zeros(args.num_envs, device=device)
    milestones = [m for m in args.eval_milestones if m <= args.total_timesteps] + [args.total_timesteps]
    milestones = sorted(set(milestones))
    next_ms = 0
    ep_stats = defaultdict(list)
    comp_acc = defaultdict(lambda: torch.zeros(args.num_envs, device=device))
    try:
        import pynvml
        pynvml.nvmlInit()
        hdl = pynvml.nvmlDeviceGetHandleByIndex(0)
    except Exception:
        hdl = None
    gpu_peak = 0.0

    def run_eval(tag_step):
        t0 = time.time()
        summ, per_env, _ = evaluate(agent, eval_envs, eval_seeds, max_steps)
        summ.update(step=tag_step, wall_s=time.time() - start, eval_s=time.time() - t0)
        (out / "metrics" / f"eval_{tag_step}.json").write_text(json.dumps(dict(summary=summ, per_env=per_env), indent=1))
        torch.save(agent.state_dict(), out / "checkpoints" / f"ckpt_{tag_step}.pt")
        for k, v in summ.items():
            if isinstance(v, (int, float)):
                writer.add_scalar(f"eval/{k}", v, tag_step)
        log(dict(kind="eval", **summ))
        print(f"[eval {tag_step}] success {summ['success_rate']:.2f} cross {summ['crossing_rate']:.2f} "
              f"peak_h max {summ['peak_h_max']:.3f} mean {summ['peak_h_mean']:.3f} drop {summ['tool_drop_rate']:.2f} {summ['outcomes']}", flush=True)

    for iteration in range(1, num_iterations + 1):
        while next_ms < len(milestones) and global_step >= milestones[next_ms]:
            agent.eval(); run_eval(milestones[next_ms]); next_ms += 1
        agent.eval()
        final_values = torch.zeros((args.num_steps, args.num_envs), device=device)
        t_roll = time.time()
        sat = 0.0
        for step in range(args.num_steps):
            global_step += args.num_envs
            obs[step] = next_obs
            dones[step] = next_done
            with torch.no_grad():
                action, logprob, _, value = agent.get_action_and_value(next_obs)
                values[step] = value.flatten()
            actions[step] = action
            logprobs[step] = logprob
            sat += float((action[:, :6].abs() > 1.0).float().mean())
            next_obs, reward, term, trunc, infos = envs.step(torch.clamp(action, -1, 1))
            next_done = torch.logical_or(term, trunc).to(torch.float32)
            rewards[step] = reward.view(-1) * args.reward_scale
            for k, v in infos.items():
                if k.startswith("r_"):
                    comp_acc[k] += v.float()
            if "final_info" in infos:
                fi, mask = infos["final_info"], infos["_final_info"]
                for k, v in fi["episode"].items():
                    ep_stats[k].append(v[mask].float().mean().item())
                for k in ("peak_h", "crossed", "tool_dropped", "success"):
                    ep_stats[k].append(fi[k][mask].float().mean().item())
                for k in list(comp_acc):
                    ep_stats[k].append(comp_acc[k][mask].mean().item())
                    comp_acc[k][mask] = 0.0
                with torch.no_grad():
                    final_values[step, torch.arange(args.num_envs, device=device)[mask]] = \
                        agent.get_value(infos["final_observation"][mask]).view(-1)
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
        t_upd = time.time()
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
                optimizer.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(agent.parameters(), args.max_grad_norm)
                optimizer.step()
            if args.target_kl is not None and approx_kl > args.target_kl:
                break
        t_upd = time.time() - t_upd
        y_pred, y_true = b_val.cpu().numpy(), b_ret.cpu().numpy()
        var_y = np.var(y_true)
        ev_ = np.nan if var_y == 0 else 1 - np.var(y_true - y_pred) / var_y
        if hdl is not None:
            try:
                gpu_peak = max(gpu_peak, sum(p.usedGpuMemory or 0 for p in pynvml.nvmlDeviceGetComputeRunningProcesses(hdl)
                                             if p.pid == os.getpid()) / 2 ** 30)
            except Exception:
                pass
        sps = global_step / (time.time() - start)
        rec = dict(kind="train", step=global_step, iter=iteration, sps=sps, rollout_fps=batch_size / t_roll, update_s=t_upd,
                   v_loss=v_loss.item(), pg_loss=pg_loss.item(), entropy=entropy_loss.item(), approx_kl=approx_kl.item(),
                   clipfrac=float(np.mean(clipfracs)) if clipfracs else 0.0, explained_var=float(ev_),
                   action_saturation=sat / args.num_steps, jaw_mean=float(actions[..., -1].mean()),
                   logstd=agent.actor_logstd.detach().cpu().numpy().round(3).tolist()[0],
                   gpu_mem_gb=gpu_peak, torch_mem_gb=torch.cuda.max_memory_allocated() / 2 ** 30)
        for k, v in ep_stats.items():
            rec[f"ep_{k}"] = float(np.mean(v))
        ep_stats.clear()
        log(rec)
        for k, v in rec.items():
            if isinstance(v, (int, float)):
                writer.add_scalar(f"train/{k}", v, global_step)
        if iteration % 5 == 1:
            print(f"it {iteration}/{num_iterations} step {global_step} sps {sps:.0f} ret {rec.get('ep_return', float('nan')):.2f} "
                  f"succ {rec.get('ep_success', float('nan')):.3f} peak {rec.get('ep_peak_h', float('nan')):.3f} "
                  f"kl {rec['approx_kl']:.4f} ent {rec['entropy']:.2f} gpu {gpu_peak:.2f}GB", flush=True)
    while next_ms < len(milestones):
        agent.eval(); run_eval(milestones[next_ms]); next_ms += 1
    torch.save(agent.state_dict(), out / "checkpoints" / "final.pt")
    log(dict(kind="done", step=global_step, wall_s=time.time() - start, gpu_mem_gb=gpu_peak))
    envs.close(); eval_envs.close()


if __name__ == "__main__":
    main()
