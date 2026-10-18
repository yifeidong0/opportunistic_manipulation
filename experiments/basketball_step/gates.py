"""Environment gate (sec. 5 gate 1) and reward gate (gate 4). Writes gates.json.

Environment gate (real physics, ball placed by the test harness only, robot parked):
  E1 drop the ball from 0.5 m: it bounces and settles at z = R on the floor, no explosion;
  E2 roll the ball at 1.0 m/s toward the riser: the vertical face stops it (center never beyond x_edge - R);
  E3 drop the ball onto the platform: it settles at z = H + R, the step pushes up with ~m g, and the success predicate
     (with the 0.5 s hold) becomes true with the robot not touching the ball;
  E4 contact-force sign convention: ball resting on the ground gets +z force ~ m g from the ground.
Reward gate (synthetic ball-state trajectories through the shared reward functions in bstep/reward.py):
  landing > {riser jam, tool-only lift above the floor, over the edge then falling back, idle}; the jam must not rank
  above landing, and transient height alone must not earn the success bonus.
"""

from __future__ import annotations

import json

import gymnasium as gym
import numpy as np
import sapien
import torch

import bstep.env as E
from bstep import reward as R

EXP = E.EXP


def env_gate():
    env = gym.make("BasketballStep-v0", condition="bare_gripper", num_envs=1, obs_mode="state", control_mode="pd_ee_delta_pose")
    env.reset(seed=0)
    u = env.unwrapped
    g = u.geom
    a = np.zeros(7, dtype=np.float32)
    a[6] = 1.0
    out = {}

    def place(p, v=(0, 0, 0)):
        u.ball.set_pose(sapien.Pose(p=p))
        u.ball.set_linear_velocity(torch.tensor([v], dtype=torch.float32))
        u.ball.set_angular_velocity(torch.zeros(1, 3))

    place([-0.5, 0.3, 0.5])
    zs = []
    for _ in range(60):
        _, _, _, _, info = env.step(a)
        zs.append(float(u.ball.pose.p[0, 2]))
    bounces = int(np.sum(np.diff(np.sign(np.diff(zs))) > 0))
    out["E1_drop"] = dict(final_z=round(zs[-1], 4), max_z_after_first_contact=round(max(zs[10:]), 3), bounces=bounces,
                          ok=abs(zs[-1] - g.R) < 0.005 and max(zs) < 0.55)
    fz = float(info["f_step_z"][0])
    f_ground = u._m["f_ground"][0].numpy()
    out["E4_force_sign"] = dict(f_ground_on_ball=np.round(f_ground, 2).tolist(), mg=round(u.m_ball * 9.81, 2),
                                ok=abs(f_ground[2] - u.m_ball * 9.81) < 0.5)

    place([-0.5, 0.0, g.R], v=(1.0, 0, 0))
    xs = []
    for _ in range(60):
        env.step(a)
        xs.append(float(u.ball.pose.p[0, 0]))
    out["E2_riser_blocks"] = dict(max_x=round(max(xs), 4), limit=round(g.x_edge - g.R, 4), final_x=round(xs[-1], 4),
                                  ok=max(xs) <= g.x_edge - g.R + 0.003)

    place([g.x_t, 0.0, g.H + g.R + 0.08])
    hist = []
    for _ in range(60):
        _, _, _, _, info = env.step(a)
        hist.append((float(u.ball.pose.p[0, 2]), float(info["f_step_z"][0]), bool(info["success"][0]), bool(info["landed"][0])))
    out["E3_platform_support"] = dict(final_z=round(hist[-1][0], 4), expected=g.H + g.R, f_step_z=round(hist[-1][1], 2),
                                      success_reached=any(h[2] for h in hist),
                                      first_success_step=next((i for i, h in enumerate(hist) if h[2]), None),
                                      ok=abs(hist[-1][0] - (g.H + g.R)) < 0.005 and any(h[2] for h in hist))
    env.close()
    return out


def rollout_return(traj, w, gamma, g: R.Geom, succ, hold, mass):
    """Episode return of a synthetic trajectory, mirroring BasketballStepEnv.reward_terms/evaluate."""
    T = len(traj)
    p = torch.tensor([s["p"] for s in traj], dtype=torch.float32)
    v = torch.tensor([s.get("v", [0, 0, 0]) for s in traj], dtype=torch.float32)
    wv = torch.zeros(T, 3)
    fs = torch.tensor([s.get("f_step", [0, 0, 0]) for s in traj], dtype=torch.float32)
    ft = torch.tensor([s.get("f_tool", [0, 0, 0]) for s in traj], dtype=torch.float32)
    fg = torch.zeros(T, 3)
    sup = torch.tensor([s.get("support", False) for s in traj])
    lc = R.landed_now(p, v, wv, fs, ft, fg, g, succ, mass)["landed"]
    phig, phih = R.phi_goal(p, g), R.phi_height(p, g)
    ret, dret, comp, stable, hmax, succ_t = 0.0, 0.0, dict(goal=0.0, lift=0.0, contact=0.0, success=0.0, time=0.0), 0, 0.0, None
    for t in range(1, T):
        stable = stable + 1 if lc[t] else 0
        hs = float(phih[t]) if sup[t] else 0.0
        terms = dict(goal=float(R.pbrs(phig[t], phig[t - 1], gamma)), lift=float(R.pbrs(phih[t], phih[t - 1], gamma)),
                     contact=max(0.0, hs - hmax), success=float(stable == hold), collision=0.0, drop=0.0, action=0.0)
        hmax = max(hmax, hs)
        r = float(R.total_reward({k: torch.tensor(x) for k, x in terms.items()}, w))
        ret += r
        dret += gamma ** (t - 1) * r
        for k in ("goal", "lift", "contact", "success"):
            comp[k] += w[k] * terms[k]
        comp["time"] -= w["time"]
        if stable >= hold:
            succ_t = t
            break                                   # success terminates the episode
    return round(ret, 3), round(dret, 3), {k: round(x, 3) for k, x in comp.items()}, succ_t


