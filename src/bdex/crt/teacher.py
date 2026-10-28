"""Oracle teacher demonstrations: rule-based contact-mode programs for a simulated MANO hand, tuned by trajectory
optimisation (CEM in physics, scripts/crt/make_teacher.py).

A program is a list of phases. Each phase places hand keypoints (fingertips, palm centre, palm-normal and finger-direction
pseudo points) at targets in the object's world-aligned box frame (origin at the centre of the object's current world
bounding box, world axes), so the same program works after the object has turned. Phase kinds:

  reach    min-jerk hand motion to a stand-off pose (pre-contact) and finger interpolation to the phase posture
  close    move onto the contact pose and close the fingers past contact (press / squeeze)
  act      the object is driven along a primitive path (pivot about its support edge, slide, carry, climb); the hand target
           is the planned object pose composed with the hand's pose relative to the object at the start of the phase
           (anchor = full pose, or position only for a rolling ball); the clock slows when the object lags
  release  fingers open, the hand backs off along the approach direction and up
  wait     hold still while the object settles

Finger postures are DexCanvas frames (configs/crt/postures.json). Wrist motion is min-jerk (bell-shaped speed, as in
human reaching). Physical validity: the hand is a force-limited body (bdex.crt.hand); the object moves only by contact.
"""

from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R, Slerp

from bdex.crt import primitives as P
from bdex.crt.hand import FINGERS, HandKin, load_postures
from bdex.crt.modes import frame_contacts, signature, stored_frames, track_contacts, track_velocity
from bdex.crt.tasks import TASKS, evaluate, goal_error
from bdex.gct.motion import R_to_wxyz, wxyz_to_R

CTRL = 25
DT = 1.0 / CTRL
PRESHAPE = -0.4            # flexion offset of the pre-grasp shape (rad): opens the thumb-finger aperture by ~6 cm
TIMING = 1.0               # duration scale of reach / close / release (0.65 with a faster hand reaches human wrist speeds but breaks
                           # three teachers; kept at 1 for the v1 experiment, see docs/crt/action.md). The human-speed
                           # variant is opt-in: TIMINGS below, docs/crt/teachers_fast.md


# ------------------------------------------------------------------------------------------------ hand placement

class Placer:
    def __init__(self):
        self.kin = HandKin(); self.post = load_postures()
        self.q = {k: self.kin.q_of(v["q"]) for k, v in self.post.items()}
        # "flat": the DexCanvas open hand with the thumb brought into the palm plane (CMC flexion -0.4 rad), for pressing a
        # surface with the whole hand (the open posture's thumb hangs 6 cm below the palm and jams against the surface)
        fl = self.q["open"].copy(); fl[self.kin.names.index("j1_thumb_cmc_flex")] = -0.4; self.q["flat"] = fl
        # "point2": the open hand with ring and little finger curled (+0.9 rad on their flexion joints): index and middle
        # straight, so a fingertip press goes along the finger bones (a thin strip, a narrow face)
        pt = fl.copy()
        for i, n in enumerate(self.kin.names):
            if (n.startswith("j4_ring") or n.startswith("j5_pinky")) and any(x in n for x in ("flex", "pip", "dip")):
                pt[i] += 0.9
        self.q["point2"] = np.clip(pt, self.kin.lim[:, 0], self.kin.lim[:, 1])
        self._kp = {}

    def keypoints(self, name, flex=0.0):
        """Hand-frame keypoints of a posture: fingertips, palm centre (on the palm skin), palm normal (-z), finger dir (+x)."""
        key = (name, round(flex, 3))
        if key not in self._kp:
            q = self.posture(name, flex); T = self.kin.tips(q); F = self.kin.frames(q)
            mcp = np.mean([F[f"{f}_mcp"][0] for f in ("index", "middle", "ring", "pinky")], 0)
            palm = 0.5 * (mcp + F["palm"][0]); palm[2] = self.palm_skin_z(palm) + 0.001   # on the palm skin (collision mesh)
            self._kp[key] = dict(T, palm=palm)
        return self._kp[key]

    def palm_skin_z(self, c):
        if not hasattr(self, "_palm_V"):
            import trimesh
            from bdex.crt.hand import HAND_SRC, R_PJ
            self._palm_V = R_PJ.apply(trimesh.load(str(HAND_SRC / "meshes" / "palm.stl")).vertices)
        V = self._palm_V; near = V[(np.abs(V[:, 0] - c[0]) < 0.015) & (np.abs(V[:, 1] - c[1]) < 0.015)]
        return float(near[:, 2].min()) if len(near) else float(c[2])

    def posture(self, name, flex=0.0, blend_open=0.0):
        """Joint vector of a posture, with extra flexion `flex` (rad) on the flexion joints, blended toward 'open'."""
        q = self.q[name].copy()
        if flex:
            for i, n in enumerate(self.kin.names):
                if any(s in n for s in ("flex", "pip", "dip", "_ip")):
                    q[i] += flex
        if blend_open:
            q = (1 - blend_open) * q + blend_open * self.q["open"]
        return np.clip(q, self.kin.lim[:, 0], self.kin.lim[:, 1])

    def place(self, name, targets, normal=None, fdir=None, flex=0.0, w_dir=0.05):
        """Hand pose (p, R) putting the posture's keypoints at the world targets {kp: xyz} (least squares; the palm
        keypoint weighs 0.6), with soft orientation terms: the palm faces `normal`, the fingers point along `fdir`
        (w_dir in m^2 per unit of (1 - cos)). Rotation: 12 yaws about the normal, each refined locally; position in closed
        form for a given rotation."""
        from scipy.optimize import minimize
        K = self.keypoints(name, flex)
        A = np.array([K[k] for k in targets]); B = np.array([np.asarray(x, float) for x in targets.values()])
        W = np.array([0.6 if k == "palm" else 1.0 for k in targets])
        nrm = None if normal is None else np.asarray(normal, float) / np.linalg.norm(normal)
        fd = None if fdir is None else np.asarray(fdir, float) / np.linalg.norm(fdir)

        def pos(Rh):
            return (W[:, None] * (B - Rh.apply(A))).sum(0) / W.sum()

        def f(rv):
            Rh = R.from_rotvec(rv); p = pos(Rh)
            c = float((W * ((Rh.apply(A) + p - B) ** 2).sum(1)).sum())
            if nrm is not None:
                c += w_dir * (1 - Rh.apply([0, 0, -1.0]) @ nrm)
            if fd is not None:
                c += 0.5 * w_dir * (1 - Rh.apply([1.0, 0, 0]) @ fd)
            return c
        n0 = nrm if nrm is not None else np.array([0, 0, -1.0])
        x = np.cross(n0, [0, 1.0, 0]) if abs(n0[1]) < 0.9 else np.cross(n0, [1.0, 0, 0]); x /= np.linalg.norm(x)
        R0 = R.from_matrix(np.stack([x, np.cross(-n0, x), -n0], 1))
        best = None
        for yaw in np.deg2rad(np.arange(0, 360, 30)):
            r0 = (R.from_rotvec(yaw * n0) * R0).as_rotvec()
            res = minimize(f, r0, method="Powell", options=dict(xtol=1e-4, ftol=1e-8, maxiter=2000))
            if best is None or res.fun < best.fun:
                best = res
        Rh = R.from_rotvec(best.x)
        return pos(Rh), Rh


