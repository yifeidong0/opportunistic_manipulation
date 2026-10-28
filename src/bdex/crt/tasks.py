"""Contact-role benchmark tasks: scene (object, task fixtures), start, goal, and success from the measured object state.

World as in the robot scene (bdex.gct.env): table z = 0, robot base at (-0.56, 0, 0). Goals are orientation classes (which
body axis points up) plus a region, so a student may reach them along a path other than the teacher's.

  box_tip       oversized box (13 x 9.5 x 8.5 cm, wider than the jaw's 8.9 cm maximum opening in every direction) tipped 90 deg onto its
                +x face (body -x up)
  box_flip      the same box turned upside down (180 deg)
  box_turn_air  goal of box_tip, but the teacher lifts the box and turns it in the air (the student cannot)
  ball_stairs   28 cm ball (0.55 kg) up two 5 cm steps onto a landing 10 cm high
  tile_slot     tile (10 x 7 x 2.4 cm) pulled out of a shelf slot (4 cm exposed), turned upside down, pushed into a second slot
  bar_insert    22 cm bar lying on the table stood upright inside a square receptacle (lift over a 7 cm rim)
  plate_flip    thin plate (20 x 15 x 0.8 cm) on a 6 cm platform turned upside down (cannot be grasped from above)
"""

from __future__ import annotations

import numpy as np

from bdex.crt.primitives import up_axis_error
from bdex.gct.motion import wxyz_to_R

GREY = [0.55, 0.58, 0.62, 1]; DARK = [0.38, 0.40, 0.45, 1]; SLOT = [0.50, 0.46, 0.40, 1]


def _box(name, lo, hi, color=GREY, mu=0.5):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return dict(name=name, center=(0.5 * (lo + hi)).tolist(), half=(0.5 * (hi - lo)).tolist(), color=color, mu=mu)


def _shelf(name, x0, x1, y_open, y_back, gap, roof=0.016, side=0.012):
    """Shelf slot: a roof at height `gap` over [x0, x1] x [y_open, y_back] on two side walls; open toward y_open."""
    ylo, yhi = min(y_open, y_back), max(y_open, y_back)
    return [_box(f"{name}_roof", [x0 - side, ylo, gap], [x1 + side, yhi, gap + roof], SLOT),
            _box(f"{name}_l", [x0 - side, ylo, 0.0], [x0, yhi, gap], SLOT), _box(f"{name}_r", [x1, ylo, 0.0], [x1 + side, yhi, gap], SLOT)]


STAIRS = [_box("step1", [-0.13, -0.25, 0.0], [0.03, 0.25, 0.05], DARK), _box("step2", [0.03, -0.25, 0.0], [0.45, 0.25, 0.10], DARK)]
SLOTS = _shelf("src", -0.18, -0.06, 0.10, 0.22, 0.032) + _shelf("dst", -0.18, -0.06, -0.10, -0.22, 0.032)
PLATFORM = [_box("platform", [-0.42, -0.25, 0.0], [-0.06, 0.25, 0.06], DARK)]
TUBE_C, TUBE_IN, TUBE_T, TUBE_H = (-0.05, 0.10), 0.022, 0.01, 0.07      # square receptacle: inner half width 2.2 cm
TUBE = [_box("tube_n", [TUBE_C[0] - TUBE_IN - TUBE_T, TUBE_C[1] + TUBE_IN, 0], [TUBE_C[0] + TUBE_IN + TUBE_T, TUBE_C[1] + TUBE_IN + TUBE_T, TUBE_H], SLOT),
        _box("tube_s", [TUBE_C[0] - TUBE_IN - TUBE_T, TUBE_C[1] - TUBE_IN - TUBE_T, 0], [TUBE_C[0] + TUBE_IN + TUBE_T, TUBE_C[1] - TUBE_IN, TUBE_H], SLOT),
        _box("tube_e", [TUBE_C[0] + TUBE_IN, TUBE_C[1] - TUBE_IN, 0], [TUBE_C[0] + TUBE_IN + TUBE_T, TUBE_C[1] + TUBE_IN, TUBE_H], SLOT),
        _box("tube_w", [TUBE_C[0] - TUBE_IN - TUBE_T, TUBE_C[1] - TUBE_IN, 0], [TUBE_C[0] - TUBE_IN, TUBE_C[1] + TUBE_IN, TUBE_H], SLOT)]

