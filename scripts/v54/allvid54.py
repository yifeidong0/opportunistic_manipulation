"""Phase 5.4 copy (scripts/v54/allvid54.py): rail layout (scene54 imported first), Phase 5.4 collector names, PHYSICAL loss flag (the executor
endpoint 'lost' = tool lost contact is shown as such), verification repeats included and labelled, balanced-group / sibling labels, CRF 20.
Original description:
Phase 5.2 full play video (CLAUDE_INSTRUCTIONS_52 §11.1): EVERY accepted discovery transition of one or more runs in registry order,
replayed from the recorded shards at --speed (default 16: 160 simulated ticks per video second), white flash at every reset / restore.
Overlay: charged ticks, route / stage and source class, support face (reduced) and contact mode, contact patch element, pivot-axis class and
moment arm, novelty (nearest prior signature distance of the proposal), measured rotation / translation since the rollout start, outcome
(face change, stable, lost), transition id. Manifest <out>.json maps video seconds to transition ids.
  P39_CTX=p52 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src \\
    python scripts/v52/allvid52.py --runs results/phase_5_2/runs/confirm/Ours52_s0 --speed 16 --out results/phase_5_2/videos/play_Ours52_s0.mp4"""
import argparse, json, subprocess, sys, time
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "src")
sys.path.insert(0, "scripts/v54"); import scene54  # noqa: F401  (rail layout before play52)
import play52 as P52
P5 = P52.P5; P38 = P52.P38; P311 = P52.P311
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import MODES, PAIR_IDX as PI
from opportunistic_play.phase51.registry51 import Registry

VW, VH, SB, FPS = 640, 480, 320, 30
LABEL = {"Balanced54": "Balanced flip / planar groups (Balanced54)", "U52": "Uniform play (Uniform54)", "V12c": "Lying-source bandit + cell archive (Graph54 = 5.3 V12c)", "U52": "Uniform play", "G3R52": "Phase 3 graph continuation", "Cov51R52": "Phase 5.1 coverage-only", "Ours52": "Staged rare-transition coverage (ours)", "Ours52-noNovelty": "Ours w/o novelty cache", "V9c": "5.3 face-prior source selection + cells (V9c)", "V10u": "5.3 yield bandit + uniform exploration (V10u)", "V10": "5.3 yield bandit + cells (V10)", "V11": "5.3 yield bandit + successor value (V11)", "V11c": "5.3 yield bandit + successor value + cells (V11c)", "V12c": "5.3 lying-source bandit + cells (V12c)", "V13": "5.3 lying-source bandit + moment-arm filter (V13)"}
FAM = dict(slide="slide push", poke="poke", yawarc="yaw arc", tpivot="table pivot", hpivot="fixture pivot", seat="transport to fixture", rand="random interaction", recontact="re-contact", eflip5="edge flip", to_edge="transport to edge")


