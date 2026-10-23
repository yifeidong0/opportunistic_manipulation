"""Gate 5 / 9.1 — collect at most 12 successful planner-generated student demonstrations from distinct starts.

The plan (best verified plan of a method, from plans.json) is executed by the state-conditioned PlanRunner on the
policy action space in the CPU simulator, one episode per start seed; every episode is validated by its own physics
rollout (success predicate of the env). Successful episodes are saved (obs, act, rew, done, success, env snapshots
every `--snap` steps for the reset bank) until the hard cap; failures are logged, never counted. Train / validation
split by start seed (every 4th successful start -> validation).

  python generate_student_demos.py --plans results/contact_redistribution/plans/cuboid_01_jaw_wall/plans.json --method functional --cap 12
Output: results/contact_redistribution/demos/<cuboid>_<effector>/{ep_<seed>.npz, bank.npz, summary.json}
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch

from bdex.contact_redistribution.executor import PlanRunner
from bdex.envs.cube_contact_transfer import CFG_DIR, make_env


def run_episode(env, runner, P, seed, snap_every):
    u = env.unwrapped
    obs, _ = env.reset(seed=int(seed))
    runner.set_plans(torch.as_tensor(P[None]))
    O, A, R, D, snaps = [], [], [], [], []
    ended = False
    info = None
    for t in range(200):
        if t % snap_every == 0 and not ended:
            snaps.append(dict(t=t, cube_p=u.cube.pose.p[0].numpy().copy(), cube_q=u.cube.pose.q[0].numpy().copy(),
                              cube_v=u.cube.linear_velocity[0].numpy().copy(), cube_w=u.cube.angular_velocity[0].numpy().copy(),
                              qpos=u.agent.robot.get_qpos()[0].numpy().copy(), qvel=u.agent.robot.get_qvel()[0].numpy().copy(),
                              yaw0=float(u.yaw0[0]), yaw_goal=float(u.yaw_goal[0]), xy0=u.xy0[0].numpy().copy(), phase=int(runner.phase[0])))
        o = obs[0].numpy().copy()
        obs, r, term, trunc, info, a = runner.step()
        O.append(o); A.append(a[0].numpy().copy()); R.append(float(r[0])); D.append(ended)
        if not ended and (bool(info["success"][0]) or bool(info["fail"][0])):
            ended = True
            T_end = t + 1
    T_end = T_end if ended else 200
    return dict(obs=np.array(O[:T_end], np.float32), act=np.array(A[:T_end], np.float32), rew=np.array(R[:T_end], np.float32),
                success=bool(info["success"][0]), fail=bool(info["fail"][0]), yaw_err_deg=float(info["yaw_err_deg"][0]),
                steps=T_end, snaps=[s for s in snaps if s["t"] < T_end])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plans", required=True)
    ap.add_argument("--method", default="functional")
    ap.add_argument("--cap", type=int, default=12)
    ap.add_argument("--max-tries", type=int, default=48)
    ap.add_argument("--seed0", type=int, default=5000)
    ap.add_argument("--snap", type=int, default=5)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    plans = json.loads(Path(a.plans).read_text())
    r = plans["methods"][a.method]
    P = np.array(r["P"], np.float32)
    cfg_kw = dict(cuboid=plans["cuboid"], effector=plans["effector"], wall=plans["wall"])
    out = Path(a.out or f"results/contact_redistribution/demos/{plans['cuboid']}_{plans['effector'].replace(':', '-')}")
    out.mkdir(parents=True, exist_ok=True)
    env = make_env(1, "physx_cpu", render=False, **cfg_kw)
    u = env.unwrapped
    fg = json.loads((CFG_DIR / "finger_geometry.json").read_text())
    runner = PlanRunner(env, u.dims, fg)
    rows, n_ok = [], 0
    bank = dict(cube_p=[], cube_q=[], cube_v=[], cube_w=[], qpos=[], qvel=[], yaw0=[], yaw_goal=[], xy0=[], ep=[], t=[], phase=[])
    for k in range(a.max_tries):
        seed = a.seed0 + k
        ep = run_episode(env, runner, P, seed, a.snap)
        split = "val" if (n_ok % 4 == 3) else "train"
        rows.append(dict(seed=seed, success=ep["success"], fail=ep["fail"], yaw_err_deg=ep["yaw_err_deg"], steps=ep["steps"], counted=ep["success"] and n_ok < a.cap,
                         split=split if ep["success"] else None))
        print(seed, "success" if ep["success"] else "FAIL", round(ep["yaw_err_deg"], 1), ep["steps"], flush=True)
        if ep["success"] and n_ok < a.cap:
            np.savez_compressed(out / f"ep_{seed}.npz", obs=ep["obs"], act=ep["act"], rew=ep["rew"], success=True, seed=seed, split=split)
            if split == "train":
                for s in ep["snaps"]:
                    for key in ("cube_p", "cube_q", "cube_v", "cube_w", "qpos", "qvel", "yaw0", "yaw_goal", "xy0"):
                        bank[key].append(s[key])
                    bank["ep"].append(seed); bank["t"].append(s["t"]); bank["phase"].append(s["phase"])
            n_ok += 1
        if n_ok >= a.cap:
            break
    np.savez_compressed(out / "bank.npz", **{k: np.array(v) for k, v in bank.items()})
    summ = dict(plan_source=a.plans, method=a.method, P=P.tolist(), cap=a.cap, n_success_counted=n_ok, n_tries=len(rows),
                n_train=sum(1 for r in rows if r.get("split") == "train" and r["counted"]), n_val=sum(1 for r in rows if r.get("split") == "val" and r["counted"]),
                bank_entries=len(bank["t"]), episodes=rows, note="hard cap on counted successful demonstrations; failures logged, not used")
    (out / "summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps({k: v for k, v in summ.items() if k != "episodes"}, indent=1))


if __name__ == "__main__":
    main()
