"""Phase 5.8 Gate B: geometry-conditioned outcome models (EXECUTION_58 Gate B; DECISIONS_58 I15-I16).

Data: the Gate B per-tick candidate sets (scripts/v58/data58.py gb) and their outcome-model pools / geometry (scripts/v58/geom58.py). Training =
the training split (root % 8 != 7) of the three training combinations c (foam brick + Phillips), d (ink box + marker), e (cosmetics box + wrench),
equalised to the smallest per-combination count by root order; in-domain validation = their root % 8 == 7 split; held-out test = every candidate
of combination a (wood block + flat screwdriver; object and tool unseen in training).
Geometry levels (identical for both families; same point counts, subsampling augmentation and normalisation for G2 / G3):
  G0  none (the 705-d outcome-model features only)
  G1  + global vector (6): hull extents / 0.1 m, mass, tool tip reach / 0.1 m, grasp width / 0.01 m
  G2  + separate PointNet embeddings z_o, z_t, z_f (32 each) of the object (body frame, COM-centred), held tool (TCP frame) and rail (box frame)
      surface points with normals (256 / 256 / 128 points; training: a random 75 % of the points per step)
  G3  G2 + PointNet embedding (32) of the candidate's local contact patch and support patch (16 + 16 points in frame F) + contact normal / tangent (6)
Families: o_mlp = the C_all recipe (pc55b.Net face head, 3 members 512 x 3, 6 000 steps, batch 256, 25 % face-change batches; one geometry encoder
per member, input = [features | z]); o_dit = the DIT_a recipe (dit57.DiT57 h192 d4, 6 000 steps, batch 256, EMA 0.999) with one extra token per
geometry part (G1: 1, G2: 3, G3: 4).
  python scripts/v58/trainb58.py train --family o_mlp --level 2 --tag GB_O_MLP_G2      -> results/phase_5_8/models/<tag>/model.pt (checkpoint every 1 000 steps)
  python scripts/v58/trainb58.py eval --tags GB_O_MLP_G0,...                           -> results/phase_5_8/analysis/gateB_offline.json"""
import argparse, copy, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as Fn

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v57"); sys.path.insert(0, "scripts/v58")
import dit57 as D7
import pc55b as PC

DATA = Path("results/phase_5_8/data"); MD = Path("results/phase_5_8/models"); TRAIN_C = ("c_FB_phillips", "d_OD_marker", "e_CP_wrench"); HELD = "a_B2_flat"
GDIMS = {0: [], 1: [6], 2: [32, 32, 32], 3: [32, 32, 32, 38]}


def atomic_save(obj, path):
    torch.save(obj, str(path) + ".tmp"); os.replace(str(path) + ".tmp", path)


# ------------------------------------------------------------------------------------------------------------------------------ geometry
class PEnc(nn.Module):
    def __init__(self, d_in, w=64, d_out=32):
        super().__init__(); self.f = nn.Sequential(nn.Linear(d_in, w), nn.SiLU(), nn.Linear(w, w), nn.SiLU()); self.o = nn.Linear(2 * w, d_out)

    def forward(self, x):
        h = self.f(x); return self.o(torch.cat([h.max(-2).values, h.mean(-2)], -1))


class GeoEnc(nn.Module):
    """(combo id, per-combination clouds, per-candidate patch / normal-tangent) -> z (B, sum(GDIMS[level]))."""

    def __init__(self, level, keep=0.75):
        super().__init__(); self.level = level; self.keep = keep
        if level >= 2:
            self.eo, self.et, self.ef = PEnc(6), PEnc(6), PEnc(6)
        if level >= 3:
            self.ep = PEnc(7)

    def _cloud(self, enc, P):
        if self.training:
            P = P[:, torch.randperm(P.shape[1], device=P.device)[:int(self.keep * P.shape[1])]]
        return enc(torch.cat([P[..., :3] / 0.1, P[..., 3:]], -1))

    def forward(self, cid, clouds, patch=None, nt=None):
        if self.level == 0:
            return torch.zeros(len(cid), 0, device=cid.device)
        if self.level == 1:
            return clouds["g1"][cid]
        z = [self._cloud(self.eo, clouds["obj"])[cid], self._cloud(self.et, clouds["tool"])[cid], self._cloud(self.ef, clouds["fix"])[cid]]
        if self.level >= 3:
            fl = torch.cat([torch.ones(16), torch.zeros(16)]).to(patch.device)[None, :, None].expand(patch.shape[0], 32, 1)
            pp = patch
            if self.training:
                ix = torch.randperm(32, device=patch.device)[:int(self.keep * 32)]; pp = patch[:, ix]; fl = fl[:, ix]
            z += [self.ep(torch.cat([pp, fl], -1)), nt]
        return torch.cat(z, -1)


