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
             dock_y=r.uniform(0.155, 0.175), dock_depth=r.uniform(0.015, 0.025), dock_clear=r.uniform(0.004, 0.007),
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
    seated = (ey <= 0.008) and (ex <= g["dock_clear"] + 0.002) and yaw <= 6.0 and upright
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


TASKS = {"slot_extract_align": (make_slot_extract_align, eval_slot_extract_align),
         "recessed_dial_slide": (make_recessed_dial_slide, eval_recessed_dial_slide)}


# ============================================================================ stage requirements (B motion only)
def stage_motion(spec: SceneSpec, stage: int, B_pose):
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
    if spec.task == "recessed_dial_slide":
        cx, cy = g["center"]
        if stage == 1:
            # turn to yaw 0 plus a small over-rotation that takes up tool play / grasp compliance (closed loop corrects)
            goal_yaw = -np.sign(yaw) * min(np.radians(7), 0.5 * abs(yaw))
            n = max(2, int(abs(yaw - goal_yaw) / np.radians(8)) + 1)
            return MotionReq([(x, y, yaw + (goal_yaw - yaw) * k / n) for k in range(n + 1)], pivot=(x, y),
                             min_alignment=0.7, press=0.0)
        return MotionReq([(x, y, yaw), (x + 0.5 * (g["end_x"] - x), cy, 0.0), (g["end_x"], cy, 0.0)], min_alignment=0.85)
    raise KeyError(spec.task)


def planner_for(spec: SceneSpec, reach_fn=None):
    from bdex.affordances.candidates import Planner
    from bdex.geometry import T

    fb = [(bx, T(f.pose[0], f.pose[1])) for f in spec.fixtures for bx in f.shape.boxes]
    return Planner(fb, spec.target.shape.boxes, spec.target.pose[0][2], reach_fn)
