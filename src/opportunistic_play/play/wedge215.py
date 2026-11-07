"""Phase 2.15 environment-constraint tipping family ("wedge", user direction 2026-11-07): use the held tool to push the object's side INTO a fixture
(step or wall) and let the constraint turn it. Two stages, both expressed in the generic contact-screw theta of Phase 2.2 so that every consumer
(play pool, planner, graph transfer) handles them like any other contact:
  wedge_push  the object is not yet against the fixture: a horizontal push on the face that looks AWAY from the fixture, at a sampled height
              fraction of the object, toward the nearest fixture point, length = gap + a small overshoot (the push ends with the far bottom edge
              against the constraint).
  wedge_arc   the object touches / nearly touches the fixture: a rotation-following contact (arc.py machinery) about an axis along the fixture edge
              with the pivot taken from the fixture points the object is close to (pivot_for with the fixture), by an angle Phi drawn from the
              "push depth" parameter: deeper push = larger rotation (20-100 deg). Contact points are the side face away from the fixture at
              heights that give a tipping moment about the pivot (arc.contacts with its lever-arm and friction test).
Which stage applies is decided from the measured gap. Nothing is declared about the outcome; the branch's effect is measured as for any contact."""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import wxyz_to_R

TOUCH = 0.04                                                                   # m: below this gap the arc stage is drawn (the first part of the arc closes the gap)


def fixture_dir(gen, p):
    d, dist = gen._step_dir(np.asarray(p, float)) if getattr(gen, "step", None) else (None, None)
    return (None, None) if d is None else (np.asarray(d, float), float(dist))


def wedge_theta(gen, m, rng, depth=None, stage=None, p_arc=0.5):
    """One wedge theta (body frame) or None. depth in [0, 1] maps to the arc angle (20 -> 100 deg); stage forces 'push' or 'arc'."""
    d, dist = fixture_dir(gen, m["p"])
    if d is None or dist > 0.25:
        return None
    Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); obj = gen.obj; P, N = obj.surface_p, obj.surface_n; Nw = Rc.apply(N); Pw = Rc.apply(P) + p
    z0 = Pw[:, 2].min(); H = float(np.ptp(Pw[:, 2])); hfrac = (Pw[:, 2] - z0) / max(H, 1e-6)
    away = (Nw @ d) < -0.3                                                       # faces looking away from the fixture (loose for turned walls): the tool pushes toward it
    stage = stage or (("arc" if rng.random() < p_arc else "push") if dist < TOUCH else "push")
    if stage == "push":
        u = float(rng.uniform(0.5, 0.95)); cand = np.where(away & (np.abs(hfrac - u) < 0.15) & (Nw[:, 2] > -0.5))[0]   # upper half of the far face: a blocked bottom edge then gives a tipping moment
        if len(cand) == 0:
            cand = np.where(away & (hfrac > 0.5) & (Nw[:, 2] > -0.5))[0]
        if len(cand) == 0:
            return None
        depth = float(rng.uniform(0.0, 1.0)) if depth is None else float(depth)
        i = int(rng.choice(cand)); n_b = N[i]; a_b = -n_b; v_b = Rc.inv().apply(d); L = float(np.clip(dist + 0.04 + 0.12 * depth, 0.04, 0.26))   # push on past the constraint: deeper = more rotation (smoke 2: 42 deg peak at ~8 cm, fell back)
        return dict(s=P[i].copy(), a=a_b, v=v_b, L=L, delta=float(rng.uniform(0.004, 0.02)), ms=float(rng.choice([0.4, 0.6, 0.9])), w=np.array([0, 0, 1.0]), phi=0.0, v2=None, L2=0.0, leg2="none", s2=None, psi=float(rng.uniform(-np.pi, np.pi)), face=None, wedge="push", wedge_h=u, wedge_depth=depth)
    from opportunistic_play.play.arc import arc_theta, contacts, pivot_for
    u_w = np.cross(d, [0, 0, 1.0]); u_w = u_w / max(np.linalg.norm(u_w), 1e-9)   # axis along the fixture edge, horizontal
    q_w = pivot_for(obj, Rc, p, u_w, step=gen.step); com = Rc.apply(np.asarray(obj.hull.center_mass, float)) + p
    if float(np.dot(np.cross(u_w, com - q_w), d)) < 0:                            # sign: the centre of mass (above the pivot) moves TOWARD the fixture -> the object tips over the constrained edge
        u_w = -u_w
    depth = float(rng.uniform(0.0, 1.0)) if depth is None else float(depth); Phi = np.radians(30.0 + 70.0 * depth)
    idx, Vh = contacts(obj, Rc, p, q_w, u_w, rng, n=8)
    up = [i for i in idx if away[i] and hfrac[i] > 0.45]; idx = up or [i for i in idx if away[i] and hfrac[i] > 0.15]   # far face, upper half preferred (lever arm), any far-face height otherwise
    if not idx:
        return None
    i = int(idx[int(rng.integers(len(idx)))]); th = arc_theta(obj, Rc, p, q_w, u_w, Phi, i, Vh, rng); th.update(wedge="arc", wedge_depth=depth, L2=0.0, leg2="none", s2=None, psi=float(rng.uniform(-np.pi, np.pi)), face=None); return th


def goal_needs_face_change(obj, Rc, R_goal):
    down = np.array([0, 0, -1.0]); f = lambda Rm: int(np.argmax(obj.face_normals @ Rm.inv().apply(down))); return f(Rc) != f(R_goal)


