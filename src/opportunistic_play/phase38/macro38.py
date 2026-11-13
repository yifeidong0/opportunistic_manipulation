"""Phase 3.8 geometry-conditioned macro model L2-38: predicts the outcome of ONE v38 primitive (prims38 parameters u) from the start state and
EXPLICIT geometry. Geometry enters exactly as in the tick model: the GeomWM31 feature builder (wm28._prep_core with contact-local features)
turns the state, the object / tool / fixture point tables (deterministic point clouds indexed by asset, no learned identity) and the
primitive's push direction into five point sets (object 96x8, tool 64x8, 16 nearest tool-object pairs x24, 12 support points x7, 8 fixture
pairs x10) and 59 scalars (COM height, twists, TCP pose, tool-in-gripper pose, SDF statistics, mass, log half-extents, fixture
presence/top/gap, local lever arms). L2-38 owns its PointEnc weights; only the table construction is shared with L1.
Inputs beyond geometry: primitive vector u (22), contact tokens at start (51), joints (13). Outputs per member: 27 continuous targets
(mean, log-variance), endpoint-type logits (8), 5 flags. Ensemble of M members with root-level bootstrap masks (between-member mean variation
= epistemic proxy; within-member variance = predictive spread). Legacy control `--idcond` adds learned object/tool embeddings (named ablation,
never promoted). Usage: see scripts/v38/gateB38.py."""
from __future__ import annotations

import hashlib, json, time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as Fn

from opportunistic_play.models import so3
from opportunistic_play.models.ensemble_world_model import BLinear
from opportunistic_play.models.wm28 import PointEnc
from opportunistic_play.models.wm31 import GeomWM31
from opportunistic_play.phase38.prims38 import ENDPOINTS, FAMILIES

N_Y, N_EP, N_FL = 27, len(ENDPOINTS), 5
XB = dict(R0=(0, 9), p0z=(9, 10), v=(10, 13), w=(13, 16), tcp=(16, 19), Rtcp=(19, 28), tcp_v=(28, 31), tcp_w=(31, 34), tool=(34, 37), Rtool=(37, 46), qpos=(46, 59), tok=(59, 110), T_GT=(110, 126), fix=(126, 135), u=(135, 157))


class FeatWM:
    """GeomWM31 used only as a geometry feature builder (tables + _prep_core); its network weights are never used."""

    def __init__(self, path, dev="cpu"):
        self.wm = GeomWM31.load(path); self.wm.cfg["local"] = True; self.wm.to(dev); self.dev = dev; self.path = str(path)

    def ensure(self, assets, tools, split=None):
        from opportunistic_play.objects import ObjectModel
        for a in assets:
            if a not in self.wm.obj_ids:
                assert split is not None, f"object {a} not in the feature tables"
                base, _, s = a.partition("@s")                                          # Phase 3.9 scaled objects are named asset@s<scale>
                self.wm.add_object(a, ObjectModel.from_spec(dict(kind="mesh", asset=base, name=a, scale=float(s) if s else 1.0, stable=split["objects"][base]["poses"])))
        for t in tools:
            self.wm.add_tool(t)
        self.wm._stack()

    def ids(self, assets, tools):
        return np.array([self.wm.obj_ids[a] for a in assets]), np.array([self.wm.tool_ids[t] for t in tools])

    @torch.no_grad()
    def features(self, X, oid, tid):
        """X (B,157) seg38 rows -> (scal (B,59), sets dict of (B,N,D)); positions are reconstructed with p0 = (0,0,p0z) (features are relative)."""
        d = self.dev; tt = lambda v: torch.as_tensor(np.asarray(v, np.float32), device=d); B = len(X); R0 = X[:, 0:9].reshape(B, 3, 3); p0 = np.zeros((B, 3), np.float32); p0[:, 2] = X[:, 9]
        com_b = np.stack([self.wm.O["com"][i] for i in oid]); com = p0 + np.einsum("bij,bj->bi", R0, com_b); T = X[:, 110:126].reshape(B, 4, 4)
        fx = np.zeros((B, 1, 8), np.float32); fx[:, 0, 0] = X[:, 134]; fx[:, 0, 1:4] = X[:, 126:129] + p0; fx[:, 0, 4:7] = X[:, 129:132]; fx[:, 0, 7] = np.arctan2(X[:, 132], X[:, 133])
        st = dict(com=tt(com), cR=tt(R0), cv=tt(X[:, 10:13]), cw=tt(X[:, 13:16]), tp=tt(X[:, 16:19] + p0), tR=tt(X[:, 19:28].reshape(B, 3, 3)), tv=tt(X[:, 28:31]), tw=tt(X[:, 31:34]), oid=torch.as_tensor(oid, device=d), tid=torch.as_tensor(tid, device=d), fix=tt(fx), gR=tt(T[:, :3, :3]), gt=tt(T[:, :3, 3]))
        d_b = X[:, 147:150]; ms = X[:, 153:154]; a = np.zeros((B, 7), np.float32); a[:, :3] = np.einsum("bij,bj->bi", R0, d_b) * ms; a[:, 6] = 1.0
        RF, scal, sets, aux = self.wm.prep(st, tt(a)); return scal, sets


