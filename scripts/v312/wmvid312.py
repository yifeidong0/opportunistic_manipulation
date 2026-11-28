"""Phase 3.12 qualitative (PLAN_312 §9.1): the measured simulator future beside the historical ensemble and DiT samples, on held-out
Phase 3.11 play segments (scripts/v311/wmvid311.pick: lineage split val / ctx_holdout of collector G2; per family group eflip5, yawarc, tpivot,
hpivot, push; support-cell changes first, then sha256 order — fixed before rendering and independent of every model). Kinematic replay of
logged and predicted states, nothing staged. Six panels per segment from the same start state:
  SIMULATOR (recorded)          the recorded closed-loop execution;
  ENSEMBLE L1 (anchor's)        results/phase_3_8/models/l1_38b rolled open loop from tick 0 with the recorded actions (member mean);
  DiT sample 1..4               four of the N futures the DiT samples for the recorded core actions from the pre-contact tick (future mask, no
                                history), anchors interpolated to ticks; the robot is drawn at its RECORDED configuration in every panel
                                (the actions are the recorded ones), the object at the PREDICTED pose.
Sidebar: measured settled rotation from the start, L1 and every sample's predicted rotation and error, the share of the N samples that
predict a support-face change, distinct landing faces among the N samples. 1.0x (one tick = 0.1 s = 3 frames at 30 fps); the last frame of
each segment is held 0.8 s; 0.4 s white between segments. Manifest -> <out>.json.
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v312/wmvid312.py --n 2 --out results/phase_3_12/videos/wmdit.mp4"""
import argparse, json, subprocess, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311")
import wmvid311 as W
S = W.S
from opportunistic_play.common import R_to_wxyz, wxyz_to_R
from opportunistic_play.models import so3

