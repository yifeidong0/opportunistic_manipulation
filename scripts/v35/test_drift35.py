"""Mount stiffness diagnostic: 25 N lateral at the fork tip for 30 ticks under drive-stiffness / solver-iteration variants."""
import json, os, sys, time
import numpy as np
sys.path.insert(0, "src")
import opportunistic_play.phase35.env35 as E35
from opportunistic_play.phase35.env35 import make_rigid_env

CAT = json.load(open("docs/cross_effector_wm_3_5/CATALOG_35.json"))
for gid in ["030_fork:g0", "056_tennis_ball:g0"]:
    g = CAT["grasps"][gid]; tool = g["tool"]
    for stiff, damp, it in [(2e6, 2e4, (15, 1)), (2e6, 2e4, (40, 4)), (2e5, 2e3, (15, 1)), (2e5, 2e3, (40, 4)), (1e7, 1e5, (40, 4))]:
        src = open("src/opportunistic_play/phase35/env35.py").read()
        E35.STIFF = (stiff, damp)
        from mani_skill.utils.structs.types import SceneConfig, SimConfig
        env = make_rigid_env(tool, g["T_GT"], grasp_width=g["width"], tool_collision=CAT["tools"][tool]["collision"], sim_config=SimConfig(sim_freq=500, control_freq=10, scene_config=SceneConfig(solver_position_iterations=it[0], solver_velocity_iterations=it[1])))
        u = env.unwrapped; env.reset(seed=0); m = u.measure(); worst = (0, 0); t0 = time.time()
        ts = u.tool_state(); Pw = (ts["T_WT"][:3, :3] @ u.tool_info["V_mesh"].T).T + ts["T_WT"][:3, 3]; tip = Pw[np.argmax(np.linalg.norm(Pw - m["tcp_p"], axis=1))]
        for k in range(30):
            u.apply_tool_force([25.0, 0.0, 0.0], tip); env.step(np.zeros(7, np.float32)); m = u.measure(); worst = (max(worst[0], m["mount_drift_mm"]), max(worst[1], m["mount_drift_deg"]))
        for k in range(10):
            env.step(np.zeros(7, np.float32))
        m = u.measure(); print(f"{gid} stiff {stiff:.0e} damp {damp:.0e} iters {it}: worst drift {worst[0]:.2f} mm {worst[1]:.2f} deg, after unload {m['mount_drift_mm']:.2f} mm {m['mount_drift_deg']:.2f} deg, {40 / (time.time() - t0):.0f} ticks/s", flush=True)
        env.close()