class MacroNet(nn.Module):
    def __init__(self, M=5, pw=48, width=256, depth=3, n_scal=59, n_extra=86, n_pair=24, idcond=False, n_obj=64, n_tool=64):
        super().__init__(); self.M = M; self.idcond = idcond
        self.obj = PointEnc(M, 8, pw); self.tool = PointEnc(M, 8, pw); self.pair = PointEnc(M, n_pair, pw); self.sup = PointEnc(M, 7, pw); self.fix = PointEnc(M, 10, pw)
        d_in = n_scal + n_extra + 10 * pw + (16 if idcond else 0)
        if idcond:
            self.eo = nn.Embedding(n_obj, 8); self.et = nn.Embedding(n_tool, 8)
        dims = [d_in] + [width] * depth; self.layers = nn.ModuleList([BLinear(M, a, b) for a, b in zip(dims[:-1], dims[1:])])
        self.mu = BLinear(M, width, N_Y); self.lv = BLinear(M, width, N_Y); self.ep = BLinear(M, width, N_EP); self.fl = BLinear(M, width, N_FL)

    def forward(self, scal, sets, extra, oid=None, tid=None):
        """scal (M,B,59), sets (M,B,N,D), extra (M,B,86) -> mu, lv (M,B,27), ep (M,B,8), fl (M,B,5)."""
        x = torch.cat([scal, extra, self.obj(sets["obj"]), self.tool(sets["tool"]), self.pair(sets["pair"]), self.sup(sets["sup"]), self.fix(sets["fix"])], -1)
        if self.idcond:
            x = torch.cat([x, self.eo(oid)[None].expand(self.M, -1, -1), self.et(tid)[None].expand(self.M, -1, -1)], -1)
        for l in self.layers:
            x = Fn.silu(l(x))
        return self.mu(x), self.lv(x).clamp(-7, 4), self.ep(x), self.fl(x)


class MacroDiffNet(nn.Module):
    """Conditional diffusion comparator with IDENTICAL inputs: the MacroNet trunk gives a context vector per member; an epsilon-MLP predicts the noise on the
    27 normalised targets given (noisy y, timestep embedding, context); endpoint / flag heads read the context as in MacroNet. T = 100 cosine ᾱ (floor 1e-3), DDIM sampling."""

    def __init__(self, M=5, pw=48, width=256, depth=3, n_scal=59, n_extra=86, n_pair=24, T=100):
        super().__init__(); self.M = M; self.T = T; self.trunk = MacroNet(M, pw, width, depth, n_scal, n_extra, n_pair); self.eps = nn.ModuleList([BLinear(M, width + N_Y + 32, width), BLinear(M, width, width), BLinear(M, width, N_Y)])
        s_ = torch.linspace(0, 1, T + 1); ab = torch.cos((s_ + 0.008) / 1.008 * np.pi / 2) ** 2; ab = (ab / ab[0]).clamp_min(1e-3); self.register_buffer("abar", ab)

    def context(self, scal, sets, extra):
        x = torch.cat([scal, extra, self.trunk.obj(sets["obj"]), self.trunk.tool(sets["tool"]), self.trunk.pair(sets["pair"]), self.trunk.sup(sets["sup"]), self.trunk.fix(sets["fix"])], -1)
        for l in self.trunk.layers:
            x = Fn.silu(l(x))
        return x

    def temb(self, t, B):
        f = torch.exp(torch.arange(16, device=t.device) * (-np.log(1e4) / 16)); a = t.float()[:, None] * f[None]; e = torch.cat([torch.sin(a), torch.cos(a)], -1); return e[None].expand(self.M, B, 32)

    def eps_pred(self, ctx, y_t, t):
        h = torch.cat([ctx, y_t, self.temb(t, y_t.shape[1])], -1)
        for i, l in enumerate(self.eps):
            h = l(h); h = Fn.silu(h) if i < len(self.eps) - 1 else h
        return h

    @torch.no_grad()
    def sample(self, ctx, steps=10, n=1, gen=None):
        M, B, _ = ctx.shape; ts = torch.linspace(self.T - 1, 0, steps).long().to(ctx.device); out = []
        for _ in range(n):
            y = torch.randn(M, B, N_Y, device=ctx.device, generator=gen)
            for i, t in enumerate(ts):
                ab = self.abar[t]; e = self.eps_pred(ctx, y, t.expand(B)); x0 = ((y - (1 - ab).sqrt() * e) / ab.sqrt()).clamp(-4, 4); ab2 = self.abar[ts[i + 1]] if i + 1 < len(ts) else torch.tensor(1.0, device=ctx.device); y = ab2.sqrt() * x0 + (1 - ab2).sqrt() * e
            out.append(y)
        return torch.stack(out)                                               # (n, M, B, 27)


