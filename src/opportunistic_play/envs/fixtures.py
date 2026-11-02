"""Fixture sets: any number of boxes, each with a centre, half extents and an optional yaw about the vertical. Geometry queries work on the set, so planners never assume one axis-aligned step. A single dict and None stay valid inputs."""
from __future__ import annotations

import numpy as np


def boxes(fx) -> list:
    if fx is None:
        return []
    return list(fx) if isinstance(fx, (list, tuple)) else [fx]


def _local(P, b):
    """World points -> box frame."""
    d = np.asarray(P, float) - np.asarray(b["center"], float); y = float(b.get("yaw", 0.0))
    if y == 0.0:
        return d
    c, s = np.cos(y), np.sin(y); return np.stack([c * d[..., 0] + s * d[..., 1], -s * d[..., 0] + c * d[..., 1], d[..., 2]], -1)


def _world(L, b):
    y = float(b.get("yaw", 0.0)); c, s = np.cos(y), np.sin(y); W = np.stack([c * L[..., 0] - s * L[..., 1], s * L[..., 0] + c * L[..., 1], L[..., 2]], -1) if y != 0.0 else L
    return W + np.asarray(b["center"], float)


def nearest_point(P, fx):
    """Nearest point of the fixture set for each point in P, and its distance. Inf distance for an empty set."""
    P = np.asarray(P, float); best = None; dist = None
    for b in boxes(fx):
        h = np.asarray(b["half"], float); q = _world(np.clip(_local(P, b), -h, h), b); d = np.linalg.norm(q - P, axis=-1)
        if best is None:
            best, dist = q, d
        else:
            m = d < dist; best = np.where(m[..., None], q, best); dist = np.where(m, d, dist)
    return (P.copy(), np.full(P.shape[:-1], np.inf)) if best is None else (best, dist)


def inside(P, fx, margin=0.0):
    """Boolean per point: inside any box, grown by margin."""
    P = np.asarray(P, float); o = np.zeros(P.shape[:-1], bool)
    for b in boxes(fx):
        o |= (np.abs(_local(P, b)) - np.asarray(b["half"], float) - margin < 0).all(-1)
    return o


def depth(P, fx):
    """Penetration depth per point (0 outside every box)."""
    P = np.asarray(P, float); o = np.zeros(P.shape[:-1])
    for b in boxes(fx):
        d = np.abs(_local(P, b)) - np.asarray(b["half"], float); m = (d < 0).all(-1); o = np.maximum(o, np.where(m, np.abs(d).min(-1), 0.0))
    return o
