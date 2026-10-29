"""Student designs (oct29): one effector from a fixed library and 0-2 student fixtures from a parametric family.

A design is proposed by a rule from the teacher's physics description (propose_roles), uniformly at random (propose_random),
by a language model (scripts/crt/design_llm.py: llm_geom sees effector geometry only, llm_named also the effector names), or
taken from the hand-made students (hand_designs). Every design goes through the same search, wrench LP and transition
validation (scripts/crt/plan.py --design D --screen-only), and the best ones are planned in full (plan.py --design D). The
proposer never decides feasibility; selection uses only the screen's physics results, never effector names.

Fixture parameters, in the start-footprint frame (origin at the centre of the object's start footprint, x far from the
robot, y to the left, metres):
  type    stop (8 mm thick low bar), wall (3 cm thick block) or rail_pair (two 2 cm rails, one on each side of a lane)
  anchor  [x, y]: its larger component picks the side of the footprint the fixture stands at (+x far, -x near, +y left,
          -y right); the other component is the fixture's centre along that side. rail_pair: the lane direction
  offset  gap between the object's footprint edge and the fixture face (rail_pair: on each side of the lane)
  height  fixture height above the surface the object rests on
  length  fixture length along the side (rail_pair: along the lane, starting 5 cm behind the object)
Fixtures are axis-aligned (the planner's wall pivots need yaw 0) and stand on the surface under the start footprint.
"""

from __future__ import annotations

import json

import numpy as np

from bdex.crt.tasks import TASKS, clearance, start_pose
from bdex.gct.motion import wxyz_to_R

DARKF = [0.40, 0.42, 0.47, 1]
EFFECTORS = {"E1": "jaw", "E2": "jaw_push", "E3": "tool:spatula_wide", "E4": "tool:hook_thin_long", "E5": "tool:rod_thin"}
EFF_NAMES = {"E1": "parallel gripper (grasp or push)", "E2": "parallel gripper, push only", "E3": "spatula", "E4": "hook", "E5": "rod"}
# what a proposer that must not see names is told (bdex.gct.effectors: finger box, tool_boxes)
EFF_GEOM = {
    "E1": "two flat parallel fingers on the wrist; can close on an object up to 8.9 cm across (grasp) or push with the closed "
          "finger block (3.2 x 6.5 cm face); high-friction pads (mu about 1.0); reach: the wrist itself",
    "E2": "the same closed two-finger block used for pushing only (no grasp): a blunt 3.2 x 6.5 cm face, mu about 1.0",
    "E3": "rigid tool fixed to the wrist: 20 cm straight shaft, then a 2.5 cm step down to a flat plate 8 cm long x 7 cm wide x "
          "8 mm thick parallel to the shaft (the plate's leading edge can slide under an object); mu 0.55",
    "E4": "rigid tool fixed to the wrist: 20 cm thin shaft (12 x 6 mm section) ending in a 1.6 cm tip bent 90 degrees, the tip's "
          "inner face pointing back toward the wrist (can pull an object toward the robot from its far side); mu 0.55",
    "E5": "rigid tool fixed to the wrist: straight 22 cm shaft, 8 mm square section; pushes with its end or its side from up to "
          "22 cm away from the wrist; mu 0.55",
}
# oct29 extended library: YCB scans mounted on the wrist (bdex.gct.effectors.YCB_TOOLS); geometry text measured from the mesh
YCB_LIB = {"Y1": "yspatula", "Y2": "yfork", "Y3": "yspoon", "Y4": "yknife", "Y5": "yscrewdriver", "Y6": "yhammer", "Y7": "ywrench",
           "Y8": "pan", "Y9": "plate"}
YCB_NAMES = {"Y1": "spatula (YCB 033)", "Y2": "fork (YCB 030)", "Y3": "spoon (YCB 031)", "Y4": "knife (YCB 032)", "Y5": "flat screwdriver (YCB 044)",
             "Y6": "hammer (YCB 048)", "Y7": "adjustable wrench (YCB 042)", "Y8": "skillet (YCB 027)", "Y9": "plate (YCB 029)"}
EFFECTORS.update({k: "tool:" + v for k, v in YCB_LIB.items()})
EFF_NAMES.update(YCB_NAMES)
BASE_LIB = ("E1", "E2", "E3", "E4", "E5")
FULL_LIB = BASE_LIB + tuple(YCB_LIB)