def _kabsch(A, B, w):
    w = w / w.sum(); ca = (w[:, None] * A).sum(0); cb = (w[:, None] * B).sum(0)
    H = ((A - ca) * w[:, None]).T @ (B - cb)
    U, S, Vt = np.linalg.svd(H); d = np.sign(np.linalg.det(Vt.T @ U.T))
    Rm = Vt.T @ np.diag([1, 1, d]) @ U.T
    return R.from_matrix(Rm), cb - Rm @ ca


# ------------------------------------------------------------------------------------------------ object frame helpers

def box_frame(obj, p, q):
    """World-aligned box frame of the object's current pose: (centre, half extents) of its world bounding box."""
    X = wxyz_to_R(q).apply(obj.hull_pts) + p
    lo, hi = X.min(0), X.max(0)
    return 0.5 * (lo + hi), 0.5 * (hi - lo)


def kp_world(spec, c, h):
    """spec = (fx, fy, fz[, dx, dy, dz]): fractions of the half extents plus a metric offset, in the box frame."""
    s = np.asarray(spec, float)
    off = s[3:6] if len(s) >= 6 else np.zeros(3)
    return c + s[:3] * h + off


# ------------------------------------------------------------------------------------------------ programs

def _ph(kind, T, **kw):
    return dict(kind=kind, T=T, **kw)


