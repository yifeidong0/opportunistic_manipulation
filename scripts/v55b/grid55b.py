"""Phase 5.5b data-composition grid (PLAN_55b_DATA.md). One pooled training cache from every training-range decision group (old Phase 5.5
training data, T1flip, new edge-state and refinement-state groups); candidates are exactly one of face change (support face changes, not lost),
refinement (slide / poke / yaw-arc family without face change or loss) or other. Each cell draws N candidates without replacement with shares
(f, g, 1 - f - g) (seeded by the cell), trains the planning-consistent face head with the pc55b recipe and UNIFORM sampling, and is evaluated
on the natural held-out set (Dev55 / ValPred55, the pc55b cache), the held-out edge-state set and the held-out refinement-state set.
  build : PYTHONPATH=src python scripts/v55b/grid55b.py build
  cell  : OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v55b/grid55b.py cell --f 0.25 --g 0.30
  table : python scripts/v55b/grid55b.py table
  sweep : OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v55b/grid55b.py cell --f 0.25 --g -1 --n 20000   (face share only; rest natural)"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")
import pc55b as PC
from pcan55b import auroc, avg_prec

D = Path("results/phase_5_5b/data"); MD = Path("results/phase_5_5b/models/grid"); A = Path("results/phase_5_5b/analysis")
POOL_SRC = PC.TRAIN_SRC + [str(D / "flip"), str(D / "edge"), str(D / "refine")]; EDGE_VAL = [str(D / "edge_val")]; REF_VAL = [str(D / "refine_val")]
REFINE_FAMS = ("slide", "poke", "yawarc")


def cat_of(y):
    return "face" if y["mode"] == 3 else ("refine" if (y["family"] in REFINE_FAMS and y["mode"] in (0, 1, 2)) else "other")


def source_of(G, y):
    f = G.groups[y["g"]]["file"]; return "T1flip" if "/data/flip/" in f else ("edge" if "/data/edge/" in f else ("refine" if "/data/refine/" in f else "old"))


def build():
    t0 = time.time(); out = {}
    for name, srcs, split in (("pool", POOL_SRC, "train"), ("edge_val", EDGE_VAL, "any"), ("refine_val", REF_VAL, "any")):
        f = D / f"grid_{name}.pt"
        if f.exists():
            continue
        G, X, Y = PC.build(srcs, split); torch.save(dict(G=G, X=X, Y=Y), str(f) + ".tmp"); os.replace(str(f) + ".tmp", f)
        cats = [cat_of(y) for y in Y]; out[name] = dict(n=len(Y), groups=len(G.groups), **{c: cats.count(c) for c in ("face", "refine", "other")})
        if name == "pool":
            src = [source_of(G, y) for y in Y]; out[name]["by_source"] = {s: dict(n=src.count(s), **{c: sum(1 for a, b in zip(src, cats) if a == s and b == c) for c in ("face", "refine", "other")}) for s in sorted(set(src))}
        print(name, json.dumps(out[name]), round(time.time() - t0), "s", flush=True)
    (A / "grid_pool.json").write_text(json.dumps(out, indent=1)); print("BUILD_DONE", flush=True)


def ev_extra(G, Y, P):
    """Face-change detection on a set: AUROC / AP of 1 - P(stay on the decision face), argmax recall / precision, landing face right."""
    ys = np.array([y["mode"] == 3 for y in Y]); keep = np.array([not y["lost"] for y in Y]); f0 = np.array([PC.FACES.index(PC.face_of(y["R0"])) for y in Y]); ft = np.array([PC.FACES.index(PC.face_of(y["Re"])) for y in Y])
    s = 1 - P["face_prob"][np.arange(len(Y)), f0]; am = P["face_prob"].argmax(1); k = keep
    return dict(n=int(k.sum()), n_face=int(ys[k].sum()), auroc=auroc(s[k], ys[k]), ap=avg_prec(s[k], ys[k]), recall=float(np.mean(am[k & ys] != f0[k & ys])) if (k & ys).any() else None,
                precision=float(np.mean(ys[k & (am != f0)])) if (k & (am != f0)).any() else None, face_right=float(np.mean(am[k & ys] == ft[k & ys])) if (k & ys).any() else None)


def cell(a):
    tag = f"f{int(round(100 * a.f)):02d}_" + ("gnat" if a.g < 0 else f"g{int(round(100 * a.g)):02d}") + (f"_n{a.n // 1000}k" if a.n != 10000 else "") + (f"_s{a.seed}" if a.seed else ""); out = MD / tag; out.mkdir(parents=True, exist_ok=True)
    if (out / "metrics.json").exists():
        print("exists", tag); return
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); t_start = time.time(); torch.manual_seed(a.seed); np.random.seed(a.seed)
    Pl = torch.load(D / "grid_pool.pt", weights_only=False); G, X, Y = Pl["G"], Pl["X"], Pl["Y"]; cats = np.array([cat_of(y) for y in Y])
    rng = np.random.default_rng(int(hashlib.sha256(f"grid55b|{tag}".encode()).hexdigest()[:12], 16)); need = dict(face=int(round(a.f * a.n)), refine=int(round(a.g * a.n))); need["other"] = a.n - need["face"] - need["refine"]; idx = []; short = {}
    if a.g < 0:
        # --g -1 (face-share sweep, DECISIONS E20): only the face-change share is set; the remainder is drawn uniformly from all non-face
        # candidates, so refinement and other keep their pool ratio
        need = dict(face=need["face"], rest=a.n - need["face"])
    for c, k in need.items():
        pool = np.where(cats != "face")[0] if c == "rest" else np.where(cats == c)[0]
        if k > len(pool):
            short[c] = int(k - len(pool)); k = len(pool)
        idx += rng.choice(pool, k, replace=False).tolist()
    tr = np.array(sorted(idx)); Ytr = [Y[i] for i in tr]; mu = X[tr].mean(0); sd = X[tr].std(0).clip(1e-2); norm = lambda Z: torch.as_tensor(np.clip((Z - mu) / sd, -8, 8), dtype=torch.float32)
    T = lambda YY, k, dt: torch.as_tensor(np.stack([y[k] for y in YY]) if k in ("res6", "rel6", "dcom") else np.array([y[k] for y in YY]), dtype=dt)
    xt = norm(X[tr]).to(dev); yt = {k: T(Ytr, k, torch.long if k in ("mode", "face") else torch.float32).to(dev) for k in ("mode", "face", "lost", "res6", "rel6", "dcom")}
    nets = [PC.Net(xt.shape[1], "face").to(dev) for _ in range(a.members)]; opts = [torch.optim.AdamW(n.parameters(), lr=a.lr, weight_decay=1e-4) for n in nets]; brng = np.random.default_rng(a.seed); log = []
    for step in range(a.steps):
        for n, o in zip(nets, opts):
            b = torch.as_tensor(brng.integers(0, len(tr), a.bs), device=dev); lr_ = a.lr * min(1.0, (step + 1) / 300) * (0.5 * (1 + np.cos(np.pi * step / a.steps)) * 0.95 + 0.05)
            for gp in o.param_groups:
                gp["lr"] = lr_
            n.train(); L = PC.losses(n(xt[b]), {k: v[b] for k, v in yt.items()}, "face").mean(); o.zero_grad(); L.backward(); torch.nn.utils.clip_grad_norm_(n.parameters(), 1.0); o.step()
        if step % 1000 == 0 or step == a.steps - 1:
            log.append(dict(step=step, loss=float(L))); print(tag, json.dumps(log[-1]), flush=True)
    for n in nets:
        n.eval()
    res = dict(tag=tag, f=a.f, g=a.g, n=int(len(tr)), need=need, shortfall=short, seed=a.seed, args=vars(a), composition={c: int((cats[tr] == c).sum()) for c in ("face", "refine", "other")}, by_source={s: int(sum(1 for i in tr if source_of(G, Y[i]) == s)) for s in ("old", "T1flip", "edge", "refine")}, log=log)
    sets = [("natural", torch.load("results/phase_5_5b/data/pc_cache.pt", weights_only=False), "Gv", "Xv", "Yv")] + [(nm, torch.load(D / f"grid_{nm}.pt", weights_only=False), "G", "X", "Y") for nm in ("edge_val", "refine_val") if (D / f"grid_{nm}.pt").exists()]
    with torch.no_grad():
        for nm, Cc, kg, kx, ky in sets:
            Gs, Xs, Ys = Cc[kg], Cc[kx], Cc[ky]; P = PC.decode(torch.stack([n(norm(Xs).to(dev)) for n in nets]).cpu(), Ys, "face"); res[nm] = dict(PC.evaluate(Gs, Ys, P, "face"), detect=ev_extra(Gs, Ys, P)); print(tag, nm, json.dumps({k: res[nm]["detect"][k] for k in ("auroc", "ap", "recall", "face_right")}), flush=True)
    res["wall_s"] = round(time.time() - t_start, 1)
    torch.save(dict(nets=[n.state_dict() for n in nets], mu=mu, sd=sd, head="face", d_in=int(xt.shape[1]), args=vars(a)), out / "model.pt.tmp"); os.replace(out / "model.pt.tmp", out / "model.pt")
    (out / "metrics.json.tmp").write_text(json.dumps(res, indent=1)); os.replace(out / "metrics.json.tmp", out / "metrics.json"); print("CELL_DONE", tag, res["wall_s"], flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["build", "cell"]); ap.add_argument("--f", type=float, default=0.03); ap.add_argument("--g", type=float, default=0.30); ap.add_argument("--n", type=int, default=10000); ap.add_argument("--members", type=int, default=3); ap.add_argument("--steps", type=int, default=6000); ap.add_argument("--bs", type=int, default=256); ap.add_argument("--lr", type=float, default=3e-4); ap.add_argument("--seed", type=int, default=0); a = ap.parse_args()
    build() if a.mode == "build" else cell(a)
