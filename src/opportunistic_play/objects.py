"""Generic manipulated-object models. Everything the pipeline needs about the object is derived from its geometry:

  * surface samples (points + outward normals, body frame)               -> contact patches (k-means clusters, or a face grid for a box)
  * convex hull and its merged planar faces                             -> stable resting faces ("which face is down"), pose bins, resting starts
  * top-face polygon edges                                              -> press-and-drag directions and the expected roll-over outcome
  * support extremes and a signed distance                              -> world-model features (table proximity, effector proximity)

Two instances: `BoxObject` (any cuboid; the six-colour 57 mm cube is `BoxObject([0.057]*3)`) and `MeshObject` (any convex-ish mesh,
e.g. a YCB scan). Nothing downstream refers to "cube", face colours or 90 degrees; colours are a display property of the box.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import REPO, FACE_AXES, FACE_RGB

YCB_MODELS = Path.home() / ".maniskill/data/assets/mani_skill2_ycb/models"
GSO_MODELS = Path.home() / "datasets/gso_models"                        # Google Scanned Objects, CC-BY 4.0
CORNER_DIRS = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], float)   # 8 support directions
N_YAW_BINS = 24
TILT_FLAT, TILT_EDGE = np.radians(12.0), np.radians(60.0)
WORLD_FRONT = np.array([0.0, -1.0, 0.0])


class ObjectModel:
    """Base: subclasses fill name, kind, mass, mu, hull (trimesh), surface_p/surface_n (N,3), faces (list of dicts n, c, verts), patches."""

    kind = "generic"

    # ------------------------------------------------------------------ construction
    @staticmethod
    def from_spec(spec) -> "ObjectModel":
        spec = dict(spec or {})
        kind = spec.get("kind", "box")
        if kind == "box":
            return BoxObject(spec.get("size", [0.057, 0.057, 0.057]), mass=spec.get("mass", 0.1), mu=spec.get("mu", 0.6), colors=spec.get("colors"), name=spec.get("name", "cube"))
        if kind == "mesh":
            o = MeshObject(spec["asset"], mass=spec.get("mass"), mu=spec.get("mu", 0.6), scale=spec.get("scale", 1.0), name=spec.get("name"))
            if spec.get("stable"):
                o.set_stable(spec["stable"])
            return o
        raise ValueError(kind)

    def _finish(self):
        """Derived quantities shared by all kinds: extremes, stable faces (if not set), yaw reference, size."""
        V = np.asarray(self.hull.vertices, float)
        self.extremes = np.stack([V[np.argmax(V @ d)] for d in CORNER_DIRS])          # (8,3) support points along the corner directions
        self.size = float(np.ptp(V, 0).max()); self.half = 0.5 * np.ptp(V, 0)
        if not hasattr(self, "faces"):
            self.faces = self._hull_faces()
        self.face_normals = np.stack([f["n"] for f in self.faces])
        self.n_faces = len(self.faces)

    def _hull_faces(self, cos_tol=0.98, d_tol=0.004):
        """Merge coplanar hull facets into faces; keep faces whose polygon contains the COM projection (stable resting faces first)."""
        H = self.hull; N = H.face_normals; C = H.triangles_center; A = H.area_faces
        used = np.zeros(len(N), bool); faces = []
        for i in np.argsort(-A):
            if used[i]:
                continue
            same = (~used) & (N @ N[i] > cos_tol) & (np.abs((C - C[i]) @ N[i]) < d_tol)
            used |= same
            verts = np.unique(H.faces[same].reshape(-1)); P = H.vertices[verts]
            n = N[same].T @ A[same]; n /= np.linalg.norm(n); c = (C[same] * A[same, None]).sum(0) / A[same].sum()
            # stable if the centre of mass projects inside the face polygon (convex): check against the 2D hull of the face vertices
            com = np.asarray(self.hull.center_mass, float)
            u = np.cross(n, [1, 0, 0] if abs(n[0]) < 0.9 else [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(n, u)
            P2 = np.stack([(P - c) @ u, (P - c) @ v], 1); q = np.array([(com - c) @ u, (com - c) @ v])
            stable = _point_in_convex_2d(q, P2, margin=0.004)
            faces.append(dict(n=n, c=c, verts=P, area=float(A[same].sum()), stable=bool(stable)))
        amax = max(f["area"] for f in faces)
        faces = [f for f in faces if f["stable"] and f["area"] > 0.05 * amax] or faces       # drop slivers and faces the object cannot rest on
        return faces

    # ------------------------------------------------------------------ orientation bins (generic)
    def down_face(self, Rm) -> int:
        g = Rm.T @ np.array([0, 0, -1.0])                      # gravity in the body frame
        return int(np.argmax(self.face_normals @ g))

    def pose_bin(self, Rc) -> tuple[int, int, int]:
        """(resting face that is down, yaw bin of a body reference axis about world z, tilt class 0 flat / 1 tilted / 2 on edge or beyond)."""
        Rm = Rc.as_matrix() if hasattr(Rc, "as_matrix") else np.asarray(Rc)
        g = Rm.T @ np.array([0, 0, -1.0]); f = int(np.argmax(self.face_normals @ g))
        tilt = float(np.arccos(np.clip(self.face_normals[f] @ g, -1, 1)))
        tilt_cls = 0 if tilt < TILT_FLAT else (1 if tilt < TILT_EDGE else 2)
        ax = self._yaw_axis(f); v = Rm[:, ax]; yaw = float(np.arctan2(v[1], v[0]))
        ybin = int(np.floor((yaw + np.pi) / (2 * np.pi) * N_YAW_BINS)) % N_YAW_BINS
        return f, ybin, tilt_cls

    def _yaw_axis(self, face: int) -> int:
        """Body axis used for the yaw reading: the first body axis that is not (nearly) parallel to the face normal."""
        n = self.face_normals[face]
        for ax in range(3):
            if abs(n[ax]) < 0.9:
                return ax
        return 0

    def front_face(self, Rc) -> int:
        Rm = Rc.as_matrix() if hasattr(Rc, "as_matrix") else np.asarray(Rc)
        return int(np.argmax(self.face_normals @ (Rm.T @ WORLD_FRONT)))

    def face_name(self, i: int) -> str:
        return getattr(self, "face_names", [f"f{k}" for k in range(self.n_faces)])[i]

    def set_stable(self, stable: list):
        """Phase 2.8: physically computed stable poses replace the merged-facet heuristic. stable: [dict(q_xyzw, down_b, ...)]; a resting
        "face" is then simply a stable support direction with the hull vertices near that support plane."""
        V = np.asarray(self.hull.vertices, float); faces = []; self._rest = {}
        for i, st in enumerate(stable):
            n = np.asarray(st["down_b"], float); n = n / np.linalg.norm(n); d = V @ n; P = V[d > d.max() - 0.002]
            faces.append(dict(n=n, c=P.mean(0), verts=P, area=1.0, stable=True)); self._rest[f"f{i}_down"] = R.from_quat(st["q_xyzw"])
        self.faces = faces; self.face_normals = np.stack([f["n"] for f in faces]); self.n_faces = len(faces)

    def rest_rotations(self) -> dict:
        """One resting orientation per stable face (that face down, yaw reference axis along world +x)."""
        if getattr(self, "_rest", None):
            return dict(self._rest)
        out = {}
        for i, f in enumerate(self.faces):
            n = f["n"]; a = self._yaw_axis(i)
            z_body = -n                                           # body direction that must point up
            x_body = np.eye(3)[a]; x_body = x_body - (x_body @ z_body) * z_body; x_body /= np.linalg.norm(x_body)
            Bm = np.stack([x_body, np.cross(z_body, x_body), z_body], 1)      # body axes -> world (x, y, z)
            out[f"{self.face_name(i)}_down"] = R.from_matrix(Bm.T)      # R x_body = e_x, R z_body = e_z
        return out

    # ------------------------------------------------------------------ press-and-drag geometry (generic)
    def top_edges(self, Rc, inset: float):
        """For the face currently up: its polygon edges -> list of (press point body, drag direction body (outward edge normal),
        new down face after rolling over that edge). Uses the hull: works for any convex polygonal top face."""
        Rm = Rc.as_matrix() if hasattr(Rc, "as_matrix") else np.asarray(Rc)
        up_body = Rm.T @ np.array([0, 0, 1.0]); fi = int(np.argmax(self.face_normals @ up_body)); f = self.faces[fi]
        n = f["n"]; c = f["c"]; P = f["verts"]
        u = np.cross(n, [1, 0, 0] if abs(n[0]) < 0.9 else [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(n, u)
        P2 = np.stack([(P - c) @ u, (P - c) @ v], 1)
        try:
            from scipy.spatial import ConvexHull
            order = ConvexHull(P2).vertices if len(P2) > 3 else _convex_order(P2)
        except Exception:
            order = _convex_order(P2)
        P = P[order]
        out = []
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]; mid = 0.5 * (a + b); e = np.cross(b - a, n); e /= max(np.linalg.norm(e), 1e-9)
            if (mid - c) @ e < 0:
                e = -e                                            # outward in-plane edge normal
            if np.linalg.norm(b - a) < 0.15 * self.size:
                continue                                          # tiny edges (mesh noise) are not usable
            new_down = int(np.argmax(self.face_normals @ e)); press = mid - inset * e
            out.append(dict(press=press, dir=e, new_down=new_down, top=fi, edge_len=float(np.linalg.norm(b - a))))
        return out

    def roll_rotation(self, Rc, edge) -> R:
        """Expected orientation after rolling over `edge` (dict from top_edges): rotation about the bottom edge under the drag direction by
        the dihedral angle between the current down face and the new down face."""
        Rm = Rc.as_matrix() if hasattr(Rc, "as_matrix") else np.asarray(Rc)
        d_w = Rm @ edge["dir"]; axis = np.cross(d_w, [0, 0, 1.0])
        if np.linalg.norm(axis) < 1e-6:
            return R.from_matrix(Rm)
        down = self.down_face(Rm); ang = float(np.arccos(np.clip(self.face_normals[down] @ self.face_normals[edge["new_down"]], -1, 1)))
        return R.from_rotvec(-ang * axis / np.linalg.norm(axis)) * R.from_matrix(Rm)

    # ------------------------------------------------------------------ patches
    def patch_index(self, p_body) -> int:
        d = np.linalg.norm(self.patch_p - np.asarray(p_body, float), axis=1); return int(np.argmin(d))

    def patch_center_normal(self, i: int):
        return self.patch_p[i], self.patch_n[i]

    @property
    def n_patches(self) -> int:
        return len(self.patch_p)

    # ------------------------------------------------------------------ features
    def sdf(self, P):
        """Signed distance (torch, (...,3) body-frame points) to the convex hull: max over face planes (exact inside and near faces)."""
        import torch
        A = torch.as_tensor(self._plane_n, dtype=P.dtype, device=P.device); b = torch.as_tensor(self._plane_d, dtype=P.dtype, device=P.device)
        return (P @ A.T - b).max(-1).values

    def world_vertices(self, Rc, p):
        """Decimated hull vertices in the world (footprint and clearance queries, at most 96 points)."""
        V = np.asarray(self.hull.vertices, float)
        if len(V) > 96:
            V = V[np.linspace(0, len(V) - 1, 96).astype(int)]
        return Rc.apply(V) + np.asarray(p, float)

    def box_gap(self, Rc, p, center, half):
        """Surface gap (m) between the object's hull and an axis-aligned box, and the horizontal unit direction object -> box."""
        P = self.world_vertices(Rc, p); c = np.asarray(center, float); h = np.asarray(half, float)
        d = np.maximum(np.abs(P - c) - h, 0.0); k = int(np.argmin((d ** 2).sum(1))); gap = float(np.linalg.norm(d[k]))
        q = np.clip(P[k], c - h, c + h); com = Rc.apply(np.asarray(self.hull.center_mass, float)) + np.asarray(p, float); v = q - com; v[2] = 0.0
        return gap, v / max(np.linalg.norm(v), 1e-9)

    def summary(self) -> dict:
        return dict(kind=self.kind, name=self.name, mass_kg=self.mass, mu=self.mu, size_m=self.size, half_extents=self.half.tolist(), n_faces=self.n_faces,
                    face_names=[self.face_name(i) for i in range(self.n_faces)], n_patches=self.n_patches, hull_volume_cm3=float(self.hull.volume * 1e6))


