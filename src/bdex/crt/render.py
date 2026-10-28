"""Rendering of teacher demonstrations: the recorded hand (root pose + finger joints) and object poses are replayed
kinematically in a render-only scene, with the measured contact forces drawn per finger (as for the DexCanvas replays)."""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from bdex.crt.hand import HandSim

FCOL = dict(thumb=(220, 60, 60), index=(40, 120, 220), middle=(40, 170, 90), ring=(200, 140, 30), pinky=(150, 80, 200), palm=(90, 90, 90))
ENV_COL = (20, 160, 120)
ROLE_COL = dict(support=(120, 120, 120), drive=(40, 110, 220), pivot=(220, 80, 40), guide=(30, 160, 120))
ROLE_RGB = dict(drive=(42, 120, 214), pivot=(235, 104, 52), support=(27, 175, 122), guide=(98, 80, 214))   # = the role figures
FINGER = ("thumb", "index", "middle", "ring", "pinky", "palm")


def font(sz, bold=False):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else ""), sz)
    except OSError:
        return ImageFont.load_default()


def projector(eye, tgt, W, H, fovy):
    eye, tgt = np.asarray(eye, float), np.asarray(tgt, float)
    f = tgt - eye; f /= np.linalg.norm(f); l = np.cross([0, 0, 1.0], f); l /= np.linalg.norm(l); u = np.cross(f, l)
    fy = 0.5 * H / np.tan(0.5 * fovy)

    def proj(x):
        d = np.asarray(x, float) - eye; z = d @ f
        if z <= 1e-3:
            return None
        return (W / 2 - fy * (d @ l) / z, H / 2 - fy * (d @ u) / z)
    return proj


def arrow(dr, a, b, col, w=4, head=10, label=None):
    dr.line([a, b], fill=col, width=w)
    v = np.subtract(b, a); L = np.linalg.norm(v)
    if L > 1e-3:
        v = v / L; nrm = np.array([-v[1], v[0]])
        p1 = np.array(b) - head * v + 0.5 * head * nrm; p2 = np.array(b) - head * v - 0.5 * head * nrm
        dr.polygon([tuple(b), tuple(p1), tuple(p2)], fill=col)
    if label:
        dr.text((b[0] + 4, b[1] - 8), label, fill=col, font=font(13, True))


def place_labels(dr, items, sz=13, dy=15):
    """Labels next to their anchors, shifted down past labels already placed (greedy, no overlaps). items: (xy, text, colour)."""
    f = font(sz, True); boxes = []
    for (x, y), txt, col in items:
        x, y = x + 4, y - 8; w = dr.textlength(txt, font=f)
        while any(x < b[2] and x + w > b[0] and y < b[3] and y + dy > b[1] for b in boxes):
            y += dy
        dr.rectangle([x - 1, y, x + w + 1, y + dy - 1], fill=(255, 255, 255)); dr.text((x, y), txt, fill=col, font=f); boxes.append((x, y, x + w, y + dy))


class DemoRenderer:
    def __init__(self, task_obj, fixtures, size=(800, 600)):
        self.sim = HandSim(task_obj, fixtures, render=True, render_size=size); self.W, self.H = size

    def set_camera(self, eye, tgt):
        self.sim.look_at(eye, tgt); self.proj = projector(eye, tgt, self.W, self.H, 0.9)

    def frame(self, rec, i, forces=True, label=None, roles=True, role_colors=False):
        """role_colors: arrows coloured by the contact's role (ROLE_RGB) and labelled with body, role and force."""
        s = self.sim
        s.object.set_pose(__import__("sapien").Pose(p=rec["p"][i].tolist(), q=rec["q"][i].tolist()))
        from scipy.spatial.transform import Rotation as R
        pq = rec["palm_q"][i]; Rh = R.from_quat([pq[1], pq[2], pq[3], pq[0]])
        s.art.set_root_pose(s.palm_link_pose(rec["palm_p"][i], Rh)); s.art.set_qpos(rec["qf"][i])
        im = Image.fromarray(s.render()); dr = ImageDraw.Draw(im)
        labels = []
        if forces:
            for c in rec["contacts"][i]:
                f = np.asarray(c["f"]); m = np.linalg.norm(f)
                if m < 0.3:
                    continue
                if role_colors:
                    col = ROLE_RGB.get(c.get("role"), (90, 90, 90))
                    b_ = str(c.get("body") or c["label"]); name = next((k for k in FINGER if k in b_), b_.replace("fx_", "").replace("_", " "))
                    lab = "%s %s %s N" % (name, c.get("role", ""), ("%.1f" if m < 10 else "%.0f") % m)
                else:
                    col = FCOL.get(c["label"], ENV_COL) if c["group"] == "manip" else ENV_COL
                    lab = ("%s %s %.1f N" % (c["label"], c["role"], m)) if roles else None
                a = self.proj(c["x"]); b = self.proj(np.asarray(c["x"]) + f / m * min(0.006 * m + 0.012, 0.08))
                if a is None or b is None:
                    continue
                dr.ellipse([a[0] - 5, a[1] - 5, a[0] + 5, a[1] + 5], fill=col, outline=(255, 255, 255), width=2)
                arrow(dr, a, b, col, label=None if role_colors else lab)
                if role_colors:
                    labels.append((b, lab, col))
        place_labels(dr, labels)
        if label:
            dr.rectangle([0, 0, self.W, 30], fill=(255, 255, 255)); dr.text((8, 6), label, fill=(30, 30, 30), font=font(16))
        return im
