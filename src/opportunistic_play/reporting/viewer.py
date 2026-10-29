"""Interactive SAPIEN window: try the play environment yourself. Keyboard teleop of the TCP (same bounded 10 Hz action interface
as the learning code), or watch the goal-free play controller / the CEM-MPC drive the assigned effector.

  python -m opportunistic_play.cli viewer --effector apple --fixture step                      # teleop
  python -m opportunistic_play.cli viewer --effector jaw --policy play                          # autonomous play (no goal)
  python -m opportunistic_play.cli viewer --effector jaw --policy mpc --checkpoint results/oplay/s1/wm_jaw_no_step --archive results/oplay/s1/ds_jaw_no_step/archive.json

Keys (teleop): W/S = +x/-x, A/D = +y/-y, Q/E = up/down, J/L = yaw, I/K = pitch, U/O = roll, G = toggle jaw (bare jaw only),
R = reset cube to a random flat pose, 1/2/3 = set the MPC goal class (yaw90 / yaw180 / flip90, mpc mode), Esc/close = quit.
"""
from __future__ import annotations

import time

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import face_up_front, geodesic_deg, load_config, wxyz_to_R
from opportunistic_play.contacts.archive import ContactArchive
from opportunistic_play.contacts.extract import DT, aggregate_pairs, label_modes, MODES
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.envs.effectors import EFFECTOR_IDS, EffectorGeometry


def run_viewer(effector, fixture, config, checkpoint=None, archive=None, policy="teleop"):
    import gymnasium as gym
    cfg = load_config(config)
    env = gym.make("OPlayCube-v0", effector=effector, step=fixture == "step", step_spec=cfg.get("step_spec"), num_envs=1, obs_mode="state",
                   control_mode="pd_ee_delta_pose", sim_backend="physx_cpu", render_mode="human", render_backend="sapien_cpu")
    env.reset(seed=0); u = env.unwrapped
    g = EffectorGeometry(effector); mask = g.fixed_aperture is not None
    viewer = env.render()
    from opportunistic_play.play.collector import random_flat_start
    rng = np.random.default_rng(0)
    jaw = 1.0; goal_R = None; goal_name = None; planner = None
    if policy in ("play", "mpc"):
        from opportunistic_play.play.candidate_generator import CandidateGenerator
        gen = CandidateGenerator(g, u.cube_edge, horizon=6 if policy == "play" else 15, step=u.step_geometry(), rng=rng)
        arch = ContactArchive.from_dict(__import__("json").loads(open(archive).read())) if archive else ContactArchive(u.cube_edge)
    if policy == "mpc":
        from opportunistic_play.models.ensemble_world_model import EnsembleWorldModel
        from opportunistic_play.planning.cem_mpc import CEMPlanner
        wm = EnsembleWorldModel.load(checkpoint)
        planner = CEMPlanner(wm, g, gen, arch, u.cube_edge, u.step_geometry(), cfg=dict(cfg.get("mpc", {}), candidates=64), rng=rng, mask_jaw=mask)
        goal_R = R.from_euler("z", 90, degrees=True) * wxyz_to_R(u.measure()["q"]); goal_name = "yaw90"
    prev = None; last_modes = None; t_last = time.time(); queue = []
    print(__doc__)
    while not viewer.closed:
        m = u.measure(); agg = aggregate_pairs(m); modes, conf = label_modes(prev, agg, m["w"], DT); prev = agg
        a = np.zeros(7, np.float32); a[6] = jaw if not mask else 0.0
        w = viewer.window
        if w.key_down("r"):
            p0, q0, _ = random_flat_start(rng); u.set_start(p0, q0); env.reset(seed=int(rng.integers(1 << 30))); prev = None; queue = []
            if planner is not None:
                planner.reset()
            continue
        for k, idx, sgn in (("w", 0, 1), ("s", 0, -1), ("a", 1, 1), ("d", 1, -1), ("q", 2, 1), ("e", 2, -1), ("j", 5, 1), ("l", 5, -1), ("i", 4, 1), ("k", 4, -1), ("u", 3, 1), ("o", 3, -1)):
            if w.key_down(k):
                a[idx] = sgn
        if w.key_down("g") and not mask:
            jaw = -jaw; a[6] = jaw; time.sleep(0.15)
        if planner is not None:
            for key, ax, ang, nm in (("1", "z", 90, "yaw90"), ("2", "z", 180, "yaw180"), ("3", "x", 90, "flip90")):
                if w.key_down(key):
                    goal_R = R.from_euler(ax, ang, degrees=True) * wxyz_to_R(m["q"]); goal_name = nm; planner.reset(); queue = []
        teleop = np.abs(a[:6]).sum() > 0
        if policy == "play" and not teleop:
            if not queue:
                cands = gen.propose(m, agg, arch, 24, dict(approach=0.4, tangential=0.15, radial=0.1, twist=0.1, sweep=0.1, retract=0.05, random=0.1))
                c = cands[int(rng.integers(len(cands)))] if cands else None
                queue = list(c["actions"][:2]) if c is not None else [a]
            a = queue.pop(0)
        elif policy == "mpc" and not teleop:
            if not queue:
                acts, info = planner.plan(m, agg, modes, goal_R, EFFECTOR_IDS.index(effector)); queue = list(acts)
            a = queue.pop(0)
        if mask:
            a[6] = 0.0
        env.step(torch.as_tensor(np.asarray(a, np.float32))[None])
        ff = face_up_front(wxyz_to_R(m["q"]))
        txt = f"top={ff['top'][0]} front={ff['front'][0]} robot-contact={MODES[int(modes[0])]} table={MODES[int(modes[1])]}"
        if goal_R is not None:
            txt += f" | goal {goal_name}: error {geodesic_deg(wxyz_to_R(m['q']), goal_R):.0f} deg"
        print("\r" + txt + " " * 10, end="", flush=True)
        viewer.render()
        dt = time.time() - t_last; t_last = time.time()
        if dt < DT:
            time.sleep(DT - dt)
    env.close()
