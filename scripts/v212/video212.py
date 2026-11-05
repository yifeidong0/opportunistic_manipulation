"""Phase 2.12 videos: exact kinematic replays of logged simulator branches (joint positions and object pose set tick by tick from the record and
rendered; nothing is re-simulated), one simulator at a time, panels stacked with ffmpeg. No goal marker or ghost: play has no task goal.
Sidebar outside the viewport: role / method, tool, object, fixture, record id, seed, original tick, the candidate's contact (object face touched,
push direction), the mode the atlas predicts, the realised mode (NO CONTACT stated), support face, peak force and the reason the branch ended.
Simulated contact forces on the object as labelled arrows (tool orange, fixture green, newtons).
  e1 --sid S   2 x 3 for one frozen state, selection frozen in DESIGN_212.json video_rules.e1: state card / source-tool branch with the highest settled
               tilt / the same candidate executed with the new tool / new-tool atlas top-1 for tip (else slide) among executed candidates / a seeded random
               executed new-tool candidate / the new-tool oracle best (largest settled tilt; privileged). 0.6x real time (6 ticks per video second);
               shorter panels hold their last frame.
  e2 --tool T --scene C [--seed 1]   2 x 2 of arms A / D / E / F on identical scenes, synchronised by charged simulator tick (every labelled branch, counter-
               factuals included, played back to back), full 4,000-tick budget uncut, 4x real time, mode timeline under each panel.
  python scripts/v212/video212.py e1 --sid Wrigley_banana_none_p0 --out results/phase_2_12/videos/e1_Wrigley_banana_none_p0.mp4"""
import argparse, json, os, subprocess, sys
from pathlib import Path

import imageio
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
from opportunistic_play.bench210b.atlas210b import mode_of
from opportunistic_play.reporting.mosaic import FONT, Thumb, project, short

D = json.load(open("results/phase_2_12/DESIGN_212.json")); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); RES = Path("results/phase_2_12")
VW, VH, SB, TLH = 520, 390, 250, 34; ST = {s["sid"]: s for s in D["states"]}; BUD = 4000
MCOL = {"tip": (230, 75, 60), "fixture": (40, 190, 90), "pivot": (160, 90, 210), "slide": (70, 130, 230), "none": (150, 150, 150), "no contact": (235, 235, 235)}
ARMS = (("A", "A · uniform"), ("D", "D · old library"), ("E", "E · atlas (H1)"), ("F", "F · shuffled atlas"))


def cam_for(origin, scale=1.0):
    x, y = origin; return ([x + 0.30 * scale, y - 0.50 * scale, 0.02 + 0.40 * scale], [x, y, 0.02])


def frame_cam(P, origin):
    """One camera for every panel of a scene: centred on the middle of all logged object positions, pulled back so all of them stay in view."""
    if not len(P):
        return dict(center=list(origin), scale=1.0)
    P = np.asarray(P)[:, :2]; lo, hi = P.min(0), P.max(0); c = 0.5 * (lo + hi); r = float(np.max(hi - lo)) / 2 + 0.08
    return dict(center=[float(c[0]), float(c[1])], scale=float(np.clip(r / 0.16, 1.0, 1.8)))


NAMES = {"Wrigley_Orbit_Mint_Variety_18_Count": "flat box (Wrigley)", "036_wood_block": "wood block (036)"}
nice = lambda a: NAMES.get(a.split(":")[-1], short(a))


def face_of(q):
    g = R.from_quat([q[1], q[2], q[3], q[0]]).inv().apply([0, 0, -1.0]); i = int(np.argmax(np.abs(g))); return f"{'+-'[int(g[i] < 0)]}{'xyz'[i]}"


def act_of(th):
    if not th:
        return "–"
    s = np.asarray(th.get("s", [0, 0, 0]), float); a = np.asarray(th.get("a", [0, 0, 0]), float); i = int(np.argmax(np.abs(s))); j = int(np.argmax(np.abs(a)))
    return f"touch {'+-'[int(s[i] < 0)]}{'xyz'[i]} face, push {'+-'[int(a[j] < 0)]}{'xyz'[j]}"


class Card:
    """Static panel: what the state is and what happened to its whole pool."""

    def __init__(self, lines):
        self.lines, self.n, self.segs = lines, 1, []

    def frame(self, k, fonts, W, H):
        im = Image.new("RGB", (W, H), (245, 245, 242)); d = ImageDraw.Draw(im); y = 12
        for s, big in self.lines:
            d.text((14, y), s, font=fonts[0] if big else fonts[1], fill=(25, 30, 35) if big else (60, 66, 72)); y += 24 if big else 18
        return im

    def close(self):
        pass


