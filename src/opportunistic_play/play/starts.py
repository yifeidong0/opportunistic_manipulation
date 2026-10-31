"""Phase 2.3 gate 1: fixture-aware episode start states for goal-free play (generated at episode reset only, never mid-episode).
Three kinds, mixed by configurable fractions:
  table   the legacy start: random stable face down, random yaw, centre in a 10 cm square on the table
  near    the object placed beside a geometrically discovered fixture face: random face of the fixture box whose outside is inside the
          workspace, random position along that face, gap to the face from {touching 0-3 mm, within reach 1-3 cm, far 3-6 cm}, yaw
          either aligned with the face (+-5 deg) or uniform
  tilted  a physically admissible leaning pose: one bottom edge of the object on the table, the opposite bottom edge resting on the
          fixture's top edge (tilt = asin(fixture height / object size)); physics settles it at reset
Fixture pose jitter (dx, dy) is sampled per episode. Nothing here reads the task goal or object/tool names; only the fixture box
geometry (centre, half extents), the object's stable faces and its size."""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import R_to_wxyz, wxyz_to_R

WS_X = (-0.32, 0.02); WS_Y = (-0.30, 0.30)                   # object-centre region reachable by the arm in this scene (conservative)
GAP_MIX = ((0.4, 0.0, 0.003), (0.4, 0.01, 0.03), (0.2, 0.03, 0.06))


def _rest(rng, obj):
    from opportunistic_play.play.collector import rest_quats
    rq = rest_quats(obj); name = str(rng.choice(list(rq))); return name, wxyz_to_R(rq[name])


def _faces(step):
    c = np.asarray(step["center"], float); h = np.asarray(step["half"], float); out = []
    for ax in (0, 1):
        for sgn in (1.0, -1.0):
            n = np.zeros(3); n[ax] = sgn; t = np.zeros(3); t[1 - ax] = 1.0
            out.append(dict(n=n, t=t, half_n=h[ax], half_t=h[1 - ax], point=c + n * h[ax], height=2 * h[2], top=c[2] + h[2]))
    return out


def _in_ws(p):
    return WS_X[0] <= p[0] <= WS_X[1] and WS_Y[0] <= p[1] <= WS_Y[1]


def sample_start(rng, obj, step=None, mix=None, fixture_jitter=None, size=None):
    """Returns (p, q_wxyz, meta, (dx, dy)) for the fixture pose jitter. Falls back to a table start when a kind is infeasible."""
    mix = dict(table=1.0, near=0.0, tilted=0.0) if mix is None else mix
    jit = dict(dict(dx=0.0, dy=0.0), **(fixture_jitter or {})); dx = float(rng.uniform(-jit["dx"], jit["dx"])) if jit["dx"] else 0.0; dy = float(rng.uniform(-jit["dy"], jit["dy"])) if jit["dy"] else 0.0
    kinds = list(mix); pr = np.array([mix[k] for k in kinds], float); pr /= pr.sum(); kind = str(rng.choice(kinds, p=pr))
    size = float(size or obj.size)
    if step is not None and kind in ("near", "tilted"):
        step = dict(step, center=np.asarray(step["center"], float) + np.array([dx, dy, 0.0]))
        faces = [f for f in _faces(step) if _in_ws(f["point"] + f["n"] * (size * 0.5 + 0.06))]
        if faces:
            f = faces[int(rng.integers(len(faces)))]; u = float(rng.uniform(-f["half_t"], f["half_t"])) * 0.8
            name, R0 = _rest(rng, obj)
            yaw_face = float(np.arctan2(f["n"][1], f["n"][0]))
            if kind == "near":
                w, lo, hi = GAP_MIX[int(rng.choice(len(GAP_MIX), p=[g[0] for g in GAP_MIX]))]; gap = float(rng.uniform(lo, hi))
                yaw = yaw_face + float(rng.choice([0, np.pi / 2, np.pi, -np.pi / 2])) + float(rng.uniform(-0.09, 0.09)) if rng.random() < 0.5 else float(rng.uniform(-np.pi, np.pi))
                Rq = R.from_euler("z", yaw) * R0
                half_along_n = float(np.abs(Rq.apply(np.asarray(obj.hull.vertices)) @ f["n"]).max())        # object extent toward the face in this orientation
                p = f["point"] + f["n"] * (half_along_n + gap) + f["t"] * u; p = np.array([p[0], p[1], 0.03])
                if _in_ws(p):
                    return p, R_to_wxyz(Rq), dict(face_up=name, yaw=yaw, kind="near", gap=gap), (dx, dy)
            elif getattr(obj, "_rest", None):                                  # generic leaning start: a stable pose tilted about the fixture edge until it clears the fixture top
                yaw = float(rng.uniform(-np.pi, np.pi)); Rflat = R.from_euler("z", yaw) * R0; V = np.asarray(obj.hull.vertices, float)
                for deg in (6, 10, 14, 18, 24, 30):
                    Rt = R.from_rotvec(np.radians(deg) * np.cross(np.array([0, 0, 1.0]), -f["n"])) * Rflat; W = Rt.apply(V); W = W - np.array([0, 0, W[:, 2].min()])
                    along = W @ f["n"]; lo = along.min()                       # lowest-along-n point goes to the fixture face + small gap
                    over = W[along < lo + 0.012, 2].min()
                    if over >= f["height"] + 0.001:
                        p = f["point"] + f["n"] * (0.002 - lo + 0.008) + f["t"] * u; p = np.array([p[0], p[1], 0.03])
                        if _in_ws(p):
                            return p, R_to_wxyz(Rt), dict(face_up=name, yaw=yaw, kind="tilted", tilt_deg=float(deg)), (dx, dy)
            else:
                h = f["height"]; e = size
                if h < e * 0.95:
                    alpha = float(np.arcsin(h / e)); yaw = yaw_face + float(rng.choice([0, np.pi / 2, np.pi, -np.pi / 2]))
                    Rflat = R.from_euler("z", yaw) * R0
                    far_edge = f["point"] + f["n"] * (e * np.cos(alpha)) + f["t"] * u; far_edge[2] = 0.0
                    c_rel = -f["n"] * (e / 2) + np.array([0, 0, e / 2])                                     # flat centre relative to the far bottom edge
                    for sgn in (1.0, -1.0):
                        Rt = R.from_rotvec(sgn * alpha * f["t"]); near_edge = far_edge + Rt.apply(-f["n"] * e)
                        if near_edge[2] > 0.5 * h:                                                          # near edge lifted onto the fixture top edge
                            p = far_edge + Rt.apply(c_rel); Rq = Rt * Rflat
                            if _in_ws(p):
                                return p, R_to_wxyz(Rq), dict(face_up=name, yaw=yaw, kind="tilted", tilt_deg=float(np.degrees(alpha))), (dx, dy)
    from opportunistic_play.play.collector import random_flat_start
    p, q, meta = random_flat_start(rng, obj); meta["kind"] = "table"
    return p, q, meta, (dx, dy)
