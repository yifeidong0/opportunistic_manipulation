"""Scan DexCanvas shards: per trajectory, object category, action label, net/total rotation, yaw change, z range,
contact statistics. Output results/dexcanvas/scan.csv (reads only object + contact columns row-group by row-group)."""
import sys, csv, numpy as np, pyarrow.parquet as pq
from scipy.spatial.transform import Rotation as R
out = open("results/dexcanvas/scan.csv", "a")
w = csv.writer(out)
if out.tell() == 0:
    w.writerow(["shard", "row", "traj", "category", "label", "frames", "fps", "net_rot_deg", "total_rot_deg", "yaw_deg", "z_min", "z_max", "dz", "dxy", "contact_frac", "n_joints", "max_f"])
for f in sys.argv[1:]:
    pf = pq.ParquetFile(f); sh = f.split("-")[-1].split(".")[0]
    for rg in range(pf.metadata.num_row_groups):
        t = pf.read_row_group(rg, columns=["trajectory_id", "action_label", "num_frames", "frame_rate_hz", "objects", "contacts"]).to_pylist()[0]
        o = t["objects"][0]; p = np.array(o["position_world_m"]); rv = np.array(o["rotation_world_rotvec_rad"])
        Rm = R.from_rotvec(rv); rel = (Rm[1:] * Rm[:-1].inv()).magnitude()
        yaw = np.unwrap(Rm.as_euler("zyx")[:, 0])
        C = t["contacts"]; nz = sum(1 for c in C if c); joints = {cc["joint_name"] for c in C for cc in c}
        mf = max((np.linalg.norm(cc["total_force_world_n"]) for c in C for cc in c), default=0.0)
        w.writerow([sh, rg, t["trajectory_id"], o["category"], t["action_label"], t["num_frames"], t["frame_rate_hz"],
                    round(np.degrees((Rm[-1] * Rm[0].inv()).magnitude()), 1), round(np.degrees(rel.sum()), 1), round(np.degrees(yaw[-1] - yaw[0]), 1),
                    round(p[:, 2].min(), 3), round(p[:, 2].max(), 3), round(p[:, 2].max() - p[:, 2].min(), 3), round(np.linalg.norm(p[-1, :2] - p[0, :2]), 3),
                    round(nz / len(C), 2), len(joints), round(mf, 1)])
    out.flush(); print("done", f, flush=True)
