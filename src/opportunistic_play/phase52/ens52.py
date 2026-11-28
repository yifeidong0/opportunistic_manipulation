"""Phase 5.2 ensemble MLP (CLAUDE_INSTRUCTIONS_52 §9.3): the Phase 5 ensemble recipe (ens5: direct fixed-horizon regression of the 20 x 81 future
tokens from the flattened scalar context, per-member bootstrap re-weighting, pose-weighted MSE) with (a) the 20-dim route / action descriptor
of chunks52 appended to the input (653 + 20 = 673) and (b) configurable width / depth for the capacity screen (small ≈ w128 d3, medium w256 d3,
Phase 5 reference w512 d3). Members differ by initialisation and bootstrap weights; their predictions give the mean prediction, the spread and
the same-start ranking. `n_params` reports the total; per-member count = total / n_members."""
from __future__ import annotations

import torch
import torch.nn as nn

from opportunistic_play.phase5.chunks5 import DIMS5
from opportunistic_play.phase41.chunks41 import N41, N_HIST
from opportunistic_play.phase52.chunks52 import D_DESC

D_IN = DIMS5["ctx"] + N_HIST * DIMS5["hist"] + DIMS5["appr"] + N41 * DIMS5["act"] + D_DESC; D_OUT = N41 * DIMS5["fut"]


class Member(nn.Module):
    def __init__(self, h=256, depth=3):
        super().__init__(); L = [nn.Linear(D_IN, h), nn.SiLU()]
        for _ in range(depth - 1):
            L += [nn.Linear(h, h), nn.SiLU()]
        self.net = nn.Sequential(*L, nn.Linear(h, D_OUT))

    def forward(self, x):
        return self.net(x)


class Ens52(nn.Module):
    def __init__(self, n_members=5, h=256, depth=3, use_desc=True):
        super().__init__(); self.cfg = dict(n_members=n_members, h=h, depth=depth, kind="ens52", use_desc=use_desc); self.members = nn.ModuleList([Member(h, depth) for _ in range(n_members)])

    def n_params(self):
        return sum(p.numel() for p in self.parameters())

    def flat(self, tok):
        B = tok["ctx"].shape[0]; desc = tok["desc"] if (self.cfg.get("use_desc", True) and tok.get("desc") is not None) else torch.zeros(B, D_DESC, device=tok["ctx"].device)
        return torch.cat([tok["ctx"], tok["hist"].reshape(B, -1), tok["appr"].reshape(B, -1), tok["act"].reshape(B, -1), desc], -1)

    def forward(self, tok):
        """(M, B, 20, 81) predictions of all members."""
        x = self.flat(tok); B = x.shape[0]; return torch.stack([m(x).reshape(B, N41, DIMS5["fut"]) for m in self.members])

    def loss(self, tok, w_fut_pose=2.0, member_weights=None):
        """Per-member pose-weighted MSE against tok['fut'] (B, 20, 81); returns the mean and the parts (object pose 0:9, twist 9:15, TCP 15:24, contact tokens 24:75, support 75:78, flags/time 78:81)."""
        P = self.forward(tok); y = tok["fut"][None]; w = torch.ones(DIMS5["fut"], device=P.device); w[:9] = w_fut_pose; se = (P - y) ** 2; l = (se * w).mean((2, 3))
        if member_weights is not None:
            l = l * member_weights
        parts = dict(pose=float(se[..., :9].mean()), twist=float(se[..., 9:15].mean()), tcp=float(se[..., 15:24].mean()), contact=float(se[..., 24:75].mean()), support=float(se[..., 75:78].mean()), flags=float(se[..., 78:81].mean())); return l.mean(), dict(fut=float(l.mean()), **parts)


def save(model, path, extra=None, name="ens.pt"):
    import os
    from pathlib import Path
    path = Path(path); path.mkdir(parents=True, exist_ok=True); tmp = path / (name + ".tmp"); torch.save(dict(cfg=model.cfg, net={k: v.cpu() for k, v in model.state_dict().items()}, extra=extra or {}), tmp); os.replace(tmp, path / name)


def load(path, dev="cpu", name="ens.pt"):
    from pathlib import Path
    p = Path(path); f = p / name if p.is_dir() else p; d = torch.load(f, map_location="cpu", weights_only=False); c = d["cfg"]; m = Ens52(c["n_members"], c["h"], c["depth"], c.get("use_desc", True)); m.load_state_dict(d["net"]); m.to(dev).eval(); m.extra = d.get("extra", {}); return m
