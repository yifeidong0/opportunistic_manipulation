"""Phase 3.11 world-model-versus-simulator video (artifact 3; kinematic replay of logged and predicted states, nothing staged):
for held-out play segments (seg311 lineage split 'val' / 'ctx_holdout' of collection seed S, arm A; selection rule below) three panels at the
same start state and the same executed primitive parameters:
  SIMULATOR  the recorded closed-loop execution (object, tool, arm joints per tick);
  L1         the tick model driving the family's own executor on its own predictions (imagine with exec311 executors; member-mean object
             pose; arm drawn by IK at the PREDICTED gripper pose, tool = gripper pose x T_GT; IK failures keep the last solution and are counted);
  L2         the macro model's predicted settled object pose and gripper pose, shown from the start as a static keyframe;
sidebar: family / executor, measured vs predicted settled rotation from the start (deg), L1 and L2 errors (deg), measured vs predicted
duration, member spread. Predicted poses are labelled PREDICTED and never presented as physical rollouts. 1.0x for the simulator panel;
the L1 panel plays at the same tick rate up to its own length; 0.4 s white between segments.
Selection (fixed before rendering, independent of prediction quality): from the held-out segments with a saved trajectory, up to n per
family group in the order eflip5, yawarc, tpivot, hpivot, slide/poke, ranked by sha256(ctx|scene|traj) -- support-cell changes first.
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v311/wmvid311.py --seed 0 --arm G2 --n 2 --out <mp4>"""
import argparse, hashlib, json, os, subprocess, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311")
from opportunistic_play.phase311 import scene311 as S
S.install()
from opportunistic_play.common import R_to_wxyz, wxyz_to_R

PW, PH, SB, FPS, REP = 560, 420, 330, 30, 3


def h16(s):
    return int(hashlib.sha256(s.encode()).hexdigest()[:8], 16)


def font(sz):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
    except Exception:
        return ImageFont.load_default()


def pick(seed, arm, n):
    base = Path(f"results/phase_3_11/play/s{seed}") / arm; out = {}
    for ctx in sorted(base.iterdir()):
        I = json.loads((ctx / "index.json").read_text()) if (ctx / "index.json").exists() else None
        if not I:
            continue
        hold = h16(ctx.name) % 8 == 0
        for si, sc in enumerate(I["scenes"]):
            rf = ctx / f"rec_{si:05d}.json"
            if not rf.exists():
                continue
            for r in json.loads(rf.read_text()):
                if r.get("traj") is None or r["endpoint"] == "entry_fail" or r["family"] == "rand":
                    continue
                if not (hold or h16(f"{ctx.name}|{si}:{r.get('root')}") % 5 == 0):
                    continue
                g = {"eflip5": "eflip5", "yawarc": "yawarc", "tpivot": "tpivot", "hpivot": "hpivot"}.get(r["family"], "push")
                out.setdefault(g, []).append((not r.get("face_change", False), h16(f"{ctx.name}|{si}|{r['traj']}"), dict(ctx=ctx, I=I, scene=si, sc=sc, rec=r)))
    sel = []
    for g in ("eflip5", "yawarc", "tpivot", "hpivot", "push"):
        sel += [x[2] for x in sorted(out.get(g, []), key=lambda x: (x[0], x[1]))[:n]]
    return sel


