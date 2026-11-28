"""Yaw arc v1b (2026-11-17 16:00): phase311/yaw311.YawArc311 with tighter slide limits, after the edge-flip v5 diagnostic in which an arc
kept pushing a non-rotating object for up to 12 cm and once out of the workspace: release when the support slides > 60 mm while the yaw
stays < 10 deg (v1: 120 mm), and release when the object's centre has translated > 8 cm since contact. Used by every Phase 3.11 executor path
from exec311 on (collection, controller, coverage search v2); the v1 gate records used YawArc311 unchanged."""
from __future__ import annotations

import numpy as np

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.phase311.yaw311 import YawArc311, propose_yawarc  # noqa: F401


class YawArc311b(YawArc311):
    VERSION = "yawarc_v1b"

    def __init__(self, u, geom, obj, bx, cfg=None):
        super().__init__(u, geom, obj, bx, dict(dict(slide_max_mm=60.0), **(cfg or {}))); self.u["version"] = self.VERSION

    def _core_action(self, m, agg, Rc, p, in_c, F):
        if self.phase == "PIVOT" and np.linalg.norm(np.asarray(p, float)[:2] - self.p_ref[:2]) > 0.08:
            self._ev("translate_limit"); self._to_release(m, "translate_limit"); return self._cmd(m, self.rel_target, ms=1.0)
        return super()._core_action(m, agg, Rc, p, in_c, F)
