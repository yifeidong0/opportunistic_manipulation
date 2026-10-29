"""Contact-role allocation and contact-transition planning for one student (the simplified pipeline).

1. Transition search over stable object states: from a resting pose the object can be tipped over an edge of its support
   polygon (pivot), slid on its support (toward the goal region or a fixture), rolled over a fixture edge (climb, spheres),
   or carried (only if the effector can grasp it). Each action ends in a resting state; sequences that reach the goal are
   candidates. The teacher enters only as a ranking prior (its sequence of contact roles, its resting subgoals) and as a
   soft term of the cost J; the goal is always required.
2. Contact-role allocation: for each action the planned object path is screened by the wrench LP (bdex.gct.planner.Screen:
   environment contacts from geometry, robot contact from the object's contact atlas and the effector's faces); the
   environment takes the support / pivot / guide roles the path implies, the robot the drive role.
3. Transition validation: each action is executed alone from its start state in physics (short rollout) with its best
   LP contacts; the first contact whose rollout ends in the action's resting state is kept.
4. Refinement: CEM over the continuous contact and timing parameters of the whole program on full rollouts, cost
   J = J_goal + J_risk (+ 0.5 J_contact + 0.3 J_ref for teacher-informed arms), then robust selection and held-out starts.
"""

from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

from bdex.crt import primitives as P
from bdex.crt.tasks import MU_ENV, TASKS, evaluate
from bdex.gct.motion import R_to_wxyz, kinematics, wxyz_to_R
from bdex.gct.planner import INF, Screen, in_boxes

DUR_PIVOT = 1.4          # teacher-time seconds per 90 deg (the executor slows by plan["s"])
DUR_SLIDE = 1.2          # per 10 cm
DUR_CARRY = 3.0
NPTS = 50                # path samples per second
WS = dict(x=(-0.45, 0.30), y=(-0.30, 0.30))


class Action(dict):
    pass


def surface_pts(obj, n=400):
    """Dense surface samples (object frame) for collision checks: a box's hull has only its 8 corners."""
    if getattr(obj, "_surf_pts", None) is None:
        if obj.radius is not None:
            obj._surf_pts = obj.hull_pts
        else:
            import trimesh
            pts, _ = trimesh.sample.sample_surface_even(obj.surface(), n, seed=0)
            obj._surf_pts = np.concatenate([obj.hull_pts, pts])
    return obj._surf_pts


def dense_pts(obj, n=6000):
    """Denser surface samples (object frame) for contact sets: a box leaning on a stop edge, rest checks."""
    if getattr(obj, "_dense_pts", None) is None:
        if obj.radius is not None:
            obj._dense_pts = obj.hull_pts
        else:
            import trimesh
            pts, _ = trimesh.sample.sample_surface_even(obj.surface(), n, seed=0)
            obj._dense_pts = np.concatenate([obj.hull_pts, pts])
    return obj._dense_pts


def _settle(obj, p, Rm, fixtures):
    X = Rm.apply(surface_pts(obj)) + np.asarray(p); z = P.support_height(X, fixtures)
    p = np.asarray(p, float).copy(); p[2] += z - X[:, 2].min() + 0.0005
    return p


def _blocked(obj, Pp, Pq, fixtures, every=4, margin=-0.001):
    if not fixtures:
        return False
    S = surface_pts(obj)
    for i in list(range(0, len(Pp), every)) + [len(Pp) - 1]:
        X = wxyz_to_R(Pq[i]).apply(S) + Pp[i]
        if in_boxes(X, fixtures, margin).any():
            return True
    return False


def _in_ws(p):
    return WS["x"][0] <= p[0] <= WS["x"][1] and WS["y"][0] <= p[1] <= WS["y"][1]


def goal_point(task, p):
    g = TASKS[task]["goal"]
    if "center" in g:
        return np.array([g["center"][0], g["center"][1]])
    if "y_max" in g:
        return np.array([0.5 * sum(g["x_range"]), g["y_max"] - 0.02])
    if "x_range" in g:
        return np.array([np.clip(p[0], *g["x_range"]), p[1]])
    return None


MAX_CHAIN = 3            # pivots merged into one action while the landings are not rests
# oct29 opt-in (plan.py --sphere-frame): for a sphere, the robot's contact is planned and executed in a frame that translates
# with the ball but does not roll with it (the climb's reference rolls the ball by more than 100 deg, and a push point and
# direction anchored in the object frame turn with it: the robot ends up pushing from above / downward, stalls and > 80 N).
# The environment contacts keep the rolling reference (the wrench LP's twist), only the robot patches use the start rotation.
SPHERE_FIXED_FRAME = False


