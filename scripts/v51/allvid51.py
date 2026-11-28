"""Phase 5.1 all-rollouts documentary: EVERY executed transition of one or more collector runs (registry order = execution order) replayed
kinematically in the fixed scene (recorded shards; nothing re-simulated), accelerated (--speed, default 8: 80 simulated ticks per video second
at 30 fps). A 0.3 s white flash with a label marks every reset / restore between transitions (never drawn as an edge). Sidebar per frame:
collector and seed, charged ticks so far, transition index / total, selection bucket of its source, source origin (canonical root / reached /
constructed), primitive family and tag, executor phase and tick, contact pattern and the number of pattern transitions in this rollout, object
motion since the rollout start (translation, rotation, yaw change, speed), whether the destination was a NEW cell and whether it is reachable
from a canonical root (by the executed graph at the end of the run), outcome (endpoint, object lost, face change), verification repeat flag.
  P39_CTX=p51 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src \\
    python scripts/v51/allvid51.py --runs results/phase_5_1/runs/confirm/Ours51_s0 [more runs] --speed 8 --out results/phase_5_1/videos/all_Ours51.mp4"""
import argparse, json, subprocess, sys, time
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "src")
import play51 as P
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX as PI
from opportunistic_play.phase51 import desc51 as D, graph51 as GR
from opportunistic_play.phase51.registry51 import Registry

VW, VH, SB, FPS = 640, 480, 310, 30
LABEL = {"U51": "Uniform play", "G0c51": "Local graph continuation", "GR51": "Global graph reset", "M51": "Matched-sibling play (Phase 5)", "Cov51": "Coverage only", "Conn51": "Connectivity only", "Ours51": "Coverage + connectivity (ours)", "Ours51-noDedup": "Ours without dedup"}
FAM = dict(slide="slide push", poke="poke", yawarc="yaw arc", tpivot="table pivot", hpivot="step pivot", seat="seat on step", rand="random interaction", recontact="re-contact", eflip5="edge flip", to_edge="push to edge")


