"""Reachability diagnostic for the generic generator: instantiate random primitives for one effector at an evaluation start, run each
in the simulator and report whether the TCP reaches its pre-contact pose, how long navigation takes, and the stall / force outcome."""
import sys, json, numpy as np, torch
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.envs.effectors import EffectorGeometry
from opportunistic_play.envs.robot_controller import robot_force
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import aggregate_pairs, PAIR_IDX
from opportunistic_play.play.generic_primitives import GenericContactGenerator
from opportunistic_play.planning.evaluation import goal_set, start_pose
from opportunistic_play.cli import load_config
eff = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 30
cfg = load_config("src/opportunistic_play/configs/phase22_step.yaml")
env = make_env(eff, step=True, render=False, step_spec=cfg["step_spec"]); u = env.unwrapped; g = EffectorGeometry(eff)
gen = GenericContactGenerator(g, u.obj, horizon=15, step=None, rng=np.random.default_rng(0)); mask = g.fixed_aperture is not None
tr = goal_set(1, seed=1234)[0]; p0, q0, Rs = start_pose(tr, u.obj); u.set_start(p0, q0, 0.0); env.reset(seed=1000); gen.step = u.step_geometry()
saved = u.get_state_dict(); out = []
for i in range(n):
    u.set_state_dict(saved); m = u.measure(); agg = aggregate_pairs(m)
    th = gen.sample_theta(m); c = gen.instantiate(m, th)
    if c is None:
        out.append(dict(ok=False)); continue
    wps = c["wps"]; nn = c["meta"]["n_nav"]; k = 0; reached_pre = None; touched = None; fmax = 0.0; moved = 0.0; R0 = wxyz_to_R(m["q"])
    for t in range(70):
        cc = gen.from_waypoints(m, wps[k:], c["jaw"], "screw", c["expected"], "done", None, c["meta"])
        if cc is None:
            break
        a = cc["actions"][0]
        env.step(torch.as_tensor(a)[None]); m = u.measure(); agg = aggregate_pairs(m); fmax = max(fmax, robot_force(m))
        tcp_R = wxyz_to_R(m["tcp_q"])
        while k < len(wps) - 1 and np.linalg.norm(wps[k][0] - m["tcp_p"]) < 0.012 and (wps[k][1] * tcp_R.inv()).magnitude() < 0.15:
            k += 1
        if reached_pre is None and k >= nn + 1:
            reached_pre = t
        if touched is None and agg["active"][PAIR_IDX["robot"]]:
            touched = t
        if k == len(wps) - 1 and np.linalg.norm(m["tcp_p"] - wps[-1][0]) < 0.012:
            break
    dR = (wxyz_to_R(m["q"]) * R0.inv()).magnitude()
    # residuals to the pre-contact waypoint if never reached
    pre = wps[nn]; dp = float(np.linalg.norm(pre[0] - m["tcp_p"])); dr = float((pre[1] * wxyz_to_R(m["tcp_q"]).inv()).magnitude())
    out.append(dict(ok=True, n_nav=nn, reached_pre=reached_pre, touched=touched, ticks=t + 1, fmax=round(fmax, 1), rot_deg=round(float(np.degrees(dR)), 1), leg2=th.get("leg2"), face=c["meta"]["theta"]["face"], tool_z=round(float(pre[1].apply([0, 0, 1.0])[2]), 2), res_p=round(dp, 3), res_r=round(dr, 2), pre_z=round(float(pre[0][2]), 3)))
ok = [o for o in out if o["ok"]]
print(eff, "instantiated", len(ok), "/", n, "reached pre-contact", sum(o["reached_pre"] is not None for o in ok), "touched", sum(o["touched"] is not None for o in ok), "fmax>60", sum(o["fmax"] > 60 for o in ok), "rot>10deg", sum(o["rot_deg"] > 10 for o in ok))
import collections
print("unreached by face:", collections.Counter(o["face"] for o in ok if o["reached_pre"] is None), "reached by face:", collections.Counter(o["face"] for o in ok if o["reached_pre"] is not None))
for o in ok[:14]:
    print(o)
