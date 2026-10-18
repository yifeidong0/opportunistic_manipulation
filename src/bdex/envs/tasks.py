"""The three benchmark tasks as pure geometry + measured-state predicates (no simulator imports here).

Each `make_<task>(seed, **overrides)` returns a SceneSpec. Randomised parameters are drawn from the seed and stored
in spec.params. Predicates take the measured B pose (p, q) and spec and return booleans + continuous errors.
"""

from __future__ import annotations

import numpy as np

from bdex.assets.tools import default_inventory
from bdex.envs.base import Part, SceneSpec
from bdex.geometry import Box, Compound, quat_to_mat, quat_yaw, yaw_quat

WALL = (0.55, 0.57, 0.62, 1.0)
SHELF = (0.45, 0.48, 0.55, 0.55)
TARGET = (0.92, 0.25, 0.22, 1.0)
GOAL = (0.25, 0.75, 0.35, 0.35)
X0 = -0.20      # task area shift toward the robot (xArm7 top-down reach ends near x = +0.10 m; base at x = -0.615)


def _rng(seed):
    return np.random.default_rng(seed)


def _box_part(name, half, pos, color=WALL, quat=(1, 0, 0, 0), friction=0.3):
    return Part(name, Compound([Box(tuple(half), (0, 0, 0), tuple(quat))]), (tuple(pos), (1, 0, 0, 0)), color, friction)


def yaw_err_deg(q, yaw_goal=0.0, sym=np.pi):
    d = (quat_yaw(q) - yaw_goal + sym / 2) % sym - sym / 2
    return float(abs(np.degrees(d)))


# ============================================================================ Task 1: SlotExtractAlign-v0
def make_slot_extract_align(seed: int = 0, tools=None, **ov) -> SceneSpec:
    """B (a flat block) lies deep in a roofed trench whose mouth faces -x. Only its back face (+x) can be pushed
    toward the mouth, and the only access is the gap between B's top and the roof, then down into the gap behind B.
    Stage 2: B must be pushed (+y) under a low shelf into a pocket whose side walls leave a few mm clearance."""
    r = _rng(seed)
    P = dict(L=r.uniform(0.09, 0.11), W=r.uniform(0.045, 0.055), H=r.uniform(0.018, 0.024),
             gap_top=r.uniform(0.032, 0.040), gap_back=r.uniform(0.026, 0.034), clear=0.003,
             mass=r.uniform(0.08, 0.2), mu_B=r.uniform(0.3, 0.5), x_B=0.13 + X0, y_B=r.uniform(-0.01, 0.01),
             dock_y=r.uniform(0.155, 0.175), dock_depth=r.uniform(0.015, 0.025), dock_clear=r.uniform(0.0025, 0.005),
             shelf_gap=0.008)
    P.update(ov)
    L, W, H = P["L"], P["W"], P["H"]
    xB, yB = P["x_B"], P["y_B"]
    inner = W + 2 * P["clear"]
    t = 0.012
    roof_z = H + P["gap_top"]
    x_m = xB - L / 2 - 0.005                      # trench mouth
    x_back = xB + L / 2 + P["gap_back"]           # inner face of the back wall
    xc, xl = (x_m + x_back) / 2, (x_back - x_m) / 2
    fx = [
        _box_part("trench_wall_l", (xl, t / 2, roof_z / 2), (xc, yB + inner / 2 + t / 2, roof_z / 2)),
        _box_part("trench_wall_r", (xl, t / 2, roof_z / 2), (xc, yB - inner / 2 - t / 2, roof_z / 2)),
        _box_part("trench_back", (t / 2, inner / 2 + t, roof_z / 2), (x_back + t / 2, yB, roof_z / 2)),
        _box_part("trench_roof", (xl + t / 2, inner / 2 + t, 0.004), (xc + t / 2, yB, roof_z + 0.004), SHELF),
    ]
    # extraction end position (B fully clear of the mouth) and the dock
    x_e = x_m - L / 2 - 0.012
    y_d = P["dock_y"]
    shelf_front = y_d - W / 2 - P["dock_depth"]
    dc = P["dock_clear"]
    wall_len = (y_d + W / 2 + 0.004) - (shelf_front - 0.015)
    wy = (y_d + W / 2 + 0.004 + shelf_front - 0.015) / 2
    shelf_z = H + P["shelf_gap"]
    fx += [
        _box_part("dock_wall_l", (0.006, wall_len / 2, shelf_z / 2), (x_e - L / 2 - dc - 0.006, wy, shelf_z / 2)),
        _box_part("dock_wall_r", (0.006, wall_len / 2, shelf_z / 2), (x_e + L / 2 + dc + 0.006, wy, shelf_z / 2)),
        _box_part("dock_stop", (L / 2 + dc + 0.012, 0.006, shelf_z / 2), (x_e, y_d + W / 2 + 0.004 + 0.006, shelf_z / 2)),
        _box_part("dock_shelf", (L / 2 + dc + 0.012, (y_d + W / 2 + 0.016 - shelf_front) / 2, 0.004),
                  (x_e, (y_d + W / 2 + 0.016 + shelf_front) / 2, shelf_z + 0.004), SHELF),
    ]
    # funnel: two walls flaring 35 deg outward in front of the pocket mouth (an environment contact that centres B)
    th, fl = np.radians(35), 0.028
    y0 = shelf_front - 0.015
    for sgn, nm in ((-1, "l"), (1, "r")):
        st = np.array([x_e + sgn * (L / 2 + dc), y0])
        d = np.array([sgn * np.sin(th), -np.cos(th)])
        nrm = np.array([sgn * np.cos(th), np.sin(th)])
        c = st + d * fl / 2 + nrm * 0.006
        yaw = np.arctan2(d[1], d[0]) - np.pi / 2
        fx.append(_box_part(f"dock_funnel_{nm}", (0.006, fl / 2, shelf_z / 2), (c[0], c[1], shelf_z / 2), quat=tuple(yaw_quat(yaw))))
    tgt = Part("target_B", Compound([Box((L / 2, W / 2, H / 2))]), ((xB, yB, H / 2), (1, 0, 0, 0)), TARGET, P["mu_B"],
               density=P["mass"] / (L * W * H))
    goal = dict(x_mouth=x_m, x_extract=x_e, dock=(x_e, y_d), dock_clear=dc, shelf_front=shelf_front, roof_z=roof_z)
    P.update(goal)
    cams = [("main", (0.22 + X0 + 0.2, -0.36, 0.38), (0.04 + X0, 0.06, 0.02)), ("side", (0.04 + X0, -0.42, 0.14), (0.06 + X0, 0.04, 0.02))]
    return SceneSpec("slot_extract_align", fx, tgt, tools if tools is not None else default_inventory(), goal, cams, P)