def program(name):
    """Scripted contact-mode programs (box frame fractions; world directions). Parameters tuned by CEM are named in
    `params` with ranges; `x` (dict) overrides them."""
    if name == "tip_grasp":
        # hand on top of the box's near half, fingers over to the +y face, thumb on the -y face (a span grasp across the
        # 11 cm width); lift the near end: the box pivots on its far bottom edge, which the table holds; guide it down
        grip = dict(posture="span", tips=dict(thumb=(-0.45, -1, -0.3, 0, -0.003, 0), middle=(-0.45, 1, 0.7, 0, 0.003, 0), ring=(-0.75, 1, 0.55, 0, 0.003, 0)),
                    normal=(0, 0, -1))
        return [_ph("reach", 1.4, standoff=0.05, **grip), _ph("close", 0.6, **grip),
                _ph("act", 2.4, anchor="pose", motion=dict(type="pivot", dir=(1, 0, 0), angle="release"), **grip),
                _ph("release", 0.6), _ph("wait", 1.4)]
    if name == "flip_twice":
        p1 = program("tip_grasp")
        return p1[:4] + [_ph("wait", 0.8)] + p1[:4] + [_ph("wait", 1.4)]
    if name == "turn_air":
        # the same span grasp at the middle of the box; lift, turn 90 deg about the world y axis in the air, set it down on
        # its far face, release
        grip = dict(posture="span", tips=dict(thumb=(0.0, -1, -0.3, 0, -0.003, 0), middle=(0.0, 1, 0.7, 0, 0.003, 0), ring=(-0.3, 1, 0.55, 0, 0.003, 0)),
                    normal=(0, 0, -1))
        return [_ph("reach", 1.4, standoff=0.05, **grip), _ph("close", 0.6, **grip),
                _ph("act", 2.8, anchor="pose", motion=dict(type="carry", lift=0.07, rot=(0, 90, 0)), **grip),
                _ph("release", 0.6), _ph("wait", 1.2)]
    if name == "roll_up":
        # flat hand on the back of the ball a little below its centre, fingers up: push forward and slightly up, so the push
        # passes above each step edge and rolls the ball over it (a push from above the centre passes behind the edge)
        push = dict(posture="flat", tips=dict(palm=(-1.0, 0, -0.05, -0.004, 0, 0)), normal=(1, 0, 0.25), fdir=(0, 0, 1), approach=(1, 0, 0.1))
        return [_ph("reach", 1.4, standoff=0.06, **push), _ph("close", 0.5, **push),
                _ph("act", 1.4, anchor="steer", motion=dict(type="roll_to_edge", dir=(1, 0, 0)), **push),
                _ph("act", 2.4, anchor="steer", motion=dict(type="pivot_edge", dir=(1, 0, 0)), **push),
                _ph("act", 1.4, anchor="steer", motion=dict(type="roll_to_edge", dir=(1, 0, 0)), **push),
                _ph("act", 2.4, anchor="steer", motion=dict(type="pivot_edge", dir=(1, 0, 0)), **push),
                _ph("release", 0.6), _ph("wait", 4.0)]
    if name == "slot_swap":
        # press the 3 cm exposed strip with the flat hand (fingers along the slot mouth) and drag the tile out; pick it up by
        # its two ends (span grasp), turn it over in the air, set it down in front of the other slot; push it in with the
        # fingertips
        drag = dict(posture="point2", tips=dict(index=(0.15, -0.6, 1, 0, 0, 0.001), middle=(-0.15, -0.6, 1, 0, 0, 0.001)),
                    normal=(0, 0.6, -0.8), fdir=(0, 0.6, -0.8), press_dir=(0, -0.3, -1), release_flex=0.0, release_up=True)
        pick = dict(posture="press", place_flex=0.1, flex=0.08, preshape=-0.5, release_flex=-0.7, tips=dict(thumb=(-1, 0.0, 0.0, -0.002, 0, 0), middle=(1, 0.0, 0.0, 0.002, 0, 0)),
                    normal=(0, 0, -1))
        shove = dict(posture="point2", tips=dict(index=(0.25, 1, 0.1, 0, 0.002, 0), middle=(-0.25, 1, 0.1, 0, 0.002, 0)),
                     normal=(0, 0, -1), fdir=(0, -1, -0.2), press_dir=(0, -1, 0), approach=(0, -0.6, -0.8))
        return [_ph("reach", 1.3, standoff=0.04, **drag), _ph("close", 0.5, **drag),
                _ph("act", 2.4, anchor="position", motion=dict(type="slide", dxy=(0, -0.10), until=(1, "<", 0.058)), **drag), _ph("release", 0.6),
                _ph("reach", 1.3, standoff=0.05, **pick), _ph("close", 0.6, **pick),
                _ph("act", 3.8, anchor="pose", settle=0.8, motion=dict(type="carry", lift=0.14, rot=(180, 0, 0), to=(-0.12, -0.045)), **pick),
                _ph("release", 0.6),
                _ph("reach", 1.2, standoff=0.08, **shove), _ph("close", 0.5, **shove),
                _ph("act", 2.6, anchor="position", motion=dict(type="slide_to", xy=(-0.12, -0.16)), **shove),
                _ph("release", 0.6), _ph("wait", 1.0)]
    if name == "slot_pinchroll":
        # drag the tile out with two straight fingertips, then turn it over in two in-hand quarter turns with the palm above
        # the tile: pinch the two short ends from above (thumb on the near end face, index / ring / middle on the far one),
        # lift, roll the wrist 90 deg about the pinch axis and set the tile down, first on its long edge, then (a second pinch
        # from above) flat and upside down in front of the other slot; push it in with the fingertips on its near side face.
        # A single 180 deg turn in a rigid grasp cannot end with the palm above: the turn maps a hand above the tile to below.
        # Drag: fingertips nearer the middle of the exposed strip than in slot_swap, lifted off without moving the fingers
        # (a fingertip that slides to the front edge and extends there stands the tile up on its long edge).
        drag = dict(posture="point2", tips=dict(index=(0.15, -0.4, 1, 0, 0, 0.001), middle=(-0.15, -0.4, 1, 0, 0, 0.001)),
                    normal=(0, 0.6, -0.8), fdir=(0, 0.6, -0.8), press_dir=(0, -0.3, -1), release_flex=0.2, release_up=True,
                    release_from="measured")
        # pinch below mid-height of the end faces (a pinch at the top edges slips); the palm tilted 30 deg toward the thumb
        # end so that the DexCanvas span posture's thumb and middle tips both reach the end faces (placement residual 0.1 cm)
        pick_flat = dict(posture="span", flex=0.15, preshape=-0.4, release_flex=-0.7, release_up=True, normal=(-0.5, 0, -0.87),
                         tips=dict(thumb=(-1, 0.0, -0.2, -0.002, 0, 0), middle=(1, 0.0, -0.2, 0.002, 0, 0)))
        pick_edge = dict(pick_flat, flex=0.1, tips=dict(thumb=(-1, 0.0, 0.0, -0.002, 0, 0), middle=(1, 0.0, 0.0, 0.002, 0, 0)))
        # push with the fingertips on the near (+y) side face, in two strokes: fingers 30 deg down while the wrist is above
        # the source shelf (normal and finger direction consistent), then nearly level for the last 4 cm (fingertips 30 deg
        # down ride up onto the top face and stop at the shelf roof)
        push = dict(posture="point2", tips=dict(index=(0.35, 1, 0.2, 0, 0.002, 0), middle=(-0.35, 1, 0.2, 0, 0.002, 0)),
                    normal=(0, 0.5, -0.87), fdir=(0, -0.87, -0.5), press_dir=(0, -1, 0), approach=(0, -1, 0), release_flex=0.0,
                    release_from="measured")
        push_in = dict(push, tips=dict(index=(0.35, 1, 0.0, 0, 0.002, 0), middle=(-0.35, 1, 0.0, 0, 0.002, 0)),
                       normal=(0, 0.2, -0.98), fdir=(0, -0.98, -0.2))
        return [_ph("reach", 1.3, standoff=0.04, **drag), _ph("close", 0.5, **drag),
                _ph("act", 2.4, anchor="position", motion=dict(type="slide", dxy=(0, -0.10), until=(1, "<", 0.058)), **drag), _ph("release", 0.6),
                _ph("reach", 1.3, standoff=0.05, **pick_flat), _ph("close", 0.6, **pick_flat),
                _ph("act", 3.0, anchor="pose", settle=0.6, motion=dict(type="carry", lift=0.05, rot=(-90, 0, 0), to=(-0.12, -0.03)), **pick_flat),
                _ph("release", 0.6),
                _ph("reach", 1.3, standoff=0.05, **pick_edge), _ph("close", 0.6, **pick_edge),
                _ph("act", 3.0, anchor="pose", settle=0.6, motion=dict(type="carry", lift=0.06, rot=(-90, 0, 0), to=(-0.12, -0.05)), **pick_edge),
                _ph("release", 0.6),
                _ph("reach", 1.2, standoff=0.05, **push), _ph("close", 0.5, **push),
                _ph("act", 2.0, anchor="position", motion=dict(type="slide_to", xy=(-0.12, -0.12), until=(1, "<", -0.10)), **push),
                _ph("release", 0.6),
                _ph("reach", 1.0, standoff=0.04, **push_in), _ph("close", 0.5, **push_in),
                _ph("act", 2.0, anchor="position", motion=dict(type="slide_to", xy=(-0.12, -0.15), until=(1, "<", -0.135)), **push_in),
                _ph("release", 0.6), _ph("wait", 1.0)]
    if name == "insert_upright":
        # pinch across the middle of the bar (thumb on -y, index on +y), lift, turn it upright in the air
        # (body x up), lower it into the receptacle, release
        grip = dict(posture="thin_pinch", place_flex=0.15, preshape=-0.7, flex=0.05, tips=dict(thumb=(0.0, -1, 0.1, 0, -0.002, 0), index=(0.0, 1, 0.1, 0, 0.002, 0)), normal=(0, 0, -1))
        return [_ph("reach", 1.4, standoff=0.05, **grip), _ph("close", 0.6, **grip),
                _ph("act", 3.4, anchor="pose", motion=dict(type="carry", lift=0.11, rot=(0, -90, 0), to=(-0.05, 0.10)), **grip),
                _ph("release", 0.7), _ph("wait", 1.4)]
    if name == "fulcrum_insert":
        # fulcrum lift, as people stand up a stick: pinch the far (+x) end across its width from above (thumb on +y,
        # index on -y, fingers forward); raise that end along the arc about the near bottom edge, which stays on the table
        # (the fulcrum), the wrist turning with the bar to upright (95 deg planned: the compliant grip lags ~5 deg); the
        # upright bar then hangs from the pinch near its top: lift it over the 7 cm rim to 8 cm above its rest height
        # over the receptacle (turning it exactly upright), re-aim its lower end at the opening (the bar swings about the
        # pinch axis during the move, so the measured lower end, not the centre, is aimed), lower it in; with the lower
        # end on the floor, move the top over it (upright), release straight up.
        # Squeeze: the pinch is placed at flex 0.15 (aperture = bar width + pads) and closed by only 0.06 rad more: past
        # ~0.25 the DexCanvas pinch's thumb and index tips cross, and the closing thumb then twists the bar (yaw) instead
        # of squeezing it
        pinch = dict(posture="pinch", place_flex=0.15, preshape=-0.25, flex=0.06, release_flex=-0.3, release_up=True,
                     tips=dict(thumb=(0.7, 1, 0.1, 0, 0.004, 0), index=(0.7, -1, 0.1, 0, -0.004, 0)), normal=(0, 0, -1))
        return [_ph("reach", 1.4, standoff=0.05, **pinch), _ph("close", 0.7, **pinch),
                _ph("act", 2.6, anchor="pose", motion=dict(type="pivot", dir=(-1, 0, 0), angle="release", rel=95.0), **pinch),
                _ph("act", 4.0, anchor="pose", motion=dict(type="carry", lift=0.03, rot=(0, 0, 0), align=(1, 0, 0), to=(-0.05, 0.10), z_above=0.08), **pinch),
                _ph("act", 1.2, anchor="pose", motion=dict(type="carry", lift=0.0, rot=(0, 0, 0), aim=(-1, 0, 0), to=(-0.05, 0.10), z_above=0.08), **pinch),
                _ph("act", 2.0, anchor="pose", motion=dict(type="carry", lift=0.0, rot=(0, 0, 0), aim=(-1, 0, 0), to=(-0.05, 0.10)), **pinch),
                _ph("act", 1.0, anchor="pose", settle=0.4, motion=dict(type="carry", lift=0.0, rot=(0, 0, 0), align=(1, 0, 0), aim=(-1, 0, 0), to=(-0.05, 0.10)), **pinch),
                _ph("release", 0.7), _ph("wait", 1.4)]
    if name == "edge_flip":
        # flat hand on the plate drags it over the platform edge (5 cm overhang); thumb under the overhang, index on top:
        # lift that edge, the plate pivots on its far edge; past vertical it falls over onto its back
        drag = dict(posture="flat", tips=dict(palm=(-0.2, 0.0, 1, 0, 0, 0.0)), normal=(0, 0, -1), fdir=(1, 0, 0))
        # palm up, straight fingers slid under the overhang (approach along -x), fingertips lift the edge
        lift = dict(posture="flat", tips=dict(index=(0.55, 0.15, -1, 0, 0, -0.002), middle=(0.55, -0.15, -1, 0, 0, -0.002)),
                    normal=(0, 0, 1), fdir=(-1, 0, 0), press_dir=(0, 0, 1), approach=(-1, 0, 0))
        return [_ph("reach", 1.3, standoff=0.04, **drag), _ph("close", 0.5, **drag),
                _ph("act", 2.2, anchor="position", motion=dict(type="slide", dxy=(0.115, 0)), **drag), _ph("release", 0.6),
                _ph("reach", 1.4, standoff=0.05, **lift), _ph("close", 0.6, **lift),
                _ph("act", 2.6, anchor="pose", motion=dict(type="pivot", dir=(-1, 0, 0), angle="release", rel=105.0), **lift),
                _ph("release", 0.6), _ph("wait", 2.5)]
    raise KeyError(name)


