"""Phase 2.3 gate 2: event-guarded contact-phase executor. Sits BELOW the primitive (the intention's waypoints are unchanged) and
re-shapes the commanded TCP action each tick from observed contact events. Control modes (not task skills):
  approach    no effector-object contact yet: pass the command through
  acquire     first contact onset: slow translation for a few ticks (soft acquisition)
  constrained contact held while the object tilts / rotates: slow the tangential part, add a small pressing component along the
              contact normal so the pivot is not lost
  reacquire   contact lost while the object is tilted and still moving: move the tool to where the last contact point is now
              (the object carried it), keeping the same tool-object offset, instead of following the stale waypoint
Sensing: 'privileged' uses the simulator's contact normal and fixture flag; 'deployable' uses only object pose / velocity, TCP pose
and the robot force magnitude (contact normal approximated by the tool->object direction). Nothing here names objects, tools or goals."""
from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX
from opportunistic_play.envs.robot_controller import POS_STEP, robot_force

DEFAULT = dict(reacquire=True, acquire_ticks=3, acquire_scale=0.5, tilt_on_deg=8.0, w_on=0.5, tangential_scale=0.6, press=0.2, reacquire_gain=0.8, lost_ticks=2,
               flat_deg=5.0, slip_v=0.06, slip_scale=0.5)


def _tilt_deg(q, obj) -> float:
    Rm = wxyz_to_R(q).as_matrix(); g = Rm.T @ np.array([0, 0, -1.0]); f = int(np.argmax(obj.face_normals @ g))
    return float(np.degrees(np.arccos(np.clip(obj.face_normals[f] @ g, -1, 1))))


class ContactPhaseExecutor:
    def __init__(self, obj, mode="privileged", cfg=None):
        self.obj = obj; self.mode = mode; self.c = dict(DEFAULT, **(cfg or {})); self.reset()

    def reset(self):
        self.phase = "approach"; self.acq = 0; self.lost = 0; self.last = None; self.prev_tilt = None; self.counts = {}

    def _normal(self, m, agg, in_c):
        if self.mode == "privileged" and in_c:
            return np.asarray(agg["n_w"][PAIR_IDX["robot"]], float)
        d = np.asarray(m["p"], float) - np.asarray(m["tcp_p"], float); d[2] *= 0.3; n = np.linalg.norm(d)
        return d / n if n > 1e-6 else np.array([0, 0, -1.0])

    def filter(self, a, m, agg):
        a = np.array(a, np.float32); F = robot_force(m); in_c = F > 0.3 if self.mode == "deployable" else bool(agg["active"][PAIR_IDX["robot"]])
        tilt = _tilt_deg(m["q"], self.obj); w = np.asarray(m["w"], float); wxy = float(np.linalg.norm(w[:2])); Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float)
        rising = self.prev_tilt is not None and tilt > self.prev_tilt + 0.3
        if in_c:
            n = self._normal(m, agg, True)
            x_w = np.asarray(agg["x_w"][PAIR_IDX["robot"]], float) if (self.mode == "privileged" and np.all(np.isfinite(agg["x_w"][PAIR_IDX["robot"]]))) else p - n * self.obj.size * 0.5
            self.last = dict(x_b=Rc.inv().apply(x_w - p), off=np.asarray(m["tcp_p"], float) - x_w, n=n); self.lost = 0
            if self.phase in ("approach", "reacquire"):
                self.phase = "acquire"; self.acq = 0
            if self.phase == "acquire":
                a[:3] *= self.c["acquire_scale"]; self.acq += 1
                if self.acq >= self.c["acquire_ticks"]:
                    self.phase = "constrained"
            elif self.phase == "constrained":
                if tilt > self.c["tilt_on_deg"] and (rising or wxy > self.c["w_on"]):
                    t = a[:3] - (a[:3] @ n) * n; a[:3] = t * self.c["tangential_scale"] + (a[:3] @ n) * n + self.c["press"] * n
                if agg["v_rel_t"][PAIR_IDX["robot"]] > self.c["slip_v"] and tilt > self.c["tilt_on_deg"]:
                    a[:3] *= self.c["slip_scale"]
                a[:3] = np.clip(a[:3], -1, 1)
        else:
            self.lost += 1
            if self.c["reacquire"] and self.last is not None and tilt > self.c["tilt_on_deg"] and self.lost >= self.c["lost_ticks"] and tilt > self.c["flat_deg"]:
                self.phase = "reacquire"
                x_now = Rc.apply(self.last["x_b"]) + p; desired = x_now + self.last["off"]
                a[:3] = np.clip((desired - np.asarray(m["tcp_p"], float)) / POS_STEP * self.c["reacquire_gain"], -1, 1)
            elif tilt <= self.c["flat_deg"] and self.phase != "approach":
                self.phase = "approach"; self.last = None
        self.prev_tilt = tilt; self.counts[self.phase] = self.counts.get(self.phase, 0) + 1
        return a