class Track:
    """One panel: segments [dict(arr, info, scene)] played back to back; reopens the scene when a segment comes from another one."""

    def __init__(self, asset, tool, title, segs, scenes, seed, timeline=None, n=None):
        self.asset, self.tool, self.title, self.segs, self.scenes, self.seed, self.timeline = asset, tool, title, segs, scenes, seed, timeline
        self.n = n or (sum(len(s["arr"]["qpos"]) for s in segs) if segs else 1); self.cur = None; self.env = None

    def open(self, key):
        from opportunistic_play.envs.cube_scene import make_env
        from opportunistic_play.planning.eval28 import object_spec
        self.close(); sc = self.scenes[key]; fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(sc["boxes"])] or None; self.cam = cam_for(sc["cam"]["center"], sc["cam"]["scale"])
        self.env = make_env(self.tool, step=fx is not None, render=True, render_size=(VW, VH), cam=self.cam, object_spec=object_spec(TB, self.asset), fixtures=fx); u = self.u = self.env.unwrapped
        q = sc["q_start"]; u.set_start(np.array([*sc["origin"], 0.03]), np.array([q[3], q[0], q[1], q[2]]), 0.0); self.env.reset(seed=1); self.TH = Thumb(u.obj.hull, 96); self.cur = key

    def close(self):
        if self.env is not None:
            self.env.close(); self.env = None

    def locate(self, k):
        for s in self.segs:
            if k < len(s["arr"]["qpos"]):
                return s, k
            k -= len(s["arr"]["qpos"])
        return self.segs[-1], len(self.segs[-1]["arr"]["qpos"]) - 1

    def frame(self, k, fonts, W, H):
        from mani_skill.utils.structs.pose import Pose
        f1, f2 = fonts; can = Image.new("RGB", (W, H), (18, 20, 24)); dc = ImageDraw.Draw(can)
        if not self.segs:
            dc.text((20, H // 2 - 30), self.title, font=f1, fill=(230, 230, 230)); dc.text((20, H // 2), "no executed candidate for this panel", font=f2, fill=(240, 160, 90)); return can
        s, j = self.locate(k); arr, info = s["arr"], s["info"]
        if self.cur != s["scene"]:
            self.open(s["scene"])
        u = self.u; u.agent.robot.set_qpos(torch.as_tensor(np.asarray(arr["qpos"][j], np.float32))[None])
        u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(arr["p"][j], np.float32))[None], torch.as_tensor(np.asarray(arr["q"][j], np.float32))[None]))
        im = self.env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); sim = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)); d = ImageDraw.Draw(sim); hi = False
        for key, col, nm in (("F_robot", (255, 140, 30), "tool"), ("F_step", (40, 210, 90), "fixture")):
            f = arr[key][j]
            if not np.isnan(f[0]) and f[0] > 0.5:
                hi = hi or (key == "F_robot" and f[0] > 45); x = np.asarray(f[4:7]); v = np.asarray(f[1:4]); v = v / max(np.linalg.norm(v), 1e-9) * min(0.03 + 0.0015 * f[0], 0.12)
                a, b = np.asarray(project(x, self.cam, (VW, VH)), float), np.asarray(project(x + v, self.cam, (VW, VH)), float); d.line([tuple(a), tuple(b)], fill=(0, 0, 0), width=8); d.line([tuple(a), tuple(b)], fill=col, width=5)
                d.ellipse([a[0] - 6, a[1] - 6, a[0] + 6, a[1] + 6], fill=col, outline=(0, 0, 0)); lab = f"{nm}→object {f[0]:.0f} N"; tx, ty = b + np.array([6, -8]); w_ = d.textlength(lab, font=f2)
                d.rectangle([tx - 3, ty - 2, tx + w_ + 3, ty + 16], fill=(20, 20, 20)); d.text((tx, ty), lab, font=f2, fill=col)
        d.text((8, VH - 22), "simulated contact forces on the object", font=f2, fill=(235, 235, 235), stroke_width=2, stroke_fill=(0, 0, 0))
        can.paste(sim, (0, 0)); x0 = VW + 8; y = 6; dc.text((x0, y), self.title, font=f1, fill=(245, 245, 245)); y += 26
        can.paste(self.TH.draw(R.from_quat([arr["q"][j][1], arr["q"][j][2], arr["q"][j][3], arr["q"][j][0]]).as_matrix()), (x0 + SB - 110, y)); dc.text((x0, y + 4), "object now", font=f2, fill=(170, 170, 170)); dc.text((x0, y + 24), f"support face {face_of(arr['q'][j])}", font=f2, fill=(210, 210, 210))
        y += 102; acc = self.timeline is not None; done = acc or j >= len(arr["qpos"]) - 1; real = info.get("mode") if done else "…"     # accelerated play replays name each branch's outcome from its start
        L = [(f"tool: {short(self.tool)}", (210, 210, 210)), (f"object: {nice(self.asset)}", (210, 210, 210)), (info.get("fixture", ""), (170, 170, 170)), (info.get("id", ""), (150, 150, 150)), (f"seed {self.seed}", (150, 150, 150)), (f"original tick {info.get('t0', 0) + j}", (150, 150, 150)),
             (info.get("act", ""), (200, 200, 200)), (f"atlas: {info.get('pred') or '–'}", (200, 200, 200)), (info.get("rank", ""), (170, 170, 170)), (info.get("rank2", ""), (170, 170, 170))]
        L += [(("branch outcome: " if acc else "realised: ") + ("NO CONTACT" if real == "no contact" else real), (240, 110, 90) if done and real == "no contact" else ((90, 225, 120) if done and real in ("tip", "fixture", "pivot") else (235, 235, 235)))]
        L += [(f"peak force {info.get('peak', 0):.0f} N" + ("  · now > 45 N" if hi else ""), (255, 160, 60) if hi else (170, 170, 170)), (info.get("note", ""), (150, 150, 150)), (info.get("note2", ""), (150, 150, 150))]
        for t, col in L:
            if t:
                dc.text((x0, y), t, font=f2, fill=col); y += 18
        if self.timeline is not None:                                            # mode of every branch along the charged-tick budget; cursor = now
            y0 = VH + 6; x1, x2 = 10, W - 10; sc = (x2 - x1) / BUD; tk = info.get("t0", 0) + j
            for t0, ln, m in self.timeline:
                dc.rectangle([x1 + t0 * sc, y0, x1 + (t0 + ln) * sc, y0 + 14], fill=MCOL.get(m, (120, 120, 120)))
            dc.line([(x1 + tk * sc, y0 - 3), (x1 + tk * sc, y0 + 17)], fill=(255, 255, 255), width=3); dc.text((x1, y0 + 15), f"tick {tk:,} / {BUD:,}", font=f2, fill=(170, 170, 170)); lx = x1 + 150
            for m in ("tip", "fixture", "pivot", "slide", "none", "no contact"):
                dc.rectangle([lx, y0 + 19, lx + 10, y0 + 29], fill=MCOL[m]); dc.text((lx + 13, y0 + 15), m, font=f2, fill=(170, 170, 170)); lx += 22 + int(dc.textlength(m, font=f2))
        return can


