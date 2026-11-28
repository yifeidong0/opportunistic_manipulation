"""Phase 5.5 Route A (PLAN_55 §7): goal-conditioned state-based action-chunk policies over the native pd_ee_delta_pose interface.

Observation o_t (per control tick, all from the CURRENT measured state; nothing from the future):
  object COM position (3), object rotation 6-D (6), object linear / angular velocity (3 + 3),
  TCP position (3), TCP rotation 6-D (6), TCP linear / angular velocity (3 + 3), arm joint positions (7),
  current contact tokens (3 pairs x 17: active, contact point, normal, contact-mode one-hot, tangential speed, log(1 + F)),
  goal: planar goal offset g_xy - c_xy (2), relative rotation R_goal R_now^T as 6-D (6) and rotation vector (3), goal rotation 6-D (6),
        position-scored flag, goal-needs-face flag, face-change-needed-now flag, goal-kind one-hot (4), remaining tick budget fraction (1).
History L = 4 control ticks (episode start padded by repetition). Action a_t = first 6 native channels (delta xyz / 0.03 m, delta rotvec / 0.15
rad in the controller frame 'root_translation:root_aligned_body_rotation'); the jaw channel is overwritten by the environment (rigid grasp)
and is not learned. A policy predicts H = 16 commands and the rollout executes the first n_exec (default 2) before re-planning.

Models:
  DiffusionPolicy  conditional 1-D U-Net denoiser (Chi et al., RSS 2023 low-dim variant, FiLM conditioning on the flattened observation
                   history), DDPM training (100 steps, squared-cosine schedule, epsilon prediction), DDIM sampling (deterministic, k steps);
                   ONE chunk is drawn per re-plan (no best-of-N selection).
  GMMPolicy        behaviour-cloning control: MLP -> 5-component diagonal Gaussian mixture over the flattened chunk; inference takes the
                   mean of one sampled component.
All normalisation statistics are fitted on training windows only."""
from __future__ import annotations

import math

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from scipy.spatial.transform import Rotation as R

KINDS = ("yaw", "tilt", "pos", "full")                                                               # mpc54 draw_goal54 goal kinds
OBS_KEYS = ("cube_p", "cube_q", "cube_v", "cube_w", "tcp_p", "tcp_q", "tcp_v", "tcp_w", "qpos", "tokens")
L_HIST, H_PRED, A_DIM = 4, 16, 6


def rot6(Rm):
    """(..., 3, 3) -> (..., 6): first two columns."""
    return np.concatenate([Rm[..., :, 0], Rm[..., :, 1]], -1)


def quat_wxyz_to_mat(q):
    q = np.asarray(q, float); return R.from_quat(q[..., [1, 2, 3, 0]].reshape(-1, 4)).as_matrix().reshape(q.shape[:-1] + (3, 3))


def obs_features(S, goal, com_b, cap, face_need, t0_ticks=0):
    """S: dict of per-tick arrays (T, ...) with OBS_KEYS (states 0..T-1 of one episode, measured). goal: dict with Rg (Rotation), xy,
    kind, scored_pos. face_need: (T,) bool (support face differs from the goal face AND the goal needs a face change).
    Returns (T, D) float32. Each row uses only state t (the history is stacked by the caller)."""
    T = len(S["cube_p"]); Rm = quat_wxyz_to_mat(S["cube_q"]); com = np.asarray(S["cube_p"], float) + Rm @ np.asarray(com_b, float); Rt = quat_wxyz_to_mat(S["tcp_q"])
    Rg = goal["Rg"].as_matrix(); Rerr = Rg[None] @ np.transpose(Rm, (0, 2, 1)); rv = R.from_matrix(Rerr).as_rotvec()
    gxy = np.asarray(goal["xy"], float)[:2]; kind = np.zeros((T, len(KINDS))); kind[:, KINDS.index(goal["kind"])] = 1.0
    budget = np.clip((cap - (np.arange(T) + t0_ticks)) / float(cap), -1.0, 1.0)[:, None]
    parts = [com, rot6(Rm), S["cube_v"], S["cube_w"], S["tcp_p"], rot6(Rt), S["tcp_v"], S["tcp_w"], np.asarray(S["qpos"])[:, :7], np.asarray(S["tokens"]).reshape(T, -1),
             gxy[None] - com[:, :2], rot6(Rerr), rv, np.repeat(rot6(Rg)[None], T, 0), np.full((T, 1), float(goal["scored_pos"])), np.full((T, 1), float(goal["needs_face"])), np.asarray(face_need, float)[:, None], kind, budget]
    return np.concatenate([np.asarray(p, np.float64).reshape(T, -1) for p in parts], 1).astype(np.float32)


