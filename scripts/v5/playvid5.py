"""Phase 5 play-data documentary, one track per video: EVERY recorded play episode of the track (all collections under results/phase_5/5.*/<T>/)
replayed kinematically in the fixed scene (logged robot joints, object pose, tool pose per tick; nothing re-simulated), accelerated (--speed x,
default 8: 80 simulated ticks per second of video at 30 fps, i.e. every 2.67th tick is drawn). Order = collection (subphase order), scene (root),
decision, branch. Right sidebar per frame: collection and scene (root) index, global and per-collection episode index, decision / branch /
sibling, primitive family and tag, executor phase and tick, the contact-pair pattern (tool / table / step) and the number of pattern transitions
since the episode start, object motion since the episode start (planar translation, rotation, yaw change), instantaneous speed, the record's
support-face change flag and endpoint, simulated time and speed. 0.3 s white between scenes, 0.6 s between collections. Manifest -> <out>.json.
  P39_CTX=playvid5 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src \\
    python scripts/v5/playvid5.py --track B --speed 8 --out results/phase_5/videos/play5_B.mp4"""
import argparse, glob, json, subprocess, sys, time
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v5")
import play5 as P5
P38 = P5.P38; P39 = P5.P39
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX as PI
from opportunistic_play.objects import ObjectModel
from opportunistic_play.phase312 import chunks312 as C312

VW, VH, SB, FPS = 640, 480, 300, 30
FAM = dict(slide="slide push", poke="poke", yawarc="yaw arc", tpivot="table pivot", hpivot="step pivot", seat="seat on step", rand="random interaction", recontact="re-contact", eflip5="edge flip", to_edge="push to edge")
NAME = dict(B="wood block (036_wood_block, 1.02 kg)", H="plant container (Ecoforms, 84 g)")


def font(sz):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
    except Exception:
        return ImageFont.load_default()


