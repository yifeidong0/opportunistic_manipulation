"""Phase 3.11b qualitative: world model versus simulator across play-data sizes (kinematic replay of logged and predicted states, nothing staged).
For held-out Phase 3.11 play segments (scripts/v311/wmvid311.pick: seg311 lineage split val / ctx_holdout of collector G2, one per family group in
the order eflip5, yawarc, tpivot, hpivot, push; support-cell changes first, then sha256 order -- fixed before rendering and independent of every
model) six panels from the same start state with the same executed primitive parameters:
  SIMULATOR   the recorded closed-loop execution;
  ×0.01 … ×100  each ladder tick model driving the family's own executor on its own predictions (wmvid311.imagine_trace; member-mean object pose;
              arm by IK at the PREDICTED gripper pose; labelled PREDICTED, never a physical rollout).
Sidebar: measured settled rotation from the start and every model's predicted rotation and error (deg). 1.0x (one tick = 0.1 s = 3 frames at 30 fps);
the last frame of a shorter rollout is held; 0.4 s white between segments.
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v311b/wmvid311b.py --n 1 --out results/phase_3_11b/videos/wmscale.mp4"""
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

PW, PH, SB, FPS, REP = 480, 360, 330, 30, 3
MODELS = [("×0.01", "results/phase_3_11b/models/l1_x0p01"), ("×0.1", "results/phase_3_11b/models/l1_x0p1"), ("×1", "results/phase_3_11b/models/l1_x1"),
          ("×10", "results/phase_3_11b/models/l1_x10"), ("×100", "results/phase_3_8/models/l1_38b_all")]