PARAMS = dict(          # name: (lo, hi, default) — per act phase unless noted
    dx=(-0.012, 0.012, 0.0), dy=(-0.012, 0.012, 0.0), dz=(-0.012, 0.012, 0.0),       # keypoint shift of the whole grip (m)
    press=(0.0, 0.02, 0.004),                                                       # press / squeeze depth into the object (m)
    flex=(0.0, 0.45, 0.2),                                                          # extra finger flexion during contact (rad)
    tscale=(0.7, 1.5, 1.0),                                                         # act duration scale
    rel=(55.0, 115.0, 75.0),                                                        # pivot release angle (deg; a program may set its own default)
    lead=(0.0, 0.25, 0.08),                                                         # look-ahead of the object reference (s)
)


# ------------------------------------------------------------------------------------------------ timing variants
# Opt-in human-speed timing (docs/crt/teachers_fast.md): Runner(timing="fast") or CRT_TEACHER_TIMING=fast;
# scripts/crt/make_teacher.py --timing fast writes to results/crt/teachers_fast. Unset / "default": the v1 / v2 teachers,
# unchanged. Free-space motion is fast and blended (a reach does not stop at its stand-off pose), contact phases keep
# their min-jerk / object-following profiles, scaled. The palm drive gets a velocity feed-forward (HandSim.set_feedforward),
# without which the hand cannot exceed 0.43 m/s; its force (spring + damping) stays clamped to F_MAX / T_MAX.
TIMINGS = dict(
    fast=dict(
        ff=True,             # palm drive velocity feed-forward
        reach_v=1.0,         # peak wrist speed of a free-space reach (m/s): duration from the arc length, min-jerk-like
        reach_w=7.0,         # peak wrist angular speed of a reach (rad/s)
        reach_min=0.35,      # shortest reach (s)
        reach_rot_frac=0.8,  # the reach's turn is done at this fraction of the transport (1: coupled to the position)
        blend=True,          # reach + the close's approach as one movement: no stop at the stand-off pose
        approach_v=0.25,     # wrist speed passing the stand-off pose (m/s); the approach decelerates from it to rest
        approach_k=1.7,      # approach duration = approach_k * stand-off distance / approach_v
        approach_extra=0.0,  # blend: the transport ends this much farther back along the approach (m)
        close=0.6,           # duration scale of the close phase (its squeeze part when blended)
        act=0.5,             # duration scale of the object-following phases (after the CEM tscale); a list = per act phase
        settle=0.5,          # scale of an act phase's final hold
        clock_tol=2.0,       # scale of the object-lag tolerance (2 cm, 0.3 rad) at which an act phase's clock slows
        lead_in=True,        # an object-following phase (pose / material / position anchor) starts on its path's first
                             # sample: the clock starts `lead` behind. Without it the first target is `lead` + 1 samples into
                             # a path that is now 2-3x shorter, a step the feed-forward hand follows (the tile was yanked
                             # off the table at 1.2 m/s, the box at 0.74 m/s and 7 rad/s in the first 0.24 s of a carry)
        ff_feedback=False,   # feed-forward also for targets computed from the measured object (steer, progress anchors)
        release_open=0.2,    # finger opening in place before the back-off (s)
        release_v=0.6,       # peak wrist speed of the back-off (m/s)
        release_min=0.25,    # shortest back-off (s)
        wait=0.5,            # scale of a pause between two contact phases
        final_wait=0.7,      # scale of the final wait (the object must be at rest for evaluate)
        per_program=dict(    # overrides by program name (tuned on the nominal start + 8 noisy starts, scripts/crt/timing_sweep.py)
            tip_grasp=dict(act=0.4),                     # at 0.5 the pivot stays below 0.21 m/s (median 0.18)
            # the ball pushes are already at human speed (median 0.34 m/s); faster pushes roll it off the landing, a
            # blended close changes which noisy starts climb the second step: only the free-space motion is faster
            roll_up=dict(act=1.0, final_wait=1.0, blend=False, close=1.0),
            edge_flip=dict(approach_extra=0.04),         # fingers under a 5 cm overhang: a longer straight approach
            slot_pinchroll=dict(act=[0.3, 0.4, 0.4, 0.3, 0.3]),   # drag and the two pushes are the slowest phases
        ),
    ),
)


def timing_profile(name=None, program_name=None):
    """(profile dict or None, name). name None: the CRT_TEACHER_TIMING environment variable; '' / 'default': None (the
    v1 / v2 timing). With program_name, that program's overrides are merged in."""
    import os
    name = os.environ.get("CRT_TEACHER_TIMING", "") if name is None else name
    if name in ("", "default"):
        return None, "default"
    tm = dict(TIMINGS[name]); tm.update(tm.get("per_program", {}).get(program_name, {}))
    return tm, name


def _quintic(L, v0, v1, D, n):
    """Arc length at n equal steps over D s of a quintic from 0 to L with end speeds v0, v1 and zero end accelerations
    (v0 = v1 = 0: the min-jerk profile); clipped monotone."""
    s = np.arange(1, n + 1) / n
    h = 10 * s ** 3 - 15 * s ** 4 + 6 * s ** 5
    g0 = s - 6 * s ** 3 + 8 * s ** 4 - 3 * s ** 5
    g1 = -4 * s ** 3 + 7 * s ** 4 - 3 * s ** 5
    return np.clip(np.maximum.accumulate(L * h + v0 * D * g0 + v1 * D * g1), 0.0, L)


def n_act(prog):
    return sum(p["kind"] == "act" for p in prog)


def param_names(prog):
    return [f"{k}@{j}" for j in range(n_act(prog)) for k in PARAMS]


def defaults(prog):
    acts = [p for p in prog if p["kind"] == "act"]

    def d(k):
        b, j = k.split("@"); a = acts[int(j)]
        if b == "rel":
            return a["motion"].get("rel", PARAMS["rel"][2])
        return a.get(b, PARAMS[b][2]) if b in ("flex", "press") else PARAMS[b][2]    # a program may set its own flex / press
    return np.array([d(k) for k in param_names(prog)])


def bounds(prog):
    lo = np.array([PARAMS[k.split("@")[0]][0] for k in param_names(prog)]); hi = np.array([PARAMS[k.split("@")[0]][1] for k in param_names(prog)])
    return lo, hi


# ------------------------------------------------------------------------------------------------ execution

