"""Phase 5.7 DiT outcome model (scripts/v57/dit57.py): training with the C_all recipe and offline evaluation with the C_all metrics.
train: the full 90 206-candidate pool (results/phase_5_5b/data/grid_pool.pt; C_all = every source, every candidate), training mean / sd
       normalisation clipped to [-8, 8], batches of 256 with 25 % face-change candidates, AdamW 3e-4 / wd 1e-4, 300 warmup + cosine to 5 %, grad
       clip 1.0, seed 0; EMA (0.999, with the usual (1 + s) / (10 + s) warm start) used for sampling. Checkpoint every 1 000 steps (atomic;
       an interrupted run resumes from it). The pool is freed before training (peak host memory ~4.5 GB while loading).
eval : held-out natural (pc_cache Gv / Xv / Yv), edge_val and refine_val sets, loaded one at a time; K DDIM samples per candidate (10 steps,
       fixed seed) -> pc55b face-head style P (dit57.pc_dict) -> pc55b.evaluate and grid55b.ev_extra UNCHANGED. Extras per set:
       detect_tiefair (midrank AUROC and threshold-grouped AP: the sample-fraction score has many ties, which the unchanged functions order
       arbitrarily), sample_rank (ranking by the expected goal cost over the K samples + 180 p(loss), the closed-loop mixture scoring), and the
       same extras recomputed for the C_all reference MLP (sanity: its unchanged metrics must reproduce its metrics.json).
  bash scripts/guard/launch.sh p57_dit_train 8G --env opman_gpu --wait -- env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v57/traindit57.py train --tag DIT_a
  bash scripts/guard/launch.sh p57_dit_eval 7G --env opman_gpu --wait -- env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v57/traindit57.py eval --tag DIT_a
-> results/phase_5_7/models/<tag>/{model.pt, metrics.json}"""
import argparse, copy, gc, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.stats import rankdata

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v57")
import dit57 as D
import grid55b as GR
import pc55b as PC
import rank55 as RK

MD = Path("results/phase_5_7/models"); REF = Path("results/phase_5_5b/models/ctl/C_all")


def atomic_save(obj, path):
    torch.save(obj, str(path) + ".tmp"); os.replace(str(path) + ".tmp", path)


def atomic_json(obj, path):
    Path(str(path) + ".tmp").write_text(json.dumps(obj, indent=1)); os.replace(str(path) + ".tmp", path)


def train(a):
    out = MD / a.tag; out.mkdir(parents=True, exist_ok=True)
    if (out / "model.pt").exists():
        print("exists", a.tag); return
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); t0 = time.time(); torch.manual_seed(a.seed); np.random.seed(a.seed)
    Pl = torch.load(GR.D / "grid_pool.pt", weights_only=False); G, X, Y = Pl["G"], Pl["X"], Pl["Y"]
    srcs = np.array([GR.source_of(G, y) for y in Y]); tr = np.where(np.isin(srcs, a.sources.split(",")))[0]; Ytr = [Y[i] for i in tr]; cats = np.array([GR.cat_of(y) for y in Ytr])
    info = dict(n=int(len(tr)), groups=len({y["g"] for y in Ytr}), composition={c: int((cats == c).sum()) for c in ("face", "refine", "other")}, by_source={s: int((srcs[tr] == s).sum()) for s in ("old", "T1flip", "edge", "refine")})
    mu = X[tr].mean(0); sd = X[tr].std(0).clip(1e-2); xt = torch.as_tensor(np.clip((X[tr] - mu) / sd, -8, 8), dtype=torch.float32).to(dev)
    yy = np.concatenate([np.stack([y["dcom"] for y in Ytr]), np.stack([y["rel6"] for y in Ytr])], 1).astype(np.float64); lost = np.array([y["lost"] for y in Ytr], np.float32)
    y_mu = yy[lost < 0.5].mean(0); y_sd = yy[lost < 0.5].std(0).clip(0.05); yt = torch.as_tensor((yy - y_mu) / y_sd, dtype=torch.float32).to(dev); lt = torch.as_tensor(lost).to(dev)
    isf = np.array([y["mode"] == 3 for y in Ytr]); w = np.where(isf, a.face_frac / max(1, isf.sum()), (1 - a.face_frac) / max(1, (~isf).sum())) if (a.face_frac >= 0 and isf.any()) else np.full(len(tr), 1.0 / len(tr))
    batch_face = float(w[isf].sum()); del Pl, G, X, Y, Ytr, srcs, yy; gc.collect()
    model = D.DiT57(h=a.h, depth=a.depth, heads=a.heads, T=a.T).to(dev); ema = copy.deepcopy(model).eval(); opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=1e-4)
    brng = np.random.default_rng(a.seed); gen = torch.Generator(device=dev).manual_seed(a.seed); log = []; step0 = 0; ck = out / "train_ckpt.pt"
    if ck.exists():                                                                                 # resume after an interruption
        S = torch.load(ck, weights_only=False, map_location="cpu"); model.load_state_dict(S["net"]); ema.load_state_dict(S["ema"]); opt.load_state_dict(S["opt"]); brng.bit_generator.state = S["brng"]; gen.set_state(S["gen"]); log = S["log"]; step0 = S["step"]; print("resume", step0, flush=True)
    win = []
    for step in range(step0, a.steps):
        b = torch.as_tensor(brng.choice(len(tr), a.bs, p=w), device=dev); lr_ = a.lr * min(1.0, (step + 1) / 300) * (0.5 * (1 + np.cos(np.pi * step / a.steps)) * 0.95 + 0.05)
        for gp in opt.param_groups:
            gp["lr"] = lr_
        model.train(); L, Ld, Lb = D.losses(model, xt[b], yt[b], lt[b], gen); opt.zero_grad(); L.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step()
        dec = min(a.ema, (1 + step) / (10 + step))
        with torch.no_grad():
            for pe, pm in zip(ema.parameters(), model.parameters()):
                pe.mul_(dec).add_(pm.detach(), alpha=1 - dec)
        win.append((float(L), float(Ld), float(Lb)))
        if (step + 1) % 250 == 0 or step == a.steps - 1:
            m = np.mean(win, 0); log.append(dict(step=step + 1, loss=float(m[0]), diff=float(m[1]), bce=float(m[2]), lr=lr_)); win = []
            if (step + 1) % 1000 == 0 or step == a.steps - 1:
                print(a.tag, json.dumps(log[-1]), round(time.time() - t0), "s", flush=True)
        if (step + 1) % 1000 == 0 and step + 1 < a.steps:
            atomic_save(dict(net=model.state_dict(), ema=ema.state_dict(), opt=opt.state_dict(), brng=brng.bit_generator.state, gen=gen.get_state(), log=log, step=step + 1), ck)
    params = model.n_params()
    atomic_save(dict(cfg=model.cfg, net={k: v.cpu() for k, v in model.state_dict().items()}, ema={k: v.cpu() for k, v in ema.state_dict().items()}, mu=mu, sd=sd, y_mu=y_mu, y_sd=y_sd, d_in=D.D_IN, args=vars(a), params=params,
                     log=log, info=dict(info, batch_face_frac=batch_face), train_wall_s=round(time.time() - t0, 1)), out / "model.pt")
    if ck.exists():
        ck.unlink()
    print("TRAINDIT57_DONE", a.tag, "params", params, "wall", round(time.time() - t0, 1), flush=True)


