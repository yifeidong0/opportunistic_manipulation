"""Benchmark sweep (Stage 1 deliverable): for each scene seed, execute every geometrically feasible (tool, grasp,
contact mode) option for each stage from the *same* start state and record measured outcomes.

Stage 1 options start from the reset state. Stage 2 options start from a saved state after a reference stage 1
(the first stage-1 option that succeeded for that seed, tool returned, arm back at the ready pose).

  python scripts/benchmark_sweep.py --task slot_extract_align --seeds 0 1 2 --out results/bench_v0 [--video-seeds 0]
Writes <out>/<task>/rows.jsonl (one row per executed option, append-only/resumable) and videos/.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import imageio
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bdex.envs.base import READY_ARM, make_env  # noqa: E402
from bdex.envs.tasks import TASKS  # noqa: E402
from bdex.eval.episode import candidates_for, measured_B, tool_table  # noqa: E402
from bdex.execution.controller import Executor, top_down  # noqa: E402
from bdex.execution.rollout import run_stage  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # noqa: E402
from bdex.envs.tasks import ONE_PASS  # noqa: E402


def option_key(c):
    return (c.tool_id, c.grasp.grasp_id, c.flip, c.mode)


def representatives(C):
    """One candidate per (tool, grasp, flip, mode): the best by push alignment then engagement / slot fill."""
    best = {}
    for c in C:
        if not c.feasible:
            continue
        k = option_key(c)
        s = (round(c.features.get("align", 0), 2), -abs(getattr(c.b_patch, "sub", 0.0)),
             c.features.get("engage", 0) + c.features.get("fill_ratio", 0))
        if k not in best or s > best[k][0]:
            best[k] = (s, c)
    return [v[1] for v in best.values()]


def summarize_candidates(C):
    from collections import Counter
    return dict(n=len(C), feasible=sum(c.feasible for c in C),
                reasons=dict(Counter(c.reason.split(":")[0] for c in C if not c.feasible)),
                feasible_tools=sorted({c.tool_id for c in C if c.feasible}))


def go_ready(ex):
    T = ex.tcp()
    T[2, 3] = max(T[2, 3], 0.22)
    ex.move(T, speed=0.25, phase="reset") or ex.move_joint(T, phase="reset")
    ex.move_joint(top_down((-0.30, 0.0, 0.25), 0.0), phase="reset")


def run_option(env, spec, state, c, tools, stage, video_path=None, every=3):
    env.unwrapped.set_state_dict(state)
    ex = Executor(env, record_every=every if video_path else 0)
    ex.hold(3)
    t0 = time.time()
    out = run_stage(ex, c, tools[c.tool_id][1], tools[c.tool_id][0])
    p, q, _ = measured_B(ex)
    e = TASKS[spec.task][1](spec, p, q)
    if out.get("checkpoint_B"):          # intermediate stage measured mid-motion (EdgeLiftAndSeat)
        ck = np.asarray(out["checkpoint_B"])
        e_ck = TASKS[spec.task][1](spec, ck[:3], ck[3:])
        e["stage1"] = bool(e_ck["stage1"])
        e["checkpoint"] = e_ck
    if video_path and ex.log.frames:
        imageio.mimsave(video_path, ex.log.frames, fps=20 // every * 2)
    from bdex.eval.policies import tool_descriptors
    out.update(tool_geom={k: float(v) for k, v in tool_descriptors(c.tool_id, c.tool_patch.pid, tools[c.tool_id][1]).items()},
               inventory_split=tools[c.tool_id][1].split)
    out.update(stage=stage, cid=c.cid, tool=c.tool_id, family=tools[c.tool_id][1].family, grasp=c.grasp.grasp_id,
               grasp_mode=c.grasp.mode, grasp_s=c.grasp.s, flip=c.flip, mode=c.mode, b_patch=c.b_patch.pid,
               tool_patch=c.tool_patch.pid, features={k: v for k, v in c.features.items()}, eval=e,
               stage_success=bool(e[f"stage{stage}"]), wall_s=round(time.time() - t0, 2),
               video=str(video_path) if video_path else None)
    return out, ex


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", required=True)
    ap.add_argument("--out", default="results/bench_v0")
    ap.add_argument("--video-seeds", type=int, nargs="*", default=[])
    ap.add_argument("--override", nargs="*", default=[], help="scene parameter overrides k=v (crossover sweeps)")
    ap.add_argument("--only-stage1", action="store_true", help="sweep stage 1 only")
    ap.add_argument("--stage1-ref-only", action="store_true",
                    help="stage 1: execute options (best geometric first) only until one succeeds; sweep stage 2 fully")
    ap.add_argument("--ref-closed-loop", type=int, default=0,
                    help="if no single-shot stage-1 option succeeded, build the stage-2 start state with a closed loop "
                         "(up to K attempts) using the stage-1 options that moved B the most (slipping friction drags)")
    ap.add_argument("--inventory", choices=["default", "heldout", "proc-low", "proc-high", "proc-any"], default="default",
                    help="heldout: unseen instances of the tool families (generalisation test)")
    a = ap.parse_args()
    out = Path(a.out) / a.task
    (out / "videos").mkdir(parents=True, exist_ok=True)
    rows_f = out / "rows.jsonl"
    done = set()
    if rows_f.exists():
        for l in rows_f.read_text().splitlines():
            r = json.loads(l)
            done.add((r["seed"], r["stage"], r.get("cid")))
    make = TASKS[a.task][0]
    ov = {}
    for kv in a.override:
        k, v = kv.split("=")
        ov[k] = float(v)
    for seed in a.seeds:
        if a.inventory.startswith("proc-"):
            from bdex.assets.tools import sample_inventory
            spec = make(seed, tools=sample_inventory(seed, 3, a.inventory[5:]), **ov)
        elif a.inventory == "heldout":
            from bdex.assets.tools import heldout_inventory
            spec = make(seed, tools=heldout_inventory(), **ov)
        else:
            spec = make(seed, **ov)
        env = make_env(spec, render=seed in a.video_seeds)
        env.reset(seed=seed)
        tools = tool_table(spec)
        ex = Executor(env)
        ex.hold(10)
        state0 = env.unwrapped.get_state_dict()
        stage_states = {1: state0}
        stages = (1,) if (a.task in ONE_PASS or a.only_stage1) else (1, 2)   # one contact covers both / stage-1 study
        for stage in stages:
            if stage not in stage_states:
                break
            env.unwrapped.set_state_dict(stage_states[stage])
            ex = Executor(env)
            ex.hold(2)
            t0 = time.time()
            C = candidates_for(spec, ex, stage)
            plan_s = time.time() - t0
            summ = summarize_candidates(C)
            reps = representatives(C)
            with rows_f.open("a") as f:
                f.write(json.dumps(dict(seed=seed, stage=stage, cid="__screen__", screen=summ, plan_s=plan_s,
                                        n_options=len(reps), params=spec.params), default=float) + "\n")
            print(f"[{a.task} s{seed} st{stage}] {summ['feasible']}/{summ['n']} feasible, {len(reps)} options, "
                  f"plan {plan_s:.0f}s", flush=True)
            ref_state = None
            if stage == 1 and a.stage1_ref_only:
                reps.sort(key=lambda c: (-round(c.features.get("align", 0), 2), abs(c.grasp.s),
                                         -c.features.get("engage", 0) - c.features.get("fill_ratio", 0)))
            for c in reps:
                if stage == 1 and a.stage1_ref_only and ref_state is not None:
                    break
                vid = None
                if seed in a.video_seeds:
                    vid = out / "videos" / f"s{seed}_st{stage}_{c.tool_id}_{c.grasp.grasp_id}{'_flip' if c.flip else ''}_{c.mode}.mp4"
                if (seed, stage, c.cid) in done and stage == 2:
                    continue
                r, exr = run_option(env, spec, stage_states[stage], c, tools, stage, vid)
                r.update(seed=seed, params=spec.params, override=ov)
                if (seed, stage, c.cid) not in done:
                    with rows_f.open("a") as f:
                        f.write(json.dumps(r, default=float) + "\n")
                print(f"   {c.cid:70s} -> {'OK ' if r['stage_success'] else 'no '} "
                      f"{ {k: round(v, 3) for k, v in r['eval'].items() if isinstance(v, float)} }", flush=True)
                if stage == 1 and r["stage_success"] and ref_state is None:
                    exr.return_tool()
                    go_ready(exr)
                    exr.hold(5)
                    ref_state = env.unwrapped.get_state_dict()
                    stage_states[2] = ref_state
            if stage == 1 and 2 in stages and 2 not in stage_states and a.ref_closed_loop and reps:
                from bdex.eval.episode import run_stage_closed_loop
                moved = {}
                for l in rows_f.read_text().splitlines():
                    r = json.loads(l)
                    if r["seed"] == seed and r["stage"] == 1 and r.get("B_after"):
                        moved[r["cid"]] = float(np.linalg.norm(np.subtract(r["B_after"][:3], r["B_before"][:3])))
                for c in sorted(reps, key=lambda c: -moved.get(c.cid, 0.0))[:3]:
                    env.unwrapped.set_state_dict(state0)
                    exr = Executor(env)
                    exr.hold(3)
                    R = run_stage_closed_loop(spec, exr, 1, lambda C, k, prev, c=c: next(
                        (x for x in C if x.feasible and x.tool_id == c.tool_id and x.grasp.grasp_id == c.grasp.grasp_id
                         and x.mode == c.mode), None), a.ref_closed_loop)
                    print(f"   closed-loop reference {c.cid}: success={R.success} attempts={len(R.attempts)}", flush=True)
                    with (out / "refs.jsonl").open("a") as f:      # kept out of rows.jsonl (not a single-shot row)
                        f.write(json.dumps(dict(seed=seed, stage=1, option=c.cid, success=R.success,
                                                attempts=len(R.attempts), evals=[x.get("eval") for x in R.attempts]),
                                           default=float) + "\n")
                    if R.success:
                        exr.return_tool()
                        go_ready(exr)
                        exr.hold(5)
                        stage_states[2] = env.unwrapped.get_state_dict()
                        break
        env.close()


if __name__ == "__main__":
    main()