def font(sz):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
    except Exception:
        return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--runs", nargs="+", required=True); ap.add_argument("--speed", type=float, default=8.0); ap.add_argument("--out", required=True); a = ap.parse_args()
    from mani_skill.utils.structs.pose import Pose
    import importlib.util
    _s = importlib.util.spec_from_file_location("video210b", Path("scripts/v210b/video210b.py")); v = importlib.util.module_from_spec(_s); argv = sys.argv; sys.argv = [sys.argv[0]]; _s.loader.exec_module(v); sys.argv = argv
    sysd = P.P5.ASSETS["systems"]["B"]; grasp = P.P38.CAT["grasps"][P.P5.ASSETS["chosen_grasp"]]; split = json.loads(P.P38.P31.split_file().read_text())
    ns = argparse.Namespace(asset=sysd["asset"], tool=P.P5.ASSETS["tool"], seed=0, pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P.P5.Collector5(ns, split, grasp, "B"); sc = C.scene5(0); P.P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{i}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for i, f in enumerate(sc["fixtures"])]
    cx, cy = P.P5.XY0[0], P.P5.XY0[1] + 0.5 * P.P5.ASSETS["step"]["offset_y"]; cam = ([cx + 0.42, cy - 0.64, 0.50], [cx, cy, 0.02])
    env = P.P38.make_rigid_env(ns.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(VW, VH), cam=cam); u = env.unwrapped; env.reset(seed=int(sc["seed"])); obj = u.obj; com_b = np.asarray(obj.hull.center_mass, float)
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.mp4"); W, H = VW + SB, VH; f1, f2, f3 = font(16), font(13), font(12); white = np.full((H, W, 3), 255, np.uint8).tobytes(); n_frames = 0; man = dict(runs=[], speed=a.speed); tick_per_frame = 10.0 * a.speed / FPS; t_job = time.time()
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
    def setp(qpos, p, q, tp, tq):
        u.agent.robot.set_qpos(torch.as_tensor(np.asarray(qpos, np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(p, np.float32))[None], torch.as_tensor(np.asarray(q, np.float32))[None])); u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(tp, np.float32))[None], torch.as_tensor(np.asarray(tq, np.float32))[None]))
        im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); return Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8))
    try:
        for ri, run in enumerate(a.runs):
            reg = Registry(run, Path(run).name); S = reg.load("state"); T = reg.load("transition"); Q = reg.load("reset"); I = json.loads((Path(run) / "index.json").read_text()); arm = I["manifest"]["arm"]; seed = I["manifest"]["args"]["seed"]
            sdict = {s["state_id"]: s for s in S}; G, node_of, roots, lost = GR.build(S, T, res=1); _, reach = GR.metrics(G, roots); first_seen = {}; cells_seen = set()
            for s in S:
                c = s["phi_discrete"]["cell"][1]; first_seen[s["state_id"]] = c not in cells_seen; cells_seen.add(c)
            bucket_of = {}
            for q in Q:
                bucket_of[q["selected_state_id"]] = q["selection_bucket"]
            recs = {}; shards = {}
            for f in sorted(Path(run).glob("rec_*.json")):
                i = int(f.stem.split("_")[1]); recs[i] = json.loads(f.read_text()); shards[i] = np.load(Path(run) / f"sc_{i:05d}.npz")
            loc = {}
            for i in recs:
                for rec in recs[i]:
                    if rec.get("traj") is not None and rec.get("transition_id"):
                        loc[rec["transition_id"]] = (i, rec["traj"], rec)
            order = [t for t in T if t["transition_id"] in loc]; man["runs"].append(dict(run=run, arm=arm, seed=seed, transitions=len(order), charged=I["ticks"])); prev_dst = None; charged = 0
            if ri > 0:
                for _ in range(int(0.6 * FPS)):
                    proc.stdin.write(white); n_frames += 1
            for ti, t in enumerate(order):
                i, j, rec = loc[t["transition_id"]]; Z = shards[i]; k_ = lambda nm: Z[f"{j}/{nm}"]; q = k_("cube_q"); p = k_("cube_p"); n = len(q); ph = [str(x) for x in k_("phase")]; tok = k_("tokens"); J = k_("agg_J"); vv = k_("cube_v"); ww = k_("cube_w"); qpos = k_("qpos"); tp = k_("tool_p"); tq = k_("tool_q")
                src = t["source_state_id"]; dst = t["destination_state_id"]; s_src = sdict.get(src, {}); s_dst = sdict.get(dst, {})
                if prev_dst is not None and src != prev_dst:
                    can = Image.new("RGB", (W, H), (255, 255, 255)); d_ = ImageDraw.Draw(can); d_.text((20, 20), f"reset / restore → {s_src.get('origin', '?')} state {src[-6:]} (bucket: {bucket_of.get(src, t['bucket'])}) — no edge", font=f1, fill=(120, 0, 0))
                    for _ in range(int(0.3 * FPS)):
                        proc.stdin.write(np.asarray(can, np.uint8).tobytes()); n_frames += 1
                R0 = wxyz_to_R(q[0]); com0 = p[0] + R0.apply(com_b); fam = FAM.get(t["primitive_family"], t["primitive_family"]); pat_prev = None; n_trans = 0; next_f = 0.0
                for k in range(n):
                    act = tok[k, :, 0] > 0.5; pat = "+".join(x for x, ok in (("tool", act[PI["robot"]]), ("table", act[PI["table"]]), ("step", act[PI["step"]])) if ok) or "free"
                    if pat_prev is not None and pat != pat_prev:
                        n_trans += 1
                    pat_prev = pat
                    if k < next_f:
                        continue
                    next_f += tick_per_frame; sim = setp(qpos[k], p[k], q[k], tp[k], tq[k]); dr = ImageDraw.Draw(sim); Rm = wxyz_to_R(q[k])
                    for key, col in (("robot", (255, 140, 30)), ("step", (40, 210, 90))):
                        t_ = tok[k, PI[key]]
                        if t_[0] > 0.5:
                            Fn = float(J[k, PI[key]]); x = Rm.apply(t_[1:4]) + p[k]; vec = Rm.apply(t_[4:7]); vec = vec / max(np.linalg.norm(vec), 1e-9) * min(0.03 + 0.0012 * Fn, 0.10)
                            a_, b_ = np.asarray(v.project(x, cam, (VW, VH)), float), np.asarray(v.project(x + vec, cam, (VW, VH)), float); dr.line([tuple(a_), tuple(b_)], fill=(0, 0, 0), width=5); dr.line([tuple(a_), tuple(b_)], fill=col, width=3); lab = f"{Fn:.0f} N"; tx, ty = b_ + np.array([4, -14]); dr.rectangle([tx - 2, ty - 1, tx + dr.textlength(lab, font=f2) + 2, ty + 14], fill=(20, 20, 20)); dr.text((tx, ty), lab, font=f2, fill=col)
                    com = p[k] + Rm.apply(com_b); dxy = 100 * float(np.linalg.norm((com - com0)[:2])); rot = float(np.degrees((Rm * R0.inv()).magnitude())); dyaw = float(np.degrees((Rm * R0.inv()).as_rotvec()[2])); spd = 100 * float(np.linalg.norm(vv[k][:2])); om = float(np.linalg.norm(ww[k]))
                    can = Image.new("RGB", (W, H), (18, 20, 24)); can.paste(sim, (0, 0)); dc = ImageDraw.Draw(can); x0 = VW + 8; y = 6
                    lines = [(f"{LABEL.get(arm, arm)}", f1, (255, 200, 90)), (f"seed {seed} · charged ticks {charged + k} · {a.speed:g}×", f3, (200, 200, 200)), ("", f3, None),
                             (f"transition {ti + 1} / {len(order)}" + (" · verification repeat" if t.get("verification_group_id") else ""), f1, (230, 230, 230)), (f"source: {s_src.get('origin', '?')} state · bucket {t['bucket']}", f2, (150, 200, 255)), (f"primitive: {fam} ({t.get('tag')})", f2, (255, 225, 130)), (f"executor phase: {ph[k]} · tick {k} / {n - 1}", f2, (205, 205, 205)), ("", f3, None),
                             (f"contacts: {pat}", f2, (120, 220, 150)), (f"contact transitions in this rollout: {n_trans}", f2, (120, 220, 150)), ("", f3, None),
                             ("object motion since rollout start:", f3, (170, 170, 170)), (f"  translation {dxy:5.1f} cm · rotation {rot:4.0f}°", f2, (255, 225, 130)), (f"  yaw change {dyaw:+5.0f}° · speed {spd:4.1f} cm/s", f2, (255, 225, 130)), ("", f3, None),
                             (f"outcome: {t['termination_reason']}" + (" · LOST" if t["object_lost"] else "") + (" · face change" if t.get("face_change") else ""), f2, (240, 110, 90) if t["object_lost"] else (205, 205, 205)), (f"destination: {'NEW cell' if first_seen.get(dst) else 'known cell'} · {'root-reachable' if node_of.get(dst) in reach else 'not root-reachable'}", f2, (205, 205, 205)), ("", f3, None),
                             (f"{Path(run).name} · {t['transition_id']}", f3, (130, 130, 130)), ("tool force ■ step force ■", f3, (130, 130, 130))]
                    for s_, ft, col in lines:
                        if s_:
                            if s_.startswith("tool force"):
                                dc.rectangle([x0 + dc.textlength("tool force ", font=ft), y + 3, x0 + dc.textlength("tool force ", font=ft) + 9, y + 12], fill=(255, 140, 30)); dc.rectangle([x0 + dc.textlength("tool force    step force ", font=ft), y + 3, x0 + dc.textlength("tool force    step force ", font=ft) + 9, y + 12], fill=(40, 210, 90)); s_ = s_.replace("■", "  ")
                            dc.text((x0, y), s_, font=ft, fill=col)
                        y += 21 if ft is f1 else (17 if ft is f2 else 15)
                    proc.stdin.write(np.asarray(can, np.uint8).tobytes()); n_frames += 1
                charged += n; prev_dst = dst
                if (ti + 1) % 40 == 0:
                    print(f"[allvid51] {arm} s{seed} transition {ti + 1} / {len(order)} frames {n_frames} wall {time.time() - t_job:.0f}s", flush=True)
    finally:
        env.close()
    proc.stdin.close(); proc.wait(); tmp.replace(out); man.update(frames=n_frames, seconds=n_frames / FPS, wall_s=time.time() - t_job); out.with_suffix(".json").write_text(json.dumps(man, indent=1)); print("done", out, f"{n_frames / FPS / 60:.1f} min")


if __name__ == "__main__":
    main()
