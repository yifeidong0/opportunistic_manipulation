"""Phase 3.7 L2 macro models (primitive-conditioned outcome of one executor segment) and the Gate B evaluation.
Inputs (seg37.npz / seg37.json): x = start state + context + primitive (188), y = 27 continuous targets
  [0:3] rotvec(R_end R0^T)  [3:6] p_end-p0  [6:9] rotvec(R_settled R0^T)  [9:12] p_settled-p0  [12:15] tcp_end-tcp0  [15:18] rotvec tcp end
  [18:21] tcp_settled-tcp0  [21:24] rotvec tcp settled  [24] log1p ticks  [25] log1p settle ticks  [26] tilt_peak/90
flags = (contact, fixture contact, rest, face change); reason = (none, cube_lost, other).
Family A (mlp): ensemble of 5 MLPs, Gaussian heads (mean, log-variance) + Bernoulli flags + categorical reason, bootstrap by root.
Family B (diff): conditional DDPM over the 27 normalised targets (epsilon-MLP, sinusoidal time embedding, 100 train steps, cosine
  schedule); DDIM sampling with 10 / 25 / 50 steps; its flags/reason come from the mlp ensemble (disclosed). Samples = predictive
  diversity, not epistemic uncertainty; 2 seeds give a between-model spread.
Baselines: no-motion (zero delta) and L1-unrolled (frozen W36-G rolled over the recorded tick actions of the segment).
  python scripts/v37/macro37.py train --family mlp --seed 0 [--roots U,G,GR] [--tag seed]
  python scripts/v37/macro37.py train --family diff --seed 0
  python scripts/v37/macro37.py eval --models mlp_s0,diff_s0,diff_s1 --l1 results/phase_3_6/models/w36_G -> results/phase_3_7/analysis/gateB.json
Checkpoints: results/phase_3_7/models/<name>/ (ckpt.pt atomic every epoch, resumable; config + data hash)."""
from __future__ import annotations
import argparse, hashlib, json, math, os, sys, time
from collections import defaultdict
from pathlib import Path
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as Fn
from scipy.spatial.transform import Rotation as R
from scipy.stats import spearmanr

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v31")
SEG = Path("results/phase_3_7/segments"); MD = Path("results/phase_3_7/models"); AN = Path("results/phase_3_7/analysis"); MD.mkdir(parents=True, exist_ok=True); AN.mkdir(parents=True, exist_ok=True)
DEV = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); N_Y = 27; N_FL = 4; N_RS = 3


def atomic(obj, fn):
    tmp = str(fn) + ".tmp"
    if isinstance(obj, (dict, list)) and str(fn).endswith(".json"):
        json.dump(obj, open(tmp, "w"), indent=1)
    else:
        torch.save(obj, tmp)
    os.replace(tmp, fn)


def load_seg(roots=("U", "G", "GR"), plan8=False):
    """plan8: append the first 8 executed tick actions (56 dims; the approach phase, a proxy of the planned waypoint commands that the planner
    recomputes exactly from the candidate at inference)."""
    z = np.load(SEG / "seg37.npz"); J = json.load(open(SEG / "seg37.json")); M = J["meta"]
    keep = np.array([m["arm"] in roots for m in M]); idx = np.flatnonzero(keep)
    X = z["X"][idx]
    if plan8: X = np.concatenate([X, z["A8"][idx]], 1)
    return dict(X=X, Y=z["Y"][idx], FL=z["FL"][idx], RS=z["RS"][idx], oid=z["oid"][idx], tid=z["tid"][idx], meta=[M[i] for i in idx], sha=hashlib.sha256(open(SEG / "seg37.npz", "rb").read()).hexdigest()[:16])


class Norm:
    def __init__(self, X, Y):
        self.xm, self.xs = X.mean(0), np.maximum(X.std(0), 0.1); self.ym, self.ys = Y.mean(0), Y.std(0) + 1e-6
    def x(self, X): return np.clip((X - self.xm) / self.xs, -6.0, 6.0)
    def y(self, Y): return (Y - self.ym) / self.ys
    def y_inv(self, Yn): return Yn * self.ys + self.ym
    def state(self): return dict(xm=self.xm.tolist(), xs=self.xs.tolist(), ym=self.ym.tolist(), ys=self.ys.tolist())
    @staticmethod
    def from_state(s):
        n = Norm.__new__(Norm); n.xm, n.xs, n.ym, n.ys = (np.asarray(s[k], np.float32) for k in ("xm", "xs", "ym", "ys")); return n


class Cond(nn.Module):
    """x (188) + object / tool embeddings (index 0 = unknown, used for 5 % of training rows and at held-out contexts)."""
    def __init__(self, n_x, n_o=64, n_t=64, d_emb=8):
        super().__init__(); self.eo = nn.Embedding(n_o, d_emb); self.et = nn.Embedding(n_t, d_emb); self.n = n_x + 2 * d_emb
    def forward(self, x, oid, tid): return torch.cat([x, self.eo(oid), self.et(tid)], -1)


