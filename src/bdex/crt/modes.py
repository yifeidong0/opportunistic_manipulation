"""Contact state M_t = (C_t, S_t, A_t), computed the same way for the teacher (MANO hand in simulation) and the student
(robot, tool, fixtures). Forces are the simulator's contact normal forces (SAPIEN reports no friction impulses):

  C_t  the contacts on the object, one per touching body (a finger, the palm, a robot finger side, the tool / other robot
       links, the table, a fixture), with the force on the object, the force-weighted contact point and normal;
  S_t  per contact: stick, slide or roll (no slip at the point while the object rotates relative to the other body);
       separated bodies are not in C_t;
  A_t  per contact: its role — drive (a moving body doing positive work on the object, or carrying the object point along
       without slip and without braking it, i.e. lowering / slowing the object against its normal force), pivot (the object
       rotates about a non-slipping contact whose body point is at rest), support (carries a share of the weight), guide
       (constrains the motion without driving it or carrying weight, e.g. a wall the object slides along).

One velocity estimator for both sides (track_velocity: Savitzky-Golay over WIN_S of a pose track): the object's velocity
from its logged poses, a moving body's (teacher finger link: forward kinematics of the recorded palm pose + finger joints;
student: the TCP) from its pose track; the table and fixtures are at rest. track_contacts applies it to a contact track.

A frame's role signature abstracts the bodies to groups — manip (hand / robot / tool), table, fixture:<name> — so a teacher
signature {manip: drive, table: pivot} can be compared with a student one. Phases are runs of one signature.
"""

from __future__ import annotations

import numpy as np

G = 9.81
STATES = ("stick", "slide", "roll")
ROLES = ("support", "drive", "pivot", "guide")
V_SLIP, W_ROT, P_DRIVE, F_MIN, V_MOVE = 0.015, 0.15, 0.004, 0.05, 0.01
WIN_S = 0.15                # velocity estimator window: kinematics() makes it 5 frames at both rates (teacher 25 Hz: 0.20 s, student 20 Hz: 0.25 s)
PRIORITY = dict(drive=3, pivot=2, support=1, guide=0)


def frame_contacts(meas, mass):
    """Merge the contact points of one frame per body; classify state and role. meas: p, v (of the COM), w, com, optional dE
    (rate of change of the object's mechanical energy, W), contacts[cat, label, body, x, f, n, vb, wb] (vb: the other body's
    velocity at the point, wb: its angular velocity, both 0 for the table and fixtures; wb optional). Returns a list of dicts
    (group, cat, label, body, x, f, n, vb, wb, state, role, power); body = the merged group's body with the largest force."""
    v, w, com = np.asarray(meas["v"]), np.asarray(meas["w"]), np.asarray(meas["com"])
    dE = meas.get("dE")
    by = {}
    for c in meas["contacts"]:
        k = (c["cat"], c["label"])
        b = by.setdefault(k, dict(f=np.zeros(3), xw=np.zeros(3), nw=np.zeros(3), w=0.0, vb=np.zeros(3), wb=np.zeros(3), body=None, fm=-1.0))
        m = float(np.linalg.norm(c["f"]))
        b["f"] += c["f"]; b["xw"] += m * np.asarray(c["x"]); b["nw"] += m * np.asarray(c["n"]); b["w"] += m; b["vb"] += m * np.asarray(c["vb"])
        b["wb"] += m * np.asarray(c.get("wb", np.zeros(3)))
        if m > b["fm"]:
            b["fm"], b["body"] = m, c.get("body", c["label"])
    out = []
    rot = float(np.linalg.norm(w)) > W_ROT
    for (cat, lab), b in by.items():
        if np.linalg.norm(b["f"]) < F_MIN or b["w"] <= 0:
            continue
        x = b["xw"] / b["w"]; n = b["nw"] / (np.linalg.norm(b["nw"]) + 1e-12); vb = b["vb"] / b["w"]; wb = b["wb"] / b["w"]
        vx = v + np.cross(w, x - com); vr = vx - vb
        vt = vr - (vr @ n) * n
        slip = float(np.linalg.norm(vt)) > V_SLIP
        # roll = no slip while the object turns relative to the touching body (a finger turning with the object sticks)
        state = "slide" if slip else ("roll" if float(np.linalg.norm(w - wb)) > W_ROT else "stick")
        f = b["f"]; P = float(f @ vx)
        moving = cat not in ("table", "fixture")
        sx, sb = float(np.linalg.norm(vx)), float(np.linalg.norm(vb))
        # SAPIEN's contact impulses are normal impulses only (friction is not reported), so a friction drag does no
        # measured work: a moving body whose contact point moves (> V_MOVE) and carries the object point along without slip
        # drives it too, whether or not the object turns, unless it brakes the object: its normal force opposes the motion
        # (P < -P_DRIVE) while the object loses mechanical energy (dE < -P_DRIVE; lowering, catching). A gripping hand's
        # normal forces can oppose the motion while its friction lifts the object (dE > 0): not braking
        brake = P < -P_DRIVE and (dE is None or dE < -P_DRIVE)
        if moving and (P > P_DRIVE or (not slip and min(sx, sb) > V_MOVE and not brake)):
            role = "drive"
        elif not slip and rot and sb <= V_MOVE:
            role = "pivot"
        elif f[2] > 0.25 * mass * G:
            role = "support"
        else:
            role = "guide"
        grp = "manip" if moving else (cat if cat == "table" else f"fixture:{lab}")
        out.append(dict(group=grp, cat=cat, label=lab, body=b["body"], x=x, f=f, n=n, vb=vb, wb=wb, state=state, role=role, power=P))
    return out


