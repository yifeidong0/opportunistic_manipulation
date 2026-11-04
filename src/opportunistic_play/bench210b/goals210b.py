"""Phase 2.10b random stable goals (geometry only; no controller, no simulator oracle decides which goal is kept).

Stable poses: the Phase 2.8 per-object table (docs/cross_object_2_8b/SPLIT_V3.json, `poses` and `settle`), screened by STABLE:
  settle check passed, support margin >= 8 mm, and not a fragile upright pose of an elongated object (height >= 0.9 x the longest extent AND
  height / narrowest footprint side >= 1.8, e.g. a box standing on its small end).
A trial draws a start (stable pose i with the table's resting probability, yaw uniform, origin in START) and a goal by family:
  reorientation  stable pose j and yaw: stratum `yaw` (j = i, turn of 60-180 deg about the vertical) or `face` (j != i, support face changes);
                 geodesic start-goal >= 60 deg; position unscored.
  reposition     planar COM displacement 6-10 / 10-14 / 14-18 cm (band by trial index), direction uniform; orientation unscored.
  repose         both (rotation >= 60 deg and displacement >= 6 cm); the goal footprint is taken at the goal orientation.
Rejected (counted by reason): goal congruent with the start (hull chamfer < max(4 mm, 5 % of size): an orientation that looks identical, e.g. a
symmetric can turned about its axis), goal COM outside GOAL_COM or footprint outside FOOT, and fixture layouts violating clearance (polygon gaps,
fixtures210.poly_gap): start and goal footprints >= 5 mm from every box; for a position goal the goal footprint >= 2 cm + 10 % of the object's largest
horizontal extent, the 3 cm success disc >= 2 cm, the straight sweep from start to goal not cutting into any box and its second half >= 2 cm away.
Tolerances: 30 deg / 3 cm (secondary 15 deg / 1.5 cm)."""
from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as R

from opportunistic_play.bench210.fixtures210 import box_outline, footprint, poly_gap, realize
from opportunistic_play.envs.scenes29 import world_hull

START = dict(x=(-0.19, -0.02), y=(-0.16, 0.11)); GOAL_COM = dict(x=(-0.30, 0.06), y=(-0.24, 0.24)); FOOT = dict(x=(-0.36, 0.12), y=(-0.30, 0.30))
BANDS = [(0.06, 0.10), (0.10, 0.14), (0.14, 0.18)]
STABLE = dict(min_margin_m=0.008, upright_height_frac=0.9, upright_aspect=1.8)
CLEAR = dict(start=0.005, goal=0.02, goal_ext=0.10, disc=0.02, corridor_end=0.02, corridor_all=0.0)
TOL = dict(tol_deg=30.0, tol_m=0.03, tol2_deg=15.0, tol2_m=0.015)
MIN_ROT, MIN_DISP = 60.0, 0.06


def stable_table(obj_rec):
    """[(index, Rotation, info)] of usable stable poses and a list of (index, reason) of screened-out ones."""
    ext = np.asarray(eval(obj_rec["extents"]) if isinstance(obj_rec["extents"], str) else obj_rec["extents"], float)
    poses = eval(obj_rec["poses"]) if isinstance(obj_rec["poses"], str) else obj_rec["poses"]; st = eval(obj_rec["settle"]) if isinstance(obj_rec["settle"], str) else obj_rec["settle"]
    ok_settle = {s["i"]: bool(s["ok"]) for s in st}; keep, drop = [], []
    for i, p in enumerate(poses):
        foot = np.asarray(p["foot"], float); h = float(p["height"])
        if not ok_settle.get(i, False):
            drop.append((i, "settle")); continue
        if float(p["margin_m"]) < STABLE["min_margin_m"]:
            drop.append((i, "margin")); continue
        if h >= STABLE["upright_height_frac"] * ext.max() and h / max(foot.min(), 1e-6) >= STABLE["upright_aspect"]:
            drop.append((i, "upright_elongated")); continue
        keep.append((i, R.from_quat(p["q_xyzw"]), dict(prob=float(p["prob"]), margin=float(p["margin_m"]), height=h, foot=foot.tolist())))
    return keep, drop


def congruent(V, com_b, Ra, Rb, size):
    A = Ra.apply(V - com_b); B = Rb.apply(V - com_b); d = 0.5 * (cKDTree(B).query(A)[0].mean() + cKDTree(A).query(B)[0].mean())
    return d < max(0.004, 0.05 * size)


def in_box(xy, B):
    return B["x"][0] <= xy[0] <= B["x"][1] and B["y"][0] <= xy[1] <= B["y"][1]


def clearance_check(Fs, Fg, d, g_com, family, ext):
    """Acceptance of a complete fixture layout (module note); returns a reason or None."""
    pos = family in ("reposition", "repose"); a = np.linspace(0, 2 * np.pi, 24, endpoint=False); disc = np.asarray(g_com)[None] + TOL["tol_m"] * np.stack([np.cos(a), np.sin(a)], 1)
    sweep = footprint(np.r_[Fs, Fs + d, Fg]) if pos else None; late = footprint(np.r_[Fs + 0.5 * d, Fs + d, Fg]) if pos else None

    def check(boxes):
        for b in boxes:
            O = box_outline(b)
            if poly_gap(Fs, O) < CLEAR["start"] or poly_gap(Fg, O) < CLEAR["start"]:
                return "overlap"
            if pos:
                if poly_gap(Fg, O) < CLEAR["goal"] + CLEAR["goal_ext"] * ext or poly_gap(disc, O) < CLEAR["disc"]:
                    return "goal_clearance"
                if poly_gap(sweep, O) < CLEAR["corridor_all"] or poly_gap(late, O) < CLEAR["corridor_end"]:
                    return "corridor"
        return None
    return check


