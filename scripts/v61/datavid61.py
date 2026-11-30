"""Phase 6.1 video 1 (EXECUTION_61 §9): overview of the COLLECTED data. Render-only (kinematic) replay of the logged per-tick states of the
branch stores (robot joints, object pose, held-tool pose exactly as simulated; nothing re-simulated) in a 3 x 3 mosaic of independent panels,
ACCELERATED 3x (one rendered frame per 0.1 s tick at 30 fps; labelled in every frame), 0.4 s white separators between roots.
Selection (fixed, not curated by outcome): training cells in a seeded random order (seed 61), one completed root per cell; per root up to
2 decisions x 4 sibling candidates (counterfactual branches from the same decision state, as the teacher simulated them). Panel p plays roots
p, p + 9, p + 18, ... until its duration is reached.
Sidebar (right of the scene): goal and current orientation of the object drawn as a cube in the object's body frame with six coloured faces
(+x red, -x orange, +y blue, -y green, +z white, -z yellow; Phases 2-3 convention), tool and grasp family, object, fixture kind, physics
(object friction, mass), task and goal, decision / branch, primitive family, measured outcome of the transition, simulated time.
Resumable: each panel is written in segments of 12 roots (results/phase_6_1/videos/data/panel<p>_seg<k>.mp4).
  P39_CTX=p55 ... PYTHONPATH=src python scripts/v61/datavid61.py panel --p 0 --minutes 30       (one unit per panel)
  python scripts/v61/datavid61.py stack --minutes 30   -> results/phase_6_1/videos/data_overview.mp4
  datavid61.py reel --n 100 --parts K --p <0..K-1>, then reelcat -> results/phase_6_1/videos/data_reel100.mp4 (one transition per cell)"""
import argparse, glob, json, os, random, subprocess, sys, time
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "scripts/v61"); sys.path.insert(0, "scripts/v5")
VW, VH, SB, FPS, SEP, SPEED = 640, 480, 300, 30, 12, 3
OUT = Path("results/phase_6_1/videos/data"); FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FACE = [((1, 0, 0), (204, 18, 26)), ((-1, 0, 0), (255, 115, 0)), ((0, 1, 0), (0, 69, 191)), ((0, -1, 0), (0, 158, 64)), ((0, 0, 1), (242, 242, 242)), ((0, 0, -1), (255, 214, 0))]
CAMV = np.array([0.55, -0.75, 0.55]); CAMV /= np.linalg.norm(CAMV)


def color_box(Rm, ext, size=120, title=""):
    """Object orientation as a body-frame box (hull extents, normalised) with six coloured faces, orthographic view from the scene camera side."""
    im = Image.new("RGB", (size, size), (245, 245, 245)); d = ImageDraw.Draw(im); e = np.asarray(ext, float); e = e / e.max() * 0.5
    up = np.array([0, 0, 1.0]); x = np.cross(up, CAMV); x /= np.linalg.norm(x); y = np.cross(CAMV, x); Rm = np.asarray(Rm, float); polys = []
    for n, col in FACE:
        n = np.asarray(n, float); nw = Rm @ n
        if nw @ CAMV <= 0:
            continue
        a = [i for i in range(3) if n[i] == 0]; c = n * e; pts = []
        for s1, s2 in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
            p = c.copy(); p[a[0]] = s1 * e[a[0]]; p[a[1]] = s2 * e[a[1]]; w = Rm @ p; pts.append((size / 2 + 0.75 * size * (w @ x), size / 2 - 0.75 * size * (w @ y)))
        polys.append((float((Rm @ c) @ CAMV), pts, col))
    for _, pts, col in sorted(polys):
        d.polygon(pts, fill=col, outline=(30, 30, 30))
    if title:
        d.text((4, 2), title, fill=(40, 40, 40), font=ImageFont.truetype(FONT, 12))
    return im


