"""Phase 5 fresh ensemble MLP (PLAN_5 §4.2): the primary same-data architecture baseline. Direct fixed-horizon regression: every member maps the
flattened scalar context (ctx5, 4 history tokens, approach, 20 action tokens = 32 + 272 + 9 + 340 = 653) to the 20 x 81 future tokens of
chunks5 (object displacement / rotation / twist, TCP, contact tokens, support, flags, time), MSE with the Phase 4.1 pose weighting (object
displacement and rotation x 2). Members differ by initialisation and by bootstrap re-weighting of the training sampler (seeded); their
predictions play the role of the DiT's samples in the evaluation (mean rotation, spread, ranking). Parameter count is reported next to the DiT's.
"""
from __future__ import annotations

import torch
import torch.nn as nn

from opportunistic_play.phase5.chunks5 import DIMS5
from opportunistic_play.phase41.chunks41 import N41, N_HIST

D_IN = DIMS5["ctx"] + N_HIST * DIMS5["hist"] + DIMS5["appr"] + N41 * DIMS5["act"]; D_OUT = N41 * DIMS5["fut"]


class Member(nn.Module):
    def __init__(self, h=512, depth=3):
        super().__init__(); L = [nn.Linear(D_IN, h), nn.SiLU()]
        for _ in range(depth - 1):
            L += [nn.Linear(h, h), nn.SiLU()]
        self.net = nn.Sequential(*L, nn.Linear(h, D_OUT))

    def forward(self, x):
        return self.net(x)


class Ens5(nn.Module):
    def __init__(self, n_members=5, h=512, depth=3):
        super().__init__(); self.cfg = dict(n_members=n_members, h=h, depth=depth, kind="ens5"); self.members = nn.ModuleList([Member(h, depth) for _ in range(n_members)])

    def n_params(self):
        return sum(p.numel() for p in self.parameters())

    @staticmethod
    def flat(tok):
        B = tok["ctx"].shape[0]; appr = tok["appr"].reshape(B, -1); return torch.cat([tok["ctx"], tok["hist"].reshape(B, -1), appr, tok["act"].reshape(B, -1)], -1)

    def forward(self, tok):
        """(M, B, 20, 81) predictions of all members."""
        x = self.flat(tok); B = x.shape[0]; return torch.stack([m(x).reshape(B, N41, DIMS5["fut"]) for m in self.members])

    def loss(self, tok, w_fut_pose=2.0, member_weights=None):
        """Per-member MSE against tok['fut'] (B, 20, 81); member_weights (M, B) bootstrap weights (1 = ordinary)."""
        P = self.forward(tok); y = tok["fut"][None]; w = torch.ones(DIMS5["fut"], device=P.device); w[:9] = w_fut_pose; l = ((P - y) ** 2 * w).mean((2, 3))                                    # (M, B)
        if member_weights is not None:
            l = l * member_weights
        return l.mean(), dict(fut=float(l.mean()))


def save(model, path, extra=None):
    import os
    from pathlib import Path
    path = Path(path); path.mkdir(parents=True, exist_ok=True); tmp = path / "ens.pt.tmp"; torch.save(dict(cfg=model.cfg, net={k: v.cpu() for k, v in model.state_dict().items()}, extra=extra or {}), tmp); os.replace(tmp, path / "ens.pt")


def load(path, dev="cpu"):
    from pathlib import Path
    d = torch.load(Path(path) / "ens.pt", map_location="cpu", weights_only=False); c = d["cfg"]; m = Ens5(c["n_members"], c["h"], c["depth"]); m.load_state_dict(d["net"]); m.to(dev).eval(); m.extra = d.get("extra", {}); return m
