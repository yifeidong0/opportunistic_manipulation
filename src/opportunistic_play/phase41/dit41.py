"""Phase 4.1 mode-first, contact-local interaction DiT (PLAN_41 §3.2, §5, §6): the Phase 3.12 DiT blocks (dit312: typed tokens, slot / type /
flag embeddings, adaLN-Zero blocks, epsilon prediction with a cosine schedule, DDIM sampling) over the chunks41 token sequence, future-only:
no action mask, no configuration mask, no goal token. Configuration (every variant of PLAN_41 §6 is one cfg):
  n_anch  8 (3.12 anchors, natural horizon; A0) or 20 (fixed 40-tick horizon, stride 2; A1+)
  pooled  pooled geometry tokens (6 point sets + 16 pair-relation tokens) present (False = A8)
  local   local contact-patch tokens (3 point sets + 1 scalar token) present (A7+)
  mode    none | flat (9 non-exclusive labels per tick, auxiliary head on the denoising pass; A2) | fact (factorized r/k/e heads, auxiliary on
          the denoising pass; A3) | first (factorized heads on a separate MODE PASS: future tokens flagged QUERY with zero value at step 0;
          the denoising pass is conditioned on a mode vector added to the future tokens' input embedding; A4+)
  cond    for mode=first: gt (teacher-forced labels; A4) | pred (modes sampled from the model's own mode pass, detached; A5) | sched (per-chunk
          mixture, P(gt) 1.0 -> 0.3 linearly over training; A6+); inference always offers oracle / predicted / none conditioning
  aux     physics-consistency auxiliaries on the x0 estimate: support-face vs rotation consistency, twist vs finite-difference displacement,
          no table penetration of the object point set (A11)
  qknorm  QK-normalised attention in every block (recipe v3, 01:45; see Attn41)
"""
from __future__ import annotations

import math

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as Fn

from opportunistic_play.models import so3
from opportunistic_play.phase312.dit312 import PointEnc1, Block, sinusoid, KNOWN, NOISED, ABSENT
from opportunistic_play.phase41.chunks41 import DIMS, SETS, N_HIST, LOCAL_SETS, DIM_PSCAL, N_LAB, N_MODE, FUT, rot6d_to_R, flat9

class Attn41(nn.Module):
    """Multi-head self-attention with QK-normalisation (LayerNorm on the per-head query and key vectors): bounded attention logits. The
    bf16 runs of the 74-token fixed-horizon layout without it diverged (A1 v1: loss explosion at step 1,450; A1 v2: slow drift from
    step 2,200 at lr 4e-5) while the 47-token layout trained normally. Same parameter count as nn.MultiheadAttention (+ 2 x head_dim x 2)."""

    def __init__(self, h, heads):
        super().__init__(); self.heads = heads; self.hd = h // heads; self.qkv = nn.Linear(h, 3 * h); self.out = nn.Linear(h, h); self.nq = nn.LayerNorm(self.hd); self.nk = nn.LayerNorm(self.hd)

    def forward(self, x):
        B, N, h = x.shape; q, k, v = self.qkv(x).reshape(B, N, 3, self.heads, self.hd).permute(2, 0, 3, 1, 4); q = self.nq(q); k = self.nk(k)
        y = Fn.scaled_dot_product_attention(q, k, v); return self.out(y.transpose(1, 2).reshape(B, N, h))


class Block41(Block):
    def __init__(self, h, heads, qknorm=True):
        super().__init__(h, heads)
        if qknorm:
            self.attn = Attn41(h, heads)

    def forward(self, x, c):
        s1, sc1, g1, s2, sc2, g2 = self.ada(Fn.silu(c))[:, None].chunk(6, -1)
        y = self.n1(x) * (1 + sc1) + s1; x = x + g1 * (self.attn(y) if isinstance(self.attn, Attn41) else self.attn(y, y, y, need_weights=False)[0])
        y = self.n2(x) * (1 + sc2) + s2; return x + g2 * self.mlp(y)


