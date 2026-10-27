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
    "spatula_corner": dict(effector="tool:spatula_wide", fixtures=["wall", "wall_x"], label="mounted spatula, corner"),
    "hook_corner": dict(effector="tool:hook_thin_long", fixtures=["wall", "wall_x"], label="mounted hook, corner"),
    "rod_wall": dict(effector="tool:rod_thin", fixtures=["wall"], label="mounted rod, wall"),
    # YCB scans as mounted tools (effectors.YCB_TOOLS)
    "pan_wall": dict(effector="tool:pan", fixtures=["wall"], label="YCB pan (027 skillet, lid-free proxy), wall"),
    "pan_corner": dict(effector="tool:pan", fixtures=["wall", "wall_x"], label="YCB pan (027 skillet, lid-free proxy), corner"),
    "plate_wall": dict(effector="tool:plate", fixtures=["wall"], label="YCB plate (029), wall"),
    "plate_corner": dict(effector="tool:plate", fixtures=["wall", "wall_x"], label="YCB plate (029), corner"),
    "yspatula_wall": dict(effector="tool:yspatula", fixtures=["wall"], label="YCB spatula (033), wall"),
    "yspatula_corner": dict(effector="tool:yspatula", fixtures=["wall", "wall_x"], label="YCB spatula (033), corner"),
}
START_CENTER = np.array([-0.12, 0.0])


def env_effector(kind):
    return "jaw" if kind in ("jaw", "jaw_push") else kind


def footprint(obj, p, q):
    X = wxyz_to_R(q).apply(obj.hull_pts) + p
    return X.min(0), X.max(0)


def _place_start(names, obj, ref, tall=False):
    """Fixtures touching the start footprint; walls 10 cm high, or (tall) higher than the whole reference path."""
    lo, hi = footprint(obj, ref["pos"][0], ref["quat"][0])
    c = 0.5 * (lo + hi); out = []
    h = max(0.05, 0.5 * (_swept(obj, ref)[..., 2].max() + 0.03)) if tall else 0.05
    for n in names:
        if n == "wall":
            out.append(dict(name="wall", center=[c[0], hi[1] + 0.001 + 0.015, h], half=[0.22, 0.015, h]))
        elif n == "wall_x":
            out.append(dict(name="wall_x", center=[hi[0] + 0.001 + 0.015, c[1] - 0.2 + 0.03, h], half=[0.015, 0.22, h]))
        elif n == "stop":
            out.append(dict(name="stop", center=[c[0], hi[1] + 0.001 + 0.0025, 0.003], half=[0.15, 0.0025, 0.003], color=[0.35, 0.36, 0.40, 1]))
    return out


def _swept(obj, ref, every=2, n_pts=200):
    from bdex.gct.objects import _fps
    H = _fps(obj.hull_pts, n_pts)
    return np.stack([wxyz_to_R(ref["quat"][k]).apply(H) + ref["pos"][k] for k in range(0, len(ref["t"]), every)])


def _needs_support(ref, zmin, every=1, tilt_deg=10.0):
    """Frames in which the hand held the object up or tipped: off the table, or tilted by more than tilt_deg from the start."""
    Rs = wxyz_to_R(ref["quat"][::every]); up0 = Rs[0].inv().apply([0, 0, 1.0])
    tilt = np.degrees(np.arccos(np.clip(Rs.apply(up0)[:, 2], -1, 1)))
    return (zmin > 0.004) | (tilt > tilt_deg)


def fixture_fit(names, obj, ref, tol=0.005):
    """How much of the motion the fixtures can support: fraction of keyframes that need support (object off the table; all
    keyframes if it never leaves the table) in which the object touches every wall when each wall is placed at the extreme
    of the swept volume (+y for a wall, +x for the corner's second wall)."""
    X = _swept(obj, ref)
    need = _needs_support(ref, X[..., 2].min(1), every=2)
    if not need.any():
        need = np.ones(len(X), bool)
    cov = np.ones(len(X), bool)
    for n, ax in (("wall", 1), ("wall_x", 0)):
        if n in names:
            ext = X[..., ax].max(1); cov &= ext >= ext.max() - tol
    return float(cov[need].mean())


def place_fixtures(names, obj, ref, fit=False, tall=False):
    """fit=False: fixtures touch the start footprint. fit=True: each wall sits at the extreme of the whole swept volume (touches
    the object wherever the reference reaches it, never penetrated) and is taller than the reference path."""
    if not fit:
        return _place_start(names, obj, ref, tall)
    X = _swept(obj, ref).reshape(-1, 3)
    lo, hi = X.min(0), X.max(0); c = 0.5 * (lo + hi); h = max(0.05, 0.5 * (hi[2] + 0.03)); out = []
    for n in names:
        if n == "wall":
            out.append(dict(name="wall", center=[c[0], hi[1] + 0.001 + 0.015, h], half=[0.25, 0.015, h]))
        elif n == "wall_x":
            out.append(dict(name="wall_x", center=[hi[0] + 0.001 + 0.015, c[1] - 0.2 + 0.03, h], half=[0.015, 0.25, h]))
        elif n == "stop":
            out.append(dict(name="stop", center=[c[0], hi[1] + 0.001 + 0.0025, 0.003], half=[0.15, 0.0025, 0.003], color=[0.35, 0.36, 0.40, 1]))
    return out