TICKS = {"×0.01": "874", "×0.1": "", "×1": "", "×10": "", "×100": "7.18 M"}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=1); ap.add_argument("--out", required=True); a = ap.parse_args()
    from mani_skill.utils.structs.pose import Pose
    from opportunistic_play.models.wm28 import load_any
    from opportunistic_play.models import so3
    from opportunistic_play.envs.physical_tool import PhysicalToolGeometry
    wms = []
    for lab, p in MODELS:
        wm = load_any(p); wm.freeze_rel = True; sj = Path(p) / "subset.json"
        nt = json.loads(sj.read_text())["ticks_loaded"] if sj.exists() else json.loads((Path(p) / "data_manifest.json").read_text())["ticks"]; wms.append((lab, wm, nt))
    # per family group, the first a.n segments (in wmvid311.pick's fixed order) whose executor starts from the logged state; the start test
    # (primitive prepare) is model-independent, so the selection does not depend on any ladder model. Skipped segments go to the manifest.
    sel = W.pick(0, "G2", a.n + 6); grp = lambda f: f if f in ("eflip5", "yawarc", "tpivot", "hpivot") else "push"; taken = {}; skipped = []; out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.mp4"); f1, f2, f3 = W.font(19), W.font(14), W.font(12); man = []; n_frames = 0
    CW, CH = 3 * PW + SB, 2 * PH
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{CW}x{CH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-preset", "medium", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
    for it in sel:
        if taken.get(grp(it["rec"]["family"]), 0) >= a.n:
            continue
        r = it["rec"]; I = it["I"]; Mf = I["manifest"]; Z = np.load(it["ctx"] / f"sc_{it['scene']:05d}.npz"); j = r["traj"]; k_ = lambda nm: Z[f"{j}/{nm}"]; T = len(k_("action"))
        G = S.catalog()["grasps"][Mf["grasp_id"]]; base_asset = Mf["object_spec"]["asset"]; phys = it["sc"].get("phys")
        sc = dict(tool=Mf["tool"], grasp=dict(id=Mf["grasp_id"], T_GT=G["T_GT"], width=G["width"]), asset=base_asset, phys=phys, origin_xy=list(np.asarray(k_("cube_p")[0])[:2]), q_start_xyzw=list(np.roll(np.asarray(k_("cube_q")[0]), -1)), boxes=it["sc"]["fixtures"][:1] or None, entry_k=0)
        p0 = np.asarray(k_("cube_p")[0], float); cam = [[p0[0] + 0.45, p0[1] - 0.45, 0.30], [p0[0], p0[1], 0.03]]
        env, u, info = S.make(sc, render=True, render_size=(PW, PH), cam=cam, settle_scene=False)
        try:
            obj = u.obj; m0 = dict(p=k_("cube_p")[0], q=k_("cube_q")[0], v=k_("cube_v")[0], w=k_("cube_w")[0], tcp_p=k_("tcp_p")[0], tcp_q=k_("tcp_q")[0], tcp_v=k_("tcp_v")[0], tcp_w=k_("tcp_w")[0], tool_p=k_("tool_p")[0], tool_q=k_("tool_q")[0], T_GT=k_("T_GT")[0].reshape(4, 4), qpos=k_("qpos")[0], jaw_cmd=1.0)
            u.agent.robot.set_qpos(torch.as_tensor(np.asarray(m0["qpos"], np.float32))[None]); g = PhysicalToolGeometry(Mf["tool"], u.tool_info, m0["T_GT"], working=(0.0, 0.3)); bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in it["sc"]["fixtures"][:1]]
            R0 = wxyz_to_R(m0["q"]); Rt_true = wxyz_to_R(k_("cube_q")[T]); rot_true = float(np.degrees((Rt_true * R0.inv()).magnitude())); preds = []
            for lab, wm, nt in wms:
                wm.set_object(obj); wm.ensure_effector(Mf["tool"]); fx = bx[0] if bx else None
                try:
                    im = W.imagine_trace(wm, m0, fx, r["u"] | dict(family=r["family"]), g, obj, bx, u, H=min(T + 40, 800))
                except Exception as e:
                    print("imagine failed", lab, repr(e), flush=True); im = None
                if im and im["trace"]:
                    Rl = R.from_matrix(so3.mean_rotation(torch.as_tensor(im["trace"][-1]["cR"]), 0).numpy()); preds.append(dict(lab=lab, nt=nt, im=im, err=float(np.degrees((Rl * Rt_true.inv()).magnitude())), rot=float(np.degrees((Rl * R0.inv()).magnitude())), n=len(im["trace"])))
                else:
                    preds.append(dict(lab=lab, nt=nt, im=None, err=None, rot=None, n=0))
            if all(p_["n"] == 0 for p_ in preds):
                skipped.append(dict(ctx=it["ctx"].name, scene=it["scene"], traj=j, family=r["family"], why="executor does not start from the logged state")); print("skip", skipped[-1], flush=True); continue
            taken[grp(r["family"])] = taken.get(grp(r["family"]), 0) + 1

            def setp(qpos, p, q, tp, tq):
                u.agent.robot.set_qpos(torch.as_tensor(np.asarray(qpos, np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(p, np.float32))[None], torch.as_tensor(np.asarray(q, np.float32))[None]))
                u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(tp, np.float32))[None], torch.as_tensor(np.asarray(tq, np.float32))[None]))
                im_ = env.render(); im_ = im_[0].cpu().numpy() if torch.is_tensor(im_) else np.asarray(im_); return Image.fromarray(np.asarray(im_)[..., :3].astype(np.uint8))

            def pred_frame(com_b, Rc, com, tp, tR, q_prev):
                p = com - Rc.apply(com_b); T_WG = np.eye(4); T_WG[:3, :3] = tR.as_matrix(); T_WG[:3, 3] = tp; T_WT = T_WG @ np.asarray(m0["T_GT"], float); q, ok = u.ik_arm(T_WG, q_init=q_prev[:7])
                q_full = np.concatenate([q, np.asarray(m0["qpos"])[7:]]) if ok else q_prev; return setp(q_full, p, R_to_wxyz(Rc), T_WT[:3, 3], R_to_wxyz(R.from_matrix(T_WT[:3, :3]))), q_full, ok
            qp = [np.asarray(m0["qpos"], float) for _ in preds]; n = max([T + 1] + [p_["n"] + 1 for p_ in preds]); ik_fail = [0] * len(preds)
            for t in range(n):
                ts = min(t, T); tiles = [setp(k_("qpos")[ts], k_("cube_p")[ts], k_("cube_q")[ts], k_("tool_p")[ts], k_("tool_q")[ts])]
                for i, p_ in enumerate(preds):
                    if p_["im"] is None:
                        tiles.append(Image.new("RGB", (PW, PH), (40, 40, 40))); continue
                    if t == 0:
                        tiles.append(setp(m0["qpos"], m0["p"], m0["q"], m0["tool_p"], m0["tool_q"])); continue
                    tr = p_["im"]["trace"][min(t - 1, p_["n"] - 1)]
                    Rc = R.from_matrix(so3.mean_rotation(torch.as_tensor(tr["cR"]), 0).numpy()); tR = R.from_matrix(so3.mean_rotation(torch.as_tensor(tr["tR"]), 0).numpy())
                    fr, qp[i], ok = pred_frame(p_["im"]["com_b"], Rc, tr["com"].mean(0), tr["tp"].mean(0), tR, qp[i]); ik_fail[i] += int(not ok); tiles.append(fr)
                can = Image.new("RGB", (CW, CH), (18, 20, 24)); d = ImageDraw.Draw(can)
                labs = ["SIMULATOR (recorded)"] + [f"PREDICTED · WM trained on {p_['lab']} ({p_['nt'] / 1e3:,.1f}k ticks)" if p_["nt"] < 1e6 else f"PREDICTED · WM trained on {p_['lab']} ({p_['nt'] / 1e6:.2f} M ticks)" for p_ in preds]
                for i, (tile, lab) in enumerate(zip(tiles, labs)):
                    x, y = (i % 3) * PW, (i // 3) * PH; can.paste(tile, (x, y)); d.rectangle([x + 4, y + 4, x + 7 * len(lab) + 14, y + 24], fill=(0, 0, 0)); d.text((x + 8, y + 6), lab, font=f3, fill=(255, 255, 255) if i else (255, 225, 130))
                x0 = 3 * PW + 10; y = 10
                rows = [("World model vs simulator", f1, (230, 230, 230)), ("by amount of play data", f2, (200, 200, 200)), ("held-out play segment (Phase 3.11)", f3, (170, 170, 170)), ("", f2, None),
                        (f"primitive: {r['family']} ({r.get('tag')})", f2, (255, 225, 130)), (f"object: {base_asset[:28]}", f3, (205, 205, 205)), (f"tool: {Mf['tool'][4:]}", f3, (205, 205, 205)),
                        (f"support-face change: {'yes' if r.get('face_change') else 'no'}", f3, (205, 205, 205)), ("", f2, None), ("settled rotation from start:", f2, (150, 200, 255)), (f"  simulator  {rot_true:5.0f}°", f2, (150, 200, 255))]
                rows += [(f"  {p_['lab']:>5}  {p_['rot']:5.0f}°  (err {p_['err']:.0f}°)" if p_["err"] is not None else f"  {p_['lab']:>5}  not imaginable", f2, (150, 200, 255)) for p_ in preds]
                rows += [("", f2, None), (f"tick {min(t, T)} / {T} · 1.0× (sim time)", f3, (130, 130, 130)), ("×1 = 1 % of the 7.18 M-tick play pool", f3, (130, 130, 130)), ("predicted panels: IK arm at the", f3, (130, 130, 130)), ("predicted gripper pose; not physics", f3, (130, 130, 130))]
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
            man.append(dict(ctx=it["ctx"].name, scene=it["scene"], traj=j, family=r["family"], face_change=bool(r.get("face_change")), rot_true=rot_true, ticks=T,
                            models={p_["lab"]: dict(err=p_["err"], rot=p_["rot"], ticks=p_["n"], ik_fail=ik_fail[i]) for i, p_ in enumerate(preds)})); print(man[-1], flush=True)
        finally:
            env.close()
    proc.stdin.close(); proc.wait(); tmp.replace(out); out.with_suffix(".json").write_text(json.dumps(dict(segments=man, skipped=skipped, rule="per family group the first n segments of wmvid311.pick order whose executor starts from the logged state", frames=n_frames, seconds=n_frames / FPS), indent=1)); print("done", n_frames / FPS)


if __name__ == "__main__":
    main()
