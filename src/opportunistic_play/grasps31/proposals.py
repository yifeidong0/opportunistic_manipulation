"""Phase 3.1 category-conditioned grasp proposals (section 5 of the plan). Inputs: the tool's dense surface samples (body frame), a category prior
(configs/phase31_physical_grasps.yaml: handle / working regions as fractions of the handle-oriented axis, forbidden regions). Output: a list of
proposals with T_GT, family, station, roll, depth, cross-section, exposed-working-patch estimate and the geometric screen results.
Geometric screens (cheap, before any simulation): jaw width with clearance, cross-section height below the pad span, no tool material inside the
palm box above the pads, working patch not between the pads. Reachability is checked at the nest by IK in the physical screen.
Families: transverse (axis across the pads; roll about the tool axis), axial (axis along the approach; depth of the near end; roll), reversed
(transverse grasp on the working end, handle exposed) — a reversed grasp is kept if it passes the same screens.
"""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.grasps31.geometry import handle_axis, slab, grasp_pose

JAW_MAX = 0.085; CLEAR = 0.004; PAD_SPAN = 0.060                                  # m: opening with clearance; pad length along the approach
PALM_BOX = np.array([[-0.045, -0.055, -0.20], [0.045, 0.055, -0.066]])             # TCP-frame box of the gripper body above the pads (approximate)
PAD_BOX = np.array([[-0.018, -0.045, -0.064], [0.018, 0.045, 0.003]])              # TCP-frame box swept by the pads when closed on material


def regions(V, prior):
    """Handle / working stations along the handle-oriented axis from the prior's fractions of the tool length."""
    ax, c, prof = handle_axis(V); t = (V - c) @ ax; lo, hi = float(t.min()), float(t.max()); L = hi - lo
    f = lambda a, b: (lo + a * L, lo + b * L)
    return dict(axis=ax, centroid=c, length=L, lo=lo, hi=hi, handle=f(*prior["handle"]), working=f(*prior["working"]), t=t)


def exposed_working(V, T_GT, reg, region="working"):
    """Fraction of working-region (or handle-region, for reversed grasps) surface samples outside the pad and palm boxes (TCP frame) and their mean distance from the pad tips."""
    lo, hi = reg[region]; Vw = V[(reg["t"] >= lo) & (reg["t"] <= hi)]
    if len(Vw) == 0:
        return 0.0, 0.0
    P = (T_GT[:3, :3] @ Vw.T).T + T_GT[:3, 3]; inside = lambda B: np.all((P > B[0]) & (P < B[1]), 1)
    free = ~(inside(PAD_BOX) | inside(PALM_BOX)); return float(free.mean()), float(np.linalg.norm(P[free], axis=1).mean()) if free.any() else 0.0


def screen(V, T_GT, info, reg, region="working"):
    """Geometric screens on one proposal; returns (ok, reasons). region = the part that must stay exposed (handle for reversed grasps)."""
    reasons = []
    if info.get("width", 0) > JAW_MAX - CLEAR:
        reasons.append("too_wide")
    if info.get("height", 0) > PAD_SPAN:
        reasons.append("too_tall_for_pads")
    P = (T_GT[:3, :3] @ V.T).T + T_GT[:3, 3]
    if np.all((P > PALM_BOX[0]) & (P < PALM_BOX[1]), 1).any():
        reasons.append("material_in_palm")
    ok_w, _ = exposed_working(V, T_GT, reg, region)
    if ok_w < 0.5:
        reasons.append("working_part_covered" if region == "working" else "handle_covered")
    z_G_in_T = np.linalg.inv(T_GT)[:3, 2]                                         # approach axis (out of the fingers) in the tool frame; at the nest the tool's +z is world up
    if float(z_G_in_T @ np.array([0, 0, 1.0])) > 0.2:
        reasons.append("approach_from_below")
    return len(reasons) == 0, reasons


def propose(V, prior, n=1200, seed=0):
    """n proposals stratified over families, stations (handle region; working region for 'reversed'), rolls and depths."""
    rng = np.random.default_rng(seed); reg = regions(V, prior); out = []; ax = reg["axis"]
    fam_n = dict(transverse=int(0.5 * n), axial=int(0.3 * n), reversed=n - int(0.5 * n) - int(0.3 * n))
    for fam, k in fam_n.items():
        for i in range(k):
            if fam == "reversed":
                s = rng.uniform(*reg["working"]); roll = rng.uniform(-np.pi, np.pi); T, info = grasp_pose(V, "transverse", s, roll=roll)
            elif fam == "transverse":
                s = rng.uniform(*reg["handle"]); roll = rng.uniform(-np.pi, np.pi); T, info = grasp_pose(V, "transverse", s, roll=roll)
            else:
                s = rng.uniform(reg["handle"][0], reg["handle"][1]); depth = rng.uniform(0.015, 0.055); roll = rng.uniform(-np.pi, np.pi); T, info = grasp_pose(V, "axial", s, roll=roll, depth=depth)
            if T is None:
                out.append(dict(family=fam, station=float(s), ok=False, reasons=[str(info)])); continue
            region = "handle" if fam == "reversed" else "working"; ok, reasons = screen(V, T, info, reg, region); fw, fd = exposed_working(V, T, reg, region)
            out.append(dict(family=fam, station=float(s), roll=float(info.get("roll", 0.0)), depth=float(info.get("depth", 0.0)), width=info.get("width"), height=info.get("height"), T_GT=T.tolist(), ok=ok, reasons=reasons, exposed_working=fw, working_reach=fd,
                            approach_up=float(np.dot(-T[:3, :3].T[2] if False else (np.linalg.inv(T)[:3, 2]), np.array([0, 0, 1.0])))))
    return out, reg


def stratified_pick(props, k=48, seed=0):
    """k feasible proposals spread over family x station bin x roll bin (round robin over strata)."""
    rng = np.random.default_rng(seed); ok = [p for p in props if p["ok"]]; strata = {}
    for p in ok:
        key = (p["family"], int(3 * (p["station"] - min(q["station"] for q in ok)) / max(1e-6, max(q["station"] for q in ok) - min(q["station"] for q in ok)) + 1e-9), int((p["roll"] + np.pi) / (np.pi / 3)) % 6); strata.setdefault(key, []).append(p)
    for v in strata.values():
        rng.shuffle(v)
    keys = sorted(strata); out = []
    while len(out) < k and any(strata[kk] for kk in keys):
        for kk in keys:
            if strata[kk] and len(out) < k:
                out.append(strata[kk].pop())
    return out