def eval_slot_extract_align(spec: SceneSpec, p, q) -> dict:
    g, P = spec.goal, spec.params
    out1 = p[0] <= g["x_mouth"] - P["L"] / 2 - 0.004              # B fully out of the trench
    xd, yd = g["dock"]
    ex, ey = abs(p[0] - xd), yd - p[1]
    yaw = yaw_err_deg(q)
    upright = abs(quat_to_mat(q)[2, 2]) > 0.98
    seated = (ey <= 0.008) and (ex <= g["dock_clear"] + 0.002) and yaw <= 5.0 and upright
    return dict(stage1=bool(out1), stage2=bool(seated), dock_err_x=float(ex), dock_err_y=float(ey), yaw_err_deg=yaw,
                success=bool(seated))


# ============================================================================ Task 3: RecessedDialAndSlide-v0
def make_recessed_dial_slide(seed: int = 0, tools=None, **ov) -> SceneSpec:
    """B (a rectangular puck with a screw-head slot across its top) sits in a deep circular recess (polygonal wall).
    The recess has one exit into a straight guide along +x, just wider than B's short side: B can only leave
    when it is rotated so its long axis lies along the guide. Stage 1: rotate B by -yaw0. Stage 2: push it along the
    guide into the end pocket."""
    r = _rng(seed)
    P = dict(L=0.11, W=0.085, H=0.016, yaw0=np.radians(r.uniform(35, 80)) * r.choice([-1, 1]), wall_h=r.uniform(0.07, 0.09),
             clear=0.0015, guide_clear=r.uniform(0.004, 0.007), guide_len=0.16, mass=r.uniform(0.1, 0.25),
             mu_B=r.uniform(0.25, 0.45), slot_w=r.uniform(0.009, 0.012), slot_len=r.uniform(0.045, 0.06),
             slot_depth=0.008)
    P.update(ov)
    L, W, H = P["L"], P["W"], P["H"]
    R = np.hypot(L / 2, W / 2) + P["clear"]
    wall_h = P["wall_h"]
    cx, cy = 0.02 + X0, 0.0
    gw = W / 2 + P["guide_clear"]                       # guide half width
    open_half = np.arcsin(min(1.0, gw / R))
    fx = []
    n = 28
    seg = 2 * R * np.tan(np.pi / n) + 0.004
    for i in range(n):
        a = 2 * np.pi * (i + 0.5) / n
        if abs((a + np.pi) % (2 * np.pi) - np.pi) < open_half + np.pi / n * 0.6:
            continue
        p = (cx + (R + 0.006) * np.cos(a), cy + (R + 0.006) * np.sin(a), wall_h / 2)
        fx.append(_box_part(f"recess_wall_{i}", (0.006, seg / 2, wall_h / 2), p, quat=tuple(yaw_quat(a)), friction=0.25))
    x0 = cx + R * np.cos(open_half) - 0.004
    glen = P["guide_len"]
    fx += [
        _box_part("guide_l", (glen / 2, 0.006, wall_h / 2), (x0 + glen / 2, cy + gw + 0.006, wall_h / 2), friction=0.25),
        _box_part("guide_r", (glen / 2, 0.006, wall_h / 2), (x0 + glen / 2, cy - gw - 0.006, wall_h / 2), friction=0.25),
        _box_part("guide_end", (0.006, gw + 0.012, wall_h / 2), (x0 + glen + 0.006, cy, wall_h / 2), friction=0.25),
    ]
    # B: base plate + top layer split by a straight slot through B's centre along B's y axis (a screw-head slot)
    sw, sl, tl = P["slot_w"], P["slot_len"], P["slot_depth"]
    base_t = H - tl
    zt = base_t + tl / 2 - H / 2
    bx = [Box((L / 2, W / 2, base_t / 2), (0, 0, base_t / 2 - H / 2))]
    bx += [Box(((L / 2 - sw / 2) / 2, W / 2, tl / 2), (-(L / 2 + sw / 2) / 2, 0, zt)),            # -x half
           Box(((L / 2 - sw / 2) / 2, W / 2, tl / 2), ((L / 2 + sw / 2) / 2, 0, zt)),             # +x half
           Box((sw / 2, (W / 2 - sl / 2) / 2, tl / 2), (0, (W / 2 + sl / 2) / 2, zt)),            # slot end caps
           Box((sw / 2, (W / 2 - sl / 2) / 2, tl / 2), (0, -(W / 2 + sl / 2) / 2, zt))]
    tgt = Part("target_B", Compound(bx), ((cx, cy, H / 2), tuple(yaw_quat(P["yaw0"]))), TARGET, P["mu_B"],
               density=P["mass"] / (L * W * H))
    end_x = x0 + glen - L / 2 - 0.002
    goal = dict(center=(cx, cy), R=R, guide_x0=x0, guide_half=gw, end_x=end_x)
    P.update(goal)
    cams = [("main", (0.40 + X0, -0.40, 0.42), (0.10 + X0, 0.0, 0.0)), ("top", (0.10 + X0, -0.10, 0.55), (0.10 + X0, 0.0, 0.0))]
    return SceneSpec("recessed_dial_slide", fx, tgt, tools if tools is not None else default_inventory(), goal, cams, P)