# ---------------------------------------------------------------------------- evaluation
def auroc_mid(s, y):
    s = np.asarray(s, float); y = np.asarray(y, bool); n1 = y.sum(); n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return None
    r = rankdata(s); return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def ap_ties(s, y):
    """Average precision with tied scores forming one threshold (sklearn's definition)."""
    s = np.asarray(s, float); y = np.asarray(y, bool); o = np.argsort(-s, kind="stable"); s_ = s[o]; y_ = y[o]; tp = np.cumsum(y_); k = np.r_[np.where(np.diff(s_))[0], len(s_) - 1]
    tp = tp[k]; prec = tp / (k + 1); rec = tp / max(1, y.sum()); return float(np.sum(np.diff(np.r_[0.0, rec]) * prec))


def detect_tiefair(Y, P):
    ys = np.array([y["mode"] == 3 for y in Y]); keep = np.array([not y["lost"] for y in Y]); f0 = np.array([PC.FACES.index(PC.face_of(y["R0"])) for y in Y]); s = 1 - P["face_prob"][np.arange(len(Y)), f0]
    return dict(auroc=auroc_mid(s[keep], ys[keep]), ap=ap_ties(s[keep], ys[keep]), n_distinct_scores=int(len(np.unique(s[keep]))))


def sample_rank(G, Y, com, Rm, pl):
    """Same-root ranking (as pc55b.evaluate) by the expected settled goal cost over the K samples + LOST x p(loss) (closed-loop mixture scoring)."""
    byg = {}
    for n, y in enumerate(Y):
        byg.setdefault(y["g"], []).append(n)
    reg, rec = [], []
    for gi, idx in byg.items():
        if len(idx) < 2:
            continue
        g = G.groups[gi]; goal = g["goal"]; fn = g["face_now"]; Js = RK.cost_np(np.stack([Y[n]["ce"] for n in idx]), np.stack([Y[n]["Re"] for n in idx]), goal, fn, np.array([Y[n]["lost"] for n in idx]))
        Jp = np.mean([RK.cost_np(com[k, idx], Rm[k, idx], goal, fn, np.zeros(len(idx))) for k in range(com.shape[0])], 0) + RK.LOST * pl[idx]; k = int(np.argmin(Jp)); reg.append(float(Js[k] - Js.min())); rec.append(float(Js[k] <= Js.min() + 5.0))
    return dict(regret_mean=float(np.mean(reg)), regret_median=float(np.median(reg)), top1_recall=float(np.mean(rec)), n_groups=len(reg))


