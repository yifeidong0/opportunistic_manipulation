"""Tool mode (B): index YCB, agent shortlist vs heuristic shortlist (equal budget), physics grasp preflight for every
proposal, freeze preflight_<tool>.json (settled robot qpos, tool pose, T_tcp_tool, effector offsets) for the
validated ones. Reset-time kinematic placement of the tool is used ONLY here, never in episodes.

  python select_tool.py [--budget 5]
Outputs: results/contact_redistribution/tools/{index.json, shortlists.json, preflight_<id>.json, preflight_<id>.mp4}
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import sapien
import torch
from transforms3d.quaternions import mat2quat

from bdex.contact_redistribution import tools as TL
from bdex.contact_redistribution.executor import WaypointFollower
from bdex.contact_redistribution.geometry import top_down_quat
from bdex.contact_redistribution.video import frame, label, write_mp4
from bdex.envs.cube_contact_transfer import CFG_DIR, make_env
from mani_skill.utils.structs.pose import Pose

OUT = Path("results/contact_redistribution/tools")
CANDIDATE_IDS = ["033_spatula", "032_knife", "030_fork", "031_spoon", "040_large_marker", "043_phillips_screwdriver", "044_flat_screwdriver",
                 "042_adjustable_wrench", "048_hammer", "037_scissors", "011_banana", "050_medium_clamp", "051_large_clamp", "035_power_drill",
                 "029_plate", "024_bowl", "025_mug", "036_wood_block", "004_sugar_box", "019_pitcher_base", "021_bleach_cleanser", "061_foam_brick"]


def preflight(tid: str, geom: dict, record=True) -> dict:
    env = make_env(1, "physx_cpu", render=record, effector=f"tool:{tid}")
    u = env.unwrapped
    u.preflight = None
    fg = json.loads((CFG_DIR / "finger_geometry.json").read_text())
    jaw_pre = json.loads((CFG_DIR / "preflight_jaw.json").read_text())
    env.reset(seed=0)
    u.agent.reset(torch.as_tensor(np.array(jaw_pre["qpos"]) * np.r_[np.ones(7), np.zeros(6)], dtype=torch.float32)[None])  # jaw open
    for _ in range(5):
        env.step(torch.tensor([[0, 0, 0, 0, 0, 0, -1.0]]))
    tcp = u.agent.tcp.pose
    T_w_tcp = np.eye(4); T_w_tcp[:3, :3] = __import__("bdex.geometry", fromlist=["quat_to_mat"]).quat_to_mat(tcp.q[0].numpy()); T_w_tcp[:3, 3] = tcp.p[0].numpy()
    # grasp frame G in the mesh frame: origin at the grasp centre, axes R_tool (x tool, y closing, z)
    R_mg = np.array(geom["R_tool"]); g_c = np.array(geom["grasp_center"])
    T_m_g = np.eye(4); T_m_g[:3, :3] = R_mg; T_m_g[:3, 3] = g_c
    # G in the TCP frame: tool x -> TCP x, closing y -> TCP y, tool z -> TCP -z?  z_tool = x cross y; TCP z points down,
    # TCP x,y horizontal: a right-handed frame with x,y matching has z matching too -> R_tcp_g = I, origin at the pad centre
    pad_c = np.array([0.0, 0.0, fg["pad_tip_z"] - 0.012])     # 12 mm above the pad tips, between the pads
    T_tcp_g = np.eye(4); T_tcp_g[:3, 3] = pad_c
    T_tcp_m = T_tcp_g @ np.linalg.inv(T_m_g)
    T_w_m = T_w_tcp @ T_tcp_m
    p, q = T_w_m[:3, 3], mat2quat(T_w_m[:3, :3])
    u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(p, dtype=torch.float32)[None], torch.as_tensor(q, dtype=torch.float32)[None]))
    frames = []
    # close while holding the tool kinematically (0.8 s), then release and settle (1 s)
    for t in range(16):
        u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(p, dtype=torch.float32)[None], torch.as_tensor(q, dtype=torch.float32)[None]))
        u.tool.set_linear_velocity(torch.zeros(1, 3)); u.tool.set_angular_velocity(torch.zeros(1, 3))
        env.step(torch.tensor([[0, 0, 0, 0, 0, 0, 1.0]]))
        if record and t % 2 == 0:
            frames.append(label(frame(env), [f"preflight {tid}: closing (kinematic hold, preflight only)"]))
    for t in range(20):
        obs, r, term, trunc, info = env.step(torch.tensor([[0, 0, 0, 0, 0, 0, 1.0]]))
        if record and t % 2 == 0:
            frames.append(label(frame(env), [f"preflight {tid}: settle under gravity"]))
    T_rel0 = u.agent.tcp.pose.inv() * u.tool.pose
    T_place = Pose.create_from_pq(torch.as_tensor(T_tcp_m[:3, 3], dtype=torch.float32)[None], torch.as_tensor(mat2quat(T_tcp_m[:3, :3]), dtype=torch.float32)[None])
    settle_rot_deg = float(np.degrees(2 * np.arccos(min(1.0, abs(float((T_rel0.q * T_place.q).sum()))))))
    settle_t_m = float(torch.linalg.norm(T_rel0.p - T_place.p))
    ok_hold = float(info["f_robot"][0]) < 1e9
    lf = float(torch.linalg.norm(u._m["f_tl"])); rf = float(torch.linalg.norm(u._m["f_tr"]))
    # retention test: +-5 cm z, +-5 cm y, +-4 cm x at 0.2 m/s
    fol = WaypointFollower(env); fol.jaw[:] = 1.0
    p0 = u.agent.tcp.pose.p[0].clone(); q0 = u.agent.tcp.pose.q[0].clone()
    m = torch.ones(1, dtype=torch.bool)
    for dxyz in ([0, 0, 0.05], [0, 0, -0.05], [0, 0.05, 0], [0, -0.05, 0], [0.04, 0, 0], [-0.04, 0, 0], [0, 0, 0]):
        fol.append(m, p0 + torch.tensor(dxyz), q0, speed=0.2, tol=0.006, timeout=30, hold=2)
    t = 0
    while not bool(fol.done[0]) and t < 240:
        a = fol.act(); obs, r, term, trunc, info = env.step(a); t += 1
        if record and t % 3 == 0:
            frames.append(label(frame(env), [f"preflight {tid}: retention test", f"slip {float(u._m.get('slip_t', torch.zeros(1))[0])*1000:.1f} mm"]))
    T_rel1 = u.agent.tcp.pose.inv() * u.tool.pose
    slip_t = float(torch.linalg.norm(T_rel1.p - T_rel0.p))
    slip_r = float(np.degrees(2 * np.arccos(min(1.0, abs(float((T_rel1.q * T_rel0.q).sum()))))))
    held = (lf > 0.5 and rf > 0.5) and slip_t < 0.01 and slip_r < 5.0 and float(u.tool.pose.p[0, 2]) > 0.02
    # effector offsets from the settled grasp: functional centre and extents in the TCP frame
    V = TL.tool_vertices(tid)
    from bdex.geometry import quat_to_mat
    T_tcp_tool = np.eye(4); T_tcp_tool[:3, :3] = quat_to_mat(T_rel1.q[0].numpy()); T_tcp_tool[:3, 3] = T_rel1.p[0].numpy()
    Vt = (T_tcp_tool @ np.c_[V, np.ones(len(V))].T).T[:, :3]
    f_c = (T_tcp_tool @ np.r_[np.array(geom["functional_center"]), 1.0])[:3]
    far = Vt[np.linalg.norm(Vt - f_c, axis=1) < 0.035]
    eff = dict(x_off=float(f_c[0]), lead=float(far[:, 1].max()), z_off=float(-f_c[2]), tip_z=float(Vt[:, 2].max()),
               note="TCP frame: x_off along TCP x to the functional centre, lead = leading extent along TCP y, tip_z = lowest tool point (TCP +z is down)")
    res = dict(tool=tid, held=bool(held), f_left=lf, f_right=rf, slip_t_m=slip_t, slip_r_deg=slip_r, tool_z=float(u.tool.pose.p[0, 2]),
               settle_rot_deg=settle_rot_deg, settle_t_m=settle_t_m,
               qpos=u.agent.robot.get_qpos()[0].tolist(), tool_pose=u.tool.pose.raw_pose[0].tolist(),
               grasp=dict(T_tcp_tool=T_rel1.raw_pose[0].tolist(), grasp_center=geom["grasp_center"], R_tool=geom["R_tool"]), effector_offset=eff,
               mass=float(u.tool._bodies[0].mass) if hasattr(u.tool._bodies[0], "mass") else None)
    if record:
        write_mp4(OUT / f"preflight_{tid}.mp4", frames, fps=10)
    env.close()
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=int, default=5)
    ap.add_argument("--ids", nargs="*", default=CANDIDATE_IDS)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    index = TL.index_ycb(a.ids)
    (OUT / "index.json").write_text(json.dumps(index, indent=1))
    agent_top, agent_all = TL.agent_shortlist(index, a.budget)
    heur_top = TL.heuristic_shortlist(index, a.budget)
    (OUT / "shortlists.json").write_text(json.dumps(dict(agent=agent_top, agent_all=agent_all, heuristic=heur_top), indent=1))
    print("agent:", [(r["id"], r["score"]) for r in agent_top]); print("heuristic:", [(r["id"], round(r["score"], 1)) for r in heur_top])
    results = {}
    for r in {x["id"]: x for x in agent_top + heur_top}.values():
        try:
            res = preflight(r["id"], r["geometry"])
        except Exception as e:  # noqa
            res = dict(tool=r["id"], held=False, error=repr(e))
        results[r["id"]] = res
        print(r["id"], "held" if res.get("held") else "NOT held", {k: res.get(k) for k in ("f_left", "f_right", "slip_t_m", "slip_r_deg", "error")}, flush=True)
        if res.get("held"):
            (CFG_DIR / f"preflight_{r['id']}.json").write_text(json.dumps(dict(qpos=res["qpos"], tool_pose=res["tool_pose"], grasp=res["grasp"],
                                                                               effector_offset=res["effector_offset"], tool=r["id"]), indent=1))
    summ = dict(agent=[dict(id=r["id"], score=r["score"], rationale=r["rationale"], held=results[r["id"]].get("held")) for r in agent_top],
                heuristic=[dict(id=r["id"], score=r["score"], held=results[r["id"]].get("held")) for r in heur_top], preflight=results)
    (OUT / "summary.json").write_text(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
