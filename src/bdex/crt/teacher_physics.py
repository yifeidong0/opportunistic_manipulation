"""Physics teacher (hypothesis C): what the role / subgoal / path teacher drops, extracted by one code path from any contact
track — a teacher demonstration or a student rollout — on the object's motion as the phase axis (overlay.progress), and
compared teacher vs student.

  (1) constraints     motion segments (pivot / slide / free) with the environment body carrying the contact, the pivot line
                      (point and signed axis) in the OBJECT frame and the rotation range
  (2) transitions     events — the manipulator makes / breaks contact (release), the environment's role changes
                      (support > pivot ...) — with the object state there: progress, tilt (rotation from the start pose) and
                      the COM-over-support margin along the tipping direction (> 0: the COM is past the front of the
                      environment support, gravity carries the rotation on; < 0: the object would fall back)
  (3) wrench          net manipulator force per progress bin in the object frame (direction, magnitude, torque about the
                      COM); its line of action gives the equivalent single contact on the surface
  (4) redistribution  share of the weight carried by the environment (Fe_z / m (g + a_z); < 0 or > 1 when the manipulator
                      lifts more than the weight or presses down), measured normal-force share, quasi-static index
                      (m |a| + |I alpha + w x I w| / L) / m g

Forces. SAPIEN reports normal forces only, and a grip lifts through friction (the box-tip teacher's measured hand force
presses DOWN while the hand lifts the box). Each frame is completed: the tangential forces of minimum weighted norm (friction
shared in proportion to the normal forces) that make the contact wrench equal the object's Newton-Euler wrench; the
residual (N) is kept as a quality measure. The split of friction between hand and environment is not identifiable from
normal forces — the completion is a convention, the same for teacher and student.

Uses (scripts/crt/plan.py arms, ARMS): constraints = rank candidate sequences by the pivot / support geometry of their actions
vs the teacher's segments and bias the LP contact allocation toward the teacher's line of action (equivalent contact point,
force direction) in the object frame; wrench / transitions = soft CEM terms 0.5 * 3 * (1 - sim); physics = all three (the CEM
terms averaged, so the teacher adds at most 1.5, as J_contact).
"""

from __future__ import annotations

import json

import numpy as np

from bdex.crt.modes import PRIORITY, V_MOVE, W_ROT, WIN_S, phases
from bdex.gct.motion import kinematics, wxyz_to_R

G = 9.81
NBIN = 20                     # progress bins of the wrench / share profile
L_TAU = 0.05                  # torque rows / 5 cm (N m -> N) in the completion
TOL_SUP = 0.0015              # support points: dense samples within 1.5 mm of the table or a fixture
MIN_DEG, MIN_DISP = 15.0, 0.02    # motion segments below both (settling, wobble, a grasp's drag) are dropped
W_LOC, W_DIR = 0.5, 0.5       # LP bias: distance to the teacher's line of action (/ 3 cm, capped), force-direction mismatch
LAM = 0.5                     # CEM weight of a physics term (as J_contact: LAM * 3 * (1 - sim))
ARMS = dict(constraints=dict(rank=True, bias=True, use=()), wrench=dict(rank=False, bias=False, use=("wrench",)),
            transitions=dict(rank=False, bias=False, use=("transitions",)), physics=dict(rank=True, bias=True, use=("wrench", "transitions")))
TERMS = ("wrench", "transitions")


def _unit(v):
    v = np.asarray(v, float); n = np.linalg.norm(v, axis=-1, keepdims=True); return v / np.maximum(n, 1e-9)


def _cont(q):
    q = np.array(q, float)
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0:
            q[i] = -q[i]
    return q


def _ang(a, b):
    return float(np.degrees(np.arccos(np.clip(_unit(a) @ _unit(b), -1, 1))))


def _f(x, nd=3):
    """JSON-able rounding (None for NaN)."""
    if x is None:
        return None
    if np.ndim(x):
        return [_f(v, nd) for v in x]
    return None if not np.isfinite(x) else round(float(x), nd)


# ------------------------------------------------------------------------------------------------ per frame

def complete(cts, com, F, T):
    """Friction completion of one frame. cts: contacts (f = measured normal force on the object, x = point, n = normal);
    F, T: the Newton-Euler force and torque about the COM. Returns the per-contact forces with the tangential parts of
    minimum norm weighted by 1 / (|f| + 0.05 N) and the residual (N, torque / 5 cm)."""
    if not cts:
        return np.zeros((0, 3)), float(np.linalg.norm(F) + np.linalg.norm(T) / L_TAU)
    f = np.array([c["f"] for c in cts], float); r = np.array([c["x"] for c in cts], float) - com
    n = _unit(np.array([c["n"] for c in cts], float))
    if not (np.isfinite(f).all() and np.isfinite(r).all() and np.isfinite(F).all() and np.isfinite(T).all()):
        return np.nan_to_num(f), np.inf
    e1 = np.cross(n, [0, 0, 1.0]); bad = np.linalg.norm(e1, axis=1) < 0.1
    e1[bad] = np.cross(n[bad], [1.0, 0, 0]); e1 = _unit(e1); e2 = np.cross(n, e1)
    E = np.stack([e1, e2], 1).reshape(-1, 3)                                  # (2K, 3) tangent directions
    A = np.concatenate([E.T, np.cross(np.repeat(r, 2, 0), E).T / L_TAU])      # (6, 2K)
    c = np.repeat(np.linalg.norm(f, axis=1) + 0.05, 2)
    b = np.concatenate([F - f.sum(0), (T - np.cross(r, f).sum(0)) / L_TAU])
    s = c * np.linalg.lstsq(A * c, b, rcond=None)[0]
    return f + (s[:, None] * E).reshape(len(f), 2, 3).sum(1), float(np.linalg.norm(A @ s - b))