class OGeoMLP(nn.Module):
    def __init__(self, d_in, level, members=3):
        super().__init__(); self.level = level; dg = sum(GDIMS[level])
        self.geo = nn.ModuleList([GeoEnc(level) for _ in range(members)]); self.nets = nn.ModuleList([PC.Net(d_in + dg, "face", h=512, depth=3) for _ in range(members)])

    def member(self, k, xn, cid, clouds, patch, nt):
        return self.nets[k](torch.cat([xn, self.geo[k](cid, clouds, patch, nt)], -1))


class DiTGeo(D7.DiT57):
    """DiT57 with one extra token per geometry part; the geometry vector z is appended to the 705 normalised features (xn = [x | z])."""

    def __init__(self, level=0, **kw):
        super().__init__(**kw); h = self.cfg["h"]; self.cfg["level"] = level; self.gdims = GDIMS[level]; self.gin = nn.ModuleList([nn.Linear(d, h) for d in self.gdims])
        base = self.type_ids[:-1].tolist(); types = base + [len(D7.SEGS) + 1] * len(self.gdims) + [len(D7.SEGS)]; self.type_ids = torch.tensor(types); self.N = len(types)
        self.type_emb = nn.Embedding(len(D7.SEGS) + 2, h); self.pos = nn.Parameter(torch.zeros(self.N, h)); nn.init.normal_(self.pos, std=0.02)

    def trunk(self, xn, y, t, query):
        B = xn.shape[0]; parts = []; o = 0
        for name, n, d in D7.SEGS:
            parts.append(self.enc[name](xn[:, o:o + n * d].reshape(B, n, d))); o += n * d
        for lin, d in zip(self.gin, self.gdims):
            parts.append(lin(xn[:, o:o + d])[:, None]); o += d
        parts.append((torch.zeros(B, 1, self.cfg["h"], device=xn.device, dtype=xn.dtype) if query else self.yin(y)[:, None]))
        x = torch.cat(parts, 1) + self.type_emb(self.type_ids.to(xn.device))[None] + self.pos[None]
        x = torch.cat([x[:, :-1], x[:, -1:] + self.flag.weight[int(query)]], 1); c = self.temb(D7.sinusoid(t, T=self.T))
        for b in self.blocks:
            x = b(x, c)
        s, sc = self.ada_f(Fn.silu(c))[:, None].chunk(2, -1); return self.nf(x) * (1 + sc) + s


class DitBox(nn.Module):
    def __init__(self, level):
        super().__init__(); self.dit = DiTGeo(level=level); self.geo = GeoEnc(level)


# ------------------------------------------------------------------------------------------------------------------------------ data
def combo_data(c):
    D = torch.load(DATA / f"gb58_{c}.pt", weights_only=False); P = torch.load(DATA / f"pool58_{c}.pt", weights_only=False); g = np.load(DATA / f"geom58_{c}.npz")
    return D, P, g


def clouds_of(gs, dev):
    return dict(g1=torch.as_tensor(np.stack([g["G1"] for g in gs]), device=dev), obj=torch.as_tensor(np.stack([g["obj"] for g in gs]), device=dev),
                tool=torch.as_tensor(np.stack([g["tool"] for g in gs]), device=dev), fix=torch.as_tensor(np.stack([g["fix"] for g in gs]), device=dev))


def training_rows():
    """Per training combination: episode indices of the training split, equalised to the smallest count by root order (DECISIONS_58 I4)."""
    per = {}
    for c in TRAIN_C:
        D = torch.load(DATA / f"gb58_{c}.pt", weights_only=False); ep = np.where(D["split"] == "train")[0]; per[c] = ep[np.argsort(D["root"][ep], kind="stable")]
    n = min(len(v) for v in per.values()); return {c: np.sort(v[:n]) for c, v in per.items()}, n


def stack_rows(rows):
    X, Y, cid, patch, nt, gs = [], [], [], [], [], []
    for k, c in enumerate(TRAIN_C):
        D, P, g = combo_data(c); e = rows[c]; X.append(P["X"][D["pool"][e]]); Y += [P["Y"][i] for i in D["pool"][e]]; cid.append(np.full(len(e), k)); patch.append(g["patch"][e]); nt.append(g["nt"][e]); gs.append(g)
    return np.concatenate(X), Y, np.concatenate(cid), np.concatenate(patch), np.concatenate(nt), gs