QUERY = 3; DIMS41 = dict(DIMS, pscal=DIM_PSCAL); SETS41 = dict(SETS, **LOCAL_SETS); POOLED = ("obj", "toolshape", "tool", "pair", "sup", "fixset"); LOCALS = ("tpatch", "opatch", "spatch")
DEFAULT = dict(h=256, depth=8, heads=4, pw=64, T=100, n_anch=20, pooled=True, local=False, mode="none", cond="none", aux=False, qknorm=True)


def layout(cfg):
    L = [("ctx", 1)]
    if cfg["pooled"]:
        L += [(k, 1) for k in POOLED] + [("rel", 16)]
    L += [("hist", N_HIST), ("appr", 1), ("act", cfg["n_anch"]), ("fut", cfg["n_anch"]), ("grasp", 1), ("fix", 1)]
    if cfg["local"]:
        L += [(k, 1) for k in LOCALS] + [("pscal", 1)]
    return L


class DiT41(nn.Module):
    def __init__(self, **kw):
        super().__init__(); cfg = dict(DEFAULT, **kw); self.cfg = cfg; h = cfg["h"]; self.h = h; self.T = cfg["T"]; self.det = False
        self.L = layout(cfg); self.types = [n for n, _ in self.L]; self.N = sum(n for _, n in self.L); self.slot = {}; s = 0
        for n, k in self.L:
            self.slot[n] = (s, s + k); s += k
        self.register_buffer("type_ids", torch.tensor([i for i, (_, k) in enumerate(self.L) for _ in range(k)]))
        self.enc = nn.ModuleDict({k: nn.Linear(DIMS41[k], h) for k in self.types if k in DIMS41}); self.penc = nn.ModuleDict({k: PointEnc1(SETS41[k], cfg["pw"], h) for k in self.types if k in SETS41})
        self.type_emb = nn.Embedding(len(self.L), h); self.pos = nn.Parameter(torch.zeros(self.N, h)); self.flag = nn.Embedding(4, h)
        self.temb = nn.Sequential(nn.Linear(128, h), nn.SiLU(), nn.Linear(h, h)); self.blocks = nn.ModuleList([Block41(h, cfg["heads"], qknorm=cfg["qknorm"]) for _ in range(cfg["depth"])])
        self.nf = nn.LayerNorm(h, elementwise_affine=False); self.ada_f = nn.Linear(h, 2 * h); nn.init.zeros_(self.ada_f.weight); nn.init.zeros_(self.ada_f.bias)
        self.head = nn.Linear(h, DIMS41["fut"]); nn.init.zeros_(self.head.weight); nn.init.zeros_(self.head.bias)
        self.n_mode = dict(none=0, flat=18, fact=N_MODE, first=N_MODE)[cfg["mode"]]; self.mhead = nn.Linear(h, self.n_mode) if self.n_mode else None
        self.mode_in = nn.Linear(N_MODE, h) if cfg["mode"] == "first" else None
        if self.mode_in is not None:
            nn.init.zeros_(self.mode_in.weight); nn.init.zeros_(self.mode_in.bias)
        nn.init.normal_(self.pos, std=0.02)
        s_ = torch.linspace(0, 1, self.T + 1); ab = torch.cos((s_ + 0.008) / 1.008 * math.pi / 2) ** 2; self.register_buffer("abar", (ab / ab[0]).clamp_min(1e-3))

    def n_params(self):
        return sum(p.numel() for p in self.parameters())

    def embed(self, tok, flags, mode_in=None):
        parts = []
        for name, n in self.L:
            if name in SETS41:
                z = self.penc[name](tok["sets"][name] if name in SETS else tok["lsets"][name])[:, None]
            else:
                z = self.enc[name](tok[name]); z = z if z.dim() == 3 else z[:, None]
            if name == "fut" and mode_in is not None:
                z = z + self.mode_in(mode_in)
            parts.append(z)
        x = torch.cat(parts, 1); x = x * (flags != ABSENT)[..., None].to(x.dtype)
        return x + self.type_emb(self.type_ids)[None] + self.pos[None] + self.flag(flags)

    def forward(self, tok, flags, t, mode_in=None):
        c = self.temb(sinusoid(t, T=self.T)); x = self.embed(tok, flags, mode_in)
        for b in self.blocks:
            x = b(x, c)
        s, sc = self.ada_f(Fn.silu(c))[:, None].chunk(2, -1); x = self.nf(x) * (1 + sc) + s; a, b_ = self.slot["fut"]; xf = x[:, a:b_]
        out = dict(fut=self.head(xf))
        if self.mhead is not None:
            out["mode"] = self.mhead(xf)
        return out


