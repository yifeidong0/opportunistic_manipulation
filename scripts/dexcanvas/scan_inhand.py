"""Scan DexCanvas shards for in-hand manipulation features (the dataset's action_label is a grasp type, not a manipulation type).
Per trajectory: object lift above its start height, object rotation and translation RELATIVE TO THE WRIST (in-hand rotation / sliding),
world rotation, finger-contact changes (debounced, finger gaiting), contact coverage. Appends to results/dexcanvas/scan_inhand.csv.
  python scripts/dexcanvas/scan_inhand.py /home/yif/datasets/dexcanvas/data/train-000*.parquet
"""
import csv
import os
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from scipy.spatial.transform import Rotation as R

FINGERS = ("thumb", "index", "middle", "ring", "pinky", "palm")
OUT = Path(os.environ.get("SCAN_OUT", "results/dexcanvas/scan_inhand.csv"))
COLS = ["shard", "row", "traj", "category", "label", "frames", "fps", "dur_s", "lift_m", "z_range_m", "rot_hand_total_deg", "rot_hand_net_deg",
        "slide_hand_m", "rot_world_total_deg", "rot_world_net_deg", "dxy_world_m", "gait_changes", "max_fingers", "contact_frac", "grasp_frac"]


def features(t, shard, row):
    o = t["objects"][0]; h = t["hands"][0]; fps = float(t["frame_rate_hz"]); T = int(t["num_frames"])
    st = max(1, int(round(fps / 25)))                       # 25 Hz for the kinematic sums (suppresses tracking jitter)
    po = np.asarray(o["position_world_m"]); Ro = R.from_rotvec(np.asarray(o["rotation_world_rotvec_rad"]))
    ph = np.asarray(h["global_position_world_m"]); Rh = R.from_rotvec(np.asarray(h["global_rotation_world_rotvec_rad"]))
    z0 = float(np.median(po[:max(3, T // 20), 2]))
    Rrel = Rh.inv() * Ro; prel = Rh.inv().apply(po - ph)
    idx = np.arange(0, T, st)
    # finger contact sets per frame and debounced changes (a change counts once it persists >= 0.1 s)
    sets = []
    for c in t["contacts"]:
        s = 0
        for cc in c:
            f = next((i for i, k in enumerate(FINGERS) if cc["joint_name"].startswith(k)), None)
            if f is not None:
                s |= 1 << f
        sets.append(s)
    sets = np.asarray(sets); n_f = np.array([bin(int(s)).count("1") for s in sets])
    hold = max(1, int(0.1 * fps)); state, cnt, changes = sets[0], 0, 0
    for s in sets[1:]:
        if s != state:
            cnt += 1
            if cnt >= hold:
                state, cnt, changes = s, 0, changes + 1
        else:
            cnt = 0
    held = n_f[idx] >= 2                                    # frames where at least two fingers touch (in-hand phases)
    dRrel = (Rrel[idx[1:]] * Rrel[idx[:-1]].inv()).magnitude()
    dprel = np.linalg.norm(np.diff(prel[idx], axis=0), axis=1)
    both = held[1:] & held[:-1]
    dRw = (Ro[idx[1:]] * Ro[idx[:-1]].inv()).magnitude()
    return [shard, row, t["trajectory_id"], o["category"], t["action_label"], T, fps, round(T / fps, 2),
            round(float(po[:, 2].max() - z0), 4), round(float(np.ptp(po[:, 2])), 4),
            round(float(np.degrees(dRrel[both].sum())), 1), round(float(np.degrees((Rrel[-1] * Rrel[0].inv()).magnitude())), 1),
            round(float(dprel[both].sum()), 4), round(float(np.degrees(dRw.sum())), 1), round(float(np.degrees((Ro[-1] * Ro[0].inv()).magnitude())), 1),
            round(float(np.linalg.norm(po[-1, :2] - po[0, :2])), 4), changes, int(n_f.max()), round(float((n_f > 0).mean()), 3), round(float((n_f >= 2).mean()), 3)]


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    new = not OUT.exists()
    with OUT.open("a", newline="") as fo:
        w = csv.writer(fo)
        if new:
            w.writerow(COLS)
        for f in sys.argv[1:]:
            pf = pq.ParquetFile(f); sh = Path(f).stem.split("-")[-1]
            for rg in range(pf.metadata.num_row_groups):
                t = pf.read_row_group(rg, columns=["trajectory_id", "action_label", "num_frames", "frame_rate_hz", "objects", "contacts", "hands"]).to_pylist()[0]
                try:
                    w.writerow(features(t, sh, rg))
                except Exception as e:
                    print("skip", sh, rg, e, flush=True)
            fo.flush(); print("done", f, flush=True)
