"""OPTIONAL soft teacher prior from recorded multifinger-hand contacts: a kernel density over (cube-surface location, normal,
mode) in the canonical cube frame, normalized by cube width. Source: DexCanvas human cube demonstrations replayed with a MANO
hand (results/dexcanvas/traj_*/teacher_record.json). The hand trajectory, the demo's goal and its timing are NOT used.
`--teacher none` builds nothing and every teacher term is exactly zero (see tests/test_teacher_removed.py).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from opportunistic_play.common import REPO, dump_json
from opportunistic_play.contacts.extract import MODE_IDX, patch_index

DEXCANVAS = REPO / "results" / "dexcanvas"
DEFAULT_TRAJS = ("traj_00009610", "traj_00009611", "traj_00009625", "traj_00009596", "traj_00009629")
MODE_MAP = {"stick": "sticking", "slide": "sliding", "roll": "rolling", "pivot": "pivoting", "impact": "impact", "release": "release"}


def import_dexcanvas(trajs=DEFAULT_TRAJS, cube_edge=0.057) -> dict:
    """Contact events (cube frame, scaled to `cube_edge`) from the DexCanvas records. Returns dict(points, normals, modes, n_demos)."""
    P, N, M, used = [], [], [], []
    for t in trajs:
        f = DEXCANVAS / t / "teacher_record.json"
        if not f.exists():
            continue
        d = json.loads(f.read_text()); dims = np.asarray(d["object_dims"], float); s = cube_edge / dims
        last = {}
        for c in d["contacts"]:
            if not c.get("active", False):
                last.pop(c["contact_id"], None); continue
            p = np.asarray(c["p_obj"], float) * s; n = np.asarray(c["n_obj"], float)
            if np.linalg.norm(n) < 1e-6:
                continue
            n = n / np.linalg.norm(n)
            if n @ p > 0:                       # DexCanvas normals point INTO the object (force by the contact); store outward normals
                n = -n
            mode = MODE_MAP.get(str(c.get("mode", "")).lower(), "unknown")
            key = (c["contact_id"], patch_index(p, cube_edge), mode)
            if last.get(c["contact_id"]) == key:        # count events, not every 120 Hz frame of a sustained contact
                continue
            last[c["contact_id"]] = key
            P.append(p); N.append(n); M.append(MODE_IDX[mode])
        used.append(t)
    return dict(points=np.array(P).reshape(-1, 3), normals=np.array(N).reshape(-1, 3), modes=np.array(M, int), demos=used, cube_edge=cube_edge)


class TeacherPrior:
    """Kernel density over cube-frame contact (location, outward normal, mode). density(p, n, mode) in [0, 1]."""

    def __init__(self, events: dict, bw_pos: float = 0.012, bw_cos: float = 0.3):
        self.P = events["points"]; self.N = events["normals"]; self.M = events["modes"]; self.demos = events["demos"]
        self.bw_pos, self.bw_cos = bw_pos, bw_cos; self.edge = events["cube_edge"]
        from opportunistic_play.contacts.extract import patch_center_normal
        # normalisation: the densest of the 54 cube patches has density 1 (contrast between patches is what matters)
        self._zmax = max(self._raw(*patch_center_normal(i, self.edge), None) for i in range(54)) if len(self.P) else 1.0

    def _raw(self, p, n, mode):
        if len(self.P) == 0:
            return 0.0
        k = np.exp(-0.5 * np.sum((self.P - p) ** 2, 1) / self.bw_pos ** 2) * np.exp(-(1 - self.N @ n) / self.bw_cos)
        if mode is not None:
            k = k * (0.4 + 0.6 * (self.M == mode))
        return float(k.sum())

    def density(self, p_cube, n_cube, mode: int | None = None) -> float:
        return float(np.clip(self._raw(np.asarray(p_cube), np.asarray(n_cube), mode) / max(self._zmax, 1e-9), 0, 1))

    def patch_density(self, cube_edge: float) -> np.ndarray:
        from opportunistic_play.contacts.extract import patch_center_normal
        return np.array([self.density(*patch_center_normal(i, cube_edge)) for i in range(54)])

    def save(self, path):
        dump_json(dict(points=self.P, normals=self.N, modes=self.M, demos=self.demos, cube_edge=self.edge, bw_pos=self.bw_pos, bw_cos=self.bw_cos), path)

    @classmethod
    def load(cls, path):
        d = json.loads(Path(path).read_text())
        ev = dict(points=np.asarray(d["points"]).reshape(-1, 3), normals=np.asarray(d["normals"]).reshape(-1, 3), modes=np.asarray(d["modes"], int),
                  demos=d["demos"], cube_edge=d["cube_edge"])
        return cls(ev, d["bw_pos"], d["bw_cos"])


def teacher_weight(tick: int, budget_ticks: int, w0: float) -> float:
    """Linear decay of the teacher weight to zero at half the effector's play budget."""
    return float(max(0.0, w0 * (1.0 - tick / max(1, 0.5 * budget_ticks))))