def wrap(d, text, x, y, font, col, W, step=16):
    line = ""
    for w in text.split(" "):
        c = (line + " " + w) if line else w
        if d.textlength(c, font=font) > W and line:
            d.text((x, y), line, font=font, fill=col); y += step; line = w
        else:
            line = c
    if line:
        d.text((x, y), line, font=font, fill=col); y += step
    return y


def roots_order(seed=61):
    """Fixed once and cached in OUT/order.json (collection keeps adding job directories; a resumed panel must see the same order)."""
    C = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"]; fo = OUT / "order.json"
    if fo.exists():
        return [(c, Path(j), int(r)) for c, j, r in json.loads(fo.read_text())], C
    out = _roots_order(C, seed); OUT.mkdir(parents=True, exist_ok=True); t = fo.with_suffix(".tmp"); t.write_text(json.dumps([(c, str(j), r) for c, j, r in out])); os.replace(t, fo)
    return out, C


def extend_order(passes=3, seed=61):
    """Append further passes (the k-th completed root of every cell, preferring a task not yet shown for that cell) to OUT/order.json. Existing
    indices are unchanged, so finished panel segments stay valid and no root is shown twice. Used when one root per cell does not fill --minutes."""
    C = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"]; fo = OUT / "order.json"; cur = json.loads(fo.read_text())
    cells = sorted(C); random.Random(seed).shuffle(cells); used = {(c, r) for c, _, r in cur}; tasks = {}
    for c, j, r in cur:
        tasks.setdefault(c, set()).add(Path(j).parent.name)
    have = max(1, max(sum(1 for x in cur if x[0] == c) for c in cells))
    for k in range(have, passes):
        for c in cells:
            cand = []
            for jd in sorted(glob.glob(f"results/phase_6_1/data/br/{c}/*/j*/index.json")):
                I = json.loads(Path(jd).read_text()); t = Path(jd).parent.parent.name
                for r in sorted(I["roots"], key=int):
                    if (c, int(r)) not in used and Path(f"results/phase_6_1/data/rec/{c}/{t}/T61/root_{int(r):03d}.json").exists():
                        cand.append((t in tasks.get(c, set()), c, str(Path(jd).parent), int(r))); break
            if cand:
                _, c1, j1, r1 = sorted(cand)[0]; cur.append((c1, j1, r1)); used.add((c1, r1)); tasks.setdefault(c1, set()).add(Path(j1).parent.name)
    t = fo.with_suffix(".tmp"); t.write_text(json.dumps(cur)); os.replace(t, fo); return len(cur)


def _roots_order(C, seed):
    cells = sorted(C); random.Random(seed).shuffle(cells); out = []
    for c in cells:
        for jd in sorted(glob.glob(f"results/phase_6_1/data/br/{c}/*/j*/index.json")):
            I = json.loads(Path(jd).read_text())
            if I["roots"]:
                r = sorted(I["roots"], key=int)[0]; out.append((c, Path(jd).parent, int(r))); break
    return out