def series(t, p, q, cts, obj):
    """Per-frame physics of a contact track: cts[i] = classified contacts (modes.frame_contacts dicts: group, x, f, n, role).
    The COM margin is filled in by margins() once the pivot segments are known."""
    from bdex.crt.overlay import progress
    t = np.asarray(t, float); p = np.asarray(p, float); q = _cont(q); n = len(t); m = obj.mass
    Rs = wxyz_to_R(q)
    v, w, a, al = kinematics(t, p, q, win_s=WIN_S) if n >= 5 else (np.zeros((n, 3)),) * 4
    r = Rs.apply(obj.com); com = p + r
    vc = v + np.cross(w, r); ac = a + np.cross(al, r) + np.cross(w, np.cross(w, r))
    Mx = Rs.as_matrix(); Iw = np.einsum("tij,jk,tlk->til", Mx, np.asarray(obj.inertia, float), Mx)
    Treq = np.einsum("tij,tj->ti", Iw, al) + np.cross(w, np.einsum("tij,tj->ti", Iw, w)); Freq = m * (ac + [0, 0, G])
    Lobj = 0.5 * float(np.max(obj.extents))
    Fm, Tm, Fe = np.zeros((n, 3)), np.zeros((n, 3)), np.zeros((n, 3)); xm = np.full((n, 3), np.nan); xe = np.full((n, 3), np.nan)
    manip = np.zeros(n, bool); env = [""] * n; carrier = [""] * n; resid = np.zeros(n); fn_e = np.zeros(n); fn_a = np.zeros(n)
    for i, cs in enumerate(cts):
        fh, resid[i] = complete(cs, com[i], Freq[i], Treq[i])
        wm = we = 0.0; am = np.zeros(3); ae = np.zeros(3); by = {}
        for c, f_ in zip(cs, fh):
            x = np.asarray(c["x"], float); g = float(np.linalg.norm(f_)); fn = float(np.linalg.norm(c["f"])); fn_a[i] += fn
            if c["group"] == "manip":
                manip[i] = True; Fm[i] += f_; Tm[i] += np.cross(x - com[i], f_); wm += g; am += g * x
            else:
                Fe[i] += f_; we += fn; ae += fn * x; fn_e[i] += fn; by[c["group"]] = by.get(c["group"], 0.0) + fn
                if not env[i] or PRIORITY[c["role"]] > PRIORITY[env[i]]:
                    env[i] = c["role"]
        if wm > 0:
            xm[i] = am / wm
        if we > 0:
            xe[i] = ae / we; carrier[i] = max(by, key=by.get)
    den = Freq[:, 2]
    share_w = np.where(den > 0.3 * m * G, Fe[:, 2] / np.where(den > 0, den, 1.0), np.nan).clip(-1, 2)
    share_n = np.where(fn_a > 0, fn_e / np.maximum(fn_a, 1e-9), np.nan)
    qs = (m * np.linalg.norm(ac, axis=1) + np.linalg.norm(Treq, axis=1) / Lobj) / (m * G)
    tilt = np.degrees((Rs * Rs[0].inv()).magnitude())
    return dict(t=t, p=p, q=q, Rs=Rs, com=com, vc=vc, w=w, pr=progress(p, q), tilt=tilt, manip=manip, env=env, carrier=carrier,
                Fm=Fm, Tm=Tm, Fe=Fe, xm=xm, xe=xe, share_w=share_w, share_n=share_n, qs=qs, fn_e=fn_e, resid=resid, margin=np.full(n, np.nan))


# ------------------------------------------------------------------------------------------------ description

def _line(F, T, com_o):
    """Central axis of a wrench (F, T about the COM, object frame): (point, unit direction); None if |F| ~ 0."""
    nf = float(np.linalg.norm(F))
    if nf < 0.2:
        return None
    return com_o + np.cross(F, T) / nf ** 2, F / nf


def entry_point(line, obj):
    """Where the line of action enters the object along the force (the equivalent single pushing contact), object frame."""
    if line is None:
        return None
    x0, d = line; s = np.linspace(-0.3, 0.3, 1201); X = x0 + s[:, None] * d
    ins = obj.contains(X)
    return X[int(np.argmax(ins))] if ins.any() else None


