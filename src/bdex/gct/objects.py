"""Objects as general meshes (no box parameterisation anywhere): convex collision parts, mass properties, hull points for
environment contacts, and the contact atlas A(O) = {c_i = (p_i, n_i, T_i, patch_i)} used by every planner module.

Assets are cached in results/gct/assets/<name>/ (decimated visual mesh, convex parts, props.json). The object frame is the
dataset mesh frame (DexCanvas pose = pose of this frame), so teacher and student poses are directly comparable.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import trimesh

REPO = Path(__file__).resolve().parents[3]
DEX = Path("/home/yif/datasets/dexcanvas/assets/objects")
CACHE = REPO / "results" / "gct" / "assets"

# mass in kg (DexCanvas gives no masses: values for the printed/solid objects of these sizes); ball from the user's video note
SPECS = {
    "cube2": dict(mesh=DEX / "cube2" / "mesh.stl", mass=0.08, mu=0.5, color=[0.80, 0.45, 0.30, 1]),
    "cylinder1": dict(mesh=DEX / "cylinder1" / "mesh.stl", mass=0.35, mu=0.5, color=[0.60, 0.45, 0.75, 1]),
    "bowl": dict(mesh=DEX / "bowl" / "mesh.stl", mass=0.25, mu=0.5, color=[0.85, 0.62, 0.45, 1], decompose=True),
    "ball": dict(sphere=0.0325, mass=0.25, mu=0.6, color=[0.42, 0.62, 0.86, 1]),
    # puck from the user's second video (video/inhand-reorient-cylinder.mp4): 75 mm x 45 mm, 200 g, "relatively low friction"
    "puck": dict(cylinder=(0.0375, 0.045), mass=0.20, mu=0.3, color=[0.18, 0.18, 0.20, 1]),
    # contact-role benchmark (src/bdex/crt/tasks.py): box primitives = full extents (m), object frame at the centre
    "obox": dict(box=(0.13, 0.095, 0.085), mass=0.30, mu=0.5, color=[0.80, 0.55, 0.30, 1]),        # wider than the jaw (8.9 cm max) in every direction
    "tile": dict(box=(0.10, 0.07, 0.024), mass=0.10, mu=0.45, color=[0.30, 0.55, 0.75, 1]),        # slot extraction / flip / insertion
    "plate": dict(box=(0.20, 0.15, 0.008), mass=0.30, mu=0.4, color=[0.62, 0.66, 0.70, 1]),         # thin plate, cannot be grasped from above
    "bar": dict(box=(0.22, 0.028, 0.028), mass=0.12, mu=0.45, color=[0.55, 0.40, 0.70, 1]),         # long object reorientation / insertion
    "bigball": dict(sphere=0.14, mass=0.55, mu=0.5, color=[0.90, 0.45, 0.20, 1]),                  # 28 cm ball for the stairs
}


def _fibonacci_sphere(n):
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1)


def _fps(pts, k, seed=0):
    """Farthest-point subsample."""
    if len(pts) <= k:
        return pts
    rng = np.random.default_rng(seed); idx = [int(rng.integers(len(pts)))]
    d = np.linalg.norm(pts - pts[idx[0]], axis=1)
    for _ in range(k - 1):
        j = int(d.argmax()); idx.append(j); d = np.minimum(d, np.linalg.norm(pts - pts[j], axis=1))
    return pts[idx]


def _tangents(n):
    a = np.where(np.abs(n[:, 2:3]) < 0.9, np.array([[0, 0, 1.0]]), np.array([[1.0, 0, 0]]))
    t1 = np.cross(n, a); t1 /= np.linalg.norm(t1, axis=1, keepdims=True)
    return t1, np.cross(n, t1)


@dataclass
class ObjectModel:
    name: str
    mass: float
    mu: float
    color: list
    radius: float | None            # sphere primitive (ball) or None
    parts: list                     # convex parts [(V, F)] in the object frame
    visual: str | None              # visual mesh path (None for the sphere)
    com: np.ndarray                 # (3,) object frame
    inertia: np.ndarray             # (3, 3) about the COM, object frame
    hull_pts: np.ndarray            # (M, 3) points on the convex parts used to detect environment contacts
    extents: np.ndarray

    # ------------------------------------------------------------------ geometry queries
    def contains(self, pts, margin=0.0):
        """Points (N,3, object frame) inside any convex part (inflated by margin)."""
        pts = np.atleast_2d(pts)
        if self.radius is not None:
            return np.linalg.norm(pts, axis=1) < self.radius + margin
        if not hasattr(self, "_eq_all"):
            eqs = self._planes()
            self._eq_all = np.concatenate(eqs, 0); self._eq_idx = np.cumsum([0] + [len(e) for e in eqs])[:-1]
            V = np.concatenate([V for V, _ in self.parts]); self._bc = 0.5 * (V.min(0) + V.max(0)); self._br = float(np.linalg.norm(V - self._bc, axis=1).max())
        out = np.zeros(len(pts), bool)
        near = np.linalg.norm(pts - self._bc, axis=1) < self._br + max(margin, 0.0)
        if near.any():
            D = pts[near] @ self._eq_all[:, :3].T + self._eq_all[:, 3]      # signed distance to every plane of every part
            out[near] = (np.maximum.reduceat(D, self._eq_idx, axis=1) < margin).any(1)
        return out

    def _planes(self):
        if not hasattr(self, "_eq"):
            self._eq = []
            for V, F in self.parts:
                h = trimesh.Trimesh(V, F).convex_hull
                n = h.face_normals; d = -(n * h.triangles[:, 0]).sum(1)
                self._eq.append(np.concatenate([n, d[:, None]], 1))
        return self._eq

    def surface(self):
        if getattr(self, "_surf", None) is None:
            self._surf = (trimesh.creation.icosphere(subdivisions=4, radius=self.radius) if self.radius is not None
                          else trimesh.load(self.visual, force="mesh"))
        return self._surf

    def project(self, p_obj):
        """Closest surface point and outward normal (object frame) for points near the surface."""
        p_obj = np.atleast_2d(p_obj)
        if self.radius is not None:
            n = p_obj / np.linalg.norm(p_obj, axis=1, keepdims=True)
            return n * self.radius, n
        m = self.surface()
        q, _, tri = trimesh.proximity.closest_point(m, p_obj)
        n = m.face_normals[tri]
        return q, self._orient(q, n)

    def _orient(self, p, n, eps=0.002):
        """Make normals point into free space: flip where p + eps n is inside material and p - eps n is not."""
        out_in = self.contains(p + eps * n); in_in = self.contains(p - eps * n)
        flip = out_in & ~in_in
        n = n.copy(); n[flip] *= -1
        return n

    def atlas(self, n_patches=96, n_samples=6000, seed=0) -> dict:
        """Contact atlas: k-means patches of an area-uniform surface sample; per patch the member closest to the centroid
        (point, outward normal, tangent frame) and the patch spread (RMS radius, metres)."""
        from scipy.cluster.vq import kmeans2
        rng = np.random.default_rng(seed)
        if self.radius is not None:
            P = _fibonacci_sphere(n_samples) * self.radius; N = P / self.radius
        else:
            m = self.surface()
            P, tri = trimesh.sample.sample_surface_even(m, n_samples, seed=seed)
            N = self._orient(P, m.face_normals[tri])
        feat = np.concatenate([P, 0.02 * N], 1)            # normals separate patches across sharp edges
        _, lab = kmeans2(feat, n_patches, minit="++", seed=int(rng.integers(1 << 30)))
        out = dict(p=[], n=[], spread=[], size=[])
        for k in range(n_patches):
            mk = lab == k
            if mk.sum() < 3:
                continue
            c = P[mk].mean(0); j = np.argmin(np.linalg.norm(P[mk] - c, axis=1))
            nn = N[mk].mean(0); nn /= np.linalg.norm(nn) + 1e-9
            if nn @ N[mk][j] < 0.7:                         # patch straddles an edge: keep the member normal
                nn = N[mk][j]
            out["p"].append(P[mk][j]); out["n"].append(nn)
            out["spread"].append(float(np.sqrt(((P[mk] - c) ** 2).sum(1).mean()))); out["size"].append(int(mk.sum()))
        a = {k: np.asarray(v) for k, v in out.items()}
        a["t1"], a["t2"] = _tangents(a["n"])
        return a


def _mass_props(parts, mass):
    hs = [trimesh.Trimesh(V, F).convex_hull for V, F in parts]
    vol = np.array([h.volume for h in hs]); rho = mass / vol.sum()
    com = sum(h.center_mass * v for h, v in zip(hs, vol)) / vol.sum()
    I = np.zeros((3, 3))
    for h, v in zip(hs, vol):
        Ii = h.moment_inertia * rho / h.density        # trimesh inertia at density 1 about the part's own COM
        d = h.center_mass - com
        I += Ii + rho * v * ((d @ d) * np.eye(3) - np.outer(d, d))
    return com, I


def load_object(name: str) -> ObjectModel:
    spec = SPECS[name]
    d = CACHE / name
    if spec.get("sphere"):
        r = spec["sphere"]; m = spec["mass"]
        return ObjectModel(name, m, spec["mu"], spec["color"], r, [], None, np.zeros(3), np.eye(3) * 0.4 * m * r * r,
                           _fibonacci_sphere(600) * r, np.full(3, 2 * r))
    if spec.get("cylinder") and not (d / "mesh.stl").exists():          # primitive cylinder (axis = object z, centred)
        d.mkdir(parents=True, exist_ok=True)
        r_, h_ = spec["cylinder"]; trimesh.creation.cylinder(radius=r_, height=h_, sections=64).export(str(d / "mesh.stl"))
    if spec.get("box") and not (d / "mesh.stl").exists():               # primitive box (full extents, centred)
        d.mkdir(parents=True, exist_ok=True)
        trimesh.creation.box(extents=spec["box"]).export(str(d / "mesh.stl"))
    if spec.get("cylinder") or spec.get("box"):
        spec = dict(spec, mesh=d / "mesh.stl")
    if not (d / "props.json").exists():
        d.mkdir(parents=True, exist_ok=True)
        mesh = trimesh.load(str(spec["mesh"]), force="mesh"); mesh.merge_vertices()
        if len(mesh.faces) > 20000:
            mesh = mesh.simplify_quadric_decimation(face_count=6000)
        mesh.export(str(d / "visual.obj"))
        if spec.get("decompose"):
            import coacd
            parts = coacd.run_coacd(coacd.Mesh(mesh.vertices, mesh.faces), threshold=0.02, max_convex_hull=48,
                                    preprocess_mode="on", resolution=4000)
        else:
            h = mesh.convex_hull; parts = [(h.vertices, h.faces)]
        for i, (V, F) in enumerate(parts):
            trimesh.Trimesh(V, F).convex_hull.export(str(d / f"part_{i:02d}.obj"))
        (d / "props.json").write_text(json.dumps(dict(n_parts=len(parts), extents=mesh.extents.tolist())))
    props = json.loads((d / "props.json").read_text())
    parts = []
    for i in range(props["n_parts"]):
        h = trimesh.load(str(d / f"part_{i:02d}.obj"), force="mesh"); parts.append((np.asarray(h.vertices), np.asarray(h.faces)))
    com, I = _mass_props(parts, spec["mass"])
    hp = np.concatenate([V for V, _ in parts])
    hp = _fps(hp, 400)
    return ObjectModel(name, spec["mass"], spec["mu"], spec["color"], None, parts, str(d / "visual.obj"), com, I, hp,
                       np.asarray(props["extents"]))