def _pivot_chain(obj, p, Rm, d, Pe, a, fixtures):
    """Pivot about (Pe, a) toward d to the next contact; a landing that is not a static rest (COM beyond, or within the
    stability margin of, the new support's far side along d: a plate balanced on its edge) continues over the next edge in
    the same direction, merged into one action. Returns [(P, a, angle)] or None (the landing would fall back or sideways,
    or never rests)."""
    S, D = surface_pts(obj), dense_pts(obj)
    ang = P.landing_angle(obj, p, Rm, Pe, a, fixtures, pts=S, tight=True)
    if ang > np.deg2rad(182) or ang < np.deg2rad(30):
        return None
    chain = [(np.asarray(Pe, float), np.asarray(a, float), float(ang))]
    Rr = R.from_rotvec(ang * a / np.linalg.norm(a)); pe = Rr.apply(np.asarray(p) - Pe) + Pe; Re = Rr * Rm
    pn = _settle(obj, pe, Re, fixtures)
    while True:
        stable, slack = P.rest_margin(obj, pn, Re, fixtures, D, d)
        if stable:
            break
        if slack >= 0 or len(chain) >= MAX_CHAIN:
            return None
        if not any(d @ e > 0.98 for e in P.support_directions(obj, pn, Re, fixtures=fixtures, pts=D)):
            return None                                       # no pivot line facing d (as for the first pivot in successors)
        P2, a2 = P.tip_edge(obj, pn, Re, d, fixtures, pts=D)
        g = P.landing_angle(obj, pn, Re, P2, a2, fixtures, pts=S, tight=True)
        if g < np.deg2rad(5) or sum(c[2] for c in chain) + g > np.deg2rad(182):
            return None
        P2 = P2 - (pn - pe)                                   # the chain runs on the unsettled poses
        chain.append((P2, np.asarray(a2, float), float(g)))
        Rr = R.from_rotvec(g * a2 / np.linalg.norm(a2)); pe = Rr.apply(pe - P2) + P2; Re = Rr * Re
        pn = _settle(obj, pe, Re, fixtures)
    return chain


def _wall_pivot(obj, p, Rm, d, Pe, a, fixtures, reach=0.006):
    """Tip toward d against a wall the object touches (a fixture face facing -d within `reach` of the object's front, as high
    as the object, overlapping it sideways): the tip about (Pe, a) is blocked at once, but the object turns the same way with
    its pivot edge sliding back on the support and its top edge sliding down the wall (a ladder: the near side is lifted,
    the object ends on the face that touched the wall). Path: the tip shifted against d so the object stays 0.5 mm off the
    wall plane, up to the landing angle without the wall; the landing must be a rest. Returns (Pp, Pq, angle, wall) or None."""
    S = surface_pts(obj); X = Rm.apply(S) + np.asarray(p); front = float((X @ d).max()); ax = int(np.argmax(np.abs(d[:2])))
    for f in fixtures:
        c, h = np.asarray(f["center"], float), np.asarray(f["half"], float); o = 1 - ax
        if f.get("yaw", 0.0) or abs(d[ax]) < 0.98 or c[2] + h[2] < X[:, 2].max() + 0.005 or c[2] - h[2] > X[:, 2].min() + 0.003:
            continue
        plane = float(np.sign(d[ax]) * c[ax] - h[ax])                  # the wall face looking back at the object, along d
        if not -0.001 <= plane - front <= reach or X[:, o].max() <= c[o] - h[o] or X[:, o].min() >= c[o] + h[o]:
            continue
        ang = P.landing_angle(obj, p, Rm, Pe, a, [g for g in fixtures if g is not f], pts=S, tight=True)
        if not np.deg2rad(30) <= ang <= np.deg2rad(120):
            return None
        n = max(8, int(DUR_PIVOT * ang / (np.pi / 2) * NPTS))
        Pp, Pq = P.pivot_path(p, Rm, Pe, a, ang, n)
        for i in range(n):
            Pp[i] -= max(0.0, float((wxyz_to_R(Pq[i]).apply(S) @ d).max() + Pp[i] @ d) - (plane - 0.0005)) * d
        Rn = wxyz_to_R(Pq[-1]); pn = _settle(obj, Pp[-1], Rn, fixtures)
        if not P.rest_margin(obj, pn, Rn, fixtures, dense_pts(obj), d)[0]:
            return None
        return Pp, Pq, float(ang), f["name"]
    return None


