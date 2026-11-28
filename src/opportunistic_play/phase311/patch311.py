"""Phase 3.11 multiple tool contact patches (CLAUDE_INSTRUCTIONS_311 §5.3). PhysicalToolGeometry exposes three contact faces, all on the
prior working end (its tip along the principal axis and the two lateral extremes of that end's 30 % region). MultiPatchToolGeometry keeps
them and adds, from the measured mesh (no tool names):
  tip2         the opposite end along the principal axis (outward normal = +axis),
  side2+/-     lateral extremes of the opposite end's 30 % region,
  mid+/-       lateral extremes of the middle 40-60 % region,
  under+/-     extremes along the axis-orthogonal direction closest to the gripper's approach axis in the working region (the tool's
               lower / upper flanks as held; useful for lifting from below and for scoop-like contacts).
A patch is dropped when its point lies inside the gripper keep-out (palm or finger-pad boxes in the TCP frame, grasps31.proposals) or
within 2.5 cm of the TCP origin, so patches occluded by the hand are never proposed. Each face stores point, outward normal (TCP frame),
the local cross-section thickness at its station and its patch id; the executors use the same (p, n) face interface as before."""
from __future__ import annotations

import numpy as np

from opportunistic_play.envs.physical_tool import PhysicalToolGeometry

PATCH311_VERSION = "patch311_v1"


class MultiPatchToolGeometry(PhysicalToolGeometry):
    def __init__(self, tool_id, tool_info, T_GT, n_surface=96, seed=0, working=(0.0, 0.3), tip_rule=None):
        super().__init__(tool_id, tool_info, T_GT, n_surface, seed, working, tip_rule)
        V = self.P_body; c = V.mean(0); t = (V - c) @ self.h_ax; lo, hi = float(t.min()), float(t.max()); L = hi - lo
        side = np.cross(self.h_ax, [0, 0, 1.0]); side = side / max(np.linalg.norm(side), 1e-9); up = np.cross(side, self.h_ax); up = up / max(np.linalg.norm(up), 1e-9)
        def ext(mask, d):
            W = V[mask]
            if len(W) < 3:
                return None
            k_max, k_min = int(np.argmax(W @ d)), int(np.argmin(W @ d)); thick = float((W @ d).max() - (W @ d).min()); return W[k_max], W[k_min], thick
        far = t >= hi - 0.3 * L; mid = (t >= lo + 0.4 * L) & (t <= lo + 0.6 * L); extra = []
        extra.append(("tip2", V[int(np.argmax(t))], self.h_ax.copy(), float(np.ptp(V[far] @ side)) if far.any() else 0.0))
        for name, mask, d in (("side2", far, side), ("mid", mid, side), ("under", self.working_mask, up)):
            e = ext(mask, d)
            if e is not None:
                extra += [(name + "+", e[0], d.copy(), e[2]), (name + "-", e[1], -d.copy(), e[2])]
        self.extra_body = extra; self.update(self.T_GT)

    def update(self, T_GT):
        super().update(T_GT)
        if not hasattr(self, "extra_body"):
            return
        from opportunistic_play.grasps31.proposals import PALM_BOX, PAD_BOX
        T = np.asarray(T_GT, float); Rm, tt = T[:3, :3], T[:3, 3]; keep = []
        for f in self.faces:
            f.setdefault("patch", "prior_" + f["name"])
        for name, pb, nb, thick in self.extra_body:
            p = Rm @ pb + tt; n = Rm @ nb
            inside = lambda B: bool(np.all((p > np.asarray(B[0])) & (p < np.asarray(B[1]))))
            if inside(PALM_BOX) or inside(PAD_BOX) or np.linalg.norm(p) < 0.025:
                continue
            keep.append(dict(name=name, p=p, n=n / max(np.linalg.norm(n), 1e-9), thickness=thick, patch=name))
        self.faces = list(self.faces) + keep; self.patch_version = PATCH311_VERSION