def ycb_geometry(eid):
    """Geometry text of a YCB tool from its collision mesh in the wrist (TCP) frame: reach, overall width / thickness, the
    far end's width / thickness (last 3 cm), mass; a coarse shape word from those numbers only."""
    from bdex.gct.effectors import ycb_tool_parts
    parts, _, meta = ycb_tool_parts(YCB_LIB[eid]); V = np.concatenate([p.vertices for p in parts])
    x1 = V[:, 0].max(); far = V[V[:, 0] > x1 - 0.03]
    fw, ft = np.ptp(far[:, 1]), np.ptp(far[:, 2]); W, T = np.ptp(V[:, 1]), np.ptp(V[:, 2])
    shape = ("a wide flat end" if fw > 0.06 and ft < 0.03 else "a flat blade-like end" if ft < 0.012 and fw > 0.02 else
             "a narrow tip" if fw < 0.015 else "a head wider than the shaft" if fw > 1.8 * np.ptp(V[V[:, 0] < x1 * 0.5][:, 1]) else "a rounded end")
    return ("rigid tool fixed to the wrist (a scanned object): reaches %.0f cm beyond the wrist; overall %.1f cm wide and %.1f cm thick; "
            "its far end is %.1f cm wide and %.1f cm thick (%s); mass %.0f g; mu about 0.6" % (100 * x1, 100 * W, 100 * T, 100 * fw, 100 * ft, shape, 1000 * meta["mass"]))


FIXTURE_RANGES = {
    "stop": dict(offset=(0.001, 0.10), height=(0.004, 0.04), length=(0.05, 0.40), thick=0.008),
    "wall": dict(offset=(0.001, 0.12), height=(0.04, 0.20), length=(0.10, 0.50), thick=0.03),
    "rail_pair": dict(offset=(0.002, 0.06), height=(0.02, 0.12), length=(0.20, 0.90), thick=0.02),
}
FIXTURE_DESC = {
    "stop": "low bar 8 mm thick standing on the support surface (something the object can pivot or be stopped against)",
    "wall": "vertical block 3 cm thick (something to lean the object against, slide it along, or pivot it on)",
    "rail_pair": "two parallel rails 2 cm thick, one on each side of a lane the object travels along (lateral guidance)",
}
DEFAULT_LEN = dict(stop=0.30, wall=0.44, rail_pair=0.84)
X_MIN = -0.45                                       # no fixture closer to the robot base (x = -0.56)
MAX_FIXTURES = 2


def footprint(task, obj):
    """Start footprint (lo, hi, centre) of the object and the height of the surface under it."""
    p, q = start_pose(task, obj)
    X = wxyz_to_R(q).apply(obj.hull_pts) + p; lo, hi = X.min(0), X.max(0); c = 0.5 * (lo + hi)
    zb = float(lo[2] - 0.0005) if lo[2] > 0.002 else 0.0
    return lo, hi, c, zb


def clean(design):
    """Validated copy of a design dict: effector id known, at most MAX_FIXTURES fixtures of known types, parameters clipped
    into FIXTURE_RANGES. Returns (design, notes); notes list every repair (an unknown effector or type is an error)."""
    notes = []
    eid = str(design.get("effector_id", "")).strip()
    if eid not in EFFECTORS:
        return None, ["unknown effector_id %r" % eid]
    fx = []
    for i, f in enumerate(list(design.get("fixtures") or [])):
        if len(fx) >= MAX_FIXTURES:
            notes.append("more than %d fixtures: dropped the rest" % MAX_FIXTURES); break
        t = str(f.get("type", "")).strip()
        if t not in FIXTURE_RANGES:
            return None, ["fixture %d: unknown type %r" % (i, t)]
        R = FIXTURE_RANGES[t]; g = {}
        try:
            a = [float(v) for v in f.get("anchor", [1.0, 0.0])][:2]
            g["anchor"] = a if len(a) == 2 and np.isfinite(a).all() and max(map(abs, a)) > 0 else [1.0, 0.0]
            if g["anchor"] != a:
                notes.append("fixture %d: anchor %r replaced by [1, 0]" % (i, f.get("anchor")))
            for k in ("offset", "height", "length"):
                v = f.get(k)
                if v is None:
                    v = DEFAULT_LEN[t] if k == "length" else sum(R[k]) / 2
                    notes.append("fixture %d: %s missing, set to %.3f" % (i, k, v))
                v = float(v)
                if not np.isfinite(v):
                    return None, ["fixture %d: %s not finite" % (i, k)]
                vc = float(np.clip(v, *R[k]))
                if abs(vc - v) > 1e-9:
                    notes.append("fixture %d: %s %.3f clipped to %.3f" % (i, k, v, vc))
                g[k] = vc
        except (TypeError, ValueError) as e:
            return None, ["fixture %d: %s" % (i, e)]
        fx.append(dict(type=t, **g))
    return dict(effector_id=eid, fixtures=fx, rationale=str(design.get("rationale", ""))[:600]), notes


