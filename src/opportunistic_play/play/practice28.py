"""Practice on training objects: goal-directed episodes with self-sampled starts and goals, never the frozen ones. At each decision every proposal is simulated from the saved state,
so one state yields a dozen labelled primitives drawn from the planner's own proposal distribution. Output has the shape of a play dataset (ds/effect_library.json, ds/index.json), so the outcome model reads it unchanged.
  python -m opportunistic_play.play.practice28 --asset A --tool ycb:T --seconds 300 --seed 1 --out results/oplay28/practice/p1/A/T/ds"""
from __future__ import annotations

import argparse, json, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import dump_json
from opportunistic_play.planning.eval28 import SPLIT, STEP_SPEC, object_spec, run_cell


def sample_trials(o, rng, n=400, near=0.0, verts=None, step=None, p_tilt=0.5):
    """Starts and goals from the object's stable poses, drawn afresh: continuous yaw and position, so a frozen trial is never repeated. With probability `near` the object starts a few mm to 3 cm from the fixture."""
    P = o["poses"]; pairs = o.get("valid_pairs") or []; ok = sorted(set(o.get("valid_yaw") or []) | {x["i"] for x in pairs}); pr = np.array([P[i]["prob"] for i in ok]); pr = pr / pr.sum(); out = []
    for k in range(n):
        i = int(rng.choice(ok, p=pr)); yaw = float(rng.uniform(-180, 180)); Rs = R.from_euler("z", yaw, degrees=True) * R.from_quat(P[i]["q_xyzw"]); xy = [float(rng.uniform(-0.14, -0.06)), float(rng.uniform(-0.10, 0.03))]; tgt = None
        if verts is not None and rng.random() < near:
            Vw = Rs.apply(verts); c = np.asarray(step["center_xy"], float); h = np.array([step["half_x"], step["half_y"]]); gap = float(rng.uniform(0.004, 0.03)); side = int(rng.integers(3))
            if side == 0:
                xy = [float(rng.uniform(c[0] - h[0], c[0] + h[0])), float(c[1] - h[1] - gap - Vw[:, 1].max())]
            elif side == 1:
                xy = [float(c[0] + h[0] + gap - Vw[:, 0].min()), float(rng.uniform(c[1] - h[1], c[1] + h[1]))]
            else:
                xy = [float(c[0] - h[0] - gap - Vw[:, 0].max()), float(rng.uniform(c[1] - h[1], c[1] + h[1]))]
        opts = [x["j"] for x in pairs if x["i"] == i]
        if opts and rng.random() < p_tilt:
            tgt = int(rng.choice(opts)); Rg = R.from_euler("z", float(rng.uniform(-180, 180)), degrees=True) * R.from_quat(P[tgt]["q_xyzw"]); rv = (Rg * Rs.inv()).as_rotvec(); goal = "reorient"
        else:
            rv = np.array([0, 0, float(np.radians(rng.choice([-1, 1]) * rng.uniform(50, 179)))]); goal = "yaw"
        out.append(dict(k=10000 + k, goal=goal, pose=i, yaw_deg=yaw, origin_xy=xy, q_start_xyzw=Rs.as_quat().tolist(), rotvec_goal_w=np.asarray(rv).tolist(), target_pose=tgt))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--asset", required=True); ap.add_argument("--tool", required=True); ap.add_argument("--seconds", type=float, default=300); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--out", required=True); ap.add_argument("--planner-json", default='{"candidates": 12, "frac_arc": 0.7, "frac_direct": 0.05, "frac_chain": 0.05, "oracle_noise": 0.6, "rising": true}'); ap.add_argument("--library", default=None); ap.add_argument("--max-actions", type=int, default=120); ap.add_argument("--near", type=float, default=0.0); ap.add_argument("--p-tilt", type=float, default=0.5)
    ap.add_argument("--policy", default="oracle"); ap.add_argument("--trajectories", action="store_true"); ap.add_argument("--checkpoint"); ap.add_argument("--pom")
    a = ap.parse_args(); split = json.loads(SPLIT.read_text()); assert a.asset in split["train"] + split.get("dev_exposed", []), "practice runs on training objects only"; rng = np.random.default_rng(a.seed); lib = None
    if a.library:
        from opportunistic_play.play.library28 import Library28
        lib = Library28.load(a.library)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); cf = []; V = None
    if a.near > 0:
        from opportunistic_play.objects import ObjectModel
        V = np.asarray(ObjectModel.from_spec(object_spec(split, a.asset)).hull.vertices, float)
    tr = sample_trials(split["objects"][a.asset], rng, near=a.near, verts=V, step=STEP_SPEC, p_tilt=a.p_tilt); t0 = time.time()
    wm = pom = None; traj = []
    if a.policy in ("pom", "wm"):                                                      # the learned planner drives, so the states are the ones it reaches itself; every proposal is still labelled in simulation (shadow in the planner JSON)
        from opportunistic_play.models.pom28 import POM
        from opportunistic_play.models.wm28 import load_any
        wm = load_any(a.checkpoint); pom = POM.load(a.pom) if a.pom else None
    run_cell(a.asset, a.tool, out / "cells", policy=a.policy, planner=json.loads(a.planner_json), library=lib, wm=wm, pom=pom, traj=(traj if a.trajectories else None), max_actions=a.max_actions, seed=a.seed, split=split, trials=tr, cf=cf, deadline=t0 + a.seconds, verbose=False)
    eps = []
    for i, z in enumerate(traj):
        np.savez_compressed(out / f"tr_{i:05d}.npz", **z); eps.append(dict(episode_id=f"{out.parent.name}/tr_{i:05d}", effector_id=a.tool, n_ticks=int(len(z["action"])), file=f"tr_{i:05d}.npz", step_geometry=dict(center=[STEP_SPEC["center_xy"][0], STEP_SPEC["center_xy"][1], STEP_SPEC["height"] / 2], half=[STEP_SPEC["half_x"], STEP_SPEC["half_y"], STEP_SPEC["height"] / 2])))
    dump_json(dict(records=cf), out / "effect_library.json"); dump_json(dict(manifest=dict(object_spec=object_spec(split, a.asset)), episodes=eps), out / "index.json"); print(len(cf), "records in", round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    main()
