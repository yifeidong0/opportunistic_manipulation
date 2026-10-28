"""Clip overlays that show how the teacher relates to the student: per-body contact force arrows coloured by role, aligned
teacher / student contact-mode timelines with a cursor and mode-change marks, a banner on each mode change, and the role
mapping (which surface holds the teacher's drive / pivot / support role in the student)."""

from __future__ import annotations

import numpy as np
from PIL import ImageDraw

from bdex.crt.modes import phases, sig_str
from bdex.crt.render import ROLE_RGB, arrow, font, place_labels
LANES = (("manip", "hand / robot"), ("table", "table"), ("fixture", "fixture"))
NB = 400
BODY = dict(robot_l="jaw left", robot_r="jaw right", robot_o="arm / tool", robot="robot", table="table", stop="stop", stop2="stop 2",
            wall="wall", wall_side="side wall", rail_l="left rail", rail_r="right rail", fixture="fixture")


def body_name(c):
    b = str(c.get("body") or c.get("label") or c["group"])
    if b in BODY:
        return BODY[b]
    for k in ("thumb", "index", "middle", "ring", "pinky", "palm"):
        if k in b:
            return k
    return b.replace("fx_", "").replace("_", " ")


def draw_contacts(dr, proj, cts, scale=0.004, cap=0.12, fmin=0.3, label=True):
    """One arrow per touching body: from the contact point along the force on the object (N -> m by `scale`, capped),
    coloured by the body's role, labelled with the body name, role and force."""
    labs = []
    for c in cts:
        F = np.asarray(c["f"], float); x = np.asarray(c["x"], float); fn = float(np.linalg.norm(F))
        if fn < fmin or not np.isfinite(x).all():
            continue
        a = proj(x); b = proj(x + F / fn * min(cap, scale * fn))
        if a is None or b is None:
            continue
        col = ROLE_RGB.get(c.get("role"), (90, 90, 90))
        dr.ellipse([a[0] - 4, a[1] - 4, a[0] + 4, a[1] + 4], fill=col, outline=(255, 255, 255), width=2)
        arrow(dr, a, b, col, w=3, head=9)
        if label:
            labs.append((b, "%s %s %s N" % (body_name(c), c.get("role", ""), ("%.1f" if fn < 10 else "%.0f") % fn), col))
    place_labels(dr, labs)


def progress(P, Q):
    """Normalised cumulative object motion (1 cm or 0.3 rad = one unit): the axis on which teacher and student are aligned."""
    from bdex.gct.motion import wxyz_to_R
    Rq = wxyz_to_R(np.asarray(Q, float))
    d = np.linalg.norm(np.diff(np.asarray(P, float), axis=0), axis=1) / 0.01 + (Rq[1:] * Rq[:-1].inv()).magnitude() / 0.3
    c = np.concatenate([[0], np.cumsum(d)]); return c / max(c[-1], 1e-9)


def lanes(sigs, pr):
    """Role per lane and progress bin (majority of the frames in the bin; '' = no contact), gaps carried forward."""
    out = {g: [""] * NB for g, _ in LANES}
    b = np.clip((np.asarray(pr) * NB).astype(int), 0, NB - 1)
    for k in range(NB):
        idx = np.nonzero(b == k)[0]
        for g, _ in LANES:
            if len(idx):
                vals = [dict(sigs[i]).get(g, "") for i in idx]; out[g][k] = max(set(vals), key=vals.count)
            elif k:
                out[g][k] = out[g][k - 1]
    return out


def changes(t, sigs, pr):
    """Progress (0..1) at each mode change of the majority-filtered role sequence, with the new signature."""
    ph = phases(np.asarray(t, float), sigs)
    return [(float(pr[p["i0"]]), p["sig"]) for p in ph[1:]]