def render_root(c, jd, r, C, fonts, writer, max_frames, pick=None, label=None, header="Collected data (privileged teacher)"):
    import mpc61 as X
    from opportunistic_play.common import wxyz_to_R
    M7 = X.M7; P5 = X.P5; P38 = X.P38; f1, f2 = fonts; cd = C[c]; task = jd.parent.name; I = json.loads((jd / "index.json").read_text()); k = I["roots"][str(r)]
    rf = Path(f"results/phase_6_1/data/rec/{c}/{task}/T61/root_{r:03d}.json")
    if not rf.exists():
        return 0
    Rj = json.loads(rf.read_text()); recs = json.loads((jd / f"rec_{k:05d}.json").read_text()); z = np.load(jd / f"sc_{k:05d}.npz"); sc = Rj["scene"]; v = Rj["phase61"]["variant"]
    split = json.loads(P38.P31.split_file().read_text()); M7.M52.GOAL["pivot_shift_m"] = M7.PIVOT57["base_m"]
    ns = type("A", (), dict(assets="docs/cross_effector_wm_6_1/ASSETS_61.json", system=cd["system"], grasp=cd["grasp"]))(); sysd, grasp = M7.load_system57(ns, split)
    args = argparse.Namespace(asset=sysd["asset"], tool=grasp["tool"], seed=5590, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    Cc = P5.Collector5(args, split, grasp, cd["system"]); X.apply_variant(Cc, v); M7.P39._cur["phys"] = Cc.phys5
    fx = [dict(name=f"fx{q}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for q, f_ in enumerate(sc["fixtures"])]
    start = np.asarray(Rj["start"]["com"][:2], float); fxc = np.asarray(sc["fixtures"][0]["center"][:2], float) if v["fixture"]["kind"] != "none" else start
    tgt = 0.5 * (start + fxc) if np.linalg.norm(fxc - start) < 0.35 else start; cam = ([tgt[0] + 0.32, tgt[1] - 0.52, 0.40], [tgt[0], tgt[1], 0.02])
    env = P38.make_rigid_env(Cc.a.tool, Cc.T_GT, grasp_width=Cc.grasp["width"], tool_collision="coacd", object_spec=Cc.spec, fixtures=fx, render=True, render_size=(VW, VH), cam=cam); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
    from mani_skill.utils.structs.pose import Pose
    ext = np.ptp(np.asarray(u.obj.hull.vertices), 0); q = Rj["goal"]["q_wxyz"]; Rg = wxyz_to_R(q).as_matrix(); gim = color_box(Rg, ext, 120, "goal"); n = 0
    by_d = {}
    for e in recs:
        if not (e.get("branch") or {}).get("perturb_of"):
            by_d.setdefault(int(e["decision"]), []).append(e)
    sel = pick(by_d) if callable(pick) else [e for e in recs if e["transition_id"] in pick] if pick else [e for d_ in sorted(by_d)[:2] for e in by_d[d_][:4]]; tool_nm = cd["tool"].split("_", 1)[1].replace("_", " "); obj_nm = cd["object"].replace("_", " ")[:30]; ph = v["physics"]
    try:
        for bi, e in enumerate(sel):
            t = e["traj"]; L = {kk: z[f"{t}/{kk}"] for kk in ("qpos", "cube_p", "cube_q", "tool_p", "tool_q")}; fc = bool(e.get("face_change")); th = float(e.get("theta_rel_deg") or 0)
            outc = "face change" if fc else (f"rotated {th:.0f} deg" if th >= 5 else "push / small motion")
            for i in range(len(L["qpos"])):
                if n >= max_frames:
                    return n
                u.agent.robot.set_qpos(torch.as_tensor(np.asarray(L["qpos"][i], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["cube_p"][i], np.float32))[None], torch.as_tensor(np.asarray(L["cube_q"][i], np.float32))[None]))
                u.tool.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["tool_p"][i], np.float32))[None], torch.as_tensor(np.asarray(L["tool_q"][i], np.float32))[None]))
                im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); can = Image.new("RGB", (VW + SB, VH), (250, 250, 250)); can.paste(Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)), (0, 0))
                d = ImageDraw.Draw(can); x0 = VW + 8; W = SB - 14; y = 6
                y = wrap(d, header, x0, y, f1, (20, 60, 120), W, 20); y = wrap(d, f"{SPEED}x real time (accelerated)", x0, y, f2, (170, 40, 40), W)
                can.paste(gim, (x0, y + 2)); can.paste(color_box(wxyz_to_R(L["cube_q"][i]).as_matrix(), ext, 120, "current"), (x0 + 140, y + 2)); y += 128
                for s, col in ((f"tool: {tool_nm}", (30, 30, 30)), (f"grasp: {grasp.get('family', '')} ({cd['grasp'].split(':')[1]})", (60, 60, 60)), (f"object: {obj_nm}", (30, 30, 30)),
                               (f"fixture: {v['fixture']['kind']}", (60, 60, 60)), (f"friction obj {ph['obj_mu']:.2f}, table {ph['table_mu']:.2f}; mass {Cc.phys5['obj']['mass']:.2f} kg", (60, 60, 60)),
                               (f"task: {task} (goal {Rj['goal']['kind']})", (30, 30, 30)), (f"decision {e['decision']}, branch {by_d[int(e['decision'])].index(e) + 1}: {e.get('family')}", (30, 30, 30)), (f"primitive outcome (measured): {outc}", (150, 60, 0) if fc else (30, 30, 30)),
                               (f"cell {c} - root {r}" + (f" - {label}" if label else ""), (120, 120, 120)), (f"sim {i / 10:.1f} s of this primitive", (120, 120, 120))):
                    y = wrap(d, s, x0, y, f2, col, W)
                writer.append_data(np.asarray(can)); n += 1
    finally:
        env.close()
    for _ in range(SEP):
        writer.append_data(np.full((VH, VW + SB, 3), 255, np.uint8)); n += 1
    return n


