"""Goals as data, not planner classes. A goal is any combination of a target orientation, a target position of the centre of mass and a support condition; yaw 90, yaw 180 and stable-pose reorientation are instances with a rotation only.
error() returns one number in degrees-equivalent, so planners and world-model costs rank states with the same formula for every goal."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.spatial.transform import Rotation as R


@dataclass
class GoalSpec:
    R_goal: R | None = None                                                  # target orientation
    p_goal: np.ndarray | None = None                                         # target centre of mass (x, y) or (x, y, z)
    rot_tol: float = 30.0                                                    # deg
    pos_tol: float = 0.03                                                    # m
    deg_per_m: float = 600.0                                                 # 5 cm of position error weighs like 30 deg
    hold_ticks: int = 3
    need_support: bool = True

    def rot_error(self, Rc: R) -> np.ndarray:
        if self.R_goal is None:
            return np.zeros(len(Rc)) if not Rc.single else np.array(0.0)
        return np.degrees((self.R_goal * Rc.inv()).magnitude())

    def pos_error(self, com) -> np.ndarray:
        com = np.asarray(com, float)
        if self.p_goal is None:
            return np.zeros(com.shape[:-1])
        g = np.asarray(self.p_goal, float); n = len(g)
        return np.linalg.norm(com[..., :n] - g, axis=-1)

    def error(self, Rc: R, com) -> np.ndarray:
        return self.rot_error(Rc) + self.deg_per_m * self.pos_error(com)

    def satisfied(self, Rc: R, com, supported: bool = True) -> bool:
        return bool(np.all(self.rot_error(Rc) <= self.rot_tol) and np.all(self.pos_error(com) <= self.pos_tol) and (supported or not self.need_support))