class Runner:
    """Executes a program in a HandSim and records the demonstration."""

    def __init__(self, sim, task, placer=None, timing=None):
        self.sim, self.task = sim, task; self.T = TASKS[task]; self.obj = sim.obj
        self.pl = placer or Placer()
        # opt-in timing variant (TIMINGS); None reads CRT_TEACHER_TIMING; unset = the v1 / v2 timing
        self.tm, self.timing = timing_profile(timing, self.T["teacher"])

    def _steps(self, P_, R_, Q_, t, k, rec, record):
        """Timing variant: send one target per control step; returns (t, max hand force on the object)."""
        fm = 0.0
        for i in range(len(P_)):
            self.sim.set_targets(P_[i], R_[i], Q_[i]); self.sim.step(); t += DT
            fm = max(fm, self._log(rec, t, k, record))
        return t, fm

    def _reach_fast(self, cur, sp, g_R, q_pre, g_p=None, appr=None):
        """Timing variant: free-space reach to the stand-off pose sp (arc 4 cm up, as the default reach), quintic progress
        along the arc length with peak speed ~reach_v; with g_p (blend) it passes sp at approach_v and goes straight on to
        the grasp pose g_p, decelerating to rest (no stop at sp). approach_extra (m, blend only): the transport ends that much
        farther back along the approach direction appr, so the straight approach is longer (a hand descending onto a stand-off
        pose close to the object sweeps its fingertips through it). Returns per-step targets (P, R list, fingers)."""
        tm = self.tm; cur_p, cur_R, cur_q = cur
        if g_p is not None and appr is not None and tm.get("approach_extra", 0.0):
            sp = sp - tm["approach_extra"] * np.asarray(appr, float) / np.linalg.norm(appr)
        s = np.linspace(0, 1, 401); X = cur_p + np.outer(s, sp - cur_p); X[:, 2] += 0.04 * np.sin(np.pi * s)
        Lc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]); LA = float(Lc[-1])
        ang = float((g_R * cur_R.inv()).magnitude()); v1 = tm["approach_v"] if g_p is not None else 0.0
        fr = min(1.0, tm.get("reach_rot_frac", 1.0))
        DA = max(tm["reach_min"], 1.875 * LA / tm["reach_v"], 1.875 * ang / (tm["reach_w"] * fr)); nA = max(2, int(round(DA * CTRL)))
        u = _quintic(LA, 0.0, v1, DA, nA); sa = np.interp(u, Lc, s) if LA > 1e-6 else P.min_jerk(np.arange(1, nA + 1) / nA)
        PA = cur_p + np.outer(sa, sp - cur_p); PA[:, 2] += 0.04 * np.sin(np.pi * sa)
        # the hand turns on its own min-jerk clock, done at reach_rot_frac of the transport (people orient the hand before
        # the final approach; a hand still turning when it reaches the stand-off pose sweeps its fingertips into the object)
        sr = P.min_jerk(np.clip(np.arange(1, nA + 1) / (nA * fr), 0, 1)) if fr < 1.0 else sa
        sl = Slerp([0, 1], R.concatenate([cur_R, g_R])); RA = list(sl(sr))
        fa = P.min_jerk(np.arange(1, nA + 1) / nA); QA = [(1 - f) * cur_q + f * q_pre for f in fa]
        if g_p is None:
            return PA, RA, QA
        LB = float(np.linalg.norm(g_p - sp)); DB = max(0.12, tm["approach_k"] * LB / max(v1, 1e-3)); nB = max(2, int(round(DB * CTRL)))
        uB = _quintic(LB, v1, 0.0, DB, nB); PB = sp + np.outer(uB / max(LB, 1e-9), g_p - sp)
        return np.concatenate([PA, PB]), RA + [g_R] * nB, QA + [q_pre] * nB

    def _grip_targets(self, ph, p, q, j_par, standoff=0.0):
        c, h = box_frame(self.obj, p, q)
        sh = np.array([j_par.get("dx", 0.0), j_par.get("dy", 0.0), j_par.get("dz", 0.0)])
        tg = {k: kp_world(v, c, h) + sh for k, v in ph["tips"].items()}
        nrm = np.asarray(ph["normal"], float); nrm /= np.linalg.norm(nrm)
        pdir = np.asarray(ph.get("press_dir", nrm), float); pdir /= np.linalg.norm(pdir)     # press direction (default: palm normal)
        pf = ph.get("place_flex", 0.0)                    # thin objects: place with the partly closed posture
        hp, hR = self.pl.place(ph["posture"], tg, normal=nrm, fdir=ph.get("fdir"), flex=pf)
        K = self.pl.keypoints(ph["posture"], pf)
        self.residual = {k: float(np.linalg.norm(hR.apply(K[k]) + hp - x)) for k, x in tg.items()}
        if standoff:
            hp = hp - standoff * nrm + np.array([0, 0, 0.5 * standoff])
        return hp, hR, pdir

    def _path(self, motion, p, q, T, j_par):
        n = max(2, int(T * CTRL) + 1)
        Rm = wxyz_to_R(q); fx = self.T["fixtures"]
        ty = motion["type"]
        if ty == "pivot":
            Pp, a = P.tip_edge(self.obj, p, Rm, motion["dir"], fx)
            ang = np.deg2rad(j_par.get("rel", motion.get("rel", 75.0))) if motion.get("angle") == "release" else P.landing_angle(self.obj, p, Rm, Pp, a, fx)
            return P.pivot_path(p, Rm, Pp, a, ang, n)
        if ty == "slide":
            return P.slide_path(p, Rm, motion["dxy"], motion.get("dyaw", 0.0), n)
        if ty == "slide_to":                     # to an absolute xy (corrects where the previous phase left the object)
            return P.slide_path(p, Rm, np.asarray(motion["xy"]) - np.asarray(p[:2]), 0.0, n)
        if ty == "carry":
            R1 = R.from_euler("xyz", motion["rot"], degrees=True) * Rm
            if motion.get("align") is not None:          # opt-in: end with this body axis exactly up (corrects a tilt)
                u = R1.apply(motion["align"]); ax = np.cross(u, P.Z); s_ = float(np.linalg.norm(ax))
                if s_ > 1e-9:
                    R1 = R.from_rotvec(ax / s_ * np.arctan2(s_, float(u @ P.Z))) * R1
            to = motion.get("to")
            p1 = np.array([to[0], to[1], 0.0]) if to is not None else np.array([p[0], p[1], 0.0])
            p1[2] = -(R1.apply(self.obj.hull_pts)[:, 2]).min() + 0.002 + motion.get("z_above", 0.0)   # opt-in: end above the rest pose
            if to is not None and motion.get("aim") is not None:
                # opt-in: `to` is where this body point (fractions of the half extents, e.g. the lower end) ends, not the centre
                H = self.obj.hull_pts; hc, hh = 0.5 * (H.max(0) + H.min(0)), 0.5 * (H.max(0) - H.min(0))
                p1[:2] -= R1.apply(hc + np.asarray(motion["aim"], float) * hh)[:2]
            return P.carry_path(p, Rm, p1, R1, motion["lift"], n)
        if ty == "climb":
            return climb_path(self.obj, p, Rm, motion["dir"], fx, n)
        if ty in ("roll_to_edge", "pivot_edge"):
            return climb_step(self.obj, p, Rm, motion["dir"], fx, n, ty)
        raise KeyError(ty)

    def run(self, x=None, record=False, start=None, seed=0):
        sim, pl = self.sim, self.pl; tm = self.tm
        if bool(tm and tm.get("ff")) != bool(getattr(sim, "ff", False)):
            sim.set_feedforward(bool(tm and tm.get("ff")))
        if getattr(sim, "ff", False):
            sim.ff_force_max = sim.ff_torque_max = 0.0
        blended = False                          # timing variant: the last reach already did the close's approach
        prog = program(self.T["teacher"]); names = param_names(prog)
        xv = defaults(prog) if x is None else np.asarray(x, float)
        par = [dict() for _ in range(n_act(prog))]
        for k, v in zip(names, xv):
            b, j = k.split("@"); par[int(j)][b] = float(v)
        p0, q0 = start if start is not None else __import__("bdex.crt.tasks", fromlist=["start_pose"]).start_pose(self.task, self.obj)
        # the hand starts open, 12 cm behind and 12 cm above the object's bounding box
        c0, h0 = box_frame(self.obj, np.asarray(p0, float), q0)
        hp = c0 + np.array([-(h0[0] + 0.12) - 0.10, 0.0, h0[2] + 0.12]); hR = R.from_euler("y", 25, degrees=True)
        qf = pl.posture("open")
        sim.reset(p0, q0, hp, hR, qf); sim.step(40)
        rec = dict(t=[], p=[], q=[], v=[], w=[], palm_p=[], palm_q=[], qf=[], contacts=[], phase=[], sig=[]); self.debug = []
        t = 0.0; ia = -1; fail = ""; fmax = 0.0
        cur_p, cur_R, cur_q = hp, hR, qf
        last_grip = None
        for k, ph in enumerate(prog):
            m = sim.measure(); po, qo = m["p"], m["q"]
            jp = par[ia + 1] if ia + 1 < len(par) else (par[-1] if par else {})
            if ph["kind"] == "act":
                ia += 1; jp = par[ia]
            T = ph["T"] * (jp.get("tscale", 1.0) if ph["kind"] == "act" else (TIMING if ph["kind"] in ("reach", "close", "release") else 1.0))
            if tm is not None:                   # timing variant (reach and release durations follow from distances)
                if ph["kind"] == "act":
                    T *= tm["act"][ia] if isinstance(tm["act"], (list, tuple)) else tm["act"]
                elif ph["kind"] == "close":
                    T = ph["T"] * tm["close"]
                elif ph["kind"] == "wait":
                    T = ph["T"] * (tm["final_wait"] if k == len(prog) - 1 else tm["wait"])
            n = max(1, int(round(T * CTRL)))
            if ph["kind"] in ("reach", "close"):
                # reach: pre-shaped hand (the posture with its flexion joints extended: a wide aperture) at the grasp pose
                # moved back against the approach direction; close: move onto the grasp pose still pre-shaped, then close
                # the fingers past contact (posture + flex) and press along the palm normal
                g_p, g_R, nrm = self._grip_targets(ph, po, qo, jp)
                appr = np.asarray(ph.get("approach", (0, 0, -1.0)), float); appr /= np.linalg.norm(appr)
                q_pre = pl.posture(ph["posture"], ph.get("preshape", PRESHAPE) + 0.5 * ph.get("place_flex", 0.0))
                if ph["kind"] == "reach":
                    segs = [(g_p - ph.get("standoff", 0.05) * appr, g_R, q_pre, 1.0, 0.04)]
                else:
                    self.debug.append((k, {kk: round(100 * v, 1) for kk, v in self.residual.items()}))
                    segs = [(g_p, g_R, q_pre, 0.45, 0.0), (g_p + jp.get("press", ph.get("press", 0.006)) * nrm, g_R,
                                                                 pl.posture(ph["posture"], ph.get("place_flex", 0.0) + jp.get("flex", 0.2)), 0.55, 0.0)]
                if tm is not None and ph["kind"] == "reach":
                    nxt = prog[k + 1] if k + 1 < len(prog) else None
                    blended = bool(tm["blend"] and nxt is not None and nxt["kind"] == "close")
                    P_, R_, Q_ = self._reach_fast((cur_p, cur_R, cur_q), segs[0][0], g_R, q_pre, g_p if blended else None, appr)
                    t, fm = self._steps(P_, R_, Q_, t, k, rec, record); fmax = max(fmax, fm)
                    cur_p, cur_R, cur_q = np.asarray(P_[-1], float), R_[-1], Q_[-1]
                    segs = []
                elif tm is not None and blended:     # the approach was part of the reach: squeeze only (from where the
                    segs = [segs[1][:3] + (1.0, 0.0)]  # reach ended to the re-measured grasp pose + press)
                    blended = False
                for (t_p, t_R, q_to, frac, up) in segs:
                    m_ = max(1, int(round(n * frac)))
                    path = _hand_path(cur_p, cur_R, t_p, t_R, m_, via_up=up)
                    for i in range(m_):
                        s = P.min_jerk((i + 1) / m_)
                        sim.set_targets(path[0][i], path[1][i], (1 - s) * cur_q + s * q_to)
                        sim.step(); t += DT
                        fmax = max(fmax, self._log(rec, t, k, record))
                    cur_p, cur_R, cur_q = t_p, t_R, q_to
                last_grip = (ph, appr if ph.get("approach") else nrm)
            elif ph["kind"] == "act":
                # timing variant: targets computed from the measured object every step (steer, progress) get no velocity
                # feed-forward (it would feed the object's own motion back into the push); the clock's lag tolerance
                # scales with the speed-up (a fixed lag in metres is a shorter delay at a higher speed)
                ff_off = tm is not None and sim.ff and ph["anchor"] in ("steer", "progress") and not tm.get("ff_feedback", False)
                if ff_off:
                    sim.set_feedforward(False)
                ctol = tm.get("clock_tol", 1.0) if tm is not None else 1.0
                Pp, Pq = self._path(ph["motion"], po, qo, T, jp)
                if ph["anchor"] in ("progress", "steer"):  # equal index steps = equal distances (the lead is in metres)
                    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Pp, axis=0), axis=1))])
                    if L[-1] > 1e-4:
                        ii = np.searchsorted(L, np.linspace(0, L[-1], len(Pp))).clip(0, len(Pp) - 1); Pp, Pq = Pp[ii], Pq[ii]
                    step_m = max(L[-1] / max(len(Pp) - 1, 1), 1e-4)
                X0R = wxyz_to_R(Pq[0]); X0p = Pp[0]
                if ph["anchor"] in ("pose", "material"):
                    T_R = X0R.inv() * cur_R; T_p = X0R.inv().apply(cur_p - X0p)
                else:                                            # position / progress: the hand keeps its world orientation
                    T_R = cur_R; T_p = cur_p - X0p
                tau, lead = 0.0, jp.get("lead", 0.08)
                if tm is not None and tm.get("lead_in") and ph["anchor"] not in ("progress", "steer"):
                    tau = -lead * CTRL                   # timing variant: the target leaves the path start smoothly
                steps, i_ref = 0, 0
                while tau < len(Pp) - 1 and steps < 3 * len(Pp):
                    m = sim.measure()
                    if ph["anchor"] == "steer":
                        # rolling object: the palm stays on its back, measured every step, and pushes toward the planned
                        # path `lead` ahead (a person steers a ball the same way); push from slightly below the centre
                        w_ = slice(i_ref, min(len(Pp), i_ref + 15))
                        i_ref = i_ref + int(np.argmin(np.linalg.norm(Pp[w_] - m["p"], axis=1)))
                        tau = max(tau + 0.15, float(i_ref))
                        j = int(min(len(Pp) - 1, i_ref + max(1, round((0.02 + 0.1 * lead) / step_m))))
                        dv = Pp[j] - m["p"]; dh = dv.copy(); dh[2] = 0
                        if np.linalg.norm(dh) < 1e-4:
                            dh = np.asarray(ph["motion"].get("dir", (1, 0, 0)), float)
                        dh /= np.linalg.norm(dh)
                        jf = int(min(len(Pp) - 1, i_ref + max(2, round(0.06 / step_m))))
                        climbing = Pp[jf][2] > m["p"][2] + 0.004          # an edge ahead: scoop from below-behind (45 deg)
                        if climbing:                                       # at an edge push straight over it: a sideways
                            dh = np.asarray(ph["motion"].get("dir", (1, 0, 0)), float); dh[2] = 0; dh /= np.linalg.norm(dh)   # component rolls the ball along the edge
                        dc = dh + np.array([0, 0, jp.get("tilt", 0.0) if climbing else 0.12]); dc /= np.linalg.norm(dc)
                        r_ = self.obj.radius
                        ahead = Pp[j] - m["p"]; La = float(np.linalg.norm(ahead))
                        cen = m["p"] + (ahead * min(1.0, 0.015 / La) if La > 1e-6 else 0.0)  # move with the planned roll (a
                        palm_w = cen - (r_ - jp.get("press", 0.001)) * dc + np.array([0, 0, jp.get("dz", 0.0) + 0.02])   # static palm locks it by friction)
                        h_R = _frame(dc, np.cross(dc, [0, 0, 1.0]) if climbing else np.array([0, 0, 1.0]))   # scooping: fingers sideways
                        K = self.pl.keypoints(ph["posture"]); h_p = palm_w - h_R.apply(K["palm"])
                    elif ph["anchor"] == "progress":
                        # pushing: the clock is the object's measured progress along the planned path; the hand keeps
                        # `lead` ahead of it (the object is never left behind by the plan)
                        w_ = slice(i_ref, min(len(Pp), i_ref + 12))
                        i_ref = i_ref + int(np.argmin(np.linalg.norm(Pp[w_] - m["p"], axis=1)))
                        tau = max(tau + 0.15, float(i_ref))
                        j = int(min(len(Pp) - 1, i_ref + max(1, round((0.008 + 0.06 * lead) / step_m))))
                        h_R = T_R; h_p = Pp[j] + T_p
                    else:
                        i_ref = int(min(len(Pp) - 1, max(tau, 0.0))); e = np.linalg.norm(m["p"] - Pp[i_ref]) / (0.02 * ctol) + (wxyz_to_R(m["q"]) * wxyz_to_R(Pq[i_ref]).inv()).magnitude() / (0.3 * ctol)
                        tau += float(np.clip(1.4 - 0.5 * e, 0.2, 1.0))
                        j = int(min(len(Pp) - 1, tau + lead * CTRL))
                        XR = wxyz_to_R(Pq[j]); Xp = Pp[j]
                        fj = min(len(Pp) - 1.0, tau + lead * CTRL) - j
                        if tm is not None and j < len(Pp) - 1 and fj > 1e-9:     # timing variant: between two path samples
                            XR = Slerp([0, 1], R.concatenate([XR, wxyz_to_R(Pq[j + 1])]))(fj)   # (a slowed clock moves
                            Xp = (1 - fj) * Pp[j] + fj * Pp[j + 1]                            # the target smoothly)
                        if ph["anchor"] == "pose":
                            h_R = XR * T_R; h_p = XR.apply(T_p) + Xp
                        elif ph["anchor"] == "material":    # no slip at the contact: the palm moves with the touched point
                            h_R = cur_R; h_p = XR.apply(T_p) + Xp
                        else:
                            h_R = T_R; h_p = Xp + T_p
                    sim.set_targets(h_p, h_R, cur_q); sim.step(); t += DT; steps += 1
                    fmax = max(fmax, self._log(rec, t, k, record))
                    cur_p, cur_R = h_p, h_R
                    un = ph["motion"].get("until")                    # (axis, "<" or ">", value): stop once the object is there
                    if un is not None:
                        v_ = sim.measure()["p"][un[0]]
                        if (v_ < un[2]) if un[1] == "<" else (v_ > un[2]):
                            break
                for _ in range(int(ph.get("settle", 0.0) * (tm["settle"] if tm is not None else 1.0) * CTRL)):     # hold the final target: the force-limited hand catches up
                    sim.set_targets(cur_p, cur_R, cur_q); sim.step(); t += DT
                    fmax = max(fmax, self._log(rec, t, k, record))
                if ff_off:
                    sim.set_feedforward(True)
            elif ph["kind"] == "release":
                # open the fingers in place (40 %), then back off against the approach direction and up (60 %)
                nrm = last_grip[1] if last_grip else np.array([0, 0, -1.0])
                # relax the grasp (the phase posture, slightly extended) instead of snapping the hand fully open: an open
                # flick of stiff fingers kicks a light object
                lg = last_grip[0] if last_grip else {}
                if lg.get("release_from") == "measured":
                    # opt-in: release from where the force-limited hand actually is, not from the last commanded target (a
                    # target left ahead of a lagging or blocked push makes the hand lunge forward when it lets go)
                    cur_p, cur_R = sim.hand_pose()
                q_to = pl.posture(lg["posture"], lg["release_flex"]) if "release_flex" in lg else pl.posture("open", PRESHAPE / 2)
                # back off: straight up after a press from above (dragging the fingertips off sideways tips a light object),
                # otherwise against the approach direction and up
                g_p = cur_p + (np.array([0, 0, 0.09]) if lg.get("release_up") else -0.05 * nrm + np.array([0, 0, 0.05]))
                n1 = max(1, int(0.4 * n)); n2 = max(1, n - n1)
                if tm is not None:                   # timing variant: open in release_open s, back off at ~release_v peak
                    n1 = max(1, int(round(tm["release_open"] * CTRL)))
                    n2 = max(1, int(round(max(tm["release_min"], 1.875 * float(np.linalg.norm(g_p - cur_p)) / tm["release_v"]) * CTRL)))
                for i in range(n1):
                    s = P.min_jerk((i + 1) / n1)
                    sim.set_targets(cur_p, cur_R, (1 - s) * cur_q + s * q_to); sim.step(); t += DT
                    fmax = max(fmax, self._log(rec, t, k, record))
                for i in range(n2):
                    s = P.min_jerk((i + 1) / n2)
                    sim.set_targets(cur_p + s * (g_p - cur_p), cur_R, q_to); sim.step(); t += DT
                    fmax = max(fmax, self._log(rec, t, k, record))
                cur_p, cur_q = g_p, q_to
            else:
                for i in range(n):
                    sim.set_targets(cur_p, cur_R, cur_q); sim.step(); t += DT
                    fmax = max(fmax, self._log(rec, t, k, record))
            m = sim.measure()
            if np.linalg.norm(m["v"]) > 3.0 or not np.isfinite(m["p"]).all():
                fail = "explosion"; break
        m = sim.measure()
        ev = evaluate(self.task, m["p"], m["q"], m["v"], m["w"])
        out = dict(eval=ev, goal_err=goal_error(self.task, m["p"], m["q"]), fmax=fmax, fail=fail, t=t, placement_cm=self.debug)
        if tm is not None:                       # timing variant: its name and the largest clamped palm drive force / torque
            out.update(timing=self.timing, drive_fmax=float(getattr(sim, "ff_force_max", 0.0)), drive_tmax=float(getattr(sim, "ff_torque_max", 0.0)))
        if record:
            out["rec"] = {k: (np.asarray(v) if k not in ("contacts", "sig") else v) for k, v in rec.items()}
        return out

    def _log(self, rec, t, k, record):
        m = self.sim.measure()
        cts = frame_contacts(m, self.obj.mass)
        fh = max([float(np.linalg.norm(c["f"])) for c in cts if c["group"] == "manip"] + [0.0])
        if record:
            for key in ("p", "q", "v", "w", "palm_p", "palm_q", "qf"):
                rec[key].append(np.asarray(m[key], float))
            rec["t"].append(t); rec["phase"].append(k)
            # online roles from the raw simulator velocities; make_teacher re-classifies them with relabel() before saving
            rec["contacts"].append([dict(group=c["group"], label=c["label"], body=c["body"], x=c["x"].tolist(), f=c["f"].tolist(), n=c["n"].tolist(),
                                         state=c["state"], role=c["role"]) for c in cts])
            rec["sig"].append(signature(cts))
        return fh


