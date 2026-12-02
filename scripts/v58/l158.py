"""Phase 5.8 per-control-tick world model "L1" (EXECUTION_58 §3; DECISIONS_58 I6, I7, I9): MLP ensemble and diffusion transformer (DiT) with
identical inputs, targets, data and normalisation.

One step (tick t -> t+1, 0.1 s), all quantities in the interaction frame F of the outcome model (data58.py):
  input   s_t (30: object COM offset, object rot6d, object twist, TCP offset from the COM, TCP rot6d, TCP twist), contact modes m_t of the pairs
          (tool, table, rail; 3 x 8 one-hot in teacher forcing, the predicted distribution in rollouts), action a_t (10: nominal command A_nom[t]
          (7; zero after tick 40 or without a nominal sequence), t / 40, t < 40, nominal flag), static context C (365: the C_all ctx / hist / appr /
          desc / prim features of the candidate; plus an optional geometry block for Gate B)
  output  continuous delta d (24: COM step, object rotation step (rotation vector, left-multiplied in F), next object twist, TCP offset step,
          TCP rotation step, next TCP twist), next contact modes (3 x 8 logits), loss flag of s_{t+1} (logit), end-of-primitive event (logit: t+1 is
          the executor's last logged tick)
  compose s_{t+1} = (p + dp, Exp(dR) R, v', w', q + dq, Exp(dRt) Rt, tv', tw')
Training: teacher forcing only (EXECUTION_58 §3), small Gaussian input-state noise (0.02 sd, normalised units) for both families; free-running
rollouts are used only for validation. Uncertainty: ensemble disagreement (MLP, 3 members) or sample spread (DiT, K samples).
Rollout (planning and validation): from s_0 at the first tick of the contact window, all candidates in a batch, each frozen once its predicted
end probability exceeds 0.5 (after >= 2 ticks) or at H_MAX ticks; the frozen state is the predicted post-primitive state.

  python scripts/v58/l158.py train --data results/phase_5_8/data/ga58.pt --family mlp|dit --tag <tag> [--geom <npz>] [--steps N]
  -> results/phase_5_8/models/<tag>/{model.pt, train_log.json}"""
import argparse, json, math, os, sys, time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as Fn

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v57")
from opportunistic_play.models import so3
from opportunistic_play.phase54.model54 import rot6d_inv

DS, NP, NMODE, DA, DY = 30, 3, 8, 10, 24; H_MAX = 160; MD = Path("results/phase_5_8/models")
C_SEGS = (("ctx", 1, 32), ("hist", 4, 68), ("appr", 1, 9), ("desc", 1, 20), ("prim", 1, 32))          # layout of the 365-d static context


# ------------------------------------------------------------------------------------------------------------------------------ data
def targets(S):
    """Continuous one-step targets for consecutive states S[t], S[t+1] (numpy, raw units) -> (T-1, 24)."""
    S0, S1 = torch.as_tensor(S[:-1], dtype=torch.float64), torch.as_tensor(S[1:], dtype=torch.float64)
    R0, R1 = rot6d_inv(S0[:, 3:9]), rot6d_inv(S1[:, 3:9]); T0, T1 = rot6d_inv(S0[:, 18:24]), rot6d_inv(S1[:, 18:24])
    d = torch.cat([S1[:, 0:3] - S0[:, 0:3], so3.log(R1 @ R0.transpose(-1, -2)), S1[:, 9:12], S1[:, 12:15], S1[:, 15:18] - S0[:, 15:18],
                   so3.log(T1 @ T0.transpose(-1, -2)), S1[:, 24:27], S1[:, 27:30]], 1)
    return d.float().numpy()


def compose(s, d):
    """Torch: state (B, 30) + delta (B, 24) -> next state (raw units)."""
    R = so3.exp(d[:, 3:6]) @ rot6d_inv(s[:, 3:9]); Rt = so3.exp(d[:, 15:18]) @ rot6d_inv(s[:, 18:24])
    return torch.cat([s[:, 0:3] + d[:, 0:3], so3.rot6d(R), d[:, 6:9], d[:, 9:12], s[:, 15:18] + d[:, 12:15], so3.rot6d(Rt), d[:, 18:21], d[:, 21:24]], 1)


