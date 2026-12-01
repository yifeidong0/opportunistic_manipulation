"""Phase 6.1 default model (EXECUTION_61 §7, DECISIONS_61 D3): outcome DiT (DIT_a recipe of scripts/v57/dit57.py, via the geometry-token
variant scripts/v58/trainb58.DiTGeo at level 2) conditioned on PointNet embeddings (32-d each) of the object, the held tool with its grasp
(TCP frame) and the fixture (box frame) from results/phase_6_1/geom61.npz; the planning-time 705-d features carry the scene state (poses,
fixture pose, history, candidate). Unlike trainb58 (one cloud set per combination), the three parts are indexed separately per sample and only
the clouds present in a batch are encoded.
Data: all shards (scripts/v61/shard61.py) or, with --milestone m, only the roots listed in results/phase_6_1/snapshots/L<m>.json, capped at
exactly m transitions per cell (first m in root / decision / candidate order; data-size ablation). Validation: about 3 % of roots (sha256(cell|task|root) % 32 == 7) held out from training, reported. Steps = clip(N / 8, 8 000, 40 000), batch 256, EMA 0.999,
25 % face-change batches, checkpoint every 1 000 steps (resumable).
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v61/train61.py --tag D61_t<k> [--milestone 100]   -> results/phase_6_1/models/<tag>/model.pt"""
import argparse, copy, glob, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v57"); sys.path.insert(0, "scripts/v58")
import dit57 as D7
import pc55b as PC
import trainb58 as TB

SH = Path("results/phase_6_1/shards"); MD = Path("results/phase_6_1/models"); GEO = Path("results/phase_6_1/geom61.npz")


class Geo61(nn.Module):
    """Separate PointNet encoders for object / tool+grasp / fixture; z = [z_o | z_t | z_f] (96)."""

    def __init__(self, keep=0.75):
        super().__init__(); self.keep = keep; self.eo, self.et, self.ef = TB.PEnc(6), TB.PEnc(6), TB.PEnc(6)

    def _enc(self, enc, table, ids):
        u, inv = torch.unique(ids, return_inverse=True); P = table[u]
        if self.training:
            P = P[:, torch.randperm(P.shape[1], device=P.device)[:int(self.keep * P.shape[1])]]
        return enc(torch.cat([P[..., :3] / 0.1, P[..., 3:]], -1))[inv]

    def forward(self, oid, gid, fid, T):
        return torch.cat([self._enc(self.eo, T["obj"], oid), self._enc(self.et, T["tool"], gid), self._enc(self.ef, T["fix"], fid)], -1)


class Box61(nn.Module):
    def __init__(self):
        super().__init__(); self.dit = TB.DiTGeo(level=2); self.geo = Geo61()


class Ens61(nn.Module):
    """Outcome ensemble MLP (pc55b C_all face head) with the same PointNet geometry: 3 members, each its own Geo61 + PC.Net(705 + 96)."""

    def __init__(self, d_in=705, members=3):
        super().__init__(); self.geos = nn.ModuleList([Geo61() for _ in range(members)]); self.nets = nn.ModuleList([PC.Net(d_in + 96, "face", h=512, depth=3) for _ in range(members)])

    def member(self, k, xn, oid, gid, fid, T):
        return self.nets[k](torch.cat([xn, self.geos[k](oid, gid, fid, T)], -1))


def make_model(family):
    return Box61() if family == "o_dit" else Ens61()


def tables(dev):
    g = np.load(GEO); T = {k: torch.as_tensor(g[k], device=dev) for k in ("obj", "tool", "fix")}
    ids = dict(obj={s: i for i, s in enumerate(g["obj_ids"])}, grasp={s: i for i, s in enumerate(g["grasp_ids"])}, fix={s: i for i, s in enumerate(g["fix_ids"])}); return T, ids


