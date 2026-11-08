"""Phase 3.2 affordance-explicit grasp proposals. The tool axis is the principal axis; its sign is set by the category prior (configs/phase32_tools.yaml):
+axis points to the handle (the end opposite the conventional working part). Regions are fractions of the tool length from the working end (0) to the
handle tip (1). Families (each fixes which part is held and which end is exposed, i.e. which affordance the tool offers the object):
  T-handle  transverse grasp in the handle region, conventional working end exposed                (conventional end)
  A-handle  axial grasp at the handle tip, the tool points out of the fingers toward the working end (conventional tip)
  T-head    transverse grasp in the working region, the handle end exposed                         (unconventional end, e.g. a spoon used by its handle)
  A-head    axial grasp at the working tip, the tool points out toward the handle end               (unconventional tip)
  T-mid     transverse grasp in the middle region, both ends exposed                                (both ends / side)
Geometric screens as in Phase 3.1 (jaw width, pad span, no material in the palm, approach not from below, the exposed region >= 50 % outside the
gripper; T-mid needs both ends >= 30 %)."""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.grasps31.geometry import handle_axis, slab
from opportunistic_play.grasps31.proposals import PALM_BOX, PAD_BOX, JAW_MAX, CLEAR, PAD_SPAN

FAMILIES = {
    "T-handle": dict(mode="transverse", hold="handle", expose=("working",), affordance="conventional end"),
    "A-handle": dict(mode="axial", hold="handle_tip", sign=-1, expose=("working",), affordance="conventional tip"),
    "T-head": dict(mode="transverse", hold="working", expose=("handle",), affordance="unconventional end"),
    "A-head": dict(mode="axial", hold="working_tip", sign=+1, expose=("handle",), affordance="unconventional tip"),
    "T-mid": dict(mode="transverse", hold="middle", expose=("working", "handle"), affordance="both ends"),
}
SHARE = {"T-handle": 0.25, "A-handle": 0.15, "T-head": 0.25, "A-head": 0.15, "T-mid": 0.20}


def regions(V, prior):
    """Axis oriented by the prior (+ toward the handle), stations of the handle / working / middle regions (m along the axis from the centroid)."""
    ax, c, _ = handle_axis(V)                                                    # + toward the thinner half
    if prior.get("working_end", "thick") == "thin":                               # the conventional working part is the thin end: + must point to the handle
        ax = -ax
    t = (V - c) @ ax; lo, hi = float(t.min()), float(t.max()); L = hi - lo; f = lambda a, b: (lo + a * L, lo + b * L)
    h = prior["handle"]; w = prior["working"]
    if prior.get("middle"):
        mid = prior["middle"]
    elif w[1] < h[0]:
        mid = [w[1], h[0]]
    else:
        mid = [0.4, 0.6]
    return dict(axis=ax, centroid=c, length=L, lo=lo, hi=hi, handle=f(*h), working=f(*w), middle=f(*mid), t=t)


def exposed(V, T_GT, reg, region):
    lo, hi = reg[region]; Vw = V[(reg["t"] >= lo) & (reg["t"] <= hi)]
    if len(Vw) == 0:
        return 0.0, 0.0
    P = (T_GT[:3, :3] @ Vw.T).T + T_GT[:3, 3]; inside = lambda B: np.all((P > B[0]) & (P < B[1]), 1); free = ~(inside(PAD_BOX) | inside(PALM_BOX))
    return float(free.mean()), (float(np.linalg.norm(P[free], axis=1).mean()) if free.any() else 0.0)


