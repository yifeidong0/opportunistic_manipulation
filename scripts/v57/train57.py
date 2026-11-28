"""Phase 5.7 minimal-recipe training (C_all recipe of scripts/v55b/ctl55b.py with knobs): decision-group fraction of the 90 206-candidate pool
(uniform over groups, hash-seeded, all candidates of a chosen group kept), source filter (old = Phase 5.5 teacher groups, T1flip = teacher
face-change goals, edge = edge-state flip-seek, refine = refinement-state seek), ensemble members, MLP width / depth. Same held-out evaluation.
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v57/train57.py --tag F10 --frac 0.10 [--sources old,T1flip,edge,refine] [--members 3 --h 512 --depth 3]
-> results/phase_5_7/models/<tag>/{model.pt (args incl. h, depth), metrics.json}"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")
import grid55b as GR
import pc55b as PC

MD = Path("results/phase_5_7/models")


def main(a):
    out = MD / a.tag; out.mkdir(parents=True, exist_ok=True)
    if (out / "metrics.json").exists():
        print("exists", a.tag); return
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); t0 = time.time(); torch.manual_seed(a.seed); np.random.seed(a.seed)
    Pl = torch.load(GR.D / "grid_pool.pt", weights_only=False); G, X, Y = Pl["G"], Pl["X"], Pl["Y"]
    srcs = np.array([GR.source_of(G, y) for y in Y]); ok_src = np.isin(srcs, a.sources.split(","))
    keep_g = {gi for gi in {y["g"] for y in Y} if int(hashlib.sha256(f"train57|{a.frac_seed}|{gi}".encode()).hexdigest(), 16) % 10**6 < a.frac * 10**6}
    tr = np.array([i for i, y in enumerate(Y) if ok_src[i] and y["g"] in keep_g]); Ytr = [Y[i] for i in tr]
    mu = X[tr].mean(0); sd = X[tr].std(0).clip(1e-2); norm = lambda Z: torch.as_tensor(np.clip((Z - mu) / sd, -8, 8), dtype=torch.float32)
    T = lambda YY, k, dt: torch.as_tensor(np.stack([y[k] for y in YY]) if k in ("res6", "rel6", "dcom") else np.array([y[k] for y in YY]), dtype=dt)
    xt = norm(X[tr]).to(dev); yt = {k: T(Ytr, k, torch.long if k in ("mode", "face") else torch.float32).to(dev) for k in ("mode", "face", "lost", "res6", "rel6", "dcom")}
    isf = np.array([y["mode"] == 3 for y in Ytr]); w = np.where(isf, a.face_frac / max(1, isf.sum()), (1 - a.face_frac) / max(1, (~isf).sum())) if isf.any() else np.full(len(tr), 1 / len(tr))
    nets = [PC.Net(xt.shape[1], "face", h=a.h, depth=a.depth).to(dev) for _ in range(a.members)]; opts = [torch.optim.AdamW(n.parameters(), lr=a.lr, weight_decay=1e-4) for n in nets]; brng = np.random.default_rng(a.seed); log = []
    for step in range(a.steps):
        for n, o in zip(nets, opts):
            b = torch.as_tensor(brng.choice(len(tr), a.bs, p=w), device=dev); lr_ = a.lr * min(1.0, (step + 1) / 300) * (0.5 * (1 + np.cos(np.pi * step / a.steps)) * 0.95 + 0.05)
            for gp in o.param_groups:
                gp["lr"] = lr_
            n.train(); L = PC.losses(n(xt[b]), {k: v[b] for k, v in yt.items()}, "face").mean(); o.zero_grad(); L.backward(); torch.nn.utils.clip_grad_norm_(n.parameters(), 1.0); o.step()
        if step % 1000 == 0 or step == a.steps - 1:
            log.append(dict(step=step, loss=float(L))); print(a.tag, json.dumps(log[-1]), flush=True)
    for n in nets:
        n.eval()
    cats = np.array([GR.cat_of(y) for y in Ytr])
    res = dict(tag=a.tag, n=int(len(tr)), groups=len({y["g"] for y in Ytr}), args=vars(a), composition={c: int((cats == c).sum()) for c in ("face", "refine", "other")}, by_source={s: int((srcs[tr] == s).sum()) for s in ("old", "T1flip", "edge", "refine")},
               params=int(sum(p.numel() for p in nets[0].parameters())) * a.members, log=log)
    sets = [("natural", torch.load("results/phase_5_5b/data/pc_cache.pt", weights_only=False), "Gv", "Xv", "Yv")] + [(nm, torch.load(GR.D / f"grid_{nm}.pt", weights_only=False), "G", "X", "Y") for nm in ("edge_val", "refine_val")]
    with torch.no_grad():
        for nm, Cc, kg, kx, ky in sets:
            Gs, Xs, Ys = Cc[kg], Cc[kx], Cc[ky]; P = PC.decode(torch.stack([n(norm(Xs).to(dev)) for n in nets]).cpu(), Ys, "face")
            res[nm] = dict(PC.evaluate(Gs, Ys, P, "face"), detect=GR.ev_extra(Gs, Ys, P))
    res["wall_s"] = round(time.time() - t0, 1)
    torch.save(dict(nets=[n.cpu().state_dict() for n in nets], mu=mu, sd=sd, head="face", d_in=int(xt.shape[1]), h=a.h, depth=a.depth, args=vars(a)), out / "model.pt.tmp"); os.replace(out / "model.pt.tmp", out / "model.pt")
    (out / "metrics.json.tmp").write_text(json.dumps(res, indent=1)); os.replace(out / "metrics.json.tmp", out / "metrics.json"); print("TRAIN57_DONE", a.tag, res["n"], res["wall_s"], flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--frac", type=float, default=1.0); ap.add_argument("--frac-seed", type=int, default=0); ap.add_argument("--sources", default="old,T1flip,edge,refine")
    ap.add_argument("--face-frac", type=float, default=0.25); ap.add_argument("--members", type=int, default=3); ap.add_argument("--h", type=int, default=512); ap.add_argument("--depth", type=int, default=3)
    ap.add_argument("--steps", type=int, default=6000); ap.add_argument("--bs", type=int, default=256); ap.add_argument("--lr", type=float, default=3e-4); ap.add_argument("--seed", type=int, default=0)
    main(ap.parse_args())