class Macro38:
    def __init__(self, feat: FeatWM, cfg):
        self.feat = feat; self.cfg = dict(dict(M=5, pw=48, width=256, depth=3, idcond=False, seed=0, loss="nll"), **cfg); torch.manual_seed(self.cfg["seed"])
        self.net = (MacroDiffNet(self.cfg["M"], self.cfg["pw"], self.cfg["width"], self.cfg["depth"]) if self.cfg.get("family") == "diff" else MacroNet(self.cfg["M"], self.cfg["pw"], self.cfg["width"], self.cfg["depth"], idcond=self.cfg["idcond"])).to(feat.dev); self.norm = None; self.log = []

    # ---------------------------------------------------------------- normalisation of extras and targets (std floor, clip +-6)
    def fit_norm(self, E, Y):
        self.norm = dict(ex_mu=E.mean(0), ex_sd=np.maximum(E.std(0), 0.1), y_mu=Y.mean(0), y_sd=np.maximum(Y.std(0), 0.05))

    def _extra(self, X):
        E = np.concatenate([X[:, 135:157], X[:, 59:110], X[:, 46:59]], 1); return np.clip((E - self.norm["ex_mu"]) / self.norm["ex_sd"], -6, 6).astype(np.float32)

    def _inputs(self, X, oid, tid):
        scal, sets = self.feat.features(X, oid, tid); M = self.cfg["M"]; d = self.feat.dev; ex = torch.as_tensor(self._extra(X), device=d)
        rep = lambda v: v[None].expand(M, *v.shape)
        return rep(scal), {k: rep(v) for k, v in sets.items()}, rep(ex), torch.as_tensor(oid, device=d), torch.as_tensor(tid, device=d)

    def forward(self, X, oid, tid):
        scal, sets, ex, o, t = self._inputs(X, oid, tid); return self.net(scal, sets, ex, o, t)

    # ---------------------------------------------------------------- training
    def train(self, D, epochs=60, batch=256, lr=1e-3, seed=0, log_every=5):
        rng = np.random.default_rng(seed); tr = np.where(D["split"] == "train")[0]; M = self.cfg["M"]; d = self.feat.dev
        roots = np.array([hashlib.sha256(g.encode()).hexdigest()[:8] for g in D["root"]]); ur = np.unique(roots[tr]); masks = np.stack([np.isin(roots, rng.choice(ur, len(ur), replace=True)) for _ in range(M)])   # root-level bootstrap per member
        self.fit_norm(np.concatenate([D["X"][tr, 135:157], D["X"][tr, 59:110], D["X"][tr, 46:59]], 1), D["Y"][tr])
        bal = float(self.cfg.get("balance", 0.0) or 0.0); masks = masks * (1.0 + bal * (D["FL"][None, :, 0] > 0.5))                      # mode balance: face-change rows up-weighted by (1 + balance)
        Yn = torch.as_tensor(np.clip((D["Y"] - self.norm["y_mu"]) / self.norm["y_sd"], -6, 6).astype(np.float32), device=d); EP = torch.as_tensor(D["EP"], device=d); FL = torch.as_tensor(D["FL"], device=d); MK = torch.as_tensor(masks.astype(np.float32), device=d)
        opt = torch.optim.Adam(self.net.parameters(), lr=lr); n_it = epochs * max(1, len(tr) // batch); sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, n_it); t0 = time.time(); it = 0
        for ep in range(epochs):
            perm = rng.permutation(tr); self.net.train(); tot = 0.0; nb = 0
            for b in range(0, len(perm), batch):
                idx = perm[b:b + batch]; y = Yn[idx][None].expand(M, -1, -1); w = MK[:, idx]
                if self.cfg.get("family") == "diff":
                    scal, sets, ex, o, t_ = self._inputs(D["X"][idx], D["oid"][idx], D["tid"][idx]); ctx = self.net.context(scal, sets, ex); lg = self.net.trunk.ep(ctx); fl = self.net.trunk.fl(ctx)
                    tt = torch.randint(0, self.net.T, (len(idx),), device=d); ab = self.net.abar[tt][None, :, None]; noise = torch.randn_like(y); y_t = ab.sqrt() * y + (1 - ab).sqrt() * noise; e = self.net.eps_pred(ctx, y_t, tt); nll = ((e - noise) ** 2).mean(-1)
                    ce = Fn.cross_entropy(lg.reshape(-1, N_EP), EP[idx][None].expand(M, -1).reshape(-1), reduction="none").reshape(M, -1); bce = Fn.binary_cross_entropy_with_logits(fl, FL[idx][None].expand(M, -1, -1), reduction="none").mean(-1)
                    L = ((nll + 0.5 * ce + 0.5 * bce) * w).sum() / w.sum().clamp_min(1.0); opt.zero_grad(set_to_none=True); L.backward(); torch.nn.utils.clip_grad_norm_(self.net.parameters(), 5.0); opt.step(); sch.step(); tot += float(L); nb += 1; it += 1; continue
                mu, lv, lg, fl = self.forward(D["X"][idx], D["oid"][idx], D["tid"][idx])
                if self.cfg.get("loss", "nll") == "huber":                           # mean trained without the learned variance (the NLL lets the model inflate the variance of hard targets instead of fitting them); variance head trained on the detached residual
                    nll = Fn.smooth_l1_loss(mu, y, reduction="none").mean(-1) + 0.1 * (0.5 * ((mu.detach() - y) ** 2 * torch.exp(-lv) + lv)).mean(-1)
                else:
                    nll = (0.5 * ((mu - y) ** 2 * torch.exp(-lv) + lv)).mean(-1)
                ce = Fn.cross_entropy(lg.reshape(-1, N_EP), EP[idx][None].expand(M, -1).reshape(-1), reduction="none").reshape(M, -1); bce = Fn.binary_cross_entropy_with_logits(fl, FL[idx][None].expand(M, -1, -1), reduction="none").mean(-1)
                L = ((nll + 0.5 * ce + 0.5 * bce) * w).sum() / w.sum().clamp_min(1.0); opt.zero_grad(set_to_none=True); L.backward(); torch.nn.utils.clip_grad_norm_(self.net.parameters(), 5.0); opt.step(); sch.step(); tot += float(L); nb += 1; it += 1
            if ep % log_every == 0 or ep == epochs - 1:
                rec = dict(epoch=ep, loss=tot / max(nb, 1), t=round(time.time() - t0, 1)); self.log.append(rec); print(json.dumps(rec), flush=True)

    # ---------------------------------------------------------------- prediction
    @torch.no_grad()
    def predict(self, X, oid, tid, batch=512):
        self.net.eval(); out = dict(mu=[], sd=[], ep=[], fl=[])
        for b in range(0, len(X), batch):
            if self.cfg.get("family") == "diff":
                scal, sets, ex, o, t_ = self._inputs(X[b:b + batch], oid[b:b + batch], tid[b:b + batch]); ctx = self.net.context(scal, sets, ex); gen = torch.Generator(device=ctx.device).manual_seed(0); S = self.net.sample(ctx, steps=self.cfg.get("steps", 10), n=self.cfg.get("n_samples", 4), gen=gen)
                mu = S.mean(0); sd = S.std(0); lg = self.net.trunk.ep(ctx); fl = self.net.trunk.fl(ctx)
                out["mu"].append(mu.cpu().numpy() * self.norm["y_sd"] + self.norm["y_mu"]); out["sd"].append(sd.cpu().numpy() * self.norm["y_sd"]); out["ep"].append(torch.softmax(lg, -1).cpu().numpy()); out["fl"].append(torch.sigmoid(fl).cpu().numpy()); continue
            mu, lv, lg, fl = self.forward(X[b:b + batch], oid[b:b + batch], tid[b:b + batch]); sd = torch.exp(0.5 * lv)
            out["mu"].append((mu.cpu().numpy() * self.norm["y_sd"] + self.norm["y_mu"])); out["sd"].append(sd.cpu().numpy() * self.norm["y_sd"]); out["ep"].append(torch.softmax(lg, -1).cpu().numpy()); out["fl"].append(torch.sigmoid(fl).cpu().numpy())
        return {k: np.concatenate(v, 1) for k, v in out.items()}                     # (M,B,...)

    def save(self, path, extra=None):
        path = Path(path); path.mkdir(parents=True, exist_ok=True); tmp = path / "model.pt.tmp"
        torch.save(dict(cfg=self.cfg, net={k: v.cpu() for k, v in self.net.state_dict().items()}, norm=self.norm, feat=self.feat.path, log=self.log, extra=extra or {}), tmp); tmp.replace(path / "model.pt")

    @classmethod
    def load(cls, path, feat=None, dev="cpu"):
        d = torch.load(Path(path) / "model.pt", map_location="cpu", weights_only=False); feat = feat or FeatWM(d["feat"], dev); m = cls(feat, d["cfg"]); m.net.load_state_dict(d["net"]); m.norm = d["norm"]; m.log = d["log"]; m.net.to(dev); return m


# -------------------------------------------------------------------- metrics (shared by all predictors; predictions as (M,B,27) or (B,27))
def rot_err_deg(pred_rv, true_rv):
    Rp = so3.exp(torch.as_tensor(pred_rv, dtype=torch.float32)); Rt = so3.exp(torch.as_tensor(true_rv, dtype=torch.float32)); return np.degrees(so3.geodesic(Rp, Rt).numpy())


def metrics(P, D, idx, name):
    """P: dict mu (M,B,27) [+ ep (M,B,8)] for rows idx. Settled rotation error (°), face-change rows, endpoint accuracy, settled position error (cm), ranking within same-start groups."""
    Y = D["Y"][idx]; mu = P["mu"].mean(0) if P["mu"].ndim == 3 else P["mu"]; face = D["FL"][idx, 0] > 0.5; out = dict(name=name, n=int(len(idx)), n_face=int(face.sum()))
    e2 = rot_err_deg(mu[:, 6:9], Y[:, 6:9]); e1 = rot_err_deg(mu[:, 0:3], Y[:, 0:3]); p2 = 100 * np.linalg.norm(mu[:, 9:12] - Y[:, 9:12], axis=1)
    out.update(rot_settled=float(e2.mean()), rot_end=float(e1.mean()), pos_settled_cm=float(p2.mean()), rot_settled_face=float(e2[face].mean()) if face.any() else None, rot_settled_nonface=float(e2[~face].mean()) if (~face).any() else None, dur_err=float(np.abs(mu[:, 24] - Y[:, 24]).mean()))
    if "ep" in P:
        ep = P["ep"].mean(0) if P["ep"].ndim == 3 else P["ep"]; out["ep_acc"] = float((ep.argmax(1) == D["EP"][idx]).mean()); out["ep_nll"] = float(-np.log(ep[np.arange(len(idx)), D["EP"][idx]] + 1e-6).mean())
    if "fl" in P:
        fl = P["fl"].mean(0) if P["fl"].ndim == 3 else P["fl"]; t = D["FL"][idx, 0] > 0.5; pr = fl[:, 0] > 0.5; out["face_recall"] = float((pr & t).sum() / max(t.sum(), 1)); out["face_precision"] = float((pr & t).sum() / max(pr.sum(), 1))
    if P["mu"].ndim == 3 and P["mu"].shape[0] > 1:
        sp = np.degrees(np.linalg.norm(P["mu"][:, :, 6:9] - mu[None, :, 6:9], axis=-1).mean(0)); from scipy.stats import spearmanr; out["err_spread_spearman"] = float(spearmanr(sp, e2).correlation); out["cov90"] = float((e2 <= 1.645 * np.maximum(sp, 1e-3) * 2).mean())
    # ranking: within same-start groups (>= 3 rows), Spearman between predicted and measured settled rotation magnitude; regret of the top-1 pick
    g = D["grp"][idx]; rho = []; reg = []; mag_p = np.degrees(np.linalg.norm(mu[:, 6:9], axis=1)); mag_t = np.degrees(np.linalg.norm(Y[:, 6:9], axis=1))
    from scipy.stats import spearmanr
    for u in np.unique(g):
        ii = np.where(g == u)[0]
        if len(ii) >= 3 and mag_t[ii].std() > 1.0:
            r = spearmanr(mag_p[ii], mag_t[ii]).correlation
            if np.isfinite(r):
                rho.append(r)
            reg.append(mag_t[ii].max() - mag_t[ii][np.argmax(mag_p[ii])])
    out.update(rank_rho=float(np.mean(rho)) if rho else None, rank_regret=float(np.mean(reg)) if reg else None, n_groups=len(reg)); return out


def no_motion(D, idx):
    mu = np.zeros((1, len(idx), N_Y), np.float32); mu[:, :, 24] = D["Y"][:, 24].mean(); return dict(mu=mu)


def load_seg(path):
    z = np.load(path, allow_pickle=False); D = {k: z[k] for k in z.files}; D["root"] = np.array([c + "|" + g.split("|")[1] for c, g in zip(D["ctx"], D["grp"])]); return D