def panel(a):
    import imageio
    import mpc61 as X
    X.inject_grasps(); order, C = roots_order(); mine = order[a.p::9]; fonts = (ImageFont.truetype(FONT, 16), ImageFont.truetype(FONT, 12)); OUT.mkdir(parents=True, exist_ok=True)
    total = a.minutes * 60 * FPS; done = 0; seg = 0; idx = 0
    while done < total and idx < len(mine):
        f = OUT / f"panel{a.p}_seg{seg:03d}.mp4"; chunk = mine[idx:idx + 12]
        if f.exists():
            done += int(json.loads((OUT / f"panel{a.p}_seg{seg:03d}.json").read_text())["frames"]); idx += 12; seg += 1; continue
        tmp = str(f) + ".tmp.mp4"; w = imageio.get_writer(tmp, fps=FPS, codec="libx264", quality=8, macro_block_size=2, pixelformat="yuv420p"); n = 0
        for c, jd, r in chunk:
            try:
                n += render_root(c, jd, r, C, fonts, w, total - done - n)
            except Exception as ex:
                print("render error", c, r, repr(ex)[:200], flush=True)
            if done + n >= total:
                break
        w.close()
        if not os.path.exists(tmp):
            idx += 12; continue
        os.replace(tmp, f); (OUT / f"panel{a.p}_seg{seg:03d}.json").write_text(json.dumps(dict(frames=n, roots=[(c, r) for c, _, r in chunk]))); done += n; idx += 12; seg += 1
        print(time.strftime("%H:%M:%S"), "panel", a.p, "seg", seg, "frames", done, "/", total, flush=True)
    print("PANEL_DONE", a.p, done, flush=True)


def reel_order(n=100, seed=61, systems=None):
    """n distinct training cells (seeded random order, among cells with a finished root); per cell one random finished root (any task) and one
    random non-perturbation transition of it. Selection uses only the seed -- never the outcome."""
    C = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"]; rng = random.Random(seed); cells = sorted(c for c in C if not systems or C[c]["system"].startswith(tuple(systems.split(",")))); rng.shuffle(cells); out = []
    for c in cells:
        opts = []
        for jd in sorted(glob.glob(f"results/phase_6_1/data/br/{c}/*/j*/index.json")):
            I = json.loads(Path(jd).read_text()); t = Path(jd).parent.parent.name
            nrec = {int(x["root"]): x.get("n_rec", 0) for x in I.get("scenes", [])}  # roots that recorded 0 transitions have no store
            opts += [(Path(jd).parent, int(r)) for r in sorted(I["roots"], key=int) if nrec.get(int(r), 0) > 0 and Path(f"results/phase_6_1/data/rec/{c}/{t}/T61/root_{int(r):03d}.json").exists()]
        if opts:
            jd, r = rng.choice(opts); out.append((c, jd, r, rng.random()))
        if len(out) == n:
            break
    return out, C


