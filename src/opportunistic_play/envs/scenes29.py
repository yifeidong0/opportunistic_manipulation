"""Phase 2.9 fixture-scene generator: 0 to 3 passive boxes (wall, step, block, rail) placed around an object's start pose, with every dimension and pose drawn continuously.
One function serves play, labelling, evaluation and video, so these stages cannot disagree about what a scene is. A scene is plain JSON. A corner is two walls, an enclosure three: compositions, not types.
Nothing reads object or tool names, a planner or a result: sizes scale with the object's hull in its start pose, rejection uses geometry only and every rejection is counted.
Frames: world z up, table at z = 0; fixture yaw about +z in radians; a box's first half extent is along its length, the second along its thickness."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.envs.fixtures import depth

CONFIG = Path(__file__).resolve().parents[3] / "configs" / "phase29" / "scenes.json"
STEP_29 = dict(type="step", center=[-0.10, 0.11, 0.0075], half=[0.08, 0.03, 0.0075], yaw=0.0, mu=0.6)      # the Phase 2.8 canonical step


def load_cfg(path=None):
    return json.loads(Path(path or CONFIG).read_text())


def _size(c, D, H, rng, holdout, cfg):
    """Length, thickness and height of one fixture of type c. With holdout True the height comes from the reserved top of the range; otherwise that top is excluded."""
    h = cfg["holdout"]; lo_H, hi_H = c["height_H"]; cut = None
    if c is cfg["types"]["wall"]:
        cut = h["wall_height_H_above"]
    elif c is cfg["types"]["step"]:
        cut = h["step_height_H_above"]
    if cut is not None:
        lo_H, hi_H = (cut, hi_H) if holdout else (lo_H, cut)
    L = float(np.clip(rng.uniform(*c["length_D"]) * D, *c["length_abs"])); Hf = float(np.clip(rng.uniform(lo_H, hi_H) * H, *c["height_abs"]))
    T = float(np.clip(rng.uniform(*c["thick_D"]) * D, *c["thick_abs"])) if c["thick_D"] else float(rng.uniform(*c["thick_abs"]))
    return L, T, Hf


def _gap(rng, cfg):
    M = cfg["gap_mix"]; w, lo, hi = M[int(rng.choice(len(M), p=[m[0] for m in M]))]; return float(rng.uniform(lo, hi))


def _place(V_w, phi, gap, L, T, Hf, off, dyaw, name, mu):
    """Box beyond the object in direction phi: its near face is `gap` from the hull, shifted `off` along the face, turned dyaw from facing the object."""
    d = np.array([np.cos(phi), np.sin(phi), 0.0]); t = np.array([-d[1], d[0], 0.0]); reach = float((V_w @ d).max()); yaw = phi + np.pi / 2 + dyaw
    c = d * (reach + gap + 0.5 * T * np.cos(dyaw) + 0.5 * L * abs(np.sin(dyaw))) + t * off; c[2] = 0.5 * Hf
    return dict(type=name, center=[float(x) for x in c], half=[0.5 * L, 0.5 * T, 0.5 * Hf], yaw=float(np.arctan2(np.sin(yaw), np.cos(yaw))), mu=mu)


def _corners(b):
    y = float(b.get("yaw", 0.0)); c, s = np.cos(y), np.sin(y); h = b["half"]; return np.array([[b["center"][0] + sx * h[0] * c - sy * h[1] * s, b["center"][1] + sx * h[0] * s + sy * h[1] * c] for sx in (-1, 1) for sy in (-1, 1)])


def _overlap(a, b, margin=0.002):
    """Separating axis test on the two footprints."""
    A, B = _corners(a), _corners(b)
    for y in (a.get("yaw", 0.0), b.get("yaw", 0.0)):
        for ax in (np.array([np.cos(y), np.sin(y)]), np.array([-np.sin(y), np.cos(y)])):
            pa, pb = A @ ax, B @ ax
            if pa.max() + margin < pb.min() or pb.max() + margin < pa.min():
                return False
    return True


def _bad(b, V_w, cfg):
    """Why this fixture cannot be used: outside the region, or touching the object. None when it can."""
    C = _corners(b); r = cfg["fixture_region"]
    if C[:, 0].min() < r["x"][0] or C[:, 0].max() > r["x"][1] or C[:, 1].min() < r["y"][0] or C[:, 1].max() > r["y"][1]:
        return "region"
    if depth(V_w, dict(center=b["center"], half=np.asarray(b["half"]) + 0.002, yaw=b["yaw"])).max() > 0:
        return "object_overlap"
    return None


def sample_fixtures(rng, V_w, n, cfg, holdout=False, kinds=None):
    """V_w: hull vertices in the start pose, world frame. Returns (boxes, arrangement) or (None, why)."""
    D = float(np.ptp(V_w[:, :2], axis=0).max()); H = float(np.ptp(V_w[:, 2])); T = cfg["types"]; names = list(kinds or T); pr = np.array([T[k]["weight"] for k in names]); pr = pr / pr.sum()
    if n == 0:
        return [], "none"
    arr = "single" if n == 1 else str(rng.choice(cfg["arrangements"][str(n)])); phi0 = float(rng.uniform(-np.pi, np.pi)); cut = np.radians(cfg["holdout"]["oblique_deg_above"]); mx = np.radians(cfg["oblique_deg"])
    def oblique():
        if holdout:
            return float(rng.choice([-1, 1]) * rng.uniform(cut, mx))
        return 0.0 if rng.random() < cfg["p_aligned"] else float(rng.uniform(-cut, cut))
    phis = {"single": [phi0], "aligned": [phi0, phi0], "opposing": [phi0, phi0 + np.pi], "perpendicular": [phi0, phi0 + np.pi / 2], "oblique": list(rng.uniform(-np.pi, np.pi, n)), "enclosing": [phi0, phi0 + np.pi / 2, phi0 - np.pi / 2], "corner_block": [phi0, phi0 + np.pi / 2, phi0 + np.pi]}[arr]
    out = []
    for i, phi in enumerate(phis):
        k = str(rng.choice(names, p=pr)) if arr not in ("enclosing",) else "wall" if rng.random() < 0.7 else "step"
        if arr == "corner_block":
            k = "wall" if i < 2 else "block"
        L, Th, Hf = _size(T[k], D, H, rng, holdout, cfg); dy = oblique() if arr != "enclosing" else float(rng.uniform(-0.15, 0.15)); off = float(rng.uniform(-0.3, 0.3) * L)
        if arr == "aligned":                                                  # two boxes in one line, a gap between them
            sep = 0.5 * L + 0.05 + float(rng.uniform(0, 0.04)); off = (sep if i else -sep); dy = 0.0 if not holdout else dy
        c0 = V_w[:, :2].mean(0); b = _place(V_w - np.array([c0[0], c0[1], 0.0]), phi, _gap(rng, cfg), L, Th, Hf, off, dy, k, float(rng.uniform(*cfg["mu"]))); b["center"][0] += float(c0[0]); b["center"][1] += float(c0[1])
        why = _bad(b, V_w, cfg)
        if why:
            return None, why
        if any(_overlap(b, o) for o in out):
            return None, "fixture_overlap"
        out.append(b)
    return out, arr


def start_pose(rng, entry, cfg, holdout=False):
    """A stable pose of the object from the split table, by its probability, with a uniform yaw and a position in the start region. Holdout: only in the reserved bins of the start region."""
    P = entry["poses"]; ok = sorted(set(entry.get("valid_yaw") or []) | {x["i"] for x in entry.get("valid_pairs") or []}); pr = np.array([P[i]["prob"] for i in ok]); pr = pr / pr.sum(); i = int(rng.choice(ok, p=pr)); yaw = float(rng.uniform(-180, 180)); s = cfg["start"]; h = cfg["holdout"]
    for _ in range(200):
        xy = [float(rng.uniform(*s["x"])), float(rng.uniform(*s["y"]))]
        if (xy[0] < h["start_x_below"] or xy[1] > h["start_y_above"]) == bool(holdout):
            break
    return i, yaw, xy, (R.from_euler("z", yaw, degrees=True) * R.from_quat(P[i]["q_xyzw"]))


def world_hull(verts, Rs, xy):
    V = Rs.apply(np.asarray(verts, float)); V = V - np.array([0, 0, V[:, 2].min()]); return V + np.array([xy[0], xy[1], 0.0])


def sample_scene(seed, verts, entry, n=None, cfg=None, holdout=False, start=None, kinds=None, also=()):
    """A valid scene for an object, or raises after max_tries. `start` = (pose index, yaw deg, xy, Rotation) fixes the object's start; otherwise it is drawn too; `also`: more orientations at the same xy the layout must clear. Scene seed -> identical scene. Returns the scene and the count of rejected draws by reason."""
    cfg = cfg or load_cfg(); rng = np.random.default_rng(seed); rej = {}
    if n is None:
        w = cfg["count_weights"]; n = int(rng.choice([int(k) for k in w], p=list(w.values())))
    for _ in range(int(cfg["max_tries"])):
        i, yaw, xy, Rs = start if start is not None else start_pose(rng, entry, cfg, holdout)
        V = np.concatenate([world_hull(verts, r_, xy) for r_ in (Rs, *also)]); bx, why = sample_fixtures(rng, V, n, cfg, holdout, kinds)
        if bx is None:
            rej[why] = rej.get(why, 0) + 1; continue
        return dict(seed=int(seed), n=int(n), arrangement=why, holdout=bool(holdout), fixtures=bx, pose=int(i), yaw_deg=float(yaw), xy=[float(x) for x in xy], q_start_xyzw=Rs.as_quat().tolist(), rejected=rej)
    raise RuntimeError(f"no valid scene for seed {seed}: {rej}")


def env_fixtures(scene):
    """Boxes in the form make_env takes; None for the empty scene."""
    return [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(scene["fixtures"])] or None