def reward_gate():
    t = E.TASK
    w = E.load_condition("spatula")["reward"]["weights"]
    g = R.Geom(x_edge=t["step"]["x_edge"], H=t["step"]["height"], R=t["ball"]["radius"], y_t=0.0,
               x_t=t["step"]["x_edge"] + t["ball"]["radius"] + t["target"]["x_offset"], clear=t["target"]["clear_margin"])
    mg = t["ball"]["mass"] * 9.81
    hold = int(round(t["success"]["hold_time"] * t["sim"]["control_freq"]))
    x0, Rb, H = g.x_edge - g.R - 0.03, g.R, g.H
    N = t["sim"]["max_episode_steps"]
    lerp = lambda a, b, n: [list(np.asarray(a) + (np.asarray(b) - np.asarray(a)) * i / (n - 1)) for i in range(n)]
    trajs = {}
    path = lerp([x0, 0, Rb], [x0, 0, H + Rb + 0.03], 60) + lerp([x0, 0, H + Rb + 0.03], [g.x_t, 0, H + Rb + 0.03], 40) \
        + lerp([g.x_t, 0, H + Rb + 0.03], [g.x_t, 0, H + Rb], 10)
    land = [dict(p=q, f_tool=[0, 0, mg], support=True) for q in path] + \
           [dict(p=[g.x_t, 0, H + Rb], f_step=[0, 0, mg])] * (N - len(path))
    trajs["landing"] = land
    jam = lerp([x0, 0, Rb], [g.x_edge - Rb, 0, Rb + 0.10], 40)
    trajs["riser_jam"] = [dict(p=q, f_step=[-5, 0, 0], f_tool=[5, 0, mg]) for q in jam] + \
                         [dict(p=jam[-1], f_step=[-5, 0, 0], f_tool=[5, 0, mg])] * (N - 40)
    up = lerp([x0, 0, Rb], [x0, 0, H + Rb + 0.10], 60)
    trajs["tool_only_lift"] = [dict(p=q, f_tool=[0, 0, mg], support=True) for q in up] + \
                              [dict(p=up[-1], f_tool=[0, 0, mg], support=True)] * (N - 60)
    fall = path[:100] + lerp([g.x_edge + 0.02, 0, H + Rb + 0.03], [x0 - 0.1, 0, Rb], 15)
    trajs["over_edge_then_fall"] = [dict(p=q, f_tool=[0, 0, mg], support=i < 100) for i, q in enumerate(fall)] + \
                                   [dict(p=fall[-1])] * (N - len(fall))
    trajs["on_platform_held_by_tool"] = [dict(p=q, f_tool=[0, 0, mg], support=True) for q in path] + \
                                        [dict(p=[g.x_t, 0, H + Rb], f_step=[0, 0, 0.5 * mg], f_tool=[0, 0, 0.5 * mg], support=True)] * (N - len(path))
    trajs["idle"] = [dict(p=[x0, 0, Rb], f_ground=[0, 0, mg])] * N
    out = {}
    for name, tr in trajs.items():
        for wc in (w["contact"], 0.0):
            ww = dict(w, contact=wc)
            ret, dret, comp, st = rollout_return(tr, ww, 0.99, g, t["success"], hold, t["ball"]["mass"])
            out[f"{name}{'' if wc else '__w_contact0'}"] = dict(return_=ret, discounted_return=dret, components=comp, success_step=st)
    ok = True
    for sfx in ("", "__w_contact0"):
        for key in ("return_", "discounted_return"):
            land_r = out["landing" + sfx][key]
            others = [v[key] for k, v in out.items() if not k.startswith("landing") and k.endswith(sfx) and (sfx or "__" not in k)]
            ok &= all(land_r > o + 5 for o in others)
    ok = ok and out["riser_jam"]["return_"] < out["landing"]["return_"] \
        and all(v["success_step"] is None for k, v in out.items() if not k.startswith("landing"))
    return dict(trajectories=out, ok=ok, rule="landing beats every non-landing trajectory by > 5 in undiscounted and discounted (0.99) return, with and without the contact term; only landing triggers success")


if __name__ == "__main__":
    res = dict(env_gate=env_gate(), reward_gate=reward_gate())
    (EXP / "gates.json").write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    for k, v in res["env_gate"].items():
        print(k, v)
    for k, v in res["reward_gate"]["trajectories"].items():
        print(f"{k:40s} return {v['return_']:8.2f} disc {v['discounted_return']:7.2f} success_step {v['success_step']} {v['components']}")
    print("reward gate ok:", res["reward_gate"]["ok"])