# ------------------------------------------------------------------------------------------------ roles of a recorded demo

def _seg_dist(x, a, b):
    d = b - a; s = np.clip((x - a) @ d / max(d @ d, 1e-12), 0.0, 1.0)
    return float(np.linalg.norm(x - (a + s * d)))


def hand_velocities(z, cts, kin=None):
    """Contacts of a recorded demonstration (contacts.json frames) with each hand contact's body velocity from the shared
    estimator (modes.track_velocity) of its link's pose track: forward kinematics of the recorded palm pose and finger joints
    (z: demo.npz t, palm_p, palm_q, qf). The link is the stored body, else (v1 files: merged per finger) the finger's link
    whose segment (origin to the next link's origin / the fingertip) is nearest to the contact point. Adds body, vb, wb and
    link_dist (point to link segment, m: a check of the reconstruction)."""
    kin = kin or HandKin(); t = np.asarray(z["t"], float)
    links = kin.solid_links(); tr = kin.world_tracks(z["palm_p"], z["palm_q"], z["qf"], links)
    vel = {l: track_velocity(t, *tr[l]) for l in links}
    chain = {f: [l for l in links if l.startswith(f)] for f in FINGERS}

    def seg(l, i):                              # segment of link l at frame i
        f = next((f for f in FINGERS if l.startswith(f)), None)
        a = tr[l][0][i]
        if f is None:
            return a, a
        k = chain[f].index(l)
        if k + 1 < len(chain[f]):
            return a, tr[chain[f][k + 1]][0][i]
        return a, a + wxyz_to_R(tr[l][1][i]).apply(kin.tip_off[l]) if l in kin.tip_off else a
    out = []
    for i, fr in enumerate(cts):
        row = []
        for c in fr:
            c = dict(c)
            if c["group"] == "manip":
                x = np.asarray(c["x"], float)
                cand = [c["body"]] if c.get("body") in tr else (chain.get(c["label"]) or ["palm"])
                d = [_seg_dist(x, *seg(l, i)) for l in cand]; l = cand[int(np.argmin(d))]
                v_, w_ = vel[l][0][i], vel[l][1][i]
                c.update(body=l, vb=(v_ + np.cross(w_, x - tr[l][0][i])).tolist(), wb=w_.tolist(), link_dist=float(min(d)))
            row.append(c)
        out.append(row)
    return out


