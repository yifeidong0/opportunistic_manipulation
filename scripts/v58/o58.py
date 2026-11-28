"""Phase 5.8 outcome models (O) trained on exactly the candidates of a data58 file's training split (EXECUTION_58 Gate A O-MLP / O-DiT; parity with
the L1 models: same candidates, same roots, same planning-time inputs = the 705-d C_all features).
  O-MLP: the C_all recipe (pc55b.Net face head, 3 members, 512 x 3, 6 000 steps, batch 256, 25 % face-change batches; scripts/v57/traingeo57.train loop).
  O-DiT: the DIT_a recipe (scripts/v57/traindit57.train, unchanged, with its pool loader redirected to these candidates, as traindit57g.py).
  python scripts/v58/o58.py mlp|dit --data results/phase_5_8/data/ga58.pt --pool results/phase_5_5b/data/grid_pool.pt --tag <tag>
  -> results/phase_5_8/models/<tag>/model.pt (+ metrics.json for O-MLP: offline held-out metrics on the data file's val split)"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v57")
import grid55b as GR
import pc55b as PC

MD = Path("results/phase_5_8/models")


def subset(a):
    D = torch.load(a.data, weights_only=False); P = torch.load(a.pool, weights_only=False)
    tr = D["pool"][D["split"] == "train"]; va = D["pool"][D["split"] == "val"]; return P, np.asarray(tr), np.asarray(va)


def train_mlp(a):
    out = MD / a.tag; out.mkdir(parents=True, exist_ok=True)
    if (out / "model.pt").exists():
        print("exists", a.tag); return
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); t0 = time.time(); torch.manual_seed(a.seed); np.random.seed(a.seed)
    P, tr, va = subset(a); X, Y, G = P["X"], P["Y"], P["G"]; Ytr = [Y[i] for i in tr]
    mu = X[tr].mean(0); sd = X[tr].std(0).clip(1e-2); norm = lambda Z: torch.as_tensor(np.clip((Z - mu) / sd, -8, 8), dtype=torch.float32)
    T = lambda YY, k, dt: torch.as_tensor(np.stack([y[k] for y in YY]) if k in ("res6", "rel6", "dcom") else np.array([y[k] for y in YY]), dtype=dt)
    xt = norm(X[tr]).to(dev); yt = {k: T(Ytr, k, torch.long if k in ("mode", "face") else torch.float32).to(dev) for k in ("mode", "face", "lost", "res6", "rel6", "dcom")}
    isf = np.array([y["mode"] == 3 for y in Ytr]); w = np.where(isf, 0.25 / max(1, isf.sum()), 0.75 / max(1, (~isf).sum()))
    nets = [PC.Net(xt.shape[1], "face", h=512, depth=3).to(dev) for _ in range(3)]; opts = [torch.optim.AdamW(n.parameters(), lr=3e-4, weight_decay=1e-4) for n in nets]; brng = np.random.default_rng(a.seed); log = []
    for step in range(a.steps):
        for n, o in zip(nets, opts):
            b = torch.as_tensor(brng.choice(len(Ytr), 256, p=w), device=dev); lr_ = 3e-4 * min(1.0, (step + 1) / 300) * (0.5 * (1 + np.cos(np.pi * step / a.steps)) * 0.95 + 0.05)
            for gp in o.param_groups:
                gp["lr"] = lr_
            n.train(); L = PC.losses(n(xt[b]), {k: v[b] for k, v in yt.items()}, "face").mean(); o.zero_grad(); L.backward(); torch.nn.utils.clip_grad_norm_(n.parameters(), 1.0); o.step()
        if step % 1000 == 0 or step == a.steps - 1:
            log.append(dict(step=step, loss=float(L))); print(a.tag, json.dumps(log[-1]), flush=True)
    for n in nets:
        n.eval()
    torch.save(dict(nets=[n.cpu().state_dict() for n in nets], mu=mu, sd=sd, head="face", d_in=int(xt.shape[1]), h=512, depth=3, args=vars(a)), out / "model.pt.tmp"); os.replace(out / "model.pt.tmp", out / "model.pt")
    with torch.no_grad():
        Yv = [Y[i] for i in va]; Pv = PC.decode(torch.stack([n(norm(X[va])) for n in nets]).cpu(), Yv, "face")
        res = dict(tag=a.tag, n_train=int(len(tr)), n_val=int(len(va)), val=dict(PC.evaluate(G, Yv, Pv, "face"), detect=GR.ev_extra(G, Yv, Pv)), log=log, params=int(sum(p.numel() for p in nets[0].parameters())) * 3, wall_s=round(time.time() - t0, 1))
    (out / "metrics.json.tmp").write_text(json.dumps(res, indent=1, default=float)); os.replace(out / "metrics.json.tmp", out / "metrics.json"); print("O58_DONE", a.tag, res["wall_s"], flush=True)


def train_dit(a):
    import traindit57 as TD
    out = MD / a.tag
    if (out / "model.pt").exists():
        print("exists", a.tag); return
    P, tr, va = subset(a); pool = dict(G=P["G"], X=P["X"][tr], Y=[P["Y"][i] for i in tr]); del P; orig = torch.load
    TD.torch.load = lambda p, *ar, **kw: pool if str(p).endswith("grid_pool.pt") else orig(p, *ar, **kw)
    TD.GR.source_of = lambda G, y: "ga"; TD.MD = MD
    ns = argparse.Namespace(tag=a.tag, sources="ga", face_frac=0.25, h=192, depth=4, heads=6, T=100, ema=0.999, steps=a.steps, bs=256, lr=3e-4, seed=a.seed, mode="train"); TD.train(ns)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("family", choices=["mlp", "dit"]); ap.add_argument("--data", required=True); ap.add_argument("--pool", required=True); ap.add_argument("--tag", required=True)
    ap.add_argument("--steps", type=int, default=6000); ap.add_argument("--seed", type=int, default=0); a = ap.parse_args()
    (train_mlp if a.family == "mlp" else train_dit)(a)
