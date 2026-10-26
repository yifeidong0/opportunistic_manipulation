"""Forward models for the planner with one interface: `n`, `dims`, `goal_yaw`, `yaw0_nominal`, `rollout(P, seeds)`.

BatchedSim: one batched env (GPU PhysX, the original path). PoolSim: a pool of single-env CPU PhysX processes
(spawn context, one env per worker, built once) for machines without a usable CUDA/Vulkan GPU. Both return the same
metric dict (arrays over the population) so the CEM planner, the held-out verification and the demo collector do not
know which one they run on.
"""

from __future__ import annotations

import json
import multiprocessing as mp
import os
from pathlib import Path

import numpy as np
import torch

from bdex.envs.cube_contact_transfer import CFG_DIR, make_env

KEYS_PHASE = ("wall", "contact", "dyaw")


def _metrics_from_info(info, runner, yaw_hist):
    m = dict(success=info["success"].float(), fail=info["fail"].float(), yaw_err_deg=info["yaw_err_deg"], d_xy=info["d_xy"],
             tilt_deg=info["tilt_deg"], wall=runner.wall_in_phase.float(), contact=runner.contact_in_phase.float(),
             dyaw=runner.yaw_in_phase, yaw_hist=yaw_hist, n_transitions=info["n_transitions"].float(), n_transitions_db=info["n_transitions_db"].float(),
             max_f_robot=info["max_f_robot"], max_f_wall=info["max_f_wall"], physics_violation=info["physics_violation"].float(),
             unsafe_impulse=info["unsafe_impulse"].float(), fell=info["fell"].float(), still=info["still"].float(),
             yaw_progress=info["yaw_progress"], in_region=info["in_region"].float(), tool_dropped=info["tool_dropped"].float(),
             cube_x=info["cube_x"], cube_y=info["cube_y"], timeouts=runner.timeout_in_phase.float(),
             infeasible=runner.infeasible_in_phase.float(), rotvec=_phase_rotvecs(runner))
    return {k: v.detach().cpu().numpy() for k, v in m.items()}


def _phase_rotvecs(runner):
    """World-frame rotation vector of the object over each phase (n, 3, 3): phase k runs from its start pose to the next phase's start pose
    (or the current pose for the last started phase); zero for phases that did not start. Used by V's axis term for orientation goals."""
    from bdex.contact_redistribution.geometry import quat_conj_torch, quat_mul_torch, rotvec_from_quat_torch
    q_now = runner.u.cube.pose.q
    out = torch.zeros(q_now.shape[0], 3, 3, device=q_now.device)
    started = runner.phase.long()
    for k in range(3):
        q_s = runner.phase_start_q[:, k]
        q_e = runner.phase_start_q[:, k + 1] if k < 2 else q_now
        q_e = torch.where((started > k + 1)[:, None], q_e, q_now)
        rv = rotvec_from_quat_torch(quat_mul_torch(q_e, quat_conj_torch(q_s)))
        out[:, k] = torch.where((started > k)[:, None], rv, torch.zeros_like(rv))
    return out


class BatchedSim:
    def __init__(self, env, finger_geom=None, effector_offset=None, steps=200):
        from bdex.contact_redistribution.executor import PlanRunner
        self.env, self.u = env, env.unwrapped
        fg = finger_geom or json.loads((CFG_DIR / "finger_geometry.json").read_text())
        self.runner = PlanRunner(env, self.u.dims, fg, effector_offset)
        self.runner.set_atlas(getattr(env, "_bdex_atlas", None))
        self.n = self.u.num_envs
        self.dims = np.asarray(self.u.dims, np.float32)
        self.goal_yaw = float(self.u.goal_yaw)
        self.yaw0_nominal = float(np.deg2rad(self.u.cfg["task"]["start_yaw_deg"]))
        self.tool_mode = self.u.tool is not None
        self.goal_type = getattr(self.u, "goal_type", "yaw")
        self.goal_axis_signed = (np.asarray(getattr(self.u, "goal_axis", [0, 0, 1.0]), float) * np.sign(self.goal_yaw)).tolist()
        self.mass = float(self.u.cub["mass"])
        self.steps = steps

    @torch.no_grad()
    def rollout(self, P, seeds, record=None):
        self.env.reset(seed=[int(s) for s in seeds])
        self.runner.set_plans(torch.as_tensor(np.asarray(P, np.float32)))
        yaw_hist, info, frames = [], None, []
        for t in range(self.steps):
            obs, r, term, trunc, info, a = self.runner.step()
            yaw_hist.append(info["yaw_err"].clone())
            if record is not None and t % record.get("every", 2) == 0:
                frames.append(record["fn"](t, info))
        return _metrics_from_info(info, self.runner, torch.stack(yaw_hist, 1)), frames

    def close(self):
        self.env.close()