def relabel(z, cts, obj, kin=None):
    """Teacher contacts classified exactly as the student's (modes.track_contacts: object velocity from the demonstration's
    poses z["t"], z["p"], z["q"], hand body velocities from hand_velocities with the same estimator; stored vb are used when
    every hand contact has one). Returns the classified contacts per frame (modes.frame_contacts dicts)."""
    if any(c["group"] == "manip" and "vb" not in c for fr in cts for c in fr):
        cts = hand_velocities(z, cts, kin)
    return track_contacts(np.asarray(z["t"], float), np.asarray(z["p"], float), np.asarray(z["q"], float), stored_frames(cts), obj)


def _frame(normal, up):
    """Hand orientation whose palm faces `normal` and whose fingers point as close to `up` as possible."""
    z = -np.asarray(normal, float) / np.linalg.norm(normal)
    x = np.asarray(up, float) - (np.asarray(up, float) @ z) * z; x /= np.linalg.norm(x)
    return R.from_matrix(np.stack([x, np.cross(z, x), z], 1))


def _hand_path(p0, R0, p1, R1, n, via_up=0.0):
    s = P.min_jerk(np.linspace(1.0 / n, 1.0, n))
    sl = Slerp([0, 1], R.concatenate([R0, R1]))
    pts = np.asarray(p0) + np.outer(s, np.asarray(p1) - np.asarray(p0))
    if via_up:
        pts[:, 2] += via_up * np.sin(np.pi * s)                  # arc over the object, like a human reach
    return pts, sl(s)


