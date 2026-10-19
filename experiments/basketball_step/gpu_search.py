"""Fallback stage A on the GPU backend: random search of plan parameters around a base setting, each candidate on
the same batch of training seeds (one small GPU env reused). Appends to results/scripted/<condition>/gpu_search.jsonl.

  python gpu_search.py --condition bare_gripper --base "dict(...)" --n 24 --seeds 2000 2008 --rng 0
"""
import argparse, json, time
from pathlib import Path
import gymnasium as gym
import numpy as np
import torch
from mani_skill.vector.wrappers.gymnasium import ManiSkillVectorEnv
import bstep.env as E
from scripted import PlanParams, ScriptedPlan

VARY = dict(lift_speed_cap=[0.3, 0.45, 0.6, 0.8], pitch_deg=[15, 20, 25, 30, 35], f_max=[15, 20, 25, 35, 50],
            transfer_angle_deg=[10, 15, 20, 25, 30], lift_clear=[0.0, 0.02, 0.04], z_insert=[0.006, 0.008, 0.01, 0.013],
            insert_beyond=[-0.02, 0.0, 0.02, 0.04], lat_gain=[1.0, 2.0, 3.0, 4.0], push_depth=[0.005, 0.01, 0.02])


def run(env, venv, prm, seeds):
    obs, _ = venv.reset(seed=seeds)
    plan = ScriptedPlan(env, PlanParams(**prm))
    n = len(seeds)
    done = torch.zeros(n, dtype=torch.bool, device=obs.device); succ = done.clone()
    peak = torch.zeros(n, device=obs.device); cross = done.clone()
    for t in range(E.TASK["sim"]["max_episode_steps"]):
        obs, rew, term, trunc, info = venv.step(plan(obs))
        if "final_info" in info:
            info = {k: (torch.where(info["_final_info"], info["final_info"][k], v) if torch.is_tensor(v) and v.dim() == 1 and k in info["final_info"] else v) for k, v in info.items()}
        live = ~done
        succ |= live & info["success"]; cross |= live & info["crossed"]
        peak = torch.where(live, info["peak_h"], peak)
        done |= live & (info["success"] | info["fail"])
    return float(succ.float().mean()), float(peak.mean()), float(cross.float().mean())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--seeds", type=int, nargs=2, default=[2000, 2008])
    ap.add_argument("--rng", type=int, default=0)
    ap.add_argument("--vary", default=",".join(VARY))
    a = ap.parse_args()
    seeds = list(range(*a.seeds))
    env = gym.make("BasketballStep-v0", num_envs=len(seeds), obs_mode="state", control_mode="pd_ee_delta_pose", reward_mode="dense",
                   sim_backend="physx_cuda", condition=a.condition, small_gpu_mem=True)
    venv = ManiSkillVectorEnv(env, len(seeds), ignore_terminations=True, record_metrics=True)
    base = eval(a.base)
    rng = np.random.RandomState(a.rng)
    out = Path("results/scripted") / a.condition
    out.mkdir(parents=True, exist_ok=True)
    keys = a.vary.split(",")
    with open(out / "gpu_search.jsonl", "a") as f:
        for k in range(a.n + 1):
            prm = dict(base)
            if k > 0:
                for key in keys:
                    if rng.rand() < 0.4:
                        prm[key] = float(rng.choice(VARY[key]))
            t0 = time.time()
            s, p, c = run(env, venv, prm, seeds)
            rec = dict(params=prm, succ=s, peak=p, crossed=c, seeds=a.seeds, dt=time.time() - t0)
            f.write(json.dumps(rec) + "\n"); f.flush()
            print(k, round(s, 3), round(p, 3), round(c, 3), {kk: prm[kk] for kk in keys if kk in prm and prm[kk] != base.get(kk)}, flush=True)
