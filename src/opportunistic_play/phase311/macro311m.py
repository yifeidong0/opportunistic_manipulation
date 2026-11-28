"""Phase 3.11 step 2/3 of the user's repair plan (2026-11-17 23:16): a CONTACT-MODE-CONDITIONED macro model (L2-311M) that does not average
different contact outcomes, with an optional ranking auxiliary loss. Development model; not used by any frozen controller.

Modes (from the executed segment, no names): 0 = settled without a support change (released / handoff), 1 = support change (the gravity
direction in the object frame changed bin, any endpoint), 2 = interrupted without a support change (no contact, aborted, timeout, safety,
lost, stalled). The network is the Phase 3.8 / 3.11 MacroNet trunk (geometry encoders, no identity) with K = 3 outcome heads (settled pose
change, TCP motion, duration, ... = the 27 targets of Macro38, each with its own variance) and a mode classifier; the endpoint and flag
heads are kept. Loss: Huber on the TRUE mode's head only (+ the detached-variance term of Macro38's Huber recipe) + cross-entropy of the
mode classifier + the endpoint / flag terms, with the same root-level bootstrap ensemble and support-change balance. Prediction returns the
mode probabilities and the per-mode outcomes; the physical state stays the main objective.
Ranking auxiliary (lambda_rank > 0): mini-batches are unions of whole same-start sibling groups (the K branches executed from one restored
state in play); for sibling pairs whose measured settled rotation magnitudes differ by > 10 deg, a logistic pairwise loss on the predicted
expected magnitude E_k[p_k |rot_k|] (temperature 10 deg). This is the quantity the registered ranking metric (macro38.metrics) scores.
Historical initialisation: trunk, encoders, endpoint / flag heads from the Phase 3.8 checkpoint as Macro311.init_from_38; every mode head
starts as a copy of the historical outcome head (so the untrained model equals the historical one); the mode classifier starts at zero."""
from __future__ import annotations

import hashlib, json, time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as Fn

from opportunistic_play.models.ensemble_world_model import BLinear
from opportunistic_play.phase38.macro38 import N_EP, N_Y, FeatWM, MacroNet
from opportunistic_play.phase311.macro311 import N_EXTRA311, Macro311

K_MODES = 3
INTERRUPTED = (2, 3, 4, 5, 6, 7)          # ENDPOINTS indices: lost, stalled, aborted, timeout, safety, no_contact


def modes(D, mode_def="coarse"):
    """coarse (K = 3): 0 settled without a support change, 1 support change, 2 interrupted. axis (K = 8): 0 settled without a support change,
    1 interrupted, 2-7 support change classified by the dominant axis and sign of the settled rotation vector in the start object frame
    (+x, -x, +y, -y, +z, -z), i.e. which way the object tipped."""
    face = D["FL"][:, 0] > 0.5; intr = np.isin(D["EP"], INTERRUPTED)
    if mode_def == "coarse":
        return np.where(face, 1, np.where(intr, 2, 0)).astype(np.int64)
    rv = D["Y"][:, 6:9]; ax = np.abs(rv).argmax(1); sg = (rv[np.arange(len(rv)), ax] < 0).astype(np.int64); cls = 2 + 2 * ax + sg
    return np.where(face, cls, np.where(intr, 1, 0)).astype(np.int64)


class MacroNetM(MacroNet):
    def __init__(self, M, pw, width, depth, n_extra, K=K_MODES):
        super().__init__(M, pw, width, depth, n_extra=n_extra); self.K = K
        self.mu = BLinear(M, width, K * N_Y); self.lv = BLinear(M, width, K * N_Y); self.mode = BLinear(M, width, K)
        with torch.no_grad():
            self.mode.W.zero_(); self.mode.b.zero_()

    def forward(self, scal, sets, extra, oid=None, tid=None):
        x = torch.cat([scal, extra, self.obj(sets["obj"]), self.tool(sets["tool"]), self.pair(sets["pair"]), self.sup(sets["sup"]), self.fix(sets["fix"])], -1)
        for l in self.layers:
            x = Fn.silu(l(x))
        Mb = x.shape[:2]; mu = self.mu(x).reshape(*Mb, self.K, N_Y); lv = self.lv(x).reshape(*Mb, self.K, N_Y).clamp(-7, 4)
        return mu, lv, self.ep(x), self.fl(x), self.mode(x)


def tip_prior(X):
    """Geometric prior of the tip direction (axis mode classes 2-7) from the commanded fall / push direction: the object rotates about
    z x d (world), i.e. about z_b x d_b in the start object frame (z_b = the world up axis in the object frame = third row of R0;
    d_b = u_vec dims 12-14, body frame). Returns (B, 6) one-hot (zeros when the parameter vector has no direction) and the family index."""
    R0 = X[:, 0:9].reshape(-1, 3, 3); zb = R0[:, 2, :]; db = X[:, 147:150]; ub = np.cross(zb, db); n = np.linalg.norm(ub, axis=1)
    ax = np.abs(ub).argmax(1); sg = (ub[np.arange(len(ub)), ax] < 0).astype(np.int64); oh = np.zeros((len(X), 6), np.float32); ok = n > 0.3
    oh[np.where(ok)[0], (2 * ax + sg)[ok]] = 1.0; return oh