def eval_recessed_dial_slide(spec: SceneSpec, p, q) -> dict:
    g = spec.goal
    yaw = yaw_err_deg(q)
    aligned = yaw <= 3.0
    in_guide = p[0] >= g["guide_x0"] + spec.params["L"] / 2 - 0.01
    seated = p[0] >= g["end_x"] - 0.012 and abs(p[1] - g["center"][1]) <= g["guide_half"]
    upright = abs(quat_to_mat(q)[2, 2]) > 0.98
    return dict(stage1=bool(aligned or in_guide), stage2=bool(seated and upright), yaw_err_deg=yaw,
                slide_err=float(max(0.0, g["end_x"] - p[0])), success=bool(seated and upright))


# ============================================================================ Task 2: EdgeLiftAndSeat-v0
def make_edge_lift_seat(seed: int = 0, tools=None, **ov) -> SceneSpec:
    """B (a thin plate) lies recessed in a tray on a raised platform: its top is level with the tray rim, so it
    cannot be pinched. Along its near (-x) edge B overhangs a channel cut into the platform; the channel is open at its
    two ends (along y), where the side walls stop. Stage 1: lift the overhanging edge so B tilts about its far (+x) bottom edge.
    Stage 2: rotate B on through vertical until it rests on the back support, which leans away by 15-25 deg
    (seated, leaning: a stable state; a lifted plate below vertical falls back when released)."""
    r = _rng(seed)
    P = dict(L=r.uniform(0.09, 0.11), W=r.uniform(0.07, 0.09), T=r.uniform(0.006, 0.009), plat=r.uniform(0.011, 0.014),
             overhang=r.uniform(0.016, 0.030), clear=0.002, mass=r.uniform(0.05, 0.15), mu_B=r.uniform(0.3, 0.5),
             back_h=r.uniform(0.11, 0.13), lean_deg=r.uniform(15, 25), x_B=-0.12, y_B=0.0)
    P.update(ov)
    L, W, Tt, hp = P["L"], P["W"], P["T"], P["plat"]
    xB, yB = P["x_B"], P["y_B"]
    x0, x1 = xB - L / 2, xB + L / 2
    c, t = P["clear"], 0.01
    rim = hp + Tt                                  # tray rim level with B's top
    pf0 = x0 + P["overhang"]                       # platform starts here (channel below the overhang)
    fx = [
        _box_part("platform", ((x1 + c - pf0) / 2, W / 2 + c, hp / 2), ((x1 + c + pf0) / 2, yB, hp / 2)),
        _inclined_support(P["back_h"], t, W / 2 + c + t, x1 + c, yB, P["lean_deg"]),
        _box_part("side_l", ((x1 + c - x0 + c + 0.02) / 2, t / 2, rim / 2), ((x1 + c + x0 - c - 0.02) / 2, yB + W / 2 + c + t / 2, rim / 2 + 0.0)),
        _box_part("side_r", ((x1 + c - x0 + c + 0.02) / 2, t / 2, rim / 2), ((x1 + c + x0 - c - 0.02) / 2, yB - W / 2 - c - t / 2, rim / 2 + 0.0)),
        _box_part("front_lip", (t / 2, W / 2 + c + t, rim / 2), (x0 - c - t / 2, yB, rim / 2)),
    ]
    # open the channel ends: the side walls stop above channel height over the overhang
    for nm, sy in (("side_l", 1), ("side_r", -1)):
        f = [q for q in fx if q.name == nm][0]
        fx.remove(f)
        y = yB + sy * (W / 2 + c + t / 2)
        fx.append(_box_part(nm, ((x1 + c - pf0) / 2, t / 2, rim / 2), ((x1 + c + pf0) / 2, y, rim / 2)))
    tgt = Part("target_B", Compound([Box((L / 2, W / 2, Tt / 2))]), ((xB, yB, hp + Tt / 2), (1, 0, 0, 0)), TARGET,
               P["mu_B"], density=P["mass"] / (L * W * Tt))
    goal = dict(pivot_x=x1, pivot_z=hp, tilt1_deg=20.0, tilt2_deg=95.0)
    P.update(goal)
    cams = [("main", (0.15 + X0 + 0.2 - 0.25, -0.38, 0.30), (xB + 0.02, 0.0, 0.03)), ("side", (xB, -0.40, 0.08), (xB + 0.02, 0.0, 0.04))]
    return SceneSpec("edge_lift_seat", fx, tgt, tools if tools is not None else default_inventory(), goal, cams, P)


