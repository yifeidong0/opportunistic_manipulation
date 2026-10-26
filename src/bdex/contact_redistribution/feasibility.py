"""Student wrench-feasibility RELAXATION (an LP per candidate contact): can the student's own contacts — one active contact at the
candidate (inside the pad friction cone, force-bounded) plus the passive sources (table support points, wall / ledge points, all
unilateral with friction cones) — produce the task-required moment about the pivot (W_required.tau_min, and up to tau_max) while the
object's motion is restricted to V and the contact requirements M hold? Outer approximation: no complementarity, no stick/slip switching,
pivot edge points instead of a line, the active force free inside its cone; a candidate that fails here is unlikely to work, a candidate
that passes still has to be verified in physics. Outputs the achievable moment interval W_student per candidate, the minimal active force
and the robustness margin, plus a false-rejection test on known successful plans.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog

from bdex.contact_redistribution.contacts import Contact, ContactAtlas
from bdex.contact_redistribution.schemas import _Json
from bdex.contact_redistribution.teacher_import import _cone_rows

G = 9.81


@dataclass
class Candidate(_Json):
    cid: int
    kind: str                      # push | press
    face: int
    s: float
    h: float
    p_obj: list
    n_obj: list
    delta: float                   # planner push direction: angle of the horizontal push from the inward face normal (push) / toward tip (press)
    elev: float                    # planner elevation of the push direction
    F: float                       # minimal active normal force that reaches tau_min (N); inf if infeasible
    tau_student: list              # [tau at F, tau at f_max]: the achievable pivot-moment interval (W_student)
    margin: float                  # min over passive contacts of (mu N - |f_t|) / (mu N) at the solution; 1 = far from slipping
    feasible: bool
    reason: str

    @classmethod
    def from_dict(cls, d):
        return cls(**d)


def passive_contacts(dims, Rw, pw, fixture: str, cfg: dict, pivot_edge: np.ndarray | None, tumble: bool):
    """World-frame passive contact points (point, inward normal of the SUPPORT acting on the object, mu)."""
    L, W, H = dims; half = np.array(dims) / 2
    out = []
    mu_t = float(cfg["ground"]["static_friction"])
    corners = np.array([[sx * L / 2, sy * W / 2, sz * H / 2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    cw = (Rw @ corners.T).T + pw
    low = cw[np.argsort(cw[:, 2])[:4]]
    if tumble and pivot_edge is not None:
        for q in pivot_edge:
            out.append(dict(p=q, n=np.array([0, 0, 1.0]), mu=mu_t, kind="pivot"))
    else:
        for q in low:
            out.append(dict(p=q, n=np.array([0, 0, 1.0]), mu=mu_t, kind="table"))
    if fixture in ("wall", "ledge", "corner"):
        w = cfg["wall"]; y_wall = float(w["y_wall"]); h_wall = float(w["ledge_height"] if fixture == "ledge" else w["height"])
        mu_w = 0.5 * (float(w["static_friction"]) + float(cfg["ground"]["static_friction"]))
        # two points on the object face nearest the wall, at the wall's height band
        face_pts = cw[np.argsort(-cw[:, 1])[:4]]
        for q in face_pts[:2]:
            qq = q.copy(); qq[2] = min(max(qq[2], 0.005), h_wall - 0.005)
            out.append(dict(p=qq, n=np.array([0, -1.0, 0]), mu=mu_w, kind="wall", gap=float(y_wall - q[1])))
    return out


def _lp(active_p, active_dir_basis, passives, mass, e, axis, tau_target, f_max, mu_pad, unwanted_dir=None, f_unwanted_max=None, minimize_active=True, passive_moment=True, drag_mu=None):
    """One LP. Variables: f_a (3, active contact force on the object), f_k (3 each passive). Equalities: force balance with gravity
    (quasi-static: inertial terms are carried by tau_target), moment about the pivot along `axis` = tau_target.
    Returns (ok, f_a, margin)."""
    k = len(passives); nv = 3 * (1 + k)
    A_eq, b_eq = [], []
    # force balance: f_a + sum f_k + m g = 0
    for d in range(3):
        row = np.zeros(nv); row[d] = 1.0
        for j in range(k):
            row[3 * (1 + j) + d] = 1.0
        A_eq.append(row); b_eq.append(mass * G if d == 2 else 0.0)
    # moment about the pivot along the axis: sum (p_i - e) x f_i . axis + (c - e) x (m g) . axis = tau_target  (gravity moment handled by caller via tau_target)
    row = np.zeros(nv)
    def cross_rows(p):
        r = p - e
        return np.array([[0, -r[2], r[1]], [r[2], 0, -r[0]], [-r[1], r[0], 0]])
    row[0:3] = axis @ cross_rows(active_p)
    for j in range(k):
        if passive_moment or passives[j]["kind"] not in ("table",):
            row[3 * (1 + j):3 * (1 + j) + 3] = axis @ cross_rows(passives[j]["p"])
    # passive friction cannot do positive work: for a yaw turn the table's tangential forces only resist (they are folded into tau_target
    # as the friction moment), so they are left out of the moment row; the wall / ledge reactions stay (they can be a pivot)
    A_eq.append(row); b_eq.append(tau_target)
    A_ub, b_ub = [], []
    # active cone: inward direction = -n (force on the object points into it)
    n_a, mu_a = active_dir_basis
    rows = _cone_rows(n_a, mu_a)
    blk = np.zeros((len(rows), nv)); blk[:, 0:3] = rows; A_ub.append(blk); b_ub.append(np.zeros(len(rows)))
    inward = -n_a / np.linalg.norm(n_a)
    blk = np.zeros((1, nv)); blk[0, 0:3] = inward; A_ub.append(blk); b_ub.append(np.array([f_max]))      # |f_n| <= f_max
    for j, pc in enumerate(passives):
        rows = _cone_rows(-pc["n"], pc["mu"])        # _cone_rows takes the OUTWARD object normal; the support pushes along +n
        blk = np.zeros((len(rows), nv)); blk[:, 3 * (1 + j):3 * (1 + j) + 3] = rows; A_ub.append(blk); b_ub.append(np.zeros(len(rows)))
    if drag_mu is not None:
        # a flat pad pushing a side face whose edge RISES during the tip drags the object down with kinetic friction: f_z <= -drag_mu * N
        # (measured: a horizontal top push was pinned, 32 N into the table). Without this the relaxation prefers side pushes that physics rejects.
        blk = np.zeros((1, nv)); blk[0, 2] = 1.0; blk[0, 0:3] += drag_mu * inward; A_ub.append(blk); b_ub.append(np.zeros(1))
    # passive contacts never inject energy: their moment about the pivot along the demanded rotation axis is <= 0 (they react / resist)
    for j in range(k):
        blk = np.zeros((1, nv)); blk[0, 3 * (1 + j):3 * (1 + j) + 3] = axis @ cross_rows(passives[j]["p"]); A_ub.append(blk); b_ub.append(np.zeros(1))
    if unwanted_dir is not None and f_unwanted_max is not None:
        blk = np.zeros((2, nv)); blk[0, 0:3] = unwanted_dir; blk[1, 0:3] = -unwanted_dir; A_ub.append(blk); b_ub.append(np.array([f_unwanted_max, f_unwanted_max]))
    c = np.zeros(nv); c[0:3] = inward if minimize_active else 0.0
    res = linprog(c, A_ub=np.concatenate(A_ub), b_ub=np.concatenate(b_ub), A_eq=np.array(A_eq), b_eq=np.array(b_eq), bounds=[(None, None)] * nv, method="highs")
    if not res.success:
        return False, None, 0.0
    f_a = res.x[0:3]
    margins = []
    for j, pc in enumerate(passives):
        f = res.x[3 * (1 + j):3 * (1 + j) + 3]; N = float(f @ pc["n"]); ft = float(np.linalg.norm(f - N * pc["n"]))
        margins.append((pc["mu"] * N - ft) / (pc["mu"] * N + 1e-6) if N > 1e-6 else 1.0)
    return True, f_a, float(min(margins)) if margins else 1.0


def screen_phase(W_required: dict, V: dict, M: dict, atlas: ContactAtlas, Rw, pw, fixture: str, cfg: dict, mass: float,
                 effector: str = "jaw", mu_pad: float = 3.0, f_max: float = 60.0, goal_type: str = "flip", top_n: int = 8,
                 rising_push: bool = False) -> list[Candidate]:
    # mu_pad = 3.0 (71 deg half-angle): the effector can orient its pad, so the active force direction is only required to point into the
    # object (relaxation); the executor realises the direction by its push direction delta / elevation, physics decides whether it sticks
    """Rank the atlas contacts by the LP relaxation for one phase. Rw, pw: object pose at the phase start (world)."""
    axis = np.asarray(V["axis_world"], float); tip = np.asarray(V["tip_world"], float)
    tumble = goal_type == "flip"
    dims = atlas.dims
    if atlas.mesh is not None and dims is None:
        dims = atlas.mesh.extents.tolist()
    # pivot edge (world) for the student's object: lowest edge toward tip (bounding box; for a mesh the box of its extents)
    L, W, H = dims
    corners = np.array([[sx * L / 2, sy * W / 2, sz * H / 2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    cw = (Rw @ corners.T).T + pw
    score = cw[:, 2] - 1e-3 * (cw @ tip); edge = cw[np.argsort(score)[:2]]; e = edge.mean(0) if tumble else pw.copy()
    if not tumble:
        e[2] = 0.0
    tau_g = float(np.cross(pw - e, [0, 0, -mass * G]) @ axis)
    passives = passive_contacts(dims, Rw, pw, fixture, cfg, edge, tumble)
    tau_min = float(W_required["tau_min"]); tau_max = float(W_required["tau_max"])
    # W_required.tau_min is the CONTACT moment that starts the motion (= -tau_g for a tumble); the LP's moment row contains the contacts only,
    # so the target is tau_min itself. drag_mu: pad friction coupling for side pushes while the pushed edge rises (tumble only).
    unwanted = np.array([-tip[1], tip[0], 0.0]) if tumble else None
    drag = 1.25 if tumble else None          # PhysX averages the pad (2.0) and object (0.5) friction
    if rising_push:
        # the executor can raise the pad while it pushes (elevation > 0), following the face as its edge rises: the pad then does not
        # drag the object down, so the drag coupling (measured for flat, non-rising pushes) is dropped and the push may rise up to 1 rad
        drag = None
    out = []
    for c in atlas.contacts:
        kind = atlas.pushable(c, Rw)
        if kind is None:
            out.append(Candidate(c.cid, "none", c.face, c.s, c.h, c.p_obj, c.n_obj, 0.0, 0.0, float("inf"), [0.0, 0.0], 0.0, False, "faces down")); continue
        pw_c, nw, t1w, t2w = atlas.world(c, Rw, pw)
        # effector constraint: a side push cannot rise with the edge (pad strip extends upward); a press comes from above
        ok1, fa, mg = _lp(pw_c, (nw, mu_pad), passives, mass, e, axis, tau_min, f_max, mu_pad, unwanted, W_required.get("f_unwanted_max"), passive_moment=tumble, drag_mu=(drag if kind == "push" else None))
        if not ok1:
            out.append(Candidate(c.cid, kind, c.face, c.s, c.h, c.p_obj, c.n_obj, 0.0, 0.0, float("inf"), [0.0, 0.0], 0.0, False, "no cone-feasible force reaches tau_min")); continue
        F = float(-fa @ nw)
        okmax, famax, _ = _lp(pw_c, (nw, mu_pad), passives, mass, e, axis, tau_max, f_max, mu_pad, unwanted, W_required.get("f_unwanted_max"), passive_moment=tumble, drag_mu=(drag if kind == "push" else None))
        tau_hi = tau_max if okmax else tau_min
        # planner parametrisation of the active force direction
        d = -fa / (np.linalg.norm(fa) + 1e-9)             # direction the effector pushes = direction of the force on the object
        if kind == "press":
            horiz = np.linalg.norm(d[:2]); delta = float(np.arctan2(d[1], d[0])) if horiz > 1e-6 else float(np.arctan2(tip[1], tip[0]))
            elev = float(np.clip(np.arctan2(horiz, max(-d[2], 1e-6)), 0.0, 1.0))
        else:
            n_in = -nw; n_in[2] = 0; n_in /= np.linalg.norm(n_in) + 1e-9
            dh = d.copy(); dh[2] = 0; dh /= np.linalg.norm(dh) + 1e-9
            delta = float(np.arctan2(n_in[0] * dh[1] - n_in[1] * dh[0], n_in @ dh))
            elev = float(np.clip(np.arctan2(d[2], np.linalg.norm(d[:2])), -0.3, 1.0 if rising_push else 0.1))     # pad geometry: a flat side push may not rise faster than 0.1 rad
        feasible = F <= f_max
        face_id = c.face if c.face >= 0 else 6 + c.cid          # mesh patches are addressed as faces 6.. by the executor
        out.append(Candidate(c.cid, kind, face_id, c.s, c.h, c.p_obj, c.n_obj, delta, elev, F, [tau_min, tau_hi], mg, feasible, "ok" if feasible else "needs more than f_max"))
    feas = sorted([c for c in out if c.feasible], key=lambda c: (c.F, -c.margin))
    return feas + [c for c in out if not c.feasible]          # all feasible candidates, best first (the caller takes top_n for the prior)


def false_rejection(known: list[dict], atlas: ContactAtlas, screened: list[Candidate], tol_s=0.25, tol_h=0.12) -> dict:
    """known: [{"face","s","h","name"}] plans that succeeded in physics. A known plan counts as rejected if no feasible candidate lies on
    its face within (tol_s, tol_h) of its contact point."""
    feas = [c for c in screened if c.feasible]
    rows = []
    for k in known:
        near = [c for c in feas if c.face == k["face"] and abs(c.s - k["s"]) <= tol_s and abs(c.h - k["h"]) <= tol_h]
        rows.append(dict(name=k["name"], face=k["face"], s=k["s"], h=k["h"], accepted=bool(near), nearest_F=min((c.F for c in near), default=None)))
    n = len(rows); rej = sum(1 for r in rows if not r["accepted"])
    return dict(rows=rows, n=n, rejected=rej, false_rejection_rate=(rej / n) if n else 0.0)
