"""Phase 2.10 masked goal specification and success gate, one for all three task families.

GoalSpec: p (planar COM target, world xy, m) or None, R (world orientation) or None; mask_p = p is not None, mask_R = R is not None.
  reorientation : R only (yaw 90, yaw 180, or a flip to another stable pose of the hull)
  reposition    : p only (orientation free)
  repose        : p and R, a joint condition
Success (frozen 2026-11-03 before any 2.10 result): after the first robot-object contact, for 3 consecutive control ticks, every masked error within
tolerance (30 deg geodesic, 5 cm planar COM) while the object touches the table or a fixture, stays inside |x|, |y| < 0.4 m and is at rest
(|v| < 0.02 m/s, |w| < 0.3 rad/s). Secondary: 15 deg / 3 cm. Normalised planner error: deg + 600 deg/m, so 5 cm counts as 30 deg."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import geodesic_deg

TOL_DEG, TOL_M = 30.0, 0.05
TOL2_DEG, TOL2_M = 15.0, 0.03
V_REST, W_REST, HOLD = 0.02, 0.3, 3
DEG_PER_M = TOL_DEG / TOL_M                    # 600: one tolerance of position weighs as one tolerance of rotation


@dataclass
class GoalSpec:
    p: np.ndarray | None = None
    R: R | None = None
    tol_deg: float = TOL_DEG                     # Phase 2.10b (2026-11-04): tolerances travel with the goal (2.10b: 30 deg / 3 cm); defaults = Phase 2.10
    tol_m: float = TOL_M
    tol2_deg: float = TOL2_DEG
    tol2_m: float = TOL2_M

    @property
    def deg_per_m(self):
        return self.tol_deg / self.tol_m

    @property
    def mask_p(self):
        return self.p is not None

    @property
    def mask_R(self):
        return self.R is not None

    def errors(self, com, Rc):
        """(rotation error deg or 0, planar position error m or 0)."""
        eR = float(geodesic_deg(Rc, self.R)) if self.mask_R else 0.0
        ep = float(np.linalg.norm(np.asarray(com, float)[:2] - np.asarray(self.p, float)[:2])) if self.mask_p else 0.0
        return eR, ep

    def scalar(self, com, Rc):
        eR, ep = self.errors(com, Rc); return eR + self.deg_per_m * ep

    def within(self, com, Rc, tol_deg=None, tol_m=None):
        eR, ep = self.errors(com, Rc); return (eR <= (self.tol_deg if tol_deg is None else tol_deg)) and (ep <= (self.tol_m if tol_m is None else tol_m))


def at_rest(m):
    return float(np.linalg.norm(m["v"])) < V_REST and float(np.linalg.norm(m["w"])) < W_REST


def supported(m):
    return any(c["pair"] in ("table", "step") for c in m["contacts"]) and abs(m["p"][0]) < 0.4 and abs(m["p"][1]) < 0.4


class Gate:
    """Counts the success hold tick by tick; same rule for every family."""

    def __init__(self, goal: GoalSpec):
        self.g = goal; self.h1 = self.h2 = 0; self.t1 = self.t2 = None; self.h1_free = 0; self.t1_free = None

    def update(self, n_act, com, Rc, m, contacted):
        ok_state = supported(m) and at_rest(m) and contacted
        self.h1 = self.h1 + 1 if (ok_state and self.g.within(com, Rc)) else 0
        self.h2 = self.h2 + 1 if (ok_state and self.g.within(com, Rc, self.g.tol2_deg, self.g.tol2_m)) else 0
        free = ok_state and not any(c["pair"] == "robot" for c in m["contacts"])            # secondary: holds with the tool off the object
        self.h1_free = self.h1_free + 1 if (free and self.g.within(com, Rc)) else 0
        if self.h1 >= HOLD and self.t1 is None:
            self.t1 = n_act
        if self.h2 >= HOLD and self.t2 is None:
            self.t2 = n_act
        if self.h1_free >= HOLD and self.t1_free is None:
            self.t1_free = n_act