def track_velocity(t, p, q, win_s=WIN_S):
    """The one velocity estimator: linear velocity of the origin p and angular velocity (world) of a pose track (wxyz,
    sign made continuous), Savitzky-Golay over win_s (bdex.gct.motion.kinematics); zeros for tracks shorter than 5 frames."""
    from bdex.gct.motion import kinematics
    t = np.asarray(t, float); p = np.asarray(p, float); q = np.array(q, float)
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0:
            q[i] = -q[i]
    if len(t) < 5:
        return np.zeros((len(t), 3)), np.zeros((len(t), 3))
    v, w, _, _ = kinematics(t, p, q, win_s=win_s)
    return v, w


def track_contacts(t, p, q, frames, obj, win_s=WIN_S):
    """Classified contacts (frame_contacts) of every frame of a contact track, teacher or student. frames[i]: the frame's
    contacts [cat, label, body, x, f, n, vb, wb], vb / wb from track_velocity of the touching body's pose track (0 for the
    table and fixtures); the object's velocity comes from its poses p, q with the same estimator."""
    from bdex.gct.motion import wxyz_to_R
    t = np.asarray(t, float); p = np.asarray(p, float); q = np.asarray(q, float)
    v, w = track_velocity(t, p, q, win_s)
    Rs = wxyz_to_R(q); com = Rs.apply(obj.com) + p; vc = v + np.cross(w, com - p)
    # mechanical energy rate of the object (braking test): m g dz/dt + d/dt of the kinetic energy
    Iw = np.einsum("tij,jk,tlk->til", Rs.as_matrix(), np.asarray(obj.inertia, float), Rs.as_matrix())
    ke = 0.5 * obj.mass * (vc ** 2).sum(1) + 0.5 * np.einsum("ti,tij,tj->t", w, Iw, w)
    dE = obj.mass * G * vc[:, 2] + (np.gradient(ke, t) if len(t) > 1 else np.zeros(len(t)))
    out = []
    for i, cts in enumerate(frames):
        out.append(frame_contacts(dict(p=p[i], v=vc[i], w=w[i], com=com[i], dE=float(dE[i]), contacts=cts), obj.mass))
    return out


def stored_frames(cts):
    """frame_contacts input from stored classified contacts (a teacher's contacts.json: group, label, body, x, f, n, vb, wb);
    a contact without a stored body velocity gets vb = wb = 0."""
    out = []
    for fr in cts:
        out.append([dict(cat="hand" if c["group"] == "manip" else ("table" if c["group"] == "table" else "fixture"), label=c["label"],
                         body=c.get("body", c["label"]), x=np.asarray(c["x"], float), f=np.asarray(c["f"], float), n=np.asarray(c["n"], float),
                         vb=np.asarray(c.get("vb", (0, 0, 0)), float), wb=np.asarray(c.get("wb", (0, 0, 0)), float)) for c in fr])
    return out


def to_json(c):
    """A classified contact as stored in contacts.json."""
    return dict(group=c["group"], label=c["label"], body=c["body"], x=np.asarray(c["x"]).tolist(), f=np.asarray(c["f"]).tolist(),
                n=np.asarray(c["n"]).tolist(), vb=np.asarray(c["vb"]).tolist(), wb=np.asarray(c["wb"]).tolist(), state=c["state"],
                role=c["role"], power=float(c["power"]))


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
