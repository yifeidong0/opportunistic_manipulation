"""Phase 2.10b videos under the CLAUDE.md artifact video rules: exact kinematic replays of counted trial records (logged joint and object
states set tick by tick and rendered; nothing re-simulated), 0.6x real time (10 control ticks per simulated second -> 6 ticks per video second,
30 fps, each tick 5 frames), goal position as a ring rendered in the scene, goal orientation as a depth-tested wireframe of the object at the goal
pose, right-hand sidebar outside the viewport (goal and current orientation views, SO(3) geodesic and planar errors, positions, status, task,
object / tool / fixture status, goal type, trial and seed, simulated time vs playback), and an annotated style with simulated normal forces of the
held tool on the object (orange) and of the fixture on the object (green; N/A without a fixture) at their contact points plus a force timeline.
Multi-panel videos are synchronised: every panel of a slot shows the same simulated time span (the longest episode of the slot, at most the
declared display cap); an episode that ends earlier holds its final frame; slots are separated by 0.4 s of white on every panel at once.
  python scripts/v210b/video210b.py grid --spec spec.json --out out.mp4     (spec: {"rows": [[panel, ...], ...], "cap": 200, "title": "..."}, panel = {"rec": path, "manifest": name, "style": "clean"|"force", "label": "..."} or a list of such for consecutive slots)"""
import argparse, json, os, subprocess, sys
from pathlib import Path

import imageio
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
from opportunistic_play.reporting.mosaic import FONT, Thumb, project, short

D = Path("docs/cross_effector_wm_2_11"); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); FPS, REP, SEP = 30, 5, 12        # 30 fps, 5 frames per tick = 0.6x; 12 white frames = 0.4 s
VW, VH, SB, TL = 640, 480, 300, 110
_M = {}


def trial_of(man, tid):
    if man not in _M:
        M = json.loads((D / f"MANIFEST_210B_{man}.json").read_text()); _M[man] = ({t["id"]: t for c in M["cells"].values() for t in c["trials"]}, {t["id"]: (k, c) for k, c in M["cells"].items() for t in c["trials"]})
    return _M[man][0][tid], _M[man][1][tid]


def statuses(man, cell):
    k, c = cell
    if man == "official":
        return dict(obj="training object" if c["target"] == "train" else "held-out object", tool="training tool" if c["tool"] == "train" else "held-out tool", fix={"none": "no fixture", "id": "fixture (in-domain)", "ood": "fixture (OOD)"}[c["fixtures"]])
    if man == "p214":                                                            # Phase 2.14 manifest (cells carry role and fixture family)
        role = c.get("role", "primary"); FX = {"i": "straight wall", "ii": "low step", "iii": "turned wall"}
        return dict(obj=("training object" if role in ("primary", "ood_tool") else ("held-out object (unseen instance)" if role == "ood_object_instance" else "held-out object (unseen category)")), tool=("held-out tool (unseen category)" if role == "ood_tool" else "training tool"), fix=f"fixture ({FX.get(c.get('fixture'), c.get('fixture'))})")
    if man == "dev":
        o = c["status"] == "ood"; return dict(obj="development object" if o else "training object", tool="tool unseen by 2.10 WM" if o else "training tool", fix="no fixture" if c["fixtures"] == "none" else ("fixture (dev OOD)" if o else "fixture (training)"))
    return dict(obj="training object", tool="new tool B", fix="no fixture" if c["fixtures"] == "none" else "fixture (training)")


def cam_of(t):
    x, y = t["origin_xy"]; g = t.get("p_goal_xy") or t["origin_xy"]; cx, cy = 0.5 * (x + g[0]), 0.5 * (y + g[1]); return ([cx + 0.30, cy - 0.50, 0.42], [cx, cy, 0.02])