# ---------------------------------------------------------------- flags and conditioning
def make_flags41(model, B, hist_ok, dev, query=False):
    f = torch.full((B, model.N), KNOWN, dtype=torch.long, device=dev); a, b = model.slot["hist"]; f[:, a:b] = torch.where(hist_ok > 0, KNOWN, ABSENT); a, b = model.slot["fut"]; f[:, a:b] = QUERY if query else NOISED; return f


def prepare41(tok, model, dev):
    tok = dict(tok)
    for k in ("appr", "grasp", "fix", "pscal"):
        if k in tok and tok[k] is not None and tok[k].dim() == 2:
            tok[k] = tok[k][:, None]
    if tok.get("fut") is None:
        tok["fut"] = torch.zeros(tok["ctx"].shape[0], model.cfg["n_anch"], DIMS41["fut"], device=dev)
    return tok


def mode_pass(model, tok, flags_q):
    """The mode decoder: future tokens zero with flag QUERY at step 0 -> logits (B, n_anch, n_mode)."""
    inp = dict(tok); inp["fut"] = torch.zeros_like(tok["fut"]); B = tok["ctx"].shape[0]
    return model(inp, flags_q, torch.zeros(B, dtype=torch.long, device=tok["ctx"].device))["mode"]


def _split(x):
    """(..., 22) -> per-tick halves (..., 2, 11)."""
    return x.reshape(*x.shape[:-1], 2, N_LAB)


def mode_losses(logits, target, trans, w_trans=3.0, flat=False):
    """Factorized losses on (B, n, 22) logits vs labels: relation BCE (4 flags), kinematic CE (4), event CE (3); ticks flagged as transitions
    weigh w_trans. flat=True: BCE over the nine labels (B, n, 18). Returns total, dict of per-factor means."""
    w = torch.where(trans, torch.full_like(trans, w_trans, dtype=torch.float32), torch.ones_like(trans, dtype=torch.float32))[..., None]          # (B, n, 1)
    if flat:
        tgt = flat9(target); l = Fn.binary_cross_entropy_with_logits(logits.float(), tgt, reduction="none"); L = (l * w).mean() / w.mean(); return L, dict(flat=float(L))
    lg = _split(logits.float()); tg = _split(target); w2 = w[..., None]
    rel = Fn.binary_cross_entropy_with_logits(lg[..., :4], tg[..., :4], reduction="none").mean(-1); kin = Fn.cross_entropy(lg[..., 4:8].reshape(-1, 4), tg[..., 4:8].argmax(-1).reshape(-1), reduction="none").reshape(rel.shape); evt = Fn.cross_entropy(lg[..., 8:11].reshape(-1, 3), tg[..., 8:11].argmax(-1).reshape(-1), reduction="none").reshape(rel.shape)
    wm = w2[..., 0]; nrm = wm.mean(); Lr = (rel * wm).mean() / nrm; Lk = (kin * wm).mean() / nrm; Le = (evt * wm).mean() / nrm; L = Lr + Lk + Le
    return L, dict(rel=float(Lr), kin=float(Lk), evt=float(Le))