def successors(obj, p, Rm, fixtures, task, can_grasp=False, grasp_ok=None):
    out = []
    if obj.radius is None:
        D = dense_pts(obj)                       # support from dense samples where the hull corners give none (leaning)
        sd = P.support_directions(obj, p, Rm, fixtures=fixtures, pts=D)
        dirs = list(sd)
        for w in ((1.0, 0, 0), (-1.0, 0, 0), (0, 1.0, 0), (0, -1.0, 0)):           # fixture pivots in the world directions too
            if all(np.asarray(w) @ d < 0.98 for d in dirs):
                dirs.append(np.asarray(w))
        for d in dirs:
            Pe, a = P.tip_edge(obj, p, Rm, d, fixtures, pts=D)
            own = [(Pe, a, "edge")] if any(d @ e > 0.98 for e in sd) else []
            for (Pe, a, about) in own + P.fixture_pivots(obj, p, Rm, d, fixtures):
                # oct29 (planner v3): a fixture edge more than 1.5 mm ahead is first reached by a short slide (the pivot about an
                # edge the object does not touch has no contact there, and the LP rejects it); the hand-made stops sit 1 mm ahead
                p_s, pre = p, None
                if about != "edge":
                    gap = float(np.asarray(Pe, float) @ np.asarray(d, float) - (P.world_hull(obj, p, Rm) @ np.asarray(d, float)).max())
                    if gap > 0.0015:
                        sh = (gap - 0.0005) * np.asarray(d, float); sh[2] = 0.0; p_s = np.asarray(p, float) + sh
                        pre = P.slide_path(p, Rm, sh[:2], 0.0, max(4, int(0.5 * NPTS)))
                        if _blocked(obj, pre[0][:-1], pre[1][:-1], fixtures):
                            continue
                chain = _pivot_chain(obj, p_s, Rm, d, Pe, a, fixtures)
                wp = _wall_pivot(obj, p, Rm, d, Pe, a, fixtures) if chain is None and about == "edge" else None
                if chain is None and wp is None:
                    continue
                if wp is not None:                       # a wall flush ahead blocks the tip: turn with the top sliding down it
                    Pp, Pq, ang, wname = wp; chain = [(Pe, a, ang)]; about = "edge, down " + wname
                else:
                    ang = sum(c[2] for c in chain)
                    n = max(8, int(DUR_PIVOT * ang / (np.pi / 2) * NPTS))
                    Pp, Pq = P.pivot_path(p_s, Rm, Pe, a, ang, n) if len(chain) == 1 else P.pivot_chain_path(p_s, Rm, chain, n)
                    if pre is not None:                  # slide into contact, then the pivot (quaternion signs kept continuous)
                        Pp = np.concatenate([pre[0][:-1], Pp]); Pq = np.concatenate([pre[1][:-1], Pq])
                        for i in range(1, len(Pq)):
                            if Pq[i] @ Pq[i - 1] < 0:
                                Pq[i] = -Pq[i]
                        about = "%s (slid %.0f mm)" % (about, 1000 * gap)
                if _blocked(obj, Pp[:-2], Pq[:-2], fixtures):
                    continue
                Rn = wxyz_to_R(Pq[-1]); pn = _settle(obj, Pp[-1], Rn, fixtures)
                if _in_ws(pn):
                    # a push can drive a tip up to the balance point (the first landing) and let it fall on; a first landing
                    # beyond ~120 deg needs a grasp to carry it, so jaws also get the grasp-driven pivot
                    kw = dict(type="pivot", dir=d.tolist(), about=about, angle=float(ang), path=(Pp, Pq), p1=pn, R1=Rn)
                    if len(chain) > 1:
                        kw["chain_deg"] = [float(np.degrees(c[2])) for c in chain]
                    if chain[0][2] <= np.deg2rad(120):
                        out.append(Action(kw, kind="push"))
                    if can_grasp:
                        out.append(Action(kw, kind="grasp"))
    else:
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)):
            from bdex.crt.teacher import climb_path
            edges = [e for e in P.fixture_edges(fixtures) if e["normal"] @ np.asarray(d, float) < -0.9 and (e["p"] - p) @ np.asarray(d, float) > 0]
            if not edges:
                continue
            Pp, Pq = climb_path(obj, p, Rm, d, fixtures, int(3.0 * NPTS))
            if Pp[-1][2] - p[2] < 0.02:
                continue
            pn = _settle(obj, Pp[-1], wxyz_to_R(Pq[-1]), fixtures)
            out.append(Action(type="climb", dir=list(d), path=(Pp, Pq), p1=pn, R1=wxyz_to_R(Pq[-1]), kind="push"))
    # slides: toward the goal region and toward nearby fixtures (until 3 mm before contact)
    targets = []
    gp = goal_point(task, p)
    if gp is not None and np.linalg.norm(gp - p[:2]) > 0.02:
        targets.append(("goal", gp - p[:2]))
    X = P.world_hull(obj, p, Rm)
    for f in fixtures:
        c, h = np.asarray(f["center"]), np.asarray(f["half"])
        if c[2] + h[2] < 0.004 or f["name"] in ("platform", "step1", "step2") or "roof" in f["name"]:
            continue
        for ax in (0, 1):
            for s in (1, -1):
                face = c[ax] - s * h[ax]
                gap = (face - X[:, ax].max()) if s > 0 else (X[:, ax].min() - face)
                other = 1 - ax
                overlap = X[:, other].max() > c[other] - h[other] and X[:, other].min() < c[other] + h[other]
                if 0.005 < gap < 0.15 and overlap:
                    v = np.zeros(2); v[ax] = s * (gap - 0.003); targets.append((f"to_{f['name']}", v))
    # overhang slides: an object resting on a fixture top (a platform) is slid over its edge until a third of the object
    # overhangs (the centre of mass stays on the support) - the edge becomes graspable or a pivot
    for f in fixtures:
        c, h = np.asarray(f["center"]), np.asarray(f["half"]); top = c[2] + h[2]
        if abs(X[:, 2].min() - top) > 0.004:
            continue
        for ax in (0, 1):
            for sgn in (1, -1):
                edge = c[ax] + sgn * h[ax]; ext = X[:, ax].max() - X[:, ax].min()
                front = X[:, ax].max() if sgn > 0 else X[:, ax].min()
                shift = (edge + sgn * ext / 3) - front
                if sgn * shift > 0.01:
                    v = np.zeros(2); v[ax] = shift; targets.append((f"over_{f['name']}_edge", v))
    for name, v in targets:
        L = float(np.linalg.norm(v))
        if L < 0.01:
            continue
        over = name.startswith("over_")              # an overhang slide cut to 16 cm would not overhang: full length or none
        if over and L > 0.25:
            continue
        v = v if over else v * min(1.0, 0.16 / L)
        n = max(8, int(DUR_SLIDE * max(0.5, np.linalg.norm(v) / 0.1) * NPTS))
        Pp, Pq = P.slide_path(p, Rm, v, 0.0, n)
        if (over and not _in_ws(Pp[-1])) or _blocked(obj, Pp[:-1], Pq[:-1], fixtures):
            continue
        out.append(Action(type="slide", to=name, dxy=v.tolist(), path=(Pp, Pq), p1=Pp[-1].copy(), R1=Rm, kind="push"))
    if can_grasp and (grasp_ok is None or grasp_ok):
        g = TASKS[task]["goal"]
        if "up" in g:
            u = Rm.apply(np.asarray(g["up"], float)); ax = np.cross(u, [0, 0, 1.0])
            Rg = (R.from_rotvec(ax / np.linalg.norm(ax) * np.arccos(np.clip(u[2], -1, 1))) if np.linalg.norm(ax) > 1e-6 else (R.identity() if u[2] > 0 else R.from_rotvec([np.pi, 0, 0]))) * Rm
            gp2 = goal_point(task, p); pg = np.array([gp2[0], gp2[1], 0.0]) if gp2 is not None else p.copy()
            pg = _settle(obj, pg, Rg, fixtures)
            # lift enough that the object, turned to its goal orientation, clears every fixture top by 2 cm
            zg = (Rg.apply(obj.hull_pts)[:, 2] + pg[2]).min(); tops = [f["center"][2] + f["half"][2] for f in fixtures] or [0.0]
            lift = max(0.06, max(tops) + 0.02 - zg)
            Pp, Pq = P.carry_path(p, Rm, pg, Rg, lift, int(DUR_CARRY * NPTS))
            if not _blocked(obj, Pp[2:-2], Pq[2:-2], fixtures):
                out.append(Action(type="carry", path=(Pp, Pq), p1=pg, R1=Rg, kind="grasp"))
    return out