@torch.no_grad()
def imagine_trace(wm, m0, step_geom, u, geom, obj, bx, u_env, H):
    from opportunistic_play.models.wm28 import OUT
    from opportunistic_play.phase311.exec311 import make_prim
    from opportunistic_play.phase38.imagine38 import measure_from_state
    wm.net.eval(); d = wm.dev; M = wm.n_members; st = wm.state_from_measure(m0, step_geom); s = {k: v[None].expand(M, *v.shape).clone() for k, v in st.items()}
    com_b = np.asarray(wm.O["com"][int(st["oid"])], float); T_GT = np.asarray(m0["T_GT"], float); prims = []
    for k in range(M):
        pr = make_prim(u, geom, obj, bx, u_env); ok, why = pr.prepare(m0); prims.append(pr if ok else None)
    if all(p is None for p in prims):
        return None
    z = dict(active=np.zeros(3, bool), J=np.zeros(3), x_w=np.full((3, 3), np.nan), n_w=np.full((3, 3), np.nan), v_rel_t=np.zeros(3)); m_k = [m0] * M; agg_k = [z] * M; done = [p is None for p in prims]; tr = []
    for h in range(H):
        acts = np.zeros((M, 7), np.float32)
        for k, pr in enumerate(prims):
            if pr is None or done[k]:
                continue
            a, _ = pr.step(m_k[k], agg_k[k])
            if pr.done:
                done[k] = True; continue
            acts[k] = a
        if all(done):
            break
        s, y = wm.step_members(s, torch.as_tensor(acts, device=d), hard=True); pc = torch.sigmoid(y[:, OUT["contact"][0]:OUT["contact"][1]]).cpu().numpy(); pf = y[:, OUT["force"][0]].cpu().numpy()
        for k, pr in enumerate(prims):
            if pr is None or done[k]:
                continue
            if not hasattr(pr, "fp_tcp"):
                pr.fp_tcp = np.zeros(3); pr.a_w = np.array([0.0, 0.0, 1.0])
            m_k[k], agg_k[k] = measure_from_state(s, k, com_b, T_GT, pr, pc, pf, m0)
        tr.append(dict(cR=s["cR"].cpu().numpy().copy(), com=s["com"].cpu().numpy().copy(), tp=s["tp"].cpu().numpy().copy(), tR=s["tR"].cpu().numpy().copy()))
    return dict(trace=tr, com_b=com_b, T_GT=T_GT)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--arm", default="G2"); ap.add_argument("--n", type=int, default=2); ap.add_argument("--wm", default=None); ap.add_argument("--l2", default=None); ap.add_argument("--out", required=True); a = ap.parse_args()
    import coverage311 as C
    from mani_skill.utils.structs.pose import Pose
    from opportunistic_play.models.wm28 import load_any
    from opportunistic_play.models import so3
    from opportunistic_play.phase38.macro38 import FeatWM
    from opportunistic_play.phase311.macro311 import Macro311
    from opportunistic_play.phase311.exec311 import u_vec311
    from opportunistic_play.planning.mpc38 import Planner38
    wm = load_any(a.wm or f"results/phase_3_11/models/l1_{a.arm}_s{a.seed}"); wm.freeze_rel = True; feat = FeatWM("results/phase_3_6/models/w36_G", "cpu"); l2 = Macro311.load(Path(a.l2 or f"results/phase_3_11/models/l2_{a.arm}_s{a.seed}"), feat, "cpu")
    sel = pick(a.seed, a.arm, a.n); out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.mp4"); f1, f2, f3 = font(19), font(14), font(12); man = []; n_frames = 0
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{3 * PW + SB}x{PH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-preset", "medium", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
    for it in sel:
        r = it["rec"]; I = it["I"]; Mf = I["manifest"]; Z = np.load(it["ctx"] / f"sc_{it['scene']:05d}.npz"); j = r["traj"]; k_ = lambda nm: Z[f"{j}/{nm}"]; T = len(k_("action"))
        G = S.catalog()["grasps"][Mf["grasp_id"]]; base_asset = Mf["object_spec"]["asset"]; phys = it["sc"].get("phys")
        sc = dict(tool=Mf["tool"], grasp=dict(id=Mf["grasp_id"], T_GT=G["T_GT"], width=G["width"]), asset=base_asset, phys=phys, origin_xy=list(np.asarray(k_("cube_p")[0])[:2]), q_start_xyzw=list(np.roll(np.asarray(k_("cube_q")[0]), -1)), boxes=it["sc"]["fixtures"][:1] or None, entry_k=0)
        p0 = np.asarray(k_("cube_p")[0], float); cam = [[p0[0] + 0.45, p0[1] - 0.45, 0.30], [p0[0], p0[1], 0.03]]
        env, u, info = S.make(sc, render=True, render_size=(PW, PH), cam=cam, settle_scene=False)
        try:
            from opportunistic_play.envs.physical_tool import PhysicalToolGeometry
            obj = u.obj; m0 = dict(p=k_("cube_p")[0], q=k_("cube_q")[0], v=k_("cube_v")[0], w=k_("cube_w")[0], tcp_p=k_("tcp_p")[0], tcp_q=k_("tcp_q")[0], tcp_v=k_("tcp_v")[0], tcp_w=k_("tcp_w")[0], tool_p=k_("tool_p")[0], tool_q=k_("tool_q")[0], T_GT=k_("T_GT")[0].reshape(4, 4), qpos=k_("qpos")[0], jaw_cmd=1.0)
            u.agent.robot.set_qpos(torch.as_tensor(np.asarray(m0["qpos"], np.float32))[None]); g = PhysicalToolGeometry(Mf["tool"], u.tool_info, m0["T_GT"], working=(0.0, 0.3)); bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in it["sc"]["fixtures"][:1]]
            wm.set_object(obj); wm.ensure_effector(Mf["tool"]); fx = bx[0] if bx else None
            im = imagine_trace(wm, m0, fx, r["u"] | dict(family=r["family"]), g, obj, bx, u, H=min(T + 40, 800))
            # L2 prediction from the same start row
            pl = Planner38.__new__(Planner38); pl.bx = bx; x = Planner38._x_row(pl, dict(m0, tokens=k_("tokens")[0]), dict(family="slide", s=[0, 0, 0], a=[0, 0, 0], d=[0, 0, 0], psi=0.0, delta=0.0, ms=0.5)); X = np.concatenate([x[:135], u_vec311(r["u"] | dict(family=r["family"]))])[None].astype(np.float32)
            feat.ensure([obj.name], [Mf["tool"]], S.split()); oid, tid = feat.ids([obj.name], [Mf["tool"]]); P = l2.predict(X, oid, tid); R0 = wxyz_to_R(m0["q"])
            l2_R = [R0 * R.from_rotvec(P["mu"][kk, 0, 6:9]) for kk in range(P["mu"].shape[0])]; l2_p = [np.asarray(m0["p"]) + R0.apply(P["mu"][kk, 0, 9:12]) for kk in range(P["mu"].shape[0])]
            l2_tcp = [np.asarray(m0["tcp_p"]) + R0.apply(P["mu"][kk, 0, 12:15]) for kk in range(P["mu"].shape[0])]; l2_tR = [wxyz_to_R(m0["tcp_q"]) * R.from_rotvec(P["mu"][kk, 0, 15:18]) for kk in range(P["mu"].shape[0])]
            Rm2 = R.from_matrix(so3.mean_rotation(torch.as_tensor(np.stack([x_.as_matrix() for x_ in l2_R])), 0).numpy()); pm2 = np.mean(l2_p, 0); dur2 = float(np.expm1(P["mu"][:, 0, 24]).mean())
            Rt_true = wxyz_to_R(k_("cube_q")[T]); rot_true = float(np.degrees((Rt_true * R0.inv()).magnitude())); rot_l2 = float(np.degrees((Rm2 * R0.inv()).magnitude())); err_l2 = float(np.degrees((Rm2 * Rt_true.inv()).magnitude()))
            if im and im["trace"]:
                last = im["trace"][-1]; Rl1 = R.from_matrix(so3.mean_rotation(torch.as_tensor(last["cR"]), 0).numpy()); err_l1 = float(np.degrees((Rl1 * Rt_true.inv()).magnitude())); rot_l1 = float(np.degrees((Rl1 * R0.inv()).magnitude())); n_l1 = len(im["trace"])
            else:
                err_l1 = rot_l1 = None; n_l1 = 0
            def setp(qpos, p, q, tp, tq):
                u.agent.robot.set_qpos(torch.as_tensor(np.asarray(qpos, np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(p, np.float32))[None], torch.as_tensor(np.asarray(q, np.float32))[None]))
                u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(tp, np.float32))[None], torch.as_tensor(np.asarray(tq, np.float32))[None]))
                im_ = env.render(); im_ = im_[0].cpu().numpy() if torch.is_tensor(im_) else np.asarray(im_); return Image.fromarray(np.asarray(im_)[..., :3].astype(np.uint8))
            def pred_frame(Rc, com, tp, tR, q_prev):
                p = com - Rc.apply(im["com_b"] if im else np.asarray(obj.hull.center_mass, float)); T_WG = np.eye(4); T_WG[:3, :3] = tR.as_matrix(); T_WG[:3, 3] = tp; T_WT = T_WG @ np.asarray(m0["T_GT"], float); q, ok = u.ik_arm(T_WG, q_init=q_prev[:7])
                q_full = np.concatenate([q, np.asarray(m0["qpos"])[7:]]) if ok else q_prev; return setp(q_full, p, R_to_wxyz(Rc), T_WT[:3, 3], R_to_wxyz(R.from_matrix(T_WT[:3, :3]))), q_full, ok
            # L2 keyframe (static)
            T_WG2 = np.eye(4); T_WG2[:3, :3] = R.from_matrix(so3.mean_rotation(torch.as_tensor(np.stack([x_.as_matrix() for x_ in l2_tR])), 0).numpy()).as_matrix(); T_WG2[:3, 3] = np.mean(l2_tcp, 0)
            com2 = pm2 + Rm2.apply(np.asarray(obj.hull.center_mass, float)); im_l2, _, ok2 = pred_frame(Rm2, com2, T_WG2[:3, 3], R.from_matrix(T_WG2[:3, :3]), np.asarray(m0["qpos"], float))
            q_prev = np.asarray(m0["qpos"], float); ik_fail = 0; n = max(T + 1, n_l1 + 1)
            for t in range(n):
                ts = min(t, T); sim = setp(k_("qpos")[ts], k_("cube_p")[ts], k_("cube_q")[ts], k_("tool_p")[ts], k_("tool_q")[ts])
                if im and im["trace"]:
                    tr = im["trace"][min(max(t - 1, 0), n_l1 - 1)] if t > 0 else None
                    if tr is None:
                        l1 = setp(m0["qpos"], m0["p"], m0["q"], m0["tool_p"], m0["tool_q"])
                    else:
                        Rc = R.from_matrix(so3.mean_rotation(torch.as_tensor(tr["cR"]), 0).numpy()); tR = R.from_matrix(so3.mean_rotation(torch.as_tensor(tr["tR"]), 0).numpy()); l1, q_prev, ok = pred_frame(Rc, tr["com"].mean(0), tr["tp"].mean(0), tR, q_prev); ik_fail += int(not ok)
                else:
                    l1 = Image.new("RGB", (PW, PH), (40, 40, 40))
                can = Image.new("RGB", (3 * PW + SB, PH), (18, 20, 24)); can.paste(sim, (0, 0)); can.paste(l1, (PW, 0)); can.paste(im_l2, (2 * PW, 0)); d = ImageDraw.Draw(can)
                for xx, lab in ((8, "SIMULATOR (recorded)"), (PW + 8, "L1 PREDICTED (imagined rollout)"), (2 * PW + 8, "L2 PREDICTED (settled keyframe)")):
                    d.rectangle([xx - 4, 4, xx + 8 * len(lab) + 6, 24], fill=(0, 0, 0)); d.text((xx, 6), lab, font=f2, fill=(255, 255, 255))
                x0 = 3 * PW + 10; y = 10; rows = [("World model vs simulator", f1, (230, 230, 230)), ("held-out play segment", f3, (170, 170, 170)), ("", f2, None), (f"primitive: {r['family']} ({r.get('tag')})", f2, (255, 225, 130)), (f"object: {base_asset[:28]}", f3, (205, 205, 205)), (f"tool: {Mf['tool'][4:]}", f3, (205, 205, 205)), ("", f2, None),
                                                  (f"settled rotation from start:", f2, (150, 200, 255)), (f"  measured {rot_true:.0f}°", f2, (150, 200, 255)), (f"  L1 {rot_l1:.0f}° (error {err_l1:.0f}°)" if err_l1 is not None else "  L1: executor not imaginable", f2, (150, 200, 255)), (f"  L2 {rot_l2:.0f}° (error {err_l2:.0f}°)", f2, (150, 200, 255)),
                                                  ("", f2, None), (f"duration: measured {T / 10:.1f} s", f3, (205, 205, 205)), (f"  L1 {n_l1 / 10:.1f} s · L2 {dur2 / 10:.1f} s", f3, (205, 205, 205)), (f"endpoint: {r['endpoint']}", f3, (205, 205, 205)), (f"support-cell change: {'yes' if r.get('face_change') else 'no'}", f3, (205, 205, 205)), ("", f2, None),
                                                  (f"{it['ctx'].name[:30]}", f3, (130, 130, 130)), (f"tick {min(t, T)} / {T} · 1.0× (sim)", f3, (130, 130, 130)), ("arm in predicted panels: IK at the", f3, (130, 130, 130)), ("predicted gripper pose (tool rigid)", f3, (130, 130, 130))]
                for s_, ft, col in rows:
                    if s_:
                        d.text((x0, y), s_, font=ft, fill=col)
                    y += 25 if ft is f1 else (19 if ft is f2 else 16)
                b = np.asarray(can, np.uint8).tobytes()
                for _ in range(REP * (8 if t == n - 1 else 1)):
                    proc.stdin.write(b); n_frames += 1
            wb = np.full((PH, 3 * PW + SB, 3), 255, np.uint8).tobytes()
            for _ in range(int(0.4 * FPS)):
                proc.stdin.write(wb); n_frames += 1
            man.append(dict(ctx=it["ctx"].name, scene=it["scene"], traj=j, family=r["family"], rot_true=rot_true, err_l1=err_l1, err_l2=err_l2, ticks=T, l1_ticks=n_l1, ik_fail=ik_fail)); print(man[-1], flush=True)
        finally:
            env.close()
    proc.stdin.close(); proc.wait(); tmp.replace(out); out.with_suffix(".json").write_text(json.dumps(dict(segments=man, frames=n_frames, seconds=n_frames / FPS), indent=1)); print("done", n_frames / FPS)


if __name__ == "__main__":
    main()
