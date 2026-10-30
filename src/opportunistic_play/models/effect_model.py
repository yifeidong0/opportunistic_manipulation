"""Skill-effect model (Phase 2.2, after Liang et al. 2022 'skill effect models' and the Phase 2.1 effect-recall diagnosis): an ensemble
regressor from the object-centric parameters of a generic contact primitive, gravity in the object frame and the effector shape to the
MEASURED terminal effect (rotation vector and translation in the start body frame) and event probabilities (object moved, resting-face
change, fixture contact, unsafe force, completed). Trained on effect-library records of all effectors; the ensemble spread is the
exploration signal (disagreement) and the planner's uncertainty. Replaces the kNN of the library when fitted; falls back to kNN otherwise."""
from __future__ import annotations

import numpy as np
import torch
import torch.nn as nn

FLAGS = ("move", "flip", "env", "unsafe", "complete")
UNSAFE_N = 60.0


class _Member(nn.Module):
    def __init__(self, n_in, width, n_out):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(n_in, width), nn.SiLU(), nn.Linear(width, width), nn.SiLU(), nn.Linear(width, n_out))

    def forward(self, x):
        return self.net(x)


class EffectModel:
    def __init__(self, n_in: int, n_members: int = 5, width: int = 128, seed: int = 0):
        torch.manual_seed(seed)
        self.n_in, self.M, self.width = n_in, n_members, width
        self.members = nn.ModuleList([_Member(n_in, width, 6 + len(FLAGS)) for _ in range(n_members)])
        self.x_mu = torch.zeros(n_in); self.x_sd = torch.ones(n_in); self.y_sd = torch.ones(6); self.n_train = 0

    @staticmethod
    def targets(records) -> tuple[np.ndarray, np.ndarray]:
        Y = []; F = []
        for r in records:
            e = r["effect"]; rv = np.asarray(e["axis_b"], float) * float(e["ang"]); dp = np.asarray(e["dp_b"], float)
            moved = float(e["ang"] > np.radians(5) or np.linalg.norm(dp) > 0.01)
            Y.append(np.concatenate([rv, dp])); F.append([moved, float(e["flip"]), float(e["env"]), float(e.get("force", 0.0) > UNSAFE_N), float(e.get("status") == "completed")])
        return np.asarray(Y, np.float32), np.asarray(F, np.float32)

    def fit(self, X: np.ndarray, Y: np.ndarray, F: np.ndarray, steps: int = 800, lr: float = 2e-3, batch: int = 256, seed: int = 0, verbose=False):
        rng = np.random.default_rng(seed); X = torch.as_tensor(X, dtype=torch.float32); Y = torch.as_tensor(Y); F = torch.as_tensor(F)
        self.x_mu = X.mean(0); self.x_sd = X.std(0).clamp_min(1e-3); self.y_sd = Y.std(0).clamp_min(1e-3); N = len(X); self.n_train = int(N)
        Xn = (X - self.x_mu) / self.x_sd; Yn = Y / self.y_sd
        opt = torch.optim.Adam(self.members.parameters(), lr=lr); sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps)
        boots = [torch.as_tensor(rng.integers(0, N, N)) for _ in range(self.M)]           # bootstrap sample per member
        for it in range(steps):
            opt.zero_grad(); L = 0.0
            for m, net in enumerate(self.members):
                i = boots[m][torch.as_tensor(rng.integers(0, N, min(batch, N)))]
                out = net(Xn[i]); reg = out[:, :6]; lg = out[:, 6:]
                moved = F[i, 0:1]
                l_reg = (torch.nn.functional.smooth_l1_loss(reg, Yn[i], reduction="none") * (0.3 + 0.7 * moved)).mean()   # effects of non-moving records are ~0: lower weight
                l_cls = torch.nn.functional.binary_cross_entropy_with_logits(lg, F[i])
                L = L + l_reg + l_cls
            L.backward(); opt.step(); sched.step()
            if verbose and it % 200 == 0:
                print(f"  effect model it {it} loss {float(L) / self.M:.3f}", flush=True)
        return self

    @torch.no_grad()
    def predict(self, X: np.ndarray) -> dict:
        """X (B, n_in) -> member-mean effect and probabilities, plus ensemble disagreement (std of the rotation vector, rad)."""
        Xn = (torch.as_tensor(np.asarray(X, np.float32)) - self.x_mu) / self.x_sd
        outs = torch.stack([net(Xn) for net in self.members])                              # (M,B,11)
        reg = outs[..., :6] * self.y_sd; pr = torch.sigmoid(outs[..., 6:])
        rv = reg[..., :3].mean(0); dp = reg[..., 3:6].mean(0); dis = reg[..., :3].std(0).norm(dim=-1)
        p = pr.mean(0)
        return dict(rotvec_b=rv.numpy(), dp_b=dp.numpy(), disagreement=dis.numpy(), **{f"p_{k}": p[:, j].numpy() for j, k in enumerate(FLAGS)})

    def state(self) -> dict:
        return dict(n_in=self.n_in, M=self.M, width=self.width, members=self.members.state_dict(), x_mu=self.x_mu, x_sd=self.x_sd, y_sd=self.y_sd, n_train=self.n_train)

    @classmethod
    def from_state(cls, d: dict) -> "EffectModel":
        em = cls(d["n_in"], d["M"], d["width"]); em.members.load_state_dict(d["members"]); em.x_mu, em.x_sd, em.y_sd, em.n_train = d["x_mu"], d["x_sd"], d["y_sd"], d.get("n_train", 0)
        return em