class Episode:
    def __init__(self, rec_path, man, style="clean", label="", cap=200, seed=0):
        self.cap = cap; self.seed = seed; self.r = json.loads(Path(rec_path).read_text()); self.t, cell = trial_of(man, self.r["id"]); self.st = statuses(man, cell); self.style = style; self.label = label; self.man = man
        self.n = len(self.r["log"]["q"])

    def open(self):
        from opportunistic_play.envs.cube_scene import make_env
        from opportunistic_play.objects import ObjectModel
        from opportunistic_play.planning.eval28 import object_spec
        t = self.t; spec = object_spec(TB, t["asset"]); o = ObjectModel.from_spec(spec); self.cam = cam_of(t); fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(t.get("boxes") or [])] or None
        gh = []
        if t.get("q_goal_xyzw") and t.get("p_goal_xy"):                       # the in-scene goal pose only where the position is scored too (repose); an orientation-only goal has no place on the table: sidebar only (user, 2026-11-05)
            Rg = R.from_quat(t["q_goal_xyzw"]); z = -Rg.apply(np.asarray(o.hull.vertices))[:, 2].min() + 0.0006; gh = [dict(q_xyzw=t["q_goal_xyzw"], p=[*t["goal_origin_xy"], z], color=[0.15, 0.9, 0.4, 1.0], emission=[0.1, 0.6, 0.25, 1.0])]
        mk = [dict(xy=t["p_goal_xy"])] if t.get("p_goal_xy") else None
        self.env = make_env(t["tool"], step=fx is not None, render=True, render_size=(VW, VH), cam=self.cam, object_spec=spec, fixtures=fx, markers=mk, ghosts=gh); u = self.env.unwrapped
        q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), np.r_[q0.as_quat()[3], q0.as_quat()[:3]], 0.0); self.env.reset(seed=1); self.u = u
        self.TH = Thumb(u.obj.hull, 130); self.gim = self.TH.draw(R.from_quat(t["q_goal_xyzw"]).as_matrix()) if t.get("q_goal_xyzw") else None

    def close(self):
        self.env.close()

    def frame(self, k, fonts):
        from mani_skill.utils.structs.pose import Pose
        from opportunistic_play.common import wxyz_to_R
        k = min(k, self.n - 1); L = self.r["log"]; u = self.u
        u.agent.robot.set_qpos(torch.as_tensor(np.asarray(L["qpos"][k], np.float32))[None]); u.cube.set_pose(Pose.create_from_pq(torch.as_tensor(np.asarray(L["p"][k], np.float32))[None], torch.as_tensor(np.asarray(L["q"][k], np.float32))[None]))
        im = self.env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); sim = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)); d = ImageDraw.Draw(sim)
        F = L["F"][k] if k < len(L["F"]) else {}
        if self.style == "force":
            for key, col, nm in (("robot", (255, 140, 30), "tool→object"), ("step", (40, 210, 90), "fixture→object")):     # simulated normal force ON the object at its contact point
                f = F.get(key)
                if f and f[0] > 0.5:
                    x = np.asarray(f[4:7]); v = np.asarray(f[1:4]); v = v / max(np.linalg.norm(v), 1e-9) * min(0.03 + 0.0015 * f[0], 0.12); a, b = np.asarray(project(x, self.cam, (VW, VH)), float), np.asarray(project(x + v, self.cam, (VW, VH)), float)
                    d.line([tuple(a), tuple(b)], fill=(0, 0, 0), width=9); d.line([tuple(a), tuple(b)], fill=col, width=6)
                    u = (b - a) / max(np.linalg.norm(b - a), 1e-6); nrm = np.array([-u[1], u[0]]); hd = [tuple(b + 14 * u), tuple(b + 9 * nrm), tuple(b - 9 * nrm)]; d.polygon(hd, fill=col, outline=(0, 0, 0))
                    d.ellipse([a[0] - 7, a[1] - 7, a[0] + 7, a[1] + 7], fill=col, outline=(0, 0, 0), width=2)
                    lab = f"{nm} {f[0]:.0f} N"; tx, ty = b + 16 * u + np.array([4, -8]); w_ = d.textlength(lab, font=fonts[1]); d.rectangle([tx - 3, ty - 2, tx + w_ + 3, ty + 15], fill=(20, 20, 20)); d.text((tx, ty), lab, font=fonts[1], fill=col)
        H = VH + (TL if self.style == "force" else 0); can = Image.new("RGB", (VW + SB, H), (18, 20, 24)); can.paste(sim, (0, 0)); dc = ImageDraw.Draw(can); f1, f2 = fonts; x0 = VW + 10; y = 6
        t = self.t; r = self.r; ok_now = r["success"] and r["t_success"] is not None and k >= r["t_success"]
        dc.text((x0, y), self.label[:34], font=f1, fill=(240, 240, 240)); y += 22
        dc.text((x0, y), "goal", font=f2, fill=(200, 200, 200)); dc.text((x0 + 150, y), "current", font=f2, fill=(200, 200, 200)); y += 16
        if self.gim is not None:
            can.paste(self.gim, (x0, y))
        else:
            dc.text((x0 + 8, y + 50), "orientation free", font=f2, fill=(140, 180, 255))
        can.paste(self.TH.draw(wxyz_to_R(L["q"][k]).as_matrix()), (x0 + 150, y)); y += 136
        eR, ep = L["eR"][k], L["ep"][k]; com = L["com"][k]
        lines = [(f"rotation error {eR:.0f}° (SO(3) geodesic)" if t.get("q_goal_xyzw") else "rotation: not scored", (230, 230, 230)),
                 (f"position error {100 * ep:.1f} cm" if t.get("p_goal_xy") else "position: not scored", (230, 230, 230)),
                 (f"goal xy ({100 * t['p_goal_xy'][0]:.0f}, {100 * t['p_goal_xy'][1]:.0f}) cm" if t.get("p_goal_xy") else "", (170, 170, 170)), (f"now  xy ({100 * com[0]:.0f}, {100 * com[1]:.0f}) cm", (170, 170, 170)),
                 ("tolerance 30° / 3 cm, 3 settled ticks", (150, 150, 150))]
        if self.style == "force":
            fr, fs = F.get("robot"), F.get("step"); lines += [(f"tool→object {fr[0]:.0f} N (simulated)" if fr else "tool→object 0 N (simulated)", (255, 160, 60)),
                                                             ((f"fixture→object {fs[0]:.0f} N (simulated)" if fs else "fixture→object 0 N (simulated)") if t.get("boxes") else "fixture→object N/A (no fixture)", (60, 220, 110))]
        cut = self.n - 1 > self.cap
        stx = (f"SUCCESS at tick {r['t_success']} (measured)" if ok_now else (f"FAILURE (measured, {self.n - 1} ticks; first {self.cap} shown)" if (cut and k >= self.cap) else ("FAILURE (measured)" if k >= self.n - 1 else "running")))
        lines += [(stx, (90, 220, 120) if "SUCC" in stx else ((240, 110, 90) if "FAIL" in stx else (220, 220, 220))),
                  (f"{t['family']} · {('turn about vertical' if t.get('stratum') == 'yaw' else 'support-face change') if t.get('stratum') else 'move'}{(' · ' + str(t['band_cm'][0]) + '-' + str(t['band_cm'][1]) + ' cm') if t.get('band_cm') else ''}", (220, 220, 220)),
                  (f"object: {short(t['asset'])}", (200, 200, 200)), (f"  {self.st['obj']}", (160, 160, 160)), (f"tool: {short(t['tool'])}", (200, 200, 200)), (f"  {self.st['tool']}", (160, 160, 160)), (self.st["fix"], (160, 160, 160)),
                  (f"trial {r['id']} · eval seed {self.seed}", (130, 130, 130)), (f"sim t = {k / 10:.1f} s (tick {k}) · playback 0.6×", (130, 130, 130))]
        for s, col in lines:
            if s:
                dc.text((x0, y), s, font=f2, fill=col); y += 17
        if self.style == "force":
            n = self.n; xs = lambda i: 40 + (VW - 60) * i / max(n - 1, 1); ys = lambda f: VH + TL - 18 - (TL - 30) * min(f, 90) / 90.0
            dc.line([(40, ys(45)), (VW - 20, ys(45))], fill=(90, 60, 60)); dc.text((VW - 150, ys(45) - 14), "45 N reflex", font=f2, fill=(150, 110, 110))
            for key, col in (("robot", (255, 140, 30)), ("step", (40, 210, 90))):
                P = [(xs(i), ys((L["F"][i].get(key) or [0])[0])) for i in range(0, min(k + 1, len(L["F"])))]
                if len(P) > 1:
                    dc.line(P, fill=col, width=2)
            dc.line([(xs(k), VH + 6), (xs(k), VH + TL - 14)], fill=(220, 220, 220)); dc.text((44, VH + 4), "simulated normal force on the object (N): tool orange, fixture green", font=f2, fill=(170, 170, 170))
        return can


