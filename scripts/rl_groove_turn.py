"""Episodic RL (cross-entropy policy search) over the execution parameters of the groove-turn primitive, the clear
bottleneck of the slotted tasks (RecessedDial / CoinTwistLock stage 1). The tool/grasp/groove option is the
physics-ranked choice of the planner for each scene (fixed per seed); RL only changes HOW the contact is executed:

  overrot_deg  0..20   commanded over-rotation past the target (takes up groove play and grasp compliance)
  depth        0.3..1  engagement depth of the part in the groove (fraction of the available depth)
  offset       -1..1   engagement point along the groove (fraction of the free play; +-1 = against a groove end)
  follow       0..1    tool orientation follows B's rotation (1 = rigid twist, 0 = translate like a crank pin)
  speed        0.01..0.08 m/s along the turn waypoints

Reward from the measured B yaw only: 1[stage success] + 0.5 (1 - min(err, 30 deg) / 30) - 0.01 * grasp rotation drift.
One execution per episode (no closed-loop retry), so the result measures single-shot reliability.

  python scripts/rl_groove_turn.py --task coin_lock --train 0 1 2 3 4 5 6 7 8 9 10 11 --test 200..215 --workers 4
Writes results/rl/<task>/{options.json, cem.jsonl, test.jsonl, summary.json}.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from multiprocessing import get_context
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

LO = np.array([0.0, 0.3, -1.0, 0.0, 0.01])
HI = np.array([20.0, 1.0, 1.0, 1.0, 0.08])
NAMES = ["overrot_deg", "depth", "offset", "follow", "speed"]
DEFAULT = np.array([7.0, 1.0, 0.0, 1.0, 0.03])        # the analytical primitive (overrot is also capped at |yaw| / 2)


def to_skill(z):
    v = LO + np.clip(z, 0, 1) * (HI - LO)
    return {k: float(x) for k, x in zip(NAMES, v)}


def to_z(v):
    return (np.asarray(v) - LO) / (HI - LO)


def _setup(task, seed):
    from bdex.envs.base import make_env
    from bdex.envs.tasks import TASKS
    from bdex.execution.controller import Executor
    spec = TASKS[task][0](seed)
    env = make_env(spec)
    env.reset(seed=seed)
    ex = Executor(env)
    ex.hold(10)
    return spec, env, ex


def choose_option(args):
    """Physics-ranked groove option for a scene with the default primitive (as the online physics policy would).
    part="rod" keeps only parts with a near-square cross-section (thin / wide >= 0.6; geometry, not names)."""
    task, seed, part = args
    from bdex.affordances.candidates import find_slots
    from bdex.eval.episode import candidates_for
    from bdex.eval.policies import ranked
    spec, env, ex = _setup(task, seed)
    C = [c for c in candidates_for(spec, ex, 1) if c.feasible and c.mode == "slot"]
    if part == "rod":
        C = [c for c in C if c.features["part_thin"] / max(c.features["part_wide"], 1e-6) >= 0.6]
    elif part == "blade":
        C = [c for c in C if c.features["part_thin"] / max(c.features["part_wide"], 1e-6) < 0.6]
    slots = find_slots(spec.target.shape.boxes)
    env.close()
    if not C:
        return seed, None
    rows = [dict(features=c.features, _c=c) for c in C]
    c = ranked("physics", task, 1, rows, None)[0]["_c"]
    return seed, dict(tool=c.tool_id, grasp=c.grasp.grasp_id, flip=c.flip, bi=c.tool_patch.box,
                      slot=int(np.argmin([np.linalg.norm(sl.center - c.b_patch.center) for sl in slots])),
                      cid=c.cid)


def episode(args):
    task, seed, opt, skill = args
    from bdex.affordances.candidates import evaluate_slot, find_slots
    from bdex.assets.tools import grasp_set, tool_grasps
    from bdex.envs.tasks import TASKS, planner_for, stage_motion
    from bdex.eval.episode import left_tool_obbs, measured_B, tool_table
    from bdex.execution.rollout import run_stage
    t0 = time.time()
    spec, env, ex = _setup(task, seed)
    try:
        _, _, b3 = measured_B(ex)
        pl = planner_for(spec, ex.reachable, left_tool_obbs(spec, ex))
        req = stage_motion(spec, 1, b3, B_T=ex.target_T(), skill=skill)
        tools = tool_table(spec)
        idx, tool = tools[opt["tool"]]
        gs = [g for g in tool_grasps(tool, grasp_set(3, tuple(spec.params.get("grasp_modes", ("top", "pencil")))))
              if g.grasp_id == opt["grasp"]]
        c = None
        slots = find_slots(pl.b_boxes)
        if gs and opt["slot"] < len(slots):
            c = evaluate_slot(pl, tool, gs[0], opt["flip"], opt["bi"], slots[opt["slot"]], req)
        if c is None or not c.feasible:
            return dict(seed=seed, skill=skill, feasible=False, reason=getattr(c, "reason", "no_slot"), success=False,
                        yaw_err=None, reward=-0.5, wall_s=round(time.time() - t0, 1))
        out = run_stage(ex, c, tool, idx)
        p, q, _ = measured_B(ex)
        e = TASKS[task][1](spec, p, q)
        err = float(e["yaw_err_deg"])
        drift = float(out.get("grasp_rot_drift_deg", 0.0))
        succ = bool(e["stage1"])
        r = float(succ) + 0.5 * (1 - min(err, 30.0) / 30.0) - 0.01 * drift
        return dict(seed=seed, skill=skill, feasible=True, success=succ, yaw_err=err, drift=drift, reward=r,
                    max_f_tool_B=out["max_f_tool_B"], wall_s=round(time.time() - t0, 1))
    finally:
        env.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", default="coin_lock")
    ap.add_argument("--train", type=int, nargs="+", default=list(range(12)))
    ap.add_argument("--test", type=int, nargs="+", default=list(range(200, 216)))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--iters", type=int, default=6)
    ap.add_argument("--pop", type=int, default=16)
    ap.add_argument("--elite", type=int, default=4)
    ap.add_argument("--seeds-per-sample", type=int, default=2)
    ap.add_argument("--rng", type=int, default=0)
    ap.add_argument("--part", choices=["any", "rod", "blade"], default="any")
    a = ap.parse_args()
    out = Path("results/rl") / (a.task + ("" if a.part == "any" else f"_{a.part}"))
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(a.rng)
    pool = get_context("spawn").Pool(a.workers, maxtasksperchild=4)
    t_all = time.time()

    opt_f = out / "options.json"
    opts = json.loads(opt_f.read_text()) if opt_f.exists() else {}
    todo = [(a.task, s, a.part) for s in a.train + a.test if str(s) not in opts]
    for seed, o in pool.imap_unordered(choose_option, todo):
        opts[str(seed)] = o
        opt_f.write_text(json.dumps(opts, indent=1))
        print("option", seed, o and o["cid"], flush=True)
    train = [s for s in a.train if opts.get(str(s))]
    test = [s for s in a.test if opts.get(str(s))]
    print(f"train scenes with a groove option {len(train)}/{len(a.train)}, test {len(test)}/{len(a.test)}", flush=True)

    # ---- CEM over normalized parameters, starting at the analytical primitive
    mu, sd = to_z(DEFAULT), np.full(len(NAMES), 0.25)
    log_f = out / "cem.jsonl"
    log_f.write_text("")
    for it in range(a.iters):
        Z = np.clip(mu + sd * rng.standard_normal((a.pop, len(NAMES))), 0, 1)
        if it == 0:
            Z[0] = to_z(DEFAULT)
        jobs, owner = [], []
        for i, z in enumerate(Z):
            for s in rng.choice(train, a.seeds_per_sample, replace=False):
                jobs.append((a.task, int(s), opts[str(s)], to_skill(z)))
                owner.append(i)
        res = pool.map(episode, jobs)
        R = np.zeros(a.pop)
        for i, r in zip(owner, res):
            R[i] += r["reward"] / a.seeds_per_sample
        el = np.argsort(-R)[:a.elite]
        mu = Z[el].mean(0)
        sd = np.maximum(Z[el].std(0), 0.05)
        rec = dict(iter=it, mean_reward=float(R.mean()), best_reward=float(R.max()),
                   success=float(np.mean([r["success"] for r in res])), mu=to_skill(mu), sd=sd.round(3).tolist(),
                   samples=[dict(skill=to_skill(z), reward=float(R[i])) for i, z in enumerate(Z)], episodes=res)
        with log_f.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"iter {it}: reward mean {R.mean():.2f} best {R.max():.2f} success {rec['success']:.2f} "
              f"mu {({k: round(v, 3) for k, v in to_skill(mu).items()})} ({time.time() - t_all:.0f}s)", flush=True)

    # ---- held-out test: analytical default vs learned mean, same seeds (paired)
    learned = to_skill(mu)
    jobs = [(a.task, s, opts[str(s)], {}) for s in test] + [(a.task, s, opts[str(s)], learned) for s in test]
    res = pool.map(episode, jobs)
    pool.close()
    n = len(test)
    d, l = res[:n], res[n:]
    with (out / "test.jsonl").open("w") as f:
        for arm, rr in (("default", d), ("learned", l)):
            for r in rr:
                f.write(json.dumps(dict(arm=arm, **r)) + "\n")
    ds, ls = np.array([r["success"] for r in d], float), np.array([r["success"] for r in l], float)
    bs = np.random.default_rng(1)
    boot = [np.mean(ls[i] - ds[i]) for i in (bs.integers(0, n, n) for _ in range(5000))]
    summ = dict(task=a.task, n_test=n, default_success=float(ds.mean()), learned_success=float(ls.mean()),
                diff=float(ls.mean() - ds.mean()), ci95=[float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
                default_yaw_err_median=float(np.median([r["yaw_err"] for r in d if r["yaw_err"] is not None] or [np.nan])),
                learned_yaw_err_median=float(np.median([r["yaw_err"] for r in l if r["yaw_err"] is not None] or [np.nan])),
                learned_skill=learned, episodes_train=a.iters * a.pop * a.seeds_per_sample,
                wall_min=round((time.time() - t_all) / 60, 1))
    (out / "summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1), flush=True)


if __name__ == "__main__":
    main()
