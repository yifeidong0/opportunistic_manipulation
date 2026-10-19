"""Fallback stage A: roll out a frozen scripted plan on a seed range and save a replayable demonstration dataset.

Each episode -> results/demos/<condition>/<tag>/ep_<seed>.npz with obs, act (exact PPO action representation),
rew, next_obs, term, env state (ManiSkill get_state, for replay/debugging), plus summary.json (success / failure of
every episode; failures are kept). The generator rules never enter the learned policy.

  python make_demos.py --condition bare_gripper --tag train --seeds 0 200 --params "dict(plan='wedge', ...)"
"""
import argparse
import json
from pathlib import Path

import numpy as np

from scripted import PlanParams, run_plan

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--seeds", type=int, nargs=2, required=True)
    ap.add_argument("--params", required=True)
    ap.add_argument("--exec-noise", type=float, default=0.0, help="DART noise std on executed EE actions (labels stay clean)")
    a = ap.parse_args()
    prm = eval(a.params)
    out = Path("results/demos") / a.condition / a.tag
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for s in range(*a.seeds):
        r = run_plan(a.condition, PlanParams(**prm), [s], record=True, exec_noise=a.exec_noise)[0]
        tr = r.pop("traj")
        np.savez_compressed(out / f"ep_{s}.npz", **tr)
        rows.append(r)
        print(s, r["success"], round(r["peak_h"], 3), r["steps"], flush=True)
    summ = dict(condition=a.condition, params=prm, exec_noise=a.exec_noise, n=len(rows), success_rate=float(np.mean([r["success"] for r in rows])),
                episodes=rows)
    (out / f"summary_{a.seeds[0]}_{a.seeds[1]}.json").write_text(json.dumps(summ, indent=1))
    print("success rate", summ["success_rate"])