def project_to_walls(ref, obj, fixtures, win_s=0.3):
    """Contact redistribution of support: where the reference object is off the table or tipped (the hand held it), shift it along
    each wall's normal until it touches that wall, so a non-prehensile student can hold it against the wall by friction.
    Height, tilt and motion along the wall are kept; the shift is smoothed in time and never penetrates a wall."""
    from bdex.gct.motion import kinematics
    out = dict(ref); pos = np.array(ref["pos"], float)
    Rs = wxyz_to_R(ref["quat"]); H = obj.hull_pts
    X = np.einsum("tij,mj->tmi", Rs.as_matrix(), H) + pos[:, None]
    need = _needs_support(ref, X[..., 2].min(1))
    dt = float(np.median(np.diff(ref["t"]))); w = max(1, int(win_s / dt))
    for f in fixtures:
        ax = {"wall": 1, "wall_x": 0}.get(f["name"])
        if ax is None:
            continue
        plane = f["center"][ax] - f["half"][ax]                     # inner face
        ext = X[..., ax].max(1)
        d = np.where(need, plane - 0.001 - ext, 0.0)
        d = np.convolve(np.pad(d, w, mode="edge"), np.ones(2 * w + 1) / (2 * w + 1), mode="same")[w:-w]
        d = np.minimum(d, plane - 0.001 - ext)                      # never into the wall
        pos[:, ax] += d; X[..., ax] += d[:, None]
    out["pos"] = pos
    v, om, a, al = kinematics(out["t"], pos, out["quat"]); out.update(v=v, w=om, a=a, alpha=al)
    return out


def project_inplace(ref, obj, win_s=0.3):
    """Non-prehensile, in place: keep the teacher's orientation profile but pivot about the lowest point — the hull point that is
    lowest in each frame stays where it was at the start (the object tips over its own edge instead of being carried away)."""
    from bdex.gct.motion import kinematics
    out = dict(ref); pos = np.array(ref["pos"], float)
    Rs = wxyz_to_R(ref["quat"]); H = obj.hull_pts
    X = np.einsum("tij,mj->tmi", Rs.as_matrix(), H) + pos[:, None]
    X0 = Rs[0].apply(H) + pos[0]
    i = X[..., 2].argmin(1)
    dxy = X0[i, :2] - X[np.arange(len(i)), i, :2]
    dt = float(np.median(np.diff(ref["t"]))); w = max(1, int(win_s / dt))
    for c in range(2):
        dxy[:, c] = np.convolve(np.pad(dxy[:, c], w, mode="edge"), np.ones(2 * w + 1) / (2 * w + 1), mode="same")[w:-w]
    pos[:, :2] += dxy
    out["pos"] = pos
    v, om, a, al = kinematics(out["t"], pos, out["quat"]); out.update(v=v, w=om, a=a, alpha=al)
    return project_table(out, obj, win_s)


def project_table(ref, obj, win_s=0.3):
    """Non-prehensile support: where the hand lifted the object, lower it onto the table (lowest point at z = 0) keeping its
    orientation and horizontal motion — a student without a grasp tips and slides it instead of carrying it."""
    from bdex.gct.motion import kinematics
    out = dict(ref); pos = np.array(ref["pos"], float)
    Rs = wxyz_to_R(ref["quat"]); zmin = (np.einsum("tij,mj->tmi", Rs.as_matrix(), obj.hull_pts) + pos[:, None])[..., 2].min(1)
    dt = float(np.median(np.diff(ref["t"]))); w = max(1, int(win_s / dt))
    from scipy.ndimage import minimum_filter1d
    d = np.where(zmin > 0.004, -zmin, 0.0)
    d = minimum_filter1d(d, 2 * w + 1, mode="nearest")                  # widen first so smoothing never leaves it hovering
    d = np.convolve(np.pad(d, w, mode="edge"), np.ones(2 * w + 1) / (2 * w + 1), mode="same")[w:-w]
    d = np.minimum(d, np.where(zmin > 0.004, -zmin, d))                 # off-table frames reach the table
    pos[:, 2] += np.maximum(d, -zmin)                                  # never below the table
    out["pos"] = pos
    v, om, a, al = kinematics(out["t"], pos, out["quat"]); out.update(v=v, w=om, a=a, alpha=al)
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
    def __init__(self, cfg, workers=6, fresh=False):
        # fresh=True: one new worker process (new simulator instance) per rollout — contact-rich rollouts are not bit-reproducible
        # across simulator instances, so a re-test in fresh simulators checks that a result does not depend on the pool's history
        self.p = mp.get_context("spawn").Pool(workers, initializer=_init, initargs=(cfg,), maxtasksperchild=1 if fresh else None)

    def run(self, jobs):
        return self.p.map(_run, jobs, chunksize=1)

    def close(self):
        self.p.terminate()