def action_feats(A_nom, nominal, t):
    """A_nom (B, 40, 7), nominal (B,) bool, tick index t (int or (B,) long) -> (B, 10)."""
    B = A_nom.shape[0]; t = torch.as_tensor(t, device=A_nom.device).expand(B) if not torch.is_tensor(t) or t.dim() == 0 else t
    inw = t < A_nom.shape[1]; a = A_nom[torch.arange(B, device=A_nom.device), t.clamp(max=A_nom.shape[1] - 1)] * (inw & nominal)[:, None]
    return torch.cat([a, (t.float() / 40.0)[:, None], inw.float()[:, None], nominal.float()[:, None]], 1)


class Ticks:
    """Transition table of a data58 file: for every training tick t of every episode with a successor (t + 1 inside the episode)."""

    def __init__(self, D, split, geom=None):
        ep = np.where(D["split"] == split)[0]; self.ep = ep; st, L = D["start"][ep], D["length"][ep]
        self.idx = np.concatenate([np.arange(s, s + l - 1) for s, l in zip(st, L)]); self.eid = np.concatenate([np.full(l - 1, i) for i, l in enumerate(L)])
        self.tau = np.concatenate([np.arange(l - 1) for l in L]); self.last = np.concatenate([np.r_[np.zeros(l - 2, bool), True] for l in L])
        S = D["S"]; self.S0 = S[self.idx]; self.S1 = S[self.idx + 1]; self.M0 = D["MODE"][self.idx].astype(np.int64); self.M1 = D["MODE"][self.idx + 1].astype(np.int64); self.L1 = D["LOST"][self.idx + 1].astype(np.float32)
        self.Y = np.concatenate([targets(S[s:s + l]) for s, l in zip(st, L)]); self.A_nom = D["A_nom"][ep]; self.nom = D["nominal"][ep].astype(bool); self.C = D["C"][ep]
        if geom is not None:
            self.C = np.concatenate([self.C, geom[ep]], 1)


# ------------------------------------------------------------------------------------------------------------------------------ models
class Norm(nn.Module):
    def __init__(self, stats):
        super().__init__()
        for k, v in stats.items():
            self.register_buffer(k, torch.as_tensor(v, dtype=torch.float32))


class MLPMember(nn.Module):
    def __init__(self, d_in, h=512, depth=3):
        super().__init__(); L = []; d = d_in
        for _ in range(depth):
            L += [nn.Linear(d, h), nn.SiLU()]; d = h
        self.net = nn.Sequential(*L); self.out = nn.Linear(h, DY + NP * NMODE + 2)

    def forward(self, x):
        o = self.out(self.net(x)); return o[:, :DY], o[:, DY:DY + NP * NMODE].reshape(-1, NP, NMODE), o[:, -2], o[:, -1]


class L1MLP(nn.Module):
    family = "mlp"

    def __init__(self, d_c, stats, members=3, h=512, depth=3):
        super().__init__(); self.cfg = dict(d_c=d_c, members=members, h=h, depth=depth); self.nm = Norm(stats)
        self.members = nn.ModuleList([MLPMember(DS + NP * NMODE + DA + d_c, h, depth) for _ in range(members)])

    def inp(self, s, m, a, c):
        return torch.cat([(s - self.nm.s_mu) / self.nm.s_sd, m.reshape(m.shape[0], -1), a, ((c - self.nm.c_mu) / self.nm.c_sd).clamp(-8, 8)], 1)

    def step(self, s, m, a, c, member=None, **_):
        """Raw state -> raw delta (per member). Returns d (M, B, 24) raw, mode logits (M, B, 3, 8), lost logit (M, B), end logit (M, B)."""
        x = self.inp(s, m, a, c); outs = [self.members[i](x) for i in (range(len(self.members)) if member is None else [member])]
        d = torch.stack([o[0] for o in outs]) * self.nm.y_sd + self.nm.y_mu
        return d, torch.stack([o[1] for o in outs]), torch.stack([o[2] for o in outs]), torch.stack([o[3] for o in outs])


