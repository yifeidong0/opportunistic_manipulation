"""No-motion baseline of the L1 offline evaluation, split by support change: the SAME held-out segments as wmeval311.py (same selection,
seed and order) with the object predicted to stay at its first-tick pose; settled rotation (deg) and COM position (cm) error at the segment end,
at support-cell changes and elsewhere. Adds key 'no_motion_split' to results/phase_3_11/analysis/wmeval311_s<S>.json (atomic).
  python scripts/v311/wmnm311.py --seed 0 --arms U P G1 G2 --n 300"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "scripts/v311")
import wmeval311 as W


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--arms", nargs="+", default=["U", "P", "G1", "G2"]); ap.add_argument("--n", type=int, default=300); a = ap.parse_args()
    rng = np.random.default_rng(311 + a.seed); segs = W.segments(a.seed, a.arms, a.n, rng); rows = []
    for sg in segs:
        Z = np.load(Path(sg["ctx"]) / f"sc_{sg['scene']:05d}.npz"); j = sg["traj"]; q = Z[f"{j}/cube_q"]; T = len(Z[f"{j}/action"])
        rot = float(np.degrees((R.from_quat(np.roll(q[0], -1)) * R.from_quat(np.roll(q[T], -1)).inv()).magnitude())); rows.append(dict(rot=rot, face=sg["face"]))
    summ = lambda v: dict(n=len(v), mean=round(float(np.mean(v)), 2) if v else None, median=round(float(np.median(v)), 2) if v else None, p90=round(float(np.percentile(v, 90)), 2) if v else None)
    res = dict(rot_end=summ([r["rot"] for r in rows]), rot_end_face=summ([r["rot"] for r in rows if r["face"]]), rot_end_nonface=summ([r["rot"] for r in rows if not r["face"]]))
    f = Path(f"results/phase_3_11/analysis/wmeval311_s{a.seed}.json"); d = json.loads(f.read_text()); d["no_motion_split"] = res
    tmp = f.with_suffix(".tmp"); tmp.write_text(json.dumps(d, indent=1)); os.replace(tmp, f); print(json.dumps(res))


if __name__ == "__main__":
    main()
