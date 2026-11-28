"""Phase 5.6 retraining with a data increment (PLAN_56 §10 D3-D5): the immutable C_all base pool (results/phase_5_5b/data/grid_pool.pt, 90 206
candidates) plus the candidates recorded under results/phase_5_6/data/<kind> (training roots only), with the C_all recipe of scripts/v55b/ctl55b.py
(planning-consistent face head, ensemble of 3, 6 000 steps, batch 256, lr 3e-4, 25 % face-change batches, train-only normalisation) and the same
held-out evaluation (natural Dev55 / ValPred55 groups, edge_val, refine_val). New rows keep their own source label (onpol / teach).
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v56/train56x.py --tag D5_onpol --extra onpol [--extra teach] [--seed 0]
-> results/phase_5_6/models/<tag>/{model.pt, metrics.json}; increment cache results/phase_5_6/data/cache_<kind>.pt (rebuilt if missing)."""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")
import grid55b as GR
import pc55b as PC

MD = Path("results/phase_5_6/models"); DD = Path("results/phase_5_6/data")


def increment(kind, rebuild=False):
    f = DD / f"cache_{kind}.pt"
    if rebuild or not f.exists():
        G, X, Y = PC.build([str(DD / kind)], "train"); torch.save(dict(G=G, X=X, Y=Y, n_groups=len(G.groups)), str(f) + ".tmp"); os.replace(str(f) + ".tmp", f)
    C = torch.load(f, weights_only=False); return C["X"], C["Y"], C["n_groups"]


def main(a):
    out = MD / a.tag; out.mkdir(parents=True, exist_ok=True)
    if (out / "metrics.json").exists():
        print("exists", a.tag); return
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); t0 = time.time(); torch.manual_seed(a.seed); np.random.seed(a.seed)
    Pl = torch.load(GR.D / "grid_pool.pt", weights_only=False); G, X, Y = Pl["G"], Pl["X"], list(Pl["Y"]); srcs = [GR.source_of(G, y) for y in Y]; inc = {}
    for kind in a.extra:
        Xn, Yn, ng = increment(kind, a.rebuild); X = np.concatenate([X, Xn], 0); Y += list(Yn); srcs += [kind] * len(Yn); inc[kind] = dict(n=len(Yn), groups=ng, face=sum(1 for y in Yn if y["mode"] == 3), lost=sum(1 for y in Yn if y["lost"]))
    cats = np.array([GR.cat_of(y) for y in Y]); srcs = np.array(srcs); tr = np.arange(len(Y))
    mu = X[tr].mean(0); sd = X[tr].std(0).clip(1e-2); norm = lambda Z: torch.as_tensor(np.clip((Z - mu) / sd, -8, 8), dtype=torch.float32)
    T = lambda YY, k, dt: torch.as_tensor(np.stack([y[k] for y in YY]) if k in ("res6", "rel6", "dcom") else np.array([y[k] for y in YY]), dtype=dt)
    xt = norm(X).to(dev); yt = {k: T(Y, k, torch.long if k in ("mode", "face") else torch.float32).to(dev) for k in ("mode", "face", "lost", "res6", "rel6", "dcom")}
    is_face = np.array([y["mode"] == 3 for y in Y]); w = np.where(is_face, a.face_frac / is_face.sum(), (1 - a.face_frac) / (~is_face).sum())
    nets = [PC.Net(xt.shape[1], "face").to(dev) for _ in range(a.members)]; opts = [torch.optim.AdamW(n.parameters(), lr=a.lr, weight_decay=1e-4) for n in nets]; brng = np.random.default_rng(a.seed); log = []
    for step in range(a.steps):
        for n, o in zip(nets, opts):
            b = torch.as_tensor(brng.choice(len(Y), a.bs, p=w), device=dev); lr_ = a.lr * min(1.0, (step + 1) / 300) * (0.5 * (1 + np.cos(np.pi * step / a.steps)) * 0.95 + 0.05)
            for gp in o.param_groups:
                gp["lr"] = lr_
            n.train(); L = PC.losses(n(xt[b]), {k: v[b] for k, v in yt.items()}, "face").mean(); o.zero_grad(); L.backward(); torch.nn.utils.clip_grad_norm_(n.parameters(), 1.0); o.step()
        if step % 1000 == 0 or step == a.steps - 1:
            log.append(dict(step=step, loss=float(L))); print(a.tag, json.dumps(log[-1]), flush=True)
    for n in nets:
        n.eval()
    res = dict(tag=a.tag, n=int(len(Y)), extra=a.extra, increments=inc, seed=a.seed, args=vars(a), composition={c: int((cats == c).sum()) for c in ("face", "refine", "other")},
               by_source={s: int((srcs == s).sum()) for s in sorted(set(srcs.tolist()))}, batch_face_frac=float(w[is_face].sum()), log=log)
    sets = [("natural", torch.load("results/phase_5_5b/data/pc_cache.pt", weights_only=False), "Gv", "Xv", "Yv")] + [(nm, torch.load(GR.D / f"grid_{nm}.pt", weights_only=False), "G", "X", "Y") for nm in ("edge_val", "refine_val")]
    with torch.no_grad():
        for nm, Cc, kg, kx, ky in sets:
            Gs, Xs, Ys = Cc[kg], Cc[kx], Cc[ky]; P = PC.decode(torch.stack([n(norm(Xs).to(dev)) for n in nets]).cpu(), Ys, "face")
            res[nm] = dict(PC.evaluate(Gs, Ys, P, "face"), detect=GR.ev_extra(Gs, Ys, P)); print(a.tag, nm, json.dumps({k: res[nm]["detect"][k] for k in ("auroc", "ap", "recall", "face_right")}), flush=True)
    res["wall_s"] = round(time.time() - t0, 1)
    torch.save(dict(nets=[n.state_dict() for n in nets], mu=mu, sd=sd, head="face", d_in=int(xt.shape[1]), args=vars(a)), out / "model.pt.tmp"); os.replace(out / "model.pt.tmp", out / "model.pt")
    (out / "metrics.json.tmp").write_text(json.dumps(res, indent=1)); os.replace(out / "metrics.json.tmp", out / "metrics.json"); print("TRAIN56X_DONE", a.tag, res["wall_s"], flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--extra", action="append", default=[]); ap.add_argument("--face-frac", type=float, default=0.25)
    ap.add_argument("--members", type=int, default=3); ap.add_argument("--steps", type=int, default=6000); ap.add_argument("--bs", type=int, default=256); ap.add_argument("--lr", type=float, default=3e-4); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--rebuild", action="store_true", help="rebuild the increment caches from disk (use once collection has stopped)")
    main(ap.parse_args())