def segments(S, cts):
    """(1) Motion segments: per frame rest / free (moving, no environment contact) / pivot (turning, environment contact) /
    slide (translating on the environment); majority-filtered runs (modes.phases). Pivot: angle, signed axis and pivot point
    (force-weighted environment contact point over the turning frames) in the object frame, carrier = environment body with
    the most normal force, its roles' force shares. Minor motions (< MIN_DEG and < MIN_DISP) drop; consecutive pivots about
    the same line (axis < 25 deg, < 1.5 cm apart), slides on the same face and free motions merge."""
    t, Rs, n = S["t"], S["Rs"], len(S["t"])
    mov = (np.linalg.norm(S["vc"], axis=1) > V_MOVE) | (np.linalg.norm(S["w"], axis=1) > W_ROT)
    rot = np.linalg.norm(S["w"], axis=1) > W_ROT; envc = np.array([bool(e) for e in S["env"]])
    lab = [("rest",) if not mov[i] else (("free",) if not envc[i] else (("pivot",) if rot[i] else ("slide",))) for i in range(n)]
    out = []
    for ph in phases(t, lab):
        kind = ph["sig"][0]; i0, i1 = ph["i0"], ph["i1"]
        if kind == "rest":
            continue
        Rr = Rs[i1] * Rs[i0].inv(); ang = float(np.degrees(Rr.magnitude())); disp = S["com"][i1] - S["com"][i0]
        if ang < MIN_DEG and np.linalg.norm(disp) < MIN_DISP:
            continue
        sg = dict(kind=kind, i0=i0, i1=i1, pr0=float(S["pr"][i0]), pr1=float(S["pr"][i1]), angle=ang,
                  axis_obj=Rs[i0].inv().apply(_unit(Rr.as_rotvec())) if ang > 1 else np.full(3, np.nan),
                  disp=disp, tilt0=float(S["tilt"][i0]), tilt1=float(S["tilt"][i1]))
        if kind != "free":
            W = 0.0; X = np.zeros(3); by = {}; roles = {}; fr = [i for i in range(i0, i1 + 1) if rot[i]] if kind == "pivot" else []
            for i in fr or range(i0, i1 + 1):
                for c in cts[i]:
                    if c["group"] == "manip":
                        continue
                    g = float(np.linalg.norm(c["f"])); W += g; X += g * Rs[i].inv().apply(np.asarray(c["x"], float) - S["p"][i])
                    by[c["group"]] = by.get(c["group"], 0.0) + g; roles[c["role"]] = roles.get(c["role"], 0.0) + g
            sg.update(x_obj=X / W if W > 0 else np.full(3, np.nan), carrier=max(by, key=by.get) if by else "",
                      roles={k: v / W for k, v in roles.items()} if W > 0 else {}, down_obj=Rs[i0].inv().apply([0, 0, -1.0]))
        b = out[-1] if out else None
        if b is not None and b["kind"] == kind and (kind == "free" or (kind == "pivot" and _same_line(b, sg)) or (kind == "slide" and _ang(b["down_obj"], sg["down_obj"]) < 20)):
            Rr = Rs[i1] * Rs[b["i0"]].inv(); wa, wb = b["i1"] - b["i0"] + 1, i1 - i0 + 1; ang = float(np.degrees(Rr.magnitude()))
            b.update(i1=i1, pr1=sg["pr1"], tilt1=sg["tilt1"], angle=ang, disp=S["com"][i1] - S["com"][b["i0"]],
                     axis_obj=Rs[b["i0"]].inv().apply(_unit(Rr.as_rotvec())) if ang > 1 else np.full(3, np.nan))
            if kind != "free":
                b["x_obj"] = (wa * b["x_obj"] + wb * sg["x_obj"]) / (wa + wb)
            continue
        out.append(sg)
    return out


def margins(S, segs, obj, fixtures=(), idx=None):
    """COM-over-support margin per frame with environment contact (idx: only these frames; m): com . d - max(support . d), support = dense surface
    samples within TOL_SUP of the table or a fixture, d = the tipping direction a x z of the pivot axis a (object frame,
    mapped to the frame's pose) of the pivot segment containing the frame, else the next one, else the last one; NaN without
    a pivot, without support or for a near-vertical axis. > 0: the COM is past the front of the support (gravity tips on)."""
    from bdex.crt.planner import dense_pts
    from bdex.crt.primitives import contact_mask
    n = len(S["t"]); out = np.full(n, np.nan)
    piv = [s for s in segs if s["kind"] == "pivot" and np.isfinite(s["axis_obj"]).all()]
    if not piv:
        return out
    D = dense_pts(obj)
    for i in np.nonzero(S["fn_e"] > 0)[0] if idx is None else [i for i in idx if S["fn_e"][i] > 0]:
        s = next((s for s in piv if s["i1"] >= i), piv[-1])
        d = np.cross(S["Rs"][i].apply(s["axis_obj"]), [0, 0, 1.0])
        if np.linalg.norm(d) < 0.5:
            continue
        d = d / np.linalg.norm(d); X = S["Rs"][i].apply(D) + S["p"][i]; C = X[contact_mask(X, fixtures, TOL_SUP)]
        if len(C):
            out[i] = S["com"][i] @ d - (C @ d).max()
    return out


def _same_line(a, b, d_ax=25.0, d_x=0.015):
    if not (np.isfinite(a["axis_obj"]).all() and np.isfinite(b["axis_obj"]).all() and np.isfinite(a["x_obj"]).all() and np.isfinite(b["x_obj"]).all()):
        return False
    u = _unit(a["axis_obj"]); dx = b["x_obj"] - a["x_obj"]
    return _ang(a["axis_obj"], b["axis_obj"]) < d_ax and np.linalg.norm(dx - (dx @ u) * u) < d_x


