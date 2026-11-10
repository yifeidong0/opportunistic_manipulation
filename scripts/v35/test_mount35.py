"""Phase 3.5 engineering check: rigid mount at reset. Tool-gripper contacts, drift at rest, drift under load (tool pressed on the table), per-tick cost.
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v35/test_mount35.py"""
import json, sys, time
import numpy as np
sys.path.insert(0, "src")
from opportunistic_play.phase35.env35 import make_rigid_env
from opportunistic_play.envs.robot_controller import delta_action
from scipy.spatial.transform import Rotation as R

BANK = json.load(open("docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json"))
for gid in ["030_fork:115", "043_phillips_screwdriver:127", "048_hammer:123"]:
    g = BANK["grasps"][gid]; tool = g["tool"]; coll = BANK["tools"][tool]["collision"]
    env = make_rigid_env(tool, g["T_GT_requested"], grasp_width=g.get("width") or 0.02, tool_collision=coll, object_spec=None)
    u = env.unwrapped; t0 = time.time(); env.reset(seed=0); m = u.measure()
    gc = u.gripper_tool_contacts(); print(gid, "after reset: drift %.2f mm %.2f deg" % (m["mount_drift_mm"], m["mount_drift_deg"]), "gripper-tool contacts", len(gc), "pieces", u.n_collision_pieces, "jaw", round(u.jaw_cmd, 2))
    for k in range(20):
        env.step(np.zeros(7, np.float32))
    m = u.measure(); print("  rest 20 ticks: drift %.2f mm %.2f deg" % (m["mount_drift_mm"], m["mount_drift_deg"]), "tool z", round(float(m["tool_p"][2]), 3), "tool contacts", [(c["role"], round(c["J"] * 500, 1)) for c in u.tool_contacts()][:4])
    # load: drive the TCP straight down until the tool hits the table, hold 20 ticks
    tp = m["tcp_p"].copy(); tq = m["tcp_q"]; Rt = R.from_quat([tq[1], tq[2], tq[3], tq[0]]); hit = None; worst = (0, 0); F = 0
    for k in range(80):
        a = delta_action(m["tcp_p"], R.from_quat([m["tcp_q"][1], m["tcp_q"][2], m["tcp_q"][3], m["tcp_q"][0]]), m["tcp_p"] + np.array([0, 0, -0.012]), Rt, u.jaw_cmd)
        env.step(a); m = u.measure(); tc = [c for c in u.tool_contacts() if c["role"] == "table"]
        f = sum(c["J"] for c in tc) * 500; F = max(F, f)
        worst = (max(worst[0], m["mount_drift_mm"]), max(worst[1], m["mount_drift_deg"]))
        if tc and hit is None:
            hit = k
        if hit is not None and (k > hit + 20 or f > 60):
            break
    print("  loaded: table hit at tick", hit, "peak table force %.1f N" % F, "worst drift %.2f mm %.2f deg" % worst, "ticks/s %.1f" % ((k + 21) / (time.time() - t0)))
    env.close()
