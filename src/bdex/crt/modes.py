"""Contact state M_t = (C_t, S_t, A_t), computed the same way for the teacher (MANO hand in simulation) and the student
(robot, tool, fixtures). Forces are the simulator's contact normal forces (SAPIEN reports no friction impulses):

  C_t  the contacts on the object, one per touching body (a finger link, the palm, a robot finger, a tool, the table, a
       fixture), with the force on the object and the force-weighted contact point;
  S_t  per contact: stick, slide or roll (no slip at the point while the object rotates relative to the other body);
       separated bodies are not in C_t;
  A_t  per contact: its role — drive (a moving body doing positive work on the object), pivot (the object rotates about a
       sticking contact), support (carries a share of the weight), guide (constrains the motion without driving it or
       carrying weight, e.g. a wall the object slides along).

A frame's role signature abstracts the bodies to groups — manip (hand / robot / tool), table, fixture:<name> — so a teacher
signature {manip: drive, table: pivot} can be compared with a student one. Phases are runs of one signature.
"""

from __future__ import annotations

import numpy as np

G = 9.81
STATES = ("stick", "slide", "roll")
ROLES = ("support", "drive", "pivot", "guide")
V_SLIP, W_ROT, P_DRIVE, F_MIN = 0.015, 0.15, 0.004, 0.05
PRIORITY = dict(drive=3, pivot=2, support=1, guide=0)


def frame_contacts(meas, mass):
    """Merge the contact points of one frame per body; classify state and role. meas: p, v, w, com, contacts[cat, label,
    body, x, f, n, vb]. Returns a list of dicts (group, label, x, f, n, state, role, power)."""
    v, w, com = np.asarray(meas["v"]), np.asarray(meas["w"]), np.asarray(meas["com"])
    by = {}
    for c in meas["contacts"]:
        k = (c["cat"], c["label"])
        b = by.setdefault(k, dict(cat=c["cat"], label=c["label"], f=np.zeros(3), xw=np.zeros(3), nw=np.zeros(3), w=0.0, vb=np.zeros(3)))
        m = float(np.linalg.norm(c["f"]))
        b["f"] += c["f"]; b["xw"] += m * np.asarray(c["x"]); b["nw"] += m * np.asarray(c["n"]); b["w"] += m; b["vb"] += m * np.asarray(c["vb"])
    out = []
    rot = float(np.linalg.norm(w)) > W_ROT
    for (cat, lab), b in by.items():
        if np.linalg.norm(b["f"]) < F_MIN or b["w"] <= 0:
            continue
        x = b["xw"] / b["w"]; n = b["nw"] / (np.linalg.norm(b["nw"]) + 1e-12); vb = b["vb"] / b["w"]
        vx = v + np.cross(w, x - com); vr = vx - vb
        vt = vr - (vr @ n) * n
        state = "slide" if np.linalg.norm(vt) > V_SLIP else ("roll" if rot else "stick")
        f = b["f"]; P = float(f @ vx)
        moving = cat not in ("table", "fixture")
        # SAPIEN's contact impulses are normal impulses only (friction is not reported), so a friction drag does no
        # measured work: a moving manipulator contact also drives when it sticks to the object while the object moves
        if moving and (P > P_DRIVE or (state == "stick" and float(np.linalg.norm(vx)) > 0.01)):
            role = "drive"
        elif state != "slide" and rot:
            role = "pivot"
        elif f[2] > 0.25 * mass * G:
            role = "support"
        else:
            role = "guide"
        grp = "manip" if moving else (cat if cat == "table" else f"fixture:{lab}")
        out.append(dict(group=grp, cat=cat, label=lab, x=x, f=f, n=n, state=state, role=role, power=P))
    return out


def signature(cts, coarse=True):
    """Role signature of a frame: sorted tuple of (group, role). coarse: one role per group (the highest of drive > pivot >
    support > guide among its contacts) and fixtures pooled as "fixture"; otherwise every (group, role) present."""
    if not coarse:
        return tuple(sorted({(c["group"], c["role"]) for c in cts}))
    best = {}
    for c in cts:
        g = "fixture" if c["group"].startswith("fixture") else c["group"]
        if g not in best or PRIORITY[c["role"]] > PRIORITY[best[g]]:
            best[g] = c["role"]
    return tuple(sorted(best.items()))


def sig_str(sig):
    return " + ".join(f"{g}:{r}" for g, r in sig) if sig else "free"


def phases(t, sigs, poses=None, min_dur=0.3, smooth=0.2):
    """Run-length phases of the role signature after a majority filter (window `smooth` s); runs shorter than min_dur
    merge into the longer neighbour. Returns [dict(t0, t1, i0, i1, sig)] (+ start / end pose when poses = (pos, quat))."""
    t = np.asarray(t, float); n = len(t)
    if n == 0:
        return []
    dt = float(np.median(np.diff(t))) if n > 1 else 0.04; h = max(1, int(round(smooth / dt / 2)))
    keys = sorted(set(sigs)); idx = np.array([keys.index(s) for s in sigs])
    sm = idx.copy()
    for i in range(n):
        seg = idx[max(0, i - h): i + h + 1]; sm[i] = np.bincount(seg, minlength=len(keys)).argmax()
    runs = []
    for i in range(n):
        if runs and runs[-1][2] == sm[i]:
            runs[-1][1] = i
        else:
            runs.append([i, i, sm[i]])
    while len(runs) > 1:
        d = [t[r[1]] - t[r[0]] + dt for r in runs]; j = int(np.argmin(d))
        if d[j] >= min_dur:
            break
        nb = [k for k in (j - 1, j + 1) if 0 <= k < len(runs)]; k = max(nb, key=lambda k: d[k])
        if k < j:
            runs[k][1] = runs[j][1]
        else:
            runs[k][0] = runs[j][0]
        runs.pop(j)
        merged = [runs[0]]
        for r in runs[1:]:
            if r[2] == merged[-1][2]:
                merged[-1][1] = r[1]
            else:
                merged.append(r)
        runs = merged
    out = []
    for i0, i1, s in runs:
        ph = dict(t0=float(t[i0]), t1=float(t[i1]), i0=int(i0), i1=int(i1), sig=keys[s])
        if poses is not None:
            ph.update(p0=np.asarray(poses[0][i0]).tolist(), q0=np.asarray(poses[1][i0]).tolist(), p1=np.asarray(poses[0][i1]).tolist(), q1=np.asarray(poses[1][i1]).tolist())
        out.append(ph)
    return out


def role_agreement(sigs_a, sigs_b):
    """Mean Jaccard overlap of two aligned signature sequences (same length)."""
    s = []
    for a, b in zip(sigs_a, sigs_b):
        A, B = set(a), set(b)
        s.append(1.0 if not A and not B else len(A & B) / len(A | B))
    return float(np.mean(s)) if s else 0.0