def e1_tracks(sid):
    st = ST[sid]; e = RES / "e1" / sid; P = json.loads((e / "pool.json").read_text()); modes = P["modes"]; pa = np.asarray(P["p_atlas"]); th = P["thetas"]
    Bb = json.loads((e / "branches_B.json").read_text()); Bz = np.load(e / "traj_B.npz"); Sb = json.loads((e / "branches_S.json").read_text()); Sz = np.load(e / "traj_S.npz")
    assert Bb.get("complete") and Sb.get("complete"), f"{sid}: branch files incomplete"
    exB = {b["j"]: b for b in Bb["branches"] if b["stage"] == "executed"}; exS = {b["j"]: b for b in Sb["branches"] if b["stage"] == "executed"}
    tgt = "tip" if exB and max(pa[j][modes.index("tip")] for j in exB) > 0 else "slide"; ti = modes.index(tgt); order = sorted(exB, key=lambda j: -pa[j][ti]); rank = {j: i + 1 for i, j in enumerate(order)}
    fixture = "fixture: one wall" if st["boxes"] else "fixture: none"; scenes = {0: dict(boxes=st["boxes"], origin=st["origin_xy"], q_start=st["q_start_xyzw"])}; Ps = []

    def seg(z, b, role, src):
        j = b["j"]; arr = dict(qpos=z[f"{j}/qpos"], p=z[f"{j}/p"], q=z[f"{j}/q"], F_robot=z[f"{j}/F_robot"], F_step=z[f"{j}/F_step"]); Ps.extend(arr["p"])
        info = dict(id=f"candidate {j} of 150", fixture=fixture, act=act_of(th[j]), pred=(f"{modes[int(np.argmax(pa[j]))]}, p(tip) {pa[j][modes.index('tip')]:.2f}" if role == "B" else None), mode=b["mode"], peak=b["peak_force"],
                    rank=src, rank2=(f"{tgt} rank {rank[j]}/{len(exB)} executed" if role == "B" else ""), note=f"tilt settled {b['tilt_settled']:.0f}°, peak {b['tilt_peak']:.0f}°", note2=(f"ended: {b['reason']}"[:30] if b.get("reason") else ""))
        return [dict(arr=arr, info=info, scene=0)]
    js = max(exS, key=lambda j: (exS[j]["tilt_settled"], exS[j]["tilt_peak"])) if exS else None
    jr = sorted(exB)[int(np.random.default_rng(st["seed"]).integers(len(exB)))] if exB else None; jt = order[0] if order else None
    jo = max(exB, key=lambda j: (exB[j]["tilt_settled"], exB[j]["tilt_peak"])) if exB else None
    base = dict(asset=st["asset"], scenes=scenes, seed=st["seed"]); cnt = lambda ex, m: sum(b["mode"] == m for b in ex.values())
    segs = dict(S=seg(Sz, exS[js], "S", "best settled tilt of S") if js is not None else [], M=seg(Bz, exB[js], "B", "S's best, mapped to B") if js in exB else [],
                T=seg(Bz, exB[jt], "B", f"atlas top-1 ({tgt})") if jt is not None else [], R=seg(Bz, exB[jr], "B", "seeded random") if jr is not None else [], O=seg(Bz, exB[jo], "B", "oracle best") if jo is not None else [])
    scenes[0]["cam"] = frame_cam(Ps, st["origin_xy"])
    card = Card([("Frozen state " + sid, True), (f"object {nice(st['asset'])}, resting pose {st['pose']}", False), (fixture, False), (f"new tool B: {short(st['tool_b'])} · source tool S: {short(st['tool_s'])}", False), ("", False),
                 ("One pool of 150 candidate contacts, each run", False), ("from the identical saved state with each tool.", False), ("", False)]
                + [(f"{nm}: {len(ex)} executed — tip {cnt(ex, 'tip')}, fixture {cnt(ex, 'fixture')}, pivot {cnt(ex, 'pivot')}, slide {cnt(ex, 'slide')}, no contact {cnt(ex, 'no contact')}", False) for nm, ex in (("S", exS), ("B", exB))]
                + [("", False), ("Panels (rule frozen before outcomes):", True), ("top: S best settled tilt | same candidate with B", False), (f"bottom: B atlas top-1 for {tgt} | B random | B oracle best", False),
                   ("oracle = privileged: best outcome found by", False), ("executing every candidate in the simulator", False), ("orange arrow: tool force; green: fixture force", False), ("0.6x real time", False)])
    tr = [card, Track(tool=st["tool_s"], title="S: source tool, best tilt", segs=segs["S"], **base), Track(tool=st["tool_b"], title="B: same candidate", segs=segs["M"], **base),
          Track(tool=st["tool_b"], title=f"B: atlas top {tgt} pick", segs=segs["T"], **base), Track(tool=st["tool_b"], title="B: random candidate", segs=segs["R"], **base),
          Track(tool=st["tool_b"], title="B: oracle (privileged)", segs=segs["O"], **base)]
    return tr, dict(sid=sid, target=tgt, source=js, mapped=js if js in exB else None, atlas_top=jt, random=jr, oracle=jo, modes={k: (exS[v]["mode"] if k == "source" else exB[v]["mode"]) for k, v in (("source", js), ("mapped", js), ("atlas_top", jt), ("random", jr), ("oracle", jo)) if v is not None and (v in exS if k == "source" else v in exB)})