def sets():
    """Yield (name, G, X, Y) one held-out set at a time (frees the rest of pc_cache, which also holds the training groups)."""
    C = torch.load("results/phase_5_5b/data/pc_cache.pt", weights_only=False); G, X, Y = C["Gv"], C["Xv"], C["Yv"]; del C; gc.collect(); yield "natural", G, X, Y; del G, X, Y; gc.collect()
    for nm in ("edge_val", "refine_val"):
        C = torch.load(GR.D / f"grid_{nm}.pt", weights_only=False); G, X, Y = C["G"], C["X"], C["Y"]; del C; gc.collect(); yield nm, G, X, Y; del G, X, Y; gc.collect()


def evaluate(a):
    out = MD / a.tag; dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); t0 = time.time(); model, M = D.load_model(out, dev)
    R = torch.load(REF / "model.pt", weights_only=False, map_location="cpu"); ref_nets = [PC.Net(R["d_in"], "face") for _ in R["nets"]]
    for n_, sd_ in zip(ref_nets, R["nets"]):
        n_.load_state_dict(sd_); n_.to(dev).eval()
    ref_stored = json.loads((REF / "metrics.json").read_text()); Ks = sorted({a.K} | set(int(k) for k in a.extra_K.split(",") if k)); res = dict(tag=a.tag, **M["info"], args=M["args"], eval_args=vars(a), params=M["params"], log=M["log"]); ref = {}; extra = {}
    for nm, G, X, Y in sets():
        xn = torch.as_tensor(np.clip((X - M["mu"]) / M["sd"], -8, 8), dtype=torch.float32).to(dev); pl = D.p_lost(model, xn).cpu().numpy(); t1 = time.time()
        for K in Ks:
            ys = D.sample(model, xn, K=K, steps=a.ddim_steps, seed=a.seed); com, Rm = D.decode_samples(ys, Y, M["y_mu"], M["y_sd"]); P = D.pc_dict(com, Rm, pl)
            r = dict(PC.evaluate(G, Y, P, "face"), detect=GR.ev_extra(G, Y, P), detect_tiefair=detect_tiefair(Y, P), sample_rank=sample_rank(G, Y, com, Rm, pl), spread_med=float(np.median(D.plan_dict(com, Rm, pl)["spread"])), sample_s=round(time.time() - t1, 1))
            if K == a.K:
                res[nm] = r
            else:
                extra.setdefault(f"K{K}", {})[nm] = r
            print(a.tag, nm, f"K={K}", json.dumps(dict(ap=r["detect"]["ap"], auroc=r["detect"]["auroc"], tf=r["detect_tiefair"], top1=r["top1_recall"], regret=r["regret_mean"], s_rank=r["sample_rank"], refine=r["refine"]["rot_med"], other=r["other"]["rot_med"])), flush=True); t1 = time.time()
        xr = torch.as_tensor(np.clip((X - R["mu"]) / R["sd"], -8, 8), dtype=torch.float32).to(dev)
        with torch.no_grad():
            Pr = PC.decode(torch.stack([n_(xr) for n_ in ref_nets]).cpu(), Y, "face")
        ev = PC.evaluate(G, Y, Pr, "face"); det = GR.ev_extra(G, Y, Pr)
        ref[nm] = dict(detect_tiefair=detect_tiefair(Y, Pr), reproduces_stored=bool(abs(det["ap"] - ref_stored[nm]["detect"]["ap"]) < 1e-3 and abs(ev["top1_recall"] - ref_stored[nm]["top1_recall"]) < 1e-3 and abs(ev["regret_mean"] - ref_stored[nm]["regret_mean"]) < 1e-2),
                       recomputed=dict(ap=det["ap"], auroc=det["auroc"], top1_recall=ev["top1_recall"], regret_mean=ev["regret_mean"], refine_rot_med=ev["refine"]["rot_med"], other_rot_med=ev["other"]["rot_med"]))
        print("C_all", nm, json.dumps(ref[nm]), flush=True); del xn, xr; gc.collect()
    res["extra_K"] = extra; res["ref_C_all"] = ref; res["wall_s"] = round(M.get("train_wall_s", 0.0) + time.time() - t0, 1); res["eval_wall_s"] = round(time.time() - t0, 1)
    atomic_json(res, out / "metrics.json"); print("EVALDIT57_DONE", a.tag, res["eval_wall_s"], flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["train", "eval"]); ap.add_argument("--tag", required=True); ap.add_argument("--sources", default="old,T1flip,edge,refine"); ap.add_argument("--face-frac", type=float, default=0.25)
    ap.add_argument("--h", type=int, default=192); ap.add_argument("--depth", type=int, default=4); ap.add_argument("--heads", type=int, default=6); ap.add_argument("--T", type=int, default=100); ap.add_argument("--ema", type=float, default=0.999)
    ap.add_argument("--steps", type=int, default=6000); ap.add_argument("--bs", type=int, default=256); ap.add_argument("--lr", type=float, default=3e-4); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--K", type=int, default=8, help="eval: samples per candidate (primary)"); ap.add_argument("--extra-K", default="32", help="eval: additional sample counts (sensitivity)"); ap.add_argument("--ddim-steps", type=int, default=10)
    a = ap.parse_args()
    train(a) if a.mode == "train" else evaluate(a)