def render_slot(eps, ticks, out, cols, title, fonts):
    """One synchronised slot, one simulator at a time (memory): every panel is rendered to its own segment of exactly `ticks` ticks (an episode that
    ends earlier holds its final frame) plus 0.4 s of white, all panels padded to the same size; ffmpeg stacks the segments into the grid."""
    Hm = VH + (TL if any(getattr(e, "style", "clean") == "force" for e in eps) else 0); W = VW + SB; segs = []
    for j, e in enumerate(eps):
        seg = f"{out}.p{j}.mp4"; segs.append(seg); e.open()
        try:
            wr = imageio.get_writer(seg, fps=FPS, codec="libx264", pixelformat="yuv420p", quality=8, macro_block_size=2)
            for k in range(ticks):
                can = Image.new("RGB", (W, Hm), (18, 20, 24)); can.paste(e.frame(k, fonts), (0, 0)); a = np.asarray(can)
                for _ in range(REP):
                    wr.append_data(a)
            white = np.full((Hm, W, 3), 255, np.uint8)
            for _ in range(SEP):
                wr.append_data(white)
            wr.close()
        finally:
            e.close()
    n = len(segs); rows = (n + cols - 1) // cols
    if n == 1:
        os.replace(segs[0], out); return
    lay = "|".join(f"{(i % cols) * W}_{(i // cols) * Hm}" for i in range(n)); ins = sum([["-i", x] for x in segs], [])
    if n < rows * cols:                                                        # fill the grid with dark panels
        ins += ["-f", "lavfi", "-i", f"color=c=0x121418:s={W}x{Hm}:r={FPS}"]; lay += "|" + "|".join(f"{(i % cols) * W}_{(i // cols) * Hm}" for i in range(n, rows * cols)); extra = rows * cols - n
        flt = f"[{n}:v]split={extra}" + "".join(f"[d{i}]" for i in range(extra)) + ";" + "".join(f"[{i}:v]" for i in range(n)) + "".join(f"[d{i}]" for i in range(extra)) + f"xstack=inputs={rows * cols}:layout={lay}:shortest=1[v]"
    else:
        flt = "".join(f"[{i}:v]" for i in range(n)) + f"xstack=inputs={n}:layout={lay}[v]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-threads", "2", *ins, "-filter_complex", flt, "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", "-preset", "veryfast", out], check=True)
    for x in segs:
        os.remove(x)