def sample_trial(tid, idx, asset, tool, family, V, com_b, size, table, fix_pool, rng, max_attempts=120):
    keep, _ = table; rej = {}
    bump = lambda k: rej.__setitem__(k, rej.get(k, 0) + 1)
    pr = np.array([k[2]["prob"] for k in keep]); pr = pr / pr.sum(); stratum = None
    if family != "reposition":
        stratum = "yaw" if (idx % 2 == 0 or len(keep) < 2) else "face"
    band = BANDS[idx % 3] if family != "reorientation" else None
    for attempt in range(max_attempts):
        a = int(rng.choice(len(keep), p=pr)); i, Ri, _ = keep[a]; psi = float(rng.uniform(-np.pi, np.pi)); Rs = R.from_rotvec([0, 0, psi]) * Ri
        xy = np.array([rng.uniform(*START["x"]), rng.uniform(*START["y"])]); Vs = world_hull(V, Rs, xy); com0 = (Rs.apply(com_b) + np.r_[xy, 0])[:2]
        Rg, j, psi_g = None, None, None
        if family != "reposition":
            if stratum == "yaw":
                j = i; dpsi = float(rng.choice([-1, 1]) * rng.uniform(np.radians(MIN_ROT), np.pi)); psi_g = psi + dpsi; Rg = R.from_rotvec([0, 0, psi_g]) * Ri
            else:
                others = [k for k in keep if k[0] != i]; b_ = others[int(rng.integers(len(others)))]; j = b_[0]; psi_g = float(rng.uniform(-np.pi, np.pi)); Rg = R.from_rotvec([0, 0, psi_g]) * b_[1]
            rot = float(np.degrees((Rg * Rs.inv()).magnitude()))
            if rot < MIN_ROT:
                bump("rot_small"); continue
            if congruent(V, com_b, Rs, Rg, size):
                bump("congruent"); continue
        d = np.zeros(2); g_com = com0
        if family != "reorientation":
            ang = rng.uniform(-np.pi, np.pi); d = rng.uniform(*band) * np.array([np.cos(ang), np.sin(ang)]); g_com = com0 + d
        Rg_ = Rg if Rg is not None else Rs
        xy_g = xy + d + ((Rs.apply(com_b) - Rg_.apply(com_b))[:2] if family == "repose" else 0.0)   # place the goal so that its COM lands at g_com
        Vg = world_hull(V, Rg_, xy_g); g_com = (Rg_.apply(com_b) + np.r_[xy_g, 0])[:2] if family != "reorientation" else g_com
        if family != "reorientation":
            if not in_box(g_com, GOAL_COM) or Vg[:, 0].min() < FOOT["x"][0] or Vg[:, 0].max() > FOOT["x"][1] or np.abs(Vg[:, 1]).max() > FOOT["y"][1]:
                bump("workspace"); continue
        boxes, turn, rec_id = None, None, None
        if fix_pool is not None:
            rec = fix_pool[int(rng.integers(len(fix_pool)))]; Fs = footprint(Vs); Fg = footprint(Vg); ext = float(np.ptp(Fs, axis=0).max())
            boxes, turn = realize(rec, Vs, keep_clear=[Vg], check=clearance_check(Fs, Fg, d, g_com, family, ext))
            if boxes is None:
                for w in turn:
                    bump(f"fixture_{w}")
                continue
            rec_id = rec["hash"]
        rot_info = None
        if Rg is not None:
            rv = (Rg * Rs.inv()).as_rotvec(); ax = rv / max(np.linalg.norm(rv), 1e-9)
            rot_info = dict(rot_deg=round(float(np.degrees(np.linalg.norm(rv))), 2), axis_tilt_deg=round(float(np.degrees(np.arccos(min(1.0, abs(ax[2]))))), 1), support_change=bool(j != i))
        return dict(id=tid, entry_k=int(idx), asset=asset, tool=tool, family=family, stratum=stratum, pose_start=int(i), pose_goal=(int(j) if j is not None else None),
                    psi_deg=round(float(np.degrees(psi)), 3), origin_xy=[float(x) for x in xy], q_start_xyzw=Rs.as_quat().tolist(),
                    q_goal_xyzw=(Rg.as_quat().tolist() if Rg is not None else None), p_goal_xy=([float(x) for x in g_com] if family != "reorientation" else None),
                    goal_origin_xy=[float(x) for x in xy_g], d_cm=round(float(np.linalg.norm(d) * 100), 2), band_cm=([int(100 * band[0]), int(100 * band[1])] if band else None), rot=rot_info,
                    n_fix=0 if boxes is None else len(boxes), recipe=rec_id, layout_turn=turn, boxes=boxes, rejected=rej, attempts=attempt + 1, **TOL)
    raise RuntimeError(f"no valid trial {tid}: {rej}")
