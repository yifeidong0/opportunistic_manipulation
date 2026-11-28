"""Phase 5.7 diffusion-transformer (DiT) outcome model: an architectural comparison to the Phase 5.5b planning-consistent MLP ensemble (C_all,
scripts/v55b/pc55b.py) on the SAME inputs, targets, data and planner interface.
Inputs: the 705-dim flat planning-time feature vector of Ens54.flat (use_prim), normalised with the training mean / sd and clipped to [-8, 8],
split back into typed tokens: ctx (1 x 32) | hist (4 x 68) | appr (1 x 9) | act (20 x 17) | desc (1 x 20) | prim (1 x 32) = 705, plus one OUTCOME
token. Each token type has its own linear embedding; type and position embeddings are added; adaLN-Zero transformer blocks (QK-normalised
attention, as Block41 of src/opportunistic_play/phase41/dit41.py) are conditioned on the diffusion timestep.
Target: the settled outcome y = [dcom (3), rel6 (6)] of pc55b.build: centre-of-mass offset in the candidate frame RF (/ 0.1 m) and the
rotation relative to the decision rotation in frame RF (6-D, first two columns), standardised with the training (non-lost) mean / sd.
Diffusion: epsilon prediction, cosine schedule, T = 100 training timesteps, DDIM (eta = 0) with 10 steps; the outcome token carries the noisy y.
Physical loss: a separate head (BCE on y["lost"]) on the mean-pooled tokens of a QUERY pass (outcome token = learned query flag, no noisy
target, timestep index T outside the diffusion range); lost candidates are excluded from the diffusion loss but kept for the loss head.
Decoding is pc55b's term-head composition: com = com0 + RF (0.1 dcom), R = RF rot6d_inv(rel6) RF^T R0.
Planner adapter: DiT57Pred subclasses scripts/v55b/mpc55b.PCPred; the candidate token / flat-feature construction is PCPred.__call__ itself (run
unchanged); only its prediction step (the MLP forward + PC.decode) is replaced, by swapping mpc55b's module reference PC for a shim during the
call. Spec for the runner: dit57:<model dir> (scripts/v57/runner_dit57.py)."""
import math, sys, time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as Fn

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")
import pc55b as PC
from opportunistic_play.phase54 import model54 as W
from opportunistic_play.phase5.chunks5 import DIMS5

SEGS = (("ctx", 1, DIMS5["ctx"]), ("hist", W.N_HIST, DIMS5["hist"]), ("appr", 1, DIMS5["appr"]), ("act", W.N41, DIMS5["act"]), ("desc", 1, W.D_DESC), ("prim", 1, W.D_PRIM))
D_IN = sum(n * d for _, n, d in SEGS); D_Y = 9                                                        # y = [dcom (3), rel6 (6)]
assert D_IN == 705, D_IN
DEFAULT = dict(h=192, depth=4, heads=6, T=100)


