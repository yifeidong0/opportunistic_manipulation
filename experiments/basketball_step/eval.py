"""Held-out evaluation and diagnostic videos.

  eval.py run   --condition spatula --ckpt results/spatula/seed1/checkpoints/final.pt --out results/spatula/seed1
      100 held-out scene seeds (task_config eval), deterministic policy -> metrics/eval_heldout.json; then renders the
      best / typical / failed episodes (re-simulated alone with the same seed; the clip label shows the outcome of the
      replay itself) into videos/.
  eval.py sbs   --ckpts skillet=... spatula=... plate=... bare_gripper=... --seed 100000 --out results/side_by_side.mp4
      one matched held-out scene seed, all four conditions side by side.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import gymnasium as gym
import imageio
import numpy as np
import torch
from PIL import Image, ImageDraw

from mani_skill.vector.wrappers.gymnasium import ManiSkillVectorEnv

import bstep.env as E
from train_ppo import Agent, evaluate

MAX_STEPS = E.TASK["sim"]["max_episode_steps"]


SMALL_GPU = False


def make(condition, n, render=False):
    env = gym.make("BasketballStep-v0", num_envs=n, obs_mode="state", control_mode="pd_ee_delta_pose", reward_mode="dense",
                   sim_backend="physx_cuda", condition=condition, render_mode="rgb_array" if render else None,
                   small_gpu_mem=SMALL_GPU or n <= 8)
    return ManiSkillVectorEnv(env, n, ignore_terminations=True, record_metrics=True)


@torch.no_grad()
def evaluate_cpu(agent, condition, seeds):
    """Same metrics as train_ppo.evaluate on the CPU backend (one env, seeds in sequence)."""
    from train_ppo import classify, H_STEP
    env = gym.make("BasketballStep-v0", num_envs=1, obs_mode="state", control_mode="pd_ee_delta_pose", reward_mode="dense",
                   sim_backend="physx_cpu", condition=condition)
    per_env = []
    for s in seeds:
        obs, _ = env.reset(seed=int(s))
        end, ret = None, 0.0
        for t in range(MAX_STEPS):
            a = agent.get_action(torch.as_tensor(obs, device="cuda", dtype=torch.float32), deterministic=True).cpu()
            obs, r, term, trunc, info = env.step(torch.clamp(a, -1, 1))
            ret += float(r[0])
            if bool(info["success"][0]) or bool(info["fail"][0]) or t == MAX_STEPS - 1:
                end = {k: (v.cpu().numpy() if torch.is_tensor(v) else v) for k, v in info.items()}
                break
        per_env.append(dict(seed=int(s), outcome=classify(end, 0), peak_h=float(end["peak_h"][0]), crossed=bool(end["crossed"][0]),
                            ep_len=t + 1, ret=ret, slip_t_max=float(end["slip_t_max"][0])))
    env.close()
    oc = [r["outcome"] for r in per_env]
    summ = dict(backend="physx_cpu", success_rate=float(np.mean([o == "success" for o in oc])),
                crossing_rate=float(np.mean([r["crossed"] for r in per_env])), peak_h_mean=float(np.mean([r["peak_h"] for r in per_env])),
                peak_h_max=float(np.max([r["peak_h"] for r in per_env])), ep_len_mean=float(np.mean([r["ep_len"] for r in per_env])),
                outcomes={c: oc.count(c) for c in sorted(set(oc))})
    return summ, per_env


def load_agent(env, ckpt):
    a = Agent(env.single_observation_space.shape[0], env.single_action_space.shape[0]).cuda()
    if ckpt:
        a.load_state_dict(torch.load(ckpt, map_location="cuda"))
    a.eval()
    return a


def label(frame, lines):
    im = Image.fromarray(frame)
    d = ImageDraw.Draw(im)
    for i, s in enumerate(lines):
        d.rectangle([4, 4 + 16 * i, 8 + 7 * len(s), 19 + 16 * i], fill=(255, 255, 255))
        d.text((6, 5 + 16 * i), s, fill=(0, 0, 0))
    return np.asarray(im)


@torch.no_grad()
def rollout_frames(condition, agent_ckpt, seed, tag, extra_hold=10):
    env = make(condition, 1, render=True)
    agent = load_agent(env, agent_ckpt)
    obs, _ = env.reset(seed=[seed])
    frames, outcome, peak, t_end = [], "timeout", 0.0, MAX_STEPS
    for t in range(MAX_STEPS):
        a = agent.get_action(obs, deterministic=True)
        obs, r, term, trunc, info = env.step(torch.clamp(a, -1, 1))
        peak = max(peak, float(info["peak_h"][0]))
        if outcome == "timeout":
            if bool(info["success"][0]):
                outcome, t_end = "SUCCESS (stable landing)", t + 1
            elif bool(info["fail"][0]):
                outcome, t_end = ("tool dropped" if bool(info["tool_dropped"][0]) else "ball out of workspace"), t + 1
        f = env.render()[0].cpu().numpy().astype(np.uint8)
        frames.append(label(f, [f"{condition} | {tag} | held-out seed {seed}", f"t={t / 20:.2f}s  ball h={float(info['h'][0]):.3f} m  peak={peak:.3f} m",
                                f"outcome: {outcome}"]))
        if outcome != "timeout" and t + 1 >= t_end + extra_hold:
            break
    env.close()
    return frames, dict(seed=seed, outcome=outcome, peak_h=peak, t_end=t_end)


def write_mp4(path, frames, fps=20):
    path.parent.mkdir(parents=True, exist_ok=True)
    imageio.mimwrite(str(path), frames, fps=fps, quality=7, macro_block_size=8)


def cmd_run(a):
    out = Path(a.out)
    ev = E.TASK["eval"]
    seeds = list(range(ev["seeds_start"], ev["seeds_start"] + ev["num_seeds"]))
    global SMALL_GPU
    SMALL_GPU = a.small_gpu_mem
    if a.backend == "cpu":
        agent = Agent(112, 7).cuda()
        agent.load_state_dict(torch.load(a.ckpt, map_location="cuda")); agent.eval()
        summ, per_env = evaluate_cpu(agent, a.condition, seeds)
    else:
        env = make(a.condition, len(seeds))
        agent = load_agent(env, a.ckpt)
    if a.backend == "cpu":
        pass
    else:
        summ, per_env, _ = evaluate(agent, env, seeds, MAX_STEPS)
        summ["backend"] = "physx_cuda"
        env.close()
    (out / "metrics").mkdir(parents=True, exist_ok=True)
    (out / "metrics" / f"eval_heldout{'_cpu' if a.backend == 'cpu' else ''}.json").write_text(json.dumps(dict(ckpt=a.ckpt, summary=summ, per_env=per_env), indent=1))
    print(a.condition, summ["success_rate"], summ["outcomes"], flush=True)
    if a.no_video:
        return
    key = lambda r: (r["outcome"] == "success", r["peak_h"] + (0.5 if r["crossed"] else 0), -r["ep_len"])
    ranked = sorted(per_env, key=key)
    picks = {"best": ranked[-1], "typical": ranked[len(ranked) // 2], "failed": next((r for r in ranked if r["outcome"] != "success"), ranked[0])}
    clips = {}
    for tag, r in picks.items():
        frames, res = rollout_frames(a.condition, a.ckpt, r["seed"], f"{tag} (held-out eval)")
        write_mp4(out / "videos" / f"{tag}_seed{r['seed']}.mp4", frames)
        clips[tag] = dict(batch_eval=r, replay=res, file=f"videos/{tag}_seed{r['seed']}.mp4")
        print(tag, res, flush=True)
    (out / "videos" / "clips.json").write_text(json.dumps(clips, indent=1))


def cmd_sbs(a):
    ck = dict(kv.split("=", 1) for kv in a.ckpts)
    cols, info = [], {}
    for cond in ("skillet", "spatula", "plate", "bare_gripper"):
        if cond in ck:
            frames, res = rollout_frames(cond, ck[cond], a.seed, "matched seed", extra_hold=MAX_STEPS)
            cols.append(frames)
            info[cond] = res
    n = max(len(c) for c in cols)
    cols = [c + [c[-1]] * (n - len(c)) for c in cols]
    grid = [np.concatenate([c[t] for c in cols], 1) for t in range(n)]
    if len(cols) == 4:   # 2 x 2
        grid = [np.concatenate([np.concatenate([cols[0][t], cols[1][t]], 1), np.concatenate([cols[2][t], cols[3][t]], 1)], 0) for t in range(n)]
    write_mp4(Path(a.out), grid)
    Path(a.out).with_suffix(".json").write_text(json.dumps(info, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run")
    r.add_argument("--condition", required=True)
    r.add_argument("--ckpt", default=None)
    r.add_argument("--out", required=True)
    r.add_argument("--no-video", action="store_true")
    r.add_argument("--backend", default="gpu", choices=["gpu", "cpu"])
    r.add_argument("--small-gpu-mem", action="store_true", help="small PhysX buffers (side process next to training)")
    s = sp.add_parser("sbs")
    s.add_argument("--ckpts", nargs="+", required=True)
    s.add_argument("--seed", type=int, default=E.TASK["eval"]["seeds_start"])
    s.add_argument("--out", required=True)
    a = ap.parse_args()
    cmd_run(a) if a.cmd == "run" else cmd_sbs(a)
