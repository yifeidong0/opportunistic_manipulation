"""Run a scripted plan on the GPU simulator (same backend as PPO / evaluation), batched over seeds.

  python scripted_gpu.py --condition bare_gripper --seeds 100000 100025 --params "dict(...)" [--record DIR]
"""
import argparse, json
from pathlib import Path
import gymnasium as gym
import numpy as np
import torch
from mani_skill.vector.wrappers.gymnasium import ManiSkillVectorEnv
import bstep.env as E
from scripted import PlanParams, ScriptedPlan

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition", required=True)
    ap.add_argument("--seeds", type=int, nargs=2, required=True)
    ap.add_argument("--params", required=True)
    ap.add_argument("--record", default=None)
    a = ap.parse_args()
    seeds = list(range(*a.seeds))
    n = len(seeds)
    env = gym.make("BasketballStep-v0", num_envs=n, obs_mode="state", control_mode="pd_ee_delta_pose", reward_mode="dense",
                   sim_backend="physx_cuda", condition=a.condition, small_gpu_mem=True)
    venv = ManiSkillVectorEnv(env, n, ignore_terminations=True, record_metrics=True)
    obs, _ = venv.reset(seed=seeds)
    plan = ScriptedPlan(env, PlanParams(**eval(a.params)))
    done = torch.zeros(n, dtype=torch.bool, device=obs.device)
    succ = torch.zeros(n, dtype=torch.bool, device=obs.device)
    peak = torch.zeros(n, device=obs.device)
    T = E.TASK["sim"]["max_episode_steps"]
    buf = dict(obs=[], act=[], rew=[], next_obs=[], done=[])
    for t in range(T):
        act = plan(obs)
        nobs, rew, term, trunc, info = venv.step(act)
        if "final_info" in info:      # time-limit auto-reset: keep the finished episode's info
            m = info["_final_info"]
            info = {k: (torch.where(m, info["final_info"][k], v) if torch.is_tensor(v) and v.dim() == 1 and k in info["final_info"] else v)
                    for k, v in info.items()}
        if a.record:
            for k, v in (("obs", obs), ("act", act), ("rew", rew), ("next_obs", nobs), ("done", done.clone())):
                buf[k].append(v.cpu().numpy())
        obs = nobs
        live = ~done
        succ |= live & info["success"]
        peak = torch.where(live, info["peak_h"], peak)
        done |= live & (info["success"] | info["fail"])
    res = dict(condition=a.condition, backend="physx_cuda", n=n, success_rate=float(succ.float().mean()),
               peak_h_mean=float(peak.mean()), per_seed=[dict(seed=s, success=bool(x), peak_h=float(p)) for s, x, p in zip(seeds, succ.cpu(), peak.cpu())])
    print(json.dumps({k: v for k, v in res.items() if k != "per_seed"}))
    if a.record:
        d = Path(a.record); d.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(d / f"gpu_{a.seeds[0]}_{a.seeds[1]}.npz", **{k: np.stack(v, 1) for k, v in buf.items()},
                            success=succ.cpu().numpy(), seeds=np.array(seeds))
        (d / f"gpu_{a.seeds[0]}_{a.seeds[1]}.json").write_text(json.dumps(res, indent=1))
