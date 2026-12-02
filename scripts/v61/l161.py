"""Phase 6.1 per-step (per-tick) world models: the Phase 5.8 L1 MLP ensemble and L1 DiT (scripts/v58/l158.py, models / rollout / planning start
state reused unchanged) trained on Phase 6.1 data with the same PointNet geometry as the outcome models (train61.Geo61: object, held tool with
grasp, fixture; 96-d, appended to the 365-d static context, trained end to end; the DiT reads it as one geometry token).

Data (mode data / merge): per cell, the outcome-model samples are rebuilt with pc55b.build (as shard61) and selected with train61's milestone rule
(roots of snapshots/L<m>.json, first m in (root, decision, candidate, task) order), so the per-step and outcome models see the identical candidate
set; data58.build joins each sample to its per-tick branch-store episode (from the first tick after navigation, t_acq). Split = train61's
(sha256(cell|task|root) % 32 == 7 -> val).
  python scripts/v61/l161.py data --milestone 1200 --part k --parts n     -> results/phase_6_1/l1data/L<m>/<cell>.pt
  python scripts/v61/l161.py merge --milestone 1200                        -> results/phase_6_1/l1data/L<m>.npz
  python scripts/v61/l161.py train --milestone 1200 --family mlp|dit --tag <tag> --steps 80000   -> results/phase_6_1/models/<tag>/model.pt
Training = l158.train (teacher forcing, input noise 0.02, loss cont + 0.5 mode + 0.2 lost + 0.2 end, batch 1024 transitions per member, AdamW 3e-4
cosine) + plan-start transitions (--plan-start, DECISIONS_58 I11) + validation loss (teacher forcing on val episodes, fixed noise) every
--val-every steps; the checkpoint with the best validation loss is saved."""
import argparse, glob, hashlib, json, math, os, sys, time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as Fn

ROOT = Path(__file__).resolve().parents[2]; os.chdir(ROOT)
for p in ("src", "scripts/v55", "scripts/v55b", "scripts/v57", "scripts/v58", "scripts/v61"):
    sys.path.insert(0, p)
import l158 as L1

REC = Path("results/phase_6_1/data/rec"); BR = Path("results/phase_6_1/data/br"); SH = Path("results/phase_6_1/shards"); OUT = Path("results/phase_6_1/l1data"); MD = Path("results/phase_6_1/models")
CELLS = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"]


def keep_of(m):
    S = json.loads(Path(f"results/phase_6_1/snapshots/L{m}.json").read_text()); keep = {}
    for jd in S["job_dirs"]:
        p = Path(jd); ix = p / "index.json"
        if ix.exists():
            keep.setdefault(p.parent.parent.name, set()).update((p.parent.name, int(r)) for r in json.loads(ix.read_text())["roots"])
    return keep


def data(a):
    import pc55b as PC
    import data58 as D58
    keep = keep_of(a.milestone); cells = sorted(f.stem for f in SH.glob("*.pt"))[a.part::a.parts]; od = OUT / f"L{a.milestone}"; od.mkdir(parents=True, exist_ok=True)
    for c in cells:
        f = od / f"{c}.pt"
        if f.exists() or c not in keep:
            continue
        t0 = time.time(); G, X, Y = PC.build([str(REC / c)], "any")
        sel = sorted([i for i, y in enumerate(Y) if (y["task"], int(y["root"])) in keep[c]], key=lambda i: (int(Y[i]["root"]), int(Y[i]["d"]), int(Y[i]["j"]), Y[i]["task"]))[:a.milestone]
        if not sel:
            continue
        fix = {}
        for rf in glob.glob(str(REC / c / "*" / "T61" / "root_*.json")):
            if rf.endswith("_goal.json"):
                continue
            R = json.loads(Path(rf).read_text()); fix[(Path(rf).parent.parent.name, int(R["root"]))] = ((R.get("phase61") or {}).get("variant") or {}).get("fixture", {}).get("kind", "none")
        tmp = Path(str(f) + ".build"); D = D58.build(G, X[sel], [Y[i] for i in sel], sorted(glob.glob(str(BR / c / "*" / "j*"))), tmp)
        tmp.unlink(missing_ok=True)
        for k in ("ACT", "PH"):
            D.pop(k, None)
        D["cell"] = c; D["fix"] = np.array([fix.get((t, int(r)), "none") for t, r in zip(D["task"], D["root"])])
        D["S"] = D["S"].astype(np.float32); t2 = Path(str(f) + ".tmp"); torch.save(D, t2); os.replace(t2, f)
        print(time.strftime("%H:%M:%S"), c, "episodes", len(D["pool"]), "of", len(sel), "ticks", len(D["S"]), "missing", D["checks"]["missing"], round(time.time() - t0, 1), "s", flush=True)
    print("DATA161_DONE", a.part, flush=True)


