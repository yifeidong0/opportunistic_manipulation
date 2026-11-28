"""Phase 5.7 item 6: cross-category outcome models on the five tool-object combinations (DECISIONS H10).

  build:  python scripts/v57/traingeo57.py build                      -> results/phase_5_7/data/geo/pool_<combo>.pt (G, X, Y per combination)
  train:  python scripts/v57/traingeo57.py train --tag J5 --combos a_B2_flat,b_B2_knife,... --n-per-combo 15000 [--geom]
          -> results/phase_5_7/models/geo/<tag>/{model.pt, metrics.json}

Data: privileged-teacher records (collect57.sh, --rank-all --record) of each combination, read by scripts/v55/rank55.Groups through
pc55b.build (the C_all input features: decision state, intended pre-contact tool pose, nominal commands, history, descriptor, primitive tokens).
Validation: roots with root % 8 == 7 (held out from every model). Equal data per combination: the training roots of each combination are taken
in ascending order and cut at exactly --n-per-combo candidates (0 = the smallest number of training candidates over all five combinations), the same
prefix for the per-combination and the joint model.
Recipe: C_all (pc55b.Net face head, 3 members, 512 x 3, 6000 steps, batch 256, 25 % face-change batches); --geom appends an explicit global
geometry vector (target hull extents, target mass, held-tool tip reach and grasp width; geom_vec) to every input (ablation). At planning time the
same vector must be supplied (scripts/v57/pc57.py reads it from the model's geom_vec for the run's system; see PC57G).
Offline metrics per combination: settled-pose error by category (refine / other / face change), face-change AUROC / AP, top-1 / regret."""
import argparse, glob, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")
import grid55b as GR
import pc55b as PC

D = Path("results/phase_5_7/data/geo"); MD = Path("results/phase_5_7/models/geo")
COMBOS = ["a_B2_flat", "b_B2_knife", "c_FB_phillips", "d_OD_marker", "e_CP_wrench"]
is_val = lambda r: int(r) % 8 == 7


def geom_vec(combo):
    """Global geometry descriptor (6): object hull extents / 0.1 m (3), object mass / 1 kg, held-tool tip reach beyond the TCP / 0.1 m and grasp
    width / 0.01 m (CATALOG_35 grasp entry). Measured quantities only; no identifiers."""
    m = json.loads(Path(sorted(glob.glob(str(D / combo / "*" / "T57" / "manifest.json")))[0]).read_text())
    ext = np.asarray(m["system"]["extents_m"], float) / 0.1; mass = float(m["system57"]["mass_kg"])
    g = json.loads(Path("docs/cross_effector_wm_3_5/CATALOG_35.json").read_text())["grasps"][m["system57"]["grasp_id"]]
    return np.concatenate([ext, [mass, float(g["tip_reach_m"]) / 0.1, float(g["width"]) / 0.01]]).astype(np.float32)


def build(a):
    for c in (a.combos.split(",") if a.combos else COMBOS):
        p = D / f"pool_{c}.pt"
        if p.exists() and not a.force:
            print("exists", p); continue
        G, X, Y = PC.build([str(D / c)], "train")
        for gi in range(len(G.groups)):
            G.cache.pop(gi, None)
        roots = np.array([y["root"] for y in Y]); val = np.array([is_val(r) for r in roots])
        torch.save(dict(G=G, X=X, Y=Y, combo=c, n=len(Y), n_val=int(val.sum()), roots=sorted(set(roots.tolist())), built=time.strftime("%Y-%m-%d %H:%M:%S")), str(p) + ".tmp"); os.replace(str(p) + ".tmp", p)
        print("BUILT", c, len(Y), "val", int(val.sum()), "roots", len(set(roots.tolist())), flush=True)


def take_prefix(Y, idx, n):
    """Training indices of the lowest roots (ascending) until n candidates are reached (whole roots)."""
    byr = {}
    for i in idx:
        byr.setdefault(Y[i]["root"], []).append(i)
    out = []
    for r in sorted(byr):
        if len(out) >= n:
            break
        out += byr[r]
    return np.array(out)


