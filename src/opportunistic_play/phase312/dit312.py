"""Phase 3.12 interaction DiT: one Transformer over the typed token sequence of chunks312, trained by denoising different token subsets.

Sequence (47 tokens): ctx | obj toolshape tool pair sup fixset (pooled point sets) | 16 pair-relation tokens | 4 history | approach | 8 action
anchors | 8 future anchors | goal | grasp | fixture. Every token carries a type embedding, a slot (position) embedding and a flag embedding
(KNOWN / NOISED / ABSENT); the value of an ABSENT token is zeroed. The diffusion step conditions every block through adaLN-Zero (DiT).
Diffusable groups: approach, action, future, grasp, fixture. Masks (PLAN_312 §5.2):
  future  : future tokens noised; goal absent                                         (stochastic world model; DiT-MPC)
  action  : approach + action + future noised; goal known (hindsight end pose with position / orientation flags);
            TCP-pose-dependent geometry absent (tool, pair, relation tokens; TCP scalars zeroed)            (direct planner; DiT-Plan)
  config  : grasp + fixture noised, conditioned on the observed transition; tool-in-hand- and fixture-dependent geometry absent
epsilon-prediction, cosine abar (T = 100), DDIM sampling. `det=True` gives the parameter-matched deterministic Transformer: the same network
reads zeros at the unknown tokens (flag NOISED, step 0) and its heads regress the clean values (MSE); `sample` then returns one prediction.
"""
from __future__ import annotations

import math

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as Fn

from opportunistic_play.phase312.chunks312 import DIMS, SETS, N_ANCH, N_HIST, SCAL_TCP, SCAL_FIX, SCAL_GT

LAYOUT = [("ctx", 1), ("obj", 1), ("toolshape", 1), ("tool", 1), ("pair", 1), ("sup", 1), ("fixset", 1), ("rel", 16), ("hist", N_HIST), ("appr", 1), ("act", N_ANCH), ("fut", N_ANCH), ("goal", 1), ("grasp", 1), ("fix", 1)]
TYPES = [n for n, _ in LAYOUT]; N_TOK = sum(n for _, n in LAYOUT)
SLOT = {}; _s = 0
for _n, _k in LAYOUT:
    SLOT[_n] = (_s, _s + _k); _s += _k
TYPE_IDS = torch.tensor([i for i, (_, k) in enumerate(LAYOUT) for _ in range(k)])
DIFF = ("appr", "act", "fut", "grasp", "fix")
KNOWN, NOISED, ABSENT = 0, 1, 2
MASKS = ("future", "action", "config")
ABSENT_SETS = dict(future=(), action=("tool", "pair", "rel"), config=("toolshape", "tool", "pair", "rel", "fixset"))
NOISED_GROUPS = dict(future=("fut",), action=("appr", "act", "fut"), config=("grasp", "fix"))
CTX_ZERO = dict(future=[], action=SCAL_TCP, config=SCAL_TCP + SCAL_FIX + SCAL_GT)


