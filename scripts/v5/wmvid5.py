"""Phase 5 qualitative: the measured simulator future beside the fresh ensemble's member mean and four DiT samples on held-out chunks of the
SEALED confirmation collection (results/phase_5/manifests/set5_<T>_confirm.json keys; the same chunks gate5 scores). Kinematic replay of
logged and predicted states in the fixed Phase 5 scene (play5 machinery), nothing staged. Six panels per segment from the same start state:
  SIMULATOR (recorded)       the recorded closed-loop execution of the play primitive;
  PREDICTED · ensemble       fresh ensemble MLP (5 members, same scalar inputs), member-mean COM and chordal-mean rotation per tick;
  PREDICTED · DiT sample 1-4 four of the N futures the x0-DiT samples for the recorded 40-tick window from the pre-contact tick (anchors
                             interpolated to ticks); the robot and tool are drawn at their RECORDED poses in every panel (the actions are the
                             recorded ones), the object at the PREDICTED pose.
Selection rule (fixed before rendering, independent of every model): per family group (yawarc, tpivot, hpivot, push = slide / poke) the first
`--n` confirmation chunks in sha256('wmvid5|ctx|scene|traj') order with >= 20 post-navigation ticks. Sidebar: rotation from the start and COM
displacement at the window end for the simulator, the ensemble mean and every shown sample (errors vs the simulator), the N-sample median /
best error and spread. 1.0x (one tick = 0.1 s = 3 frames at 30 fps); the last frame of each segment is held 0.8 s; 0.4 s white between segments.
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json P39_CTX=wmvid5 P39_SCALE=1.0 PYTHONPATH=src \\
    python scripts/v5/wmvid5.py --track B --n 2 --out results/phase_5/videos/wm5_B.mp4 --dit results/phase_5/5.21/B/dit_x0_s0_6k --ens results/phase_5/5.21/B/ens_s0_6k"""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v5"); sys.path.insert(0, "scripts/v41")
import play5 as P5
P38 = P5.P38; P39 = P5.P39
from opportunistic_play.common import R_to_wxyz, wxyz_to_R
from opportunistic_play.models import so3
from opportunistic_play.phase312.ditwm312 import interp_tracks
from opportunistic_play.phase41.chunks41 import H41
from opportunistic_play.phase5 import chunks5 as C5, dit5 as M5, ens5 as E5

PW, PH, SB, FPS, REP = 480, 360, 340, 30, 3; CLAMP = 8.0
GRP = {"yawarc": "yawarc", "tpivot": "tpivot", "hpivot": "hpivot"}


def font(sz):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
    except Exception:
        return ImageFont.load_default()