def _key(p, Rm):
    up = Rm.apply([0, 0, 1.0]); x = Rm.apply([1.0, 0, 0])
    return tuple(np.round(np.concatenate([p[:2] / 0.015, up * 3, x * 2])).astype(int))


LAST_SEARCH = {}         # stats of the last search() call (nodes, states expanded, cut by max_nodes)


def search(obj, p0, R0, fixtures, task, depth=3, can_grasp=False, max_nodes=5000, stats=None):
    """Breadth-first search over resting states; returns the action sequences that reach the goal (shortest first).
    A state is expanded once, but every driving variant of the motion that first reached it (the push- and the
    grasp-driven pivot of the same tip) is kept: sequences are expanded over the variants of each step at the end, so a
    grasp can lift or turn the object before a later action. max_nodes bounds the generated actions (logged if hit)."""
    import itertools
    import time
    t0 = time.time()
    frontier = [(p0, R0, [])]; seen = {_key(p0, R0)}; goals = []; nodes = 0; expanded = 0; cut = False; lev = 0
    for lev in range(depth):
        nxt = []
        for p, Rm, seq in frontier:
            if nodes >= max_nodes:
                cut = True; break
            expanded += 1; steps = {}
            for a in successors(obj, p, Rm, fixtures, task, can_grasp):
                nodes += 1
                sk = (_key(a["p1"], a["R1"]), describe([a], kinds=False))     # same motion, other driving kind: 2 variants
                if sk in steps:
                    if all(b["kind"] != a["kind"] for b in steps[sk]):
                        steps[sk].append(a)
                    continue
                steps[sk] = [a]
            for (k, _), step in steps.items():
                a = step[0]; s2 = seq + [step]
                if evaluate(task, a["p1"], R_to_wxyz(a["R1"]))["success"]:
                    goals.append(s2); continue
                if k in seen or a["type"] == "carry":
                    continue
                seen.add(k); nxt.append((a["p1"], a["R1"], s2))
        frontier = nxt
        if cut or not frontier:
            break
    out = [list(v) for s in goals for v in itertools.product(*s)]
    st = dict(nodes=nodes, expanded=expanded, states=len(seen), depth_reached=lev + 1, cut=cut, goal_paths=len(goals),
              sequences=len(out), time_s=round(time.time() - t0, 2))
    LAST_SEARCH.clear(); LAST_SEARCH.update(st)
    if stats is not None:
        stats.update(st)
    print("search: %(nodes)d actions from %(expanded)d expanded states (%(states)d distinct), depth %(depth_reached)d, "
          "cut by max_nodes %(cut)s, %(goal_paths)d goal paths -> %(sequences)d sequences, %(time_s).1f s" % st, flush=True)
    return out


