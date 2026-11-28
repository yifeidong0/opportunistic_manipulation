"""Phase 5.5b attribution controls for the N = 20 000 face-share sweep (DECISIONS E23, PLAN_55b_DATA amendment 23:00, written before any
control result). Same pooled training cache, candidate categories, network, ensemble, schedule and held-out evaluation as scripts/v55b/grid55b.py;
adds (i) source filters for the face changes and for the non-face remainder and (ii) the pc55b batch oversampling of face changes (--face-frac,
as in pc_face / pc_face_flip; -1 = uniform sampling as in the grid).
Sources (grid55b.source_of): old = Phase 5.5 training groups, T1flip = teacher face-change goals, edge = edge-state flip-seek starts,
refine = refinement-state starts. Planning distribution = old + T1flip (exactly the pc_face_flip training set, 37 299 candidates).
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v55b/ctl55b.py --tag C_all --face-src old,T1flip,edge,refine --rest-src old,T1flip,edge,refine --n 0 --face-frac 0.25
-> results/phase_5_5b/models/ctl/<tag>/{model.pt, metrics.json} (same schema as the grid cells; finished tags are skipped)."""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")
import grid55b as GR
import pc55b as PC

MC = Path("results/phase_5_5b/models/ctl")


def main(a):
    out = MC / a.tag; out.mkdir(parents=True, exist_ok=True)
    if (out / "metrics.json").exists():
        print("exists", a.tag); return
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); t_start = time.time(); torch.manual_seed(a.seed); np.random.seed(a.seed)
    Pl = torch.load(GR.D / "grid_pool.pt", weights_only=False); G, X, Y = Pl["G"], Pl["X"], Pl["Y"]
    cats = np.array([GR.cat_of(y) for y in Y]); srcs = np.array([GR.source_of(G, y) for y in Y])
    fsrc, rsrc = set(a.face_src.split(",")), set(a.rest_src.split(","))
    face_pool = np.where((cats == "face") & np.isin(srcs, list(fsrc)))[0]; rest_pool = np.where((cats != "face") & np.isin(srcs, list(rsrc)))[0]
    rng = np.random.default_rng(int(hashlib.sha256(f"ctl55b|{a.tag}".encode()).hexdigest()[:12], 16)); short = {}
    if a.n == 0:                                                                                     # every candidate of the chosen sources
        tr = np.sort(np.concatenate([face_pool, rest_pool]))
    else:
        need = dict(face=int(round(a.f * a.n))); need["rest"] = a.n - need["face"]; idx = []
        for c, pool in (("face", face_pool), ("rest", rest_pool)):
            k = need[c]
            if k > len(pool):
                short[c] = int(k - len(pool)); k = len(pool)
            idx += rng.choice(pool, k, replace=False).tolist()
        tr = np.array(sorted(idx))
    Ytr = [Y[i] for i in tr]; mu = X[tr].mean(0); sd = X[tr].std(0).clip(1e-2); norm = lambda Z: torch.as_tensor(np.clip((Z - mu) / sd, -8, 8), dtype=torch.float32)
    T = lambda YY, k, dt: torch.as_tensor(np.stack([y[k] for y in YY]) if k in ("res6", "rel6", "dcom") else np.array([y[k] for y in YY]), dtype=dt)
    xt = norm(X[tr]).to(dev); yt = {k: T(Ytr, k, torch.long if k in ("mode", "face") else torch.float32).to(dev) for k in ("mode", "face", "lost", "res6", "rel6", "dcom")}
    is_face = np.array([y["mode"] == 3 for y in Ytr])
    w = np.where(is_face, a.face_frac / max(1, is_face.sum()), (1 - a.face_frac) / max(1, (~is_face).sum())) if (a.face_frac >= 0 and is_face.any()) else np.full(len(tr), 1.0 / len(tr))
    nets = [PC.Net(xt.shape[1], "face").to(dev) for _ in range(a.members)]; opts = [torch.optim.AdamW(n.parameters(), lr=a.lr, weight_decay=1e-4) for n in nets]
    brng = np.random.default_rng(a.seed); log = []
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
    res = dict(tag=a.tag, f=a.f, n=int(len(tr)), shortfall=short, seed=a.seed, args=vars(a), composition={c: int((cats[tr] == c).sum()) for c in ("face", "refine", "other")},
               by_source={s: int((srcs[tr] == s).sum()) for s in ("old", "T1flip", "edge", "refine")}, batch_face_frac=float(w[is_face].sum()), log=log)
    sets = [("natural", torch.load("results/phase_5_5b/data/pc_cache.pt", weights_only=False), "Gv", "Xv", "Yv")] + [(nm, torch.load(GR.D / f"grid_{nm}.pt", weights_only=False), "G", "X", "Y") for nm in ("edge_val", "refine_val")]
    with torch.no_grad():
        for nm, Cc, kg, kx, ky in sets:
            Gs, Xs, Ys = Cc[kg], Cc[kx], Cc[ky]; P = PC.decode(torch.stack([n(norm(Xs).to(dev)) for n in nets]).cpu(), Ys, "face")
            res[nm] = dict(PC.evaluate(Gs, Ys, P, "face"), detect=GR.ev_extra(Gs, Ys, P)); print(a.tag, nm, json.dumps({k: res[nm]["detect"][k] for k in ("auroc", "ap", "recall", "face_right")}), flush=True)
    res["wall_s"] = round(time.time() - t_start, 1)
    torch.save(dict(nets=[n.state_dict() for n in nets], mu=mu, sd=sd, head="face", d_in=int(xt.shape[1]), args=vars(a)), out / "model.pt.tmp"); os.replace(out / "model.pt.tmp", out / "model.pt")
    (out / "metrics.json.tmp").write_text(json.dumps(res, indent=1)); os.replace(out / "metrics.json.tmp", out / "metrics.json"); print("CTL_DONE", a.tag, res["wall_s"], flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--face-src", required=True); ap.add_argument("--rest-src", required=True)
    ap.add_argument("--n", type=int, default=0, help="0 = every candidate of the chosen sources"); ap.add_argument("--f", type=float, default=-1.0, help="face-change share when --n > 0")
    ap.add_argument("--face-frac", type=float, default=-1.0, help="face-change fraction per batch (pc55b recipe 0.25); -1 = uniform sampling")
    ap.add_argument("--members", type=int, default=3); ap.add_argument("--steps", type=int, default=6000); ap.add_argument("--bs", type=int, default=256); ap.add_argument("--lr", type=float, default=3e-4); ap.add_argument("--seed", type=int, default=0)
    main(ap.parse_args())