def reel(a):
    """One transition from each of a.n distinct cells, concatenated (3x, 0.4 s white separators). Job a.p of a.parts renders items p, p+parts, ..."""
    import imageio
    import mpc61 as X
    X.inject_grasps(); D = OUT.parent / (a.name or "reel100"); D.mkdir(parents=True, exist_ok=True); fo = D / "order.json"; fonts = (ImageFont.truetype(FONT, 16), ImageFont.truetype(FONT, 12))
    if fo.exists():  # frozen selection (resume renders the same clips)
        C = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"]; order = [(c, Path(j), r, u) for c, j, r, u in json.loads(fo.read_text())]
    else:
        order, C = reel_order(a.n, systems=a.systems)
        if len(order) < a.n:
            sys.exit(f"only {len(order)} cells with a finished root; need {a.n}")
        tmp = str(fo) + ".tmp"; Path(tmp).write_text(json.dumps([(c, str(j), r, u) for c, j, r, u in order])); os.replace(tmp, fo)
    for i in range(a.p, len(order), a.parts):
        c, jd, r, u = order[i]; f = D / f"t{i:03d}.mp4"
        if f.exists():
            continue
        def pick(by_d, u=u):
            es = [e for d_ in sorted(by_d) for e in by_d[d_]]; return [es[int(u * len(es))]]
        tmp = str(f) + ".tmp.mp4"; w = imageio.get_writer(tmp, fps=FPS, codec="libx264", quality=8, macro_block_size=2, pixelformat="yuv420p")
        try:
            n = render_root(c, jd, r, C, fonts, w, 10 ** 6, pick=pick, label=f"clip {i + 1}/{len(order)}")
        finally:
            w.close()
        if n:
            os.replace(tmp, f)
        print(time.strftime("%H:%M:%S"), "reel", i, c, r, n, flush=True)


def reelcat(a):
    D = OUT.parent / (a.name or "reel100"); segs = sorted(D.glob("t[0-9][0-9][0-9].mp4")); lst = D / "list.txt"; lst.write_text("".join(f"file '{s.name}'\n" for s in segs))
    out = OUT.parent / f"data_{a.name or 'reel100'}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-threads", "2", str(out) + ".tmp.mp4"], check=True)
    os.replace(str(out) + ".tmp.mp4", out); print(out, len(segs), "clips")


def stack(a):
    for p in range(9):
        segs = sorted(OUT.glob(f"panel{p}_seg*.mp4")); lst = OUT / f"panel{p}.txt"; lst.write_text("".join(f"file '{s.name}'\n" for s in segs))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(OUT / f"panel{p}.mp4")], check=True)
    ins = sum([["-i", str(OUT / f"panel{p}.mp4")] for p in range(9)], []); lay = "|".join(f"{(p % 3)}*w0_{(p // 3)}*h0".replace("0*w0", "0").replace("0*h0", "0") for p in range(9))
    lay = "|".join(f"{['0', 'w0', 'w0+w1'][p % 3]}_{['0', 'h0', 'h0+h3'][p // 3]}" for p in range(9)); out = Path("results/phase_6_1/videos/data_overview.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + ins + ["-filter_complex", f"xstack=inputs=9:layout={lay}:fill=white", "-t", str(a.minutes * 60), "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-threads", "4", str(out) + ".tmp.mp4"], check=True)
    os.replace(str(out) + ".tmp.mp4", out); print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["panel", "stack", "reel", "reelcat"]); ap.add_argument("--p", type=int, default=0); ap.add_argument("--minutes", type=float, default=30)
    ap.add_argument("--n", type=int, default=100); ap.add_argument("--parts", type=int, default=1)
    ap.add_argument("--systems", default=None); ap.add_argument("--name", default=None); a = ap.parse_args()
    dict(panel=panel, stack=stack, reel=reel, reelcat=reelcat)[a.mode](a)