class BoxObject(ObjectModel):
    kind = "box"

    def __init__(self, size, mass=0.1, mu=0.6, colors=None, name="cube"):
        import trimesh
        self.size_xyz = np.asarray(size, float); self.mass, self.mu, self.name = float(mass), float(mu), name
        h = self.size_xyz / 2; self.hull = trimesh.creation.box(extents=self.size_xyz)
        # faces in the fixed order +x,-x,+y,-y,+z,-z (matches the six-colour map and earlier logs)
        self.faces = []
        for ax in range(3):
            for sgn in (1.0, -1.0):
                n = np.zeros(3); n[ax] = sgn; c = n * h[ax]
                others = [k for k in range(3) if k != ax]
                verts = np.array([c + s1 * h[others[0]] * np.eye(3)[others[0]] + s2 * h[others[1]] * np.eye(3)[others[1]] for s1 in (-1, 1) for s2 in (-1, 1)])
                self.faces.append(dict(n=n, c=c, verts=verts, area=float(4 * h[others[0]] * h[others[1]]), stable=True))
        axes = ["+x", "-x", "+y", "-y", "+z", "-z"]
        self.colors = colors or [FACE_AXES[a] for a in axes]                 # display only
        self.face_names = list(self.colors) if len(set(self.colors)) == 6 else axes
        self.rgb = [FACE_RGB.get(c, (0.6, 0.6, 0.6)) for c in self.colors]
        # patches: 3x3 grid per face -> 54 (index = face*9 + u*3 + v, as in the earlier logs)
        P, Nn = [], []
        for fi, f in enumerate(self.faces):
            ax = fi // 2; others = [k for k in range(3) if k != ax]
            for u in range(3):
                for v in range(3):
                    c = f["c"].copy(); c[others[0]] = -h[others[0]] + (u + 0.5) * (2 * h[others[0]] / 3); c[others[1]] = -h[others[1]] + (v + 0.5) * (2 * h[others[1]] / 3)
                    P.append(c); Nn.append(f["n"])
        self.patch_p, self.patch_n = np.array(P), np.array(Nn)
        self.surface_p, self.surface_n = self.patch_p.copy(), self.patch_n.copy()
        self._plane_n = np.stack([f["n"] for f in self.faces]); self._plane_d = np.array([f["n"] @ f["c"] for f in self.faces])
        self._finish()

    def patch_index(self, p_body) -> int:                     # exact grid (identical to the earlier cube definition)
        x = np.asarray(p_body, float); h = self.size_xyz / 2; ax = int(np.argmax(np.abs(x) / h)); sgn = 0 if x[ax] > 0 else 1
        others = [k for k in range(3) if k != ax]
        u = int(np.clip(np.floor((x[others[0]] + h[others[0]]) / (2 * h[others[0]]) * 3), 0, 2)); v = int(np.clip(np.floor((x[others[1]] + h[others[1]]) / (2 * h[others[1]]) * 3), 0, 2))
        return (2 * ax + sgn) * 9 + u * 3 + v

    def sdf(self, P):
        import torch
        h = torch.as_tensor(self.size_xyz / 2, dtype=P.dtype, device=P.device)
        q = P.abs() - h
        return q.clamp_min(0).norm(dim=-1) + q.max(dim=-1).values.clamp_max(0)


