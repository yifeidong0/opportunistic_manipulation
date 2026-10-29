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
    def __init__(self, M=5, width=256, depth=3, pt_width=64, n_eff=3, id_onehot=False):
        super().__init__()
        self.M, self.id_onehot, self.n_eff = M, id_onehot, n_eff
        self.pt1 = BLinear(M, 7, pt_width); self.pt2 = BLinear(M, pt_width, pt_width)
        n_in = N_SCALAR + pt_width + (n_eff if id_onehot else 0)
        dims = [n_in] + [width] * depth + [N_OUT]
        self.layers = nn.ModuleList([BLinear(M, a, b) for a, b in zip(dims[:-1], dims[1:])])

    def forward(self, scal, pts, eff, idx=None):
        """scal (m, B, N_SCALAR), pts (m, B, N, 7), eff (m, B) -> (m, B, N_OUT); idx selects members (default all M)."""
        m, B, N, _ = pts.shape
        z = torch.nn.functional.silu(self.pt1(pts.reshape(m, B * N, 7), idx))
        z = torch.nn.functional.silu(self.pt2(z, idx)).reshape(m, B, N, -1).max(2).values
        x = [scal, z]
        if self.id_onehot:
            x.append(torch.nn.functional.one_hot(eff, self.n_eff).to(scal.dtype))
        h = torch.cat(x, -1)
        for i, layer in enumerate(self.layers):
            h = layer(h, idx)
            if i < len(self.layers) - 1:
                h = torch.nn.functional.silu(h)
        return h


