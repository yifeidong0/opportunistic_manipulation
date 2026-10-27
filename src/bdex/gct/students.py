"""Student embodiments (effector x fixtures) and fixture placement relative to the retargeted reference, plus the CPU
rollout pool. Fixtures touch the object's start footprint (+y side for a wall or stop, +y and +x for a corner); which side
of the motion faces them is chosen by the screen through the retargeting yaw theta.
"""

from __future__ import annotations

import multiprocessing as mp

import numpy as np

from bdex.gct.motion import wxyz_to_R

STUDENTS = {
    "jaw_table": dict(effector="jaw", fixtures=[], label="jaw (push + grasp), open table"),
    "jaw_wall": dict(effector="jaw", fixtures=["wall"], label="jaw (push + grasp), wall"),
    "push_table": dict(effector="jaw_push", fixtures=[], label="closed-jaw pushes only, open table"),
    "push_wall": dict(effector="jaw_push", fixtures=["wall"], label="closed-jaw pushes only, wall"),
    "push_corner": dict(effector="jaw_push", fixtures=["wall", "wall_x"], label="closed-jaw pushes only, corner"),
    "push_stop": dict(effector="jaw_push", fixtures=["stop"], label="closed-jaw pushes only, 6 mm stop"),
    "spatula_table": dict(effector="tool:spatula_wide", fixtures=[], label="mounted spatula, open table"),
    "spatula_wall": dict(effector="tool:spatula_wide", fixtures=["wall"], label="mounted spatula, wall"),
    "hook_table": dict(effector="tool:hook_thin_long", fixtures=[], label="mounted hook, open table"),
    "hook_wall": dict(effector="tool:hook_thin_long", fixtures=["wall"], label="mounted hook, wall"),
    "rod_corner": dict(effector="tool:rod_thin", fixtures=["wall", "wall_x"], label="mounted rod, corner"),
}
START_CENTER = np.array([-0.12, 0.0])


def env_effector(kind):
    return "jaw" if kind in ("jaw", "jaw_push") else kind


def footprint(obj, p, q):
    X = wxyz_to_R(q).apply(obj.hull_pts) + p
    return X.min(0), X.max(0)


def place_fixtures(names, obj, ref):
    lo, hi = footprint(obj, ref["pos"][0], ref["quat"][0])
    c = 0.5 * (lo + hi); out = []
    for n in names:
        if n == "wall":
            out.append(dict(name="wall", center=[c[0], hi[1] + 0.001 + 0.015, 0.05], half=[0.22, 0.015, 0.05]))
        elif n == "wall_x":
            out.append(dict(name="wall_x", center=[hi[0] + 0.001 + 0.015, c[1] - 0.2 + 0.03, 0.05], half=[0.015, 0.22, 0.05]))
        elif n == "stop":
            out.append(dict(name="stop", center=[c[0], hi[1] + 0.001 + 0.0025, 0.003], half=[0.15, 0.0025, 0.003], color=[0.35, 0.36, 0.40, 1]))
    return out


def start_xy_for(ref0, theta):
    """Start position that centres the swept xy of the reference (rotated by theta) on START_CENTER."""
    from scipy.spatial.transform import Rotation as R
    d = R.from_euler("z", theta).apply(ref0["pos"] - ref0["pos"][0])[:, :2]
    return START_CENTER - 0.5 * (d.min(0) + d.max(0))


# ------------------------------------------------------------------------------------------------ rollout pool
_G = {}


def _init(cfg):
    import gymnasium as gym
    import bdex.gct.env  # noqa: F401
    from bdex.gct.effectors import Effector
    from bdex.gct.objects import load_object
    env = gym.make("GCT-v0", obj=cfg["object"], fixtures=cfg["fixtures"], effector=env_effector(cfg["effector"]), num_envs=1,
                   obs_mode="state", control_mode="pd_ee_delta_pose", sim_backend="physx_cpu", render_mode=None, mu=cfg.get("mu"))
    _G.update(env=env, eff=Effector(cfg["effector"]), obj=load_object(cfg["object"]), ref=cfg["ref"], fixtures=cfg["fixtures"])


def start_with_noise(ref, seed, noise):
    from scipy.spatial.transform import Rotation as R
    from bdex.gct.motion import R_to_wxyz
    p, q = np.array(ref["pos"][0], float), np.array(ref["quat"][0], float)
    if noise > 0:
        rng = np.random.default_rng(seed)
        p[:2] += rng.uniform(-1, 1, 2) * 0.01 * noise
        q = R_to_wxyz(R.from_euler("z", rng.uniform(-1, 1) * np.deg2rad(5) * noise) * wxyz_to_R(q))
    return p, q


def episode_steps(plan):
    """Control-step budget of one rollout. "long" (plans made from 2026-10-27 00:30): 3x the time-scaled reference plus approaches;
    the original budget (1.6x) cut off rollouts whose object lagged and slowed the reference clock."""
    n_con = sum(s["kind"] != "none" for s in plan["segments"])
    T = sum(s["t1"] - s["t0"] for s in plan["segments"])
    if plan.get("budget") == "long":
        return int(min(3600, 3.0 * T * plan["s"] / 0.05 + 160 * n_con + 120))
    return int(min(2400, 1.6 * T * plan["s"] / 0.05 + 140 * n_con + 80))


def _run(job):
    from bdex.gct.controller import run_episode
    plan, seed, noise = job
    env = _G["env"]; u = env.unwrapped
    u.set_start(*start_with_noise(_G["ref"], seed, noise)); env.reset(seed=int(seed))
    tr = run_episode(env, _G["eff"], _G["obj"], _G["ref"], plan, _G["fixtures"], max_steps=episode_steps(plan))
    keep = ("t", "p", "q", "W_table", "W_robot", "W_fixture", "c_robot", "c_robot_l", "c_robot_r", "c_robot_o", "c_fixture", "tcp_p", "tcp_q", "tau", "seg", "jaw")
    return {**{k: np.asarray(tr[k], np.float32) for k in keep}, "phase": tr["phase"], "fail": tr["fail"], "steps": tr["steps"]}


class Pool:
    def __init__(self, cfg, workers=6):
        self.p = mp.get_context("spawn").Pool(workers, initializer=_init, initargs=(cfg,))

    def run(self, jobs):
        return self.p.map(_run, jobs, chunksize=1)

    def close(self):
        self.p.terminate()
