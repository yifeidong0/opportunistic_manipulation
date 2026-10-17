"""Online check of the offline policy comparison: full closed-loop episodes on NEW scene seeds, where stage 2 starts
from whatever stage 1 actually left. One execution per stage (k = 1), the chosen policy picks among the planner's
representative options (one per tool x grasp x flip x mode).

  python scripts/run_policies_online.py --task slot_extract_align --policy learned --seeds 100 101 --out results/online_v1
"""

import argparse
import json
import sys
import time
from pathlib import Path

import imageio
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from benchmark_sweep import representatives  # noqa: E402

from bdex.envs.base import make_env  # noqa: E402
from bdex.envs.tasks import TASKS  # noqa: E402
from bdex.eval.episode import candidates_for, measured_B, tool_table  # noqa: E402
from bdex.eval.policies import feature_vector, load_rows, ok, ranked, train_scorer  # noqa: E402
from bdex.execution.controller import Executor  # noqa: E402
from bdex.execution.rollout import run_stage  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # noqa: E402
from bdex.envs.tasks import ONE_PASS  # noqa: E402


def as_row(c):
    return dict(features=c.features, tool=c.tool_id, tool_patch=c.tool_patch.pid, mode=c.mode, flip=c.flip,
                grasp=c.grasp.grasp_id, grasp_s=c.grasp.s, _c=c)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--policy", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", required=True)
    ap.add_argument("--out", default="results/online_v1")
    ap.add_argument("--video", action="store_true")
    a = ap.parse_args()
    out = Path(a.out) / a.task
    (out / "videos").mkdir(parents=True, exist_ok=True)
    model = None
    if a.policy in ("learned", "learned_lcb"):
        tr = load_rows(Path("results/bench_v1"), a.task)
        rows = []
        for r in tr:
            for k in ((1, 2) if a.task in ONE_PASS else (r["stage"],)):
                rows.append((feature_vector(r), ok(r, k)))
        model = train_scorer(np.stack([x for x, _ in rows]), np.array([y for _, y in rows], float), seed=0)
    ev = TASKS[a.task][1]
    done = set()
    if (out / "episodes.jsonl").exists():          # resumable: skip (policy, seed) already recorded
        for l in (out / "episodes.jsonl").read_text().splitlines():
            if l.strip():
                r = json.loads(l)
                done.add((r["policy"], r["seed"]))
    for seed in a.seeds:
        if (a.policy, seed) in done:
            continue
        spec = TASKS[a.task][0](seed)
        env = make_env(spec, render=a.video)
        env.reset(seed=seed)
        ex = Executor(env, record_every=3 if a.video else 0)
        ex.hold(10)
        tools = tool_table(spec)
        stages = (1,) if a.task in ONE_PASS else (1, 2)
        rec = dict(task=a.task, policy=a.policy, seed=seed, stages=[], params=spec.params)
        rng = np.random.default_rng(seed)
        for st in stages:
            t0 = time.time()
            C = candidates_for(spec, ex, st)
            reps = [as_row(c) for c in representatives(C)]
            order = ranked(a.policy, a.task, st, reps,
                           sorted(tools), rng=rng, model=model)
            # the first-ranked choice is executed; a choice that the geometric screen rejected (None, e.g. the
            # semantic baseline picking a tool by name that cannot reach) counts as a failed attempt, as offline
            pick = order[0] if order else None
            plan_s = time.time() - t0
            if pick is None:
                rec["stages"].append(dict(stage=st, chosen=None, success=False, n_options=len(reps), plan_s=plan_s,
                                          reason="chosen tool/grasp not executable"))
                break
            c = pick["_c"]
            o = run_stage(ex, c, tools[c.tool_id][1], tools[c.tool_id][0])
            p, q, _ = measured_B(ex)
            e = ev(spec, p, q)
            if o.get("checkpoint_B"):
                ck = np.asarray(o["checkpoint_B"])
                e["stage1"] = bool(ev(spec, ck[:3], ck[3:])["stage1"])
            succ = bool(e[f"stage{st}"]) if a.task not in ONE_PASS else bool(e["stage2"])
            rec["stages"].append(dict(stage=st, chosen=c.cid, tool=c.tool_id, grasp=c.grasp.grasp_id, eval=e,
                                      success=succ, n_options=len(reps), plan_s=plan_s,
                                      max_f_tool_fixture=o["max_f_tool_fixture"], grasp_rot_drift_deg=o["grasp_rot_drift_deg"]))
            print(f"[{a.task} {a.policy} s{seed} st{st}] {c.cid} -> {'OK' if succ else 'no'} "
                  f"{ {k: round(v, 3) for k, v in e.items() if isinstance(v, float)} }", flush=True)
            if not succ:
                break
        rec["success"] = bool(rec["stages"]) and all(s["success"] for s in rec["stages"]) and \
            len(rec["stages"]) == len(stages)
        if a.task in ONE_PASS and rec["stages"]:
            rec["stage1_success"] = bool(rec["stages"][0].get("eval", {}).get("stage1"))
        if a.video and ex.log.frames:
            vp = out / "videos" / f"{a.policy}_s{seed}.mp4"
            imageio.mimsave(vp, ex.log.frames, fps=13)
            rec["video"] = str(vp)
        with (out / "episodes.jsonl").open("a") as f:
            f.write(json.dumps(rec, default=float) + "\n")
        env.close()


if __name__ == "__main__":
    main()