def _inclined_support(h, t, half_w, x_pivot, y, lean_deg):
    """Back support whose inner face starts at the pivot line and leans away from B by lean_deg."""
    a = np.radians(lean_deg)
    q = (np.cos(a / 2), 0.0, np.sin(a / 2), 0.0)                  # rotation about +y: top leans toward +x
    R = quat_to_mat(q)
    ctr = np.array([x_pivot, y, 0.0]) + R @ np.array([t / 2, 0.0, h / 2])
    return _box_part("back_support", (t / 2, half_w, h / 2), tuple(ctr), quat=q)


def tilt_deg(q) -> float:
    """Angle between B's normal and world up (deg)."""
    return float(np.degrees(np.arccos(np.clip(quat_to_mat(q)[2, 2], -1, 1))))


def eval_edge_lift_seat(spec: SceneSpec, p, q) -> dict:
    g = spec.goal
    tl = tilt_deg(q)
    R = quat_to_mat(q)
    # raised edge must be the -x edge (B's x axis tilting up toward +z at the -x end means R[2,0] < 0)
    toward = R[2, 0] < 0
    near_support = p[0] >= g["pivot_x"] - spec.params["L"] / 2 - 0.02
    s1 = tl >= g["tilt1_deg"] and toward
    s2 = g["tilt2_deg"] <= tl <= 90 + spec.params["lean_deg"] + 8 and toward and near_support
    return dict(stage1=bool(s1 or s2), stage2=bool(s2), tilt_deg=tl, x=float(p[0]), success=bool(s2))