def sample_modes(logits, gen=None, argmax=False):
    """Logits (B, n, 22) -> a label vector (B, n, 22): Bernoulli relation flags, categorical kinematic / event (argmax=True: the mode)."""
    lg = _split(logits.float()); pr = torch.sigmoid(lg[..., :4]); pk = torch.softmax(lg[..., 4:8], -1); pe = torch.softmax(lg[..., 8:11], -1)
    if argmax:
        r = (pr > 0.5).float(); k = Fn.one_hot(pk.argmax(-1), 4).float(); e = Fn.one_hot(pe.argmax(-1), 3).float()
    else:
        u = torch.rand(pr.shape, device=pr.device, generator=gen); r = (u < pr).float()
        k = Fn.one_hot(torch.multinomial(pk.reshape(-1, 4), 1, generator=gen).reshape(pk.shape[:-1]), 4).float(); e = Fn.one_hot(torch.multinomial(pe.reshape(-1, 3), 1, generator=gen).reshape(pe.shape[:-1]), 3).float()
    return torch.cat([r, k, e], -1).reshape(*logits.shape[:-1], N_MODE)


# ---------------------------------------------------------------- losses and sampling
def physics_aux(x0, meta, F, oid):
    """Consistency losses on an x0 estimate (B, n, 81) in frame F: support-face vector vs rotation, twist vs displacement finite difference,
    table penetration of the object point set. Returns total and a dict."""
    RF = meta["RF"]; R_d = meta["R_d"]; com_d = meta["com_d"]; B, n, _ = x0.shape
    dR = rot6d_to_R(x0[..., 3:9]); Rk = RF[:, None] @ dR @ RF[:, None].transpose(-1, -2) @ R_d[:, None]; down = -Rk[..., 2, :]; sup = ((x0[..., 75:78] - down) ** 2).sum(-1).clamp(max=10.0)
    dp = x0[..., 0:3]; cv = x0[..., 9:12]; tau = torch.as_tensor(meta["tau"], device=x0.device, dtype=torch.float32); dt = torch.diff(torch.cat([torch.zeros(B, 1, device=x0.device), tau], 1), dim=1).clamp_min(1) * 0.1
    fd = torch.diff(torch.cat([torch.zeros(B, 1, 3, device=x0.device), dp], 1), dim=1) * 0.1 / dt[..., None] / 0.1; cvm = torch.cat([cv[:, :1], 0.5 * (cv[:, 1:] + cv[:, :-1])], 1); tw = ((cvm - fd) ** 2).sum(-1).clamp(max=10.0)
    pts = F.Ot["pts"][oid]; com = com_d[:, None] + (RF[:, None] @ (dp * 0.1)[..., None])[..., 0]; pw_z = (pts[:, None] @ Rk.transpose(-1, -2))[..., 2] + com[..., 2:3]; zmin = pw_z.min(-1).values; pen = (Fn.relu(-(zmin + 0.003)) / 0.01).pow(2).clamp(max=10.0)
    w = meta.get("ab_w"); w = torch.ones(B, 1, device=x0.device) if w is None else w                                                        # per-chunk weight: abar of the drawn step (noisy x0 estimates count less)
    L_sup = (sup * w).mean(); L_tw = (tw * w).mean(); L_pen = (pen * w).mean()
    return L_sup + 0.1 * L_tw + 0.5 * L_pen, dict(sup=float(L_sup), twist=float(L_tw), pen=float(L_pen))