def build_fixtures(task, design, obj):
    """Fixture boxes of a (clean) design (dicts as student.student_fixtures: name, center, half, color, student=True), task
    fixtures first. Raises ValueError if a fixture overlaps the object's start pose (clearance < 1 mm)."""
    lo, hi, c, zb = footprint(task, obj)
    out = [dict(f, student=False) for f in TASKS[task]["fixtures"]]
    for i, f in enumerate(design["fixtures"]):
        R = FIXTURE_RANGES[f["type"]]; th = R["thick"]; a = np.asarray(f["anchor"], float)
        k = int(np.argmax(np.abs(a))); o = 1 - k; sg = 1.0 if a[k] > 0 else -1.0
        cen, half = np.zeros(3), np.zeros(3)
        if f["type"] in ("stop", "wall"):
            edge = hi[k] if sg > 0 else lo[k]
            cen[k] = edge + sg * (f["offset"] + th / 2); half[k] = th / 2
            cen[o] = c[o] + a[o]; half[o] = f["length"] / 2
            cen[2] = zb + f["height"] / 2; half[2] = f["height"] / 2
            boxes = [(f"d{i}_{f['type']}", cen, half)]
        else:                                           # rail_pair: lane along k in direction sg
            back = lo[k] if sg > 0 else hi[k]
            start = back - sg * 0.05
            boxes = []
            for s_, nm in ((1, "l"), (-1, "r")):
                cb, hb = np.zeros(3), np.zeros(3)
                cb[k] = start + sg * f["length"] / 2; hb[k] = f["length"] / 2
                cb[o] = (hi[o] + f["offset"] + th / 2) if s_ > 0 else (lo[o] - f["offset"] - th / 2); hb[o] = th / 2
                cb[2] = zb + f["height"] / 2; hb[2] = f["height"] / 2
                boxes.append((f"d{i}_rail_{nm}", cb, hb))
        for nm, cb, hb in boxes:
            if cb[0] - hb[0] < X_MIN:                   # keep clear of the robot base: shorten toward +x
                x1 = cb[0] + hb[0]; x0 = X_MIN
                if x1 - x0 < 0.01:
                    raise ValueError("%s lies at the robot base (x < %.2f)" % (nm, X_MIN))
                cb[0], hb[0] = 0.5 * (x0 + x1), 0.5 * (x1 - x0)
            out.append(dict(name=nm, center=cb.tolist(), half=hb.tolist(), color=DARKF, student=True))
    p, q = start_pose(task, obj)
    cl = clearance(obj, p, q, [f for f in out if f["student"]])
    if cl < 0.001 - 1e-6:
        raise ValueError("a design fixture is %.1f mm from the object's start pose (needs >= 1 mm)" % (1000 * cl))
    return out


def student_of(design_id, design):
    """plan.py's student dict for a design."""
    eid = design["effector_id"]
    fx = ", ".join("%s h %.0f mm off %.0f mm at %s" % (f["type"], 1000 * f["height"], 1000 * f["offset"], np.round(f["anchor"], 2).tolist())
                   for f in design["fixtures"]) or "open table"
    return dict(effector=EFFECTORS[eid], fixtures=[], label="design %s: %s, %s" % (design_id, EFF_NAMES[eid], fx), design=design)


def load(path):
    d = json.loads(open(path).read())
    dd, notes = clean(d)
    if dd is None:
        raise ValueError("invalid design %s: %s" % (path, notes))
    return d.get("id") or str(path).rsplit("/", 1)[-1].rsplit(".", 1)[0], dict(d, **dd)


# ------------------------------------------------------------------------------------------------ hand-made designs

