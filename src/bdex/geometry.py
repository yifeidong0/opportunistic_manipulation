"""Rigid compound-box geometry shared by fixtures, targets and tools (pure numpy, no simulator imports).

Conventions: quaternions are wxyz (SAPIEN); `T_XY` is the pose of frame Y in frame X; lengths in metres.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


def quat_mul(a, b):
    w1, x1, y1, z1 = a
    w2, x2, y2, z2 = b
    return np.array([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                     w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2])


def quat_to_mat(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def mat_to_quat(R):
    t = np.trace(R)
    if t > 0:
        s = np.sqrt(t + 1.0) * 2
        q = [0.25 * s, (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s]
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = np.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2
        q = [(R[2, 1] - R[1, 2]) / s, 0.25 * s, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s]
    elif R[1, 1] > R[2, 2]:
        s = np.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2
        q = [(R[0, 2] - R[2, 0]) / s, (R[0, 1] + R[1, 0]) / s, 0.25 * s, (R[1, 2] + R[2, 1]) / s]
    else:
        s = np.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2
        q = [(R[1, 0] - R[0, 1]) / s, (R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s, 0.25 * s]
    q = np.array(q)
    return q / np.linalg.norm(q) * (1 if q[0] >= 0 else -1)


def yaw_quat(yaw: float):
    return np.array([np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)])


def quat_yaw(q) -> float:
    R = quat_to_mat(q)
    return float(np.arctan2(R[1, 0], R[0, 0]))


def T(p=(0, 0, 0), q=(1, 0, 0, 0)) -> np.ndarray:
    M = np.eye(4)
    M[:3, :3] = quat_to_mat(np.asarray(q, float))
    M[:3, 3] = p
    return M


def T_pq(M: np.ndarray):
    return M[:3, 3].copy(), mat_to_quat(M[:3, :3])


def inv(M):
    R, p = M[:3, :3], M[:3, 3]
    out = np.eye(4)
    out[:3, :3] = R.T
    out[:3, 3] = -R.T @ p
    return out


@dataclass
class Box:
    half: tuple[float, float, float]
    pos: tuple[float, float, float] = (0.0, 0.0, 0.0)
    quat: tuple[float, float, float, float] = (1.0, 0.0, 0.0, 0.0)
    role: str = ""          # free text for diagnostics (e.g. "handle", "tip"); never read by selection code

    def corners(self) -> np.ndarray:
        h = np.asarray(self.half)
        c = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) * h
        return c @ quat_to_mat(self.quat).T + np.asarray(self.pos)

    def volume(self) -> float:
        return float(8 * np.prod(self.half))


@dataclass
class Compound:
    boxes: list[Box] = field(default_factory=list)

    def corners(self, M: np.ndarray | None = None) -> np.ndarray:
        c = np.concatenate([b.corners() for b in self.boxes])
        if M is not None:
            c = c @ M[:3, :3].T + M[:3, 3]
        return c

    def aabb(self, M: np.ndarray | None = None):
        c = self.corners(M)
        return c.min(0), c.max(0)

    def volume(self) -> float:
        return sum(b.volume() for b in self.boxes)
