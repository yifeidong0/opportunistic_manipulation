"""Phase 6.1 video 3 (EXECUTION_61 §9): world-model (outcome DiT + PointNet) prediction error on HELD-OUT validation transitions (shard rows
with sha256(cell|task|root) % 32 == 7, the validation split of train61.py, never trained on). Selection (fixed): per outcome class (face change / other motion / refinement) the rows in sha256 order
of (cell, task, root, d, j), round-robin over classes. Each transition: render-only replay of the RECORDED per-tick trajectory (branch store),
with a blue wireframe ghost of the model's most likely settled pose (mode with the highest probability of 8 DDIM samples) placed from the
start; sidebar: six-coloured body-frame cubes of the predicted settled orientation and the current (simulated) one, primitive, tool, object,
fixture, predicted loss probability, and after the last tick the measured error (rotation deg, COM cm). 2 x 2 mosaic, 2x real time
(one frame per tick at 20 fps; labelled), 0.4 s white separators.
  P39_CTX=p55 ... PYTHONPATH=src python scripts/v61/wmvid61.py panel --p 0 --model results/phase_6_1/models/D61_L100 --minutes 10
  python scripts/v61/wmvid61.py stack  -> results/phase_6_1/videos/wm_error.mp4"""
import argparse, glob, hashlib, json, os, subprocess, sys, time
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "scripts/v61"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v57")
from datavid61 import FONT, SB, VH, VW, color_box, wrap

FPS = 20; SEP = 8; OUT = Path(os.environ.get("WMVID_OUT", "results/phase_6_1/videos/wm"))


def selection(n_per=400):
    """Fixed once: shards are frozen to OUT/shards_frozen (the periodic check rebuilds results/phase_6_1/shards, which would shift row indices)
    and the selection is cached in OUT/selection.json, so resumed panels render the same transitions."""
    fo = OUT / "selection.json"
    if fo.exists():
        return [tuple(x) for x in json.loads(fo.read_text())]
    fz = OUT / "shards_frozen"
    if not fz.exists():
        import shutil
        tmp = OUT / "shards_frozen.tmp"; shutil.rmtree(tmp, ignore_errors=True); shutil.copytree("results/phase_6_1/shards", tmp, copy_function=os.link); os.replace(tmp, fz)   # hard links: no extra disk; shard61 replaces files atomically, so frozen links keep the old content
    out = _selection(n_per, fz); t = fo.with_suffix(".tmp"); t.write_text(json.dumps(out)); os.replace(t, fo)
    return out


def _selection(n_per, fz):
    import pc55b as PC
    rows = {"face": [], "other": [], "refine": []}
    for f in sorted(glob.glob(f"{fz}/*.pt")):
        S = torch.load(f, weights_only=False)
        for i, y in enumerate(S["Y"]):
            if int(hashlib.sha256(f"{S['cell']}|{y['task']}|{y['root']}".encode()).hexdigest(), 16) % 32 != 7 or y["lost"] > 0.5:
                continue
            fc = PC.face_of(y["Re"]) != PC.face_of(y["R0"]); dc = 100 * float(np.linalg.norm(np.asarray(y["ce"]) - np.asarray(y["com0"])))
            ang = float(np.degrees(np.arccos(np.clip((np.trace(np.asarray(y["Re"]) @ np.asarray(y["R0"]).T) - 1) / 2, -1, 1))))
            c = "face" if fc else ("refine" if dc < 2 and ang < 10 else "other"); key = hashlib.sha256(f"{S['cell']}|{y['task']}|{y['root']}|{y['d']}|{y['j']}".encode()).hexdigest()
            rows[c].append((key, f, i))
    for c in rows:
        rows[c] = sorted(rows[c])[:n_per]
    out = []
    for k in range(n_per):
        for c in ("face", "other", "refine"):
            if k < len(rows[c]):
                out.append((c,) + rows[c][k][1:])
    return out