def sinusoid(t, d=128, T=100):
    f = torch.exp(torch.arange(d // 2, device=t.device) * (-math.log(1e4) / (d // 2))); a = t.float()[:, None] / T * 1000 * f[None]; return torch.cat([torch.sin(a), torch.cos(a)], -1)


class L1DiT(nn.Module):
    """Denoising transformer over the 24-d continuous delta (x0-parameterised, cosine schedule, T = 100); tokens: state (30 + 24 modes),
    action (10), static-context segments (ctx, 4 hist, appr, desc, prim; + geometry tokens), and the noisy / query target token. The discrete
    heads (modes, loss, end) read the query-mode trunk (one extra pass per tick), as DiT57's loss head."""
    family = "dit"

    def __init__(self, d_c, stats, h=192, depth=4, heads=6, T=100, geom_tokens=0):
        super().__init__(); sys.path.insert(0, "scripts/v57"); import dit57 as D7
        self.cfg = dict(d_c=d_c, h=h, depth=depth, heads=heads, T=T, geom_tokens=geom_tokens); self.nm = Norm(stats); self.T = T; self.d_g = d_c - 365
        self.e_s = nn.Linear(DS + NP * NMODE, h); self.e_a = nn.Linear(DA, h); self.e_c = nn.ModuleDict({n: nn.Linear(d, h) for n, _, d in C_SEGS})
        self.e_g = nn.Linear(self.d_g, h) if self.d_g > 0 else None; self.e_y = nn.Linear(DY, h)
        n_tok = 2 + sum(n for _, n, _ in C_SEGS) + (1 if self.d_g > 0 else 0) + 1; self.pos = nn.Parameter(torch.zeros(n_tok, h)); nn.init.normal_(self.pos, std=0.02); self.flag = nn.Embedding(2, h)
        self.temb = nn.Sequential(nn.Linear(128, h), nn.SiLU(), nn.Linear(h, h)); self.blocks = nn.ModuleList([D7.Block(h, heads) for _ in range(depth)])
        self.nf = nn.LayerNorm(h, elementwise_affine=False); self.ada_f = nn.Linear(h, 2 * h); nn.init.zeros_(self.ada_f.weight); nn.init.zeros_(self.ada_f.bias)
        self.head = nn.Linear(h, DY); self.dhead = nn.Sequential(nn.LayerNorm(h), nn.Linear(h, h), nn.SiLU(), nn.Linear(h, NP * NMODE + 2))
        s_ = torch.linspace(0, 1, T + 1); ab = torch.cos((s_ + 0.008) / 1.008 * math.pi / 2) ** 2; self.register_buffer("abar", (ab / ab[0])[1:].clamp_min(1e-3))

    def trunk(self, s, m, a, c, y, t, query):
        B = s.shape[0]; cn = ((c - self.nm.c_mu) / self.nm.c_sd).clamp(-8, 8); parts = [self.e_s(torch.cat([(s - self.nm.s_mu) / self.nm.s_sd, m.reshape(B, -1)], 1))[:, None], self.e_a(a)[:, None]]; o = 0
        for n_, k, d in C_SEGS:
            parts.append(self.e_c[n_](cn[:, o:o + k * d].reshape(B, k, d))); o += k * d
        if self.e_g is not None:
            parts.append(self.e_g(cn[:, 365:])[:, None])
        parts.append((torch.zeros(B, 1, self.cfg["h"], device=s.device) if query else self.e_y(y)[:, None]) + self.flag.weight[int(query)])
        x = torch.cat(parts, 1) + self.pos[None]; cvec = self.temb(sinusoid(t, T=self.T))
        for b in self.blocks:
            x = b(x, cvec)
        sh, sc = self.ada_f(Fn.silu(cvec))[:, None].chunk(2, -1); return self.nf(x) * (1 + sc) + sh

    def x0(self, s, m, a, c, y_t, t):
        return self.head(self.trunk(s, m, a, c, y_t, t, False)[:, -1])

    def discrete(self, s, m, a, c):
        t = torch.full((s.shape[0],), self.T, dtype=torch.long, device=s.device); o = self.dhead(self.trunk(s, m, a, c, None, t, True).mean(1))
        return o[:, :NP * NMODE].reshape(-1, NP, NMODE), o[:, -2], o[:, -1]

    def sample(self, s, m, a, c, steps=4, gen=None):
        B = s.shape[0]; y = torch.randn(B, DY, device=s.device, generator=gen); ts = torch.linspace(self.T - 1, 0, steps).round().long().tolist()
        if getattr(self, "fm", False):                                                               # Phase 6.2 per-step flow matching (scripts/v62/l1fm62.py; set by l161.load):
            for i in range(steps):                                                                   # Euler steps of the velocity field, same network calls as DDIM
                tt = torch.full((B,), i / steps * (self.T - 1), device=s.device); y = (y + self.x0(s, m, a, c, y, tt) / steps).clamp(-8, 8)
            return y
        for i, t in enumerate(ts):
            tt = torch.full((B,), t, dtype=torch.long, device=s.device); x0 = self.x0(s, m, a, c, y, tt).clamp(-8, 8)
            if i + 1 < len(ts):
                ab, ab2 = self.abar[t], self.abar[ts[i + 1]]; eps = (y - ab.sqrt() * x0) / (1 - ab).sqrt(); y = ab2.sqrt() * x0 + (1 - ab2).sqrt() * eps
            else:
                y = x0
        return y

    def step(self, s, m, a, c, samples=1, steps=4, gen=None, **_):
        """Raw state -> K sampled raw deltas (K, B, 24) + discrete heads (shared across samples, broadcast to (K, ...))."""
        ml, ll, el = self.discrete(s, m, a, c); ds = torch.stack([self.sample(s, m, a, c, steps, gen) for _ in range(samples)]) * self.nm.y_sd + self.nm.y_mu
        K = ds.shape[0]; return ds, ml[None].expand(K, *ml.shape), ll[None].expand(K, *ll.shape), el[None].expand(K, *el.shape)


# ------------------------------------------------------------------------------------------------------------------------------ rollout
@torch.no_grad()
def rollout(model, s0, m0, A_nom, nominal, c, h_max=H_MAX, samples=2, steps=4, seed=0, end_th=0.5, record=False, end_rule="hazard", clamp=False):
    """Batched free-running rollout. s0 (B, 30) raw, m0 (B, 3, 8) probabilities, A_nom (B, 40, 7), nominal (B,) bool, c (B, d_c).
    Every member / sample k runs its own trajectory. Returns dict(S_end (M, B, 30), p_lost (M, B) max over ticks, n_ticks (M, B),
    modes_seq optional, S_seq optional). A trajectory is frozen when its end probability > end_th (after >= 2 ticks) or at h_max.
    end_rule "hazard": the per-tick end probability itself (Phase 5.8 first evaluation); "cum": the cumulative termination probability
    1 - prod(1 - h_t), i.e. stop at the predicted median duration (DECISIONS_58 I9). clamp: keep the state inside the training mean +- 8 sd."""
    gen = torch.Generator(device=s0.device).manual_seed(seed); M = len(model.members) if model.family == "mlp" else samples; B = s0.shape[0]
    s = s0[None].repeat(M, 1, 1).reshape(M * B, -1); m = m0[None].repeat(M, 1, 1, 1).reshape(M * B, NP, NMODE); An = A_nom.repeat(M, 1, 1); nom = nominal.repeat(M); cc = c.repeat(M, 1)
    alive = torch.ones(M * B, dtype=torch.bool, device=s0.device); pl = torch.zeros(M * B, device=s0.device); nt = torch.zeros(M * B, dtype=torch.long, device=s0.device)
    sv = torch.ones(M * B, device=s0.device); lo, hi = model.nm.s_mu - 8 * model.nm.s_sd, model.nm.s_mu + 8 * model.nm.s_sd
    seq_S, seq_M, seq_pt = [], [], []
    for t in range(h_max):
        ix = alive.nonzero()[:, 0]
        if len(ix) == 0:
            break
        a = action_feats(An[ix], nom[ix], t)
        if model.family == "mlp":
            mem = ix // B; d = torch.empty(len(ix), DY, device=s0.device); ml = torch.empty(len(ix), NP, NMODE, device=s0.device); ll = torch.empty(len(ix), device=s0.device); el = torch.empty(len(ix), device=s0.device)
            for k in range(M):
                sel = mem == k
                if sel.any():
                    dk, mk, lk, ek = model.step(s[ix[sel]], m[ix[sel]], a[sel], cc[ix[sel]], member=k); d[sel], ml[sel], ll[sel], el[sel] = dk[0], mk[0], lk[0], ek[0]
        else:
            dk, mk, lk, ek = model.step(s[ix], m[ix], a, cc[ix], samples=1, steps=steps, gen=gen); d, ml, ll, el = dk[0], mk[0], lk[0], ek[0]
        sn = compose(s[ix], d); s[ix] = torch.maximum(torch.minimum(sn, hi), lo) if clamp else sn; m[ix] = torch.softmax(ml, -1); pl[ix] = torch.maximum(pl[ix], torch.sigmoid(ll)); nt[ix] += 1
        sv[ix] = sv[ix] * (1 - torch.sigmoid(el)); pe = torch.sigmoid(el) if end_rule == "hazard" else 1 - sv[ix]
        done = (pe > end_th) & (t >= 1); alive[ix[done]] = False
        if record:
            seq_S.append(s.reshape(M, B, -1).clone()); seq_M.append(m.reshape(M, B, NP, NMODE).clone()); seq_pt.append(pl.reshape(M, B).clone())
    out = dict(S_end=s.reshape(M, B, -1), p_lost=pl.reshape(M, B), n_ticks=nt.reshape(M, B), m_end=m.reshape(M, B, NP, NMODE))
    if record:
        out.update(S_seq=torch.stack(seq_S, 2), M_seq=torch.stack(seq_M, 2), PL_seq=torch.stack(seq_pt, 2))
    return out


def initial_state(D, ep):
    """Teacher state at the first tick of the window for episodes ep (numpy indices into D) -> s0 (B, 30), m0 one-hot (B, 3, 8)."""
    st = D["start"][ep]; s0 = torch.as_tensor(D["S"][st]); m0 = Fn.one_hot(torch.as_tensor(D["MODE"][st].astype(np.int64)), NMODE).float(); return s0, m0


def plan_state(C, m0_prior):
    """Planning-time start state (DECISIONS_58 I10) from the static context only, i.e. the information the outcome model receives: object at the
    decision pose (offset 0, rotation and twist from the ctx tokens), TCP at the intended pre-contact pose (appr tokens), TCP twist 0; initial
    contact modes = the training-split marginal of the first-tick modes. C (B, 365) torch -> s0 (B, 30), m0 (B, 3, 8)."""
    B = C.shape[0]; s0 = torch.zeros(B, DS, dtype=C.dtype, device=C.device)
    s0[:, 3:9] = C[:, 6:12]; s0[:, 9:12] = C[:, 0:3]; s0[:, 12:15] = C[:, 3:6]; s0[:, 15:18] = C[:, 304:307]; s0[:, 18:24] = C[:, 307:313]
    return s0, torch.as_tensor(np.asarray(m0_prior), dtype=C.dtype, device=C.device)[None].expand(B, NP, NMODE).clone()


def m0_prior_of(D):
    """Training-split marginal of the first-tick contact modes (3, 8)."""
    ep = np.where(D["split"] == "train")[0]; M = D["MODE"][D["start"][ep]].astype(np.int64); return np.stack([np.bincount(M[:, p], minlength=NMODE) / len(ep) for p in range(NP)])


# ------------------------------------------------------------------------------------------------------------------------------ training
def plan_start_table(D, T):
    """One planning-time start transition per training episode with >= 2 ticks (DECISIONS_58 I11): input = l158.plan_state(C) with the teacher's
    first-tick modes, target = the simulator's second tick (the step the deployed rollout must make from the intended pre-contact pose)."""
    ep = T.ep; st, Ln = D["start"][ep], D["length"][ep]; ok = np.where(Ln >= 2)[0]; C = torch.as_tensor(T.C[ok, :365])
    s0 = plan_state(C, np.zeros((NP, NMODE)))[0].numpy(); S1 = D["S"][st[ok] + 1]; Y = np.concatenate([targets(np.stack([a, b])) for a, b in zip(s0, S1)])
    return dict(e=ok, S0=s0, Y=Y, M0=D["MODE"][st[ok]].astype(np.int64), M1=D["MODE"][st[ok] + 1].astype(np.int64), L1=D["LOST"][st[ok] + 1].astype(np.float32), last=(Ln[ok] == 2).astype(np.float32))


def stats_of(T):
    sd = lambda x: np.clip(x.std(0), 1e-3, None)
    return dict(s_mu=T.S0.mean(0), s_sd=sd(T.S0), c_mu=T.C.mean(0), c_sd=np.clip(T.C.std(0), 1e-2, None), y_mu=T.Y.mean(0), y_sd=sd(T.Y))


def train(a):
    out = MD / a.tag; out.mkdir(parents=True, exist_ok=True)
    if (out / "model.pt").exists():
        print("exists", a.tag); return
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); t0 = time.time(); torch.manual_seed(a.seed); np.random.seed(a.seed)
    D = torch.load(a.data, weights_only=False); geom = np.load(a.geom)["G"] if a.geom else None; T = Ticks(D, "train", geom); st = stats_of(T); d_c = T.C.shape[1]
    model = (L1MLP(d_c, st, members=a.members, h=a.h, depth=a.depth) if a.family == "mlp" else L1DiT(d_c, st, h=a.h, depth=a.depth, heads=a.heads)).to(dev)
    n_par = sum(p.numel() for p in model.parameters()); print(a.tag, a.family, "params", n_par, "transitions", len(T.idx), flush=True)
    tt = lambda x, dt=torch.float32: torch.as_tensor(x, dtype=dt, device=dev)
    S0, S1, Y, M0, M1, L1 = tt(T.S0), tt(T.S1), tt(T.Y), tt(T.M0, torch.long), tt(T.M1, torch.long), tt(T.L1); C = tt(T.C); An = tt(T.A_nom); nom = torch.as_tensor(T.nom, device=dev)
    eid = torch.as_tensor(T.eid, device=dev); tau = torch.as_tensor(T.tau, device=dev); last = tt(T.last.astype(np.float32)); yn = (Y - model.nm.y_mu) / model.nm.y_sd
    nps = int(round(a.plan_start * a.bs)); PS = None
    if nps:
        PS = {k: (torch.as_tensor(v, device=dev) if k in ("e", "M0", "M1") else tt(v)) for k, v in plan_start_table(D, T).items()}; PS["yn"] = (PS["Y"] - model.nm.y_mu) / model.nm.y_sd; print("plan-start transitions", len(PS["e"]), "per batch", nps, flush=True)
    params = list(model.parameters()); opt = torch.optim.AdamW(params, lr=a.lr, weight_decay=1e-4); gen = torch.Generator(device=dev).manual_seed(a.seed); brng = np.random.default_rng(a.seed)
    ck = out / "train_ckpt.pt"; log = []; step0 = 0
    if ck.exists():
        Sv = torch.load(ck, weights_only=False, map_location=dev); model.load_state_dict(Sv["model"]); opt.load_state_dict(Sv["opt"]); log = Sv["log"]; step0 = Sv["step"]; brng.bit_generator.state = Sv["brng"]; print("resume", step0, flush=True)
    N = len(T.idx); win = []
    for step in range(step0, a.steps):
        lr_ = a.lr * min(1.0, (step + 1) / 300) * (0.5 * (1 + math.cos(math.pi * step / a.steps)) * 0.95 + 0.05)
        for g in opt.param_groups:
            g["lr"] = lr_
        model.train(); L = 0.0; parts = {}
        nets = range(len(model.members)) if a.family == "mlp" else [None]
        for k in nets:
            b = torch.as_tensor(brng.integers(0, N, a.bs - nps), device=dev); e = eid[b]; s_b, m0_b, tau_b, y_b, m1_b, l1_b, la_b = S0[b], M0[b], tau[b], yn[b], M1[b], L1[b], last[b]
            if nps:
                bp = torch.as_tensor(brng.integers(0, len(PS["e"]), nps), device=dev); e = torch.cat([e, PS["e"][bp]]); s_b = torch.cat([s_b, PS["S0"][bp]]); m0_b = torch.cat([m0_b, PS["M0"][bp]])
                tau_b = torch.cat([tau_b, torch.zeros_like(bp)]); y_b = torch.cat([y_b, PS["yn"][bp]]); m1_b = torch.cat([m1_b, PS["M1"][bp]]); l1_b = torch.cat([l1_b, PS["L1"][bp]]); la_b = torch.cat([la_b, PS["last"][bp]])
            s_in = s_b + a.noise * model.nm.s_sd * torch.randn(len(e), DS, device=dev, generator=gen)
            m_in = Fn.one_hot(m0_b, NMODE).float(); act = action_feats(An[e], nom[e], tau_b); c = C[e]
            if a.family == "mlp":
                d, ml, ll, el = model.members[k](model.inp(s_in, m_in, act, c)); Lc = ((d - y_b) ** 2).mean()
            else:
                tdf = torch.randint(0, model.T, (len(e),), device=dev, generator=gen); ab = model.abar[tdf][:, None]; ns = torch.randn(len(e), DY, device=dev, generator=gen)
                x0 = model.x0(s_in, m_in, act, c, ab.sqrt() * y_b + (1 - ab).sqrt() * ns, tdf); Lc = ((x0 - y_b) ** 2).mean(); ml, ll, el = model.discrete(s_in, m_in, act, c)
            Lm = Fn.cross_entropy(ml.reshape(-1, NMODE), m1_b.reshape(-1)); Ll = Fn.binary_cross_entropy_with_logits(ll, l1_b); Le = Fn.binary_cross_entropy_with_logits(el, la_b)
            L = L + Lc + 0.5 * Lm + 0.2 * Ll + 0.2 * Le; parts = dict(cont=float(Lc), mode=float(Lm), lost=float(Ll), end=float(Le))
        opt.zero_grad(); L.backward(); torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); win.append(parts)
        if (step + 1) % 500 == 0 or step == a.steps - 1:
            log.append(dict(step=step + 1, lr=lr_, **{k: float(np.mean([w[k] for w in win])) for k in win[0]})); win = []; print(a.tag, json.dumps(log[-1]), round(time.time() - t0), "s", flush=True)
        if (step + 1) % 2000 == 0 and step + 1 < a.steps:
            tmp = Path(str(ck) + ".tmp"); torch.save(dict(model=model.state_dict(), opt=opt.state_dict(), log=log, step=step + 1, brng=brng.bit_generator.state), tmp); os.replace(tmp, ck)
    blob = dict(family=a.family, cfg=model.cfg, state={k: v.cpu() for k, v in model.state_dict().items()}, stats=st, args=vars(a), params=n_par, log=log, n_transitions=len(T.idx), n_episodes=len(T.ep),
                data=str(a.data), geom=a.geom, train_wall_s=round(time.time() - t0, 1))
    tmp = out / "model.pt.tmp"; torch.save(blob, tmp); os.replace(tmp, out / "model.pt"); ck.unlink(missing_ok=True)
    (out / "train_log.json").write_text(json.dumps(dict(log=log, params=n_par, wall_s=blob["train_wall_s"]), indent=1)); print("TRAINL158_DONE", a.tag, n_par, blob["train_wall_s"], flush=True)


