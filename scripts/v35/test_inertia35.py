"""Mount angular-drift diagnostic under impact and sustained load, with / without a rotational-inertia floor on the tool body."""
import json, os, sys, time
import numpy as np
sys.path.insert(0, "src")
import opportunistic_play.phase35.env35 as E35
from opportunistic_play.phase35.env35 import make_rigid_env
from opportunistic_play.envs.robot_controller import delta_action
from scipy.spatial.transform import Rotation as R

CAT = json.load(open("docs/cross_effector_wm_3_5/CATALOG_35.json"))
for floor in (0.0, 1e-3, 1e-2):
    E35.INERTIA_FLOOR = floor
    for gid in ("040_large_marker:g0", "042_adjustable_wrench:g0", "030_fork:g0"):
        g = CAT["grasps"][gid]; tool = g["tool"]; env = make_rigid_env(tool, g["T_GT"], grasp_width=g["width"], tool_collision=CAT["tools"][tool]["collision"]); u = env.unwrapped; env.reset(seed=0); m = u.measure(); t0 = time.time()
        ts = u.tool_state(); Pw = (ts["T_WT"][:3, :3] @ u.tool_info["V_mesh"].T).T + ts["T_WT"][:3, 3]; tip = Pw[np.argmax(np.linalg.norm(Pw - m["tcp_p"], axis=1))]; worst_l = 0.0
        for k in range(30):                                                   # sustained 25 N lateral at the far end
            u.apply_tool_force([25.0, 0.0, 0.0], tip); env.step(np.zeros(7, np.float32)); m = u.measure(); worst_l = max(worst_l, m["mount_drift_deg"])
        tq = m["tcp_q"]; Rt = R.from_quat([tq[1], tq[2], tq[3], tq[0]]); worst_i = 0.0; F = 0.0; hit = None
        for k in range(80):                                                   # impact: drive the tool into the table at 1.2 cm/tick, stop 20 ticks after contact or above 60 N
            a = delta_action(m["tcp_p"], R.from_quat([m["tcp_q"][1], m["tcp_q"][2], m["tcp_q"][3], m["tcp_q"][0]]), m["tcp_p"] + np.array([0, 0, -0.012]), Rt, u.jaw_cmd); env.step(a); m = u.measure(); tc = [c for c in u.tool_contacts() if c["role"] == "table"]
            f = sum(c["J"] for c in tc) * 500; F = max(F, f); worst_i = max(worst_i, m["mount_drift_deg"])
            if tc and hit is None:
                hit = k
            if hit is not None and (k > hit + 20 or f > 60):
                break
        print(f"floor {floor:.0e} {gid:26s} lateral25N drift {worst_l:5.2f} deg | impact peak {F:5.1f} N drift {worst_i:5.2f} deg | {(110) / (time.time() - t0):.0f} ticks/s", flush=True); env.close()