def project(x, cam, size):
    """World point -> pixel for the fixed camera (same look-at convention as scripts/v210b/video210b.project)."""
    import importlib.util
    _s = importlib.util.spec_from_file_location("video210b", Path("scripts/v210b/video210b.py")); v = importlib.util.module_from_spec(_s); argv = sys.argv; sys.argv = [sys.argv[0]]; _s.loader.exec_module(v); sys.argv = argv
    return v.project(x, cam, size)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--track", required=True, choices=["B", "H"]); ap.add_argument("--speed", type=float, default=8.0); ap.add_argument("--out", required=True); ap.add_argument("--max-episodes", type=int, default=None); a = ap.parse_args()
    from mani_skill.utils.structs.pose import Pose
    import importlib.util
    _s = importlib.util.spec_from_file_location("video210b", Path("scripts/v210b/video210b.py")); v = importlib.util.module_from_spec(_s); argv = sys.argv; sys.argv = [sys.argv[0]]; _s.loader.exec_module(v); sys.argv = argv
    T = a.track; sysd = P5.ASSETS["systems"][T]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]
    C = P5.Collector5(argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=0, pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True), json.loads(P38.P31.split_file().read_text()), grasp, T)
    F = C312.feature_builder(); spec = dict(asset=sysd["asset"], scale=1.0, name=f"{sysd['asset']}@s1.0", kind="mesh"); o = F.add_object(spec["name"], ObjectModel.from_spec(spec)); com_b = np.asarray(F.O["com"][o], float)
    ctxs = sorted(glob.glob(f"results/phase_5/5.*/{T}/**/index.json", recursive=True)); total_eps = sum(len(json.load(open(f))["episodes"]) for f in ctxs); total_ticks = sum(int(e["n_ticks"]) for f in ctxs for e in json.load(open(f))["episodes"])
    sc0 = json.load(open(ctxs[0]))["scenes"][0]; P39._cur["phys"] = sc0["phys"]; fx = [dict(name=f"fx{k}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for k, f in enumerate(sc0["fixtures"])]
    cx, cy = P5.XY0[0], P5.XY0[1] + 0.5 * P5.ASSETS["step"]["offset_y"]; cam = ([cx + 0.42, cy - 0.64, 0.50], [cx, cy, 0.02])
    env = P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(VW, VH), cam=cam); u = env.unwrapped; env.reset(seed=int(sc0["seed"]))
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.mp4"); f1, f2, f3 = font(17), font(13), font(12); W, Hh = VW + SB, VH
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{Hh}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
    white = np.full((Hh, W, 3), 255, np.uint8).tobytes(); n_frames = 0; g_ep = 0; sim_t = 0.0; man = dict(track=T, speed=a.speed, collections=[], episodes=0, ticks=0); t_job = time.time(); tick_per_frame = 10.0 * a.speed / FPS
    def setp(qpos, p, q, tp, tq):
        u.agent.robot.set_qpos(torch.as_tensor(np.asarray(qpos, np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(p, np.float32))[None], torch.as_tensor(np.asarray(q, np.float32))[None]))
        if getattr(u, "tool", None) is not None:
            u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(tp, np.float32))[None], torch.as_tensor(np.asarray(tq, np.float32))[None]))
        im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); return Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8))
    for ci, f in enumerate(ctxs):
        d = Path(f).parent; cname = str(d).replace("results/phase_5/", ""); I = json.load(open(f)); n_sc = len(I["scenes"]); recs = {}; c_ep = 0; c_n = len(I["episodes"]); man["collections"].append(dict(name=cname, scenes=n_sc, episodes=c_n, ticks=sum(int(e["n_ticks"]) for e in I["episodes"]), first_episode=g_ep + 1))
        if ci > 0:
            for _ in range(int(0.6 * FPS)):
                proc.stdin.write(white); n_frames += 1
        for si, sc in enumerate(I["scenes"]):
            rf = d / f"rec_{si:05d}.json"
            if not rf.exists():
                continue
            rr = [r for r in json.loads(rf.read_text()) if r.get("traj") is not None]; rr.sort(key=lambda r: (int(r.get("decision", 0)), int(r["traj"])))
            if not rr:
                continue
            if si > 0:
                for _ in range(int(0.3 * FPS)):
                    proc.stdin.write(white); n_frames += 1
            Z = np.load(d / f"sc_{si:05d}.npz")
            for r in rr:
                j = r["traj"]; k_ = lambda nm: Z[f"{j}/{nm}"]; q = k_("cube_q"); p = k_("cube_p"); n = len(q); ph = [str(x) for x in k_("phase")]; tok = k_("tokens"); J = k_("agg_J"); vv = k_("cube_v"); ww = k_("cube_w"); qpos = k_("qpos"); tp = k_("tool_p"); tq = k_("tool_q")
                g_ep += 1; c_ep += 1
                if a.max_episodes and g_ep > a.max_episodes:
                    break
                R0 = wxyz_to_R(q[0]); com0 = p[0] + R0.apply(com_b); yaw0 = R0.as_euler("zyx")[0]; fam = FAM.get(r["family"], r["family"]); tag = r.get("tag", r["family"]); pat_prev = None; n_trans = 0; next_f = 0.0; frames_ep = 0
                for t in range(n):
                    act = tok[t, :, 0] > 0.5; pat = "".join(x for x, ok in (("tool", act[PI["robot"]]), ("+table", act[PI["table"]]), ("+step", act[PI["step"]])) if ok).lstrip("+") or "free"
                    if pat_prev is not None and pat != pat_prev:
                        n_trans += 1
                    pat_prev = pat
                    if t < next_f:
                        continue
                    next_f += tick_per_frame; frames_ep += 1
                    sim = setp(qpos[t], p[t], q[t], tp[t], tq[t]); dr = ImageDraw.Draw(sim); Rm = wxyz_to_R(q[t])
                    for key, col in (("robot", (255, 140, 30)), ("step", (40, 210, 90))):
                        t_ = tok[t, PI[key]]
                        if t_[0] > 0.5:
                            Fn = float(J[t, PI[key]]); x = Rm.apply(t_[1:4]) + p[t]; vec = Rm.apply(t_[4:7]); vec = vec / max(np.linalg.norm(vec), 1e-9) * min(0.03 + 0.0012 * Fn, 0.10)
                            a_, b_ = np.asarray(v.project(x, cam, (VW, VH)), float), np.asarray(v.project(x + vec, cam, (VW, VH)), float); dr.line([tuple(a_), tuple(b_)], fill=(0, 0, 0), width=5); dr.line([tuple(a_), tuple(b_)], fill=col, width=3)
                            lab = f"{Fn:.0f} N"; tx, ty = b_ + np.array([4, -14]); dr.rectangle([tx - 2, ty - 1, tx + dr.textlength(lab, font=f2) + 2, ty + 14], fill=(20, 20, 20)); dr.text((tx, ty), lab, font=f2, fill=col)
                    com = p[t] + Rm.apply(com_b); dxy = 100 * float(np.linalg.norm((com - com0)[:2])); rot = float(np.degrees((Rm * R0.inv()).magnitude())); dyaw = float(np.degrees((Rm * R0.inv()).as_rotvec()[2])); spd = 100 * float(np.linalg.norm(vv[t][:2])); om = float(np.linalg.norm(ww[t]))
                    can = Image.new("RGB", (W, Hh), (18, 20, 24)); can.paste(sim, (0, 0)); dc = ImageDraw.Draw(can); x0 = VW + 8; y = 6
                    lines = [(f"Phase 5 play data · {'box' if T == 'B' else 'container'}", f1, (255, 200, 90)), (NAME[T], f3, (200, 200, 200)), ("all collections · replay of logged states", f3, (160, 160, 160)), ("", f3, None),
                             (f"collection {ci + 1} / {len(ctxs)}: {cname}", f2, (150, 200, 255)), (f"root (scene) {si + 1} / {n_sc} · seed {sc.get('seed')}", f2, (150, 200, 255)), (f"episode {g_ep} / {total_eps}", f1, (230, 230, 230)), (f"(episode {c_ep} / {c_n} of this collection)", f3, (170, 170, 170)),
                             (f"decision {int(r.get('decision', 0)) + 1} · branch {int(r.get('sib', 0)) + 1 if r.get('sib') is not None else '–'} · reset: {str(r.get('bucket', '')).replace('b_', '')}", f2, (205, 205, 205)), (f"primitive: {fam} ({tag})", f2, (255, 225, 130)), (f"executor phase: {ph[t]} · tick {t} / {n - 1}", f2, (205, 205, 205)), ("", f3, None),
                             (f"contacts: {pat}", f2, (120, 220, 150)), (f"transition #{n_trans} in this episode", f2, (120, 220, 150)), ("", f3, None),
                             ("object motion since episode start:", f3, (170, 170, 170)), (f"  translation {dxy:5.1f} cm · rotation {rot:4.0f}°", f2, (255, 225, 130)), (f"  yaw change {dyaw:+5.0f}°", f2, (255, 225, 130)), (f"  speed {spd:4.1f} cm/s · {om:4.2f} rad/s", f2, (255, 225, 130)),
                             (f"support-face change (record): {'yes' if r.get('face_change') else 'no'}", f2, (205, 205, 205)), (f"endpoint (record): {r.get('endpoint')}", f2, (205, 205, 205)), ("", f3, None),
                             (f"sim {sim_t + 0.1 * t:8.1f} s · {a.speed:g}× · tool force ■ step force ■", f3, (130, 130, 130))]
                    for s_, ft, col in lines:
                        if s_:
                            if s_.startswith("sim "):
                                w1 = dc.textlength(s_.split("■")[0], font=ft); dc.rectangle([x0 + w1, y + 3, x0 + w1 + 9, y + 12], fill=(255, 140, 30)); w2 = dc.textlength(s_.split("■")[0] + "   step force ", font=ft); dc.rectangle([x0 + w2, y + 3, x0 + w2 + 9, y + 12], fill=(40, 210, 90)); s_ = s_.replace("■", "  ")
                            dc.text((x0, y), s_, font=ft, fill=col)
                        y += 22 if ft is f1 else (17 if ft is f2 else 15)
                    proc.stdin.write(np.asarray(can, np.uint8).tobytes()); n_frames += 1
                sim_t += 0.1 * n; man["episodes"] = g_ep; man["ticks"] += n
                if g_ep % 50 == 0:
                    print(f"[playvid5 {T}] episode {g_ep} / {total_eps} frames {n_frames} ({n_frames / FPS / 60:.1f} min) wall {time.time() - t_job:.0f} s", flush=True)
            if a.max_episodes and g_ep > a.max_episodes:
                break
        if a.max_episodes and g_ep > a.max_episodes:
            break
    proc.stdin.close(); proc.wait(); env.close(); tmp.replace(out); man.update(frames=n_frames, seconds=n_frames / FPS, total_ticks_available=total_ticks, total_episodes_available=total_eps, wall_s=time.time() - t_job); out.with_suffix(".json").write_text(json.dumps(man, indent=1)); print("done", out, f"{n_frames / FPS / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
