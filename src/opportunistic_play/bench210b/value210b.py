"""H2: goal-conditioned reachability V(s, g, effector, object, fixture) from goal-free play by hindsight relabelling (Phase 2.10b).

V_h(s, g) ~ P(play-like interaction reaches g, masked, within h primitives and settles), h in {1, 2, 4}. Inputs are geometry, never identities:
  masks (orientation scored, position scored); rotation still needed (deg / 180); change of the gravity direction in the body frame (support-face
  change, deg / 180) and the rest of the rotation; planar distance to the goal; current and goal pose shape (height, COM height and support margin,
  each / footprint radius); object extents (two ratios + longest extent); held-tool extents (same); fixture (present, height / object height, gap
  from the object and from the goal to the box / object size, box crossing the straight path, alignment of the box with the path); current and goal
  COM position on the table (arm reach). 31 numbers. Ensemble of 5 MLPs (256-256), one logit per horizon, trained on bootstrap resamples.
Training labels (scripts/v210b/build_vdata210b.py): a goal achieved in the same play chain within h primitives is a positive; distractor goals (random
stable poses and positions) are negatives unless the chain reached them within tolerance. Absence in play is not impossibility: V is a data-support
estimate, calibrated on held-out objects and compared with a geometric distance baseline before use."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation as R

NV = 31; HS = (1, 2, 4)


def _shape(V_body, com_b, Rm):
    V = Rm.apply(V_body); z0 = V[:, 2].min(); com = Rm.apply(com_b); foot = V[:, :2]
    hull = foot[ConvexHull(foot).vertices]; Rf = max(float(np.linalg.norm(hull - com[:2], axis=1).max()), 1e-3); sup = V[V[:, 2] < z0 + 0.003][:, :2]
    try:
        S = sup[ConvexHull(sup).vertices] if len(sup) >= 3 else hull
        e = np.roll(S, -1, 0) - S; n = np.stack([e[:, 1], -e[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        margin = float(np.min(np.abs(((com[:2] - S) * n).sum(1))))
    except Exception:
        margin = 0.0
    return np.array([(V[:, 2].max() - z0) / Rf, (com[2] - z0) / Rf, margin / Rf]), Rf, hull - com[:2]


def _ext(V):
    e = np.sort(np.ptp(np.asarray(V, float), axis=0)); return np.array([e[1] / e[2], e[0] / e[2], e[2] * 5.0])


def vfeat(V_body, com_b, size, tool_ext, Rs, com_s, Rg=None, p_g=None, fixtures=()):
    mR, mP = float(Rg is not None), float(p_g is not None); f = np.zeros(NV, np.float32); f[0], f[1] = mR, mP
    sh_s, Rf, hull_rel = _shape(V_body, com_b, Rs)
    if Rg is not None:
        ang = float((Rg * Rs.inv()).magnitude()); gs = Rs.inv().apply([0, 0, -1.0]); gg = Rg.inv().apply([0, 0, -1.0]); sup = float(np.arccos(np.clip(gs @ gg, -1, 1)))
        f[2], f[3], f[4] = ang / np.pi, sup / np.pi, max(ang - sup, 0.0) / np.pi; sh_g = _shape(V_body, com_b, Rg)[0]
    else:
        sh_g = sh_s
    d = (np.asarray(p_g, float)[:2] - np.asarray(com_s, float)[:2]) if p_g is not None else np.zeros(2); f[5] = np.linalg.norm(d) / 0.2
    f[6:9] = sh_s; f[9:12] = sh_g; f[12:15] = _ext(V_body); f[15:18] = tool_ext
    goal_xy = np.asarray(p_g, float)[:2] if p_g is not None else np.asarray(com_s, float)[:2]
    if fixtures:
        from opportunistic_play.bench210.fixtures210 import box_outline, poly_gap
        b = fixtures[0]; O = box_outline(b); H = max(sh_s[0] * Rf, 1e-3)
        f[18] = 1.0; f[19] = 2.0 * float(b["half"][2]) / H; f[20] = min(max(0.0, poly_gap(hull_rel + np.asarray(com_s)[:2], O)) / size, 3.0)
        a_ = np.linspace(0, 2 * np.pi, 12, endpoint=False); disc = goal_xy + 0.5 * size * np.stack([np.cos(a_), np.sin(a_)], 1); f[21] = min(max(0.0, poly_gap(disc, O)) / size, 3.0)
        if np.linalg.norm(d) > 1e-4:
            c0 = np.asarray(com_s, float)[:2]; nrm = np.array([-d[1], d[0]]) / np.linalg.norm(d) * 0.5 * size
            f[22] = float(poly_gap(np.stack([c0 + nrm, c0 + d + nrm, c0 + d - nrm, c0 - nrm]), O) < 0.0)      # the box cuts the straight corridor to the goal
            ax = np.array([np.cos(b["yaw"]), np.sin(b["yaw"])]) if b["half"][0] >= b["half"][1] else np.array([-np.sin(b["yaw"]), np.cos(b["yaw"])]); f[23] = abs(float(ax @ d) / np.linalg.norm(d))
    f[24:26] = np.asarray(com_s, float)[:2] / 0.3; f[26:28] = goal_xy / 0.3; f[28] = size * 5.0; f[29] = float(np.linalg.norm(d)) * mP / max(size, 1e-3) / 5.0; f[30] = f[2] * (1 - f[3])
    return f


class VNet:
    """Ensemble wrapper (torch); predict -> mean and std of probabilities per horizon."""

    def __init__(self, members, mu, sd):
        self.members, self.mu, self.sd = members, mu, sd

    @staticmethod
    def make(n_in=NV, width=256):
        import torch.nn as nn
        return nn.Sequential(nn.Linear(n_in, width), nn.SiLU(), nn.Linear(width, width), nn.SiLU(), nn.Linear(width, len(HS)))

    @classmethod
    def load(cls, path):
        import torch
        z = torch.load(Path(path) / "v.pt", map_location="cpu", weights_only=False); M = []
        for sd_ in z["members"]:
            net = cls.make(); net.load_state_dict(sd_); net.eval(); M.append(net)
        return cls(M, np.asarray(z["mu"], np.float32), np.asarray(z["sd"], np.float32))

    def predict(self, X):
        import torch
        X = torch.as_tensor((np.atleast_2d(X).astype(np.float32) - self.mu) / self.sd)
        with torch.no_grad():
            P = np.stack([torch.sigmoid(m(X)).numpy() for m in self.members])
        return P.mean(0), P.std(0)


def tool_extents(tool):
    L = json.loads((Path(__file__).resolve().parents[3] / "configs" / "oplay" / "effector_library.json").read_text()); e = np.sort(np.asarray(L[tool.split(":")[-1]]["extents"], float))
    return np.array([e[1] / e[2], e[0] / e[2], e[2] * 5.0], np.float32)