def direct(obj, p0, R0, fixtures, task, depth=None, can_grasp=False):
    """Ablation no_search: no transition search and no resting-state primitives, one action straight from the start to the
    goal: orientation slerped to the goal's up-axis class by the minimal rotation (as the carry action; upside down: about
    world x), the position linear to the goal point, every pose resting on its support (_settle: lowest point on the table
    or the platform it stands on; fixtures in the way are not avoided), min-jerk progress, DUR_PIVOT per 90 deg or
    DUR_SLIDE per 10 cm, whichever is longer. A push variant (and a grasp variant if the effector can grasp). [] if the end
    pose misses the goal. depth: unused (search() signature)."""
    import time
    from scipy.spatial.transform import Slerp
    t0 = time.time(); g = TASKS[task]["goal"]; Rg = R0; out = []
    if "up" in g:
        u = R0.apply(np.asarray(g["up"], float)); ax = np.cross(u, [0, 0, 1.0])
        Rg = (R.from_rotvec(ax / np.linalg.norm(ax) * np.arccos(np.clip(u[2], -1, 1))) if np.linalg.norm(ax) > 1e-6 else (R.identity() if u[2] > 0 else R.from_rotvec([np.pi, 0, 0]))) * R0
    gp = goal_point(task, p0); p1 = np.array([gp[0], gp[1], p0[2]]) if gp is not None else np.asarray(p0, float).copy()
    ang = (Rg * R0.inv()).magnitude(); L = float(np.linalg.norm(p1[:2] - np.asarray(p0)[:2]))
    n = max(8, int(max(DUR_PIVOT * ang / (np.pi / 2), DUR_SLIDE * L / 0.1) * NPTS)); sv = P.min_jerk(np.linspace(0, 1, n))
    Rs = Slerp([0, 1], R.concatenate([R0, Rg]))(sv); Pp = np.asarray(p0, float) + np.outer(sv, p1 - np.asarray(p0, float))
    Pp = np.array([_settle(obj, Pp[i], Rs[i], fixtures) for i in range(n)]); Pp, Pq = P._path(Pp, Rs)
    if evaluate(task, Pp[-1], Pq[-1])["success"]:
        kw = dict(type="direct", angle=float(ang), path=(Pp, Pq), p1=Pp[-1].copy(), R1=Rg)
        out = [[Action(kw, kind="push")]] + ([[Action(kw, kind="grasp")]] if can_grasp else [])
    st = dict(nodes=len(out), expanded=1, states=1, depth_reached=1, cut=False, goal_paths=int(bool(out)), sequences=len(out),
              time_s=round(time.time() - t0, 2), direct=True)
    LAST_SEARCH.clear(); LAST_SEARCH.update(st)
    print("direct (no search): %.0f deg, %.1f cm, %d samples -> %d sequences" % (np.degrees(ang), 100 * L, n, len(out)), flush=True)
    return out


def describe(seq, kinds=True):
    """One line per sequence; a pivot merged over several edges shows its parts (97+83), a grasp-driven pivot [grasp]."""
    out = []
    for a in seq:
        if a["type"] == "pivot":
            s = "tip %s over %s %.0f deg" % (np.round(a["dir"][:2], 2).tolist(), a.get("about", "edge"), np.degrees(a["angle"]))
            if a.get("chain_deg"):
                s += " (%s)" % "+".join("%.0f" % g for g in a["chain_deg"])
            out.append(s + (" [grasp]" if kinds and a.get("kind") == "grasp" else ""))
        elif a["type"] == "slide":
            out.append("slide %s %.0f cm" % (a["to"], 100 * np.linalg.norm(a["dxy"])))
        else:
            out.append(a["type"])
    return " -> ".join(out)


ABSTRACT = dict(pivot="pivot", climb="pivot", slide="slide", carry="carry", follow="follow", direct="follow")


def rank(seqs, arm, teacher):
    """Order candidate sequences: goal = shortest; roles = closest abstract action sequence to the teacher's; subgoals =
    resting states closest to the teacher's resting subgoals; all = roles + subgoals."""
    def L(s):
        return len(s) + 0.01 * sum(len(a["path"][0]) for a in s)

    def role_d(s):
        a = [ABSTRACT[x["type"]] for x in s]; b = teacher["types"]
        n, m = len(a), len(b); D = np.zeros((n + 1, m + 1)); D[:, 0] = np.arange(n + 1); D[0, :] = np.arange(m + 1)
        for i in range(1, n + 1):
            for j in range(1, m + 1):
                D[i, j] = min(D[i - 1, j] + 1, D[i, j - 1] + 1, D[i - 1, j - 1] + (a[i - 1] != b[j - 1]))
        return D[n, m]

    def sub_d(s):
        if not teacher["subgoals"]:
            return 0.0
        st = [(a["p1"], a["R1"]) for a in s]
        d = 0.0
        for gp, gq in teacher["subgoals"]:
            gR = wxyz_to_R(gq)
            d += min(np.linalg.norm(np.asarray(p)[:2] - np.asarray(gp)[:2]) / 0.03 + np.degrees(np.arccos(np.clip(Rm.apply([0, 0, 1.0]) @ gR.apply([0, 0, 1.0]), -1, 1))) / 20
                     for p, Rm in st)
        return d / len(teacher["subgoals"])
    if arm in ("goal", "traj") or teacher is None:
        key = L
    elif arm == "roles":
        key = lambda s: (role_d(s), L(s))
    elif arm == "subgoals":
        key = lambda s: (round(sub_d(s), 1), L(s))
    else:
        key = lambda s: (role_d(s) + round(sub_d(s), 1), L(s))
    return sorted(seqs, key=key)