def merge(a):
    """Two passes (sizes, then fill preallocated arrays) and an uncompressed npz, so the peak memory is about the merged size (no list copies,
    no pickle copy)."""
    fs = sorted((OUT / f"L{a.milestone}").glob("*.pt")); ne = nt = 0; spec = {}; checks = {}
    for f in fs:
        D = torch.load(f, weights_only=False); checks[D["cell"]] = D["checks"]["missing"]; ne += len(D["pool"]); nt += len(D["S"])
        for k, v in D.items():
            if k not in ("checks", "cell"):
                v = np.asarray(v); spec[k] = (v.shape[1:], v.dtype if v.dtype.kind != "U" else np.dtype("U32"))
    TICK = ("S", "MODE", "LOST"); M = {k: np.empty(((nt if k in TICK else ne),) + sh, dt) for k, (sh, dt) in spec.items()}; M["cell"] = np.empty(ne, "U16")
    e0 = t0 = 0
    for f in fs:
        D = torch.load(f, weights_only=False); n = len(D["pool"]); m = len(D["S"])
        for k in spec:
            v = np.asarray(D[k]) + t0 if k == "start" else np.asarray(D[k])
            if k in TICK:
                M[k][t0:t0 + m] = v
            else:
                M[k][e0:e0 + n] = v
        M["cell"][e0:e0 + n] = D["cell"]; e0 += n; t0 += m; del D
    M["split"] = np.array(["val" if int(hashlib.sha256(f"{c}|{t}|{r}".encode()).hexdigest(), 16) % 32 == 7 else "train" for c, t, r in zip(M["cell"], M["task"], M["root"])])
    M["system"] = np.array([CELLS[c]["system"] for c in M["cell"]]); M["grasp"] = np.array([CELLS[c]["grasp"] for c in M["cell"]]); M["fix"] = np.where(M["fix"] == "none", "rail10", M["fix"])   # as train61
    info = dict(cells=len(fs), episodes=int(ne), ticks=int(nt), val_episodes=int((M["split"] == "val").sum()), per_cell_missing=checks)
    out = OUT / f"L{a.milestone}.npz"; t = Path(str(out) + ".tmp.npz"); np.savez(t, **M); os.replace(t, out); (OUT / f"L{a.milestone}_info.json").write_text(json.dumps(info))
    print(json.dumps({k: v for k, v in info.items() if k != "per_cell_missing"}), flush=True)


def load_data(m):
    return dict(np.load(OUT / f"L{m}.npz"))


class Geo(nn.Module):
    """Shared PointNet geometry encoder of a per-step model (train61.Geo61) -> 96-d appended to the static context."""

    def __init__(self):
        super().__init__(); import train61 as T61; self.g = T61.Geo61()

    def forward(self, oid, gid, fid, T):
        return self.g(oid, gid, fid, T)


class Step61(nn.Module):
    def __init__(self, family, stats, d_c=365 + 96):
        super().__init__(); self.core = L1.L1MLP(d_c, stats) if family == "mlp" else L1.L1DiT(d_c, stats); self.geo = Geo(); self.family = family


def stats61(T, d_g=96):
    st = L1.stats_of(T); st["c_mu"] = np.r_[st["c_mu"], np.zeros(d_g)]; st["c_sd"] = np.r_[st["c_sd"], np.ones(d_g)]; return st   # geometry embedding is learned, not normalised


