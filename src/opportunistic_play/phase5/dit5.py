"""Phase 5 prediction-only DiT on the scalar chunks (PLAN_5 §4.2): the Phase 4.1 DiT blocks (dit41: typed tokens, adaLN-Zero, QK-normalised
attention, epsilon prediction, DDIM) over the chunks5 layout ctx5 | hist x4 | appr | act x20 | fut x20 — no point sets, no pair tokens, no
grasp / fixture tokens, no mode heads (mode conditioning is a later diagnostic, 5.24). Future-only denoising; no action or goal tokens."""
from __future__ import annotations

import math

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as Fn

from opportunistic_play.phase312.dit312 import sinusoid, KNOWN, NOISED, ABSENT
from opportunistic_play.phase41.dit41 import Block41
from opportunistic_play.phase5.chunks5 import DIMS5
from opportunistic_play.phase41.chunks41 import N41, N_HIST

LAYOUT5 = [("ctx", 1), ("hist", N_HIST), ("appr", 1), ("act", N41), ("fut", N41)]; N_TOK5 = sum(n for _, n in LAYOUT5); SLOT5 = {}; _s = 0
for _n, _k in LAYOUT5:
    SLOT5[_n] = (_s, _s + _k); _s += _k
DEFAULT5 = dict(h=256, depth=8, heads=4, T=100, kind="dit5", pred="eps")                       # pred: eps (noise) | x0 (clean future tokens), PLAN_5 5.23


class DiT5(nn.Module):
    def __init__(self, **kw):
        super().__init__(); cfg = dict(DEFAULT5, **kw); self.cfg = cfg; h = cfg["h"]; self.h = h; self.T = cfg["T"]; self.N = N_TOK5; self.slot = SLOT5
        self.register_buffer("type_ids", torch.tensor([i for i, (_, k) in enumerate(LAYOUT5) for _ in range(k)]))
        self.enc = nn.ModuleDict({k: nn.Linear(DIMS5[k], h) for k, _ in LAYOUT5}); self.type_emb = nn.Embedding(len(LAYOUT5), h); self.pos = nn.Parameter(torch.zeros(self.N, h)); self.flag = nn.Embedding(3, h)
        self.temb = nn.Sequential(nn.Linear(128, h), nn.SiLU(), nn.Linear(h, h)); self.blocks = nn.ModuleList([Block41(h, cfg["heads"], qknorm=True) for _ in range(cfg["depth"])])
        self.nf = nn.LayerNorm(h, elementwise_affine=False); self.ada_f = nn.Linear(h, 2 * h); nn.init.zeros_(self.ada_f.weight); nn.init.zeros_(self.ada_f.bias); self.head = nn.Linear(h, DIMS5["fut"]); nn.init.zeros_(self.head.weight); nn.init.zeros_(self.head.bias); nn.init.normal_(self.pos, std=0.02)
        s_ = torch.linspace(0, 1, self.T + 1); ab = torch.cos((s_ + 0.008) / 1.008 * math.pi / 2) ** 2; self.register_buffer("abar", (ab / ab[0]).clamp_min(1e-3))

    def n_params(self):
        return sum(p.numel() for p in self.parameters())

    def forward(self, tok, flags, t):
        parts = []
        for name, n in LAYOUT5:
            z = self.enc[name](tok[name]); parts.append(z if z.dim() == 3 else z[:, None])
        x = torch.cat(parts, 1); x = x * (flags != ABSENT)[..., None].to(x.dtype); x = x + self.type_emb(self.type_ids)[None] + self.pos[None] + self.flag(flags); c = self.temb(sinusoid(t, T=self.T))
        for b in self.blocks:
            x = b(x, c)
        s, sc = self.ada_f(Fn.silu(c))[:, None].chunk(2, -1); x = self.nf(x) * (1 + sc) + s; a, b_ = self.slot["fut"]; return dict(fut=self.head(x[:, a:b_]))


def make_flags5(B, hist_ok, dev):
    f = torch.full((B, N_TOK5), KNOWN, dtype=torch.long, device=dev); a, b = SLOT5["hist"]; f[:, a:b] = torch.where(hist_ok > 0, KNOWN, ABSENT); a, b = SLOT5["fut"]; f[:, a:b] = NOISED; return f


def prepare5(tok, dev):
    tok = dict(tok)
    if tok["appr"].dim() == 2:
        tok["appr"] = tok["appr"][:, None]
    if tok.get("fut") is None:
        tok["fut"] = torch.zeros(tok["ctx"].shape[0], N41, DIMS5["fut"], device=dev)
    return tok


def diffusion_loss5(model, tok, flags, gen=None, w_fut_pose=2.0):
    B = tok["ctx"].shape[0]; dev = tok["ctx"].device; t = torch.randint(0, model.T, (B,), device=dev, generator=gen); ab = model.abar[t][:, None, None]; inp = dict(tok)
    e = torch.randn(tok["fut"].shape, device=dev, generator=gen); inp["fut"] = ab.sqrt() * tok["fut"] + (1 - ab).sqrt() * e; out = model(inp, flags, t); w = torch.ones(DIMS5["fut"], device=dev); w[:9] = w_fut_pose
    target = e if model.cfg.get("pred", "eps") == "eps" else tok["fut"]; L = ((out["fut"].float() - target) ** 2 * w).mean(); return L, dict(fut=float(L))


@torch.no_grad()
def sample5(model, tok, flags, n=1, steps=10, gen=None, clamp=6.0):
    B = tok["ctx"].shape[0]; dev = tok["ctx"].device; ts = torch.linspace(model.T - 1, 0, steps).round().long().to(dev); out = []
    for _ in range(n):
        x = torch.randn(tok["fut"].shape, device=dev, generator=gen)
        for i, t in enumerate(ts):
            ab = model.abar[t]; inp = dict(tok); inp["fut"] = x; o = model(inp, flags, t.expand(B)); ab2 = model.abar[ts[i + 1]] if i + 1 < len(ts) else torch.tensor(1.0, device=dev); y = o["fut"].float()
            if model.cfg.get("pred", "eps") == "eps":
                e = y; x0 = ((x - (1 - ab).sqrt() * e) / ab.sqrt()).clamp(-clamp, clamp)
            else:
                x0 = y.clamp(-clamp, clamp); e = (x - ab.sqrt() * x0) / (1 - ab).sqrt().clamp_min(1e-4)
            x = ab2.sqrt() * x0 + (1 - ab2).sqrt() * e
        out.append(x)
    return torch.stack(out)


def save(model, ema, path, extra=None):
    import os
    from pathlib import Path
    path = Path(path); path.mkdir(parents=True, exist_ok=True); tmp = path / "dit.pt.tmp"; torch.save(dict(cfg=model.cfg, net={k: v.cpu() for k, v in model.state_dict().items()}, ema=({k: v.cpu() for k, v in ema.state_dict().items()} if ema is not None else None), extra=extra or {}), tmp); os.replace(tmp, path / "dit.pt")


def load(path, dev="cpu", use_ema=True):
    from pathlib import Path
    d = torch.load(Path(path) / "dit.pt", map_location="cpu", weights_only=False); m = DiT5(**{k: v for k, v in d["cfg"].items() if k != "kind"}); m.load_state_dict(d["ema"] if (use_ema and d.get("ema") is not None) else d["net"]); m.to(dev).eval(); m.extra = d.get("extra", {}); return m