def h16(s):
    return int(hashlib.sha256(s.encode()).hexdigest()[:8], 16)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--track", default="B"); ap.add_argument("--n", type=int, default=2); ap.add_argument("--out", required=True); ap.add_argument("--dit", required=True); ap.add_argument("--ens", required=True); ap.add_argument("--samples", type=int, default=8); ap.add_argument("--confirm-root", default=None); a = ap.parse_args()
    from mani_skill.utils.structs.pose import Pose
    conf_dir = Path(a.confirm_root or f"results/phase_5/5.20/{a.track}/confirm_r0"); root = conf_dir.parent; ctx_name = conf_dir.name
    keys = [tuple(k) for k in json.loads(Path(f"results/phase_5/manifests/set5_{a.track}_confirm.json").read_text())["episodes"]]; keys = [k for k in keys if str(k[0]) == ctx_name]
    D = C5.Data5([str(root)], verbose=False); D.feat.to("cpu"); e = D.e; idx_of = {(str(e["ctx"][i]), int(e["scene"][i]), int(e["traj"][i])): i for i in range(D.n_ep)}
    recs = {}; cand = {}
    for k in keys:
        i = idx_of.get(k)
        if i is None:
            continue
        si = int(k[1]); j = int(k[2])
        if si not in recs:
            recs[si] = {r["traj"]: r for r in json.loads((conf_dir / f"rec_{si:05d}.json").read_text()) if r.get("traj") is not None}
        r = recs[si].get(j)
        if r is None or r["family"] == "rand" or int(e["T"][i]) - 1 - int(e["t_acq"][i]) < 20:
            continue
        g = GRP.get(r["family"], "push"); cand.setdefault(g, []).append((h16(f"wmvid5|{k[0]}|{si}|{j}"), i, si, j, r))
    sel = []
    for g in ("yawarc", "tpivot", "hpivot", "push"):
        sel += [x for x in sorted(cand.get(g, []), key=lambda x: x[0])[:a.n]]
    dit = M5.load(a.dit, "cpu"); ens = E5.load(a.ens, "cpu"); gen = torch.Generator(); gen.manual_seed(5)
    I = json.loads((conf_dir / "index.json").read_text()); grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]; sysd = P5.ASSETS["systems"][a.track]
    C = P5.Collector5(argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=0, pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True), json.loads(P38.P31.split_file().read_text()), grasp, a.track)
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.mp4"); f1, f2, f3 = font(19), font(14), font(12); man = []; n_frames = 0; CW, CH = 3 * PW + SB, 2 * PH
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{CW}x{CH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-preset", "medium", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
    com_b = np.asarray(D.feat.O["com"][int(e["oid"][sel[0][1]])], float) if sel else None
    for _, i, si, j, r in sel:
        sc = I["scenes"][si]; Z = np.load(conf_dir / f"sc_{si:05d}.npz"); k_ = lambda nm: Z[f"{j}/{nm}"]; T = int(e["T"][i]); t_acq = int(e["t_acq"][i]); t_end = min(t_acq + H41, T - 1)
        spec = D.fixed41([i]); tok = D.build5(spec, "cpu"); tok = M5.prepare5(tok, "cpu")
        for kk in ("ctx", "hist", "appr", "act", "fut"):
            tok[kk] = tok[kk].clamp(-CLAMP, CLAMP)
        with torch.no_grad():
            S_d = M5.sample5(dit, tok, M5.make_flags5(1, tok["hist_ok"], "cpu"), n=a.samples, steps=10, gen=gen); S_e = ens(tok)
        meta = tok["meta"]; tau = meta["tau"][0]
        def tracks(S):
            comA = []; RA = []
            for q in range(S.shape[0]):
                c_, R_ = C5.decode_future(S[q], meta); comA.append(c_); RA.append(R_)
            cp, cR = interp_tracks(meta["com_d"], meta["R_d"], torch.stack(comA), torch.stack(RA), tau, H41); return cp[:, 0].numpy(), cR[:, 0].numpy()
        Pd, Rd = tracks(S_d); Pe_all, Re_all = tracks(S_e); Pe = Pe_all.mean(0); Re = so3.mean_rotation(torch.as_tensor(Re_all), 0).numpy()
        R0 = wxyz_to_R(k_("cube_q")[t_acq]); com0 = np.asarray(k_("cube_p")[t_acq], float) + R0.apply(com_b); hw = t_end - t_acq
        Rt = wxyz_to_R(k_("cube_q")[t_end]); comt = np.asarray(k_("cube_p")[t_end], float) + Rt.apply(com_b); rot_true = float(np.degrees((Rt * R0.inv()).magnitude())); dis_true = 100 * float(np.linalg.norm(comt[:2] - com0[:2]))
        N = Pd.shape[0]; rots = [float(np.degrees((R.from_matrix(Rd[q, hw - 1]) * R0.inv()).magnitude())) for q in range(N)]; errs = [float(np.degrees((R.from_matrix(Rd[q, hw - 1]) * Rt.inv()).magnitude())) for q in range(N)]; perr = [100 * float(np.linalg.norm(Pd[q, hw - 1][:2] - comt[:2])) for q in range(N)]
        Rl = R.from_matrix(Re[hw - 1]); e_rot = float(np.degrees((Rl * R0.inv()).magnitude())); e_err = float(np.degrees((Rl * Rt.inv()).magnitude())); e_perr = 100 * float(np.linalg.norm(Pe[hw - 1][:2] - comt[:2]))
        spread = float(np.degrees(np.mean([(R.from_matrix(Rd[q, hw - 1]) * R.from_matrix(Rd[0, hw - 1]).inv()).magnitude() for q in range(1, N)]))) if N > 1 else 0.0
        P39._cur["phys"] = sc["phys"]; fx = [dict(name=f"fx{k}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for k, f in enumerate(sc["fixtures"])]
        p0 = np.asarray(k_("cube_p")[0], float); cam = [[p0[0] + 0.42, p0[1] - 0.42, 0.30], [p0[0], p0[1], 0.03]]
        env = P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(PW, PH), cam=cam); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
        try:
            def setp(qpos, p, q, tp, tq):
                u.agent.robot.set_qpos(torch.as_tensor(np.asarray(qpos, np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(p, np.float32))[None], torch.as_tensor(np.asarray(q, np.float32))[None]))
                u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(tp, np.float32))[None], torch.as_tensor(np.asarray(tq, np.float32))[None]))
                im_ = env.render(); im_ = im_[0].cpu().numpy() if torch.is_tensor(im_) else np.asarray(im_); return Image.fromarray(np.asarray(im_)[..., :3].astype(np.uint8))
            def obj_pq(Rc, com):
                return com - Rc.apply(com_b), R_to_wxyz(Rc)
            for t in range(t_end + 1):
                tiles = [setp(k_("qpos")[t], k_("cube_p")[t], k_("cube_q")[t], k_("tool_p")[t], k_("tool_q")[t])]
                if t <= t_acq:
                    tiles += [tiles[0]] * 5
                else:
                    h = min(t - t_acq - 1, H41 - 1); p_, q_ = obj_pq(R.from_matrix(Re[h]), Pe[h]); tiles.append(setp(k_("qpos")[t], p_, q_, k_("tool_p")[t], k_("tool_q")[t]))
                    for q in range(4):
                        p_, q_ = obj_pq(R.from_matrix(Rd[q, h]), Pd[q, h]); tiles.append(setp(k_("qpos")[t], p_, q_, k_("tool_p")[t], k_("tool_q")[t]))
                can = Image.new("RGB", (CW, CH), (18, 20, 24)); d = ImageDraw.Draw(can)
                labs = ["SIMULATOR (recorded)", "PREDICTED · fresh ensemble (member mean)"] + [f"PREDICTED · DiT sample {q + 1} of {N}" for q in range(4)]
                for q, (tile, lab) in enumerate(zip(tiles, labs)):
                    x, y = (q % 3) * PW, (q // 3) * PH; can.paste(tile, (x, y)); d.rectangle([x + 4, y + 4, x + 7 * len(lab) + 14, y + 24], fill=(0, 0, 0)); d.text((x + 8, y + 6), lab, font=f3, fill=(255, 255, 255) if q else (255, 225, 130))
                x0 = 3 * PW + 10; y = 10
                rows = [("World model vs simulator", f1, (230, 230, 230)), ("fresh ensemble vs x0-DiT (same inputs)", f2, (200, 200, 200)), ("sealed confirmation chunk (Phase 5)", f3, (170, 170, 170)), ("", f2, None),
                        (f"primitive: {r['family']} ({r.get('tag')})", f2, (255, 225, 130)), (f"object: {sysd['asset'][:28]} ({sysd['mass_kg']:.2f} kg)", f3, (205, 205, 205)), (f"tool: screwdriver, grasp g0 · low step 8 mm", f3, (205, 205, 205)), (f"window: 40 ticks from the pre-contact tick {t_acq}", f3, (205, 205, 205)), ("", f2, None),
                        ("window end: rotation from start · COM move", f2, (150, 200, 255)), (f"  simulator   {rot_true:5.0f}° · {dis_true:4.1f} cm", f2, (150, 200, 255)), (f"  ensemble    {e_rot:5.0f}°  (err {e_err:.0f}°, {e_perr:.1f} cm)", f2, (150, 200, 255))]
                rows += [(f"  DiT s{q + 1}      {rots[q]:5.0f}°  (err {errs[q]:.0f}°, {perr[q]:.1f} cm)", f2, (150, 200, 255)) for q in range(4)]
                rows += [(f"  DiT {N} samples: median err {np.median(errs):.0f}°, best {min(errs):.0f}°", f3, (150, 200, 255)), (f"  sample spread {spread:.0f}°", f3, (150, 200, 255)), ("", f2, None),
                         (f"tick {t} / {t_end} · 1.0× (sim time)", f3, (130, 130, 130)), ("robot and tool: recorded poses in every panel", f3, (130, 130, 130)), ("object: predicted pose (recorded commands,", f3, (130, 130, 130)), ("prediction from the pre-contact tick)", f3, (130, 130, 130))]
                for s_, ft, col in rows:
                    if s_:
                        d.text((x0, y), s_, font=ft, fill=col)
                    y += 25 if ft is f1 else (19 if ft is f2 else 16)
                b = np.asarray(can, np.uint8).tobytes()
                for _ in range(REP * (8 if t == t_end else 1)):
                    proc.stdin.write(b); n_frames += 1
            wb = np.full((CH, CW, 3), 255, np.uint8).tobytes()
            for _ in range(int(0.4 * FPS)):
                proc.stdin.write(wb); n_frames += 1
            man.append(dict(ctx=ctx_name, scene=si, traj=j, family=r["family"], tag=r.get("tag"), ticks=T, t_acq=t_acq, t_end=t_end, rot_true=rot_true, dis_true_cm=dis_true, ens=dict(rot=e_rot, err=e_err, pos_err_cm=e_perr), dit=dict(rot=rots, err=errs, pos_err_cm=perr, spread=spread))); print(man[-1], flush=True)
        finally:
            env.close()
    proc.stdin.close(); proc.wait(); tmp.replace(out); out.with_suffix(".json").write_text(json.dumps(dict(segments=man, rule="per family group (yawarc, tpivot, hpivot, push) the first n sealed-confirmation chunks in sha256 order with >= 20 post-navigation ticks", dit=a.dit, ens=a.ens, samples=a.samples, frames=n_frames, seconds=n_frames / FPS), indent=1)); print("done", n_frames / FPS, "s", flush=True)


if __name__ == "__main__":
    main()