def event_frames(S):
    """(2) Mode changes on majority-filtered runs (modes.phases, >= 0.3 s): manipulator make / release, environment role
    change env:a>b (role = the highest of pivot > support > guide over the environment's contacts, 'none' without
    contact). Returns [(kind, frame)] in time order."""
    t, n = S["t"], len(S["t"]); out = []
    ph = phases(t, [("manip",) if S["manip"][i] else ("none",) for i in range(n)])
    for k, h in enumerate(ph):
        if h["sig"][0] != "manip":
            continue
        if k > 0:
            out.append(("make", h["i0"]))
        if k < len(ph) - 1:
            out.append(("release", h["i1"]))
    ph = phases(t, [(S["env"][i] or "none",) for i in range(n)])
    for a, b in zip(ph[:-1], ph[1:]):
        out.append(("env:%s>%s" % (a["sig"][0], b["sig"][0]), b["i0"]))
    out.sort(key=lambda e: e[1])
    return out


def events(S, ev):
    """The object state at each mode change (frames from event_frames)."""
    return [dict(kind=k, i=i, pr=float(S["pr"][i]), tilt=float(S["tilt"][i]), margin=float(S["margin"][i]), share_w=float(S["share_w"][i]),
                 dz=float(S["com"][i][2] - S["com"][0][2])) for k, i in ev]


def profile(S, nb=NBIN):
    """(3)-(4) per progress bin: manipulator in contact (>= half the frames), mean manipulator force and torque about the COM
    in the object frame, environment weight share, normal-force share, COM margin, tilt, quasi-static index; bins without a
    frame (fast motion) carry the previous bin."""
    Rinv = S["Rs"].inv(); Fo = Rinv.apply(S["Fm"]); To = Rinv.apply(S["Tm"])
    b = np.clip((S["pr"] * nb).astype(int), 0, nb - 1)
    P = dict(active=np.zeros(nb, bool), F=np.full((nb, 3), np.nan), T=np.full((nb, 3), np.nan), share_w=np.full(nb, np.nan),
             share_n=np.full(nb, np.nan), margin=np.full(nb, np.nan), tilt=np.full(nb, np.nan), qs=np.full(nb, np.nan))
    nan_mean = lambda x: float(np.mean(x[np.isfinite(x)])) if np.isfinite(x).any() else np.nan
    for k in range(nb):
        idx = np.nonzero(b == k)[0]
        if not len(idx):
            if k:
                for key in P:
                    P[key][k] = P[key][k - 1]
            continue
        mi = idx[S["manip"][idx]]
        P["active"][k] = len(mi) >= 0.5 * len(idx)
        if len(mi):
            P["F"][k] = Fo[mi].mean(0); P["T"][k] = To[mi].mean(0)
        for key in ("share_w", "share_n", "margin", "tilt", "qs"):
            P[key][k] = nan_mean(S[key][idx])
    return P


def episodes(S, segs, obj):
    """Per manipulation phase (a run with the manipulator on the object): progress / tilt range, the environment's roles
    and carriers, the pivot it turns about, the net wrench (object frame: mean force, its direction, median / max
    magnitude, the equivalent single contact where its line of action enters the object, the force-weighted contact
    centroid), the weight share at start / middle / end, quasi-static index and completion residual."""
    t, n = S["t"], len(S["t"]); Rinv = S["Rs"].inv(); Fo = Rinv.apply(S["Fm"]); To = Rinv.apply(S["Tm"])
    com_o = np.asarray(obj.com, float); out = []
    for h in phases(t, [("manip",) if S["manip"][i] else ("none",) for i in range(n)]):
        if h["sig"][0] != "manip":
            continue
        i0, i1 = h["i0"], h["i1"]; idx = np.arange(i0, i1 + 1); mi = idx[S["manip"][idx]]
        if not len(mi):
            continue
        F = Fo[mi].mean(0); T = To[mi].mean(0); mag = np.linalg.norm(S["Fm"][mi], axis=1)
        xo = Rinv[mi].apply(np.nan_to_num(S["xm"][mi] - S["p"][mi])) if len(mi) else np.zeros((1, 3))
        roles, carriers = {}, {}
        for i in idx:
            r = S["env"][i] or "none"; roles[r] = roles.get(r, 0) + 1
            if S["carrier"][i]:
                carriers[S["carrier"][i]] = carriers.get(S["carrier"][i], 0) + 1
        piv = [s for s in segs if s["kind"] == "pivot" and s["i0"] <= i1 and s["i1"] >= i0]
        thirds = np.array_split(idx, 3)
        sw = [float(np.nanmedian(S["share_w"][a])) if np.isfinite(S["share_w"][a]).any() else np.nan for a in thirds]
        ep = entry_point(_line(F, T, com_o), obj)
        out.append(dict(i0=i0, i1=i1, pr0=float(S["pr"][i0]), pr1=float(S["pr"][i1]), tilt0=float(S["tilt"][i0]), tilt1=float(S["tilt"][i1]),
                        env_roles={k: v / len(idx) for k, v in roles.items()}, carriers={k: v / len(idx) for k, v in carriers.items()},
                        pivot=None if not piv else dict(carrier=piv[0].get("carrier"), x_obj=piv[0]["x_obj"], axis_obj=piv[0]["axis_obj"], angle=piv[0]["angle"]),
                        F_obj=F, dir_obj=_unit(F), T_obj=T, f_med=float(np.median(mag)), f_max=float(mag.max()), eq_contact_obj=ep,
                        centroid_obj=xo.mean(0), share_w=sw, qs_med=float(np.median(S["qs"][idx])), qs_max=float(S["qs"][idx].max()),
                        resid_med=float(np.median(S["resid"][idx]))))
    return out