def render_one(cls, shard, i, model, B, T, ids, fonts, writer):
    import dit57 as D7
    import mpc61 as X
    from mani_skill.utils.structs.pose import Pose
    from opportunistic_play.common import wxyz_to_R
    M7 = X.M7; P5 = X.P5; P38 = X.P38; f1, f2 = fonts; S = torch.load(shard, weights_only=False); y = S["Y"][i]; cell = S["cell"]; cd = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"][cell]
    task = y["task"]; r = int(y["root"]); d = int(y["d"]); j = int(y["j"]); fixk = S["fix"][i] if S["fix"][i] != "none" else "rail10"
    x = torch.as_tensor(np.clip((S["X"][i:i + 1].astype(np.float32) - B["mu"]) / B["sd"], -8, 8), dtype=torch.float32)
    with torch.no_grad():
        z = model.geo(torch.tensor([ids["obj"][cd["system"]]]), torch.tensor([ids["grasp"][cd["grasp"]]]), torch.tensor([ids["fix"][fixk]]), T); xf = torch.cat([x, z], -1)
        pl = float(D7.p_lost(model.dit, xf)[0]); ys = D7.sample(model.dit, xf, 8, 10, 0); Yr = [dict(RF=np.asarray(y["RF"], float), R0=np.asarray(y["R0"], float), com0=np.asarray(y["com0"], float))]
        com, Rm = D7.decode_samples(ys, Yr, B["y_mu"], B["y_sd"]); P = D7.plan_dict(com, Rm, np.array([pl]))
    m = int(np.argmax(P["modes"]["prob"][0])); Rp = np.asarray(P["modes"]["R"][0][m], float); cp = np.asarray(P["modes"]["com"][0][m], float); pm = float(P["modes"]["prob"][0][m])
    er = float(np.degrees(np.arccos(np.clip((np.trace(Rp @ np.asarray(y["Re"]).T) - 1) / 2, -1, 1)))); ep = 100 * float(np.linalg.norm(cp[:2] - np.asarray(y["ce"])[:2]))
    jds = sorted(glob.glob(f"results/phase_6_1/data/br/{cell}/{task}/j*/index.json")); tid = f"r{r}d{d}b{j}"; e = None
    for ix in jds:
        I = json.loads(Path(ix).read_text())
        if str(r) in I["roots"]:
            k = I["roots"][str(r)]; recs = json.loads((Path(ix).parent / f"rec_{k:05d}.json").read_text()); e = next((q for q in recs if q["transition_id"] == tid), None)
            if e is not None:
                zz = np.load(Path(ix).parent / f"sc_{k:05d}.npz"); L = {kk: zz[f"{e['traj']}/{kk}"] for kk in ("qpos", "cube_p", "cube_q", "tool_p", "tool_q")}; break
    if e is None:
        return False
    rf = Path(f"results/phase_6_1/data/rec/{cell}/{task}/T61/root_{r:03d}.json"); Rj = json.loads(rf.read_text()); v = Rj["phase61"]["variant"]; sc = Rj["scene"]
    split = json.loads(P38.P31.split_file().read_text()); M7.M52.GOAL["pivot_shift_m"] = M7.PIVOT57["base_m"]; ns = type("A", (), dict(assets="docs/cross_effector_wm_6_1/ASSETS_61.json", system=cd["system"], grasp=cd["grasp"]))(); sysd, grasp = M7.load_system57(ns, split)
    args = argparse.Namespace(asset=sysd["asset"], tool=grasp["tool"], seed=5590, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(args, split, grasp, cd["system"]); X.apply_variant(C, v); M7.P39._cur["phys"] = C.phys5
    from opportunistic_play.objects import ObjectModel
    from scipy.spatial.transform import Rotation as Rot
    obj = ObjectModel.from_spec(C.spec); hull = np.asarray(obj.hull.vertices); com_b = np.asarray(json.loads((rf.parent / "manifest.json").read_text())["com_b"], float)
    Rpr = Rot.from_matrix(Rp); p0 = cp - Rpr.apply(com_b); gh = [dict(q_xyzw=Rpr.as_quat().tolist(), p=[float(p0[0]), float(p0[1]), float(p0[2])], color=[0.25, 0.5, 1.0, 1.0], emission=[0.12, 0.25, 0.75, 1.0])]
    fx = [dict(name=f"fx{q}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for q, f_ in enumerate(sc["fixtures"])]; c0 = np.asarray(y["com0"], float)[:2]; c1 = 0.5 * (c0 + np.asarray(y["ce"])[:2])
    cam = ([c1[0] + 0.30, c1[1] - 0.48, 0.38], [c1[0], c1[1], 0.02])
    env = P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(VW, VH), cam=cam, markers=[], ghosts=gh); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
    ext = np.ptp(hull, 0); pim = color_box(Rp, ext, 120, "predicted end"); n = len(L["qpos"]); name = dict(face="face change", other="other motion", refine="refinement (< 2 cm, < 10 deg)")[cls]
    try:
        for t in range(n):
            u.agent.robot.set_qpos(torch.as_tensor(np.asarray(L["qpos"][t], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["cube_p"][t], np.float32))[None], torch.as_tensor(np.asarray(L["cube_q"][t], np.float32))[None]))
            u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["tool_p"][t], np.float32))[None], torch.as_tensor(np.asarray(L["tool_q"][t], np.float32))[None]))
            im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); can = Image.new("RGB", (VW + SB, VH), (250, 250, 250)); can.paste(Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)), (0, 0))
            dr = ImageDraw.Draw(can); x0 = VW + 8; W = SB - 14; yy = 6; last = t == n - 1
            yy = wrap(dr, "World model prediction vs simulation", x0, yy, f1, (20, 60, 120), W, 20); yy = wrap(dr, "held-out transition; 2x real time (accelerated)", x0, yy, f2, (170, 40, 40), W)
            can.paste(pim, (x0, yy + 2)); can.paste(color_box(wxyz_to_R(L["cube_q"][t]).as_matrix(), ext, 120, "simulated now"), (x0 + 140, yy + 2)); yy += 128
            for s_, col in ((f"blue ghost = predicted settled pose (mode p = {pm:.2f})", (40, 80, 200)), (f"class: {name}", (150, 60, 0)), (f"primitive: {e.get('family')}", (30, 30, 30)),
                            (f"tool: {cd['tool'].split('_', 1)[1].replace('_', ' ')}; object: {cd['object'].replace('_', ' ')[:22]}", (30, 30, 30)), (f"fixture: {v['fixture']['kind']}; predicted P(lost) {pl:.2f}", (60, 60, 60)),
                            ((f"error after settling: {er:.0f} deg, {ep:.1f} cm" if last else "simulating..."), (200, 40, 40) if last else (90, 90, 90)), (f"sim {t / 10:.1f} s", (120, 120, 120))):
                yy = wrap(dr, s_, x0, yy, f2, col, W)
            for _ in range(1 if not last else 20):
                writer.append_data(np.asarray(can))
    finally:
        env.close()
    for _ in range(SEP):
        writer.append_data(np.full((VH, VW + SB, 3), 255, np.uint8))
    return True