TASKS = {
    "box_tip": dict(object="obox", start=[-0.15, 0.0], yaw=0.0, fixtures=[], goal=dict(up=[-1, 0, 0], center=[-0.0425, 0.0], radius=0.10),
                    teacher="tip_grasp", desc="tip an oversized box 90 deg onto its far face"),
    "box_flip": dict(object="obox", start=[-0.17, 0.0], yaw=0.0, fixtures=[], goal=dict(up=[0, 0, -1], center=[-0.05, 0.0], radius=0.22),
                     teacher="flip_twice", desc="turn an oversized box upside down"),
    "box_turn_air": dict(object="obox", start=[-0.15, 0.0], yaw=0.0, fixtures=[], goal=dict(up=[-1, 0, 0], center=[-0.10, 0.0], radius=0.13),
                         teacher="turn_air", desc="same goal as box_tip; the teacher turns the box in the air"),
    "ball_stairs": dict(object="bigball", start=[-0.30, 0.0], yaw=0.0, fixtures=STAIRS, goal=dict(z_min=0.225, x_min=0.05, radius_y=0.2),
                        teacher="roll_up", mu_hand=0.0, cam=([0.05, -0.80, 0.50], [0.20, 0.0, 0.10]), desc="push a 28 cm ball up two 5 cm steps"),
    # tile_slot z_max: in the slot the tile's centre is at 1.2 cm (roof underside 3.2 cm); lying on the dst roof it is at 6 cm
    "tile_slot": dict(object="tile", start=[-0.12, 0.095], yaw=0.0, fixtures=SLOTS, goal=dict(up=[0, 0, -1], y_max=-0.115, x_range=[-0.17, -0.07], z_max=0.03),
                      teacher="slot_pinchroll", hand=dict(finger_kp=6.0, finger_max=1.5), desc="pull a tile out of a slot, turn it over, push it into the other slot"),
    "bar_insert": dict(object="bar", start=[-0.16, -0.06], yaw=0.0, fixtures=TUBE, goal=dict(up=[1, 0, 0], center=list(TUBE_C), radius=0.012, z_max=0.13),
                       teacher="fulcrum_insert", cam=([0.05, -0.50, 0.30], [0.07, 0.10, 0.10]),      # camera wide enough for the upright bar
                       desc="stand a 22 cm bar upright inside a 4.4 cm square receptacle"),
    "plate_flip": dict(object="plate", start=[-0.22, 0.0], yaw=0.0, fixtures=PLATFORM, goal=dict(up=[0, 0, -1], on_top=0.06, x_range=[-0.42, -0.06]),
                       teacher="edge_flip", desc="turn a thin plate on a platform upside down"),
}


def _box_axes(f):
    y = f.get("yaw", 0.0)
    return np.array([[np.cos(y), -np.sin(y), 0], [np.sin(y), np.cos(y), 0], [0, 0, 1.0]])     # columns: box axes (world)


def clearance(obj, p, q, fixtures):
    """Separation (m) between the object at (p, q) and the fixture boxes it does not rest on (boxes whose top is at or below
    the object's lowest point are skipped: supports); < 0: penetration depth. Separating-axis test over the box axes, the hull
    face normals and edge x box-axis crosses: exact for a penetration, a lower bound of a positive gap. inf: no box."""
    Rm = wxyz_to_R(q); p = np.asarray(p, float)
    zmin = float((Rm.apply(obj.hull_pts)[:, 2] + p[2]).min())
    out = np.inf
    for f in fixtures:
        c, h = np.asarray(f["center"], float), np.asarray(f["half"], float); A = _box_axes(f)
        if c[2] + h[2] <= zmin + 1e-4:
            continue
        if obj.radius is not None:                                   # sphere: exact distance from the centre
            L = (p - c) @ A; d = np.abs(L) - h
            out = min(out, float(np.linalg.norm(np.maximum(d, 0)) + min(d.max(), 0.0)) - obj.radius); continue
        for V, F in obj.parts:
            X = Rm.apply(V) + p; T = X[np.asarray(F)]
            nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); E = np.concatenate([T[:, 1] - T[:, 0], T[:, 2] - T[:, 1], T[:, 0] - T[:, 2]])
            ax = np.concatenate([A.T, nrm] + [np.cross(E, A[:, k]) for k in range(3)])
            nn = np.linalg.norm(ax, axis=1); ax = ax[nn > 1e-9] / nn[nn > 1e-9, None]
            po = X @ ax.T; pc = c @ ax.T; r = np.abs(ax @ A) @ h                 # object interval, box centre and radius per axis
            gap = np.maximum(pc - r - po.max(0), po.min(0) - pc - r)
            out = min(out, float(gap.max()))
    return out