class MeshObject(ObjectModel):
    kind = "mesh"

    def __init__(self, asset: str, mass=None, mu=0.6, scale=1.0, name=None, n_patches=54, n_surface=256):
        import trimesh
        self.asset = asset; self.scale = scale; d = YCB_MODELS / asset if not Path(asset).exists() else Path(asset)
        if not d.exists() and (GSO_MODELS / asset).exists():
            d = GSO_MODELS / asset
        src = d / "collision.ply" if (d / "collision.ply").exists() else d / "textured.obj"
        m = trimesh.load(src, force="mesh"); m.apply_scale(scale)
        self.visual_path = str(d / "textured.obj") if (d / "textured.obj").exists() and np.allclose(scale, 1.0) else None      # a stretched copy shows its hull
        self.hull = m.convex_hull; self.mesh = m; self.name = name or asset
        info = YCB_MODELS / "info_pick_v0.json"
        if mass is None:
            dens = 300.0
            if info.exists():
                dens = float(json.loads(info.read_text()).get(asset, {}).get("density", dens))
            mass = dens * float(self.hull.volume)
        self.mass, self.mu = float(mass), float(mu)
        pts, fi = trimesh.sample.sample_surface(self.hull, n_surface, seed=0)
        self.surface_p = np.asarray(pts); self.surface_n = self.hull.face_normals[fi]
        from scipy.cluster.vq import kmeans2
        k = min(n_patches, len(self.surface_p))
        cen, lab = kmeans2(np.concatenate([self.surface_p, 0.3 * self.size_guess() * self.surface_n], 1), k, seed=0, minit="++")
        P, Nn = [], []
        for j in range(k):
            msk = lab == j
            if msk.sum() == 0:
                continue
            n = self.surface_n[msk].mean(0); n /= max(np.linalg.norm(n), 1e-9); P.append(self.surface_p[msk].mean(0)); Nn.append(n)
        self.patch_p, self.patch_n = np.array(P), np.array(Nn)
        # hull half-space planes, de-duplicated (facets with normals within ~2 deg and offsets within 1 mm are one plane): a mesh hull has
        # hundreds of facets, and the signed distance below is a (B, N, F) product — the full facet set ran the GPU out of memory (Phase 2.7)
        N_all = np.asarray(self.hull.face_normals, float); d_all = np.einsum("ij,ij->i", N_all, self.hull.triangles[:, 0])
        keep = []
        for i in np.argsort(-np.asarray(self.hull.area_faces)):
            if not any(N_all[i] @ N_all[j] > 0.9994 and abs(d_all[i] - d_all[j]) < 1e-3 for j in keep):
                keep.append(i)
        self._plane_n = N_all[keep]; self._plane_d = d_all[keep]
        self._finish()

    def sdf(self, P):
        """Signed distance to the hull (max over half-space planes), evaluated in chunks of planes to bound memory."""
        import torch
        A = torch.as_tensor(self._plane_n, dtype=P.dtype, device=P.device); b = torch.as_tensor(self._plane_d, dtype=P.dtype, device=P.device)
        out = None
        for k in range(0, A.shape[0], 48):
            m = (P @ A[k:k + 48].T - b[k:k + 48]).max(-1).values
            out = m if out is None else torch.maximum(out, m)
        return out

    def size_guess(self):
        return float(np.ptp(np.asarray(self.hull.vertices), 0).max())


def _point_in_convex_2d(q, P2, margin=0.0) -> bool:
    """Is q inside the 2-D convex hull of the points P2 (within margin)? Uses the true hull: the earlier angular ordering of all face
    vertices produced a non-convex polygon for faces with many collinear or interior vertices (mesh boxes lost half their stable faces)."""
    from scipy.spatial import ConvexHull
    P2 = np.asarray(P2, float)
    if len(P2) < 3:
        return False
    try:
        hull = ConvexHull(P2)
    except Exception:
        return False
    return bool(np.all(hull.equations[:, :2] @ np.asarray(q, float) + hull.equations[:, 2] <= margin))


def _convex_order(P2):
    c = P2.mean(0); ang = np.arctan2(P2[:, 1] - c[1], P2[:, 0] - c[0]); return np.argsort(ang)
