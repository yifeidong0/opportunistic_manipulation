"""3 x 3 qualitative mosaic: six training panels and three test panels, each 20 real closed-loop episodes (15 successes, then 5 failures) separated by 0.4 s of full-panel white.
Every panel shows the recorded simulator view, a goal thumbnail and a current thumbnail drawn from the object's collision geometry at the logged poses (no extra physics), and a caption that changes with each episode.
Selection is deterministic and reads only success flags and identities; a panel short of its quota stays visibly incomplete, it is never filled with invented or relabelled clips."""
from __future__ import annotations

import glob, json, subprocess
from pathlib import Path

import imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from opportunistic_play.common import wxyz_to_R

FPS = 15
CLIP_S = 6.0
WHITE_F = 6                                                               # 0.4 s at 15 fps
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
AXIS_RGB = np.array([[214, 60, 50], [235, 150, 40], [60, 160, 80], [50, 110, 210], [235, 235, 235], [230, 210, 60]], float)


def goal_label(g):
    return dict(yaw90="yaw 90°", yaw180="yaw 180°", reorient="reorient").get(g, g)


def short(n):
    n = n.replace("ycb_", "").replace("ycb:", "")
    p = n.split("_")
    if p[0].isdigit() or (p[0][:3].isdigit() and "-" in p[0]):
        p = p[1:]
    return " ".join(p).lower()[:26]


class Thumb:
    """Flat-shaded object thumbnail at a logged orientation. Same view, scale rule and colour convention for goal and current: facets coloured by the dominant body axis of their normal."""

    def __init__(self, hull, size):
        self.size = size; c = np.asarray(hull.bounds).mean(0); self.T = np.asarray(hull.triangles) - c; N = np.asarray(hull.face_normals); self.N = N; k = np.abs(N).argmax(1); s = (N[np.arange(len(N)), k] > 0).astype(int); self.rgb = AXIS_RGB[2 * k + s]; self.r = float(np.linalg.norm(self.T.reshape(-1, 3), axis=1).max())
        az, el = np.radians(35), np.radians(25); self.V = np.array([[np.cos(az), np.sin(az), 0], [-np.sin(az) * np.sin(el), np.cos(az) * np.sin(el), np.cos(el)], [-np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), -np.sin(el)]])          # right, up, into the screen

    def draw(self, Rm, bg=(245, 245, 242)):
        S = self.size; im = Image.new("RGB", (S, S), bg); d = ImageDraw.Draw(im); P = self.T @ Rm.T @ self.V.T; n = self.N @ Rm.T @ self.V.T; vis = n[:, 2] < 0; sc = 0.45 * S / self.r; o = np.argsort(-P[:, :, 2].mean(1)); li = np.array([0.3, 0.5, -0.8]); li /= np.linalg.norm(li)
        for i in o:
            if vis[i]:
                x = (S / 2 + sc * P[i, :, 0]).tolist(); y = (S / 2 - sc * P[i, :, 1]).tolist(); c = self.rgb[i] * (0.55 + 0.45 * max(0.0, float(n[i] @ li))); d.polygon(list(zip(x, y)), fill=tuple(int(v) for v in c))
        return im