def wedge_pool(gen, m, rng, n, R_goal=None):
    """n wedge thetas for the planner; for a face-change goal the arc direction that reduces the gravity-direction error is preferred (both signs kept)."""
    out = []; tries = 0
    while len(out) < n and tries < 4 * n:
        tries += 1; th = wedge_theta(gen, m, rng)
        if th is not None:
            out.append(th)
    return out


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Phase 2.15b scoop / lever family (user direction 2026-11-07 12:10: "a spoon or a fork can scoop the object against the fixture"). Indicated from the
# tool's geometry, never from its name: a thin end (tip cross-section min extent <= 2.0 cm over the last 3 cm, protrusion >= 6 cm; tooldesc215b.py)
# can reach the lowest part of the object's side next to the table. With the object against a fixture (the fixture blocks its far bottom edge), the
# tool contacts the near face LOW (height fraction 0.03-0.25) and follows an arc about the fixture-edge axis: the near bottom edge is lifted, the
# object pivots over its far bottom edge (a lever with the fixture as fulcrum). Stage scoop_push closes the gap first (low push toward the fixture).
SCOOP_TIP_CM = 2.0; SCOOP_PROTRUSION_CM = 6.0


def thin_end(gen):
    """Tool eligibility from collision geometry (cached on the generator)."""
    if getattr(gen, "_thin_end", None) is None:
        g = gen.g; B = np.asarray(g.body, float)
        if len(B) == 0:
            gen._thin_end = False
        else:
            z = B[:, 2]; tip = B[z > z.max() - 0.03]; ext = np.ptp(tip[:, :2], 0) if len(tip) else np.array([1.0, 1.0])
            gen._thin_end = bool(ext.min() <= SCOOP_TIP_CM / 100 + 1e-4 and float(g.protrusion) >= SCOOP_PROTRUSION_CM / 100); gen._tip_half = 0.5 * float(ext.min())
    return gen._thin_end


def scoop_theta(gen, m, rng, depth=None, stage=None):
    """One scoop theta (body frame) or None: thin-end tools only, fixture within 25 cm."""
    if not thin_end(gen):
        return None
    d, dist = fixture_dir(gen, m["p"])
    if d is None or dist > 0.25:
        return None
    Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); obj = gen.obj; P, N = obj.surface_p, obj.surface_n; Nw = Rc.apply(N); Pw = Rc.apply(P) + p
    z0 = Pw[:, 2].min(); H = float(np.ptp(Pw[:, 2])); hfrac = (Pw[:, 2] - z0) / max(H, 1e-6); away = (Nw @ d) < -0.3
    tipf = next((f["name"] for f in gen.g.faces if f["name"] in ("tip", "end")), None)
    stage = stage or ("arc" if dist < TOUCH else "push"); depth = float(rng.uniform(0.0, 1.0)) if depth is None else float(depth)
    # lowest contact the tool can make without its body entering the table: the tip's half thickness plus a margin (collision hulls are convex, so a
    # spoon's bowl is a 2 cm slab; the family then lifts by friction at the lowest feasible height rather than by hooking under the edge)
    h_min = (gen._tip_half + 0.006) / max(H, 1e-6); low = np.where(away & (hfrac > h_min) & (hfrac < h_min + 0.2) & (np.abs(Nw[:, 2]) < 0.6))[0]
    if len(low) == 0:
        low = np.where(away & (hfrac > h_min) & (hfrac < h_min + 0.35) & (np.abs(Nw[:, 2]) < 0.8))[0]
    if len(low) == 0:
        return None
    if stage == "push":
        i = int(rng.choice(low)); n_b = N[i]; a_b = -n_b; v_b = Rc.inv().apply(d); L = float(np.clip(dist + 0.03, 0.03, 0.22))
        return dict(s=P[i].copy(), a=a_b, v=v_b, L=L, delta=float(rng.uniform(0.004, 0.015)), ms=float(rng.choice([0.4, 0.6])), w=np.array([0, 0, 1.0]), phi=0.0, v2=None, L2=0.0, leg2="none", s2=None, psi=float(rng.uniform(-np.pi, np.pi)), face=tipf, wedge="scoop_push", wedge_h=float(hfrac[i]), wedge_depth=depth)
    from opportunistic_play.play.arc import arc_theta, contacts, pivot_for
    u_w = np.cross(d, [0, 0, 1.0]); u_w = u_w / max(np.linalg.norm(u_w), 1e-9); q_w = pivot_for(obj, Rc, p, u_w, step=gen.step); com = Rc.apply(np.asarray(obj.hull.center_mass, float)) + p
    if float(np.dot(np.cross(u_w, com - q_w), d)) < 0:
        u_w = -u_w
    Phi = np.radians(30.0 + 70.0 * depth); idx, Vh = contacts(obj, Rc, p, q_w, u_w, rng, n=8); lowset = set(int(x) for x in low)
    cand = [i for i in idx if int(i) in lowset] or [int(x) for x in rng.choice(low, size=min(4, len(low)), replace=False)]
    i = int(cand[int(rng.integers(len(cand)))])
    try:
        th = arc_theta(obj, Rc, p, q_w, u_w, Phi, i, Vh, rng)
    except Exception:
        return None
    th.update(wedge="scoop_arc", wedge_h=float(hfrac[i]), wedge_depth=depth, L2=0.0, leg2="none", s2=None, psi=float(rng.uniform(-np.pi, np.pi)), face=tipf); return th


def scoop_pool(gen, m, rng, n):
    out = []; tries = 0
    while len(out) < n and tries < 4 * n:
        tries += 1; th = scoop_theta(gen, m, rng)
        if th is not None:
            out.append(th)
    return out
