"""Phase 2.10 fixture configurations as frozen recipes.

A recipe is a fixture layout in object-normalised units, independent of any particular object: per fixture its type, length / thickness / height as
multiples of the object's horizontal extent D and height H (clipped to absolute limits), the gap to the hull, the direction around the object, the
shift along the face as a fraction of the length, the turn away from facing the object, and friction. `realize` places a recipe around an object in
its start pose. So "600 training configurations" are 600 layouts, each usable with any object, and splits are disjoint in this parameter space.

Bins (same reserved bins as Phase 2.9, declared before any of its data; no play round ever produced them):
  in-domain : every fixture turned at most 35 deg; wall height at most 1.3 H; step height at most 0.6 H.
  OOD       : every fixture turned 35-45 deg; walls 1.3-1.5 H, steps 0.6-0.7 H; blocks and rails keep their ranges (turn alone makes them OOD).
Counts: 1 or 2 fixtures only. Frames: world z up, table z = 0, yaw about +z (rad), half extents (length, thickness, height).
Nothing here reads an object or tool name, a planner or a result."""
from __future__ import annotations

import hashlib
import json

import numpy as np

from opportunistic_play.envs.scenes29 import _bad, _overlap, load_cfg

KINDS = ("wall", "step", "block", "rail")
ARR2 = ("aligned", "opposing", "perpendicular", "oblique")


def _u(rng, lo, hi):
    return float(rng.uniform(lo, hi))


def draw_recipe(rng, n, ood, cfg=None):
    """One recipe with n in {1, 2} fixtures. ood=True draws every fixture from the reserved bins."""
    cfg = cfg or load_cfg(); T = cfg["types"]; h = cfg["holdout"]; names = list(KINDS); pr = np.array([T[k]["weight"] for k in names]); pr = pr / pr.sum()
    cut = h["oblique_deg_above"]; mx = cfg["oblique_deg"]
    arr = "single" if n == 1 else str(rng.choice(ARR2)); phi0 = _u(rng, -np.pi, np.pi)
    phis = {"single": [phi0], "aligned": [phi0, phi0], "opposing": [phi0, phi0 + np.pi], "perpendicular": [phi0, phi0 + np.pi / 2], "oblique": [phi0, _u(rng, -np.pi, np.pi)]}[arr]
    F = []
    for i, phi in enumerate(phis):
        k = str(rng.choice(names, p=pr)); c = T[k]; lo_H, hi_H = c["height_H"]
        cut_H = h["wall_height_H_above"] if k == "wall" else (h["step_height_H_above"] if k == "step" else None)
        if cut_H is not None:
            lo_H, hi_H = (cut_H, hi_H) if ood else (lo_H, cut_H)
        turn = float(rng.choice([-1, 1]) * _u(rng, cut, mx)) if ood else (0.0 if rng.random() < cfg["p_aligned"] else _u(rng, -cut, cut))
        M = cfg["gap_mix"]; g = M[int(rng.choice(len(M), p=[m[0] for m in M]))]
        f = dict(kind=k, L_D=_u(rng, *c["length_D"]), T_D=(_u(rng, *c["thick_D"]) if c["thick_D"] else None), T_abs=_u(rng, *c["thick_abs"]), H_H=_u(rng, lo_H, hi_H),
                 gap=_u(rng, g[1], g[2]), phi=float(np.arctan2(np.sin(phi), np.cos(phi))), off=_u(rng, -0.3, 0.3), turn_deg=turn, mu=_u(rng, *cfg["mu"]))
        if arr == "aligned":                                                  # two boxes in one line with a gap between them
            f["off"] = None; f["sep"] = _u(rng, 0.0, 0.04) * (1 if i else -1); f["side"] = 1 if i else -1
            if not ood:
                f["turn_deg"] = 0.0 if i == 0 else F[0]["turn_deg"]
        F.append(f)
    return dict(n=int(n), arrangement=arr, ood=bool(ood), fixtures=F)


def in_bins(rec, cfg=None):
    """True when every fixture lies in the recipe's declared bins (the split test)."""
    cfg = cfg or load_cfg(); h = cfg["holdout"]; cut = h["oblique_deg_above"]
    for f in rec["fixtures"]:
        t = abs(f["turn_deg"]); cutH = h["wall_height_H_above"] if f["kind"] == "wall" else (h["step_height_H_above"] if f["kind"] == "step" else None)
        if rec["ood"]:
            if t < cut or (cutH is not None and f["H_H"] < cutH):
                return False
        else:
            if t > cut or (cutH is not None and f["H_H"] > cutH):
                return False
    return True


def signature(rec):
    """Permutation-invariant normalised vector for near-duplicate tests: fixtures sorted by (kind, phi relative to the first), each scaled to [0, 1] by its range."""
    cfg = load_cfg(); T = cfg["types"]; rows = []
    ph0 = rec["fixtures"][0]["phi"]
    for f in rec["fixtures"]:
        c = T[f["kind"]]; dphi = (f["phi"] - ph0 + np.pi) % (2 * np.pi) - np.pi
        rows.append([KINDS.index(f["kind"]) / 3.0, (f["L_D"] - c["length_D"][0]) / np.ptp(c["length_D"]), (f["H_H"] - c["height_H"][0]) / np.ptp(c["height_H"]),
                     f["gap"] / 0.12, (abs(f["turn_deg"]) / 45.0), abs(dphi) / np.pi, (f["mu"] - 0.45) / 0.3])
    rows.sort()
    return np.array([rec["n"] - 1.0] + [x for r in rows for x in r], float)


def recipe_hash(rec):
    return hashlib.sha256(json.dumps(rec, sort_keys=True).encode()).hexdigest()[:16]