def pose(V, reg, mode, s, roll=0.0, depth=0.03, pad_depth=0.012, sign=-1, up_body=np.array([0, 0, 1.0])):
    """T_GT (tool pose in the TCP frame) for a transverse or axial grasp at station s of the prior-oriented axis (Phase 3.1 geometry with the axis given)."""
    ax, c = reg["axis"], reg["centroid"]; sb = slab(V, ax, c, s)
    if sb is None:
        return None, "no material at station"
    P = sb["points"]; ctr = sb["center"]
    if mode == "transverse":
        up = up_body - ax * (up_body @ ax); up /= max(np.linalg.norm(up), 1e-9); side = np.cross(ax, up); Rr = R.from_rotvec(ax * roll)
        g_z = Rr.apply(-up); g_y = Rr.apply(side); g_x = np.cross(g_y, g_z); width = float(np.ptp((P - ctr) @ g_y)); height = float(np.ptp((P - ctr) @ g_z)); t_TG = ctr + g_z * pad_depth
    else:
        g_z = sign * ax; up = up_body - g_z * (up_body @ g_z); up /= max(np.linalg.norm(up), 1e-9); Rr = R.from_rotvec(g_z * roll)
        g_y = Rr.apply(np.cross(g_z, up)); g_x = np.cross(g_y, g_z); width = float(np.ptp((P - ctr) @ g_y)); height = 0.0; t_TG = ctr + g_z * depth
    T_TG = np.eye(4); T_TG[:3, :3] = np.stack([g_x, g_y, g_z], 1); T_TG[:3, 3] = t_TG
    return np.linalg.inv(T_TG), dict(width=width, height=height, station=float(s), roll=float(roll), depth=float(depth if mode == "axial" else 0.0), center=ctr.tolist())


def screen(V, T_GT, info, reg, fam):
    F = FAMILIES[fam]; reasons = []
    if info.get("width", 0) > JAW_MAX - CLEAR:
        reasons.append("too_wide")
    if info.get("height", 0) > PAD_SPAN:
        reasons.append("too_tall_for_pads")
    P = (T_GT[:3, :3] @ V.T).T + T_GT[:3, 3]
    if np.all((P > PALM_BOX[0]) & (P < PALM_BOX[1]), 1).any():
        reasons.append("material_in_palm")
    need = 0.3 if len(F["expose"]) > 1 else 0.5; ex = {r: exposed(V, T_GT, reg, r)[0] for r in F["expose"]}
    for r, x in ex.items():
        if x < need:
            reasons.append(f"{r}_covered")
    if float(np.linalg.inv(T_GT)[:3, 2] @ np.array([0, 0, 1.0])) > 0.2:
        reasons.append("approach_from_below")
    return len(reasons) == 0, reasons, ex


def propose(V, prior, n=1600, seed=0):
    rng = np.random.default_rng(seed); reg = regions(V, prior); out = []; L = reg["length"]
    for fam, share in SHARE.items():
        F = FAMILIES[fam]
        for i in range(int(round(share * n))):
            roll = rng.uniform(-np.pi, np.pi)
            if F["mode"] == "transverse":
                s = rng.uniform(*reg[F["hold"]]); T, info = pose(V, reg, "transverse", s, roll=roll)
            else:
                depth = rng.uniform(0.015, 0.055)
                s = (reg["hi"] - rng.uniform(0.01, 0.06)) if F["hold"] == "handle_tip" else (reg["lo"] + rng.uniform(0.01, 0.06))
                T, info = pose(V, reg, "axial", s, roll=roll, depth=depth, sign=F["sign"])
            if T is None:
                out.append(dict(family=fam, station=float(s), ok=False, reasons=[str(info)])); continue
            ok, reasons, ex = screen(V, T, info, reg, fam)
            out.append(dict(family=fam, affordance=F["affordance"], station=float(s), station_frac=float((s - reg["lo"]) / max(L, 1e-9)), roll=float(info["roll"]), depth=info["depth"], width=info["width"], height=info["height"], T_GT=T.tolist(), ok=ok, reasons=reasons, exposed=ex))
    return out, reg


def stratified_pick(props, k=96, seed=0):
    """k feasible proposals spread over family x station tercile x roll sextant (round robin over strata, families balanced first)."""
    rng = np.random.default_rng(seed); ok = [p for p in props if p["ok"]]; strata = {}
    for p in ok:
        key = (p["family"], min(2, int(3 * p["station_frac"])), int((p["roll"] + np.pi) / (np.pi / 3)) % 6); strata.setdefault(key, []).append(p)
    for v in strata.values():
        rng.shuffle(v)
    keys = sorted(strata, key=lambda kk: (rng.random(), kk)); fams = sorted({kk[0] for kk in keys}); out = []
    while len(out) < k and any(strata[kk] for kk in keys):
        for fam in fams:
            for kk in [kk for kk in keys if kk[0] == fam and strata[kk]][:1]:
                if len(out) < k:
                    out.append(strata[kk].pop()); keys.remove(kk); keys.append(kk)
    return out