class Macro311M(Macro311):
    def __init__(self, feat: FeatWM, cfg):
        cfg = dict(dict(M=3, pw=48, width=256, depth=3, idcond=False, seed=0, loss="huber", K=K_MODES, lambda_rank=0.0, tau_deg=10.0, margin_deg=10.0, family="mode", mode_def="coarse"), **cfg); self.feat = feat; self.cfg = cfg; torch.manual_seed(cfg["seed"])
        self.net = MacroNetM(cfg["M"], cfg["pw"], cfg["width"], cfg["depth"], N_EXTRA311, cfg["K"]).to(feat.dev); self.norm = None; self.log = []; self._Xtr = None
        if cfg.get("prior"):
            # learnable weight (one per ensemble member, initialised at 1) of the geometric tip prior added to the tip-direction mode logits
            self.net.w_prior = torch.nn.Parameter(torch.ones(cfg["M"], 1, 1, device=feat.dev))

    def init_from_38(self, path38):
        d = torch.load(Path(path38) / "model.pt", map_location="cpu", weights_only=False); W = d["net"]; M = self.cfg["M"]; K = self.cfg["K"]; sd = self.net.state_dict()
        for k, v in W.items():
            v = v[:M].clone()
            if k == "layers.0.W":
                new = torch.zeros_like(sd[k]); new[:, :81] = v[:, :81]; new[:, 87:] = v[:, 81:]; v = new
            elif k.split(".")[0] in ("mu", "lv"):
                v = torch.cat([v] * K, -1)
            assert v.shape == sd[k].shape, (k, v.shape, sd[k].shape)
            sd[k] = v
        self.net.load_state_dict(sd); n = d["norm"]; ex_mu = np.zeros(N_EXTRA311, np.float32); ex_sd = np.ones(N_EXTRA311, np.float32)
        ex_mu[:22] = n["ex_mu"][:22]; ex_sd[:22] = n["ex_sd"][:22]; ex_mu[28:] = n["ex_mu"][22:]; ex_sd[28:] = n["ex_sd"][22:]
        self.norm = dict(ex_mu=ex_mu, ex_sd=ex_sd, y_mu=np.asarray(n["y_mu"]), y_sd=np.asarray(n["y_sd"])); self.keep_norm = True; self.cfg["init_from"] = str(path38)

    def forward(self, X, oid, tid):
        mu, lv, lg, fl, ml = super().forward(X, oid, tid)
        if self.cfg.get("prior") and self.cfg.get("K") == 8:
            pr = torch.as_tensor(tip_prior(np.asarray(X)), device=ml.device); ml = torch.cat([ml[..., :2], ml[..., 2:] + self.net.w_prior * pr[None]], -1)
        return mu, lv, lg, fl, ml

    def _mag_deg(self, mu_n):
        """Settled rotation magnitude (deg) of normalised targets (...,27)."""
        ys = torch.as_tensor(self.norm["y_sd"][6:9], device=mu_n.device, dtype=mu_n.dtype); ym = torch.as_tensor(self.norm["y_mu"][6:9], device=mu_n.device, dtype=mu_n.dtype)
        return torch.rad2deg(torch.linalg.norm(mu_n[..., 6:9] * ys + ym, dim=-1))

    def train(self, D, epochs=20, batch=256, lr=3e-4, seed=0, log_every=5):
        self._Xtr = D["X"][D["split"] == "train"]
        rng = np.random.default_rng(seed); tr = np.where(D["split"] == "train")[0]; M = self.cfg["M"]; d = self.feat.dev; K = self.cfg["K"]
        roots = np.array([hashlib.sha256(g.encode()).hexdigest()[:8] for g in D["root"]]); ur = np.unique(roots[tr]); masks = np.stack([np.isin(roots, rng.choice(ur, len(ur), replace=True)) for _ in range(M)])
        if self.norm is None:
            self.fit_norm(None, D["Y"][tr])
        bal = float(self.cfg.get("balance", 0.0) or 0.0); masks = masks * (1.0 + bal * (D["FL"][None, :, 0] > 0.5))
        Yn = torch.as_tensor(np.clip((D["Y"] - self.norm["y_mu"]) / self.norm["y_sd"], -6, 6).astype(np.float32), device=d); EP = torch.as_tensor(D["EP"], device=d); FL = torch.as_tensor(D["FL"], device=d); MK = torch.as_tensor(masks.astype(np.float32), device=d)
        MO = torch.as_tensor(modes(D, self.cfg.get("mode_def", "coarse")), device=d); TMAG = torch.as_tensor(np.degrees(np.linalg.norm(D["Y"][:, 6:9], axis=1)).astype(np.float32), device=d)
        grp = D["grp_key"]; groups = {}
        for i in tr:
            groups.setdefault(grp[i], []).append(i)
        G = list(groups.values()); lam = float(self.cfg["lambda_rank"]); tau = float(self.cfg["tau_deg"]); mg = float(self.cfg["margin_deg"])
        opt = torch.optim.Adam(self.net.parameters(), lr=lr); n_it = epochs * max(1, len(tr) // batch); sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, n_it); t0 = time.time()
        for ep in range(epochs):
            order = rng.permutation(len(G)); batches = []; cur = []
            for gi in order:
                cur += G[gi]
                if len(cur) >= batch:
                    batches.append(np.array(cur)); cur = []
            if cur:
                batches.append(np.array(cur))
            self.net.train(); tot = 0.0; trk = 0.0; nb = 0
            for idx in batches:
                y = Yn[idx][None].expand(M, -1, -1); w = MK[:, idx]; mo = MO[idx]
                mu, lv, lg, fl, ml = self.forward(D["X"][idx], D["oid"][idx], D["tid"][idx])
                sel = mo[None, :, None, None].expand(M, -1, 1, N_Y); mu_t = mu.gather(2, sel).squeeze(2); lv_t = lv.gather(2, sel).squeeze(2)
                nll = Fn.smooth_l1_loss(mu_t, y, reduction="none").mean(-1) + 0.1 * (0.5 * ((mu_t.detach() - y) ** 2 * torch.exp(-lv_t) + lv_t)).mean(-1)
                cem = Fn.cross_entropy(ml.reshape(-1, K), mo[None].expand(M, -1).reshape(-1), reduction="none").reshape(M, -1)
                ce = Fn.cross_entropy(lg.reshape(-1, N_EP), EP[idx][None].expand(M, -1).reshape(-1), reduction="none").reshape(M, -1); bce = Fn.binary_cross_entropy_with_logits(fl, FL[idx][None].expand(M, -1, -1), reduction="none").mean(-1)
                L = ((nll + 1.0 * cem + 0.5 * ce + 0.5 * bce) * w).sum() / w.sum().clamp_min(1.0)
                if lam > 0:
                    s = (torch.softmax(ml, -1) * self._mag_deg(mu)).sum(-1)                                   # (M,B) expected settled rotation magnitude
                    gk = np.array([hash(grp[i]) for i in idx]); same = torch.as_tensor(gk[:, None] == gk[None, :], device=d); t = TMAG[idx]
                    dt = t[:, None] - t[None, :]; pm = same & (dt > mg)
                    if pm.any():
                        ds = s[:, :, None] - s[:, None, :]; Lr = Fn.softplus(-ds / tau)[:, pm].mean(); L = L + lam * Lr; trk += float(Lr)
                opt.zero_grad(set_to_none=True); L.backward(); torch.nn.utils.clip_grad_norm_(self.net.parameters(), 5.0); opt.step(); sch.step(); tot += float(L); nb += 1
            if ep % log_every == 0 or ep == epochs - 1:
                rec = dict(epoch=ep, loss=tot / max(nb, 1), rank=trk / max(nb, 1), t=round(time.time() - t0, 1)); self.log.append(rec); print(json.dumps(rec), flush=True)
        self._Xtr = None

    def fit_norm(self, E, Y):
        if getattr(self, "keep_norm", False):
            return
        from opportunistic_play.phase311.macro311 import extra_raw
        E2 = extra_raw(self._Xtr); self.norm = dict(ex_mu=E2.mean(0), ex_sd=np.maximum(E2.std(0), 0.1), y_mu=Y.mean(0), y_sd=np.maximum(Y.std(0), 0.05))

    @torch.no_grad()
    def predict(self, X, oid, tid, batch=512):
        """mu_modes (M,B,K,27), pk (M,B,K), and three point predictions for the shared metrics: mu_top (the most probable mode's outcome,
        mode chosen by the member-mean probability), mu_avg (probability-weighted average = what an averaging model would output), ep, fl."""
        self.net.eval(); out = dict(mu_modes=[], pk=[], ep=[], fl=[])
        for b in range(0, len(X), batch):
            mu, lv, lg, fl, ml = self.forward(X[b:b + batch], oid[b:b + batch], tid[b:b + batch])
            out["mu_modes"].append(mu.cpu().numpy() * self.norm["y_sd"] + self.norm["y_mu"]); out["pk"].append(torch.softmax(ml, -1).cpu().numpy()); out["ep"].append(torch.softmax(lg, -1).cpu().numpy()); out["fl"].append(torch.sigmoid(fl).cpu().numpy())
        o = {k: np.concatenate(v, 1) for k, v in out.items()}; top = o["pk"].mean(0).argmax(-1)
        o["mu_top"] = np.take_along_axis(o["mu_modes"], top[None, :, None, None].repeat(o["mu_modes"].shape[0], 0), 2)[:, :, 0]; o["mu_avg"] = (o["pk"][..., None] * o["mu_modes"]).sum(2); o["mu"] = o["mu_top"]
        return o

    @classmethod
    def load(cls, path, feat=None, dev="cpu"):
        d = torch.load(Path(path) / "model.pt", map_location="cpu", weights_only=False); feat = feat or FeatWM(d["feat"], dev); m = cls(feat, d["cfg"]); m.net.load_state_dict(d["net"]); m.norm = d["norm"]; m.log = d["log"]; m.keep_norm = True; m.net.to(dev); return m