# ----------------------------------------------------------------------------------------------- CPU process pool

_W = {}


def _init_worker(cfg_kw, steps):
    import signal
    signal.signal(signal.SIGINT, signal.SIG_IGN)      # only the parent decides when workers stop (tool-call interrupts
    torch.set_num_threads(1)                           # otherwise reach the whole process group)
    from bdex.contact_redistribution.executor import PlanRunner
    cfg_kw = dict(cfg_kw); atlas = cfg_kw.pop("atlas", None)
    env = make_env(1, "physx_cpu", render=False, **cfg_kw)
    u = env.unwrapped
    fg = json.loads((CFG_DIR / "finger_geometry.json").read_text())
    runner = PlanRunner(env, u.dims, fg); runner.set_atlas(atlas)
    _W.update(env=env, u=u, runner=runner, steps=steps)


def _run_one(job):
    P, seed = job
    env, runner = _W["env"], _W["runner"]
    with torch.no_grad():
        env.reset(seed=int(seed))
        runner.set_plans(torch.as_tensor(np.asarray(P, np.float32))[None])
        yaw_hist, info = [], None
        for t in range(_W["steps"]):
            obs, r, term, trunc, info, a = runner.step()
            yaw_hist.append(float(info["yaw_err"][0]))
        m = _metrics_from_info(info, runner, torch.tensor(yaw_hist)[None])
    return {k: v[0] for k, v in m.items()}


class PoolSim:
    """`n` plans per rollout call, evaluated by `workers` CPU processes (each holds one env)."""

    def __init__(self, cfg_kw: dict, n: int, workers: int | None = None, steps: int = 200):
        if mp.current_process().name != "MainProcess":
            raise RuntimeError("PoolSim must be created in the main process only (scripts need an `if __name__ == '__main__':` guard; "
                               "spawned workers re-import the main module)")
        self.cfg_kw, self.n, self.steps = dict(cfg_kw), n, steps
        cfg_kw = {k: v for k, v in cfg_kw.items() if k != "atlas"}
        self.workers = workers or max(1, min(n, int(os.environ.get("BDEX_WORKERS", "16"))))
        cfg = __import__("yaml").safe_load(Path(os.environ.get("BDEX_CONFIG") or CFG_DIR / "cube_v0.yaml").read_text())
        cub = cfg["cuboids"][cfg_kw.get("cuboid") or cfg["task"]["cuboid"]]
        self.dims = np.array([cub["L"], cub["W"], cub["H"]], np.float32)
        self.goal_yaw = float(np.deg2rad(cfg_kw.get("goal_yaw_deg") or cfg["task"]["goal_yaw_deg"]))
        self.yaw0_nominal = float(np.deg2rad(cfg["task"]["start_yaw_deg"]))
        self.tool_mode = str(cfg_kw.get("effector", "jaw")).startswith("tool:")
        g = cfg_kw.get("goal")
        self.goal_type = "flip" if (g and str(g).startswith("flip")) else "yaw"
        self.goal_axis_signed = [0.0, 0.0, 1.0]
        self.mass = float(cub["mass"])
        if self.goal_type == "flip":
            self.goal_yaw = float(np.deg2rad(float(str(g).split(":")[2])))
            ax = {"x": [1.0, 0, 0], "y": [0, 1.0, 0], "z": [0, 0, 1.0]}[str(g).split(":")[1]]
            self.goal_axis_signed = (np.asarray(ax) * np.sign(self.goal_yaw)).tolist()
        ctx = mp.get_context("spawn")
        self.pool = ctx.Pool(self.workers, initializer=_init_worker, initargs=(self.cfg_kw, steps))

    def rollout(self, P, seeds, record=None):
        P = np.asarray(P, np.float32)
        assert len(P) == len(seeds)
        rows = self.pool.map(_run_one, list(zip(P, [int(s) for s in seeds])), chunksize=1)
        m = {k: np.stack([r[k] for r in rows]) for k in rows[0]}
        return m, []

    def close(self):
        self.pool.terminate()
        self.pool.join()