class _Count:
    """Writer proxy that counts appended frames."""
    def __init__(self, w):
        self.w = w; self.n = 0

    def append_data(self, x):
        self.w.append_data(x); self.n += 1


def panel(a):
    """Resumable: written in segments of SEGN transitions (panel<p>_seg<k>.mp4 + .json); a relaunched panel (e.g. after a kill at the memory cap)
    skips finished segments. Stops once the panel holds --minutes of video."""
    import imageio
    import mpc61 as X
    import train61 as T61
    X.inject_grasps(); model, B = T61.load(a.model, "cpu"); T, ids = T61.tables("cpu"); sel = selection()[a.p::4]; fonts = (ImageFont.truetype(FONT, 16), ImageFont.truetype(FONT, 12)); OUT.mkdir(parents=True, exist_ok=True)
    t_max = a.minutes * 60 * FPS; done = 0; seg = 0; idx = 0; SEGN = 8
    while done < t_max and idx < len(sel):
        f = OUT / f"panel{a.p}_seg{seg:03d}.mp4"; fj = OUT / f"panel{a.p}_seg{seg:03d}.json"
        if f.exists() and fj.exists():
            done += int(json.loads(fj.read_text())["frames"]); idx += SEGN; seg += 1; continue
        tmp = str(f) + ".tmp.mp4"; w = imageio.get_writer(tmp, fps=FPS, codec="libx264", quality=8, macro_block_size=2, pixelformat="yuv420p"); cw = _Count(w); items = []
        for cls, sh, i in sel[idx:idx + SEGN]:
            try:
                render_one(cls, sh, i, model, B, T, ids, fonts, cw); items.append((cls, sh, i))
            except Exception as ex:
                print("render error", sh, i, repr(ex)[:200], flush=True)
            if done + cw.n >= t_max:
                break
        w.close()
        if cw.n == 0:
            idx += SEGN; continue
        os.replace(tmp, f); t = fj.with_suffix(".tmp"); t.write_text(json.dumps(dict(frames=cw.n, items=items))); os.replace(t, fj)
        done += cw.n; idx += SEGN; seg += 1; print(time.strftime("%H:%M:%S"), "panel", a.p, "seg", seg, "frames", done, "/", t_max, flush=True)
    print("PANEL_DONE", a.p, done, flush=True)


def stack(a):
    for p in range(4):
        segs = sorted(OUT.glob(f"panel{p}_seg*.mp4")); lst = OUT / f"panel{p}.txt"; lst.write_text("".join(f"file '{x.name}'\n" for x in segs))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(OUT / f"panel{p}.mp4")], check=True)
    ins = sum([["-i", str(OUT / f"panel{p}.mp4")] for p in range(4)], []); out = Path(os.environ.get("WMVID_FINAL", "results/phase_6_1/videos/wm_error.mp4"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + ins + ["-filter_complex", "xstack=inputs=4:layout=0_0|w0_0|0_h0|w0_h0:fill=white:shortest=1", "-t", str(a.minutes * 60), "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-threads", "4", str(out) + ".tmp.mp4"], check=True)
    os.replace(str(out) + ".tmp.mp4", out); print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["panel", "stack"]); ap.add_argument("--p", type=int, default=0); ap.add_argument("--model", default=None); ap.add_argument("--minutes", type=float, default=10); a = ap.parse_args()
    panel(a) if a.mode == "panel" else stack(a)