# ------------------------------------------------------------------------------------------------ path, screen, plan

def program_path(seq, p0, R0):
    """Concatenated object path of a sequence (t, pos, quat) and the [t0, t1] of each action (teacher time)."""
    P_, Q_, segs, t = [], [], [], 0.0
    for a in seq:
        Pp, Pq = a["path"]; n = len(Pp); T = (n - 1) / NPTS
        P_.append(Pp); Q_.append(Pq); segs.append((t, t + T)); t += T + 1.0 / NPTS
    pos = np.concatenate(P_); quat = np.concatenate(Q_)
    for i in range(1, len(quat)):
        if quat[i] @ quat[i - 1] < 0:
            quat[i] = -quat[i]
    tt = np.arange(len(pos)) / NPTS
    return tt, pos, quat, segs


def make_ref(t, pos, quat):
    v, w, a, al = kinematics(t, pos, quat)
    return dict(t=t, pos=pos, quat=quat, v=v, w=w, a=a, alpha=al, manip=np.ones(len(t), bool), W=np.zeros((len(t), 6)))


def allocate(obj, eff, ref, segs, seq, fixtures, top=4, bias=None):
    """Robot contact per action from the wrench LP + geometry screen: best `top` (patch, face) for pushes or grasp pairs,
    by mean screen cost over the action's keyframes (feasible at >= 80 % of them; the wrist angle psi is the one the screen
    found at the first feasible keyframe). An action whose object path enters a fixture (Screen.ref_ok: the teacher's path
    followed through a student's wall) gets no contact. bias(j, scr) -> (per patch, per grasp pair): added to the mean cost
    of the feasible candidates when ordering them (feasibility unchanged; bdex.crt.teacher_physics.alloc_bias): the first
    top - 1 candidates by the biased cost, the last slot keeps the LP's own best (a fallback for transition validation)."""
    scr = Screen(obj, eff, ref, fixtures, s=3.0, mu_env=MU_ENV.get(obj.name, 0.5))
    if SPHERE_FIXED_FRAME and obj.radius is not None:     # robot patches in the non-rolling frame (the environment keeps the roll)
        scr.contact_R = wxyz_to_R(np.asarray(ref["quat"][0], float))
    scr = scr.run()
    out = []
    for j, ((t0, t1), a) in enumerate(zip(segs, seq)):
        bj = None if bias is None else bias(j, scr)
        ks = np.nonzero((scr.kt >= t0 - 1e-6) & (scr.kt <= t1 + 1e-6))[0]
        if len(ks) == 0:
            ks = np.array([int(np.argmin(np.abs(scr.kt - t0)))])
        cands = []
        if not scr.ref_ok[ks].all():
            out.append(cands); continue
        if a["kind"] == "push":
            C = scr.push_cost[ks]                                   # (k, patch, face)
            ok = (C < INF / 10).mean(0) >= 0.8
            mc = np.where(ok, np.where(C < INF / 10, C, 5.0).mean(0), INF)
            per_face, seen = {}, set()                              # diverse candidates: at most 2 per effector face
            passes = [(np.argsort(mc, axis=None), top, True)] if bj is None else [
                (np.argsort(np.where(mc < INF / 10, mc + bj[0][:, None], INF), axis=None), top - 1, True), (np.argsort(mc, axis=None), top, False)]
            for order, n_max, diverse in passes:
                for idx in order:
                    if len(cands) >= n_max:
                        break
                    i, f = np.unravel_index(idx, mc.shape)
                    if mc[i, f] >= INF / 10:
                        break
                    if (i, f) in seen or (diverse and per_face.get(int(f), 0) >= 2):
                        continue
                    per_face[int(f)] = per_face.get(int(f), 0) + 1; seen.add((i, f))
                    A = scr.atlas; k0 = ks[int(np.argmax(C[:, i, f] < INF / 10))]          # push_psi is 0 where infeasible
                    cands.append(dict(kind="push", i=int(i), face=int(f), p_obj=A["p"][i].tolist(), n_obj=A["n"][i].tolist(),
                                      psi=float(scr.push_psi[k0, i, f]), spread=float(A["spread"][i]), lp=float(mc[i, f]),
                                      **({} if bj is None else dict(bias=float(bj[0][i])))))
        else:
            C = scr.grasp_cost[ks]; ok = (C < INF / 10).mean(0) >= 0.8
            mc = np.where(ok, np.where(C < INF / 10, C, 5.0).mean(0), INF)
            order = np.argsort(mc)[:top] if bj is None else list(dict.fromkeys(list(np.argsort(np.where(mc < INF / 10, mc + bj[1], INF))[:top - 1]) + list(np.argsort(mc)[:top])))[:top]
            for g in order:
                if mc[g] >= INF / 10:
                    break
                pr = scr.pairs[g]; k0 = ks[int(np.argmax(C[:, g] < INF / 10))]
                cands.append(dict(kind="grasp", g=int(g), p_obj=(0.5 * (pr["p1"] + pr["p2"])).tolist(), axis_obj=(pr["p2"] - pr["p1"]).tolist(),
                                  psi=float(scr.grasp_psi[k0, g]), lp=float(mc[g]), **({} if bj is None else dict(bias=float(bj[1][g])))))
        out.append(cands)
    return out, scr