# ============================================================================ Task 4: CouchPhoneRetrieve-v0 (v2, everyday)
def make_couch_phone(seed: int = 0, tools=None, **ov) -> SceneSpec:
    """A phone slid under a sofa (single stage): drag it out until >= 3 cm sticks out past the sofa front, where the
    gripper can take it. Parameterised crossover scene: the sofa clearance decides what fits, how deep the phone lies
    decides reach, and the floor friction (rug vs hardwood) decides whether friction press-and-drag can work at all
    (hook-like ends do not care). Sofa legs stand to the side."""
    from bdex.assets.everyday import couch_inventory
    r = _rng(seed)
    P = dict(clearance=r.uniform(0.022, 0.040), mu_floor=float(r.choice([0.25, 0.45, 0.7])), depth_in=r.uniform(0.03, 0.11),
             L=0.150, W=0.072, T=0.008, mass=r.uniform(0.15, 0.22), mu_B=0.4, x_f=-0.13, y_leg=-0.15, leg=0.04, y_B=-0.03,
             n_stages=1,
             grasp_modes=("top", "tilt5", "tilt12"))
    P.update(ov)
    L, W, Tt, c = P["L"], P["W"], P["T"], P["clearance"]
    xf, yl, lg = P["x_f"], P["y_leg"], P["leg"]
    rug_t = 0.002
    fx = [
        Part("floor_patch", Compound([Box((0.30, 0.30, rug_t / 2))]), ((xf + 0.05, 0.03, rug_t / 2), (1, 0, 0, 0)),
             (0.55, 0.45, 0.38, 1), P["mu_floor"]),
        _box_part("sofa_base", (0.17, 0.30, 0.04), (xf + 0.17, 0.03, rug_t + c + 0.04), (0.35, 0.42, 0.55, 1)),
        _box_part("sofa_leg_front", (lg / 2, lg / 2, c / 2), (xf + lg / 2 + 0.005, yl, rug_t + c / 2), (0.3, 0.2, 0.15, 1)),
        _box_part("sofa_leg_front2", (lg / 2, lg / 2, c / 2), (xf + lg / 2 + 0.005, 0.30, rug_t + c / 2), (0.3, 0.2, 0.15, 1)),
        _box_part("sofa_leg_back", (lg / 2, lg / 2, c / 2), (xf + 0.32, yl, rug_t + c / 2), (0.3, 0.2, 0.15, 1)),
    ]
    xB = xf + P["depth_in"] + L / 2
    tgt = Part("target_B", Compound([Box((L / 2, W / 2, Tt / 2))]), ((xB, P["y_B"], rug_t + Tt / 2), (1, 0, 0, 0)),
               (0.08, 0.08, 0.10, 1), P["mu_B"], density=P["mass"] / (L * W * Tt))
    goal = dict(x_out=xf - 0.03 + L / 2, x_front=xf)          # B centre such that 3 cm stick out past the sofa front
    P.update(goal)
    cams = [("main", (xf - 0.30, -0.38, 0.22), (xf + 0.05, 0.0, 0.0)), ("low", (xf - 0.28, 0.02, 0.05), (xf + 0.10, 0.0, 0.0))]
    return SceneSpec("couch_phone", fx, tgt, tools if tools is not None else couch_inventory(), goal, cams, P)


def eval_couch_phone(spec: SceneSpec, p, q) -> dict:
    g = spec.goal
    out = p[0] <= g["x_out"] and abs(quat_to_mat(q)[2, 2]) > 0.95
    return dict(stage1=bool(out), stage2=bool(out), x_err=float(max(0.0, p[0] - g["x_out"])), yaw_err_deg=yaw_err_deg(q),
                success=bool(out))


# ============================================================================ Task 5: PropAndStand-v0 (v2, kitchen, multi-object)
def make_prop_and_stand(seed: int = 0, tools=None, **ov) -> SceneSpec:
    """A cutting board lies flush in a tray (same mechanism as EdgeLiftAndSeat, kitchen-sized). Stage 1: slide a thin
    object under the overhanging edge, lift it, and LEAVE that object wedged under the edge as a prop (the board must
    stay up after the hand lets go). Stage 2: with another object, lift the board on through vertical until it rests
    on the leaning backsplash. Without a prop the lifted board falls back, so the second effector could not be brought
    in: the counterintuitive step is to give up the first tool."""
    from bdex.assets.everyday import butter_knife, credit_card, ruler, silicone_spatula, tablespoon, wooden_spoon
    r = _rng(seed)
    o = dict(L=r.uniform(0.14, 0.17), W=r.uniform(0.09, 0.11), T=r.uniform(0.010, 0.014), mass=r.uniform(0.12, 0.25),
             overhang=r.uniform(0.020, 0.032), plat=r.uniform(0.011, 0.014), back_h=r.uniform(0.14, 0.16), x_B=-0.10)
    o.update(ov)
    inv_ = tools if tools is not None else [butter_knife(), credit_card(), silicone_spatula(), wooden_spoon(), ruler(),
                                             tablespoon()]
    sp = make_edge_lift_seat(seed, tools=inv_, **o)
    sp.task = "prop_and_stand"
    sp.params.update(grasp_modes=("top", "tilt5", "tilt12"), prop_tilt_deg=10.0, lift_deg=22.0)
    sp.goal.update(prop_tilt_deg=10.0)
    return sp


def eval_prop_and_stand(spec: SceneSpec, p, q) -> dict:
    e = eval_edge_lift_seat(spec, p, q)
    R = quat_to_mat(q)
    propped = e["tilt_deg"] >= spec.goal["prop_tilt_deg"] and R[2, 0] < 0
    return dict(e, stage1=bool(propped or e["stage2"]))