def font(sz):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
    except Exception:
        return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--runs", nargs="+", required=True); ap.add_argument("--speed", type=float, default=16.0); ap.add_argument("--out", required=True); ap.add_argument("--max-ticks", type=int, default=None); a = ap.parse_args()
    from mani_skill.utils.structs.pose import Pose
    import importlib.util
    _s = importlib.util.spec_from_file_location("video210b", Path("scripts/v210b/video210b.py")); v = importlib.util.module_from_spec(_s); argv = sys.argv; sys.argv = [sys.argv[0]]; _s.loader.exec_module(v); sys.argv = argv
    sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]; split = json.loads(P38.P31.split_file().read_text())
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=0, pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(ns, split, grasp, "B"); sc = C.scene5(0); P52.P51.P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{i}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for i, f in enumerate(sc["fixtures"])]
    cam = ([0.40, -0.70, 0.52], [0.0, -0.06, 0.02]); env = P38.make_rigid_env(ns.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(VW, VH), cam=cam); u = env.unwrapped; env.reset(seed=int(sc["seed"])); obj = u.obj; com_b = np.asarray(obj.hull.center_mass, float)
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.mp4"); W, H = VW + SB, VH; f1, f2, f3 = font(15), font(12), font(11); white = np.full((H, W, 3), 255, np.uint8).tobytes(); n_frames = 0; man = dict(speed=a.speed, runs=[], segments=[]); tpf = 10.0 * a.speed / FPS; t_job = time.time()
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
    def setp(qpos, p, q, tp, tq):
        u.agent.robot.set_qpos(torch.as_tensor(np.asarray(qpos, np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(p, np.float32))[None], torch.as_tensor(np.asarray(q, np.float32))[None])); u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(tp, np.float32))[None], torch.as_tensor(np.asarray(tq, np.float32))[None]))
        im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); return Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8))
    try:
        for ri, run in enumerate(a.runs):
            reg = Registry(run, Path(run).name); reg.n["annotation"] = reg.count("annotation"); S = {s["state_id"]: s for s in reg.load("state")}; T = reg.load("transition"); A = {x["transition_id"]: x for x in reg.load("annotation")}; Pp = {}
            for p in reg.load("proposal"):
                Pp.setdefault((p.get("source_state_id"), p.get("signature")), p)
            I = json.loads((Path(run) / "index.json").read_text()); arm = I.get("arm53", I.get("arm52", I["manifest"]["arm"])); seed = I["manifest"]["args"]["seed"]; recs = {}; shards = {}
            for f in sorted(Path(run).glob("rec_*.json")):
                i = int(f.stem.split("_")[1]); recs[i] = json.loads(f.read_text()); shards[i] = np.load(Path(run) / f"sc_{i:05d}.npz")
            loc = {rec["transition_id"]: (i, rec["traj"]) for i in recs for rec in recs[i] if rec.get("traj") is not None and rec.get("transition_id")}
            order = [t for t in T if t["transition_id"] in loc]; man["runs"].append(dict(run=run, arm=arm, seed=seed, transitions=len(order)))
            if ri > 0:
                for _ in range(int(0.6 * FPS)):
                    proc.stdin.write(white); n_frames += 1
            prev_dst = None; charged = 0
            for ti, t in enumerate(order):
                if a.max_ticks and t["tick_at_end"] > a.max_ticks:
                    break
                i, j = loc[t["transition_id"]]; Z = shards[i]; k_ = lambda nm: Z[f"{j}/{nm}"]; q = k_("cube_q"); p = k_("cube_p"); n = len(q); ph = [str(x) for x in k_("phase")]; tok = k_("tokens"); J = k_("agg_J"); qpos = k_("qpos"); tp = k_("tool_p"); tq = k_("tool_q"); an = A.get(t["transition_id"], {}); src = S.get(t["source_state_id"], {}); dst = S.get(t["destination_state_id"], {}); pr = Pp.get((t["source_state_id"], t["source_action_signature"]), {})
                man["segments"].append(dict(transition=t["transition_id"], video_s=round(n_frames / FPS, 1), route=an.get("route"), stage=an.get("stage"), outcome=t["termination_reason"]))
                if prev_dst is not None and t["source_state_id"] != prev_dst:
                    can = Image.new("RGB", (W, H), (255, 255, 255)); ImageDraw.Draw(can).text((20, 20), f"reset / restore → {src.get('origin', '?')} state {t['source_state_id'][-6:]} · bucket {t['bucket']} (no edge)", font=f1, fill=(120, 0, 0))
                    for _ in range(int(0.25 * FPS)):
                        proc.stdin.write(np.asarray(can, np.uint8).tobytes()); n_frames += 1
                R0 = wxyz_to_R(q[0]); com0 = p[0] + R0.apply(com_b); com_e = p[-1] + wxyz_to_R(q[-1]).apply(com_b); lost_phys = bool(abs(com_e[2] - com0[2]) > 0.12 or com_e[1] < -0.22 or np.linalg.norm(com_e[:2]) > 0.6); fa = t.get("full_action_parameters") or {}; next_f = 0.0; sup = dst.get("phi_raw", {}).get("support_red", "?")
                for k in range(n):
                    if k < next_f:
                        continue
                    next_f += tpf; sim = setp(qpos[k], p[k], q[k], tp[k], tq[k]); dr = ImageDraw.Draw(sim); Rm = wxyz_to_R(q[k]); act = tok[k, :, 0] > 0.5; pat = "+".join(x for x, ok in (("tool", act[PI["robot"]]), ("table", act[PI["table"]]), ("rail", act[PI["step"]])) if ok) or "free"; mode = MODES[int(np.argmax(tok[k, PI["robot"], 7:15]))] if act[PI["robot"]] else "none"
                    for key, col in (("robot", (255, 140, 30)), ("step", (40, 210, 90))):
                        t_ = tok[k, PI[key]]
                        if t_[0] > 0.5:
                            Fn = float(J[k, PI[key]]); x = Rm.apply(t_[1:4]) + p[k]; vec = Rm.apply(t_[4:7]); vec = vec / max(np.linalg.norm(vec), 1e-9) * min(0.03 + 0.0012 * Fn, 0.10); a_, b_ = np.asarray(v.project(x, cam, (VW, VH)), float), np.asarray(v.project(x + vec, cam, (VW, VH)), float); dr.line([tuple(a_), tuple(b_)], fill=(0, 0, 0), width=5); dr.line([tuple(a_), tuple(b_)], fill=col, width=3); dr.text(tuple(b_ + np.array([4, -14])), f"{Fn:.0f} N", font=f2, fill=col)
                    com = p[k] + Rm.apply(com_b); dxy = 100 * float(np.linalg.norm((com - com0)[:2])); rot = float(np.degrees((Rm * R0.inv()).magnitude())); can = Image.new("RGB", (W, H), (18, 20, 24)); can.paste(sim, (0, 0)); dc = ImageDraw.Draw(can); x0 = VW + 8; y = 6
                    lines = [(LABEL.get(arm, arm), f1 if len(LABEL.get(arm, arm)) <= 30 else f2, (255, 200, 90)), (f"seed {seed} · charged ticks {charged + k} · {a.speed:g}×", f3, (200, 200, 200)), ("", f3, None), (f"transition {ti + 1} / {len(order)} · {t['transition_id'][-6:]}", f1, (230, 230, 230)),
                             (f"route {an.get('route') or '–'} · stage {an.get('stage') or '–'} · source {an.get('source_class', '?')}", f2, (150, 200, 255)), (f"bucket {t['bucket']} · {FAM.get(t['primitive_family'], t['primitive_family'])}" + (" (control)" if an.get("control") else "") + (f" · {fa.get('group')}" + (f"/{fa.get('planar')}" if fa.get("planar") else "") + f" sib {fa.get('sib', 0)}" if fa.get("group") else "") + ("" if t["accepted_for_discovery"] else " · VERIFICATION REPEAT"), f2, (255, 225, 130)), (f"executor {ph[k]} · tick {k} / {n - 1}", f2, (205, 205, 205)), ("", f3, None),
                             (f"support (reduced): {src.get('phi_raw', {}).get('support_red', '?')} → {sup}", f2, (120, 220, 150)), (f"contacts {pat} · tool mode {mode}", f2, (120, 220, 150)), (f"patch {t['source_action_signature'].split('|')[8] if len(t['source_action_signature'].split('|')) > 8 else '?'} · axis {an.get('axis_class', '–')}", f2, (120, 220, 150)), (f"moment arm {100 * an['moment_arm_m']:.1f} cm" if an.get("moment_arm_m") else "moment arm –", f2, (120, 220, 150)), ("", f3, None),
                             (f"novelty: nearest prior {pr.get('nearest_prior_distance', '–')}", f2, (205, 205, 205)), (f"rotation {rot:4.0f}° · translation {dxy:4.1f} cm (since start)", f2, (255, 225, 130)), (f"outcome {str(t['termination_reason']).replace('lost:', 'tool-contact lost:')}", f2, (240, 110, 90) if lost_phys else (205, 205, 205)), (("FACE CHANGE · " if t.get("face_change") else "") + ("stable" if an.get("stable_after_release") else "unsettled") + (" · OBJECT LOST" if lost_phys else ""), f2, (90, 220, 120) if t.get("face_change") else (205, 205, 205)), ("", f3, None), ("tool force ■ rail force ■", f3, (130, 130, 130))]
                    for s_, ft, col in lines:
                        if s_:
                            if s_.startswith("tool force"):
                                dc.rectangle([x0 + dc.textlength("tool force ", font=ft), y + 3, x0 + dc.textlength("tool force ", font=ft) + 9, y + 12], fill=(255, 140, 30)); dc.rectangle([x0 + dc.textlength("tool force    step force ", font=ft), y + 3, x0 + dc.textlength("tool force    step force ", font=ft) + 9, y + 12], fill=(40, 210, 90)); s_ = s_.replace("■", "  ")
                            dc.text((x0, y), s_, font=ft, fill=col)
                        y += 20 if ft is f1 else (16 if ft is f2 else 14)
                    proc.stdin.write(np.asarray(can, np.uint8).tobytes()); n_frames += 1
                charged += n; prev_dst = t["destination_state_id"]
                if (ti + 1) % 100 == 0:
                    print(f"[allvid54] {arm} s{seed} {ti + 1} / {len(order)} frames {n_frames} wall {time.time() - t_job:.0f}s", flush=True)
    finally:
        env.close()
    proc.stdin.close(); proc.wait(); tmp.replace(out); man.update(frames=n_frames, seconds=n_frames / FPS, wall_s=time.time() - t_job); out.with_suffix(".json").write_text(json.dumps(man, indent=1)); print("done", out, f"{n_frames / FPS / 60:.1f} min")


if __name__ == "__main__":
    main()
