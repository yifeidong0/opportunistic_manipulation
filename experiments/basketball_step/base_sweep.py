"""Robot base placement sweep (part of the reachability gate): IK coverage of the task region with the shared TCP
orientation (approach +x, jaws vertical) for candidate base positions off the step footprint. Writes base_sweep.json.

Task region (TCP): x in [-0.45, 0.25], y in [-0.35, 0.05], z in [0.04, 0.55], excluding points inside the step.
"""
import json
import itertools
import numpy as np
import sapien
import gymnasium as gym
from transforms3d.quaternions import mat2quat
import bstep.env as E
from preflight_reach import IK, tcp_start_pose, seeds

env = gym.make("BasketballStep-v0", condition="bare_gripper", num_envs=1, obs_mode="state", control_mode="pd_joint_pos", ball_away=True)
env.reset(seed=0)
ik = IK(env)
_, R0 = tcp_start_pose()
pts = [p for p in itertools.product([-0.45, -0.35, -0.25, -0.15, -0.05, 0.05, 0.15, 0.25], [-0.35, -0.2, -0.05, 0.05],
                                    [0.04, 0.15, 0.27, 0.40, 0.55]) if not (p[0] > -0.02 and p[2] < 0.30)]
rng = np.random.RandomState(0)
S = seeds(rng, 6)
res = []
for bx, by in itertools.product([-0.75, -0.65, -0.55, -0.45, -0.35, -0.25, -0.10], [-0.65, -0.55, -0.45, -0.35]):
    if bx > -0.30 and by > -0.45:
        continue   # too close to the ball / step corner
    yaw = np.arctan2(0 - by, -0.1 - bx)
    ik.T_base = np.eye(4)
    c, s = np.cos(yaw), np.sin(yaw)
    ik.T_base[:2, :2] = [[c, -s], [s, c]]
    ik.T_base[:3, 3] = [bx, by, 0.0]
    ok = [ik.solve(np.array(p), R0, S, np.zeros(13)) is not None for p in pts]
    cov = float(np.mean(ok))
    key = dict(ball_back=[p for p, o in zip(pts, ok) if p[0] <= -0.25 and p[1] >= -0.05 and p[2] <= 0.15],
               platform=[p for p, o in zip(pts, ok) if p[0] >= 0.05 and p[2] >= 0.4])
    res.append(dict(base=[bx, by], yaw_deg=float(np.rad2deg(yaw)), coverage=cov,
                    ball_back_reach=float(np.mean([o for p, o in zip(pts, ok) if p[0] <= -0.25 and p[1] >= -0.05 and p[2] <= 0.15])),
                    platform_reach=float(np.mean([o for p, o in zip(pts, ok) if p[0] >= 0.05 and p[2] >= 0.4]))))
    print(res[-1], flush=True)
res.sort(key=lambda r: -(r["coverage"] + r["ball_back_reach"] + r["platform_reach"]))
json.dump(dict(points=len(pts), results=res), open(E.EXP / "base_sweep.json", "w"), indent=1)
print("BEST", res[:3])
