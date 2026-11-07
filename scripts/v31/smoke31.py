"""Phase 3.1 integrity smoke: physical acquisition of a requested grasp, transport to three orientations and a short path, lateral load probe,
open-and-drop; traces (json) and optional frames. Grasp = tool pose in the TCP frame given by a family rule for a rod-like tool:
  transverse: tool long axis (body y) along TCP x, contact at an offset along the axis; approach from above (TCP z down)
  axial:      tool long axis along TCP z (deep / mid depth), approach along the axis (TCP z horizontal)
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v31/smoke31.py --tool ycb:040_large_marker --family transverse --offset 0.03 --render"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
from opportunistic_play.envs.physical_tool import make_phys_env, T_of, NEST_HALF


def grasp_T_GT(family, offset, roll=0.0, depth=0.03, V=None):
    """Tool pose in the TCP frame from the mesh-slab geometry (grasps31.geometry.grasp_pose); V = tool collision-mesh vertices (body frame)."""
    from opportunistic_play.grasps31.geometry import grasp_pose
    T, info = grasp_pose(V, family, offset, roll=roll, depth=depth)
    if T is None:
        raise RuntimeError(info)
    print("grasp", {k: (np.round(v, 3).tolist() if isinstance(v, (list, float)) else v) for k, v in info.items()}, flush=True); return T


def rel(T_a, T_b):
    d = np.linalg.inv(np.asarray(T_a)) @ np.asarray(T_b); return 1000 * float(np.linalg.norm(d[:3, 3])), float(np.degrees(np.linalg.norm(R.from_matrix(d[:3, :3]).as_rotvec())))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tool", default="ycb:040_large_marker"); ap.add_argument("--family", default="transverse"); ap.add_argument("--offset", type=float, default=0.03); ap.add_argument("--roll", type=float, default=0.0); ap.add_argument("--depth", type=float, default=0.03)
    ap.add_argument("--collision", default="hull"); ap.add_argument("--render", action="store_true"); ap.add_argument("--out", default="results/phase_3_1/smoke"); ap.add_argument("--attachment", default="physical"); ap.add_argument("--load", type=float, default=2.0); ap.add_argument("--interact", action="store_true"); ap.add_argument("--video", action="store_true"); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); tag = f"{a.tool.split(':')[1]}_{a.family}_{a.offset:.3f}_{a.roll:.2f}_{a.attachment}"
    env = make_phys_env(a.tool, attachment=a.attachment, tool_collision=a.collision, render=a.render, cam=([0.25, 0.55, 0.30], [-0.14, 0.30, 0.05])); u = env.unwrapped; env.reset(seed=0)
    frames = []; log = []; vid = []
    def snap(tag_):
        if a.render:
            im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); frames.append((tag_, np.asarray(im)[..., :3].astype(np.uint8)))
    if a.video and a.render:                                                       # every control tick rendered (integrity video), streamed to a writer
        import imageio
        wr = imageio.get_writer(str(out / f"{tag}.mp4"), fps=10, codec="libx264", pixelformat="yuv420p", quality=7, macro_block_size=2); _step = u.step
        def step_rec(action):
            r = _step(action); im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); wr.append_data(np.asarray(im)[..., :3].astype(np.uint8)); return r
        u.step = step_rec
    m0 = u.measure(); print("collision pieces", u.n_collision_pieces, "tool mass", u.tool_mass, "rest tool p", np.round(m0["tool_p"], 3), "contacts", sorted({c["role"] for c in m0["tool_contacts"]}), flush=True)
    V = u.tool_info["V_mesh"]; T_GT = grasp_T_GT(a.family, a.offset, a.roll, a.depth, V=V); t0 = time.time(); rec = u.acquire(T_GT, log=log); snap("after_lift"); print("acquire", {k: (np.round(v, 2).tolist() if isinstance(v, (float, np.floating)) else v) for k, v in rec.items() if k not in ("T_GT_requested", "T_GT_after_close", "T_GT_after_lift", "T_WG_at_close")}, "%.1fs" % (time.time() - t0), flush=True)
    rep = dict(tag=tag, acquire=rec, transport=[], load=None, release=None, physics=dict(sim_freq=u._sim_freq, control_freq=u._control_freq, tool_mu=u.tool_mu, pad_mu=2.0, pad_patch_radius=0.015, gripper_force_limit_Nm=4.0, friction_combine="PhysX default (average)", mass_source="effector library density-derived estimate"))
    if rec["ok"]:
        if a.attachment == "frozen":
            u.freeze_tool(); print("frozen T_GT set", flush=True)
        ref = np.asarray(rec["T_GT_after_lift"]); m = u.measure(); T0 = m["T_WG"]
        # transport: three orientations (roll/pitch of the wrist) and a lateral + vertical path, 10 ticks each
        for name, dR, dp in (("tilt_x+30", R.from_rotvec([0.5, 0, 0]), [0, 0, 0]), ("tilt_y-30", R.from_rotvec([0, -0.5, 0]), [0, 0, 0]), ("yaw+60", R.from_rotvec([0, 0, 1.0]), [0, 0, 0]), ("lateral", R.identity(), [0.0, -0.15, 0.0]), ("down", R.identity(), [0.0, -0.15, -0.06])):
            T = np.eye(4); T[:3, :3] = (dR * R.from_matrix(T0[:3, :3])).as_matrix(); T[:3, 3] = T0[:3, 3] + np.asarray(dp)
            ok, n = u.servo(T, max_ticks=20, tol_mm=5.0, tol_deg=5.0, log=log)
            for _ in range(5):
                u.step(torch.zeros(1, 7)); log.append(u.measure())
            m = u.measure(); mm, dg = rel(ref, m["T_GT"]); rep["transport"].append(dict(stage=name, reached=bool(ok), ticks=n + 5, retained=m["retained"], fingers=m["finger_links_on_tool"], slip_mm=round(mm, 2), slip_deg=round(dg, 2), tool_z=round(float(m["tool_p"][2]), 3), acc={k: {kk: round(vv, 2) for kk, vv in v.items()} for k, v in m["acc"].items() if "finger" in k or "tool" in k}))
            snap(name); print("transport", rep["transport"][-1], flush=True)
        # lateral load at the tool tip (working patch proxy: the far end of the tool) for 1 s, then release of the load
        m = u.measure(); ext = u.tool_info["extents"]; tip_body = np.array([0, 0.5 * ext[1] - 0.005, 0]); tip_w = (m["T_WT"] @ np.r_[tip_body, 1.0])[:3]; F = np.array([a.load, 0, 0]); before = m["T_GT"]
        for k in range(10):
            u.apply_tool_force(F, tip_w); u.step(torch.zeros(1, 7)); m = u.measure(); log.append(m); tip_w = (m["T_WT"] @ np.r_[tip_body, 1.0])[:3]
        mm, dg = rel(before, m["T_GT"])
        for _ in range(5):
            u.step(torch.zeros(1, 7)); log.append(u.measure())
        m = u.measure(); mm2, dg2 = rel(ref, m["T_GT"]); rep["load"] = dict(F_N=a.load, at="tool far end", slip_during_mm=round(mm, 2), slip_during_deg=round(dg, 2), slip_total_mm=round(mm2, 2), slip_total_deg=round(dg2, 2), retained=m["retained"]); snap("after_load"); print("load", rep["load"], flush=True)
        if a.interact:                                                             # push the target with the tool's working end: approach from the side, then sweep through the object
            m = u.measure(); pc = np.asarray(m["p"]); ext = u.tool_info["extents"]; tip_body = np.array([0, -0.5 * ext[1] + 0.01, 0]) if abs(u.tool_info["extents"][1]) > abs(u.tool_info["extents"][0]) else np.array([-0.5 * ext[0] + 0.01, 0, 0])
            Rg = m["T_WG"][:3, :3]; tip_g = (np.linalg.inv(m["T_WG"]) @ (m["T_WT"] @ np.r_[tip_body, 1.0]))[:3]; before = m["T_GT"]; p_obj0 = pc.copy()
            start = pc + np.array([0.0, 0.10, 0.0]); goal = pc + np.array([0.0, -0.05, 0.0])
            for stage, target in (("pre", start), ("push", goal)):
                T = np.eye(4); T[:3, :3] = Rg; T[:3, 3] = target + 0.0 - Rg @ tip_g + np.array([0, 0, 0.0])
                T[:3, 3][2] = 0.02 + (Rg @ tip_g)[2] * 0 + (target[2] - (Rg @ tip_g)[2]) * 0 + (0.02 - (Rg @ tip_g)[2])
                ok, n = u.servo(T, max_ticks=25 if stage == "pre" else 30, tol_mm=4.0, tol_deg=4.0, log=log); snap(stage)
            m = u.measure(); mm, dg = rel(before, m["T_GT"]); d_obj = float(np.linalg.norm(np.asarray(m["p"])[:2] - p_obj0[:2])); tool_obj = [c for c in m["tool_contacts"] if c["role"] == "cube"]
            rep["interact"] = dict(object_moved_cm=round(100 * d_obj, 2), tool_object_contact_now=len(tool_obj) > 0, acc={k: {kk: round(vv, 2) for kk, vv in v.items()} for k, v in m["acc"].items()}, retained=m["retained"], slip_mm=round(mm, 2), slip_deg=round(dg, 2)); print("interact", rep["interact"], flush=True)
        # open and drop
        if a.attachment == "physical":
            z0 = float(m["tool_p"][2]); m = u.release(ticks=20, log=log); rep["release"] = dict(tool_z_before=round(z0, 3), tool_z_after=round(float(m["tool_p"][2]), 3), fell=bool(m["tool_p"][2] < z0 - 0.03), finger_contact_after=m["finger_links_on_tool"], contacts_after=sorted({c["role"] for c in m["tool_contacts"]})); snap("after_release"); print("release", rep["release"], flush=True)
    rep["n_log"] = len(log); (out / f"{tag}.json").write_text(json.dumps(rep, indent=1, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x)))
    np.savez_compressed(out / f"{tag}_trace.npz", tool_p=np.array([l["tool_p"] for l in log]), tool_q=np.array([l["tool_q"] for l in log]), tcp_p=np.array([l["tcp_p"] for l in log]), tcp_q=np.array([l["tcp_q"] for l in log]), gap=np.array([l["gap"] for l in log]), qpos=np.array([l["qpos"] for l in log]), retained=np.array([l["retained"] for l in log]), jaw_cmd=np.array([l["jaw_cmd"] for l in log]))
    if a.video and a.render:
        wr.close(); print("video", out / f"{tag}.mp4", flush=True)
    if a.render and frames:
        import imageio
        for tg, im in frames:
            imageio.imwrite(out / f"{tag}_{tg}.jpg", im)
    print("wrote", out / f"{tag}.json", flush=True)


if __name__ == "__main__":
    main()