GOAL_SLICE = None                                                                                    # filled at import: columns that carry goal information (goal-shuffle tests)


def _goal_cols():
    d = 3 + 6 + 3 + 3 + 3 + 6 + 3 + 3 + 7 + 51; g = 2 + 6 + 3 + 6 + 1 + 1 + 1 + len(KINDS); return d, d + g     # [goal start, goal end) ; budget follows


GOAL_SLICE = _goal_cols()


def face_of(Rm):
    """Support face label of a rotation (same rule as mpc52.face_of): the body axis most aligned with world -z."""
    v = -np.asarray(Rm)[2, :]; k = int(np.argmax(np.abs(v))); return f"{'+' if v[k] >= 0 else '-'}c{k}"


def face_need_of(cube_q, goal):
    if not goal.get("needs_face"):
        return np.zeros(len(cube_q), bool)
    Rm = quat_wxyz_to_mat(cube_q); return np.array([face_of(x) != goal["face"] for x in Rm])


def stack_history(X, t, L=L_HIST):
    """(T, D) -> (L, D) rows t-L+1..t, padded with row 0 at the episode start (no crossing of episode boundaries)."""
    idx = np.clip(np.arange(t - L + 1, t + 1), 0, None); return X[idx]


# ----------------------------------------------------------------------------------------------------------------- normaliser
class Normalizer(nn.Module):
    def __init__(self, dim):
        super().__init__(); self.register_buffer("mu", torch.zeros(dim)); self.register_buffer("sd", torch.ones(dim))

    def fit(self, X):
        X = torch.as_tensor(X, dtype=torch.float32); self.mu.copy_(X.mean(0)); self.sd.copy_(X.std(0).clamp_min(1e-2))           # floor 0.01: features constant in training must not explode at test time

    def forward(self, x):
        return ((x - self.mu) / self.sd).clamp(-8.0, 8.0)


# ----------------------------------------------------------------------------------------------------------------- 1-D U-Net
class SinusoidalPosEmb(nn.Module):
    def __init__(self, dim):
        super().__init__(); self.dim = dim

    def forward(self, t):
        half = self.dim // 2; e = math.log(10000) / (half - 1); e = torch.exp(torch.arange(half, device=t.device) * -e); e = t.float()[:, None] * e[None]; return torch.cat([e.sin(), e.cos()], -1)