class GeomScreen(Screen):
    """Screen without the wrench LP (ablation no_lp): per keyframe only the reference's fixture check (ref_ok) and the
    geometry of every (patch, face) push and grasp pair (reach, approach direction, effector collisions: geometry_ok)."""

    def run(self, verbose=False):
        from bdex.gct.planner import _open_jaw_body
        nk, A = len(self.kt), self.atlas; nP, nF, nG = len(A["p"]), len(self.eff.faces), len(self.pairs)
        self.push_ok = np.zeros((nk, nP, nF), bool); self.push_psi = np.zeros((nk, nP, nF)); self.n_w = np.zeros((nk, nP, 3))
        self.grasp_ok = np.zeros((nk, nG), bool); self.grasp_psi = np.zeros((nk, nG)); self.ref_ok = np.ones(nk, bool)
        for k in range(nk):
            i_ = self.ki[k]; p, Rm = self.ref["pos"][i_], wxyz_to_R(self.ref["quat"][i_]); self._cur = (Rm, p)
            if self.fixtures and in_boxes(Rm.apply(self.obj.hull_pts) + p, self.fixtures, -0.007).any():
                self.ref_ok[k] = False
            for i in range(nP):
                x = Rm.apply(A["p"][i]) + p; n = Rm.apply(A["n"][i]); self.n_w[k, i] = n
                for j, face in enumerate(self.eff.faces):
                    for psi in (0.0, 1.2, -1.2, np.pi / 2, -np.pi / 2, np.pi):
                        pt, Rt = self.eff.tcp_from_contact(face, x, -n, psi)
                        if self.geometry_ok(pt, Rt, face["p"]):
                            self.push_ok[k, i, j] = True; self.push_psi[k, i, j] = psi; break
            for g, pr in enumerate(self.pairs):
                xi = Rm.apply(pr["p1"]) + p; xj = Rm.apply(pr["p2"]) + p; body = _open_jaw_body(self.eff, pr["w"])
                for psi in (0.0, 1.0, -1.0, 2.0, -2.0, np.pi):
                    pt, Rt = self.eff.tcp_grasp(0.5 * (xi + xj), xj - xi, psi)
                    if self.geometry_ok(pt, Rt, None, body):
                        self.grasp_ok[k, g] = True; self.grasp_psi[k, g] = psi; break
        return self


def motion_dir(a):
    """Direction an action moves the object (ablation no_lp): a tip's direction, a slide's, else the object's net
    displacement over the path (None below 1 cm)."""
    if a["type"] == "pivot":
        d = np.asarray(a["dir"], float)
    elif a["type"] == "slide":
        d = np.array([*a["dxy"], 0.0])
    else:
        d = np.asarray(a["path"][0][-1], float) - a["path"][0][0]
        if np.linalg.norm(d) < 0.01:
            return None
    return d / np.linalg.norm(d)


def allocate_geom(obj, eff, ref, segs, seq, fixtures, top=4, rng=None):
    """allocate() without the wrench LP (ablation no_lp). Push: (patch, face) pairs feasible by geometry alone at >= 80 %
    of the action's keyframes, ranked by the alignment cos(push direction -n, motion_dir) at the action's first keyframe
    (rounded to 0.05, so the patches of one face tie), ties in random order (rng); at most 2 per effector face, `top` kept
    (no motion direction: all tie). Grasp: feasible pairs in random order. psi: the screen's at the first feasible keyframe."""
    rng = np.random.default_rng(0) if rng is None else rng
    scr = GeomScreen(obj, eff, ref, fixtures, s=3.0, mu_env=MU_ENV.get(obj.name, 0.5)).run()
    out = []
    for (t0, t1), a in zip(segs, seq):
        ks = np.nonzero((scr.kt >= t0 - 1e-6) & (scr.kt <= t1 + 1e-6))[0]
        if len(ks) == 0:
            ks = np.array([int(np.argmin(np.abs(scr.kt - t0)))])
        cands = []
        if not scr.ref_ok[ks].all():
            out.append(cands); continue
        if a["kind"] == "push":
            ok = scr.push_ok[ks].mean(0) >= 0.8; d = motion_dir(a)                       # (patch, face)
            al = np.zeros(ok.shape[0]) if d is None else np.round((-scr.n_w[ks[0]] @ d) / 0.05) * 0.05
            I, F = np.nonzero(ok); order = np.lexsort((rng.random(len(I)), -al[I])) if len(I) else []
            per_face = {}
            for o_ in order:
                i, f = int(I[o_]), int(F[o_])
                if len(cands) >= top:
                    break
                if per_face.get(f, 0) >= 2:
                    continue
                per_face[f] = per_face.get(f, 0) + 1
                A = scr.atlas; k0 = ks[int(np.argmax(scr.push_ok[ks, i, f]))]
                cands.append(dict(kind="push", i=i, face=f, p_obj=A["p"][i].tolist(), n_obj=A["n"][i].tolist(), psi=float(scr.push_psi[k0, i, f]),
                                  spread=float(A["spread"][i]), lp=None, align=float(al[i])))
        else:
            ok = np.flatnonzero(scr.grasp_ok[ks].mean(0) >= 0.8)
            for g in rng.permutation(ok)[:top]:
                pr = scr.pairs[g]; k0 = ks[int(np.argmax(scr.grasp_ok[ks, g]))]
                cands.append(dict(kind="grasp", g=int(g), p_obj=(0.5 * (pr["p1"] + pr["p2"])).tolist(), axis_obj=(pr["p2"] - pr["p1"]).tolist(),
                                  psi=float(scr.grasp_psi[k0, g]), lp=None))
        out.append(cands)
    return out, scr


