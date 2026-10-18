"""Which learned groove-turn parameter matters? Held-out episodes for: analytical default, CEM-learned, and the
learned parameters with one parameter at a time reset to its default value.

  python scripts/rl_ablate.py --task coin_lock --test 200..231 -> results/rl/<task>/ablation.json
"""
import argparse, json, sys
from multiprocessing import get_context
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rl_groove_turn import DEFAULT, NAMES, choose_option, episode  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", default="coin_lock")
    ap.add_argument("--dir", default=None)
    ap.add_argument("--test", type=int, nargs="+", default=list(range(200, 232)))
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    d = Path(a.dir or f"results/rl/{a.task}")
    learned = json.loads((d / "summary.json").read_text())["learned_skill"]
    opts = json.loads((d / "options.json").read_text())
    pool = get_context("spawn").Pool(a.workers, maxtasksperchild=4)
    for seed, o in pool.imap_unordered(choose_option, [(a.task, s, "any") for s in a.test if str(s) not in opts]):
        opts[str(seed)] = o
    (d / "options.json").write_text(json.dumps(opts, indent=1))
    test = [s for s in a.test if opts.get(str(s))]
    arms = {"default": {}, "learned": dict(learned)}
    for k, v0 in zip(NAMES, DEFAULT):
        arms[f"learned_but_{k}_default"] = dict(learned, **{k: float(v0)})
    jobs = [(arm, s) for arm in arms for s in test]
    res = pool.map(episode, [(a.task, s, opts[str(s)], arms[arm]) for arm, s in jobs])
    pool.close()
    by = {arm: [r for (ar, _), r in zip(jobs, res) if ar == arm] for arm in arms}
    succ = {arm: np.array([r["success"] for r in rr], float) for arm, rr in by.items()}
    rng = np.random.default_rng(0)
    n = len(test)
    out = dict(task=a.task, n=n, seeds=test, arms={})
    for arm in arms:
        x = succ[arm] - succ["default"]
        y = succ["learned"] - succ[arm]
        bd = [x[i].mean() for i in (rng.integers(0, n, n) for _ in range(4000))]
        bl = [y[i].mean() for i in (rng.integers(0, n, n) for _ in range(4000))]
        errs = [r["yaw_err"] for r in by[arm] if r["yaw_err"] is not None]
        out["arms"][arm] = dict(skill=arms[arm], success=float(succ[arm].mean()),
                                vs_default=[float(x.mean()), float(np.percentile(bd, 2.5)), float(np.percentile(bd, 97.5))],
                                learned_minus_this=[float(y.mean()), float(np.percentile(bl, 2.5)), float(np.percentile(bl, 97.5))],
                                yaw_err_median=float(np.median(errs)) if errs else None,
                                by_tool={t: float(np.mean([r["success"] for r, s in zip(by[arm], test) if opts[str(s)]["tool"] == t]))
                                         for t in sorted({opts[str(s)]["tool"] for s in test})})
    with (d / "ablation_episodes.jsonl").open("w") as f:
        for (arm, s), r in zip(jobs, res):
            f.write(json.dumps(dict(arm=arm, tool=opts[str(s)]["tool"], **r)) + "\n")
    (d / "ablation.json").write_text(json.dumps(out, indent=1))
    for arm, v in out["arms"].items():
        print(f"{arm:32s} success {v['success']:.2f}  vs default {np.round(v['vs_default'], 2)}  "
              f"learned-this {np.round(v['learned_minus_this'], 2)}  err {v['yaw_err_median']}  {v['by_tool']}", flush=True)


if __name__ == "__main__":
    main()
