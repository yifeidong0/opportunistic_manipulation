"""Edge flip v4 (RESULTS §17; 2026-11-17 02:32): EdgeFlip310c (v3) after the closed-loop diagnosis at 02:30 (74 v3 executions on
EDGEDEV310: 13 'no_overhang', 14 aborted / unsafe pushes, 9 cut by the 400-tick chunk, 7 lift without contact; 3 rotated >= 60 deg):
  * feasibility gate in prepare(): refuse at once ('too_small_for_overhang') when the object's extent across the edge cannot give the
    minimum overhang with the COM margin kept (ext / 2 - com_margin - 5 mm < min_overhang), instead of pushing toward the edge in vain;
  * minimum overhang 1.8 cm (v3 2.5 cm);
  * larger pushes: 3 cm per push, at most 5 pushes (v3 2 cm, 4)."""
from __future__ import annotations

from opportunistic_play.phase310.edge310c import EdgeFlip310c


class EdgeFlip310d(EdgeFlip310c):
    VERSION = "eflip_v4"

    def __init__(self, u, geom, obj, bx, env_u, cfg=None):
        super().__init__(u, geom, obj, bx, env_u, dict(dict(min_overhang=0.018, push_step=0.03, max_pushes=5), **(cfg or {}))); self.u["version"] = self.VERSION

    def prepare(self, m):
        Rc, p, oh, cm, ext, V = self._state(m)
        if ext / 2.0 - self.c["com_margin"] - 0.005 < self.c["min_overhang"]:
            return False, "too_small_for_overhang"
        return super().prepare(m)