def climb_step(obj, p, Rm, d, fixtures, n, kind):
    """One stage of a climb: roll until the sphere touches the next fixture edge ahead (or 12 cm when none), or pivot over
    that edge until the centre is above it (+2 deg)."""
    r = obj.radius; d = np.asarray(d, float); d /= np.linalg.norm(d); cp = np.asarray(p, float)
    edges = sorted([e for e in P.fixture_edges(fixtures) if e["normal"] @ d < -0.9 and (e["p"] - cp) @ d > 0
                    and 0.001 < e["p"][2] - (cp[2] - r) < r], key=lambda e: e["p"] @ d)
    if not edges:
        return P.roll_path(cp, Rm, r, d, 0.12 if kind == "roll_to_edge" else 0.0, n)
    e = edges[0]; h = e["p"][2] - (cp[2] - r); dx = np.sqrt(r ** 2 - (r - h) ** 2)
    if kind == "roll_to_edge":
        return P.roll_path(cp, Rm, r, d, max(0.0, (e["p"] - cp) @ d - dx), n)
    E = cp + ((e["p"] - cp) @ d) * d; E[2] = e["p"][2]; v = cp - E
    ang = np.arctan2(np.linalg.norm(np.cross(v, P.Z)), v @ P.Z)
    return P.pivot_path(cp, Rm, E, np.cross(P.Z, d), ang + np.deg2rad(2), n)


def climb_path(obj, p, Rm, d, fixtures, n):
    """Sphere pushed along d over the fixture edges in front of it: roll to an edge, pivot about it until the centre is
    above it, roll on, ... until 12 cm past the last edge. Geometry: hull radius and fixture top edges."""
    r = obj.radius; d = np.asarray(d, float); d /= np.linalg.norm(d)
    edges = sorted([e for e in P.fixture_edges(fixtures) if e["normal"] @ d < -0.9], key=lambda e: e["p"] @ d)
    segs = []; cp = np.asarray(p, float); cR = Rm
    for e in edges:
        h = e["p"][2] - (cp[2] - r)
        if h <= 0.001 or h >= r or (e["p"] - cp) @ d < 0:
            continue
        dx = np.sqrt(r ** 2 - (r - h) ** 2)
        dist = (e["p"] - cp) @ d - dx
        if dist > 0.002:
            segs.append(P.roll_path(cp, cR, r, d, dist, 20)); cp = segs[-1][0][-1]; cR = wxyz_to_R(segs[-1][1][-1])
        E = cp.copy(); E += ((e["p"] - cp) @ d) * d; E[2] = e["p"][2]
        a = np.cross(P.Z, d); v = cp - E
        ang = np.arctan2(np.linalg.norm(np.cross(v, P.Z)), v @ P.Z)
        segs.append(P.pivot_path(cp, cR, E, a, ang + np.deg2rad(2), 20)); cp = segs[-1][0][-1]; cR = wxyz_to_R(segs[-1][1][-1])
    segs.append(P.roll_path(cp, cR, r, d, 0.12, 20))
    Pp, Pq = P.concat(*segs)
    # resample to n by arc length, interpolating between the distinct samples (positions linear, rotations slerp). Picking
    # the next sample instead repeated poses (the 20-sample min-jerk legs are sparse mid-leg: 76 of 150 repeats on the stairs),
    # and the finite-difference twist of that staircase made the rolling / edge contacts look sliding or separating to the
    # wrench LP (bdex.gct.planner.Screen): no robot contact was LP-feasible at the step pivots and on the final roll
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Pp, axis=0), axis=1))])
    u = np.linspace(0, L[-1], n); m = np.concatenate([[True], np.diff(L) > 1e-9])
    return P._path(np.stack([np.interp(u, L[m], Pp[m, k]) for k in range(3)], 1), Slerp(L[m], wxyz_to_R(Pq[m]))(u))