def describe(t, p, q, cts, obj, fixtures=(), full=True):
    """The physics description of one contact track (teacher or student): series (per frame, not JSON), segments,
    events, episodes, profile. full=False (scoring): the COM margin only at the events (profile margins NaN)."""
    S = series(t, p, q, cts, obj); segs = segments(S, cts); ev = event_frames(S)
    S["margin"] = margins(S, segs, obj, fixtures, None if full else sorted({i for _, i in ev})); P = profile(S)
    return dict(series=S, segments=segs, events=events(S, ev), episodes=episodes(S, segs, obj), profile=P, mass=obj.mass)


def describe_trace(tr, obj, fixtures=(), full=False):
    from bdex.crt.student import role_contacts, tag_fixtures
    return describe(tr["t"], tr["p"], tr["q"], role_contacts(tr, obj), obj, tag_fixtures(fixtures), full)


_TEACH = {}


def describe_teacher(task, root=None):
    """The teacher's physics description (demo.npz + contacts.json relabelled by the students' code path, task fixtures)."""
    from bdex.crt.tasks import TASKS
    from bdex.crt.teacher import relabel
    from bdex.gct.objects import REPO, load_object
    d = (REPO / "results" / "crt" / "teachers" if root is None else root) / task
    if str(d) not in _TEACH:
        obj = load_object(TASKS[task]["object"]); z = np.load(d / "demo.npz")
        cts = relabel(z, json.loads((d / "contacts.json").read_text()), obj)
        _TEACH[str(d)] = describe(z["t"], z["p"], z["q"], cts, obj, [dict(f, student=False) for f in TASKS[task]["fixtures"]])
    return _TEACH[str(d)]


def compact(D):
    """JSON-able description (without the per-frame series)."""
    seg = [dict(kind=s["kind"], pr=_f([s["pr0"], s["pr1"]]), tilt=_f([s["tilt0"], s["tilt1"]], 1), angle=_f(s["angle"], 1), axis_obj=_f(s["axis_obj"]),
                x_obj=_f(s.get("x_obj")), carrier=s.get("carrier"), roles={k: _f(v, 2) for k, v in s.get("roles", {}).items()}) for s in D["segments"]]
    ev = [dict(kind=e["kind"], pr=_f(e["pr"]), tilt=_f(e["tilt"], 1), margin_mm=_f(1000 * e["margin"], 1), share_w=_f(e["share_w"], 2)) for e in D["events"]]
    ep = [dict(pr=_f([e["pr0"], e["pr1"]]), tilt=_f([e["tilt0"], e["tilt1"]], 1), env_roles={k: _f(v, 2) for k, v in e["env_roles"].items()},
               carriers={k: _f(v, 2) for k, v in e["carriers"].items()}, pivot=None if e["pivot"] is None else {k: _f(v) if k != "carrier" else v for k, v in e["pivot"].items()},
               F_obj=_f(e["F_obj"], 2), dir_obj=_f(e["dir_obj"]), f_med=_f(e["f_med"], 2), f_max=_f(e["f_max"], 2), eq_contact_obj=_f(e["eq_contact_obj"]),
               centroid_obj=_f(e["centroid_obj"]), share_w=_f(e["share_w"], 2), qs_med=_f(e["qs_med"], 2), qs_max=_f(e["qs_max"], 2),
               resid_med=_f(e["resid_med"], 2)) for e in D["episodes"]]
    P = D["profile"]
    return dict(segments=seg, events=ev, episodes=ep, profile=dict(active=P["active"].astype(int).tolist(), **{k: _f(P[k], 3) for k in ("F", "share_w", "margin", "tilt")}))