def hand_designs(task):
    """The hand-made students of a task (student.TASK_STUDENTS) as designs (their fixture boxes come from
    student.student_fixtures, so plan.py keeps running them by student name; listed here for the comparison tables)."""
    from bdex.crt.student import STUDENTS, TASK_STUDENTS
    inv = {v: k for k, v in EFFECTORS.items()}
    return {s: dict(effector_id=inv[STUDENTS[s]["effector"]], fixtures_named=STUDENTS[s]["fixtures"]) for s in TASK_STUDENTS.get(task, [])}


# ------------------------------------------------------------------------------------------------ random proposer

def propose_random(task, n=6, seed=0, lib=BASE_LIB):
    """n designs drawn uniformly: effector uniform; 0, 1 or 2 fixtures (probability 1/3 each); type uniform; side uniform over
    the four footprint sides, position along the side uniform in +-5 cm; offset, height, length uniform in their ranges."""
    rng = np.random.default_rng(10 ** 5 + seed + 97 * sum(map(ord, task)))
    out = []
    for _ in range(n):
        fx = []
        for _ in range(int(rng.integers(0, MAX_FIXTURES + 1))):
            t = str(rng.choice(list(FIXTURE_RANGES))); R = FIXTURE_RANGES[t]
            side = int(rng.integers(4)); along = float(rng.uniform(-0.05, 0.05))
            a = [[1.0, along], [-1.0, along], [along, 1.0], [along, -1.0]][side]
            fx.append(dict(type=t, anchor=a, **{k: float(rng.uniform(*R[k])) for k in ("offset", "height", "length")}))
        out.append(dict(effector_id=str(rng.choice(list(lib))), fixtures=fx, rationale="uniform random draw"))
    return out


# ------------------------------------------------------------------------------------------------ role-derived proposer

def _arr(v):
    """float array of a description entry, None if missing or not finite."""
    if v is None:
        return None
    v = np.asarray(v, float)
    return v if v.size and np.isfinite(v).all() else None


def _eff_order(ep_list, obj):
    """Effectors ranked by which hand contact they must reproduce (teacher episodes, object frame): a hand force with an upward
    component applied low on the object (lifting from below) -> the thin plate (E3) first; a force pulling toward the robot
    applied on the far half -> the bent tip (E4); a contact more than 12 cm above the support -> the long shafts (E5, E4);
    otherwise the gripper (E1 grasp, E2 push). Uses geometry descriptors only (blade thickness, tip direction, reach)."""
    ext = np.asarray(obj.extents, float); score = {e: 0.0 for e in EFFECTORS}
    for e in ep_list:
        x = _arr(e.get("eq_contact_obj")); x = _arr(e.get("centroid_obj")) if x is None else x; d = _arr(e.get("dir_obj"))
        if x is None or d is None:
            continue
        fm = e.get("f_med"); w = max(float(fm) if fm is not None and np.isfinite(fm) else 0.0, 1.0)
        low = x[2] < -0.25 * ext[2]; high = x[2] + 0.5 * ext[2] > 0.12
        if d[2] > 0.3 and low:
            score["E3"] += 2 * w
        if d[0] < -0.4 and x[0] > 0:
            score["E4"] += 2 * w
        if high:
            score["E5"] += 1.5 * w; score["E4"] += 0.5 * w
        if d[2] < -0.3:
            score["E2"] += w; score["E1"] += 0.8 * w
        score["E1"] += 0.3 * w
    return sorted(EFFECTORS, key=lambda k: -score[k]), score