def e2_tracks(tool, scene, seed):
    tr = []; spec = next(x for x in D["sessions"] if x["tool"] == tool and x["scene"] == scene); sel = {}
    for arm, name in ARMS:
        d = RES / "e2" / arm / tool.split(":")[1] / scene / f"s{seed}" / "ds"; I = json.loads((d / "index.json").read_text()); segs = []; cum = 0; scenes = {}; tl = []
        for i, sc in enumerate(I["scenes"]):
            if cum >= BUD:
                break
            scenes[i] = dict(boxes=sc["fixtures"], origin=sc["xy"], q_start=sc["q_start_xyzw"]); fx = "fixture: one wall" if sc["fixtures"] else "fixture: none"
            if not (d / f"ticks_{i:05d}.npz").exists():
                continue
            Rr = json.loads((d / f"rec_{i:05d}.json").read_text()); z = np.load(d / f"ticks_{i:05d}.npz")
            for r in Rr:
                k = r.get("tick_key"); e = r["effect"]; t = e["ticks"] + e.get("settle_ticks", 0)
                if cum + t > BUD:
                    cum = BUD; break
                if k is None or f"{k}/qpos" not in z.files:
                    cum += t; continue
                arr = dict(qpos=z[f"{k}/qpos"], p=z[f"{k}/p"], q=z[f"{k}/q"], F_robot=z[f"{k}/Fr"], F_step=z[f"{k}/Fs"]); mode = mode_of(r["graph"], e) if e["contact"] > 0 else "no contact"
                at = r.get("atlas") or {}; segs.append(dict(arr=arr, info=dict(id=f"scene {i}, decision {r.get('decision')}" + (" (continued)" if r.get("chosen") else " (branch)"), fixture=fx, t0=cum, act=act_of(r.get("theta")),
                                                                                  pred=at.get("intended"), rank=f"proposed by: {r.get('source')}", mode=mode, peak=e["force"], note=f"settled tilt {e['tilt_settled']:.0f}°"), scene=i))
                tl.append((cum, len(arr["qpos"]), mode)); cum += len(arr["qpos"])
        sel[arm] = dict(dir=str(d), branches=len(segs), ticks=cum)
        tr.append(Track(asset=spec["asset"], tool=tool, title=name, segs=segs, scenes=scenes, seed=seed, timeline=tl, n=max(cum, 1)))
    for i in {k for t in tr for k in t.scenes}:                               # the same camera for scene i in all four panels
        cam = frame_cam([p for t in tr for sg in t.segs if sg["scene"] == i for p in sg["arr"]["p"]], next(t.scenes[i]["origin"] for t in tr if i in t.scenes))
        for t in tr:
            if i in t.scenes:
                t.scenes[i]["cam"] = cam
    return tr, sel