def train(a):
    out = MD / a.tag; out.mkdir(parents=True, exist_ok=True)
    if (out / "metrics.json").exists():
        print("exists", a.tag); return
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); t0 = time.time(); torch.manual_seed(a.seed); np.random.seed(a.seed)
    combos = a.combos.split(","); pools = {c: torch.load(D / f"pool_{c}.pt", weights_only=False) for c in COMBOS}
    gv = {c: geom_vec(c) for c in COMBOS} if a.geom else None
    aug = (lambda X, c: np.concatenate([X, np.tile(gv[c], (len(X), 1))], 1)) if a.geom else (lambda X, c: X)
    Xtr, Ytr, used = [], [], {}
    n_avail = {c: sum(1 for y in pools[c]["Y"] if not is_val(y["root"])) for c in COMBOS}; n_eq = a.n_per_combo if a.n_per_combo > 0 else min(n_avail.values())
    assert all(n_avail[c] >= n_eq for c in combos), (n_eq, n_avail)
    for c in combos:
        Pl = pools[c]; Y = Pl["Y"]; idx = [i for i, y in enumerate(Y) if not is_val(y["root"])]; tr = take_prefix(Y, idx, n_eq)[:n_eq]
        used[c] = dict(n=int(len(tr)), roots=int(len({Y[i]["root"] for i in tr})), max_root=int(max(Y[i]["root"] for i in tr)))
        Xtr.append(aug(Pl["X"][tr], c)); Ytr += [Y[i] for i in tr]
    X = np.concatenate(Xtr); mu = X.mean(0); sd = X.std(0).clip(1e-2); norm = lambda Z: torch.as_tensor(np.clip((Z - mu) / sd, -8, 8), dtype=torch.float32)
    T = lambda YY, k, dt: torch.as_tensor(np.stack([y[k] for y in YY]) if k in ("res6", "rel6", "dcom") else np.array([y[k] for y in YY]), dtype=dt)
    xt = norm(X).to(dev); yt = {k: T(Ytr, k, torch.long if k in ("mode", "face") else torch.float32).to(dev) for k in ("mode", "face", "lost", "res6", "rel6", "dcom")}
    isf = np.array([y["mode"] == 3 for y in Ytr]); w = np.where(isf, a.face_frac / max(1, isf.sum()), (1 - a.face_frac) / max(1, (~isf).sum())) if isf.any() else np.full(len(Ytr), 1 / len(Ytr))
    nets = [PC.Net(xt.shape[1], "face", h=a.h, depth=a.depth).to(dev) for _ in range(a.members)]; opts = [torch.optim.AdamW(n.parameters(), lr=a.lr, weight_decay=1e-4) for n in nets]; brng = np.random.default_rng(a.seed); log = []
    for step in range(a.steps):
        for n, o in zip(nets, opts):
            b = torch.as_tensor(brng.choice(len(Ytr), a.bs, p=w), device=dev); lr_ = a.lr * min(1.0, (step + 1) / 300) * (0.5 * (1 + np.cos(np.pi * step / a.steps)) * 0.95 + 0.05)
            for gp in o.param_groups:
                gp["lr"] = lr_
            n.train(); L = PC.losses(n(xt[b]), {k: v[b] for k, v in yt.items()}, "face").mean(); o.zero_grad(); L.backward(); torch.nn.utils.clip_grad_norm_(n.parameters(), 1.0); o.step()
        if step % 1000 == 0 or step == a.steps - 1:
            log.append(dict(step=step, loss=float(L))); print(a.tag, json.dumps(log[-1]), flush=True)
    for n in nets:
        n.eval()
    res = dict(tag=a.tag, combos=combos, n=int(len(Ytr)), n_per_combo=int(n_eq), n_avail=n_avail, used=used, geom=bool(a.geom), geom_vec={c: gv[c].tolist() for c in COMBOS} if a.geom else None, args=vars(a),
               params=int(sum(p.numel() for p in nets[0].parameters())) * a.members, log=log, val={})
    with torch.no_grad():
        for c in COMBOS:
            Pl = pools[c]; vi = [i for i, y in enumerate(Pl["Y"]) if is_val(y["root"])]
            if not vi:
                continue
            Ys = [Pl["Y"][i] for i in vi]; Xs = aug(Pl["X"][vi], c); P = PC.decode(torch.stack([n(norm(Xs).to(dev)) for n in nets]).cpu(), Ys, "face")
            res["val"][c] = dict(PC.evaluate(Pl["G"], Ys, P, "face"), detect=GR.ev_extra(Pl["G"], Ys, P), n=len(vi), in_training=c in combos)
    res["wall_s"] = round(time.time() - t0, 1)
    torch.save(dict(nets=[n.cpu().state_dict() for n in nets], mu=mu, sd=sd, head="face", d_in=int(xt.shape[1]), h=a.h, depth=a.depth, args=vars(a), geom_vec={c: gv[c] for c in COMBOS} if a.geom else None), out / "model.pt.tmp"); os.replace(out / "model.pt.tmp", out / "model.pt")
    (out / "metrics.json.tmp").write_text(json.dumps(res, indent=1)); os.replace(out / "metrics.json.tmp", out / "metrics.json"); print("TRAINGEO57_DONE", a.tag, res["n"], res["wall_s"], flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["build", "train"]); ap.add_argument("--tag"); ap.add_argument("--combos", default=None); ap.add_argument("--force", action="store_true")
    ap.add_argument("--n-per-combo", type=int, default=15000); ap.add_argument("--geom", action="store_true")
    ap.add_argument("--face-frac", type=float, default=0.25); ap.add_argument("--members", type=int, default=3); ap.add_argument("--h", type=int, default=512); ap.add_argument("--depth", type=int, default=3)
    ap.add_argument("--steps", type=int, default=6000); ap.add_argument("--bs", type=int, default=256); ap.add_argument("--lr", type=float, default=3e-4); ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(); build(a) if a.mode == "build" else train(a)