def train(a):
    import train61 as T61
    out = MD / a.tag; out.mkdir(parents=True, exist_ok=True)
    if (out / "model.pt").exists():
        print("exists", a.tag); return
    dev = os.environ.get("OPLAY_DEVICE", "cuda"); t0 = time.time(); torch.manual_seed(a.seed); np.random.seed(a.seed)
    D = load_data(a.milestone); TG, ids = T61.tables(dev)
    oid_e = np.array([ids["obj"][s] for s in D["system"]]); gid_e = np.array([ids["grasp"][g] for g in D["grasp"]]); fid_e = np.array([ids["fix"][f] for f in D["fix"]])
    T = L1.Ticks(D, "train"); V = L1.Ticks(D, "val"); st = stats61(T); model = Step61(a.family, st).to(dev); core = model.core
    n_par = sum(p.numel() for p in model.parameters()); print(a.tag, a.family, "params", n_par, "train transitions", len(T.idx), "val transitions", len(V.idx), flush=True)
    tt = lambda x, dt=torch.float32: torch.as_tensor(x, dtype=dt, device=dev)

    def table(Tk):
        e = Tk.ep; return dict(S0=tt(Tk.S0), Y=(tt(Tk.Y) - core.nm.y_mu) / core.nm.y_sd, M0=tt(Tk.M0, torch.long), M1=tt(Tk.M1, torch.long), L1=tt(Tk.L1), C=tt(Tk.C), An=tt(Tk.A_nom), nom=torch.as_tensor(Tk.nom, device=dev),
                               eid=torch.as_tensor(Tk.eid, device=dev), tau=torch.as_tensor(Tk.tau, device=dev), last=tt(Tk.last.astype(np.float32)), oid=tt(oid_e[e], torch.long), gid=tt(gid_e[e], torch.long), fid=tt(fid_e[e], torch.long))
    A = table(T); B = table(V); nps = int(round(a.plan_start * a.bs)); PS = None
    if nps:
        PS = {k: (torch.as_tensor(v, device=dev) if k in ("e", "M0", "M1") else tt(v)) for k, v in L1.plan_start_table(D, T).items()}; PS["yn"] = (PS["Y"] - core.nm.y_mu) / core.nm.y_sd
    m0_prior = L1.m0_prior_of(D); n_tr, n_ep = len(T.idx), len(T.ep); del D, T                       # free the host copies (everything needed is on the device)
    import gc; gc.collect()
    params = list(model.parameters()); opt = torch.optim.AdamW(params, lr=a.lr, weight_decay=1e-4); gen = torch.Generator(device=dev).manual_seed(a.seed); brng = np.random.default_rng(a.seed)
    ck = out / "train_ckpt.pt"; log = []; step0 = 0; best = (np.inf, None, 0)
    if ck.exists():
        Sv = torch.load(ck, weights_only=False, map_location=dev); model.load_state_dict(Sv["model"]); opt.load_state_dict(Sv["opt"]); log = Sv["log"]; step0 = Sv["step"]; brng.bit_generator.state = Sv["brng"]; best = Sv["best"]; print("resume", step0, flush=True)

    def batch_loss(Z, b, k, g, ps=None, noise=True):
        e = Z["eid"][b]; s_b, m0_b, tau_b, y_b, m1_b, l1_b, la_b = Z["S0"][b], Z["M0"][b], Z["tau"][b], Z["Y"][b], Z["M1"][b], Z["L1"][b], Z["last"][b]
        if ps is not None:
            e = torch.cat([e, PS["e"][ps]]); s_b = torch.cat([s_b, PS["S0"][ps]]); m0_b = torch.cat([m0_b, PS["M0"][ps]]); tau_b = torch.cat([tau_b, torch.zeros_like(ps)]); y_b = torch.cat([y_b, PS["yn"][ps]])
            m1_b = torch.cat([m1_b, PS["M1"][ps]]); l1_b = torch.cat([l1_b, PS["L1"][ps]]); la_b = torch.cat([la_b, PS["last"][ps]])
        s_in = s_b + (a.noise * core.nm.s_sd * torch.randn(len(e), L1.DS, device=dev, generator=g) if noise else 0.0)
        m_in = Fn.one_hot(m0_b, L1.NMODE).float(); act = L1.action_feats(Z["An"][e], Z["nom"][e], tau_b); c = torch.cat([Z["C"][e], model.geo(Z["oid"][e], Z["gid"][e], Z["fid"][e], TG)], 1)
        if a.family == "mlp":
            d, ml, ll, el = core.members[k](core.inp(s_in, m_in, act, c)); Lc = ((d - y_b) ** 2).mean()
        else:
            tdf = torch.randint(0, core.T, (len(e),), device=dev, generator=g); ab = core.abar[tdf][:, None]; ns = torch.randn(len(e), L1.DY, device=dev, generator=g)
            x0 = core.x0(s_in, m_in, act, c, ab.sqrt() * y_b + (1 - ab).sqrt() * ns, tdf); Lc = ((x0 - y_b) ** 2).mean(); ml, ll, el = core.discrete(s_in, m_in, act, c)
        Lm = Fn.cross_entropy(ml.reshape(-1, L1.NMODE), m1_b.reshape(-1)); Ll = Fn.binary_cross_entropy_with_logits(ll, l1_b); Le = Fn.binary_cross_entropy_with_logits(el, la_b)
        return Lc + 0.5 * Lm + 0.2 * Ll + 0.2 * Le, dict(cont=float(Lc), mode=float(Lm), lost=float(Ll), end=float(Le))

    @torch.no_grad()
    def val_loss():
        model.eval(); g = torch.Generator(device=dev).manual_seed(123); idx = np.random.default_rng(1).permutation(len(V.idx))[:200000]; tot = 0.0; n = 0
        for i in range(0, len(idx), 8192):
            b = torch.as_tensor(idx[i:i + 8192], device=dev)
            for k in (range(len(core.members)) if a.family == "mlp" else [None]):
                L, _ = batch_loss(B, b, k, g, noise=False); tot += float(L) * len(b); n += len(b)
        return tot / max(1, n)
    N = n_tr; win = []
    for step in range(step0, a.steps):
        lr_ = a.lr * min(1.0, (step + 1) / 300) * (0.5 * (1 + math.cos(math.pi * step / a.steps)) * 0.95 + 0.05)
        for g_ in opt.param_groups:
            g_["lr"] = lr_
        model.train(); L = 0.0
        for k in (range(len(core.members)) if a.family == "mlp" else [None]):
            b = torch.as_tensor(brng.integers(0, N, a.bs - nps), device=dev); ps = torch.as_tensor(brng.integers(0, len(PS["e"]), nps), device=dev) if nps else None
            Lk, parts = batch_loss(A, b, k, gen, ps); L = L + Lk
        opt.zero_grad(); L.backward(); torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); win.append(parts)
        if (step + 1) % 1000 == 0 or step == a.steps - 1:
            log.append(dict(step=step + 1, lr=lr_, **{k: float(np.mean([w[k] for w in win])) for k in win[0]}, s=round(time.time() - t0))); win = []
            if (step + 1) % a.val_every == 0 or step == a.steps - 1:
                v = val_loss(); log[-1]["val"] = v
                if v < best[0]:
                    best = (v, {k: t.detach().cpu().clone() for k, t in model.state_dict().items()}, step + 1)
            print(a.tag, json.dumps(log[-1]), flush=True)
            if step + 1 < a.steps and (step + 1) % 2000 == 0:
                tmp = Path(str(ck) + ".tmp"); torch.save(dict(model=model.state_dict(), opt=opt.state_dict(), log=log, step=step + 1, brng=brng.bit_generator.state, best=best), tmp); os.replace(tmp, ck)
    blob = dict(family=a.family, cfg=core.cfg, state=best[1], stats=st, m0_prior=m0_prior, args=vars(a), params=n_par, log=log, n_transitions=n_tr, n_episodes=n_ep, best_val=best[0], best_step=best[2],
                ids={k: list(v) for k, v in ids.items()}, train_wall_s=round(time.time() - t0, 1))
    tmp = out / "model.pt.tmp"; torch.save(blob, tmp); os.replace(tmp, out / "model.pt"); ck.unlink(missing_ok=True); print("TRAINL161_DONE", a.tag, n_par, "best", best[2], best[0], blob["train_wall_s"], flush=True)


def load(path, dev="cpu"):
    B = torch.load(Path(path) / "model.pt", weights_only=False, map_location="cpu"); m = Step61(B["family"], B["stats"]); m.load_state_dict(B["state"]); m.core.fm = bool(B.get("l1fm62")); return m.to(dev).eval(), B


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["data", "merge", "train"]); ap.add_argument("--milestone", type=int, default=1200); ap.add_argument("--part", type=int, default=0); ap.add_argument("--parts", type=int, default=1)
    ap.add_argument("--family", choices=["mlp", "dit"], default="mlp"); ap.add_argument("--tag", default=None); ap.add_argument("--steps", type=int, default=80000); ap.add_argument("--bs", type=int, default=1024); ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--seed", type=int, default=0); ap.add_argument("--noise", type=float, default=0.02); ap.add_argument("--plan-start", type=float, default=0.1); ap.add_argument("--val-every", type=int, default=2000)
    a = ap.parse_args(); dict(data=data, merge=merge, train=train)[a.mode](a)