def _box(f, V_w, phi, cfg, sep_shift=None):
    T = cfg["types"][f["kind"]]; D = float(np.ptp(V_w[:, :2], axis=0).max()); H = float(np.ptp(V_w[:, 2]))
    L = float(np.clip(f["L_D"] * D, *T["length_abs"])); Hf = float(np.clip(f["H_H"] * H, *T["height_abs"]))
    Th = float(np.clip(f["T_D"] * D, *T["thick_abs"])) if f.get("T_D") is not None else float(f["T_abs"])
    dyaw = np.radians(f["turn_deg"]); off = (f["off"] * L) if f.get("off") is not None else (f["side"] * (0.5 * L + 0.05 + f["sep"]))
    d = np.array([np.cos(phi), np.sin(phi), 0.0]); t = np.array([-d[1], d[0], 0.0]); c0 = V_w[:, :2].mean(0); Vc = V_w - np.array([c0[0], c0[1], 0.0]); reach = float((Vc @ d).max()); yaw = phi + np.pi / 2 + dyaw
    c = d * (reach + f["gap"] + 0.5 * Th * np.cos(dyaw) + 0.5 * L * abs(np.sin(dyaw))) + t * off; c[2] = 0.5 * Hf; c[0] += c0[0]; c[1] += c0[1]
    return dict(type=f["kind"], center=[float(x) for x in c], half=[0.5 * L, 0.5 * Th, 0.5 * Hf], yaw=float(np.arctan2(np.sin(yaw), np.cos(yaw))), mu=float(f["mu"]))


def footprint(V_w):
    """Convex outline (xy, counter-clockwise) of an object's footprint on the table from its world hull vertices."""
    from scipy.spatial import ConvexHull
    P = np.asarray(V_w, float)[:, :2]; return P[ConvexHull(P).vertices]


def box_outline(b):
    """Corners (xy) of a fixture box seen from above; yaw turns the box's x axis toward +y."""
    hx, hy = float(b["half"][0]), float(b["half"][1]); c, s = np.cos(b["yaw"]), np.sin(b["yaw"]); P = np.array([[-hx, -hy], [hx, -hy], [hx, hy], [-hx, hy]])
    return P @ np.array([[c, s], [-s, c]]) + np.asarray(b["center"][:2], float)


def _seg_dist(P, a, b):
    ab = b - a; t = np.clip((P - a) @ ab / (ab @ ab + 1e-12), 0.0, 1.0); return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)


def poly_gap(A, B):
    """Signed gap between two convex polygons (xy rows): the distance when apart, minus the smallest separating-axis overlap when they intersect.
    Phase 2.10 audit: the vertex-in-box test of `realize` let a thin box cross an object's footprint between two hull vertices (10 of 640 official
    position goals with fixtures lay partly inside a box); this test sees every edge."""
    A = np.asarray(A, float); B = np.asarray(B, float); ov = np.inf
    for P in (A, B):
        E = np.roll(P, -1, axis=0) - P; N = np.stack([-E[:, 1], E[:, 0]], 1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
        a, b = A @ N.T, B @ N.T; ov = min(ov, float((np.minimum(a.max(0), b.max(0)) - np.maximum(a.min(0), b.min(0))).min()))
    if ov > 0:
        return -ov
    return float(min(min(_seg_dist(P, Q[i], Q[(i + 1) % len(Q)]).min() for i in range(len(Q))) for P, Q in ((A, B), (B, A))))


def realize(rec, V_w, cfg=None, keep_clear=(), check=None):
    """Boxes of a recipe around hull vertices V_w (world, start pose). The whole layout may be turned about the object by k * 45 deg, k = 0..7 in that
    order, when the unturned layout leaves the fixture region or touches the object (a rigid turn keeps every relative quantity of the recipe).
    keep_clear: more vertex sets (e.g. the object at its goal) every box must clear by 5 mm. check: optional callable(boxes) -> reason or None,
    applied to each complete layout (benchmark v2 goal clearance). Returns (boxes, k) or (None, reasons)."""
    cfg = cfg or load_cfg(); why = []
    from opportunistic_play.envs.fixtures import depth
    for k in range(8):
        rot = k * np.pi / 4; out = []; bad = None
        for f in rec["fixtures"]:
            b = _box(f, V_w, f["phi"] + rot, cfg); bad = _bad(b, V_w, cfg)
            if bad is None and any(_overlap(b, o) for o in out):
                bad = "fixture_overlap"
            if bad is None and any(depth(np.asarray(Vk, float), dict(center=b["center"], half=np.asarray(b["half"]) + 0.005, yaw=b["yaw"])).max() > 0 for Vk in keep_clear):
                bad = "goal_overlap"
            if bad:
                break
            out.append(b)
        if bad is None and check is not None:
            bad = check(out)
        if bad is None:
            return out, k
        why.append(bad)
    return None, why


def env_boxes(boxes):
    """make_env form; None for no fixture."""
    return [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes or [])] or None


def make_set(seed0, n_single, n_double, ood, avoid=(), min_dist=0.08, cfg=None):
    """Recipes from consecutive seeds; a recipe closer than min_dist (normalised L2) to any recipe in `avoid` or already kept is skipped and counted."""
    cfg = cfg or load_cfg(); out = []; skipped = 0; S = [signature(r) for r in avoid]; s = seed0
    for n, cnt in ((1, n_single), (2, n_double)):
        got = 0
        while got < cnt:
            r = draw_recipe(np.random.default_rng(s), n, ood, cfg); r["seed"] = int(s); s += 1; sig = signature(r)
            if any(len(x) == len(sig) and np.linalg.norm(x - sig) < min_dist for x in S):
                skipped += 1; continue
            assert in_bins(r, cfg)
            r["hash"] = recipe_hash(r); out.append(r); S.append(sig); got += 1
    return out, skipped
