"""Edge flip v3 (RESULTS §17; 2026-11-17 01:32): EdgeFlip310b (v2) with two safety changes from the closed-loop smoke test, where the push
stopped with the COM 1.5 cm inside the edge and the tool, starting the lift navigation next to the object, nudged it off the table:
  * the COM must stay >= 2.5 cm inside the edge (com_margin 0.025; v1/v2 0.015), which lowers the target overhang;
  * the lift navigation first backs the tool off horizontally (4 cm along +y, away from the object and the edge) before rising."""
from __future__ import annotations

import numpy as np

from opportunistic_play.phase310.edge310b import EdgeFlip310b


class EdgeFlip310c(EdgeFlip310b):
    VERSION = "eflip_v3"

    def __init__(self, u, geom, obj, bx, env_u, cfg=None):
        super().__init__(u, geom, obj, bx, env_u, dict(dict(com_margin=0.025), **(cfg or {}))); self.u["version"] = self.VERSION

    def _prep_lift(self, m):
        ok, why = super()._prep_lift(m)
        if ok:
            from opportunistic_play.common import wxyz_to_R
            from opportunistic_play.phase310.edge310 import in_workspace_edge
            tcp_p, tcp_R = np.asarray(m["tcp_p"], float), wxyz_to_R(m["tcp_q"]); back = tcp_p + np.array([0.0, 0.04, 0.005])
            if in_workspace_edge(back):
                self.wps = [(back, tcp_R)] + list(self.wps)
        return ok, why
