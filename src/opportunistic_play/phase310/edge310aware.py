"""Edge-aware planning costs for the finite-table scene (RESULTS §17; 2026-11-17 02:00). In the edge scene the controllers' existing
scene-edge terms describe the old geometry (MPC36: the 0.42 m object-loss radius, the TCP box and a 2 m table; Planner38 route step: the
0.42 m radius), so the anchor did not know where the real table ends and pushed objects off it (edge_anchor310 lost 14 of 30 objects near
the edge). install() adds, in this process only, the declared real edge to both terms:
  * MPC36.edge_risk: + 10 x (distance by which the predicted COM comes closer than edge_margin to the edge) / 0.05 m (same form and weight
    as its existing physical-table term);
  * Planner38._edge: + w_edge x the same ramp as its existing loss-radius term, measured to the real edge.
Geometry only (the declared table edge y = edge310.EDGE_Y); the edge-flip primitive's own pushes are not affected (they bypass these costs)."""
from __future__ import annotations

import numpy as np

_DONE = {}


def install():
    if _DONE.get("ok"):
        return
    from opportunistic_play.phase310 import edge310
    from opportunistic_play.planning import mpc36, mpc38
    ey = edge310.EDGE_Y
    orig36 = mpc36.MPC36.edge_risk

    def edge_risk(self, end_xy):
        risk = orig36(self, end_xy); mg = float(self.c.get("edge_margin", 0.08)); e = np.asarray(end_xy, float)
        return risk + 10.0 * np.clip((ey + mg) - e[:, 1], 0, None) / 0.05

    orig38 = mpc38.Planner38._edge

    def _edge(self, com):
        base = orig38(self, com)
        if self.c["w_edge"] <= 0.0:
            return base
        d = float(np.asarray(com, float)[1]) - ey; return base + self.c["w_edge"] * max(0.0, (self.c["edge_margin"] - d) / self.c["edge_margin"])

    mpc36.MPC36.edge_risk = edge_risk; mpc38.Planner38._edge = _edge; _DONE["ok"] = True