def start_pose(task, obj, noise=0.0, seed=0, fixtures=None, clear=0.001, info=None, max_draws=2000):
    """Resting start pose (p, q wxyz) of a task, with optional +-1 cm, +-5 deg noise (x noise). fixtures: the scene's
    fixture boxes; a noisy draw closer than `clear` to any of them (an object starting inside a stop, a wall or a slot wall)
    is rejected and redrawn from the same seed stream, so every arm of a student gets the same starts. info (dict): gets
    clearance_mm (None: no fixture to clear) and draws."""
    from scipy.spatial.transform import Rotation as R
    from bdex.gct.motion import R_to_wxyz
    T = TASKS[task]; rng = np.random.default_rng(seed); best = None
    for k in range(max_draws if (noise and fixtures) else 1):
        xy = np.asarray(T["start"], float) + (rng.uniform(-1, 1, 2) * 0.01 * noise if noise else 0.0)
        yaw = T["yaw"] + (rng.uniform(-1, 1) * np.deg2rad(5) * noise if noise else 0.0)
        q = R_to_wxyz(R.from_euler("z", yaw))
        Rm = wxyz_to_R(q); z = -(Rm.apply(obj.hull_pts)[:, 2]).min()
        base = 0.0
        for f in T["fixtures"]:                       # resting on a fixture top (plate on the platform)
            c, h = np.asarray(f["center"]), np.asarray(f["half"])
            if abs(xy[0] - c[0]) <= h[0] and abs(xy[1] - c[1]) <= h[1] and c[2] - h[2] < 0.001 and f["name"] in ("platform",):
                base = max(base, c[2] + h[2])
        p = np.array([xy[0], xy[1], base + z + 0.0005])
        cl = clearance(obj, p, q, fixtures) if fixtures else np.inf
        if best is None or cl > best[2]:
            best = (p, q, cl)
        if cl >= clear - 1e-6:                          # the nominal start sits exactly `clear` from a student's stop / wall
            break
    if info is not None:
        info.update(clearance_mm=1000 * best[2] if np.isfinite(best[2]) else None, draws=k + 1)
    return best[0], best[1]


def evaluate(task, p, q, v=None, w=None):
    """Success from the measured final object state."""
    g = TASKS[task]["goal"]; Rm = wxyz_to_R(q); out = {}
    ok = True
    if "up" in g:
        e = up_axis_error(Rm, g["up"]); out["up_err_deg"] = e; ok &= e <= 15.0
    if "center" in g:
        d = float(np.linalg.norm(np.asarray(p[:2]) - g["center"])); out["center_dist"] = d; ok &= d <= g["radius"]
    if "z_max" in g:
        out["z"] = float(p[2]); ok &= p[2] <= g["z_max"]
    if "z_min" in g:
        out["z"] = float(p[2]); ok &= p[2] >= g["z_min"] and p[0] >= g["x_min"] and abs(p[1]) <= g["radius_y"]
    if "y_max" in g:
        out["y"] = float(p[1]); ok &= p[1] <= g["y_max"] and g["x_range"][0] <= p[0] <= g["x_range"][1]
    if "on_top" in g:
        out["z"] = float(p[2]); ok &= g["on_top"] < p[2] < g["on_top"] + 0.03 and g["x_range"][0] <= p[0] <= g["x_range"][1]
    if v is not None:
        rest = float(np.linalg.norm(v)) < 0.05 and float(np.linalg.norm(w)) < 0.5; out["resting"] = rest; ok &= rest
    out["success"] = bool(ok)
    return out