def sinusoid(t, d=128, T=100):
    f = torch.exp(torch.arange(d // 2, device=t.device) * (-math.log(1e4) / (d // 2))); a = t.float()[:, None] / T * 1000 * f[None]
    return torch.cat([torch.sin(a), torch.cos(a)], -1)


class Attn(nn.Module):
    """Multi-head self-attention with QK-normalisation (as dit41.Attn41)."""

    def __init__(self, h, heads):
        super().__init__(); self.heads = heads; self.hd = h // heads; self.qkv = nn.Linear(h, 3 * h); self.out = nn.Linear(h, h); self.nq = nn.LayerNorm(self.hd); self.nk = nn.LayerNorm(self.hd)

    def forward(self, x):
        B, N, h = x.shape; q, k, v = self.qkv(x).reshape(B, N, 3, self.heads, self.hd).permute(2, 0, 3, 1, 4); q = self.nq(q); k = self.nk(k)
        return self.out(Fn.scaled_dot_product_attention(q, k, v).transpose(1, 2).reshape(B, N, h))


class Block(nn.Module):
    """adaLN-Zero transformer block (as dit312.Block / dit41.Block41)."""

    def __init__(self, h, heads):
        super().__init__(); self.n1 = nn.LayerNorm(h, elementwise_affine=False); self.attn = Attn(h, heads); self.n2 = nn.LayerNorm(h, elementwise_affine=False)
        self.mlp = nn.Sequential(nn.Linear(h, 4 * h), nn.GELU(approximate="tanh"), nn.Linear(4 * h, h)); self.ada = nn.Linear(h, 6 * h); nn.init.zeros_(self.ada.weight); nn.init.zeros_(self.ada.bias)

    def forward(self, x, c):
        s1, sc1, g1, s2, sc2, g2 = self.ada(Fn.silu(c))[:, None].chunk(6, -1)
        x = x + g1 * self.attn(self.n1(x) * (1 + sc1) + s1); return x + g2 * self.mlp(self.n2(x) * (1 + sc2) + s2)


class DiT57(nn.Module):
    def __init__(self, **kw):
        super().__init__(); cfg = dict(DEFAULT, **kw); self.cfg = cfg; h = cfg["h"]; self.T = cfg["T"]
        self.enc = nn.ModuleDict({name: nn.Linear(d, h) for name, _, d in SEGS}); self.yin = nn.Linear(D_Y, h)
        types = [i for i, (_, n, _) in enumerate(SEGS) for _ in range(n)] + [len(SEGS)]; self.N = len(types); self.register_buffer("type_ids", torch.tensor(types))
        self.type_emb = nn.Embedding(len(SEGS) + 1, h); self.pos = nn.Parameter(torch.zeros(self.N, h)); nn.init.normal_(self.pos, std=0.02); self.flag = nn.Embedding(2, h)   # outcome token: 0 noised, 1 query
        self.temb = nn.Sequential(nn.Linear(128, h), nn.SiLU(), nn.Linear(h, h)); self.blocks = nn.ModuleList([Block(h, cfg["heads"]) for _ in range(cfg["depth"])])
        self.nf = nn.LayerNorm(h, elementwise_affine=False); self.ada_f = nn.Linear(h, 2 * h); nn.init.zeros_(self.ada_f.weight); nn.init.zeros_(self.ada_f.bias)
        self.head = nn.Linear(h, D_Y); nn.init.zeros_(self.head.weight); nn.init.zeros_(self.head.bias)
        self.lost_head = nn.Sequential(nn.LayerNorm(h), nn.Linear(h, h), nn.SiLU(), nn.Linear(h, 1))
        s_ = torch.linspace(0, 1, self.T + 1); ab = torch.cos((s_ + 0.008) / 1.008 * math.pi / 2) ** 2; self.register_buffer("abar", (ab / ab[0])[1:].clamp_min(1e-3))   # abar[t], t = 0..T-1 (t = 0 is slightly noisy)

    def n_params(self):
        return sum(p.numel() for p in self.parameters())

    def trunk(self, xn, y, t, query):
        B = xn.shape[0]; parts = []; o = 0
        for name, n, d in SEGS:
            parts.append(self.enc[name](xn[:, o:o + n * d].reshape(B, n, d))); o += n * d
        parts.append((torch.zeros(B, 1, self.cfg["h"], device=xn.device, dtype=xn.dtype) if query else self.yin(y)[:, None]))
        x = torch.cat(parts, 1) + self.type_emb(self.type_ids)[None] + self.pos[None]
        x = torch.cat([x[:, :-1], x[:, -1:] + self.flag.weight[int(query)]], 1); c = self.temb(sinusoid(t, T=self.T))
        for b in self.blocks:
            x = b(x, c)
        s, sc = self.ada_f(Fn.silu(c))[:, None].chunk(2, -1); return self.nf(x) * (1 + sc) + s

    def eps(self, xn, y_t, t):
        return self.head(self.trunk(xn, y_t, t, False)[:, -1])

    def lost_logit(self, xn):
        t = torch.full((xn.shape[0],), self.T, dtype=torch.long, device=xn.device); return self.lost_head(self.trunk(xn, None, t, True).mean(1))[:, 0]


def losses(model, xn, y, lost, gen):
    """Diffusion epsilon MSE over non-lost candidates + BCE of the loss head over all; returns (total, diff, bce)."""
    B = xn.shape[0]; t = torch.randint(0, model.T, (B,), device=xn.device, generator=gen); ab = model.abar[t][:, None]; e = torch.randn(y.shape, device=xn.device, generator=gen)
    le = ((model.eps(xn, ab.sqrt() * y + (1 - ab).sqrt() * e, t) - e) ** 2).mean(-1); m = 1.0 - lost; Ld = (le * m).sum() / m.sum().clamp_min(1.0)
    Lb = Fn.binary_cross_entropy_with_logits(model.lost_logit(xn), lost); return Ld + Lb, Ld, Lb


@torch.no_grad()
def sample(model, xn, K=8, steps=10, seed=0, clamp=12.0, rows=4096):
    """DDIM (eta = 0) samples of the standardised outcome, (K, N, 9); initial noise from a CPU generator with a fixed seed (deterministic)."""
    N = xn.shape[0]; dev = xn.device; noise = torch.randn(K, N, D_Y, generator=torch.Generator().manual_seed(seed)).to(dev); ts = torch.linspace(model.T - 1, 0, steps).round().long().tolist(); out = torch.empty(K, N, D_Y, device=dev); chunk = max(1, rows // K)
    for a in range(0, N, chunk):
        xc = xn[a:a + chunk]; n = xc.shape[0]; xr = xc.repeat(K, 1); x = noise[:, a:a + n].reshape(K * n, D_Y)
        for i, t in enumerate(ts):
            ab = model.abar[t]; e = model.eps(xr, x, torch.full((K * n,), t, dtype=torch.long, device=dev)); ab2 = model.abar[ts[i + 1]] if i + 1 < len(ts) else torch.tensor(1.0, device=dev)
            x0 = ((x - (1 - ab).sqrt() * e) / ab.sqrt()).clamp(-clamp, clamp); x = ab2.sqrt() * x0 + (1 - ab2).sqrt() * e
        out[:, a:a + n] = x.reshape(K, n, D_Y)
    return out


@torch.no_grad()
def p_lost(model, xn, chunk=4096):
    return torch.cat([torch.sigmoid(model.lost_logit(xn[a:a + chunk])) for a in range(0, xn.shape[0], chunk)])


def decode_samples(ys, Y, y_mu, y_sd):
    """Standardised samples (K, N, 9) -> world com (K, N, 3), R (K, N, 3, 3); pc55b term-head composition."""
    y = ys.cpu().double() * torch.as_tensor(y_sd, dtype=torch.float64) + torch.as_tensor(y_mu, dtype=torch.float64); RF = torch.as_tensor(np.stack([q["RF"] for q in Y]), dtype=torch.float64)
    R0 = torch.as_tensor(np.stack([q["R0"] for q in Y]), dtype=torch.float64); c0 = torch.as_tensor(np.stack([q["com0"] for q in Y]), dtype=torch.float64)
    Rr = W.rot6d_inv(y[..., 3:9]); com = c0[None] + torch.einsum("nij,knj->kni", RF, 0.1 * y[..., :3]); Rw = RF[None] @ Rr @ RF.transpose(-1, -2)[None] @ R0[None]
    return com.numpy(), Rw.numpy()


def proj_so3(M):
    """Project (..., 3, 3) matrices to SO(3) (SVD; so3.mean_rotation's projection)."""
    M = torch.as_tensor(M, dtype=torch.float64); U, _, Vh = torch.linalg.svd(M); d = torch.det(U @ Vh); S = torch.ones_like(d)[..., None].repeat_interleave(3, -1); S[..., 2] = torch.sign(d)
    return (U @ torch.diag_embed(S) @ Vh).numpy()


def face_idx(Rm):
    """pc55b.face_of vectorised: index into pc55b.FACES of the body face pointing down."""
    v = -Rm[..., 2, :]; k = np.abs(v).argmax(-1); s = (np.take_along_axis(v, k[..., None], -1)[..., 0] < 0).astype(int); return 2 * k + s


def geod_deg(Ra, Rb):
    c = (np.einsum("...ij,...ij->...", Ra, Rb) - 1.0) / 2.0; return np.degrees(np.arccos(np.clip(c, -1.0, 1.0)))


def plan_dict(com, Rm, pl):
    """K samples -> the dict the MPC expects from PCPred.__call__: representative pose (the sample closest to the sample mean: rotation
    geodesic in deg + planar COM distance in cm), p_lost, spread (mean pairwise rotation geodesic of the samples, deg), members, and the
    samples as equally weighted modes (prob 1 / K)."""
    K, N = com.shape[:2]; Rm_ = proj_so3(Rm.mean(0)); cm = com.mean(0); dist = geod_deg(Rm, Rm_[None]) + 100.0 * np.linalg.norm(com[..., :2] - cm[None, :, :2], axis=-1); k = dist.argmin(0); ar = np.arange(N)
    spread = np.zeros(N); c_ = com[k, ar]; R_ = Rm[k, ar]
    for i in range(K):
        for j in range(i + 1, K):
            spread += geod_deg(Rm[i], Rm[j]) / (K * (K - 1) / 2)
    return dict(com=c_, R=R_, p_lost=np.asarray(pl, float), spread=spread, members=dict(com=c_[None], R=R_[None]), modes=dict(prob=np.full((N, K), 1.0 / K), com=com.transpose(1, 0, 2), R=Rm.transpose(1, 0, 2, 3)))


def pc_dict(com, Rm, pl):
    """K samples -> pc55b face-head style P: face_prob = fraction of samples landing on each face, Rf / cf = per-face chordal / arithmetic mean of
    those samples (fallback: the overall mean when no sample lands on a face), com / R = the most likely face's mean, p_lost from the head."""
    K, N = com.shape[:2]; fi = face_idx(Rm); oh = (fi[..., None] == np.arange(6)).astype(float); cnt = oh.sum(0); fp = cnt / K
    Mr = np.einsum("knf,knij->nfij", oh, Rm); Mc = np.einsum("knf,kni->nfi", oh, com); none = cnt == 0
    Mr[none] = np.broadcast_to(Rm.sum(0)[:, None], Mr.shape)[none]; Mc[none] = np.broadcast_to(com.sum(0)[:, None], Mc.shape)[none]; cnt_ = np.where(none, K, cnt)
    Rf = proj_so3(Mr); cf = Mc / cnt_[..., None]; k = fp.argmax(-1); ar = np.arange(N)
    return dict(com=cf[ar, k], R=Rf[ar, k], p_lost=np.asarray(pl, float), face_prob=fp, mode_prob=None, Rf=Rf, cf=cf)


def load_model(path, dev="cpu", use_ema=True):
    M = torch.load(Path(path) / "model.pt", weights_only=False, map_location="cpu"); m = DiT57(**M["cfg"]); m.load_state_dict(M["ema"] if (use_ema and M.get("ema") is not None) else M["net"]); m.to(dev).eval(); return m, M


class _DecodeShim:
    """Stands in for mpc55b's module reference `PC` during one PCPred.__call__: its decode() receives the per-candidate frames Y built by
    PCPred and returns the DiT prediction (samples as modes)."""

    def __init__(self, owner):
        self.owner = owner

    def decode(self, outs, Y, head, prior_ratio=None):
        return self.owner._predict(Y)


_PRED = {}


def pred_class():
    """DiT57Pred(mpc55b.PCPred), defined on first use so that importing this module (training, offline evaluation) does not import the MPC stack."""
    if "cls" in _PRED:
        return _PRED["cls"]
    import mpc55b as MB

    class DiT57Pred(MB.PCPred):
        def __init__(self, path, K=8, steps=10, seed=0):                                            # PCPred.__init__ loads an MLP checkpoint; the attributes it sets are mirrored here
            self.model, M = load_model(path, "cpu"); self.mu = M["mu"]; self.sd = M["sd"]; self.y_mu = M["y_mu"]; self.y_sd = M["y_sd"]; self.head = "face"; self.prior_ratio = None
            self.path = str(path); self.ckpt = "model.pt"; self.lat = []; self.needs_nominal = False; self.K = K; self.steps = steps; self.seed = seed; self._xn = None; self._last = None
            self.nets = [self._capture]; self.flat = W.Ens54(1, 64, 1, head="term", use_prim=True, use_geom=False, use_nominal=True, use_desc=True)

        def _capture(self, xn):
            self._xn = xn; return torch.zeros(1)

        def _predict(self, Y):
            xn = self._xn.float(); ys = sample(self.model, xn, self.K, self.steps, self.seed); com, Rm = decode_samples(ys, Y, self.y_mu, self.y_sd); pl = p_lost(self.model, xn).numpy()
            P = plan_dict(com, Rm, pl); self._last = P; return dict(com=P["com"], R=P["R"], p_lost=P["p_lost"], face_prob=P["modes"]["prob"], cf=P["modes"]["com"], Rf=P["modes"]["R"])

        @torch.no_grad()
        def __call__(self, ctx):
            prev = MB.PC; MB.PC = _DecodeShim(self)
            try:
                out = MB.PCPred.__call__(self, ctx)                                                 # token construction and timing exactly as PCPred
            finally:
                MB.PC = prev
            out["spread"] = self._last["spread"]; return out

    _PRED["cls"] = DiT57Pred; return DiT57Pred


def make(path, K=8, steps=10, seed=0):
    return pred_class()(path, K, steps, seed)