def diffusion_loss41(model, tok, flags, gen=None, mode_in=None, w_fut_pose=2.0, aux=False, F=None, w_aux=0.05):
    B = tok["ctx"].shape[0]; dev = tok["ctx"].device; t = torch.randint(0, model.T, (B,), device=dev, generator=gen); ab = model.abar[t][:, None, None]; inp = dict(tok)
    e = torch.randn(tok["fut"].shape, device=dev, generator=gen); inp["fut"] = ab.sqrt() * tok["fut"] + (1 - ab).sqrt() * e
    out = model(inp, flags, t, mode_in); w = torch.ones(DIMS41["fut"], device=dev); w[:9] = w_fut_pose; eps = out["fut"].float(); L = ((eps - e) ** 2 * w).mean(); log = dict(fut=float(L))
    if aux:
        x0 = ((inp["fut"] - (1 - ab).sqrt() * eps) / ab.sqrt()).clamp(-6, 6); meta = dict(tok["meta"]); meta["ab_w"] = ab[:, 0]; La, la = physics_aux(x0, meta, F, tok["meta"]["oid_t"]); L = L + w_aux * La; log.update(la)
    return L, log, out


@torch.no_grad()
def sample41(model, tok, flags, n=1, steps=10, gen=None, clamp=6.0, mode_in=None):
    """DDIM (eta = 0) futures (n, B, n_anch, 81); mode_in None, (B, n_anch, 22) shared or (n, B, n_anch, 22) per sample."""
    B = tok["ctx"].shape[0]; dev = tok["ctx"].device; ts = torch.linspace(model.T - 1, 0, steps).round().long().to(dev); out = []
    for i_s in range(n):
        mi = None if mode_in is None else (mode_in[i_s] if mode_in.dim() == 4 else mode_in); x = torch.randn(tok["fut"].shape, device=dev, generator=gen)
        for i, t in enumerate(ts):
            ab = model.abar[t]; inp = dict(tok); inp["fut"] = x; o = model(inp, flags, t.expand(B), mi); ab2 = model.abar[ts[i + 1]] if i + 1 < len(ts) else torch.tensor(1.0, device=dev)
            e = o["fut"].float(); x0 = ((x - (1 - ab).sqrt() * e) / ab.sqrt()).clamp(-clamp, clamp); x = ab2.sqrt() * x0 + (1 - ab2).sqrt() * e
        out.append(x)
    return torch.stack(out)


@torch.no_grad()
def predict(model, tok, flags, flags_q, n=8, steps=10, gen=None, cond="pred", mode_gt=None):
    """Full inference for one batch: modes (logits of the mode pass, or of the aux head at step 0 for flat / fact) and n futures.
    cond: pred (modes sampled per future), oracle (ground-truth labels), none (no conditioning). Returns dict(fut (n,B,na,81), logits or None, modes used)."""
    logits = None; mi = None
    if model.cfg["mode"] == "first":
        logits = mode_pass(model, tok, flags_q)
        if cond == "pred":
            mi = torch.stack([sample_modes(logits, gen=gen) for _ in range(n)])
        elif cond == "oracle":
            mi = mode_gt
    elif model.cfg["mode"] in ("flat", "fact"):
        inp = dict(tok); inp["fut"] = torch.zeros_like(tok["fut"]); logits = model(inp, flags, torch.zeros(tok["ctx"].shape[0], dtype=torch.long, device=tok["ctx"].device))["mode"]
    fut = sample41(model, tok, flags, n=n, steps=steps, gen=gen, mode_in=mi); return dict(fut=fut, logits=logits, mode_in=mi)


def save(model, ema, path, extra=None):
    import os
    from pathlib import Path
    path = Path(path); path.mkdir(parents=True, exist_ok=True); tmp = path / "dit.pt.tmp"
    torch.save(dict(cfg=model.cfg, net={k: v.cpu() for k, v in model.state_dict().items()}, ema=({k: v.cpu() for k, v in ema.state_dict().items()} if ema is not None else None), extra=extra or {}), tmp); os.replace(tmp, path / "dit.pt")


def load(path, dev="cpu", use_ema=True):
    from pathlib import Path
    d = torch.load(Path(path) / "dit.pt", map_location="cpu", weights_only=False); m = DiT41(**d["cfg"]); m.load_state_dict(d["ema"] if (use_ema and d.get("ema") is not None) else d["net"]); m.to(dev).eval(); m.extra = d.get("extra", {}); return m