def sinusoid(t, d=128, T=100):
    f = torch.exp(torch.arange(d // 2, device=t.device) * (-math.log(1e4) / (d // 2))); a = t.float()[:, None] / T * 1000 * f[None]
    return torch.cat([torch.sin(a), torch.cos(a)], -1)


class PointEnc1(nn.Module):
    """The frozen L1's point-set encoder shape (two layers, max + mean pooling) with its own weights, projected to the hidden width."""

    def __init__(self, d_in, pw, h):
        super().__init__(); self.l1 = nn.Linear(d_in, pw); self.l2 = nn.Linear(pw, pw); self.out = nn.Linear(2 * pw, h)

    def forward(self, x):
        z = Fn.silu(self.l2(Fn.silu(self.l1(x)))); return self.out(torch.cat([z.max(1).values, z.mean(1)], -1))


class Block(nn.Module):
    def __init__(self, h, heads):
        super().__init__(); self.n1 = nn.LayerNorm(h, elementwise_affine=False); self.attn = nn.MultiheadAttention(h, heads, batch_first=True); self.n2 = nn.LayerNorm(h, elementwise_affine=False)
        self.mlp = nn.Sequential(nn.Linear(h, 4 * h), nn.GELU(approximate="tanh"), nn.Linear(4 * h, h)); self.ada = nn.Linear(h, 6 * h); nn.init.zeros_(self.ada.weight); nn.init.zeros_(self.ada.bias)

    def forward(self, x, c):
        s1, sc1, g1, s2, sc2, g2 = self.ada(Fn.silu(c))[:, None].chunk(6, -1)
        y = self.n1(x) * (1 + sc1) + s1; x = x + g1 * self.attn(y, y, y, need_weights=False)[0]
        y = self.n2(x) * (1 + sc2) + s2; return x + g2 * self.mlp(y)


class DiT312(nn.Module):
    def __init__(self, h=256, depth=8, heads=4, pw=64, det=False, T=100):
        super().__init__(); self.h = h; self.det = det; self.T = T; self.cfg = dict(h=h, depth=depth, heads=heads, pw=pw, det=det, T=T)
        self.enc = nn.ModuleDict({k: nn.Linear(DIMS[k], h) for k in DIMS}); self.penc = nn.ModuleDict({k: PointEnc1(SETS[k], pw, h) for k in SETS})
        self.type_emb = nn.Embedding(len(TYPES), h); self.pos = nn.Parameter(torch.zeros(N_TOK, h)); self.flag = nn.Embedding(3, h)
        self.temb = nn.Sequential(nn.Linear(128, h), nn.SiLU(), nn.Linear(h, h)); self.blocks = nn.ModuleList([Block(h, heads) for _ in range(depth)])
        self.nf = nn.LayerNorm(h, elementwise_affine=False); self.ada_f = nn.Linear(h, 2 * h); nn.init.zeros_(self.ada_f.weight); nn.init.zeros_(self.ada_f.bias)
        self.head = nn.ModuleDict({k: nn.Linear(h, DIMS[k]) for k in DIFF})
        for k in DIFF:
            nn.init.zeros_(self.head[k].weight); nn.init.zeros_(self.head[k].bias)
        nn.init.normal_(self.pos, std=0.02)
        s_ = torch.linspace(0, 1, T + 1); ab = torch.cos((s_ + 0.008) / 1.008 * math.pi / 2) ** 2; self.register_buffer("abar", (ab / ab[0]).clamp_min(1e-3))

    def n_params(self):
        return sum(p.numel() for p in self.parameters())

    def embed(self, tok, flags):
        parts = []
        for name, n in LAYOUT:
            z = self.penc[name](tok["sets"][name])[:, None] if name in SETS else self.enc[name](tok[name])
            parts.append(z if z.dim() == 3 else z[:, None])
        x = torch.cat(parts, 1); x = x * (flags != ABSENT)[..., None].to(x.dtype)
        return x + self.type_emb(TYPE_IDS.to(x.device))[None] + self.pos[None] + self.flag(flags)

    def forward(self, tok, flags, t):
        c = self.temb(sinusoid(t, T=self.T)); x = self.embed(tok, flags)
        for b in self.blocks:
            x = b(x, c)
        s, sc = self.ada_f(Fn.silu(c))[:, None].chunk(2, -1); x = self.nf(x) * (1 + sc) + s
        return {k: self.head[k](x[:, SLOT[k][0]:SLOT[k][1]]) for k in DIFF}


# ---------------------------------------------------------------- masks, noising, loss, sampling
def make_flags(B, mask, hist_ok, dev, goal_present=None):
    """(B, 47) flags for one mask kind. hist_ok (B, 4) marks available history tokens; goal_present (B,) overrides the goal flag."""
    f = torch.full((B, N_TOK), KNOWN, dtype=torch.long, device=dev)
    for name in ABSENT_SETS[mask]:
        f[:, SLOT[name][0]:SLOT[name][1]] = ABSENT
    for name in NOISED_GROUPS[mask]:
        f[:, SLOT[name][0]:SLOT[name][1]] = NOISED
    f[:, SLOT["hist"][0]:SLOT["hist"][1]] = torch.where(hist_ok > 0, KNOWN, ABSENT)
    gp = (mask == "action") if goal_present is None else goal_present
    f[:, SLOT["goal"][0]] = torch.where(torch.as_tensor(gp, device=dev).expand(B) if not torch.is_tensor(gp) else gp, KNOWN, ABSENT)
    return f


def prepare(tok, mask, rng, dev, goal_mode=None):
    """Mask-specific conditioning: zero the dependent context scalars; set the goal flags (hindsight end pose: both / orientation / position)."""
    tok = dict(tok); ctx = tok["ctx"].clone()
    if CTX_ZERO[mask]:
        ctx[:, CTX_ZERO[mask]] = 0.0
    tok["ctx"] = ctx
    if tok.get("goal") is not None:
        g = tok["goal"].clone(); B = g.shape[0]
        if goal_mode is None and rng is None:                                                       # no sampler given (evaluation under the future mask, where the goal is absent anyway)
            goal_mode = "both"
        if goal_mode is None:
            u = torch.as_tensor(rng.random(B), device=dev); pos = (u >= 0.5) | (u < 0.2); rot = u < 0.8                 # both 50 %, rotation only 30 %, position only 20 %
        else:
            pos = torch.full((B,), goal_mode in ("both", "pos"), device=dev); rot = torch.full((B,), goal_mode in ("both", "rot"), device=dev)
        g[:, :3] = g[:, :3] * pos[:, None]; g[:, 3:9] = g[:, 3:9] * rot[:, None]; g[:, 9] = 2 * pos.float() - 1; g[:, 10] = 2 * rot.float() - 1; g[:, 11] = 1.0
        tok["goal"] = g
    else:
        tok["goal"] = torch.zeros(tok["ctx"].shape[0], 1, DIMS["goal"], device=dev)
    if tok["goal"].dim() == 2:
        tok["goal"] = tok["goal"][:, None]
    for k in ("appr", "grasp", "fix"):
        if tok[k].dim() == 2:
            tok[k] = tok[k][:, None]
    if tok.get("fut") is None:
        tok["fut"] = torch.zeros(tok["ctx"].shape[0], N_ANCH, DIMS["fut"], device=dev)
    return tok


def diffusion_loss(model, tok, flags, mask, gen=None, w_fut_pose=2.0):
    """Noise the NOISED groups at a random step, predict epsilon (or the clean value for the deterministic model); MSE on noised tokens."""
    B = tok["ctx"].shape[0]; dev = tok["ctx"].device; groups = NOISED_GROUPS[mask]
    if model.det:
        t = torch.zeros(B, dtype=torch.long, device=dev); inp = dict(tok); eps = {k: tok[k] for k in groups}
        for k in groups:
            inp[k] = torch.zeros_like(tok[k])
    else:
        t = torch.randint(0, model.T, (B,), device=dev, generator=gen); ab = model.abar[t][:, None, None]; inp = dict(tok); eps = {}
        for k in groups:
            e = torch.randn(tok[k].shape, device=dev, generator=gen); eps[k] = e; inp[k] = ab.sqrt() * tok[k] + (1 - ab).sqrt() * e
    out = model(inp, flags, t); L = 0.0; log = {}
    for k in groups:
        w = torch.ones(DIMS[k], device=dev)
        if k == "fut":
            w[:9] = w_fut_pose                                                     # object displacement and rotation anchors count double
        l = ((out[k].float() - eps[k].float()) ** 2 * w).mean(); L = L + l; log[k] = float(l)
    return L, log


@torch.no_grad()
def sample(model, tok, flags, mask, n=1, steps=10, gen=None, clamp=6.0, guide=None):
    """DDIM (eta = 0) samples of the NOISED groups: dict k -> (n, B, ...). The deterministic model returns its single prediction for every n."""
    B = tok["ctx"].shape[0]; dev = tok["ctx"].device; groups = NOISED_GROUPS[mask]; out = {k: [] for k in groups}
    if model.det:
        inp = dict(tok)
        for k in groups:
            inp[k] = torch.zeros_like(tok[k])
        o = model(inp, flags, torch.zeros(B, dtype=torch.long, device=dev))
        return {k: o[k].float()[None].expand(n, *o[k].shape).clone() for k in groups}
    ts = torch.linspace(model.T - 1, 0, steps).round().long().to(dev)
    for _ in range(n):
        x = {k: torch.randn(tok[k].shape, device=dev, generator=gen) for k in groups}
        for i, t in enumerate(ts):
            ab = model.abar[t]; inp = dict(tok); inp.update(x); o = model(inp, flags, t.expand(B)); ab2 = model.abar[ts[i + 1]] if i + 1 < len(ts) else torch.tensor(1.0, device=dev)
            for k in groups:
                e = o[k].float(); x0 = ((x[k] - (1 - ab).sqrt() * e) / ab.sqrt()).clamp(-clamp, clamp)
                if guide is not None and k == "fut":
                    x0 = guide(x0, float(ab))
                x[k] = ab2.sqrt() * x0 + (1 - ab2).sqrt() * e
        for k in groups:
            out[k].append(x[k])
    return {k: torch.stack(v) for k, v in out.items()}


def save(model, ema, path, extra=None):
    import os
    from pathlib import Path
    path = Path(path); path.mkdir(parents=True, exist_ok=True); tmp = path / "dit.pt.tmp"
    torch.save(dict(cfg=model.cfg, net={k: v.cpu() for k, v in model.state_dict().items()}, ema=({k: v.cpu() for k, v in ema.state_dict().items()} if ema is not None else None), extra=extra or {}), tmp); os.replace(tmp, path / "dit.pt")


def load(path, dev="cpu", use_ema=True):
    from pathlib import Path
    d = torch.load(Path(path) / "dit.pt", map_location="cpu", weights_only=False); c = d["cfg"]; m = DiT312(c["h"], c["depth"], c["heads"], c["pw"], det=c["det"], T=c["T"])
    m.load_state_dict(d["ema"] if (use_ema and d.get("ema") is not None) else d["net"]); m.to(dev).eval(); m.extra = d.get("extra", {}); return m