class MacroMLP(nn.Module):
    def __init__(self, n_x, width=256, depth=3):
        super().__init__(); self.cond = Cond(n_x); L = []; d = self.cond.n
        for _ in range(depth): L += [nn.Linear(d, width), nn.SiLU()]; d = width
        self.body = nn.Sequential(*L); self.mu = nn.Linear(d, N_Y); self.lv = nn.Linear(d, N_Y); self.fl = nn.Linear(d, N_FL); self.rs = nn.Linear(d, N_RS)
    def forward(self, x, oid, tid):
        h = self.body(self.cond(x, oid, tid)); return self.mu(h), self.lv(h).clamp(-8, 4), self.fl(h), self.rs(h)


class EpsNet(nn.Module):
    def __init__(self, n_x, width=256, depth=4, d_t=32):
        super().__init__(); self.cond = Cond(n_x); self.d_t = d_t; L = []; d = self.cond.n + N_Y + d_t
        for _ in range(depth): L += [nn.Linear(d, width), nn.SiLU()]; d = width
        self.body = nn.Sequential(*L); self.out = nn.Linear(d, N_Y)
    def temb(self, t):
        f = torch.exp(-math.log(1e4) * torch.arange(self.d_t // 2, device=t.device) / (self.d_t // 2)); a = t.float()[:, None] * f[None]; return torch.cat([a.sin(), a.cos()], -1)
    def forward(self, yn, t, x, oid, tid): return self.out(self.body(torch.cat([self.cond(x, oid, tid), yn, self.temb(t)], -1)))


class DDPM:
    def __init__(self, T=100):
        s = 0.008; t = torch.arange(T + 1) / T; ab = torch.cos((t + s) / (1 + s) * math.pi / 2) ** 2; ab = ab / ab[0]; self.ab = ab[1:].clamp(1e-3, 0.9999); self.T = T
    def q(self, y0, t, eps): a = self.ab.to(y0.device)[t][:, None]; return a.sqrt() * y0 + (1 - a).sqrt() * eps
    @torch.no_grad()
    def sample(self, net, x, oid, tid, n_s, steps, gen):
        """DDIM (eta = 0) with `steps` strided timesteps; returns (n_s, B, N_Y) in normalised units."""
        B = x.shape[0]; ab = self.ab.to(x.device); ts = torch.linspace(self.T - 1, 0, steps).round().long().unique(sorted=True).flip(0)
        xr = x.repeat(n_s, 1); o_ = oid.repeat(n_s); t_ = tid.repeat(n_s); y = torch.randn(n_s * B, N_Y, device=x.device, generator=gen)
        for i, t in enumerate(ts):
            a = ab[t]; a_prev = ab[ts[i + 1]] if i + 1 < len(ts) else torch.tensor(1.0, device=x.device)
            e = net(y, torch.full((n_s * B,), int(t), device=x.device), xr, o_, t_); y0 = ((y - (1 - a).sqrt() * e) / a.sqrt()).clamp(-4, 4); y = a_prev.sqrt() * y0 + (1 - a_prev).sqrt() * e
        return y.reshape(n_s, B, N_Y)


ROT3 = (16, 28, 120, 176); MAT = (19, 31, 179); YBLK = (0, 3, 6, 9, 12, 15, 18, 21)


def body_frame(X):
    """Frame-invariant inputs: the start object rotation R0 (x[0:9]) is applied inversely to every world-frame block (TCP / tool / fixture /
    pre-pose positions and rotation matrices) and the body-frame gravity direction is appended (191 dims). Primitive parameters are already in
    the body frame. Used when a model's cfg.frame == 'body'."""
    X = np.array(X, np.float32); R0 = X[:, 0:9].reshape(-1, 3, 3); Rt = np.transpose(R0, (0, 2, 1)); out = X.copy()
    for a in ROT3: out[:, a:a + 3] = np.einsum("bij,bj->bi", Rt, X[:, a:a + 3])
    for a in MAT: out[:, a:a + 9] = (Rt @ X[:, a:a + 9].reshape(-1, 3, 3)).reshape(-1, 9)
    return np.concatenate([out, np.einsum("bij,j->bi", Rt, np.array([0, 0, -1.0], np.float32))], 1).astype(np.float32)


def y_to_body(X, Y):
    Rt = np.transpose(X[:, 0:9].reshape(-1, 3, 3), (0, 2, 1)); Y = np.array(Y, np.float32)
    for a in YBLK: Y[:, a:a + 3] = np.einsum("bij,bj->bi", Rt, Y[:, a:a + 3])
    return Y


def y_to_world(X, S):
    """S: (n_s, B, 27) body-frame samples -> world frame."""
    R0 = X[:, 0:9].reshape(-1, 3, 3); S = np.array(S, np.float32)
    for a in YBLK: S[..., a:a + 3] = np.einsum("bij,sbj->sbi", R0, S[..., a:a + 3])
    return S


def split_masks(meta):
    sp = np.array([m["split"] for m in meta]); return sp == "train", sp == "val", sp == "ctx_holdout"


def train(a):
    name = f"{a.family}_s{a.seed}" + (f"_{a.tag}" if a.tag else ""); out = MD / name; out.mkdir(parents=True, exist_ok=True); D = load_seg(tuple(a.roots.split(",")), plan8=a.plan8); tr, va, ho = split_masks(D["meta"])
    Xr, Yr = (body_frame(D["X"]), y_to_body(D["X"], D["Y"])) if a.frame == "body" else (D["X"], D["Y"])
    norm = Norm(Xr[tr], Yr[tr]); cfg = dict(family=a.family, seed=a.seed, roots=a.roots, width=a.width, epochs=a.epochs, members=a.members, frame=a.frame, plan8=bool(a.plan8), lr=a.lr, data_sha=D["sha"], n_train=int(tr.sum()), n_x=int(Xr.shape[1]), norm=norm.state(), executor_version="play31-openloop")
    X = torch.as_tensor(norm.x(Xr), dtype=torch.float32, device=DEV); Y = torch.as_tensor(norm.y(Yr), dtype=torch.float32, device=DEV); FL = torch.as_tensor(D["FL"], dtype=torch.float32, device=DEV); RS = torch.as_tensor(D["RS"], dtype=torch.long, device=DEV)
    O = torch.as_tensor(D["oid"], device=DEV); Ti = torch.as_tensor(D["tid"], device=DEV); roots = np.array([f"{m['arm']}|{m['ctx']}|{m['root']}" for m in D["meta"]]); itr = np.flatnonzero(tr); iva = np.flatnonzero(va)
    torch.manual_seed(a.seed); rng = np.random.default_rng(a.seed); ck = out / "ckpt.pt"; n_m = a.members if a.family == "mlp" else 1
    nets = [(MacroMLP(cfg["n_x"], a.width) if a.family == "mlp" else EpsNet(cfg["n_x"], a.width)).to(DEV) for _ in range(n_m)]; opts = [torch.optim.Adam(n.parameters(), lr=a.lr) for n in nets]; ddpm = DDPM()
    ur = np.unique(roots[itr]); boots = []
    for k in range(n_m):                                                                     # bootstrap by independent root (member 0 of the mlp ensemble sees every root once)
        if a.family == "mlp" and k > 0:
            pick = rng.choice(ur, len(ur), replace=True); cnt = defaultdict(int)
            for r_ in pick: cnt[r_] += 1
            boots.append(np.concatenate([np.repeat(np.flatnonzero((roots == r_) & tr), c) for r_, c in cnt.items()]))
        else:
            boots.append(itr)
    ep0 = 0; hist = []
    if ck.exists():
        S = torch.load(ck, map_location=DEV); [n.load_state_dict(s) for n, s in zip(nets, S["nets"])]; [o.load_state_dict(s) for o, s in zip(opts, S["opts"])]; ep0 = S["epoch"] + 1; hist = S["hist"]; torch.set_rng_state(S["rng"].cpu()); print("resumed at epoch", ep0, flush=True)
    for ep in range(ep0, a.epochs):
        t0 = time.time(); logs = defaultdict(float); nb = 0
        for k, (net, opt, ids) in enumerate(zip(nets, opts, boots)):
            net.train(); perm = rng.permutation(ids)
            for b in range(0, len(perm), a.batch):
                i = torch.as_tensor(perm[b:b + a.batch], device=DEV); drop = torch.rand(len(i), device=DEV) < 0.05; o_ = torch.where(drop, torch.zeros_like(O[i]), O[i]); t_ = torch.where(drop, torch.zeros_like(Ti[i]), Ti[i])
                if a.family == "mlp":
                    mu, lv, fl, rs = net(X[i], o_, t_); nll = 0.5 * ((Y[i] - mu) ** 2 * torch.exp(-lv) + lv).mean(); lf = Fn.binary_cross_entropy_with_logits(fl, FL[i]); lr_ = Fn.cross_entropy(rs, RS[i]); loss = nll + lf + lr_
                    logs["nll"] += float(nll); logs["flag"] += float(lf); logs["reason"] += float(lr_)
                else:
                    t = torch.randint(0, ddpm.T, (len(i),), device=DEV); eps = torch.randn_like(Y[i]); loss = Fn.mse_loss(net(ddpm.q(Y[i], t, eps), t, X[i], o_, t_), eps); logs["eps"] += float(loss)
                opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(net.parameters(), 5.0); opt.step(); nb += 1
        val = validate(nets, norm, X, Y, O, Ti, iva, a.family, ddpm); h = dict(epoch=ep, secs=round(time.time() - t0, 1), **{k: round(v / max(nb, 1), 4) for k, v in logs.items()}, **val); hist.append(h); print(json.dumps(h), flush=True)
        atomic(dict(nets=[n.state_dict() for n in nets], opts=[o.state_dict() for o in opts], epoch=ep, hist=hist, rng=torch.get_rng_state(), cfg=cfg), ck)
    sha = hashlib.sha256(open(ck, "rb").read()).hexdigest()[:16]; atomic(dict(cfg, ckpt_sha=sha, hist=hist, finished=time.strftime("%Y-%m-%d %H:%M CET")), out / "config.json"); print("DONE", name, sha, flush=True)


@torch.no_grad()
def validate(nets, norm, X, Y, O, Ti, iva, family, ddpm, n=1024):
    i = torch.as_tensor(iva[:n], device=DEV); [n_.eval() for n_ in nets]; ys = torch.as_tensor(norm.ys, device=DEV)
    if family == "mlp":
        mu = torch.stack([n_(X[i], O[i], Ti[i])[0] for n_ in nets]).mean(0)
    else:
        g = torch.Generator(device=DEV); g.manual_seed(0); mu = ddpm.sample(nets[0], X[i], O[i], Ti[i], 8, 25, g).mean(0)
    e = ((mu - Y[i]) * ys)[:, 6:9].norm(dim=-1); return dict(val_rot2_deg=round(float(torch.rad2deg(e).mean()), 3), val_pos2_cm=round(float(100 * ((mu - Y[i]) * ys)[:, 9:12].norm(dim=-1).mean()), 3))


# ---------------------------------------------------------------------------------------------------------------- evaluation
def load_model(name):
    out = MD / name; cfg = json.load(open(out / "config.json")); S = torch.load(out / "ckpt.pt", map_location=DEV); norm = Norm.from_state(cfg["norm"])
    nets = [(MacroMLP(cfg["n_x"], cfg["width"]) if cfg["family"] == "mlp" else EpsNet(cfg["n_x"], cfg["width"])).to(DEV) for _ in S["nets"]]; [n.load_state_dict(s) for n, s in zip(nets, S["nets"])]; [n.eval() for n in nets]
    return dict(name=name, cfg=cfg, nets=nets, norm=norm, n_params=sum(p.numel() for n in nets for p in n.parameters()))


@torch.no_grad()
def predict(Mo, X, O, Ti, steps=25, n_s=16, seed=0):
    """Returns samples (S, B, 27) in physical units, flag probabilities (B, 4) or None, reason probs (B, 3) or None, latency per row (ms)."""
    norm = Mo["norm"]; body = Mo["cfg"].get("frame", "world") == "body"; Xr = body_frame(X) if body else X; Xn = torch.as_tensor(norm.x(Xr), dtype=torch.float32, device=DEV); O = torch.as_tensor(O, device=DEV); Ti = torch.as_tensor(Ti, device=DEV); t0 = time.time(); out = []; fls = []; rss = []
    for b in range(0, len(Xn), 2048):
        x, o, t = Xn[b:b + 2048], O[b:b + 2048], Ti[b:b + 2048]
        if Mo["cfg"]["family"] == "mlp":
            mus, lvs, fl, rs = zip(*[n(x, o, t) for n in Mo["nets"]]); mu = torch.stack(mus); sd = torch.exp(0.5 * torch.stack(lvs)); g = torch.Generator(device=DEV); g.manual_seed(seed)
            k = max(1, n_s // len(mus)); s = (mu[:, None] + sd[:, None] * torch.randn((len(mus), k, *mu.shape[1:]), device=DEV, generator=g)).reshape(-1, *mu.shape[1:])
            out.append(torch.cat([mu, s])); fls.append(torch.sigmoid(torch.stack(fl)).mean(0)); rss.append(torch.softmax(torch.stack(rs), -1).mean(0))
        else:
            g = torch.Generator(device=DEV); g.manual_seed(seed); out.append(DDPM().sample(Mo["nets"][0], x, o, t, n_s, steps, g))
    if DEV == "cuda": torch.cuda.synchronize()
    ms = 1000 * (time.time() - t0) / len(Xn); S = torch.cat(out, 1).cpu().numpy() * norm.ys + norm.ym
    if body: S = y_to_world(X, S)
    return S, (torch.cat(fls).cpu().numpy() if fls else None), (torch.cat(rss).cpu().numpy() if rss else None), ms


def rot_err_deg(rv_pred, rv_true):
    """geodesic angle between the rotations R0-relative: both are rotvecs of R R0^T, so the error is |log(Rp Rt^T)|."""
    return np.degrees(np.abs((R.from_rotvec(rv_pred) * R.from_rotvec(rv_true).inv()).magnitude()))


def point_estimate(S):
    """Per-row point estimate from samples (S, B, 27): SO(3) means for the four rotvec blocks, arithmetic means elsewhere."""
    P = S.mean(0).copy()
    for a_ in (0, 6, 15, 21):
        for b_ in range(S.shape[1]):
            P[b_, a_:a_ + 3] = R.from_rotvec(S[:, b_, a_:a_ + 3]).mean().as_rotvec()
    return P


def energy_score(S, y, ys):
    """Energy score on the normalised 27-vector: E|S - y| - 0.5 E|S - S'| (lower is better)."""
    Sn = S / ys; yn = y / ys; a = np.linalg.norm(Sn - yn[None], axis=-1).mean(0); n = Sn.shape[0]; b = np.linalg.norm(Sn[:, None] - Sn[None], axis=-1).sum((0, 1)) / max(n * (n - 1), 1); return a - 0.5 * b


def metrics(P, S, Y, FL, RS, fl_p, rs_p, ys, mask, tag):
    m = mask
    if m.sum() == 0: return {}
    e2 = rot_err_deg(P[m, 6:9], Y[m, 6:9]); e1 = rot_err_deg(P[m, 0:3], Y[m, 0:3]); p2 = 100 * np.linalg.norm(P[m, 9:12] - Y[m, 9:12], axis=1); dt = np.abs(np.expm1(np.clip(P[m, 24], 0, 7)) - np.expm1(Y[m, 24]))
    tcp = 100 * np.linalg.norm(P[m, 18:21] - Y[m, 18:21], axis=1); out = dict(n=int(m.sum()), rot_settled_deg=round(float(e2.mean()), 3), rot_settled_med=round(float(np.median(e2)), 3), rot_end_deg=round(float(e1.mean()), 3), pos_settled_cm=round(float(p2.mean()), 3), ticks_abs=round(float(dt.mean()), 2), tcp_settled_cm=round(float(tcp.mean()), 3))
    if S is not None:
        out["energy"] = round(float(energy_score(S[:, m], Y[m], ys).mean()), 4)
        sp = S[:, m, 6:9]; spread = np.array([np.degrees(R.from_rotvec(sp[:, b]).magnitude().std()) for b in range(sp.shape[1])]); mag = np.degrees(np.linalg.norm(sp, axis=-1))
        lo, hi = np.percentile(mag, 5, axis=0), np.percentile(mag, 95, axis=0); tm = np.degrees(np.linalg.norm(Y[m, 6:9], axis=1)); out["cov90_rotmag"] = round(float(((tm >= lo) & (tm <= hi)).mean()), 3)
        out["err_unc_spearman"] = round(float(spearmanr(spread, e2).correlation), 3) if len(e2) > 3 else None
    if fl_p is not None:
        for k, nm in enumerate(("contact", "env", "rest", "face")):
            pr = fl_p[m, k] > 0.5; tr = FL[m, k] > 0.5; tp = float((pr & tr).sum()); out[f"{nm}_prec"] = round(tp / max(pr.sum(), 1), 3); out[f"{nm}_rec"] = round(tp / max(tr.sum(), 1), 3)
        out["reason_acc"] = round(float((rs_p[m].argmax(1) == RS[m]).mean()), 3); out["lost_rec"] = round(float(((rs_p[m].argmax(1) == 1) & (RS[m] == 1)).sum() / max((RS[m] == 1).sum(), 1)), 3)
    return out


def ranking(P, fl_p, meta, mask, min_n=3):
    """Within decision groups (same start state, >= min_n executed branches): Spearman of predicted vs measured settled rotation magnitude, and top-1 regret (deg)."""
    g = defaultdict(list)
    for i in np.flatnonzero(mask): g[meta[i]["group"]].append(i)
    rho, reg, regf, n = [], [], [], 0
    for ids in g.values():
        if len(ids) < min_n: continue
        ids = np.array(ids); tm = np.array([meta[i]["ang_settled"] for i in ids]); pm = np.degrees(np.linalg.norm(P[ids, 6:9], axis=1)); n += 1
        if tm.std() > 1e-6 and pm.std() > 1e-6: rho.append(spearmanr(pm, tm).correlation)
        reg.append(tm.max() - tm[int(pm.argmax())])
        if fl_p is not None:
            fc = np.array([float(meta[i].get("face", 0)) for i in ids]) if "face" in meta[ids[0]] else None
    return dict(groups=n, spearman=round(float(np.mean(rho)), 3) if rho else None, top1_regret_deg=round(float(np.mean(reg)), 3) if reg else None)


def l1_unroll(wm_path, D, dirs_meta):
    """Frozen tick model rolled over the recorded actions of every evaluated segment: end pose at i_end and settled pose at the last tick.
    Returns P (B, 27) with the four object/tcp blocks filled (others = no-motion), member disagreement, and per-row latency."""
    import opportunistic_play.models.train28 as T28
    from opportunistic_play.models.wm28 import load_any
    from opportunistic_play.models import so3
    wm = load_any(wm_path); wm.to(DEV); wm.freeze_rel = True; wm.net.eval(); dirs = sorted({m["dir"] for m in dirs_meta}); Dt = T28.Data(wm, [Path(d) for d in dirs], DEV, seed=0)
    starts = np.flatnonzero(np.concatenate([[True], Dt.left_np[1:] != Dt.left_np[:-1] - 1])); keys = []
    for d in dirs:
        idx = json.load(open(Path(d) / "index.json"))
        for e in idx["episodes"]:
            if e["n_ticks"] >= 8: keys.append((d, e["file"], int(e["key"])))
    assert len(keys) == len(starts), (len(keys), len(starts)); k2s = {k: int(s) for k, s in zip(keys, starts)}
    rows = [(j, k2s.get((m["dir"], m["file"], m["key"]))) for j, m in enumerate(dirs_meta)]; rows = [(j, s) for j, s in rows if s is not None]
    P = np.zeros((len(dirs_meta), 27), np.float32); P[:, 24:26] = np.log1p([[m["n_ticks"] - 0, 0] for m in dirs_meta]); dis = np.full(len(dirs_meta), np.nan, np.float32); done = np.zeros(len(dirs_meta), bool); M = wm.n_members; t0 = time.time()
    for b in range(0, len(rows), 256):
        chunk = rows[b:b + 256]; J = np.array([j for j, _ in chunk]); S0 = np.array([s for _, s in chunk]); i0 = torch.as_tensor(np.tile(S0, M), device=DEV); s = Dt.state(i0); st0 = {k: v.clone() for k, v in s.items()}
        nt = np.array([dirs_meta[j]["n_ticks"] for j in J]); ie = np.clip(np.array([dirs_meta[j]["i_end"] for j in J]), 1, nt); H = int(nt.max()); Re = np.zeros((len(J), 3, 3)); Rs = np.zeros((len(J), 3, 3)); pe = np.zeros((len(J), 3)); ps = np.zeros((len(J), 3)); te = np.zeros((len(J), 3)); ts_ = np.zeros((len(J), 3)); dd = np.zeros(len(J))
        with torch.no_grad():
            for h in range(H):
                a = Dt.a[torch.clamp(i0 + h, max=len(Dt.a) - 1)]; s, _ = wm.step_members(s, a, hard=True)
                cR = s["cR"].reshape(M, -1, 3, 3); cp = s["com"].reshape(M, -1, 3).mean(0).cpu().numpy(); tp = s["tp"].reshape(M, -1, 3).mean(0).cpu().numpy(); rm = so3.mean_rotation(cR, 0).cpu().numpy()
                sel = ie == h + 1
                if sel.any(): Re[sel] = rm[sel]; pe[sel] = cp[sel]; te[sel] = tp[sel]
                sel = nt == h + 1
                if sel.any(): Rs[sel] = rm[sel]; ps[sel] = cp[sel]; ts_[sel] = tp[sel]; dd[sel] = so3.geodesic(cR, so3.mean_rotation(cR, 0)[None].expand_as(cR)).mean(0).cpu().numpy()[sel]
        R0 = st0["cR"].reshape(M, -1, 3, 3)[0].cpu().numpy(); c0 = st0["com"].reshape(M, -1, 3)[0].cpu().numpy(); t0_ = st0["tp"].reshape(M, -1, 3)[0].cpu().numpy()
        for q, j in enumerate(J):
            if abs(np.linalg.det(Rs[q])) < 0.5 or abs(np.linalg.det(Re[q])) < 0.5: continue
            P[j, 0:3] = R.from_matrix(Re[q] @ R0[q].T).as_rotvec(); P[j, 3:6] = pe[q] - c0[q]; P[j, 6:9] = R.from_matrix(Rs[q] @ R0[q].T).as_rotvec(); P[j, 9:12] = ps[q] - c0[q]; P[j, 12:15] = te[q] - t0_[q]; P[j, 18:21] = ts_[q] - t0_[q]; dis[j] = np.degrees(dd[q]); done[j] = True
        print("l1", b + len(chunk), "/", len(rows), flush=True)
    return P, dis, done, 1000 * (time.time() - t0) / max(len(rows), 1)


def compose_pairs(meta):
    """Consecutive decisions in the same scene where the next decision starts exactly at a child's settled pose."""
    by = defaultdict(list)
    for i, m in enumerate(meta): by[(m["arm"], m["ctx"], m["scene"], m["decision"])].append(i)
    pairs = []
    for (arm, ctx, sc, d), ids in by.items():
        nxt = by.get((arm, ctx, sc, d + 1))
        if not nxt: continue
        p0 = np.asarray(meta[nxt[0]]["p0"], float)
        for i in ids:
            if np.allclose(np.asarray(meta[i]["p2"], float), p0, atol=1e-6):
                pairs += [(i, j) for j in nxt]; break
    return pairs


def imagined_x(xa, Pa, xb):
    """Start features of the second primitive built from the first primitive's start features and the L2 prediction of its settled outcome
    (object rotation / position, TCP settled pose); the second primitive's own parameters are kept. Approximations (disclosed): joint
    configuration and contact tokens are copied from the first start (robot contact row cleared), velocities zero."""
    x = xb.copy(); R0 = xa[0:9].reshape(3, 3); Rn = R.from_rotvec(Pa[6:9]).as_matrix() @ R0; x[0:9] = Rn.ravel(); x[9] = xa[9] + Pa[11]; x[10:16] = 0.0
    tcp0 = xa[16:19]; Rt0 = xa[19:28].reshape(3, 3); tcp_n = tcp0 + Pa[18:21] - Pa[9:12]; Rt_n = R.from_rotvec(Pa[21:24]).as_matrix() @ Rt0; x[16:19] = tcp_n; x[19:28] = Rt_n.ravel()
    off = xa[28:31] - tcp0; x[28:31] = tcp_n + Rt_n @ (Rt0.T @ off); x[31:40] = (Rt_n @ (Rt0.T @ xa[31:40].reshape(3, 3))).ravel(); x[40:53] = xa[40:53]
    tok = xa[53:104].reshape(3, 17).copy(); tok[0] = 0.0; tok[0, 7] = 1.0; x[53:104] = tok.ravel(); x[120:123] = xa[120:123] - Pa[9:12]
    return x


def evaluate(a):
    D = load_seg(); D8 = load_seg(plan8=True); X, Y, FL, RS, meta = D["X"], D["Y"], D["FL"], D["RS"], D["meta"]; tr, va, ho = split_masks(meta); ev = va | ho; ys = Norm(X[tr], Y[tr]).ys
    face = FL[:, 3] > 0.5; arms = np.array([m["arm"] for m in meta]); srcs = np.array([m["src"] for m in meta]); strata = dict(val=va, ctx_holdout=ho, val_face=va & face, holdout_face=ho & face, val_nonface=va & ~face, **{f"val_{s}": va & (srcs == s) for s in ("arc", "rise", "geo", "pivot")}, **{f"val_{ar}": va & (arms == ar) for ar in ("U", "G", "GR", "DG")})
    res = dict(generated=time.strftime("%Y-%m-%d %H:%M CET"), data_sha=D["sha"], n_eval=int(ev.sum()), strata={k: int(v.sum()) for k, v in strata.items()}, models={}); pairs = compose_pairs(meta); pairs = [(i, j) for i, j in pairs if ev[j]]; res["compose_pairs"] = len(pairs)
    Pnm = np.zeros_like(Y); res["models"]["no_motion"] = dict(strata={k: metrics(Pnm, None, Y, FL, RS, None, None, ys, m, k) for k, m in strata.items()}, ranking={k: ranking(Pnm, None, meta, m) for k, m in strata.items() if m.sum()})
    if a.l1:
        P1, dis, done, ms = l1_unroll(a.l1, D, meta); r = dict(latency_ms_per_row=round(ms, 3), done=int(done.sum()), strata={k: metrics(P1, None, Y, FL, RS, None, None, ys, m & done, k) for k, m in strata.items()}, ranking={k: ranking(P1, None, meta, m & done) for k, m in strata.items() if (m & done).sum()})
        e2 = rot_err_deg(P1[done, 6:9], Y[done, 6:9]); r["err_unc_spearman_val"] = round(float(spearmanr(dis[done], e2).correlation), 3)
        if pairs:                                                                            # L1 composition = unroll over both segments: the pair's second segment starts where the first settled, so the two action lists are contiguous
            pj = [(i, j) for i, j in pairs if done[i] and done[j]]; metaC = [dict(meta[i], n_ticks=meta[i]["n_ticks"] + meta[j]["n_ticks"], i_end=meta[i]["n_ticks"] + meta[j]["i_end"]) for i, j in pj]
            PC, _, dC, _ = l1_unroll(a.l1, D, metaC); YC = np.array([np.concatenate([(R.from_rotvec(Y[j, 6:9]) * R.from_rotvec(Y[i, 6:9])).as_rotvec(), Y[i, 9:12] + Y[j, 9:12]]) for i, j in pj])
            r["compose"] = dict(n=int(dC.sum()), rot_settled_deg=round(float(rot_err_deg(PC[dC, 6:9], YC[dC, 0:3]).mean()), 3), pos_settled_cm=round(float(100 * np.linalg.norm(PC[dC, 9:12] - YC[dC, 3:6], axis=1).mean()), 3), face_n=int((FL[[j for _, j in pj], 3] > 0.5)[dC].sum()),
                              rot_settled_deg_face=round(float(rot_err_deg(PC[dC & (FL[[j for _, j in pj], 3] > 0.5), 6:9], YC[dC & (FL[[j for _, j in pj], 3] > 0.5), 0:3]).mean()), 3) if (dC & (FL[[j for _, j in pj], 3] > 0.5)).any() else None)
        res["models"]["L1_unrolled_W36G"] = r; atomic(res, AN / a.out)
    mlp_fl = None
    for name in a.models.split(","):
        Mo = load_model(name); X = D8["X"] if Mo["cfg"].get("plan8") else D["X"]; steps_list = [int(s) for s in a.steps.split(",")] if Mo["cfg"]["family"] == "diff" else [0]; r = dict(n_params=Mo["n_params"], cfg={k: Mo["cfg"][k] for k in ("family", "seed", "roots", "epochs", "ckpt_sha", "n_train")}, by_steps={})
        for st in steps_list:
            S, fl_p, rs_p, ms = predict(Mo, X, D["oid"], D["tid"], steps=st, n_s=16); P = point_estimate(S)
            if fl_p is not None: mlp_fl = (fl_p, rs_p)
            elif mlp_fl is not None: fl_p, rs_p = mlp_fl
            rr = dict(latency_ms_per_row=round(ms, 3), strata={k: metrics(P, S, Y, FL, RS, fl_p, rs_p, ys, m, k) for k, m in strata.items()}, ranking={k: ranking(P, fl_p, meta, m) for k, m in strata.items() if m.sum()})
            if pairs:                                                                        # composition: teacher-forced (measured intermediate) vs fully imagined intermediate
                I = np.array([i for i, _ in pairs]); Jn = np.array([j for _, j in pairs]); Xi = np.array([np.concatenate([imagined_x(X[i][:188], P[i], X[j][:188]), X[j][188:]]) for i, j in pairs]); Si, _, _, _ = predict(Mo, Xi, D["oid"][Jn], D["tid"][Jn], steps=st, n_s=16); Pi = point_estimate(Si)
                tot_true = np.array([(R.from_rotvec(Y[j, 6:9]) * R.from_rotvec(Y[i, 6:9])).as_rotvec() for i, j in pairs]); tot_tf = np.array([(R.from_rotvec(P[j, 6:9]) * R.from_rotvec(Y[i, 6:9])).as_rotvec() for i, j in pairs]); tot_im = np.array([(R.from_rotvec(Pi[q, 6:9]) * R.from_rotvec(P[i, 6:9])).as_rotvec() for q, (i, j) in enumerate(pairs)])
                fm = FL[Jn, 3] > 0.5; rr["compose"] = dict(n=len(pairs), face_n=int(fm.sum()), teacher_forced_rot_deg=round(float(rot_err_deg(tot_tf, tot_true).mean()), 3), imagined_rot_deg=round(float(rot_err_deg(tot_im, tot_true).mean()), 3),
                                                            imagined_pos_cm=round(float(100 * np.linalg.norm((Pi[:, 9:12] + P[I, 9:12]) - (Y[I, 9:12] + Y[Jn, 9:12]), axis=1).mean()), 3), imagined_rot_deg_face=round(float(rot_err_deg(tot_im[fm], tot_true[fm]).mean()), 3) if fm.any() else None, teacher_forced_rot_deg_face=round(float(rot_err_deg(tot_tf[fm], tot_true[fm]).mean()), 3) if fm.any() else None)
            r["by_steps"][str(st)] = rr; print(name, st, json.dumps(rr["strata"]["val_face"]), rr["ranking"]["val"], rr.get("compose"), flush=True)
        res["models"][name] = r; atomic(res, AN / a.out)
    print("saved", AN / a.out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd")
    t = sub.add_parser("train"); t.add_argument("--family", choices=("mlp", "diff"), required=True); t.add_argument("--seed", type=int, default=0); t.add_argument("--roots", default="U,G,GR"); t.add_argument("--tag", default=""); t.add_argument("--width", type=int, default=256)
    t.add_argument("--frame", choices=("world", "body"), default="body"); t.add_argument("--plan8", action="store_true"); t.add_argument("--epochs", type=int, default=60); t.add_argument("--members", type=int, default=5); t.add_argument("--batch", type=int, default=512); t.add_argument("--lr", type=float, default=1e-3)
    e = sub.add_parser("eval"); e.add_argument("--models", default="mlp_s0,diff_s0"); e.add_argument("--l1", default=""); e.add_argument("--steps", default="10,25,50"); e.add_argument("--out", default="gateB.json")
    a = ap.parse_args(); train(a) if a.cmd == "train" else evaluate(a)
