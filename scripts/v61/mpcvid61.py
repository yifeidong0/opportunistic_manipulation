"""Phase 6.1 video 2 (EXECUTION_61 §9): MPC test-route trials of the periodic checks (default model, Ours 5.6 controller), render-only replay of
the logged per-tick states (root_XXXXX_log.npz written with --log), ACCELERATED 6x (one frame per 2 ticks of 0.1 s at 30 fps; labelled), 3 x 3 mosaic of independent panels, 0.4 s white
separators. Every trial of the listed check(s) is shown once, in a seeded random order (not curated by outcome); a trial is cut right after
the measured hold starts (success) or at its last tick (no idle footage after success, user rule). Goal ghost (green wireframe) and tabletop
marker inside the scene only for position-scored goals (CLAUDE.md); sidebar: goal and current orientation as six-coloured body-frame cubes,
suite (in-domain / unseen combination / OOD tool / OOD object / held-out physics), tool, grasp, object, fixture, task, decision, primitive,
measured result, simulated time.
  P39_CTX=p55 ... PYTHONPATH=src python scripts/v61/mpcvid61.py panel --p 0 --checks D61_L100,D61_c0
  python scripts/v61/mpcvid61.py stack   -> results/phase_6_1/videos/mpc_routes.mp4"""
import argparse, glob, json, os, random, subprocess, sys, time
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "scripts/v61")
from datavid61 import FONT, SB, SEP, VH, VW, FPS, color_box, wrap

FPS = int(os.environ.get("MPCVID_FPS", FPS)); SEP = round(0.4 * FPS); STRIDE = int(os.environ.get("MPCVID_STRIDE", "2")); SPEED = round(STRIDE * 0.1 * FPS, 2)   # one frame per STRIDE ticks of 0.1 s; MPCVID_FPS=10 MPCVID_STRIDE=1 -> 1.0x (CLAUDE.md video rule)
OUT = Path("results/phase_6_1/videos/mpc"); SUITE = dict(in_domain="in-domain", unseen_combination="unseen tool-object combination", ood_tool="out-of-domain tool", ood_object="out-of-domain object", heldout_physics="out-of-domain physics")


def trials(checks):
    T = []
    for ck in checks:
        for f in sorted(glob.glob(f"results/phase_6_1/checks/{ck}/*/*/*/W61/root_*.json")):
            if f.endswith("_goal.json") or Path(f).name.count("_") != 1:
                continue
            r = json.loads(Path(f).read_text())
            if r.get("status") == "DONE" and r.get("log") and (Path(f).parent / r["log"]).exists():
                T.append((ck, f))
    random.Random(61).shuffle(T); return T


def est_frames(f):
    """Frames render_trial writes for trial f (same cut rule: success -> 3 ticks after the hold starts), without rendering."""
    p = Path(f); r = json.loads(p.read_text()); ph = np.asarray(np.load(p.parent / r["log"], allow_pickle=True)["phase"]).astype(str); n_end = len(ph)
    hold = np.where(ph == "HOLD")[0]
    if len(hold) and r.get("success"):
        n_end = int(hold[0]) + 3
    return len(set(range(0, n_end, STRIDE)) | {n_end - 1}) - 1 + 15 + SEP


def assign(T, n=9):
    """Balanced panels (no blank panel, CLAUDE.md): longest trials first, each to the currently shortest panel; within a panel the seeded random
    order of trials() is kept. Cached in OUT/assign.json so relaunched panels render the same trials."""
    fo = OUT / "assign.json"
    if fo.exists():
        return [[tuple(x) for x in P] for P in json.loads(fo.read_text())]
    rank = {t: i for i, t in enumerate(T)}; L = sorted(T, key=lambda t: -est_frames(t[1])); P = [[] for _ in range(n)]; tot = [0] * n
    for t in L:
        k = min(range(n), key=lambda j: tot[j]); P[k].append(t); tot[k] += est_frames(t[1])
    P = [sorted(x, key=lambda t: rank[t]) for x in P]; OUT.mkdir(parents=True, exist_ok=True); tmp = fo.with_suffix(".tmp"); tmp.write_text(json.dumps(P)); os.replace(tmp, fo)
    print("panel frames", tot, flush=True); return P