def text(D, name=""):
    """Human-readable description."""
    v = lambda x, s=1.0, f="%+.3f": "(" + ", ".join(f % (s * c) for c in x) + ")" if x is not None and np.isfinite(x).all() else "-"
    L = ["physics description %s" % name, " (1) constraints (object-environment; object frame, m)"]
    for s in D["segments"]:
        L.append("   %-5s pr %.2f-%.2f tilt %3.0f->%3.0f deg  %s" % (s["kind"], s["pr0"], s["pr1"], s["tilt0"], s["tilt1"],
                 ("turn %.0f deg about axis %s through %s on %s (%s)" % (s["angle"], v(s["axis_obj"], f="%+.2f"), v(s.get("x_obj")), s.get("carrier") or "-",
                  ", ".join("%s %.0f%%" % (k, 100 * x) for k, x in sorted(s.get("roles", {}).items(), key=lambda kv: -kv[1]))))
                  if s["kind"] != "slide" else "slide %.1f cm on %s, face down %s" % (100 * np.linalg.norm(s["disp"]), s.get("carrier"), v(s["down_obj"], f="%+.2f"))))
    L.append(" (2) transitions (object state at each mode change)")
    for e in D["events"]:
        L.append("   pr %.2f  %-20s tilt %5.1f deg  COM margin %s  env weight share %s" % (e["pr"], e["kind"], e["tilt"],
                 "%+6.1f mm" % (1000 * e["margin"]) if np.isfinite(e["margin"]) else "    -   ", "%.2f" % e["share_w"] if np.isfinite(e["share_w"]) else "-"))
    L.append(" (3)-(4) manipulation phases: wrench (object frame) and redistribution")
    for e in D["episodes"]:
        L.append("   pr %.2f-%.2f tilt %3.0f->%3.0f deg  env %s  carriers %s" % (e["pr0"], e["pr1"], e["tilt0"], e["tilt1"],
                 ", ".join("%s %.0f%%" % (k, 100 * x) for k, x in sorted(e["env_roles"].items(), key=lambda kv: -kv[1])),
                 ", ".join("%s %.0f%%" % (k, 100 * x) for k, x in e["carriers"].items()) or "-"))
        if e["pivot"]:
            L.append("      pivot: %s, axis %s through %s, %.0f deg" % (e["pivot"]["carrier"], v(e["pivot"]["axis_obj"], f="%+.2f"), v(e["pivot"]["x_obj"]), e["pivot"]["angle"]))
        L.append("      net hand force: mean %s N, dir %s, |F| median %.1f max %.1f N; equivalent contact %s, contact centroid %s" % (
            v(e["F_obj"], f="%+.1f"), v(e["dir_obj"], f="%+.2f"), e["f_med"], e["f_max"], v(e["eq_contact_obj"]), v(e["centroid_obj"])))
        L.append("      environment weight share start / mid / end %s; quasi-static index median %.2f max %.2f; completion residual %.2f N" % (
            " / ".join("%.2f" % x if np.isfinite(x) else "-" for x in e["share_w"]), e["qs_med"], e["qs_max"], e["resid_med"]))
    P = D["profile"]
    L.append(" profile over progress (%d bins): manipulator on  %s" % (len(P["active"]), "".join("#" if a else "." for a in P["active"])))
    L.append("   env weight share " + " ".join("%4.1f" % x if np.isfinite(x) else "  - " for x in P["share_w"]))
    L.append("   |F_hand| (N)     " + " ".join("%4.1f" % x if np.isfinite(x) else "  - " for x in np.linalg.norm(P["F"], axis=1)))
    L.append("   COM margin (mm)  " + " ".join("%4.0f" % (1000 * x) if np.isfinite(x) else "  - " for x in P["margin"]))
    L.append("   tilt (deg)       " + " ".join("%4.0f" % x if np.isfinite(x) else "  - " for x in P["tilt"]))
    return "\n".join(L)


# ------------------------------------------------------------------------------------------------ similarity

def _edit(a, b, sub):
    n, m = len(a), len(b); D = np.zeros((n + 1, m + 1)); D[:, 0] = np.arange(n + 1); D[0, :] = np.arange(m + 1)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            D[i, j] = min(D[i - 1, j] + 1, D[i, j - 1] + 1, D[i - 1, j - 1] + sub(a[i - 1], b[j - 1]))
    return float(D[n, m])


def seg_cost(a, b):
    """Constraint mismatch of two motion segments in [0, 1]: other kind 1; pivots 0.4 * pivot-line distance / 3 cm (in the
    plane across the teacher's axis) + 0.4 * signed-axis angle / 45 deg + 0.2 * |angle difference| / 90 deg (each capped);
    slides: the face carried by the environment (object-frame down direction) / 45 deg; free (carried) motions 0."""
    if a["kind"] != b["kind"]:
        return 1.0
    if a["kind"] == "free":
        return 0.0
    if a["kind"] == "slide":
        return min(1.0, _ang(a["down_obj"], b["down_obj"]) / 45)
    xa, xb, ua, ub = a.get("x_obj"), b.get("x_obj"), a["axis_obj"], b["axis_obj"]
    if not all(np.isfinite(z).all() for z in (xa, xb, ua, ub)):
        return 1.0
    u = _unit(ua); dx = xb - xa; dl = float(np.linalg.norm(dx - (dx @ u) * u))
    return min(1.0, 0.4 * min(1, dl / 0.03) + 0.4 * min(1, _ang(ua, ub) / 45) + 0.2 * min(1, abs(a["angle"] - b["angle"]) / 90))


def ev_cost(a, b):
    """Transition mismatch of two events in [0, 1]: other kind 1; same kind 0.5 * |tilt difference| / 30 deg + 0.5 * |COM
    margin difference| / 15 mm (each capped; tilt only when a margin is undefined)."""
    if a["kind"] != b["kind"]:
        return 1.0
    ct = min(1.0, abs(a["tilt"] - b["tilt"]) / 30)
    if np.isfinite(a["margin"]) and np.isfinite(b["margin"]):
        return 0.5 * ct + 0.5 * min(1.0, abs(a["margin"] - b["margin"]) / 0.015)
    return ct