# ============================================================================ Task 6: CoinTwistLock-v0 (v2, everyday, counterintuitive)
def make_coin_lock(seed: int = 0, tools=None, **ov) -> SceneSpec:
    """A small lid (6 x 4.5 cm) sits FLUSH in a shallow round recess (battery cover / cabinet twist lock): its edges
    cannot be pinched or pushed. Stage 1: turn it 40-80 deg through a 3 mm slot on top - only thin objects fit (a coin,
    a key, a butter knife); a screwdriver-like rod or a spatula does not. Stage 2: slide it out along a flush channel:
    either push the slot end with the thin object, or press a grippy object on its top and drag it by friction."""
    from bdex.assets.everyday import (butter_knife, chopstick, coin, credit_card, house_key, pencil, silicone_spatula,
                                      tablespoon)
    r = _rng(seed)
    o = dict(L=0.060, W=0.045, H=0.008, wall_h=0.008, clear=0.0015, guide_clear=r.uniform(0.0015, 0.003),
             guide_len=0.10, mass=r.uniform(0.02, 0.05), mu_B=r.uniform(0.3, 0.45), slot_w=r.uniform(0.0028, 0.0034),
             slot_len=r.uniform(0.026, 0.030), slot_depth=0.004, yaw0=np.radians(r.uniform(40, 80)) * r.choice([-1, 1]))
    o.update(ov)
    inv_ = tools if tools is not None else [coin(), house_key(), butter_knife(), credit_card(), silicone_spatula(),
                                             tablespoon(), pencil(), chopstick()]
    sp = make_recessed_dial_slide(seed, tools=inv_, **o)
    sp.task = "coin_lock"
    sp.params.update(grasp_modes=("pencil", "top", "tilt12"))
    return sp


def eval_coin_lock(spec: SceneSpec, p, q) -> dict:
    return eval_recessed_dial_slide(spec, p, q)


# ============================================================================ v2: ShelfTabletStand (sequential affordance)
def make_shelf_tablet(seed: int = 0, tools=None, **ov) -> SceneSpec:
    """A tablet lies flat and snug in a shelf bay: side rails level with its top, its far edge against the back
    support, no edge reachable. Stage 1: drag it toward the robot by pressing on its top (friction only; it works
    only if mu(tool, tablet) > mu(tablet, shelf)) until it overhangs the shelf edge. Stage 2: the overhang now exists:
    get under it, lift and turn the tablet through vertical until it leans on the back support. Stage 2 has no
    feasible contact at all before stage 1 (no underside access) -- the affordance is created by the first stage.
    Crossover: shelf surface friction (slick laminate 0.2 / wood 0.35 / rubber liner 0.6)."""
    from bdex.assets.everyday import butter_knife, credit_card, eraser, ruler, silicone_spatula, tablespoon, tv_remote_tool
    r = _rng(seed + 9100)
    P = dict(L=r.uniform(0.10, 0.12), W=r.uniform(0.075, 0.09), T=r.uniform(0.007, 0.009), plat=r.uniform(0.012, 0.015),
             overhang=r.uniform(0.020, 0.028), clear=0.002, back_clear=0.001, mass=r.uniform(0.10, 0.22), mu_B=r.uniform(0.3, 0.4),
             mu_floor=float(r.choice([0.2, 0.35, 0.6])), back_h=r.uniform(0.11, 0.13), lean_deg=r.uniform(15, 25),
             x_B=-0.12, y_B=0.0, grasp_modes=("top", "tilt5", "tilt12"))
    P.update(ov)
    L, W, Tt, hp, c = P["L"], P["W"], P["T"], P["plat"], P["clear"]
    d = P["overhang"] + 0.006                       # initial set-back: B lies fully on the shelf
    xg, yB = P["x_B"], P["y_B"]                     # stage-1 goal centre (near edge overhangs by `overhang`)
    xi = xg + d                                     # initial centre
    pf0 = xg - L / 2 + P["overhang"]                # shelf front edge
    xb = xi + L / 2 + P["back_clear"]               # back support pivot line
    t = 0.01
    rim = hp + Tt
    fx = [
        _box_part("platform", ((xb - pf0) / 2, W / 2 + c + t, hp / 2), ((xb + pf0) / 2, yB, hp / 2), friction=P["mu_floor"]),
        _inclined_support(P["back_h"], t, W / 2 + c + t, xb, yB, P["lean_deg"]),
        _box_part("rail_l", ((xb - pf0) / 2, t / 2, rim / 2), ((xb + pf0) / 2, yB + W / 2 + c + t / 2, rim / 2)),
        _box_part("rail_r", ((xb - pf0) / 2, t / 2, rim / 2), ((xb + pf0) / 2, yB - W / 2 - c - t / 2, rim / 2)),
    ]
    tgt = Part("target_B", Compound([Box((L / 2, W / 2, Tt / 2))]), ((xi, yB, hp + Tt / 2), (1, 0, 0, 0)), TARGET,
               P["mu_B"], density=P["mass"] / (L * W * Tt))
    goal = dict(x_out=xg + 0.002, pf0=pf0, pivot_z=hp, back_x=xb, tilt2_deg=95.0)
    P.update(goal)
    inv_ = tools if tools is not None else [silicone_spatula(), eraser(), butter_knife(), credit_card(), ruler(),
                                             tablespoon(), tv_remote_tool()]
    cams = [("main", (0.15 + X0 + 0.2 - 0.25, -0.38, 0.30), (xg + 0.02, 0.0, 0.03)), ("side", (xg, -0.40, 0.08), (xg + 0.02, 0.0, 0.04))]
    return SceneSpec("shelf_tablet", fx, tgt, inv_, goal, cams, P)