def render_trial(ck, f, fonts, writer):
    import mpc61 as X
    from mani_skill.utils.structs.pose import Pose
    from opportunistic_play.common import wxyz_to_R
    M7 = X.M7; P5 = X.P5; P38 = X.P38; f1, f2 = fonts; p = Path(f); r = json.loads(p.read_text()); L = dict(np.load(p.parent / r["log"], allow_pickle=True)); v = r["phase61"]["variant"]
    suite = p.parents[3].name; cell = p.parents[2].name; task = p.parents[1].name; sysid = r["system57"]["id"]; gid = r["system57"]["grasp_id"]
    split = json.loads(P38.P31.split_file().read_text()); M7.M52.GOAL["pivot_shift_m"] = M7.PIVOT57["base_m"]
    ns = type("A", (), dict(assets="docs/cross_effector_wm_6_1/ASSETS_61.json", system=sysid, grasp=gid))(); sysd, grasp = M7.load_system57(ns, split)
    args = argparse.Namespace(asset=sysd["asset"], tool=grasp["tool"], seed=5590, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(args, split, grasp, sysid); X.apply_variant(C, v); M7.P39._cur["phys"] = C.phys5; sc = r["scene"]
    fx = [dict(name=f"fx{q}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for q, f_ in enumerate(sc["fixtures"])]
    q = r["goal"]["q_wxyz"]; Rg = wxyz_to_R(q); gxy = np.asarray(r["goal"]["xy"], float); sxy = np.asarray(r["start"]["com"][:2], float); full = bool(r["goal"].get("scored_pos"))
    from opportunistic_play.objects import ObjectModel
    obj = ObjectModel.from_spec(C.spec); hull = np.asarray(obj.hull.vertices); com_b = np.asarray(r.get("com_b") or json.loads((p.parent / "manifest.json").read_text())["com_b"], float); gh = []; mk = []
    if full:
        z = -Rg.apply(hull)[:, 2].min() + 0.0006; p0 = gxy - Rg.apply(com_b)[:2]; gh = [dict(q_xyzw=Rg.as_quat().tolist(), p=[float(p0[0]), float(p0[1]), float(z)], color=[0.15, 0.9, 0.4, 1.0], emission=[0.1, 0.6, 0.25, 1.0])]; mk = [dict(xy=gxy.tolist())]
    c = 0.5 * (sxy + gxy); cam = ([c[0] + 0.32, c[1] - 0.52, 0.40], [c[0], c[1], 0.02])
    env = P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(VW, VH), cam=cam, markers=mk, ghosts=gh); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
    ext = np.ptp(hull, 0); gim = color_box(Rg.as_matrix(), ext, 120, "goal"); ph = np.asarray(L["phase"]).astype(str); n_end = len(ph)
    hold = np.where(ph == "HOLD")[0]
    if len(hold) and r.get("success"):
        n_end = int(hold[0]) + 3
    res = "SUCCESS" if r.get("success") else ("LOST" if r.get("lost") else "goal not reached")
    tool_nm = grasp["tool"].split("_", 1)[1].replace("_", " "); obj_nm = sysd["asset"].replace("_", " ")[:30]
    try:
        for i in sorted(set(range(0, n_end, STRIDE)) | {n_end - 1}):
            u.agent.robot.set_qpos(torch.as_tensor(np.asarray(L["qpos"][i], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["cube_p"][i], np.float32))[None], torch.as_tensor(np.asarray(L["cube_q"][i], np.float32))[None]))
            u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["tool_p"][i], np.float32))[None], torch.as_tensor(np.asarray(L["tool_q"][i], np.float32))[None]))
            im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); can = Image.new("RGB", (VW + SB, VH), (250, 250, 250)); can.paste(Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)), (0, 0))
            d = ImageDraw.Draw(can); x0 = VW + 8; W = SB - 14; y = 6
            y = wrap(d, "Ours: skill-level world model (DiT + PointNet) + MPC", x0, y, f1, (20, 60, 120), W, 20); y = wrap(d, "real time (1.0x)" if SPEED == 1 else f"{SPEED}x real time (accelerated)", x0, y, f2, (170, 40, 40), W)
            can.paste(gim, (x0, y + 2)); can.paste(color_box(wxyz_to_R(L["cube_q"][i]).as_matrix(), ext, 120, "current"), (x0 + 140, y + 2)); y += 128
            last = i >= n_end - 1
            for s, col in ((f"test: {SUITE.get(suite, suite)}", (150, 60, 0)), (f"tool: {tool_nm} ({grasp.get('family', '')})", (30, 30, 30)), (f"object: {obj_nm}", (30, 30, 30)), (f"fixture: {v['fixture']['kind']}", (60, 60, 60)),
                           (f"task: {task} (goal {r['goal']['kind']})", (30, 30, 30)), (f"decision {int(L['decision'][i]) + 1}: {L['family'][i]} / {str(ph[i]).lower()}", (60, 60, 60)),
                           (f"result: {res}" if last else "running", (0, 140, 60) if last and r.get("success") else ((200, 40, 40) if last else (90, 90, 90))), (f"model {ck} - root {r['root']}", (120, 120, 120)), (f"sim {i / 10:.1f} s", (120, 120, 120))):
                y = wrap(d, s, x0, y, f2, col, W)
            for _ in range(1 if not last else 15):
                writer.append_data(np.asarray(can))
    finally:
        env.close()
    for _ in range(SEP):
        writer.append_data(np.full((VH, VW + SB, 3), 255, np.uint8))