# ------------------------------------------------------------------------------------------------------------------------------ training
def train(a):
    out = MD / a.tag; out.mkdir(parents=True, exist_ok=True)
    if (out / "model.pt").exists():
        print("exists", a.tag); return
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); t0 = time.time(); torch.manual_seed(a.seed); np.random.seed(a.seed)
    rows, n_per = training_rows(); X, Y, cid, patch, nt, gs = stack_rows(rows); mu = X.mean(0); sd = X.std(0).clip(1e-2)
    xt = torch.as_tensor(np.clip((X - mu) / sd, -8, 8), dtype=torch.float32, device=dev); cl = clouds_of(gs, dev); ct = torch.as_tensor(cid, device=dev); pt = torch.as_tensor(patch, device=dev); ntt = torch.as_tensor(nt, device=dev)
    isf = np.array([y["mode"] == 3 for y in Y]); w = np.where(isf, 0.25 / max(1, isf.sum()), 0.75 / max(1, (~isf).sum())); brng = np.random.default_rng(a.seed); gen = torch.Generator(device=dev).manual_seed(a.seed)
    info = dict(n_per_combo=int(n_per), n=int(len(Y)), face=int(isf.sum()), combos=list(TRAIN_C), level=a.level, family=a.family); ck = out / "train_ckpt.pt"; log = []; step0 = 0
    if a.family == "o_mlp":
        T = lambda k, dt: torch.as_tensor(np.stack([y[k] for y in Y]) if k in ("res6", "rel6", "dcom") else np.array([y[k] for y in Y]), dtype=dt, device=dev)
        yt = {k: T(k, torch.long if k in ("mode", "face") else torch.float32) for k in ("mode", "face", "lost", "res6", "rel6", "dcom")}
        model = OGeoMLP(xt.shape[1], a.level).to(dev); opts = [torch.optim.AdamW(list(model.nets[k].parameters()) + list(model.geo[k].parameters()), lr=3e-4, weight_decay=1e-4) for k in range(3)]
        if ck.exists():
            S = torch.load(ck, weights_only=False, map_location=dev); model.load_state_dict(S["model"]); [o.load_state_dict(s) for o, s in zip(opts, S["opts"])]; brng.bit_generator.state = S["brng"]; gen.set_state(S["gen"].cpu()); log = S["log"]; step0 = S["step"]
        for step in range(step0, a.steps):
            lr_ = 3e-4 * min(1.0, (step + 1) / 300) * (0.5 * (1 + np.cos(np.pi * step / a.steps)) * 0.95 + 0.05)
            for k, o in enumerate(opts):
                b = torch.as_tensor(brng.choice(len(Y), 256, p=w), device=dev)
                for gp in o.param_groups:
                    gp["lr"] = lr_
                model.train(); L = PC.losses(model.member(k, xt[b], ct[b], cl, pt[b], ntt[b]), {kk: v[b] for kk, v in yt.items()}, "face").mean(); o.zero_grad(); L.backward()
                torch.nn.utils.clip_grad_norm_(list(model.nets[k].parameters()) + list(model.geo[k].parameters()), 1.0); o.step()
            if step % 1000 == 0 or step == a.steps - 1:
                log.append(dict(step=step, loss=float(L))); print(a.tag, json.dumps(log[-1]), round(time.time() - t0), "s", flush=True)
            if (step + 1) % 1000 == 0 and step + 1 < a.steps:
                atomic_save(dict(model=model.state_dict(), opts=[o.state_dict() for o in opts], brng=brng.bit_generator.state, gen=gen.get_state(), log=log, step=step + 1), ck)
        params = sum(p.numel() for p in model.parameters()); blob = dict(family="o_mlp", level=a.level, state={k: v.cpu() for k, v in model.state_dict().items()}, d_in=int(xt.shape[1]), mu=mu, sd=sd)
    else:
        yy = np.concatenate([np.stack([y["dcom"] for y in Y]), np.stack([y["rel6"] for y in Y])], 1).astype(np.float64); lost = np.array([y["lost"] for y in Y], np.float32)
        y_mu = yy[lost < 0.5].mean(0); y_sd = yy[lost < 0.5].std(0).clip(0.05); yt = torch.as_tensor((yy - y_mu) / y_sd, dtype=torch.float32, device=dev); lt = torch.as_tensor(lost, device=dev)
        model = DitBox(a.level).to(dev); ema = copy.deepcopy(model).eval(); opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
        if ck.exists():
            S = torch.load(ck, weights_only=False, map_location=dev); model.load_state_dict(S["net"]); ema.load_state_dict(S["ema"]); opt.load_state_dict(S["opt"]); brng.bit_generator.state = S["brng"]; gen.set_state(S["gen"].cpu()); log = S["log"]; step0 = S["step"]
        win = []
        for step in range(step0, a.steps):
            b = torch.as_tensor(brng.choice(len(Y), 256, p=w), device=dev); lr_ = 3e-4 * min(1.0, (step + 1) / 300) * (0.5 * (1 + np.cos(np.pi * step / a.steps)) * 0.95 + 0.05)
            for gp in opt.param_groups:
                gp["lr"] = lr_
            model.train(); xf = torch.cat([xt[b], model.geo(ct[b], cl, pt[b], ntt[b])], -1); L, Ld, Lb = D7.losses(model.dit, xf, yt[b], lt[b], gen); opt.zero_grad(); L.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step()
            dec = min(0.999, (1 + step) / (10 + step))
            with torch.no_grad():
                for pe, pm in zip(ema.parameters(), model.parameters()):
                    pe.mul_(dec).add_(pm.detach(), alpha=1 - dec)
            win.append((float(L), float(Ld), float(Lb)))
            if (step + 1) % 1000 == 0 or step == a.steps - 1:
                m = np.mean(win, 0); win = []; log.append(dict(step=step + 1, loss=float(m[0]), diff=float(m[1]), bce=float(m[2]))); print(a.tag, json.dumps(log[-1]), round(time.time() - t0), "s", flush=True)
            if (step + 1) % 1000 == 0 and step + 1 < a.steps:
                atomic_save(dict(net=model.state_dict(), ema=ema.state_dict(), opt=opt.state_dict(), brng=brng.bit_generator.state, gen=gen.get_state(), log=log, step=step + 1), ck)
        params = sum(p.numel() for p in model.parameters()); blob = dict(family="o_dit", level=a.level, state={k: v.cpu() for k, v in ema.state_dict().items()}, d_in=int(xt.shape[1]), mu=mu, sd=sd, y_mu=y_mu, y_sd=y_sd, cfg=model.dit.cfg)
    blob.update(params=int(params), log=log, info=info, args=vars(a), train_wall_s=round(time.time() - t0, 1)); atomic_save(blob, out / "model.pt"); ck.unlink(missing_ok=True)
    print("TRAINB58_DONE", a.tag, "params", params, "wall", blob["train_wall_s"], flush=True)