def render(tracks, out, cols, step, fps, rep, H):
    """Each panel to its own file (one simulator at a time; resumable per panel), all the same length (a shorter panel holds its last frame), then an ffmpeg grid."""
    f1 = ImageFont.truetype(FONT, 18); f2 = ImageFont.truetype(FONT, 14); W = VW + SB; n = max(t.n for t in tracks); parts = []
    for i, t in enumerate(tracks):
        seg = f"{out}.p{i}.mp4"; parts.append(seg)
        if Path(seg).exists():
            continue
        try:
            wr = imageio.get_writer(seg + ".tmp.mp4", fps=fps, codec="libx264", pixelformat="yuv420p", quality=7, macro_block_size=2); last = None
            for k in range(0, n, step):
                kk = min(k, t.n - 1)
                if last is None or kk != last[0]:
                    last = (kk, np.asarray(t.frame(kk, (f1, f2), W, H)))
                for _ in range(rep):
                    wr.append_data(last[1])
            last = np.asarray(t.frame(t.n - 1, (f1, f2), W, H))                   # hold every panel's final frame (outcome visible) for 1.5 s
            for _ in range(int(1.5 * fps)):
                wr.append_data(last)
            wr.close(); os.replace(seg + ".tmp.mp4", seg)
        finally:
            t.close()
    lay = "|".join(f"{(i % cols) * W}_{(i // cols) * H}" for i in range(len(parts))); ins = sum([["-i", s] for s in parts], [])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-threads", "2", *ins, "-filter_complex", "".join(f"[{i}:v]" for i in range(len(parts))) + f"xstack=inputs={len(parts)}:layout={lay}[v]", "-map", "[v]",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "25", "-preset", "veryfast", "-movflags", "+faststart", out + ".tmp.mp4"], check=True)
    os.replace(out + ".tmp.mp4", out)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "2", "-i", out, "-frames:v", "1", "-vf", "scale=1100:-2", out[:-4] + ".jpg"], check=False)
    for s in parts:
        os.remove(s)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["e1", "e2"]); ap.add_argument("--sid"); ap.add_argument("--tool"); ap.add_argument("--scene"); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--out", required=True); a = ap.parse_args()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    if Path(a.out).exists():
        return
    if a.mode == "e1":
        tr, sel = e1_tracks(a.sid); render(tr, a.out, 3, 1, 30, 5, VH)                                                       # 0.6x: tick = 0.1 s simulated, shown 5 frames at 30 fps
    else:
        tr, sel = e2_tracks(a.tool, a.scene, a.seed); render(tr, a.out, 2, 2, 20, 1, VH + TLH + 8)                            # 4x: 2 ticks per frame at 20 fps
    tmp = a.out + ".json.tmp"; Path(tmp).write_text(json.dumps(sel)); os.replace(tmp, a.out + ".json")


if __name__ == "__main__":
    main()