def propose_roles(task, D, obj, n=6):
    """Designs from the teacher's physics description D (teacher_physics.describe_teacher): every contact role the hand or the
    environment plays that a single gripper contact cannot hold by itself becomes a fixture where that role acts.
      pivot on the support at a footprint edge   -> stop at that edge (keeps the pivot from sliding), height ~ 15 % of the
                                                    object's height; a pivot near the centre line (a rolling
                                                    sphere) -> stop on the side of the travel direction
      release while tilted with the COM within  -> wall beyond the falling side (a passive rest that makes the intermediate
      5 mm of the support edge (or behind it)        state stable)
      hand in the air (no environment contact)   -> stops in the turning direction (sequential tip-overs replace the in-air
                                                    turn)
      lateral guide or long travel (> 15 cm)     -> rail_pair along the travel direction
    Effectors: _eff_order. Returns n designs: the top two effectors x the fixture sets, in order of how many roles they cover."""
    ext = np.asarray(obj.extents, float); H = float(ext[2]); opts = []
    segs, evs, eps = D["segments"], D["events"], D["episodes"]
    g = TASKS[task]["goal"]; s0 = np.asarray(TASKS[task]["start"], float)
    gxy = np.asarray(g["center"], float) if "center" in g else (np.array([0.5 * sum(g["x_range"]), g["y_max"]]) if "y_max" in g else (
        np.array([g["x_min"], 0.0]) if "x_min" in g else s0))
    gd = gxy - s0; kg = int(np.argmax(np.abs(gd))); sg_goal = 1.0 if gd[kg] >= 0 else -1.0     # travel direction to the goal
    dirs = []
    for s in segs:                                     # direction the object moves / turns toward (world x / y at the start)
        if s["kind"] == "pivot" and _arr(s.get("x_obj")) is not None:
            x = _arr(s["x_obj"]); k = int(np.argmax(np.abs(x[:2])))
            if abs(x[k]) < 0.25 * ext[k]:              # pivot near the centre line (a rolling sphere): the travel direction
                dirs.append(("pivot", kg, sg_goal, s.get("carrier") or ""))
            else:
                dirs.append(("pivot", k, 1.0 if x[k] > 0 else -1.0, s.get("carrier") or ""))
        elif s["kind"] == "slide" and _arr(s.get("disp")) is not None:
            dv = _arr(s["disp"]); k = int(np.argmax(np.abs(dv[:2])))
            dirs.append(("slide", k, 1.0 if dv[k] > 0 else -1.0, s.get("carrier") or ""))
        elif s["kind"] == "free":
            ax = _arr(s.get("axis_obj")); ax = np.array([0, 1.0, 0]) if ax is None else ax; k = 1 - int(np.argmax(np.abs(ax[:2])))
            dirs.append(("free", k, 1.0, ""))
    anchor = lambda k, sg: [sg, 0.0] if k == 0 else [0.0, sg]
    for kind, k, sg, carrier in dirs:
        if kind == "pivot":
            opts.append(([dict(type="stop", anchor=anchor(k, sg), offset=0.002, height=float(np.clip(0.15 * H, 0.006, 0.03)), length=0.30)], "pivot on %s: a stop holds the pivot edge" % (carrier or "the support")))
        if kind == "free":
            opts.append(([dict(type="stop", anchor=anchor(k, 1.0), offset=0.002, height=0.008, length=0.30)], "turn in the air: tip it over a stop instead"))
            opts.append(([dict(type="stop", anchor=anchor(k, -1.0), offset=0.002, height=0.008, length=0.30)], "turn in the air: tip it over a stop instead (other side)"))
        if kind == "slide" and sum(float(np.linalg.norm(_arr(x["disp"])[:2])) for x in segs if x["kind"] == "slide" and _arr(x.get("disp")) is not None) > 0.15:
            opts.append(([dict(type="rail_pair", anchor=anchor(k, sg), offset=0.01, height=0.06, length=0.84)], "long slide: rails guide it"))
    rel = [e for e in evs if e["kind"] == "release" and 30 < (e.get("tilt") or 0) < 150 and not (np.isfinite(e.get("margin", np.nan)) and e["margin"] > 0.005)]
    if rel and dirs:
        kind, k, sg, _ = dirs[0]
        opts.append(([dict(type="wall", anchor=anchor(k, sg), offset=float(np.clip(0.6 * H, 0.005, 0.12)), height=0.16, length=0.44)],
                     "released while tilted %.0f deg: a wall gives a passive rest" % rel[0]["tilt"]))
    guide = any("guide" in (s.get("roles") or {}) and s["roles"]["guide"] > 0.05 for s in segs)
    if guide or (dirs and any(c.startswith("fixture:step") for _, _, _, c in dirs)):
        kind, k, sg, _ = dirs[0]
        opts.append(([dict(type="rail_pair", anchor=anchor(k, sg), offset=0.01, height=0.06, length=0.84)], "guided travel: rails on both sides"))
    if len(opts) >= 2:                                 # the first two roles together
        opts.insert(0, (opts[0][0] + opts[1][0], opts[0][1] + "; " + opts[1][1]))
    opts.append(([], "no fixture: the effector alone"))
    effs, sc = _eff_order(eps, obj)
    out, seen = [], set()
    for fx, why in opts:
        for e in effs[:2]:
            key = json.dumps([e, fx], sort_keys=True)
            if key not in seen:
                seen.add(key); out.append(dict(effector_id=e, fixtures=fx, rationale="%s; effector %s (role score %.1f)" % (why, e, sc[e])))
    return out[:n]