def eval_shelf_tablet(spec: SceneSpec, p, q) -> dict:
    g = spec.goal
    tl = tilt_deg(q)
    R = quat_to_mat(q)
    toward = R[2, 0] < 0                              # the near (-x) edge went up
    overhang = g["pf0"] - (p[0] - spec.params["L"] / 2) if tl < 10 else None
    s1 = (tl < 10 and p[0] <= g["x_out"]) or (tl >= 10 and toward)
    s2 = g["tilt2_deg"] <= tl <= 150 and toward and p[0] > g["pf0"] - 0.01
    return dict(stage1=bool(s1 or s2), stage2=bool(s2), tilt_deg=tl, x=float(p[0]),
                overhang=float(overhang) if overhang is not None else -1.0, success=bool(s2))


# tasks where one executed option covers both stage predicates (stage 1 checked mid-motion or single-stage)
ONE_PASS = {"edge_lift_seat", "couch_phone"}

TASKS = {"slot_extract_align": (make_slot_extract_align, eval_slot_extract_align),
         "edge_lift_seat": (make_edge_lift_seat, eval_edge_lift_seat),
         "recessed_dial_slide": (make_recessed_dial_slide, eval_recessed_dial_slide),
         "couch_phone": (make_couch_phone, eval_couch_phone),
         "prop_and_stand": (make_prop_and_stand, eval_prop_and_stand),
         "coin_lock": (make_coin_lock, eval_coin_lock),
         "shelf_tablet": (make_shelf_tablet, eval_shelf_tablet)}