SEG_P = ["du", "dv", "a1", "a2", "depth", "dpsi", "beta"]
LO = dict(s=1.5, lead=0.0, k_fb=0.0, du=-1.5, dv=-1.5, a1=-0.7, a2=-0.7, depth=0.0, dpsi=-0.8, beta=0.0)
HI = dict(s=5.0, lead=0.3, k_fb=1.5, du=1.5, dv=1.5, a1=0.7, a2=0.7, depth=0.02, dpsi=0.8, beta=1.0)
MU0 = dict(s=3.0, lead=0.1, k_fb=0.5, du=0.0, dv=0.0, a1=0.0, a2=0.0, depth=0.006, dpsi=0.0, beta=0.5)
SD0 = dict(s=1.0, lead=0.08, k_fb=0.4, du=0.5, dv=0.5, a1=0.3, a2=0.3, depth=0.004, dpsi=0.3, beta=0.3)


def names(nseg):
    return ["s", "lead", "k_fb"] + [f"{p}@{j}" for j in range(nseg) for p in SEG_P]


def vec(d, nseg):
    return np.array([d[n.split("@")[0]] for n in names(nseg)])


def build_plan(x, segs, contacts, obj, budget="long"):
    """GCT executor plan from parameters x, action intervals and the chosen contact per action."""
    v = dict(zip(names(len(segs)), x)); out = []
    for j, ((t0, t1), c) in enumerate(zip(segs, contacts)):
        o = dict(kind=c["kind"], t0=float(t0), t1=float(t1))
        if c["kind"] == "push":
            p = np.asarray(c["p_obj"]); n = np.asarray(c["n_obj"])
            t1v = np.cross(n, [0, 0, 1.0]) if abs(n[2]) < 0.9 else np.cross(n, [1.0, 0, 0]); t1v /= np.linalg.norm(t1v); t2v = np.cross(n, t1v)
            sc = max(c.get("spread", 0.005), 0.004)
            q, nq = obj.project(p + sc * (v[f"du@{j}"] * t1v + v[f"dv@{j}"] * t2v)); q, nq = q[0], nq[0]
            t1v = np.cross(nq, [0, 0, 1.0]) if abs(nq[2]) < 0.9 else np.cross(nq, [1.0, 0, 0]); t1v /= np.linalg.norm(t1v); t2v = np.cross(nq, t1v)
            d = -nq + v[f"a1@{j}"] * t1v + v[f"a2@{j}"] * t2v; d /= np.linalg.norm(d)
            o.update(p_obj=q.tolist(), n_obj=nq.tolist(), d_obj=d.tolist(), face=int(c["face"]), depth=float(v[f"depth@{j}"]),
                     f_target=float(2.0 + 1150.0 * v[f"depth@{j}"]), psi=float(c["psi"] + v[f"dpsi@{j}"]), beta=float(v[f"beta@{j}"]))
        else:
            ax = np.asarray(c["axis_obj"]); a = ax / np.linalg.norm(ax)
            e1 = np.cross(a, [0, 0, 1.0]) if abs(a[2]) < 0.9 else np.cross(a, [1.0, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(a, e1)
            o.update(p_obj=(np.asarray(c["p_obj"]) + 0.006 * (v[f"du@{j}"] * e1 + v[f"dv@{j}"] * e2)).tolist(), axis_obj=ax.tolist(),
                     psi=float(c["psi"] + v[f"dpsi@{j}"]))
        out.append(o)
    plan = dict(s=float(v["s"]), lead=float(v["lead"]), k_fb=float(v["k_fb"]), segments=out, force_ctl=True, recover=True, budget=budget,
                unsafe_window=4, slide=True, comply=False)
    if SPHERE_FIXED_FRAME and obj.radius is not None:
        plan["fixed_frame"] = True                      # bdex.gct.controller: the tracker ignores the measured rolling
    return plan
