"""Fallback stage A parameter search: random search over physically meaningful plan parameters on training seeds
(0..), best configurations re-checked on held-out seeds later. Writes results/scripted/<condition>/search.jsonl.

  python search_scripted.py --condition bare_gripper --n 40 --seeds 3 --rng 0
"""
import argparse, json, time
from dataclasses import asdict
from pathlib import Path
import numpy as np
from scripted import PlanParams, run_plan

SPACE = dict(contact_angle_deg=(30, 70), push_angle_deg=(40, 88), push_depth=(0.005, 0.03), lift_offset=(0.0, 0.06),
             approach_clear=(0.03, 0.09), transfer_margin=(0.01, 0.06), transfer_angle_deg=(5, 45), approach_low_z=(0.015, 0.06),
             roll_deg=(-90, 90), pitch_deg=(-30, 30), lift_speed_cap=(0.2, 1.0))

TOOL_SPACE = dict(pitch_deg=(0, 40), yaw_deg=(-70, 30), z_insert=(0.004, 0.025), f_max=(10, 40), lift_speed_cap=(0.3, 0.8),
                  lift_clear=(0.0, 0.04), transfer_angle_deg=(10, 30), insert_beyond=(-0.03, 0.04), approach_clear=(0.03, 0.09),
                  push_depth=(0.005, 0.02), lat_gain=(1.0, 3.0))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition", required=True)
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--rng", type=int, default=0)
    ap.add_argument("--space", default="default", choices=["default", "tools"])
    ap.add_argument("--fix", default="", help="python dict literal of fixed params, e.g. \"dict(jaw=-1)\"")
    a = ap.parse_args()
    rng = np.random.RandomState(a.rng)
    out = Path("results/scripted") / a.condition
    out.mkdir(parents=True, exist_ok=True)
    fix = eval(a.fix) if a.fix else {}
    with open(out / f"search_rng{a.rng}.jsonl", "a") as f:
        for k in range(a.n):
            prm = {key: float(rng.uniform(*rg)) for key, rg in (TOOL_SPACE if a.space == "tools" else SPACE).items()}
            if a.condition == "bare_gripper" and "jaw" not in fix:
                prm["jaw"] = float(rng.choice([-1.0, 1.0]))
            prm.update(fix)
            t = time.time()
            res = run_plan(a.condition, PlanParams(**prm), list(range(1000 + 10 * a.rng, 1000 + 10 * a.rng + a.seeds)))
            rec = dict(params=prm, succ=float(np.mean([r["success"] for r in res])), peak=float(np.mean([r["peak_h"] for r in res])),
                       crossed=float(np.mean([r["crossed"] for r in res])), drops=float(np.mean([r.get("tool_dropped", False) for r in res])),
                       phases=[r["final_phase"] for r in res], dt=time.time() - t)
            f.write(json.dumps(rec) + "\n"); f.flush()
            print(k, round(rec["succ"], 2), round(rec["peak"], 3), rec["crossed"], rec["drops"], rec["phases"], flush=True)