def draw_timeline(dr, x0, y0, w, L, marks, cursor, title, lane_h=11):
    """Three role lanes (hand / robot, table, fixture) over the object's motion, mode changes as ticks, the cursor."""
    dr.text((x0, y0 - 16), title, fill=(40, 40, 40), font=font(13, True))
    for j, (g, lab) in enumerate(LANES):
        y = y0 + j * (lane_h + 3)
        dr.text((x0 - 86, y - 2), lab, fill=(110, 110, 110), font=font(11))
        dr.rectangle([x0, y, x0 + w, y + lane_h], fill=(238, 236, 231))
        k = 0
        while k < NB:
            r = L[g][k]; k2 = k
            while k2 + 1 < NB and L[g][k2 + 1] == r:
                k2 += 1
            if r:
                dr.rectangle([x0 + w * k / NB, y, x0 + w * (k2 + 1) / NB, y + lane_h], fill=ROLE_RGB[r])
            k = k2 + 1
    yb = y0 + 3 * (lane_h + 3)
    for p, _ in marks:
        dr.line([(x0 + w * p, y0 - 3), (x0 + w * p, yb)], fill=(30, 30, 30), width=1)
    xc = x0 + w * float(np.clip(cursor, 0, 1))
    dr.polygon([(xc - 5, y0 - 9), (xc + 5, y0 - 9), (xc, y0 - 2)], fill=(20, 20, 20)); dr.line([(xc, y0 - 2), (xc, yb + 2)], fill=(20, 20, 20), width=2)


def role_mapping(tsig, ssig, scts=None):
    """'drive: hand -> robot', 'pivot: table -> fixture (stop)' ... for the roles the teacher holds now."""
    T, S = dict(tsig), dict(ssig); out = []
    name = {"manip": "hand", "table": "table", "fixture": "fixture"}; sname = {"manip": "robot", "table": "table", "fixture": "fixture"}
    for role in ("drive", "pivot", "support", "guide"):
        tg = [g for g, r in T.items() if r == role]
        if not tg:
            continue
        sg = [g for g, r in S.items() if r == role]
        if sg and scts is not None and sg[0] == "fixture":
            fx = [body_name(c) for c in scts if c["group"].startswith("fixture") and c.get("role") == role]
            dst = "fixture (%s)" % fx[0] if fx else "fixture"
        else:
            dst = sname[sg[0]] if sg else "nobody"
        same = sg and sg[0] == tg[0]
        out.append(("%s: %s %s %s" % (role, name[tg[0]], "=" if same else "->", dst), role, bool(sg)))
    return out


def draw_mapping(dr, x0, y0, items):
    """The role mapping as coloured chips."""
    dr.text((x0, y0), "teacher's roles now, held in the student by:", fill=(60, 60, 60), font=font(13, True)); x = x0 + 330
    for txt, role, held in items:
        w = 9 * len(txt) + 14
        dr.rectangle([x, y0 - 2, x + w, y0 + 18], fill=ROLE_RGB[role] if held else (200, 198, 192))
        dr.text((x + 7, y0 + 1), txt, fill=(255, 255, 255) if held else (60, 60, 60), font=font(13, True)); x += w + 8


def draw_banner(dr, x0, y0, txt, col=(20, 20, 20)):
    w = 8 * len(txt) + 20
    dr.rectangle([x0, y0, x0 + w, y0 + 24], fill=(255, 250, 220), outline=col); dr.text((x0 + 10, y0 + 4), txt, fill=col, font=font(14, True))


def dashed(dr, pts, col, w=3, on=8, off=6):
    """Dashed polyline through projected points (None skipped)."""
    pts = [p for p in pts if p is not None]
    acc, draw = 0.0, True
    for a, b in zip(pts[:-1], pts[1:]):
        L = float(np.hypot(b[0] - a[0], b[1] - a[1]))
        if L < 1e-6:
            continue
        s = 0.0
        while s < L:
            seg = min((on if draw else off) - acc, L - s)
            if draw:
                p0 = (a[0] + (b[0] - a[0]) * s / L, a[1] + (b[1] - a[1]) * s / L); s1 = s + seg
                dr.line([p0, (a[0] + (b[0] - a[0]) * s1 / L, a[1] + (b[1] - a[1]) * s1 / L)], fill=col, width=w)
            s += seg; acc += seg
            if acc >= (on if draw else off) - 1e-9:
                acc, draw = 0.0, not draw


__all__ = ["ROLE_RGB", "body_name", "draw_contacts", "lanes", "changes", "draw_timeline", "role_mapping", "draw_mapping", "draw_banner", "dashed", "sig_str"]