def goal_error(task, p, q):
    """Continuous goal error (for costs): orientation (deg / 15) + distance outside the goal region (cm / 3)."""
    g = TASKS[task]["goal"]; Rm = wxyz_to_R(q); c = 0.0
    if "up" in g:
        c += up_axis_error(Rm, g["up"]) / 15.0
    if "center" in g:
        c += max(0.0, float(np.linalg.norm(np.asarray(p[:2]) - g["center"])) - g["radius"]) * 100 / 3
    if "z_min" in g:
        c += max(0.0, g["z_min"] - p[2]) * 100 / 3 + max(0.0, g["x_min"] - p[0]) * 100 / 3
    if "z_max" in g:
        c += max(0.0, p[2] - g["z_max"]) * 100 / 3
    if "y_max" in g:
        c += max(0.0, p[1] - g["y_max"]) * 100 / 3 + max(0.0, g["x_range"][0] - p[0], p[0] - g["x_range"][1]) * 100 / 3
    if "on_top" in g:
        c += max(0.0, g["x_range"][0] - p[0], p[0] - g["x_range"][1]) * 100 / 3 + max(0.0, g["on_top"] - p[2]) * 100 / 3
    return float(c)


# ------------------------------------------------------------------------------------------------ boundary families (oct29)
# Parametric variants of three base tasks for the transfer-boundary sweeps. A variant keeps its base task's scene and goal
# type; only the named parameter changes. Variants have no teacher (goal-only students). Object mass stays that of the base
# object, so geometry and friction are the only variables.
#   box_tip__s{100 s}_m{10 mu}   the box_tip box scaled by s, object material mu (PhysX averages it with the table's 0.5)
#   ball_stairs__h{cm}           two steps of h cm each (landing 2 h); goal: the ball's centre above 2 h + r - 1.5 cm
#   plate_flip__t{mm}            the plate with thickness t mm
# MU_ENV: object -> object-table friction the wrench LP assumes (the averaged pair; base objects: 0.5 as before)
MU_ENV = {}
BOX_SCALES, BOX_MUS, BALL_STEPS_CM, PLATE_MM = (0.6, 0.8, 1.0, 1.25), (0.1, 0.5, 1.0), (2, 3.5, 5, 6.5), (8, 16, 32, 50)


def _register_variants():
    from bdex.gct.objects import SPECS
    base = SPECS["obox"]; L, W, H = base["box"]
    for s in BOX_SCALES:
        for mu in BOX_MUS:
            on = "obox_s%03d_m%02d" % (round(100 * s), round(10 * mu))
            SPECS[on] = dict(base, box=(L * s, W * s, H * s), mu=mu); MU_ENV[on] = 0.5 * (mu + 0.5)
            T = dict(TASKS["box_tip"], object=on, base="box_tip", desc="box_tip, box x%.2f, object friction %.1f" % (s, mu))
            x0 = T["start"][0]; T["goal"] = dict(T["goal"], center=[x0 + 0.5 * (L * s + H * s), 0.0])
            TASKS["box_tip__s%03d_m%02d" % (round(100 * s), round(10 * mu))] = T
    for h in BALL_STEPS_CM:
        hm = h / 100
        st = [_box("step1", [-0.13, -0.25, 0.0], [0.03, 0.25, hm], DARK), _box("step2", [0.03, -0.25, 0.0], [0.45, 0.25, 2 * hm], DARK)]
        g = dict(TASKS["ball_stairs"]["goal"], z_min=2 * hm + 0.14 - 0.015)
        TASKS["ball_stairs__h%02d" % round(10 * h)] = dict(TASKS["ball_stairs"], fixtures=st, goal=g, base="ball_stairs", desc="ball_stairs, %.1f cm steps" % h)
    pb = SPECS["plate"]
    for t in PLATE_MM:
        on = "plate_t%02d" % t
        SPECS[on] = dict(pb, box=(pb["box"][0], pb["box"][1], t / 1000)); MU_ENV[on] = 0.5
        TASKS["plate_flip__t%02d" % t] = dict(TASKS["plate_flip"], object=on, base="plate_flip", desc="plate_flip, %d mm plate" % t)


def base_task(task):
    """The base benchmark task of a variant (itself for a base task)."""
    return TASKS[task].get("base", task)


_register_variants()