# ------------------------------------------------------------------------------------------------------------------------------ evaluation
def load(tag, dev="cpu"):
    B = torch.load(MD / tag / "model.pt", weights_only=False, map_location="cpu")
    m = OGeoMLP(B["d_in"], B["level"]) if B["family"] == "o_mlp" else DitBox(B["level"])
    m.load_state_dict(B["state"]); return m.to(dev).eval(), B


@torch.no_grad()
def predict(model, B, X, Yv, cl, cid, patch, nt, dev="cpu"):
    xn = torch.as_tensor(np.clip((X - B["mu"]) / B["sd"], -8, 8), dtype=torch.float32, device=dev); ct = torch.as_tensor(cid, device=dev); pt = torch.as_tensor(patch, device=dev); ntt = torch.as_tensor(nt, device=dev)
    if B["family"] == "o_mlp":
        return PC.decode(torch.stack([model.member(k, xn, ct, cl, pt, ntt) for k in range(len(model.nets))]).cpu(), Yv, "face")
    xf = torch.cat([xn, model.geo(ct, cl, pt, ntt)], -1); pl = D7.p_lost(model.dit, xf).cpu().numpy(); ys = D7.sample(model.dit, xf, K=8, steps=10, seed=0)
    com, Rm = D7.decode_samples(ys, Yv, B["y_mu"], B["y_sd"]); return D7.pc_dict(com, Rm, pl)


def evaluate(a):
    import eval58 as E
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); outp = Path(a.out); res = json.loads(outp.read_text()) if outp.exists() else {}
    for tag in a.tags.split(","):
        if tag in res or not (MD / tag / "model.pt").exists():
            continue
        model, B = load(tag, dev); r = dict(tag=tag, family=B["family"], level=B["level"], params=B["params"], train_wall_s=B["train_wall_s"], n_per_combo=B["info"]["n_per_combo"])
        for c in TRAIN_C + (HELD,):
            D, P, g = combo_data(c); e = np.arange(len(D["pool"])) if c == HELD else np.where(D["split"] == "val")[0]; Yv = [P["Y"][i] for i in D["pool"][e]]
            Pr = predict(model, B, P["X"][D["pool"][e]], Yv, clouds_of([g], dev), np.zeros(len(e), int), g["patch"][e], g["nt"][e], dev); r[c] = dict(split="all (held-out combination)" if c == HELD else "val", n=int(len(e)), **E.terminal_metrics(P["G"], Yv, Pr))
        res[tag] = r; outp.parent.mkdir(parents=True, exist_ok=True); tmp = outp.with_suffix(".tmp"); tmp.write_text(json.dumps(res, indent=1, default=float)); os.replace(tmp, outp); print(tag, "evaluated", flush=True)
    print("EVALB58_DONE")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["train", "eval"]); ap.add_argument("--family", choices=["o_mlp", "o_dit"]); ap.add_argument("--level", type=int, default=0)
    ap.add_argument("--tag"); ap.add_argument("--tags"); ap.add_argument("--steps", type=int, default=6000); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="results/phase_5_8/analysis/gateB_offline.json"); a = ap.parse_args()
    train(a) if a.mode == "train" else evaluate(a)