def load_data(milestone=None, subset=None):
    """milestone: roots of snapshots/L<m>.json, first m per cell; subset: json {cell: {"roots": [[task, root], ...], "n": k}} -> the first k
    samples of those roots per cell (same order), e.g. a version-matched data set (scripts/v61/subset61.py)."""
    keep = None
    if subset:
        SS = json.loads(Path(subset).read_text())["cells"]; keep = {c: {(t, int(r)) for t, r in v["roots"]} for c, v in SS.items()}
    if milestone:
        S = json.loads(Path(f"results/phase_6_1/snapshots/L{milestone}.json").read_text()); keep = {}
        for jd in S["job_dirs"]:
            p = Path(jd); c = p.parent.parent.name; t = p.parent.name
            ix = p / "index.json"
            if ix.exists():
                keep.setdefault(c, set()).update((t, int(r)) for r in json.loads(ix.read_text())["roots"])
    X, Y, meta = [], [], []
    for f in sorted(SH.glob("*.pt")):
        S = torch.load(f, weights_only=False); c = S["cell"]
        sel = [i for i, y in enumerate(S["Y"]) if keep is None or (y["task"], int(y["root"])) in keep.get(c, set())]
        if milestone or subset:                                                                        # the first m (or the subset's n) samples of the cell in (root, decision, candidate) order
            sel = sorted(sel, key=lambda i: (int(S["Y"][i]["root"]), int(S["Y"][i]["d"]), int(S["Y"][i]["j"]), S["Y"][i]["task"]))[:(SS.get(c, {}).get("n", 0) if subset else milestone)]
        if not sel:
            continue
        X.append(S["X"][sel]); Y += [S["Y"][i] for i in sel]; meta += [(S["system"], S["grasp"], S["fix"][i] if S["fix"][i] != "none" else "rail10", c) for i in sel]
    return np.concatenate(X).astype(np.float32), Y, meta


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--milestone", type=int, default=None); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--steps", type=int, default=None)
    ap.add_argument("--subset", default=None); ap.add_argument("--family", choices=["o_dit", "o_mlp"], default="o_dit"); ap.add_argument("--val-every", type=int, default=2000); a = ap.parse_args()
    out = MD / a.tag; out.mkdir(parents=True, exist_ok=True)
    if (out / "model.pt").exists():
        print("exists", a.tag); return
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); t0 = time.time(); torch.manual_seed(a.seed); np.random.seed(a.seed)
    X, Y, meta = load_data(a.milestone, a.subset); T, ids = tables(dev); N = len(Y)
    import hashlib
    val = np.array([int(hashlib.sha256(f"{m[3]}|{y['task']}|{y['root']}".encode()).hexdigest(), 16) % 32 == 7 for y, m in zip(Y, meta)]); tr = np.where(~val)[0]; steps = a.steps or int(np.clip(len(tr) / 8, 8000, 40000))
    mu = X[tr].mean(0); sd = X[tr].std(0).clip(1e-2); xt = torch.as_tensor(np.clip((X - mu) / sd, -8, 8), dtype=torch.float32, device=dev)
    oid = torch.as_tensor([ids["obj"][m[0]] for m in meta], device=dev); gid = torch.as_tensor([ids["grasp"][m[1]] for m in meta], device=dev); fid = torch.as_tensor([ids["fix"][m[2]] for m in meta], device=dev)
    yy = np.concatenate([np.stack([y["dcom"] for y in Y]), np.stack([y["rel6"] for y in Y])], 1).astype(np.float64); lost = np.array([y["lost"] for y in Y], np.float32)
    ok = (lost < 0.5) & ~val; y_mu = yy[ok].mean(0); y_sd = yy[ok].std(0).clip(0.05); yt = torch.as_tensor((yy - y_mu) / y_sd, dtype=torch.float32, device=dev); lt = torch.as_tensor(lost, device=dev)
    isf = np.array([y["mode"] == 3 for y in Y]); w = np.zeros(N); w[tr] = np.where(isf[tr], 0.25 / max(1, isf[tr].sum()), 0.75 / max(1, (~isf[tr]).sum())); w /= w.sum()
    YT = {k: torch.as_tensor(np.stack([y[k] for y in Y]) if k in ("res6", "rel6", "dcom") else np.array([y[k] for y in Y]), dtype=torch.long if k in ("mode", "face") else torch.float32, device=dev) for k in ("mode", "face", "lost", "res6", "rel6", "dcom")} if a.family == "o_mlp" else None
    vi = np.where(val)[0]; vi = vi[np.random.default_rng(1).permutation(len(vi))[:20000]]; vt = torch.as_tensor(vi, device=dev); best = (np.inf, None, 0)

    def loss_of(net, b, g):                                                                            # mean training loss of a batch (one member batch per ensemble member)
        if a.family == "o_dit":
            xf = torch.cat([xt[b], net.geo(oid[b], gid[b], fid[b], T)], -1); return D7.losses(net.dit, xf, yt[b], lt[b], g)
        L = sum(PC.losses(net.member(k, xt[bk], oid[bk], gid[bk], fid[bk], T), {kk: v[bk] for kk, v in YT.items()}, "face").mean() for k, bk in enumerate(b)) / len(b); return L, L, L

    @torch.no_grad()
    def val_loss():                                                                                    # fixed noise seed -> comparable across checks
        g = torch.Generator(device=dev).manual_seed(123); tot = 0.0
        for i in range(0, len(vt), 4096):
            b = vt[i:i + 4096]; tot += float(loss_of(ema, b if a.family == "o_dit" else [b] * len(ema.nets), g)[0]) * len(b)
        return tot / max(1, len(vt))
    model = make_model(a.family).to(dev); ema = copy.deepcopy(model).eval(); opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4); brng = np.random.default_rng(a.seed); gen = torch.Generator(device=dev).manual_seed(a.seed)
    ck = out / "train_ckpt.pt"; log = []; step0 = 0
    if ck.exists():
        S = torch.load(ck, weights_only=False, map_location=dev); model.load_state_dict(S["net"]); ema.load_state_dict(S["ema"]); opt.load_state_dict(S["opt"]); brng.bit_generator.state = S["brng"]; gen.set_state(S["gen"].cpu()); log = S["log"]; step0 = S["step"]
        best = S.get("best", best)
    info = dict(n=int(N), n_train=int(len(tr)), n_val=int(val.sum()), n_val_eval=int(len(vt)), face=int(isf.sum()), lost=int(lost.sum()), cells=len({m[3] for m in meta}), milestone=a.milestone, subset=a.subset, steps=steps, family=a.family); print(a.tag, json.dumps(info), flush=True); win = []
    cdf = w.cumsum(); cdf /= cdf[-1]                                                                 # = Generator.choice(N, 256, p=w) bit for bit (same cdf, same uniform stream), without recomputing the cdf of N weights every step (12-01: 47 ms -> 0.1 ms per step at N = 4.5 M)
    draw = lambda: cdf.searchsorted(brng.random(256), side="right")
    for step in range(step0, steps):
        b = torch.as_tensor(draw(), device=dev) if a.family == "o_dit" else [torch.as_tensor(draw(), device=dev) for _ in model.nets]; lr_ = 3e-4 * min(1.0, (step + 1) / 300) * (0.5 * (1 + np.cos(np.pi * step / steps)) * 0.95 + 0.05)
        for gp in opt.param_groups:
            gp["lr"] = lr_
        model.train(); L, Ld, Lb = loss_of(model, b, gen); opt.zero_grad(); L.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step()
        dec = min(0.999, (1 + step) / (10 + step))
        with torch.no_grad():
            for pe, pm in zip(ema.parameters(), model.parameters()):
                pe.mul_(dec).add_(pm.detach(), alpha=1 - dec)
        win.append((float(L), float(Ld), float(Lb)))
        if (step + 1) % 1000 == 0 or step == steps - 1:
            m = np.mean(win, 0); win = []; log.append(dict(step=step + 1, loss=float(m[0]), diff=float(m[1]), bce=float(m[2]), s=round(time.time() - t0)))
            if (step + 1) % a.val_every == 0 or step == steps - 1:                                    # validation (held-out roots) with the EMA weights; keep the best
                v = val_loss(); log[-1]["val"] = v
                if v < best[0]:
                    best = (v, {k: t.detach().cpu().clone() for k, t in ema.state_dict().items()}, step + 1)
            print(a.tag, json.dumps(log[-1]), flush=True)
            if step + 1 < steps:
                TB.atomic_save(dict(net=model.state_dict(), ema=ema.state_dict(), opt=opt.state_dict(), brng=brng.bit_generator.state, gen=gen.get_state(), log=log, step=step + 1, best=best), ck)
    info.update(best_val=best[0], best_step=best[2])
    blob = dict(family="o_dit_geo61" if a.family == "o_dit" else "o_mlp_geo61", state=best[1] if best[1] is not None else {k: v.cpu() for k, v in ema.state_dict().items()}, d_in=int(X.shape[1]), mu=mu, sd=sd, y_mu=y_mu, y_sd=y_sd,
                cfg=model.dit.cfg if a.family == "o_dit" else dict(members=len(model.nets)), info=info, log=log, args=vars(a),
                ids={k: list(v) for k, v in ids.items()}, params=int(sum(p.numel() for p in model.parameters())), train_wall_s=round(time.time() - t0, 1))
    TB.atomic_save(blob, out / "model.pt"); ck.unlink(missing_ok=True); print("TRAIN61_DONE", a.tag, info, "wall", blob["train_wall_s"], flush=True)


def load(path, dev="cpu"):
    B = torch.load(Path(path) / "model.pt", weights_only=False, map_location="cpu"); m = make_model("o_mlp" if B["family"].startswith("o_mlp") else "o_dit"); m.load_state_dict(B["state"]); return m.to(dev).eval(), B


if __name__ == "__main__":
    main()