def panel(a):
    import imageio
    import mpc61 as X
    X.inject_grasps(); T = assign(trials(a.checks.split(",")))[a.p]; fonts = (ImageFont.truetype(FONT, 16), ImageFont.truetype(FONT, 12)); OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"panel{a.p}.mp4"; tmp = str(out) + ".tmp.mp4"; w = imageio.get_writer(tmp, fps=FPS, codec="libx264", quality=8, macro_block_size=2, pixelformat="yuv420p")
    for ck, f in T:
        try:
            render_trial(ck, f, fonts, w)
        except Exception as ex:
            print("render error", f, repr(ex)[:200], flush=True)
    w.close(); os.replace(tmp, out); print("PANEL_DONE", a.p, len(T), flush=True)


def reel(a):
    """One sequential video of the trials of check a.checks in the order of a.trials (a json with "trials"); trials without a finished root or
    log are skipped and listed. -> results/phase_6_1/videos/mpc_<check>.mp4"""
    import imageio
    import mpc61 as X
    X.inject_grasps(); ck = a.checks.split(",")[0]; fonts = (ImageFont.truetype(FONT, 16), ImageFont.truetype(FONT, 12)); T = []
    for e in json.loads(Path(a.trials).read_text())["trials"]:
        f = Path(f"results/phase_6_1/checks/{ck}/{e['suite']}/{e['cell']}/{e['task']}/W61/root_{e['root']:03d}.json")
        r = json.loads(f.read_text()) if f.exists() else {}
        if r.get("status") == "DONE" and r.get("log") and (f.parent / r["log"]).exists():
            T.append(str(f))
        else:
            print("skip", f, r.get("status"), flush=True)
    out = Path(a.out) if getattr(a, "out", None) else Path(f"results/phase_6_1/videos/mpc_{ck}.mp4"); out.parent.mkdir(parents=True, exist_ok=True); tmp = str(out) + ".tmp.mp4"
    w = imageio.get_writer(tmp, fps=FPS, codec="libx264", quality=8, macro_block_size=2, pixelformat="yuv420p")
    for f in T:
        try:
            render_trial(ck, f, fonts, w); print("rendered", f, flush=True)
        except Exception as ex:
            print("render error", f, repr(ex)[:200], flush=True)
    w.close(); os.replace(tmp, out); print("REEL_DONE", out, len(T), flush=True)


def stack(a):
    ins = sum([["-i", str(OUT / f"panel{p}.mp4")] for p in range(9)], []); lay = "|".join(f"{['0', 'w0', 'w0+w1'][p % 3]}_{['0', 'h0', 'h0+h3'][p // 3]}" for p in range(9)); out = Path("results/phase_6_1/videos/mpc_routes.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + ins + ["-filter_complex", f"xstack=inputs=9:layout={lay}:fill=white:shortest=1", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-threads", "4", str(out) + ".tmp.mp4"], check=True)
    os.replace(str(out) + ".tmp.mp4", out); print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["panel", "stack", "reel"]); ap.add_argument("--p", type=int, default=0); ap.add_argument("--checks", default="D61_c0"); ap.add_argument("--trials", default=None); ap.add_argument("--out", default=None); a = ap.parse_args()
    dict(panel=panel, stack=stack, reel=reel)[a.mode](a)
