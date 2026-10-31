"""Practice on training objects: goal-directed episodes with self-sampled starts and goals, never the frozen ones. At each decision every proposal is simulated from the saved state,
so one state yields a dozen labelled primitives drawn from the planner's own proposal distribution. Output has the shape of a play dataset (ds/effect_library.json, ds/index.json), so the outcome model reads it unchanged.
  python -m opportunistic_play.play.practice28 --asset A --tool ycb:T --seconds 300 --seed 1 --out results/oplay28/practice/p1/A/T/ds"""
from __future__ import annotations

import argparse, json, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import dump_json
from opportunistic_play.planning.eval28 import SPLIT, object_spec, run_cell


def sample_trials(o, rng, n=400):
    """Starts and goals from the object's stable poses, drawn afresh: continuous yaw and position, so a frozen trial is never repeated."""
    P = o["poses"]; pairs = o.get("valid_pairs") or []; ok = sorted(set(o.get("valid_yaw") or []) | {x["i"] for x in pairs}); pr = np.array([P[i]["prob"] for i in ok]); pr = pr / pr.sum(); out = []
    for k in range(n):
        i = int(rng.choice(ok, p=pr)); yaw = float(rng.uniform(-180, 180)); Rs = R.from_euler("z", yaw, degrees=True) * R.from_quat(P[i]["q_xyzw"]); xy = [float(rng.uniform(-0.14, -0.06)), float(rng.uniform(-0.10, 0.03))]; tgt = None
        opts = [x["j"] for x in pairs if x["i"] == i]
        if opts and rng.random() < 0.5:
            tgt = int(rng.choice(opts)); Rg = R.from_euler("z", float(rng.uniform(-180, 180)), degrees=True) * R.from_quat(P[tgt]["q_xyzw"]); rv = (Rg * Rs.inv()).as_rotvec(); goal = "reorient"
        else:
            rv = np.array([0, 0, float(np.radians(rng.choice([-1, 1]) * rng.uniform(50, 179)))]); goal = "yaw"
        out.append(dict(k=10000 + k, goal=goal, pose=i, yaw_deg=yaw, origin_xy=xy, q_start_xyzw=Rs.as_quat().tolist(), rotvec_goal_w=np.asarray(rv).tolist(), target_pose=tgt))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--asset", required=True); ap.add_argument("--tool", required=True); ap.add_argument("--seconds", type=float, default=300); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--out", required=True); ap.add_argument("--planner-json", default='{"candidates": 12, "frac_arc": 0.5, "frac_direct": 0.15, "frac_chain": 0.15, "w_yaw": 0.4, "oracle_noise": 0.6}'); ap.add_argument("--library", default=None); ap.add_argument("--max-actions", type=int, default=120)
    a = ap.parse_args(); split = json.loads(SPLIT.read_text()); assert a.asset in split["train"], "practice runs on training objects only"; rng = np.random.default_rng(a.seed); lib = None
    if a.library:
        from opportunistic_play.play.library28 import Library28
        lib = Library28.load(a.library)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); cf = []; tr = sample_trials(split["objects"][a.asset], rng); t0 = time.time()
    run_cell(a.asset, a.tool, out / "cells", policy="oracle", planner=json.loads(a.planner_json), library=lib, max_actions=a.max_actions, seed=a.seed, split=split, trials=tr, cf=cf, deadline=t0 + a.seconds, verbose=False)
    dump_json(dict(records=cf), out / "effect_library.json"); dump_json(dict(manifest=dict(object_spec=object_spec(split, a.asset))), out / "index.json"); print(len(cf), "records in", round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    main()
