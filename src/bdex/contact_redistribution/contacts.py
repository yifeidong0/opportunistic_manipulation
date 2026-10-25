"""Candidate student contacts as a general representation  c = (p_obj, n_obj, T_obj, a_contact):
object-frame point, outward normal, local tangent basis (t1, t2) and the contact area (student footprint projected on the tangent plane).
A box atlas keeps the planner's (face, s, h) as a special case (bidirectional mapping); a mesh atlas (sampling + k-means, moved here
from scripts/dexcanvas/contact_atlas.py) covers irregular objects. Nothing here is task- or object-specific beyond the geometry.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from bdex.contact_redistribution.schemas import _Json

FACE_N = np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1.0]])
FACE_T = np.array([[0, 1, 0], [-1, 0, 0], [0, -1, 0], [1, 0, 0], [1, 0, 0], [1, 0, 0.0]])        # in-face tangent t1 (s direction); t2 = n x t1


@dataclass
class Contact(_Json):
    cid: int
    p_obj: list
    n_obj: list
    t1_obj: list
    t2_obj: list
    area: list                     # footprint half-extents along (t1, t2) in metres
    kind: str                      # "side" | "top" | "bottom" | "patch"
    face: int = -1                 # box: face index 0..5 (-1 for mesh patches)
    s: float = 0.0                 # box: planner coordinates
    h: float = 0.5
    patch_spread: float = 0.0      # mesh: mean distance of the patch's samples to its centre

    @classmethod
    def from_dict(cls, d):
        return cls(**d)


def student_footprint(effector: str, finger_geom: dict | None = None, preflight: dict | None = None):
    """Half-extents of the student's contact patch (metres) in the contact tangent plane."""
    if effector == "jaw" or preflight is None:
        fg = finger_geom or {}
        return [float(fg.get("outer_half_x", 0.016)), 0.032]        # pad: 3.2 cm wide (x), 6.4 cm tall contact strip
    eff = preflight.get("effector_offset", {})
    return [float(eff.get("lead", 0.02)), 0.01]


class ContactAtlas:
    def __init__(self, contacts: list[Contact], dims=None, mesh=None):
        self.contacts, self.dims, self.mesh = contacts, dims, mesh

    # ---------------------------------------------------------------- box
    @classmethod
    def from_box(cls, dims, n_s=5, n_h=9, footprint=(0.016, 0.032), faces=range(6)):
        L, W, H = dims; half = np.array(dims) / 2
        out = []
        for face in faces:
            n = FACE_N[face]; t1 = FACE_T[face]; t2 = np.cross(n, t1)
            a_n = float(half @ np.abs(n)); a_1 = float(half @ np.abs(t1)); a_2 = float(half @ np.abs(t2))
            for s in np.linspace(-0.9, 0.9, n_s):
                for h in np.linspace(0.05 if face >= 4 else 0.15, 0.95, n_h):
                    p = n * a_n + t1 * (s * a_1) + t2 * ((2 * h - 1) * a_2)
                    out.append(Contact(len(out), p.round(5).tolist(), n.tolist(), t1.tolist(), t2.tolist(), list(footprint),
                                       "side" if face < 4 else ("top" if face == 4 else "bottom"), int(face), float(s), float(h)))
        return cls(out, dims=list(dims))

    @staticmethod
    def box_to_planner(c: Contact):
        return int(c.face), float(c.s), float(c.h)

    @staticmethod
    def planner_to_box(dims, face: int, s: float, h: float) -> Contact:
        half = np.array(dims) / 2; n = FACE_N[face]; t1 = FACE_T[face]; t2 = np.cross(n, t1)
        p = n * float(half @ np.abs(n)) + t1 * (s * float(half @ np.abs(t1))) + t2 * ((2 * h - 1) * float(half @ np.abs(t2)))
        return Contact(-1, p.round(5).tolist(), n.tolist(), t1.tolist(), t2.tolist(), [0.016, 0.032], "side" if face < 4 else "top", int(face), float(s), float(h))

    # ---------------------------------------------------------------- mesh
    @classmethod
    def from_mesh(cls, mesh, n_patches=24, n_samples=4000, footprint=(0.016, 0.032), seed=0):
        import trimesh
        from scipy.cluster.vq import kmeans2
        pts, fid = trimesh.sample.sample_surface(mesh, n_samples, seed=seed)
        nrm = mesh.face_normals[fid]
        feat = np.concatenate([pts / (mesh.extents.max() + 1e-9), 0.35 * nrm], 1)
        _, lab = kmeans2(feat, n_patches, minit="++", seed=seed)
        out = []
        for k in range(n_patches):
            m = lab == k
            if m.sum() < 5:
                continue
            p = pts[m].mean(0); n = nrm[m].mean(0); n /= np.linalg.norm(n) + 1e-9
            a = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0])
            t1 = np.cross(n, a); t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1)
            out.append(Contact(len(out), p.round(5).tolist(), n.round(4).tolist(), t1.round(4).tolist(), t2.round(4).tolist(), list(footprint), "patch",
                               patch_spread=float(np.linalg.norm(pts[m] - p, axis=1).mean())))
        return cls(out, dims=mesh.extents.tolist(), mesh=mesh)

    def runner_dict(self, R=np.eye(3)):
        """Tensors for PlanRunner.set_atlas / PlannerConfig.atlas: points, normals, tangents, patch spread, pushable mask (resting pose R)."""
        return dict(p=[c.p_obj for c in self.contacts], n=[c.n_obj for c in self.contacts], t1=[c.t1_obj for c in self.contacts], t2=[c.t2_obj for c in self.contacts],
                    spread=[max(c.patch_spread, 0.01) if c.kind == "patch" else 0.02 for c in self.contacts],
                    pushable=[0.0 if self.pushable(c, R) is None else 1.0 for c in self.contacts])

    # ---------------------------------------------------------------- queries
    def world(self, c: Contact, R, p):
        """(point, normal, t1, t2) of a contact in the world for object rotation R (3x3) and position p."""
        return R @ np.asarray(c.p_obj) + p, R @ np.asarray(c.n_obj), R @ np.asarray(c.t1_obj), R @ np.asarray(c.t2_obj)

    def pushable(self, c: Contact, R, min_height=0.01):
        """Reachable by a top-down effector: side-pushable (horizontal normal) or pressable (upward normal); never from below."""
        pw, nw, _, _ = self.world(c, R, np.zeros(3))
        if nw[2] < -0.5:
            return None
        return "press" if nw[2] >= 0.5 else "push"

    def to_dict(self):
        return dict(dims=self.dims, contacts=[c.to_dict() for c in self.contacts])
