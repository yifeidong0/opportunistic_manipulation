"""Gate 1 — task validity on CubeContactTransfer-v0 (CPU backend, one env):
  1. preflight start configuration (IK for the top-down start TCP, closed jaw) -> configs/.../preflight_jaw.json
  2. finger geometry in the TCP frame (pad bottom, outer faces) -> configs/.../finger_geometry.json
  3. usable jaw opening (measured between pad collision faces)
  4. grasp attempt on the cuboid: must fail (cuboid wider than the opening)
  5. rotation-sign calibration of the EE-delta controller
  6. ORACLE push (clearly labelled, not the planner): one straight push on a face must rotate the cuboid measurably
     with no teleport, bounded forces; telemetry + video.
Writes results/contact_redistribution/gate1/{gate1.json, oracle_push.mp4}.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import torch

from bdex.contact_redistribution import executor as X
from bdex.contact_redistribution.geometry import face_point_obj, ik_qpos, quat_to_mat, top_down_quat
from bdex.contact_redistribution.video import frame, label, write_mp4
from bdex.envs.cube_contact_transfer import CFG_DIR, make_env, quat_to_euler_zyx

OUT = Path("results/contact_redistribution/gate1")
OUT.mkdir(parents=True, exist_ok=True)
report = {}


def run_follower(env, fol, max_steps, frames=None, every=2, tag=""):
    infos = []
    for t in range(max_steps):
        a = fol.act()
        obs, r, term, trunc, info = env.step(a)
        infos.append({k: float(v[0]) for k, v in info.items() if torch.is_tensor(v) and v.numel() == 1})
        if frames is not None and t % every == 0:
            yaw = float(info["cube_yaw"][0])
            frames.append(label(frame(env), [tag, f"t={t/20:.2f}s yaw={np.degrees(yaw):+.1f} deg  f_robot={float(info['f_robot'][0]):.1f}N  f_wall={float(info['f_wall'][0]):.1f}N"]))
        if bool(fol.done[0]):
            break
    return infos


def main():
    env = make_env(1, "physx_cpu", render=True)
    u = env.unwrapped
    c = u.cfg
    env.reset(seed=0)
    # 1. preflight start configuration
    p0 = np.array(c["robot"]["start_tcp_pos"])
    q0 = top_down_quat(c["robot"]["start_tcp_down_yaw"])
    seed = u.agent.qpos_from(np.array([0.0, -0.4, 0.0, 0.6, 0.0, 1.0, 0.0]), 0.85).numpy()
    sol = ik_qpos(env, p0, q0, seed)
    assert sol is not None, "IK for the start TCP failed"
    sol[7:] = 0.85
    pre = dict(qpos=sol.tolist(), tcp=np.concatenate([p0, q0]).tolist(), note="closed jaw, top-down TCP; computed by validate_cube_env.py")
    (CFG_DIR / "preflight_jaw.json").write_text(json.dumps(pre, indent=1))
    u.preflight = pre
    env.reset(seed=0)
    for _ in range(10):
        env.step(torch.zeros(1, 7) + torch.tensor([0, 0, 0, 0, 0, 0, 1.0]))
    tcp = u.agent.tcp.pose
    report["start_tcp_measured"] = tcp.p[0].tolist() + tcp.q[0].tolist()
    report["start_tcp_err_m"] = float(np.linalg.norm(tcp.p[0].numpy() - p0))

    # 2. finger geometry in the TCP frame (closed)
    T_w_tcp = np.eye(4); T_w_tcp[:3, :3] = quat_to_mat(tcp.q[0].numpy()); T_w_tcp[:3, 3] = tcp.p[0].numpy()
    inv = np.linalg.inv(T_w_tcp)
    pts = []
    for name in ("left_finger", "right_finger"):
        link = u.agent.robot.links_map[name]._objs[0]
        Tl = link.pose.to_transformation_matrix()
        for sh in link.get_collision_shapes():
            lp = sh.get_local_pose().to_transformation_matrix()
            v = np.asarray(sh.get_vertices()) * np.asarray(sh.get_scale())
            vw = (Tl @ lp @ np.c_[v, np.ones(len(v))].T).T[:, :3]
            pts.append((inv @ np.c_[vw, np.ones(len(vw))].T).T[:, :3])
    pts = np.concatenate(pts)
    lo, hi = pts.min(0), pts.max(0)
    fg = dict(aabb_tcp_min=lo.tolist(), aabb_tcp_max=hi.tolist(), pad_tip_z=float(hi[2]), outer_half_y=float(max(-lo[1], hi[1])),
              outer_half_x=float(max(-lo[0], hi[0])), note="closed fingers, collision vertices in the TCP frame (z = approach)")
    (CFG_DIR / "finger_geometry.json").write_text(json.dumps(fg, indent=1))
    report["finger_geometry"] = fg

    # 3. usable jaw opening
    for _ in range(40):
        env.step(torch.tensor([[0, 0, 0, 0, 0, 0, -1.0]]))
    pts = {}
    for name in ("left_finger", "right_finger"):
        link = u.agent.robot.links_map[name]._objs[0]
        Tl = link.pose.to_transformation_matrix()
        allv = []
        for sh in link.get_collision_shapes():
            lp = sh.get_local_pose().to_transformation_matrix()
            v = np.asarray(sh.get_vertices()) * np.asarray(sh.get_scale())
            allv.append((Tl @ lp @ np.c_[v, np.ones(len(v))].T).T[:, :3])
        allv = np.concatenate(allv)
        pts[name] = (inv @ np.c_[allv, np.ones(len(allv))].T).T[:, :3]
    # inner faces: left finger sits at -y (origin y = -0.027 at TCP), right at +y
    tipL = pts["left_finger"][pts["left_finger"][:, 2] > fg["pad_tip_z"] - 0.03]     # pad region: lowest 3 cm of the fingers
    tipR = pts["right_finger"][pts["right_finger"][:, 2] > fg["pad_tip_z"] - 0.03]
    inner_gap = float(max(tipR[:, 1].min() - tipL[:, 1].max(), tipL[:, 1].min() - tipR[:, 1].max()))
    report["pad_tip_gap_open_leftmax_rightmin"] = [float(tipL[:, 1].max()), float(tipR[:, 1].min())]
    report["jaw_opening_usable_m"] = inner_gap
    report["jaw_opening_origins_m"] = float(u.agent.finger_gap_m())
    report["cuboid_dims"] = u.dims.tolist()
    report["cuboid_graspable_by_jaw"] = bool(min(u.dims[0], u.dims[1]) < inner_gap)

    # 4. grasp attempt: open jaw above the cuboid, descend around the narrow dimension, close
    env.reset(seed=0)
    fol = X.WaypointFollower(env)
    fol.jaw[:] = -1.0
    pc = u.cube.pose.p[0].clone()
    yaw_c = float(quat_to_euler_zyx(u.cube.pose.q)[0][0])
    q_td = X.top_down_pose(pc, yaw_c)[1]       # jaw axis (TCP y) along cuboid W (the narrower edge)
    above = pc.clone(); above[2] = 0.20
    at = pc.clone(); at[2] = float(u.dims[2]) * 0.6 - fg["pad_tip_z"]
    m = torch.ones(1, dtype=torch.bool)
    fol.append(m, above, q_td, speed=0.2, timeout=80, hold=5)
    fol.append(m, at, q_td, speed=0.08, timeout=80, hold=10)
    frames = []
    run_follower(env, fol, 200, frames, tag="GATE1 grasp attempt (expected to fail)")
    fol.clear(); fol.jaw[:] = 1.0
    fol.append(m, at, q_td, speed=0.05, timeout=40, hold=30)
    infos = run_follower(env, fol, 60, frames, tag="GATE1 grasp attempt (expected to fail)")
    lf = float(torch.linalg.norm(u._m["f_lf"]))
    rf = float(torch.linalg.norm(u._m["f_rf"]))
    fz = float(u._m["f_lf"][0, 2] + u._m["f_rf"][0, 2])
    report["grasp_attempt"] = dict(f_left=lf, f_right=rf, both_fingers_touch=bool(lf > 0.5 and rf > 0.5),
                                   f_z_on_cube_from_fingers=fz, fingers_press_on_top_face=bool(fz < -0.5),
                                   finger_gap_after_close=float(u.agent.finger_gap_m()), cube_tilt_deg=infos[-1]["tilt_deg"])
    up = at.clone(); up[2] = 0.25
    fol.clear(); fol.append(m, up, q_td, speed=0.2, timeout=60, hold=2)
    run_follower(env, fol, 80, frames, tag="GATE1 grasp attempt (expected to fail)")
    report["grasp_attempt"]["cube_lifted"] = bool(float(u.cube.pose.p[0, 2]) > float(u.dims[2]) / 2 + 0.02)

    # 5. rotation-sign calibration
    env.reset(seed=0)
    for _ in range(5):
        env.step(torch.zeros(1, 7) + torch.tensor([0, 0, 0, 0, 0, 0, 1.0]))
    q_before = u.agent.tcp.pose.q[0].clone()
    for _ in range(5):
        env.step(torch.tensor([[0, 0, 0, 0, 0, 1.0, 1.0]]))
    q_after = u.agent.tcp.pose.q[0].clone()
    from bdex.contact_redistribution.geometry import quat_conj_torch, quat_mul_torch, rotvec_from_quat_torch
    rv = rotvec_from_quat_torch(quat_mul_torch(q_after, quat_conj_torch(q_before)))
    report["rot_calibration"] = dict(action_rot=[0, 0, 1], measured_rotvec_world=rv.tolist(),
                                     rot_sign_in_executor=X.ROT_SIGN, consistent=bool(np.sign(rv[2].item()) == np.sign(X.ROT_SIGN)))
    # positive world z rotation measured for action +1 means the controller applies +rot_step * a (ROT_SIGN should be +1)
    report["rot_calibration"]["controller_sign"] = float(np.sign(rv[2].item()))

    # 6. ORACLE push (labelled): straight push on face 2 (-x face) at lateral offset s = -0.7, direction +x
    env.reset(seed=0)
    fol = X.WaypointFollower(env)
    fol.jaw[:] = 1.0
    pc = u.cube.pose.p[0].numpy(); qc = u.cube.pose.q[0].numpy()
    R = quat_to_mat(qc)
    cpt = pc + R @ face_point_obj(u.dims, 2, -0.7, 0.5)
    n_in = R @ np.array([1.0, 0, 0])          # inward normal of face 2 (push direction)
    yaw_push = np.arctan2(n_in[1], n_in[0])
    q_td = torch.tensor(top_down_quat(yaw_push + np.pi / 2), dtype=torch.float32)   # TCP y = push direction (finger back pushes)
    z_tcp = 0.5 * float(u.dims[2]) - fg["pad_tip_z"] + 0.003
    pre = cpt - n_in * (fg["outer_half_y"] + 0.03); pre[2] = z_tcp
    hi_ = pre.copy(); hi_[2] = 0.18
    end = cpt + n_in * 0.06; end[2] = z_tcp
    ret = end - n_in * 0.03; ret[2] = 0.18
    for p_, sp, to, hd in ((hi_, 0.25, 80, 3), (pre, 0.15, 80, 5), (end, 0.05, 80, 10), (ret, 0.2, 60, 20)):
        fol.append(m, torch.tensor(p_, dtype=torch.float32), q_td, speed=sp, timeout=to, hold=hd)
    frames2 = []
    infos = run_follower(env, fol, 260, frames2, tag="ORACLE push (feasibility only, not the planner)")
    yaw_t = [i["cube_yaw"] for i in infos]
    report["oracle_push"] = dict(face=2, s=-0.7, h=0.5, dist=0.06, yaw_change_deg=float(np.degrees(yaw_t[-1] - yaw_t[0])),
                                 max_f_robot=max(i["max_f_robot"] for i in infos), max_f_wall=max(i["max_f_wall"] for i in infos),
                                 tilt_final_deg=infos[-1]["tilt_deg"], d_xy_final=infos[-1]["d_xy"], physics_violation=bool(infos[-1]["physics_violation"]),
                                 unsafe_impulse=bool(infos[-1]["unsafe_impulse"]), steps=len(infos),
                                 yaw_trace_deg=[round(float(np.degrees(y)), 2) for y in yaw_t[::5]],
                                 f_robot_trace=[round(i["f_robot"], 2) for i in infos[::5]])
    write_mp4(OUT / "grasp_attempt.mp4", frames, fps=10)
    write_mp4(OUT / "oracle_push.mp4", frames2, fps=10)
    report["gate1_pass"] = bool((not report["cuboid_graspable_by_jaw"]) and (not report["grasp_attempt"]["cube_lifted"])
                                and abs(report["oracle_push"]["yaw_change_deg"]) > 5.0 and not report["oracle_push"]["physics_violation"])
    (OUT / "gate1.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