def panel_frame(frame, caption, status, th, tick, goal_im, cur_im, W, H, font, small, ok):
    """Simulator view left, goal above current on the right, caption across the top. All inside the panel."""
    bar = int(0.1 * H); col = int(0.28 * W); im = Image.new("RGB", (W, H), (18, 20, 24)); s = Image.fromarray(frame); sw, sh = W - col, H - bar; f = min(sw / s.width, sh / s.height); s = s.resize((int(s.width * f), int(s.height * f)), Image.BILINEAR); im.paste(s, ((sw - s.width) // 2, bar + (sh - s.height) // 2)); d = ImageDraw.Draw(im); d.text((10, 6), caption, font=font, fill=(245, 245, 245)); d.text((10, bar // 2 + 6), status, font=small, fill=(120, 225, 150) if ok else (255, 150, 130))
    th_h = (H - bar - 6) // 2 - 28; t = min(col - 10, th_h); x = W - col + (col - t) // 2; y = bar + 2
    for lab, g in (("goal", goal_im), ("current", cur_im)):
        d.text((x, y), lab, font=small, fill=(225, 225, 225)); y += 22; im.paste(g.resize((t, t)), (x, y)); y += t + 4
    return np.asarray(im)


def eligible(root, kind, split_objects=None):
    """Every valid trial of a run that has a video. root/<object>/<tool>/eval.json or root/<group>/<object>/<tool>/eval.json."""
    out = []
    for f in sorted(glob.glob(f"{root}/*/*/eval.json") + glob.glob(f"{root}/*/*/*/eval.json")):
        o, e = f.split("/")[-3:-1]
        for t in json.loads(Path(f).read_text())["trials"]:
            if t.get("video") and Path(t["video"]).exists() and not t["invalid_start"]:
                out.append(dict(file=f, trial=t["trial"], obj=o, tool=e, goal=t["goal"], ok=bool(t["success30"]), kind=kind, reason=t.get("reason"), t_success=t.get("t_success30"), k=t["k"], seed_id=f"{o}/{e}/{t['goal']}/{t['k']}", video=t["video"]))
    return out


def select(pool, panels, per=(15, 5)):
    """Greedy, deterministic: each panel takes the unused episode whose object, tool and goal it has used least, walking the pool in a fixed order. Successes first, then failures."""
    used = set(); res = []
    for pn in panels:
        C = sorted([x for x in pool if x["kind"] == pn["kind"] and (pn.get("objects") is None or x["obj"] in pn["objects"])], key=lambda x: x["seed_id"]); chosen = []
        for want, q in ((True, per[0]), (False, per[1])):
            for _ in range(q):
                S = [x for x in C if x["ok"] == want and x["seed_id"] not in used]
                if not S:
                    break
                cnt = lambda key, v: sum(1 for c in chosen if c[key] == v); b = min(S, key=lambda x: (2 * cnt("obj", x["obj"]) + cnt("tool", x["tool"]) + cnt("goal", x["goal"]), x["seed_id"])); chosen.append(b); used.add(b["seed_id"])
        res.append(dict(pn, clips=chosen, short=per[0] + per[1] - len(chosen)))
    return res


ROBOT_C, STEP_C = (255, 120, 30), (40, 220, 120)


def project(X, cam, size, fov=0.85):
    """World point to pixel for the look-at render camera of the scene (vertical field of view in radians)."""
    e = np.asarray(cam[0], float); f = np.asarray(cam[1], float) - e; f /= np.linalg.norm(f); l = np.cross([0, 0, 1.0], f); l /= np.linalg.norm(l); u = np.cross(f, l); d = np.asarray(X, float) - e; w, h = size; k = (h / 2) / np.tan(fov / 2); z = d @ f
    return np.array([w / 2 - k * (d @ l) / z, h / 2 - k * (d @ u) / z])


def force_overlay(frame, forces, cam, font, s=2, env_label="step on object"):
    """Measured normal force on the object: arrow ending at the contact point, pointing into the object, labelled in newtons. Robot in orange, fixture in green, nothing without contact. Arrow length grows with the square root of force so light contacts stay visible."""
    im = Image.fromarray(frame); size = im.size; im = im.resize((size[0] * s, size[1] * s), Image.BILINEAR); d = ImageDraw.Draw(im)
    for rec, col, lab in zip(forces or [None, None], (ROBOT_C, STEP_C), ("robot", "step")):
        if rec is None:
            continue
        v = np.array(rec[:3]); x = np.array(rec[3:]); F = float(np.linalg.norm(v))
        if F < 0.5:
            continue
        L = min(0.14, 0.03 + 0.012 * np.sqrt(F)); a = s * project(x - v / F * L, cam, size); b = s * project(x, cam, size); u = (b - a) / max(np.linalg.norm(b - a), 1e-6); n = np.array([-u[1], u[0]]); d.line([tuple(a), tuple(b - 12 * u)], fill=col, width=7); d.polygon([tuple(b), tuple(b - 24 * u + 12 * n), tuple(b - 24 * u - 12 * n)], fill=col)
        t = f"{F:.0f} N"; p = np.clip(a - np.array([0, 18]) - 26 * u, [10, 10], [im.width - 120, im.height - 100]); bb = d.textbbox(tuple(p), t, font=font); d.rectangle([bb[0] - 4, bb[1] - 3, bb[2] + 4, bb[3] + 3], fill=(18, 20, 24)); d.text(tuple(p), t, font=font, fill=col)
    x0 = 12; y0 = im.height - 44; d.rectangle([0, y0 - 8, 590, im.height], fill=(18, 20, 24)); d.text((x0, y0), "robot on object", font=font, fill=ROBOT_C); d.text((x0 + 300, y0), env_label, font=font, fill=STEP_C)
    return np.asarray(im)


def render_panel(panel, out, W=1280, H=720, forces=None):
    import trimesh
    from opportunistic_play.objects import GSO_MODELS, YCB_MODELS
    font = ImageFont.truetype(FONT, int(H * 0.036)); small = ImageFont.truetype(FONT, int(H * 0.028)); n_f = int(CLIP_S * FPS); w = imageio.get_writer(out, fps=FPS, codec="libx264", pixelformat="yuv420p", quality=8, macro_block_size=2); white = np.full((H, W, 3), 255, np.uint8); rows = []; N = len(panel["clips"]); written = 0
    for i, c in enumerate(panel["clips"]):
        e = json.loads(Path(c["file"]).read_text()); t = next(x for x in e["trials"] if x["trial"] == c["trial"]); d = (YCB_MODELS if (YCB_MODELS / c["obj"]).exists() else GSO_MODELS) / c["obj"]; hull = trimesh.load(d / "collision.ply", force="mesh").convex_hull; TH = Thumb(hull, 300); gim = TH.draw(wxyz_to_R(t["q_goal"]).as_matrix()); q = np.array(t["q_hist"]); ve = int(t.get("video_every", 2)); fr = imageio.get_reader(c["video"]); F = [x for x in fr]; fr.close(); L = t.get("contact_log") if forces else None; ff = ImageFont.truetype(FONT, 30); idx = np.linspace(0, len(F) - 1, n_f).round().astype(int); ok = c["ok"]; cap = f"{panel['kind'].upper()} · {short(c['obj'])} · held: {short(c['tool'])}"; st0 = f"{goal_label(c['goal'])} · ep {i + 1:02d}/{max(N, 20)} · {'SUCCESS' if ok else 'FAILURE'}"
        for j in idx:
            tick = min(len(q) - 1, int(j) * ve); w.append_data(panel_frame(force_overlay(F[j], L[min(len(L) - 1, (int(j) + 1) * ve)], c.get("cam", forces), ff, env_label=panel.get("env_label", "step on object")) if L else F[j], cap, f"{st0} · tick {tick}", 0, tick, gim, TH.draw(wxyz_to_R(q[tick]).as_matrix()), W, H, font, small, ok)); written += 1
        rows.append(dict(c, display_frames=n_f, source_frames=len(F), start_frame=written - n_f)); del F
        if i < N - 1:
            for _ in range(WHITE_F):
                w.append_data(white); written += 1
    w.close(); return dict(panel=panel["name"], kind=panel["kind"], frames=written, clips=rows, short=panel["short"])


def combine(paths, out, scale=None):
    """3 x 3 grid with ffmpeg, panels streamed from disk."""
    inp = sum([["-i", str(p)] for p in paths], []); lay = "|".join(f"{'+'.join(f'w{i}' if i else '0' for i in [0] * c) if c else '0'}_{'+'.join('h0' for _ in range(r)) if r else '0'}" for r in range(3) for c in range(3)); lay = "|".join(f"{['0', 'w0', 'w0+w0'][c]}_{['0', 'h0', 'h0+h0'][r]}" for r in range(3) for c in range(3)); flt = f"xstack=inputs=9:layout={lay}" + (f",scale={scale}" if scale else "")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inp, "-filter_complex", flt, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "24", "-preset", "veryfast", str(out)], check=True)
