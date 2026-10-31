"""Ensemble of small residual dynamics networks (geometry-conditioned, contact-token-conditioned) predicting cube-frame pose
increments, twists, the executed TCP motion, jaw opening change, next contact modes and contact impulses. Shared across
effectors: the only effector information is the surface-point descriptor (plus an optional one-hot ID for the WM-shared-ID
diagnostic). Ablation flags: no_contact (contact tokens zeroed), id_onehot.

All members live in ONE module with stacked weights (M, in, out) so that a rollout of K candidates evaluates every member in a
single batched matmul per step (CPU-friendly)."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

from opportunistic_play.envs.effectors import EFFECTOR_IDS, EffectorGeometry
from opportunistic_play.models import so3
from opportunistic_play.models.features import N_OUT, N_SCALAR, compose, expand, features, to_torch

OBJ_DESC_DIM = 29                                          # Phase 2.7 object descriptor: 8 support extremes (24) + half extents (3) + mass + hull volume
TOK_SLICE = slice(N_SCALAR - 7 - 51, N_SCALAR - 7)        # position of the flattened contact tokens inside the scalar features
OUT_BOUND = torch.tensor([0.08] * 3 + [0.7] * 3 + [1.5] * 3 + [15.0] * 3 + [0.05] * 3 + [0.25] * 3 + [0.03])


class BLinear(nn.Module):
    """Linear layer with M independent weight sets: x (M, B, in) -> (M, B, out)."""

    def __init__(self, M, n_in, n_out):
        super().__init__()
        self.W = nn.Parameter(torch.empty(M, n_in, n_out)); self.b = nn.Parameter(torch.zeros(M, 1, n_out))
        bound = 1 / math.sqrt(n_in)
        nn.init.uniform_(self.W, -bound, bound); nn.init.uniform_(self.b, -bound, bound)

    def forward(self, x, idx=None):
        W, b = (self.W, self.b) if idx is None else (self.W[idx], self.b[idx])
        return torch.baddbmm(b, x, W)


class EnsembleNet(nn.Module):
    """cond_mode: 'legacy' (Phase 1: point encoder over all effector points in the object frame), 'local' (contact-centric: the K effector
    points nearest to the object, relative to the nearest object surface point, with normals, curvature and signed distance), 'global'
    (pose-invariant PointNet over all effector points in the TCP frame), 'both' (local + global), 'id' (one-hot only, no geometry)."""

    def __init__(self, M=5, width=256, depth=3, pt_width=64, n_eff=3, id_onehot=False, cond_mode="legacy", k_local=16, n_obj=0):
        super().__init__()
        self.M, self.id_onehot, self.n_eff, self.cond_mode, self.k_local = M, id_onehot, n_eff, cond_mode, k_local
        self.pt1 = BLinear(M, 7, pt_width); self.pt2 = BLinear(M, pt_width, pt_width)            # legacy / local branch (7 or 8 inputs)
        n_in = N_SCALAR + (n_eff if (id_onehot or cond_mode == "id") else 0) + n_obj
        if cond_mode in ("legacy", "local", "both"):
            n_in += pt_width
        if cond_mode == "local" or cond_mode == "both":
            self.loc1 = BLinear(M, 11, pt_width); self.loc2 = BLinear(M, pt_width, pt_width)
        if cond_mode in ("global", "both"):
            self.gl1 = BLinear(M, 7, pt_width); self.gl2 = BLinear(M, pt_width, pt_width); n_in += pt_width
        dims = [n_in] + [width] * depth + [N_OUT]
        self.layers = nn.ModuleList([BLinear(M, a, b) for a, b in zip(dims[:-1], dims[1:])])

    def _pool(self, l1, l2, x, idx):
        m, B, N, D = x.shape
        z = torch.nn.functional.silu(l1(x.reshape(m, B * N, D), idx)); z = torch.nn.functional.silu(l2(z, idx))
        return z.reshape(m, B, N, -1).max(2).values

    def forward(self, scal, pts, eff, idx=None, local=None, glob=None):
        """scal (m,B,N_SCALAR); pts (m,B,N,7) object-frame points+normals+sdf; local (m,B,K,11); glob (m,B,N,7) TCP-frame points+normals+curv."""
        x = [scal]
        if self.cond_mode == "legacy":
            x.append(self._pool(self.pt1, self.pt2, pts, idx))
        if self.cond_mode in ("local", "both"):
            x.append(self._pool(self.loc1, self.loc2, local, idx))
        if self.cond_mode in ("global", "both"):
            x.append(self._pool(self.gl1, self.gl2, glob, idx))
        if self.id_onehot or self.cond_mode == "id":
            x.append(torch.nn.functional.one_hot(eff, self.n_eff).to(scal.dtype))
        h = torch.cat(x, -1)
        for i, layer in enumerate(self.layers):
            h = layer(h, idx)
            if i < len(self.layers) - 1:
                h = torch.nn.functional.silu(h)
        return h


class EnsembleWorldModel:
    def __init__(self, n_members=5, width=256, depth=3, no_contact=False, id_onehot=False, cube_edge=0.057, seed=0, descriptors=None, object_spec=None,
                 cond_mode="legacy", effector_ids=None, k_local=16, curvatures=None, cond_object=False):
        from opportunistic_play.objects import ObjectModel
        torch.manual_seed(seed)
        object_spec = object_spec or dict(kind="box", size=[cube_edge] * 3)
        effector_ids = list(effector_ids) if effector_ids is not None else list(EFFECTOR_IDS)
        self.cfg = dict(n_members=n_members, width=width, depth=depth, no_contact=no_contact, id_onehot=id_onehot, cube_edge=cube_edge, seed=seed, object_spec=object_spec,
                        cond_mode=cond_mode, effector_ids=effector_ids, k_local=k_local, cond_object=bool(cond_object))
        self.n_members = n_members; self.cond_mode = cond_mode; self.k_local = k_local; self.effector_ids = effector_ids; self.cond_object = bool(cond_object)
        self.net = EnsembleNet(n_members, width, depth, id_onehot=id_onehot, cond_mode=cond_mode, n_eff=len(effector_ids), k_local=k_local, n_obj=OBJ_DESC_DIM if cond_object else 0)
        self.obj = ObjectModel.from_spec(object_spec); self.edge = self.obj.size; self.no_contact = no_contact; self._obj_desc = None
        self.in_mu = torch.zeros(N_SCALAR); self.in_sd = torch.ones(N_SCALAR)
        self.set_object(self.obj)
        self.out_mu = torch.zeros(N_OUT); self.out_sd = torch.ones(N_OUT)
        if descriptors is None:
            geos = [EffectorGeometry(e) for e in effector_ids]
            descriptors = np.stack([g.descriptor() for g in geos]); curvatures = np.stack([g.curvature() for g in geos])
        self.desc = torch.as_tensor(np.asarray(descriptors), dtype=torch.float32)     # (E, N, 6) effector surface descriptors, TCP frame
        self.curv = torch.as_tensor(np.asarray(curvatures), dtype=torch.float32) if curvatures is not None else torch.zeros(self.desc.shape[:2])
        self.train_log = []
        self.tcp_mode = "kinematic"            # rollouts: "projected" = contact-constrained TCP (Phase 2.1); training path is unaffected

    # ------------------------------------------------------------------ object (Phase 2.7 cross-object conditioning)
    @staticmethod
    def object_descriptor(obj) -> torch.Tensor:
        """Fixed-size hull descriptor of the manipulated object (body frame): 8 support extremes / 0.1 m, half extents / 0.1 m, mass (kg),
        hull volume (litres). Read from the ObjectModel only; nothing names the object."""
        import numpy as _np
        ext = _np.asarray(obj.extremes, float).reshape(-1) / 0.1; half = _np.asarray(obj.half, float) / 0.1
        vol = float(obj.hull.volume) * 1e3 if hasattr(obj, "hull") else float(_np.prod(2 * _np.asarray(obj.half)))
        return torch.as_tensor(_np.concatenate([ext, half, [float(obj.mass), vol]]), dtype=torch.float32)

    def set_object(self, obj):
        """Use `obj` (ObjectModel) for the object-frame features, the signed distance and, when cond_object, the descriptor input."""
        self.obj = obj; self.edge = obj.size
        self._obj_desc = self.object_descriptor(obj).to(self.in_mu.device) if getattr(self, "cond_object", False) else None
        return self

    # ------------------------------------------------------------------ core
    def parameters(self):
        return list(self.net.parameters())

    @property
    def device(self):
        return self.in_mu.device

    def to(self, device):
        """Move the model (network, normalisers, descriptor tables) to a device; checkpoints are always written on the CPU."""
        self.net.to(device)
        for k in ("in_mu", "in_sd", "out_mu", "out_sd", "desc", "curv"):
            setattr(self, k, getattr(self, k).to(device))
        if self._obj_desc is not None:
            self._obj_desc = self._obj_desc.to(device)
        return self

    def train_mode(self, flag=True):
        self.net.train(flag)

    def ensure_effector(self, eid: str) -> int:
        """Index of effector `eid` in the descriptor table, appending its TCP-frame geometry descriptor when the checkpoint has never seen
        the id (grasp variants, new tools). Only valid without id one-hot inputs (cond_mode local / both / legacy)."""
        if eid in self.effector_ids:
            return self.effector_ids.index(eid)
        if self.id_onehot if hasattr(self, "id_onehot") else self.cfg.get("id_onehot", False) or self.cond_mode == "id":
            raise ValueError(f"effector {eid} unknown to an id-conditioned model")
        from opportunistic_play.envs.effectors import EffectorGeometry
        g = EffectorGeometry(eid); dev = self.desc.device
        self.desc = torch.cat([self.desc, torch.as_tensor(g.descriptor(), dtype=torch.float32, device=dev)[None]], 0)
        self.curv = torch.cat([self.curv, torch.as_tensor(g.curvature(), dtype=torch.float32, device=dev)[None]], 0)
        self.effector_ids = list(self.effector_ids) + [eid]
        return len(self.effector_ids) - 1

    def _prep(self, st, a):
        desc = self.desc[st["eff"]]; curv = self.curv[st["eff"]]
        scal, pts, aux = features(st, a, desc, self.obj)
        if self.no_contact:
            scal = scal.clone(); scal[:, TOK_SLICE] = 0.0
        extra = {}
        if self.cond_mode in ("local", "both"):
            # contact-centric: the K effector points nearest to the object (by signed distance), expressed relative to their projection on the
            # object surface (position offset, point normal, object surface normal, curvature, sdf) in the object frame
            from opportunistic_play.models.features import _surface_point_normal
            sdf = aux["sdf"]; K = min(self.k_local, sdf.shape[1]); idx = sdf.topk(K, dim=1, largest=False).indices           # (B,K)
            P = torch.gather(aux["P_c"], 1, idx[..., None].expand(-1, -1, 3)); Nn = torch.gather(pts[..., 3:6], 1, idx[..., None].expand(-1, -1, 3))
            B = P.shape[0]; flat = P.reshape(B * K, 3); sp, on = _surface_point_normal(self.obj, flat); sp = sp.reshape(B, K, 3); on = on.reshape(B, K, 3)
            cv = torch.gather(curv, 1, idx); sd = torch.gather(sdf, 1, idx)
            extra["local"] = torch.cat([(P - sp) / 0.02, Nn, on, cv[..., None], sd[..., None] / 0.02], -1)                        # (B,K,11)
        if self.cond_mode in ("global", "both"):
            extra["glob"] = torch.cat([desc, curv[..., None]], -1)                                                              # (B,N,7) TCP frame
        scal_n = ((scal - self.in_mu) / self.in_sd).clamp(-6.0, 6.0)
        if self._obj_desc is not None:
            scal_n = torch.cat([scal_n, self._obj_desc.to(scal_n.device)[None].expand(scal_n.shape[0], -1)], -1)
        return scal_n, pts, desc, extra

    def _denorm(self, y, hard=False):
        reg = y[..., :19] * self.out_sd[:19] + self.out_mu[:19]
        ob = OUT_BOUND.to(y.device); reg = torch.maximum(torch.minimum(reg, ob), -ob)     # physical bounds per 0.1 s tick
        # motion gate: a resting cube with no contact must stay exactly at rest (persistence), so the cube increments and twists
        # (dims 0:12) are scaled by sigmoid(gate logit); the TCP / jaw dims are not gated
        g = torch.sigmoid(y[..., 46:47])
        if hard:                                                                          # rollouts: a cube predicted not to move stays exactly still
            g = (g > 0.5).to(g.dtype)
        reg = torch.cat([reg[..., :12] * g, reg[..., 12:]], -1)
        return torch.cat([reg, y[..., 19:]], -1)

    def predict_members(self, st, a, hard=False):
        """Flat batch of size M*B (member-major: sample i belongs to member i // B). Returns y (M*B, N_OUT) and desc."""
        scal, pts, desc, ex = self._prep(st, a); MB = scal.shape[0]; B = MB // self.n_members; M = self.n_members
        y = self.net(scal.reshape(M, B, -1), pts.reshape(M, B, *pts.shape[1:]), st["eff"].reshape(M, B),
                     local=ex["local"].reshape(M, B, *ex["local"].shape[1:]) if "local" in ex else None, glob=ex["glob"].reshape(M, B, *ex["glob"].shape[1:]) if "glob" in ex else None)
        return self._denorm(y, hard).reshape(MB, -1), desc

    def predict_raw(self, st, a, member: int, hard=False):
        scal, pts, desc, ex = self._prep(st, a)
        y = self.net(scal[None], pts[None], st["eff"][None], idx=torch.tensor([member], device=scal.device), local=(ex["local"][None] if "local" in ex else None), glob=(ex["glob"][None] if "glob" in ex else None))[0]
        return self._denorm(y, hard), desc

    def step(self, st, a, member: int, hard_modes=True):
        """hard_modes=True is the rollout / evaluation path (hard motion gate, argmax modes); False is the differentiable training path."""
        y, desc = self.predict_raw(st, a, member, hard=hard_modes)
        return compose(st, a, y, desc, self.obj, hard_modes=hard_modes, tcp_mode=self.tcp_mode if hard_modes else "kinematic") + (y,)

    def step_members(self, st, a, hard_modes=True):
        """One step for a member-major flat batch (M*B)."""
        y, desc = self.predict_members(st, a, hard=hard_modes)
        return compose(st, a, y, desc, self.obj, hard_modes=hard_modes, tcp_mode=self.tcp_mode if hard_modes else "kinematic") + (y,)

    @torch.no_grad()
    def rollout(self, state: dict, actions: np.ndarray) -> dict:
        """Numpy API: state from features.state_from_measure, actions (K, H, 7). All members in one batch. Returns the member-mean
        cube trajectory, per-step ensemble disagreement (rad), robot-contact probability and predicted modes."""
        self.net.eval()
        dev = self.device
        A = torch.as_tensor(np.asarray(actions), dtype=torch.float32, device=dev); K, H, _ = A.shape; M = self.n_members
        st = expand(to_torch(state, dev), M * K)
        A_mb = A.repeat(M, 1, 1)                                                          # (M*K, H, 7) member-major
        cR = torch.zeros(M, K, H, 3, 3, device=dev); cp = torch.zeros(M, K, H, 3, device=dev); tp = torch.zeros(M, K, H, 3, device=dev); pr = torch.zeros(M, K, H, 3, 8, device=dev)
        for h in range(H):
            st, probs, _ = self.step_members(st, A_mb[:, h])
            cR[:, :, h] = st["cR"].reshape(M, K, 3, 3); cp[:, :, h] = st["cp"].reshape(M, K, 3); tp[:, :, h] = st["tp"].reshape(M, K, 3); pr[:, :, h] = probs.reshape(M, K, 3, 8)
        Rm = so3.mean_rotation(cR, 0)                                                     # (K,H,3,3)
        dis = so3.geodesic(cR, Rm[None].expand_as(cR)).mean(0)                             # (K,H)
        dis_p = (cp - cp.mean(0, keepdim=True)).norm(dim=-1).mean(0)
        pm = pr.mean(0)
        contact_prob = 1 - pm[..., 0, 0] - pm[..., 0, 6]
        n = lambda t: t.detach().cpu().numpy()
        return dict(cube_R=n(Rm), cube_p=n(cp.mean(0)), tcp_p=n(tp.mean(0)), disagreement=n(dis), disagreement_p=n(dis_p),
                    contact_prob=n(contact_prob), modes=n(pm.argmax(-1)), cube_R_members=n(cR), cube_p_members=n(cp))

    # ------------------------------------------------------------------ io
    def save(self, path):
        path = Path(path); path.mkdir(parents=True, exist_ok=True)
        c = lambda t: t.detach().cpu()
        torch.save(dict(cfg=self.cfg, net={k: c(v) for k, v in self.net.state_dict().items()}, in_mu=c(self.in_mu), in_sd=c(self.in_sd), out_mu=c(self.out_mu), out_sd=c(self.out_sd),
                        desc=c(self.desc), curv=c(self.curv), train_log=self.train_log), path / "ensemble.pt")
        (path / "config.json").write_text(json.dumps(self.cfg, indent=1))

    @classmethod
    def load(cls, path):
        d = torch.load(Path(path) / "ensemble.pt", weights_only=False)
        wm = cls(**d["cfg"], descriptors=d["desc"].numpy(), curvatures=d["curv"].numpy() if "curv" in d else None)
        wm.net.load_state_dict(d["net"])
        wm.in_mu, wm.in_sd, wm.out_mu, wm.out_sd = d["in_mu"], d["in_sd"], d["out_mu"], d["out_sd"]; wm.train_log = d.get("train_log", [])
        return wm


class PersistenceModel:
    """Baseline: the cube does not move (and the TCP realizes the command). Same rollout API."""

    def __init__(self, cube_edge=0.057):
        self.edge = cube_edge; self.n_members = 1

    def rollout(self, state, actions):
        from opportunistic_play.envs.robot_controller import POS_STEP
        A = np.asarray(actions); K, H, _ = A.shape
        cR = np.repeat(np.repeat(state["cR"][None, None], K, 0), H, 1); cp = np.repeat(np.repeat(state["cp"][None, None], K, 0), H, 1)
        tp = np.cumsum(np.clip(A[..., :3], -1, 1) * POS_STEP, 1) + state["tp"]
        return dict(cube_R=cR, cube_p=cp, tcp_p=tp, disagreement=np.zeros((K, H)), disagreement_p=np.zeros((K, H)), contact_prob=np.zeros((K, H)),
                    modes=np.zeros((K, H, 3), int))