class Conv1dBlock(nn.Module):
    def __init__(self, cin, cout, k, groups=8):
        super().__init__(); self.block = nn.Sequential(nn.Conv1d(cin, cout, k, padding=k // 2), nn.GroupNorm(groups, cout), nn.Mish())

    def forward(self, x):
        return self.block(x)


class CondResBlock(nn.Module):
    def __init__(self, cin, cout, cond_dim, k=5, groups=8):
        super().__init__(); self.b1 = Conv1dBlock(cin, cout, k, groups); self.b2 = Conv1dBlock(cout, cout, k, groups); self.film = nn.Sequential(nn.Mish(), nn.Linear(cond_dim, 2 * cout)); self.res = nn.Conv1d(cin, cout, 1) if cin != cout else nn.Identity(); self.cout = cout

    def forward(self, x, c):
        h = self.b1(x); sc, bi = self.film(c).chunk(2, -1); h = sc[..., None] * h + bi[..., None]; return self.b2(h) + self.res(x)


class CondUnet1D(nn.Module):
    def __init__(self, a_dim, cond_dim, dims=(64, 128, 256), k=5, groups=8, t_emb=64):
        super().__init__(); self.temb = nn.Sequential(SinusoidalPosEmb(t_emb), nn.Linear(t_emb, 4 * t_emb), nn.Mish(), nn.Linear(4 * t_emb, t_emb)); cd = t_emb + cond_dim
        ch = [a_dim] + list(dims); self.down = nn.ModuleList(); self.up = nn.ModuleList()
        for i in range(len(dims)):
            last = i == len(dims) - 1; self.down.append(nn.ModuleList([CondResBlock(ch[i], ch[i + 1], cd, k, groups), CondResBlock(ch[i + 1], ch[i + 1], cd, k, groups), nn.Conv1d(ch[i + 1], ch[i + 1], 3, 2, 1) if not last else nn.Identity()]))
        self.mid = nn.ModuleList([CondResBlock(dims[-1], dims[-1], cd, k, groups), CondResBlock(dims[-1], dims[-1], cd, k, groups)])
        for i in reversed(range(1, len(dims))):
            self.up.append(nn.ModuleList([CondResBlock(2 * ch[i + 1], ch[i], cd, k, groups), CondResBlock(ch[i], ch[i], cd, k, groups), nn.ConvTranspose1d(ch[i], ch[i], 4, 2, 1)]))
        self.final = nn.Sequential(Conv1dBlock(dims[0], dims[0], k, groups), nn.Conv1d(dims[0], a_dim, 1))

    def forward(self, x, t, cond):
        """x (B, H, A) noisy chunk, t (B,) step, cond (B, C) -> (B, H, A) predicted noise."""
        x = x.transpose(1, 2); c = torch.cat([self.temb(t), cond], -1); hs = []
        for r1, r2, dn in self.down:
            x = r2(r1(x, c), c); hs.append(x); x = dn(x)
        for m in self.mid:
            x = m(x, c)
        for r1, r2, upm in self.up:
            x = torch.cat([x, hs.pop()], 1); x = r2(r1(x, c), c); x = upm(x)
        return self.final(x).transpose(1, 2)


def cos_betas(n, s=0.008):
    t = torch.linspace(0, n, n + 1) / n; a = torch.cos((t + s) / (1 + s) * math.pi / 2) ** 2; a = a / a[0]; return (1 - a[1:] / a[:-1]).clamp(1e-5, 0.999)


class DiffusionPolicy(nn.Module):
    kind = "dp"

    def __init__(self, obs_dim, L=L_HIST, H=H_PRED, a_dim=A_DIM, dims=(64, 128, 256), n_train=100, n_infer=10, cond_hidden=256, pred="eps"):
        super().__init__(); self.cfg = dict(obs_dim=obs_dim, L=L, H=H, a_dim=a_dim, dims=list(dims), n_train=n_train, n_infer=n_infer, cond_hidden=cond_hidden, pred=pred); self.pred = pred
        self.norm = Normalizer(obs_dim); self.cond = nn.Sequential(nn.Linear(L * obs_dim, cond_hidden), nn.Mish(), nn.Linear(cond_hidden, cond_hidden)); self.net = CondUnet1D(a_dim, cond_hidden, dims)
        b = cos_betas(n_train); a = torch.cumprod(1 - b, 0); self.register_buffer("abar", a); self.H, self.a_dim, self.n_train, self.n_infer = H, a_dim, n_train, n_infer

    def encode(self, O):
        return self.cond(self.norm(O).flatten(1))

    def loss(self, O, A, w=None):
        B = A.shape[0]; t = torch.randint(0, self.n_train, (B,), device=A.device); e = torch.randn_like(A); ab = self.abar[t][:, None, None]; x = ab.sqrt() * A + (1 - ab).sqrt() * e
        tgt = A if self.pred == "x0" else e; l = ((self.net(x, t, self.encode(O)) - tgt) ** 2).mean((1, 2)); return (l * w).sum() / w.sum() if w is not None else l.mean()

    @torch.no_grad()
    def sample(self, O, gen=None):
        c = self.encode(O); B = O.shape[0]; x = torch.randn((B, self.H, self.a_dim), device=O.device, generator=gen); ts = torch.linspace(self.n_train - 1, 0, self.n_infer).round().long().tolist()
        for i, t in enumerate(ts):
            ab = self.abar[t]; ab_prev = self.abar[ts[i + 1]] if i + 1 < len(ts) else torch.tensor(1.0, device=O.device); out = self.net(x, torch.full((B,), t, device=O.device, dtype=torch.long), c)
            if self.pred == "x0":
                x0 = out.clamp(-1.5, 1.5); eps = (x - ab.sqrt() * x0) / (1 - ab).sqrt().clamp_min(1e-4)
            else:
                eps = out; x0 = ((x - (1 - ab).sqrt() * eps) / ab.sqrt()).clamp(-1.5, 1.5)
            x = ab_prev.sqrt() * x0 + (1 - ab_prev).sqrt() * eps
        return x.clamp(-1, 1)


class GMMPolicy(nn.Module):
    kind = "bc"

    def __init__(self, obs_dim, L=L_HIST, H=H_PRED, a_dim=A_DIM, hidden=512, K=5):
        super().__init__(); self.cfg = dict(obs_dim=obs_dim, L=L, H=H, a_dim=a_dim, hidden=hidden, K=K); self.norm = Normalizer(obs_dim); self.H, self.a_dim, self.K = H, a_dim, K; D = H * a_dim
        self.mlp = nn.Sequential(nn.Linear(L * obs_dim, hidden), nn.Mish(), nn.Linear(hidden, hidden), nn.Mish(), nn.Linear(hidden, hidden), nn.Mish(), nn.Linear(hidden, K * (2 * D + 1)))

    def _params(self, O):
        D = self.H * self.a_dim; y = self.mlp(self.norm(O).flatten(1)); logit = y[:, :self.K]; mu = torch.tanh(y[:, self.K:self.K + self.K * D].view(-1, self.K, D)); ls = y[:, self.K + self.K * D:].view(-1, self.K, D).clamp(-6, 1); return logit, mu, ls

    def loss(self, O, A, w=None):
        logit, mu, ls = self._params(O); a = A.flatten(1)[:, None]; lp = (-0.5 * ((a - mu) / ls.exp()) ** 2 - ls - 0.5 * math.log(2 * math.pi)).sum(-1); nll = -torch.logsumexp(F.log_softmax(logit, -1) + lp, -1)
        return (nll * w).sum() / w.sum() / (self.H * self.a_dim) if w is not None else nll.mean() / (self.H * self.a_dim)

    @torch.no_grad()
    def sample(self, O, gen=None):
        logit, mu, _ = self._params(O); k = torch.multinomial(F.softmax(logit, -1), 1, generator=gen)[:, 0]; return mu[torch.arange(len(k)), k].view(-1, self.H, self.a_dim).clamp(-1, 1)


def build(cfg_kind, cfg):
    return DiffusionPolicy(**{k: v for k, v in cfg.items() if k in ("obs_dim", "L", "H", "a_dim", "dims", "n_train", "n_infer", "cond_hidden", "pred")}) if cfg_kind == "dp" else GMMPolicy(**{k: v for k, v in cfg.items() if k in ("obs_dim", "L", "H", "a_dim", "hidden", "K")})


def load_policy(path, device="cpu", ema=True):
    ck = torch.load(path, map_location=device, weights_only=False); pol = build(ck["kind"], ck["cfg"]); pol.load_state_dict(ck["ema"] if (ema and ck.get("ema") is not None) else ck["net"]); pol.to(device).eval(); return pol, ck