PW, PH, SB, FPS, REP = 480, 360, 340, 30, 3


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=2); ap.add_argument("--out", required=True); ap.add_argument("--dit", default="results/phase_3_12/models/dit_s0"); ap.add_argument("--l1", default="results/phase_3_8/models/l1_38b"); ap.add_argument("--samples", type=int, default=8); a = ap.parse_args()
    from mani_skill.utils.structs.pose import Pose
    from opportunistic_play.models.wm28 import load_any
    from opportunistic_play.phase312.ditwm312 import DiTWM
    wm = load_any(a.l1); wm.freeze_rel = True; dw = DiTWM(a.dit, "cpu", n_samples=a.samples, steps=10, seed=0, edge_y=float(S.CFG["scene"]["edge_y_m"]), use_hist=False)
    sel = W.pick(0, "G2", a.n + 6); grp = lambda f: f if f in ("eflip5", "yawarc", "tpivot", "hpivot") else "push"; taken = {}; skipped = []; out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.mp4"); f1, f2, f3 = W.font(19), W.font(14), W.font(12); man = []; n_frames = 0
    CW, CH = 3 * PW + SB, 2 * PH
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{CW}x{CH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-preset", "medium", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
    for it in sel:
        if taken.get(grp(it["rec"]["family"]), 0) >= a.n:
            continue
        r = it["rec"]; I = it["I"]; Mf = I["manifest"]; Z = np.load(it["ctx"] / f"sc_{it['scene']:05d}.npz"); j = r["traj"]; k_ = lambda nm: Z[f"{j}/{nm}"]; T = len(k_("action")); ph = [str(x) for x in k_("phase")]; nav = [p == "NAV" for p in ph]
        if all(nav) or T - int(np.argmin(nav)) < 3:
            skipped.append(dict(ctx=it["ctx"].name, scene=it["scene"], traj=j, family=r["family"], why="no post-navigation core")); continue
        t_acq = int(np.argmin(nav)); G = S.catalog()["grasps"][Mf["grasp_id"]]; base_asset = Mf["object_spec"]["asset"]; phys = it["sc"].get("phys")
        sc = dict(tool=Mf["tool"], grasp=dict(id=Mf["grasp_id"], T_GT=G["T_GT"], width=G["width"]), asset=base_asset, phys=phys, origin_xy=list(np.asarray(k_("cube_p")[0])[:2]), q_start_xyzw=list(np.roll(np.asarray(k_("cube_q")[0]), -1)), boxes=it["sc"]["fixtures"][:1] or None, entry_k=0)
        p0 = np.asarray(k_("cube_p")[0], float); cam = [[p0[0] + 0.45, p0[1] - 0.45, 0.30], [p0[0], p0[1], 0.03]]
        env, u, info = S.make(sc, render=True, render_size=(PW, PH), cam=cam, settle_scene=False)
        try:
            obj = u.obj; m0 = dict(p=k_("cube_p")[0], q=k_("cube_q")[0], v=k_("cube_v")[0], w=k_("cube_w")[0], tcp_p=k_("tcp_p")[0], tcp_q=k_("tcp_q")[0], tcp_v=k_("tcp_v")[0], tcp_w=k_("tcp_w")[0], tool_p=k_("tool_p")[0], tool_q=k_("tool_q")[0], T_GT=k_("T_GT")[0].reshape(4, 4), qpos=k_("qpos")[0], jaw_cmd=1.0)
            bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in it["sc"]["fixtures"][:1]]; fx = bx[0] if bx else None
            R0 = wxyz_to_R(m0["q"]); Rt_true = wxyz_to_R(k_("cube_q")[T]); rot_true = float(np.degrees((Rt_true * R0.inv()).magnitude())); com_b = np.asarray(obj.hull.center_mass, float)
            # ensemble L1: open loop from tick 0 with the recorded actions (member mean per tick)
            wm.set_object(obj); wm.ensure_effector(Mf["tool"]); st = wm.state_from_measure(m0, fx); s = {kk: v[None].expand(wm.n_members, *v.shape).clone() for kk, v in st.items()}; l1 = []
            with torch.no_grad():
                for t in range(T):
                    s, y = wm.step_members(s, torch.as_tensor(np.repeat(k_("action")[t][None], wm.n_members, 0)), hard=True); l1.append((so3.mean_rotation(s["cR"], 0).numpy(), s["com"].mean(0).numpy()))
            # DiT: context = tick 0, TCP at the pre-contact tick, recorded core actions (future mask, N samples)
            dw.set_object(obj); dw.ensure_effector(Mf["tool"]); st0 = dw.state_from_measure(m0, fx); core = k_("action")[t_acq:T].astype(np.float32)[None]
            ro = dw.rollout_core(st0, core, k_("tcp_p")[t_acq][None].astype(np.float32), wxyz_to_R(k_("tcp_q")[t_acq]).as_matrix()[None].astype(np.float32))
            Rs = ro["cube_R_members"][:, 0]; Ps = ro["cube_p_members"][:, 0]; N = Rs.shape[0]; H = Rs.shape[1]
            rots = [float(np.degrees((R.from_matrix(Rs[i, -1]) * R0.inv()).magnitude())) for i in range(N)]; errs = [float(np.degrees((R.from_matrix(Rs[i, -1]) * Rt_true.inv()).magnitude())) for i in range(N)]
            Rl = R.from_matrix(l1[-1][0]); l1_rot = float(np.degrees((Rl * R0.inv()).magnitude())); l1_err = float(np.degrees((Rl * Rt_true.inv()).magnitude()))
            d0 = -R0.as_matrix()[2]; dirs = [-Rs[i, -1][2] for i in range(N)]; p_face = float(np.mean([(d @ d0) < np.cos(np.radians(30)) for d in dirs])); cl = []
            for d in dirs:
                if not any((d @ c) > np.cos(np.radians(30)) for c in cl):
                    cl.append(d)
            taken[grp(r["family"])] = taken.get(grp(r["family"]), 0) + 1

            def setp(qpos, p, q, tp, tq):
                u.agent.robot.set_qpos(torch.as_tensor(np.asarray(qpos, np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(p, np.float32))[None], torch.as_tensor(np.asarray(q, np.float32))[None]))
                u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(tp, np.float32))[None], torch.as_tensor(np.asarray(tq, np.float32))[None]))
                im_ = env.render(); im_ = im_[0].cpu().numpy() if torch.is_tensor(im_) else np.asarray(im_); return Image.fromarray(np.asarray(im_)[..., :3].astype(np.uint8))

            def obj_pq(Rc, com):
                return com - Rc.apply(com_b), R_to_wxyz(Rc)
            n = T + 1
            for t in range(n):
                ts = min(t, T); tiles = [setp(k_("qpos")[ts], k_("cube_p")[ts], k_("cube_q")[ts], k_("tool_p")[ts], k_("tool_q")[ts])]
                if t == 0:
                    tiles += [tiles[0]] * 5
                else:
                    Rc, com = l1[min(t - 1, T - 1)]; p_, q_ = obj_pq(R.from_matrix(Rc), com); tiles.append(setp(k_("qpos")[ts], p_, q_, k_("tool_p")[ts], k_("tool_q")[ts]))
                    for i in range(4):
                        if t <= t_acq:
                            tiles.append(tiles[0]); continue
                        h = min(t - t_acq - 1, H - 1); p_, q_ = obj_pq(R.from_matrix(Rs[i, h]), Ps[i, h]); tiles.append(setp(k_("qpos")[ts], p_, q_, k_("tool_p")[ts], k_("tool_q")[ts]))
                can = Image.new("RGB", (CW, CH), (18, 20, 24)); d = ImageDraw.Draw(can)
                labs = ["SIMULATOR (recorded)", "PREDICTED · ensemble L1 (anchor's world model)"] + [f"PREDICTED · DiT sample {i + 1} of {N}" for i in range(4)]
                for i, (tile, lab) in enumerate(zip(tiles, labs)):
                    x, y = (i % 3) * PW, (i // 3) * PH; can.paste(tile, (x, y)); d.rectangle([x + 4, y + 4, x + 7 * len(lab) + 14, y + 24], fill=(0, 0, 0)); d.text((x + 8, y + 6), lab, font=f3, fill=(255, 255, 255) if i else (255, 225, 130))
                x0 = 3 * PW + 10; y = 10
                rows = [("World model vs simulator", f1, (230, 230, 230)), ("ensemble L1 and interaction DiT", f2, (200, 200, 200)), ("held-out play segment (Phase 3.11)", f3, (170, 170, 170)), ("", f2, None),
                        (f"primitive: {r['family']} ({r.get('tag')})", f2, (255, 225, 130)), (f"object: {base_asset[:28]}", f3, (205, 205, 205)), (f"tool: {Mf['tool'][4:]}", f3, (205, 205, 205)), (f"support-face change: {'yes' if r.get('face_change') else 'no'}", f3, (205, 205, 205)), ("", f2, None),
                        ("settled rotation from start:", f2, (150, 200, 255)), (f"  simulator   {rot_true:5.0f}°", f2, (150, 200, 255)), (f"  ensemble L1 {l1_rot:5.0f}°  (err {l1_err:.0f}°)", f2, (150, 200, 255))]
                rows += [(f"  DiT s{i + 1}      {rots[i]:5.0f}°  (err {errs[i]:.0f}°)", f2, (150, 200, 255)) for i in range(4)]
                rows += [(f"  DiT {N} samples: median err {np.median(errs):.0f}°, best {min(errs):.0f}°", f3, (150, 200, 255)), (f"  P(support change) = {p_face:.2f}; landing faces {len(cl)}/{N}", f3, (150, 200, 255)), ("", f2, None),
                         (f"tick {min(t, T)} / {T} · 1.0× (sim time)", f3, (130, 130, 130)), ("robot: recorded joints in every panel", f3, (130, 130, 130)), ("object: predicted pose (open loop on the", f3, (130, 130, 130)), ("recorded actions; DiT from the pre-contact tick)", f3, (130, 130, 130))]
                for s_, ft, col in rows:
                    if s_:
                        d.text((x0, y), s_, font=ft, fill=col)
                    y += 25 if ft is f1 else (19 if ft is f2 else 16)
                b = np.asarray(can, np.uint8).tobytes()
                for _ in range(REP * (8 if t == n - 1 else 1)):
                    proc.stdin.write(b); n_frames += 1
            wb = np.full((CH, CW, 3), 255, np.uint8).tobytes()
            for _ in range(int(0.4 * FPS)):
                proc.stdin.write(wb); n_frames += 1
            man.append(dict(ctx=it["ctx"].name, scene=it["scene"], traj=j, family=r["family"], face_change=bool(r.get("face_change")), rot_true=rot_true, ticks=T, t_acq=t_acq, l1=dict(rot=l1_rot, err=l1_err), dit=dict(rot=rots, err=errs, p_face=p_face, faces=len(cl)))); print(man[-1], flush=True)
        finally:
            env.close()
    proc.stdin.close(); proc.wait(); tmp.replace(out); out.with_suffix(".json").write_text(json.dumps(dict(segments=man, skipped=skipped, rule="per family group the first n segments of wmvid311.pick order with a post-navigation core", dit=a.dit, l1=a.l1, samples=a.samples, frames=n_frames, seconds=n_frames / FPS), indent=1)); print("done", n_frames / FPS, "s", flush=True)


if __name__ == "__main__":
    main()