class Blank:
    """Panel without a qualifying episode (shortfall shown, never filled with a duplicate)."""
    def __init__(self, label, ref):
        self.label = label; self.n = 1; self.ref = ref; self.style = "clean"

    def open(self):
        pass

    def close(self):
        pass

    def frame(self, k, fonts):
        im = Image.new("RGB", (VW + SB, VH), (40, 42, 46)); ImageDraw.Draw(im).text((30, VH // 2 - 10), self.label, font=fonts[0], fill=(200, 200, 200)); return im


def grid(spec, out, only=None, concat_only=False):
    """spec rows of slots: spec['slots'] = [[panel, ...], ...] (each slot one row-major grid of panels), spec['cols'], spec['cap'] (display cap, ticks)."""
    f1 = ImageFont.truetype(FONT, 17); f2 = ImageFont.truetype(FONT, 13); fonts = (f1, f2); tmpd = Path(out).with_suffix(".parts"); tmpd.mkdir(parents=True, exist_ok=True); parts = []
    for si, slot in enumerate(spec["slots"]):
        part = tmpd / f"slot_{si:03d}.mp4"; parts.append(part)
        if part.exists() or concat_only or (only is not None and si != only):
            continue
        cap = int((spec.get("slot_caps") or [spec.get("cap", 200)] * len(spec["slots"]))[si])
        eps = [Episode(p["rec"], p["manifest"], p.get("style", "clean"), p.get("label", ""), cap) if p else Blank("no further qualifying episode", None) for p in slot]
        ticks = min(max(e.n for e in eps), cap + 1); tp = Path(str(part) + ".tmp.mp4"); render_slot(eps, ticks, str(tp), int(spec.get("cols", len(eps))), "", fonts); os.replace(tp, part)
        print("slot", si, ticks, flush=True)
    if only is not None:
        return
    lst = tmpd / "list.txt"; lst.write_text("".join(f"file '{p.name}'\n" for p in parts)); tmp = str(out) + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", tmp], check=True); os.replace(tmp, out); print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["grid", "concat"]); ap.add_argument("--spec", required=True); ap.add_argument("--out", required=True); ap.add_argument("--only", type=int, default=None); a = ap.parse_args()
    grid(json.loads(Path(a.spec).read_text()), a.out, a.only, a.mode == "concat")