def _seq_sim(a, b, sub):
    return 1.0 if not a and not b else 1.0 - _edit(a, b, sub) / max(len(a), len(b))


def compare(T, S):
    """Similarities in [0, 1] of a student description S to the teacher's T: constraints (segment sequences, seg_cost),
    wrench (per progress bin where either manipulator is on: 0.5 * (1 - cos) of the object-frame force directions, 0.5 if only
    one is on; |environment weight share difference| capped at 1; sim = 1 - mean of the two), transitions (event sequences,
    ev_cost); 1 - normalised edit distance for the sequences."""
    PT, PS = T["profile"], S["profile"]
    on = PT["active"] | PS["active"]; both = PT["active"] & PS["active"]
    cd = np.where(both, 0.5 * (1 - np.sum(_unit(np.nan_to_num(PT["F"])) * _unit(np.nan_to_num(PS["F"])), axis=1)), 0.5)
    J_dir = float(cd[on].mean()) if on.any() else 0.0
    ds = np.abs(PT["share_w"] - PS["share_w"]); okd = on & np.isfinite(ds)
    J_share = float(np.minimum(1.0, ds[okd]).mean()) if okd.any() else (1.0 if on.any() else 0.0)
    return dict(sim_constraints=_seq_sim(T["segments"], S["segments"], seg_cost), sim_wrench=1.0 - 0.5 * (J_dir + J_share),
                sim_transitions=_seq_sim(T["events"], S["events"], ev_cost), wrench_dir=J_dir, wrench_share=J_share,
                n_seg=len(S["segments"]), n_ev=len(S["events"]),
                release_tilt=[round(e["tilt"], 1) for e in S["events"] if e["kind"] == "release"],
                release_margin_mm=[_f(1000 * e["margin"], 1) for e in S["events"] if e["kind"] == "release"])


# ------------------------------------------------------------------------------------------------ planner hooks

def attach(teacher, task, arm):
    """Add the teacher's physics description to plan.py's teacher dict (required for the physics arms; for the other arms
    only logged, a failure leaves it out)."""
    if teacher is None:
        return
    try:
        teacher["phys"] = describe_teacher(task)
    except Exception:
        if arm in ARMS:
            raise


def plan_segments(seq, obj, fixtures):
    """(1) for a planned sequence: per action the segments its path implies — pivots (one per merged edge of a chain) with
    the pivot point = centroid of the dense surface samples touching the table / a fixture at the element's middle pose,
    the signed axis and angle (object frame), slides (the face down), carries (free)."""
    from bdex.crt.planner import dense_pts
    from bdex.crt.primitives import contact_mask
    D = dense_pts(obj); out = []
    for a in seq:
        if "_cseg" in a:
            out += a["_cseg"]; continue
        Pp, Pq = a["path"]; Rs = wxyz_to_R(_cont(Pq)); segs = []
        if a["type"] in ("pivot", "climb"):
            cum = np.concatenate([[0], np.cumsum((Rs[1:] * Rs[:-1].inv()).magnitude())])
            parts = np.deg2rad(a.get("chain_deg") or [np.degrees(cum[-1])]); edges = np.concatenate([[0], np.cumsum(parts)])
            edges[-1] = cum[-1] + 1e-9
            for k in range(len(parts)):
                i0 = int(np.searchsorted(cum, edges[k])); i1 = max(i0 + 1, min(len(cum) - 1, int(np.searchsorted(cum, edges[k + 1])) - 1))
                im = int(np.searchsorted(cum, 0.5 * (edges[k] + edges[k + 1]))); im = min(im, len(cum) - 1)
                Rr = Rs[i1] * Rs[i0].inv(); X = Rs[im].apply(D) + Pp[im]; msk = contact_mask(X, fixtures, TOL_SUP); C = X[msk]
                x = Rs[im].inv().apply(C.mean(0) - Pp[im]) if len(C) else np.full(3, np.nan)
                segs.append(dict(kind="pivot", angle=float(np.degrees(Rr.magnitude())), axis_obj=Rs[i0].inv().apply(_unit(Rr.as_rotvec())), x_obj=x,
                                 carrier="table" if len(C) and np.median(C[:, 2]) < TOL_SUP else ("fixture" if len(C) else "")))
        elif a["type"] == "slide":
            segs.append(dict(kind="slide", down_obj=Rs[0].inv().apply([0, 0, -1.0]), angle=0.0, axis_obj=np.full(3, np.nan)))
        else:                                    # carry (and the teacher path: no environment geometry in the plan)
            segs.append(dict(kind="free", angle=float(np.degrees((Rs[-1] * Rs[0].inv()).magnitude())), axis_obj=np.full(3, np.nan)))
        a["_cseg"] = segs; out += segs
    return out