# ============================================================================ stage requirements (B motion only)
def stage_motion(spec: SceneSpec, stage: int, B_pose, B_T=None, skill: dict | None = None):
    """Required B motion for a stage as SE(2) waypoints from the *measured* current pose (x, y, yaw).
    This is the execution-relevant part of the oracle StageSpec (bdex.stages.oracle)."""
    from bdex.affordances.candidates import MotionReq

    x, y, yaw = B_pose
    g, P = spec.goal, spec.params
    if spec.task == "slot_extract_align":
        if stage == 1:
            xe = g["x_extract"]
            return MotionReq([(x, y, yaw), (x - 0.5 * (x - xe), y, yaw), (xe, y, yaw)])
        xd, yd = g["dock"]
        return MotionReq([(x, y, yaw), ((x + xd) / 2, (y + yd) / 2, 0.0), (xd, yd, 0.0)], min_alignment=0.85)
    if spec.task in ("recessed_dial_slide", "coin_lock"):
        cx, cy = g["center"]
        if stage == 1:
            # turn to yaw 0 plus a small over-rotation that takes up tool play / grasp compliance (closed loop corrects)
            sk = skill or {}
            if "overrot_deg" in sk:          # tuned execution parameter (bdex RL experiment)
                goal_yaw = -np.sign(yaw) * min(np.radians(sk["overrot_deg"]), abs(yaw))
            else:
                goal_yaw = -np.sign(yaw) * min(np.radians(7), 0.5 * abs(yaw))
            n = max(2, int(abs(yaw - goal_yaw) / np.radians(8)) + 1)
            return MotionReq([(x, y, yaw + (goal_yaw - yaw) * k / n) for k in range(n + 1)], pivot=(x, y),
                             min_alignment=0.7, press=0.0, skill=dict(sk))
        return MotionReq([(x, y, yaw), (x + 0.5 * (g["end_x"] - x), cy, 0.0), (g["end_x"], cy, 0.0)], min_alignment=0.85,
                         allow_press=(spec.task == "coin_lock"))
    if spec.task == "shelf_tablet":
        if stage == 1:                   # drag toward the robot until the near edge overhangs the shelf
            # friction drags slip (B lags the tool): ask for 60 % more, keeping B's centre >= 1.5 cm on the shelf
            xo = max(min(g["x_out"] - 0.004 - 0.6 * max(x - g["x_out"], 0.0), x - 0.012), g["pf0"] + 0.015)
            return MotionReq([(x, y, yaw), ((x + xo) / 2, y, yaw), (xo, y, yaw)], min_alignment=0.85, allow_press=True)
        # stage 2: turn about the current far bottom edge, through vertical (it then falls onto the leaning support)
        from bdex.geometry import T as _T
        px, pz = x + P["L"] / 2, P["plat"]
        T0 = _T((x, y, P["plat"] + P["T"] / 2), (np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)))
        wps = []
        for a in np.radians([0, 8, 16, 25, 40, 55, 70, 82, 92, 100]):
            c_, s_ = np.cos(a), np.sin(a)
            Ry = np.array([[c_, 0, s_, 0], [0, 1, 0, 0], [-s_, 0, c_, 0], [0, 0, 0, 1.0]])
            wps.append(_T((px, 0, pz)) @ Ry @ _T((-px, 0, -pz)) @ T0)
        return MotionReq(wps, pivot=None, min_alignment=0.5, press=0.0, tool_rotates=False)
    if spec.task == "couch_phone":
        xo = g["x_out"] - 0.01
        return MotionReq([(x, y, yaw), ((x + xo) / 2, y, yaw), (xo, y, yaw)], min_alignment=0.85, allow_press=True)
    if spec.task == "prop_and_stand":
        from bdex.geometry import T as _T
        px, pz = g["pivot_x"] + P["clear"], g["pivot_z"]
        if stage == 1:
            T0 = _T((x, y, P["plat"] + P["T"] / 2), (np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)))
            angs = np.radians([0, 8, 15, P["lift_deg"]])
        else:                        # from the measured (propped) pose on through vertical
            T0 = B_T if B_T is not None else _T((x, y, P["plat"] + P["T"] / 2))
            angs = np.radians([0, 12, 25, 40, 55, 68, 78, 85])
            pf = T0[:3, :3] @ np.array([P["L"] / 2, 0, -P["T"] / 2]) + T0[:3, 3]     # current bottom far edge
            px, pz = pf[0], pf[2]
        wps = []
        for a in angs:
            c_, s_ = np.cos(a), np.sin(a)
            Ry = np.array([[c_, 0, s_, 0], [0, 1, 0, 0], [-s_, 0, c_, 0], [0, 0, 0, 1.0]])
            wps.append(_T((px, 0, pz)) @ Ry @ _T((-px, 0, -pz)) @ T0)
        return MotionReq(wps, pivot=None, min_alignment=0.5, press=0.0, tool_rotates=False, leave_tool=(stage == 1))
    if spec.task == "edge_lift_seat":
        # B turns about its far bottom edge (world axis along y through the pivot); stage 1 is checked at 25 deg
        # mid-motion (a lifted plate falls back when released), the same contact continues to ~90 deg (stage 2)
        from bdex.geometry import T as _T
        px, pz = g["pivot_x"] + P["clear"], g["pivot_z"]
        T0 = _T((x, y, P["plat"] + P["T"] / 2), (np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)))
        angs = np.radians([0, 8, 16, 25, 40, 55, 70, 82, 92, 100]) if stage == 1 else np.radians([0])
        wps = []
        for a in angs:
            c_, s_ = np.cos(a), np.sin(a)
            Ry = np.array([[c_, 0, s_, 0], [0, 1, 0, 0], [-s_, 0, c_, 0], [0, 0, 0, 1.0]])
            Tp = _T((px, 0, pz)) @ Ry @ _T((-px, 0, -pz))
            wps.append(Tp @ T0)
        return MotionReq(wps, pivot=None, min_alignment=0.5, press=0.0, tool_rotates=False, checkpoint=3)
    raise KeyError(spec.task)


def planner_for(spec: SceneSpec, reach_fn=None, extra_obbs=()):
    from bdex.affordances.candidates import Planner
    from bdex.geometry import T

    fb = [(bx, T(f.pose[0], f.pose[1])) for f in spec.fixtures for bx in f.shape.boxes]
    P = spec.params
    lo, hi = spec.target.shape.aabb()
    phys = dict(mass=P.get("mass", 0.15), mu_B=P.get("mu_B", 0.4), mu_floor=P.get("mu_floor", 0.3),
                half_diag=float(np.hypot(*(hi - lo)[:2]) / 2))
    return Planner(fb, spec.target.shape.boxes, spec.target.pose[0][2], reach_fn, extra_obbs, phys)