def load(path, dev="cpu"):
    B = torch.load(Path(path) / "model.pt", weights_only=False, map_location="cpu"); c = B["cfg"]
    m = L1MLP(c["d_c"], B["stats"], members=c["members"], h=c["h"], depth=c["depth"]) if B["family"] == "mlp" else L1DiT(c["d_c"], B["stats"], h=c["h"], depth=c["depth"], heads=c["heads"], T=c["T"])
    m.load_state_dict(B["state"]); return m.to(dev).eval(), B


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["train"]); ap.add_argument("--data", required=True); ap.add_argument("--family", choices=["mlp", "dit"], required=True); ap.add_argument("--tag", required=True)
    ap.add_argument("--geom", default=None); ap.add_argument("--steps", type=int, default=8000); ap.add_argument("--bs", type=int, default=1024); ap.add_argument("--lr", type=float, default=3e-4); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--members", type=int, default=3); ap.add_argument("--h", type=int, default=None); ap.add_argument("--depth", type=int, default=None); ap.add_argument("--heads", type=int, default=6); ap.add_argument("--noise", type=float, default=0.02)
    ap.add_argument("--plan-start", type=float, default=0.0)
    a = ap.parse_args(); a.h = a.h or (512 if a.family == "mlp" else 192); a.depth = a.depth or (3 if a.family == "mlp" else 4); train(a)