def rank(seqs, arm, teacher, obj, fixtures):
    """constraints / physics: by the edit distance (seg_cost) of the sequence's planned segments to the teacher's segments,
    then the goal ranking's length; wrench / transitions: the goal ranking (planner.rank 'goal')."""
    from bdex.crt import planner as PL
    if not ARMS[arm]["rank"] or teacher is None or "phys" not in teacher:
        return PL.rank(seqs, "goal", teacher)
    T = teacher["phys"]["segments"]
    L = lambda s: len(s) + 0.01 * sum(len(a["path"][0]) for a in s)
    return sorted(seqs, key=lambda s: (round(_edit(T, plan_segments(s, obj, fixtures), seg_cost), 2), L(s)))


def rank_log(seqs, teacher, obj, fixtures):
    """Constraint distance of each (kept) sequence to the teacher's segments (search.json)."""
    if teacher is None or "phys" not in teacher:
        return None
    return [round(_edit(teacher["phys"]["segments"], plan_segments(s, obj, fixtures), seg_cost), 3) for s in seqs]


def alloc_bias(teacher, arm, pos, quat, segs, npts=50):
    """planner.allocate bias for the constraints / physics arms (None otherwise): per action j, the teacher's mean net hand
    wrench (object frame) over the progress bins the action spans (bins with the hand on), its line of action; per contact
    patch W_LOC * min(1, distance to the line / 3 cm) + W_DIR * (1 + n . F_hat) / 2 (0 when the push goes along the
    teacher's force), per grasp pair W_LOC * distance of its midpoint. No bias where the teacher's hand is off."""
    if arm not in ARMS or not ARMS[arm]["bias"] or teacher is None or "phys" not in teacher:
        return None
    from bdex.crt.overlay import progress
    P = teacher["phys"]["profile"]; nb = len(P["active"]); pr = progress(pos, quat); log = []

    def bias(j, scr):
        t0, t1 = segs[j]; i0, i1 = int(round(t0 * npts)), min(len(pr) - 1, int(round(t1 * npts)))
        k0, k1 = int(np.clip(pr[i0] * nb, 0, nb - 1)), int(np.clip(pr[i1] * nb, 0, nb - 1))
        ks = [k for k in range(k0, k1 + 1) if P["active"][k] and np.isfinite(P["F"][k]).all()]
        A = scr.atlas; nP = len(A["p"])
        if not ks:
            log.append(dict(action=j, bins=[k0, k1], line=None)); return np.zeros(nP), np.zeros(len(scr.pairs))
        ln = _line(P["F"][ks].mean(0), P["T"][ks].mean(0), np.asarray(scr.obj.com, float))
        if ln is None:
            log.append(dict(action=j, bins=[k0, k1], line=None)); return np.zeros(nP), np.zeros(len(scr.pairs))
        x0, d = ln
        dist = lambda X: np.linalg.norm((X - x0) - ((X - x0) @ d)[:, None] * d, axis=1)
        push = W_LOC * np.minimum(1.0, dist(A["p"]) / 0.03) + W_DIR * 0.5 * (1 + A["n"] @ d)
        grasp = W_LOC * np.minimum(1.0, dist(np.array([0.5 * (g["p1"] + g["p2"]) for g in scr.pairs])) / 0.03) if scr.pairs else np.zeros(0)
        best = int(np.argmin(push))
        log.append(dict(action=j, bins=[k0, k1], line=dict(point=_f(x0), dir=_f(d)), best_patch=dict(p=_f(A["p"][best]), n=_f(A["n"][best]), bias=_f(push[best]))))
        return push, grasp
    bias.log = log
    return bias


def score(task, tr, obj, teacher=None, use=(), fixtures=(), lam=LAM):
    """student.score plus the physics terms in `use` (wrench, transitions): J += lam * 3 * (1 - mean of their similarities);
    out["phys"] = all similarities. Without a physics term this is student.score unchanged."""
    from bdex.crt.student import score as base
    J, out = base(task, tr, obj, teacher, use)
    terms = [u for u in use if u in TERMS]
    if not terms or teacher is None:
        return J, out
    try:
        out["phys"] = compare(teacher["phys"], describe_trace(tr, obj, fixtures))
        s = float(np.mean([out["phys"]["sim_" + u] for u in terms]))
    except Exception as e:                       # an exploded rollout: the worst similarity, the error logged
        out["phys"] = dict(error=repr(e)[:200]); s = 0.0
    J += lam * 3.0 * (1.0 - s); out["J"] = float(J)
    return float(J), out


def annotate(H, trs, obj, teacher, fixtures):
    """Physics similarities of held-out rollouts (every arm; logged only) and their means for the summary."""
    if teacher is None or "phys" not in teacher:
        return {}
    for h, tr in zip(H, trs):
        if "phys" not in h:
            try:
                h["phys"] = compare(teacher["phys"], describe_trace(tr, obj, fixtures))
            except Exception as e:
                h["phys"] = dict(error=repr(e)[:200])
    m = lambda k: float(np.mean([h["phys"][k] for h in H if k in h["phys"]])) if any(k in h["phys"] for h in H) else None
    return {"phys_" + k: m("sim_" + k) for k in ("constraints", "wrench", "transitions")}


def log_fields(res):
    """CEM log entries of the physics similarities (only when a rollout has them)."""
    if not any("phys" in r[1] for r in res):
        return {}
    return dict(phys=[{k: v for k, v in r[1].get("phys", {}).items() if k.startswith("sim_") or k == "error"} for r in res])