class EnsembleWorldModel:
    def __init__(self, n_members=5, width=256, depth=3, no_contact=False, id_onehot=False, cube_edge=0.057, seed=0, descriptors=None, object_spec=None):
        from opportunistic_play.objects import ObjectModel
        torch.manual_seed(seed)
        object_spec = object_spec or dict(kind="box", size=[cube_edge] * 3)
        self.cfg = dict(n_members=n_members, width=width, depth=depth, no_contact=no_contact, id_onehot=id_onehot, cube_edge=cube_edge, seed=seed, object_spec=object_spec)
        self.n_members = n_members
        self.net = EnsembleNet(n_members, width, depth, id_onehot=id_onehot)
        self.obj = ObjectModel.from_spec(object_spec); self.edge = self.obj.size; self.no_contact = no_contact
        self.in_mu = torch.zeros(N_SCALAR); self.in_sd = torch.ones(N_SCALAR)
        self.out_mu = torch.zeros(N_OUT); self.out_sd = torch.ones(N_OUT)
        if descriptors is None:
            descriptors = np.stack([EffectorGeometry(e).descriptor() for e in EFFECTOR_IDS])
        self.desc = torch.as_tensor(np.asarray(descriptors), dtype=torch.float32)     # (E, N, 6) effector surface descriptors, TCP frame
        self.train_log = []

    # ------------------------------------------------------------------ core
    def parameters(self):
        return list(self.net.parameters())

    def train_mode(self, flag=True):
        self.net.train(flag)

    def _prep(self, st, a):
        desc = self.desc[st["eff"]]
        scal, pts, _ = features(st, a, desc, self.obj)
        if self.no_contact:
            scal = scal.clone(); scal[:, TOK_SLICE] = 0.0
        return ((scal - self.in_mu) / self.in_sd).clamp(-6.0, 6.0), pts, desc

    def _denorm(self, y, hard=False):
        reg = y[..., :19] * self.out_sd[:19] + self.out_mu[:19]
        reg = torch.maximum(torch.minimum(reg, OUT_BOUND), -OUT_BOUND)                    # physical bounds per 0.1 s tick
        # motion gate: a resting cube with no contact must stay exactly at rest (persistence), so the cube increments and twists
        # (dims 0:12) are scaled by sigmoid(gate logit); the TCP / jaw dims are not gated
        g = torch.sigmoid(y[..., 46:47])
        if hard:                                                                          # rollouts: a cube predicted not to move stays exactly still
            g = (g > 0.5).to(g.dtype)
        reg = torch.cat([reg[..., :12] * g, reg[..., 12:]], -1)
        return torch.cat([reg, y[..., 19:]], -1)

    def predict_members(self, st, a, hard=False):
        """Flat batch of size M*B (member-major: sample i belongs to member i // B). Returns y (M*B, N_OUT) and desc."""
        scal, pts, desc = self._prep(st, a); MB = scal.shape[0]; B = MB // self.n_members
        y = self.net(scal.reshape(self.n_members, B, -1), pts.reshape(self.n_members, B, *pts.shape[1:]), st["eff"].reshape(self.n_members, B))
        return self._denorm(y, hard).reshape(MB, -1), desc

    def predict_raw(self, st, a, member: int, hard=False):
        scal, pts, desc = self._prep(st, a)
        y = self.net(scal[None], pts[None], st["eff"][None], idx=torch.tensor([member]))[0]
        return self._denorm(y, hard), desc

    def step(self, st, a, member: int, hard_modes=True):
        """hard_modes=True is the rollout / evaluation path (hard motion gate, argmax modes); False is the differentiable training path."""
        y, desc = self.predict_raw(st, a, member, hard=hard_modes)
        return compose(st, a, y, desc, self.obj, hard_modes=hard_modes) + (y,)

    def step_members(self, st, a, hard_modes=True):
        """One step for a member-major flat batch (M*B)."""
        y, desc = self.predict_members(st, a, hard=hard_modes)
        return compose(st, a, y, desc, self.obj, hard_modes=hard_modes) + (y,)

    @torch.no_grad()
    def rollout(self, state: dict, actions: np.ndarray) -> dict:
        """Numpy API: state from features.state_from_measure, actions (K, H, 7). All members in one batch. Returns the member-mean
        cube trajectory, per-step ensemble disagreement (rad), robot-contact probability and predicted modes."""
        self.net.eval()
        A = torch.as_tensor(np.asarray(actions), dtype=torch.float32); K, H, _ = A.shape; M = self.n_members
        st = expand(to_torch(state), M * K)
        A_mb = A.repeat(M, 1, 1)                                                          # (M*K, H, 7) member-major
        cR = torch.zeros(M, K, H, 3, 3); cp = torch.zeros(M, K, H, 3); tp = torch.zeros(M, K, H, 3); pr = torch.zeros(M, K, H, 3, 8)
        for h in range(H):
            st, probs, _ = self.step_members(st, A_mb[:, h])
            cR[:, :, h] = st["cR"].reshape(M, K, 3, 3); cp[:, :, h] = st["cp"].reshape(M, K, 3); tp[:, :, h] = st["tp"].reshape(M, K, 3); pr[:, :, h] = probs.reshape(M, K, 3, 8)
        Rm = so3.mean_rotation(cR, 0)                                                     # (K,H,3,3)
        dis = so3.geodesic(cR, Rm[None].expand_as(cR)).mean(0)                             # (K,H)
        dis_p = (cp - cp.mean(0, keepdim=True)).norm(dim=-1).mean(0)
        pm = pr.mean(0)
        contact_prob = 1 - pm[..., 0, 0] - pm[..., 0, 6]
        return dict(cube_R=Rm.numpy(), cube_p=cp.mean(0).numpy(), tcp_p=tp.mean(0).numpy(), disagreement=dis.numpy(), disagreement_p=dis_p.numpy(),
                    contact_prob=contact_prob.numpy(), modes=pm.argmax(-1).numpy(), cube_R_members=cR.numpy(), cube_p_members=cp.numpy())

    # ------------------------------------------------------------------ io
    def save(self, path):
        path = Path(path); path.mkdir(parents=True, exist_ok=True)
        torch.save(dict(cfg=self.cfg, net=self.net.state_dict(), in_mu=self.in_mu, in_sd=self.in_sd, out_mu=self.out_mu, out_sd=self.out_sd, desc=self.desc,
                        train_log=self.train_log), path / "ensemble.pt")
        (path / "config.json").write_text(json.dumps(self.cfg, indent=1))

    @classmethod
    def load(cls, path):
        d = torch.load(Path(path) / "ensemble.pt", weights_only=False)
        wm = cls(**d["cfg"], descriptors=d["desc"].numpy())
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
