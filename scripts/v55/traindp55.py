"""Phase 5.5 Route A trainer (PLAN_55 §7.1–7.2): Diffusion Policy (--model dp) or Gaussian-mixture BC control (--model bc) on dpdata55 npz files.
Subsets (positive windows of the TRAIN split only):
  S      demonstration windows (successful complete teacher trials)
  SR     S + recovery suffixes, subsampled by EPISODE to the same window count as S (--match S size) when --match is given
  all    every positive window (demo + recovery + dagger)
Sampler audit: every batch's window ids are asserted to belong to the requested subset; unique ancestors / episodes / windows and sampled-id
statistics are written to sampler.json. Checkpoints (net, EMA, optimiser, RNG, step) every --ckpt-s seconds (atomic), best.pt by held-out
sampled-action error (EMA weights), last.pt at the end; curve.jsonl is appended. Resumes from ckpt.pt. Pauses while results/phase_5_5/.pause exists.
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v55/traindp55.py --data results/phase_5_5/data/dp/D1.npz --model dp --subset S --out results/phase_5_5/models/dp/A_DP_S"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src")
from opportunistic_play.phase55 import dp55 as DP


def atomic_save(obj, f):
    f = Path(f); tmp = f.with_suffix(f.suffix + ".tmp"); torch.save(obj, tmp); os.replace(tmp, f)


def load_data(paths):
    Xs, As, EPs, POSs, metas, off_ep, off_n = [], [], [], [], [], 0, 0; eps = []
    for p in paths:
        z = np.load(p); m = json.loads(Path(str(p).replace(".npz", ".json")).read_text())
        Xs.append(z["X"]); As.append(z["A"]); EPs.append(z["ep"] + off_ep); POSs.append(z["pos"])
        for e in m["episodes"]:
            eps.append(dict(e, start=e["start"] + off_n, data=str(p)))
        off_ep += len(m["episodes"]); off_n += len(z["X"]); metas.append(m)
    return np.concatenate(Xs), np.concatenate(As), np.concatenate(EPs), np.concatenate(POSs), eps, metas[0]


def window_index(eps, pos, subset, split, match=None, seed=0):
    rng = np.random.default_rng(seed); ids = []; srcs = {"S": ("demo",), "SR": ("demo", "recovery"), "SRD": ("demo", "recovery"), "all": ("demo", "recovery", "dagger"), "R": ("recovery",)}[subset]
    chosen = [i for i, e in enumerate(eps) if e["split"] == split and e["src"] in srcs and e["success"]]
    if match is not None and subset in ("SR", "SRD"):                                                             # matched window count: keep all recovery episodes, subsample demo episodes
        rec = [i for i in chosen if eps[i]["src"] != "demo"]; dem = [i for i in chosen if eps[i]["src"] == "demo"]; n_rec = sum(eps[i]["n_pos"] for i in rec); rng.shuffle(dem); keep = []; tot = n_rec
        for i in dem:
            if tot >= match:
                break
            keep.append(i); tot += eps[i]["n_pos"]
        chosen = sorted(rec + keep)
    if subset == "SRD":                                                                                 # SR selection (same match / seed) + every DAgger episode
        chosen = sorted(chosen + [i for i, e in enumerate(eps) if e["split"] == split and e["src"] == "dagger" and e["success"]])
    for i in chosen:
        e = eps[i]; w = np.where(pos[e["start"]:e["start"] + e["T"]])[0] + e["start"]; ids.append(w)
    return (np.concatenate(ids) if ids else np.zeros(0, np.int64)), chosen


def make_batch(X, A, ep_start, ep_end, n_idx, L, H, no_goal=False, goal_cols=None):
    """n_idx: global state indices (window starts). Observation history rows n-L+1..n clipped to the episode start; action rows n..n+H-1,
    zero beyond the episode's last state (the trial ends with zero-action hold ticks)."""
    s = ep_start[n_idx]; e = ep_end[n_idx]; oh = np.maximum(n_idx[:, None] + np.arange(-L + 1, 1)[None], s[:, None]); O = X[oh]
    ah = n_idx[:, None] + np.arange(H)[None]; m = ah <= e[:, None]; Ach = A[np.minimum(ah, e[:, None])] * m[..., None]
    if no_goal:
        O = O.copy(); O[..., goal_cols[0]:goal_cols[1]] = 0.0
    return O, Ach


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--data", nargs="+", required=True); ap.add_argument("--model", default="dp", choices=["dp", "bc"]); ap.add_argument("--subset", default="S", choices=["S", "SR", "SRD", "all", "R"]); ap.add_argument("--match", type=int, default=None, help="matched positive-window count (SR)")
    ap.add_argument("--steps", type=int, default=20000); ap.add_argument("--bs", type=int, default=256); ap.add_argument("--lr", type=float, default=None); ap.add_argument("--out", required=True); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--no-goal", action="store_true", help="control: goal columns zeroed in training and inference")
    ap.add_argument("--dims", default="64,128,256"); ap.add_argument("--pred", default="eps", choices=["eps", "x0"]); ap.add_argument("--n-infer", type=int, default=10); ap.add_argument("--ckpt-s", type=float, default=180.0); ap.add_argument("--eval-every", type=int, default=1000); ap.add_argument("--tiny", type=int, default=None, help="tiny-fit: use only this many training episodes (and evaluate on them)"); ap.add_argument("--init", default=None); ap.add_argument("--stop-at", type=int, default=None, help="end training at this step with the learning-rate schedule of --steps (schedule-matched comparisons)")
    a = ap.parse_args(); dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); torch.manual_seed(a.seed); np.random.seed(a.seed)
    X, A, EP, POS, eps, meta = load_data(a.data); ep_start = np.array([e["start"] for e in eps])[EP]; ep_end = np.array([e["start"] + e["T"] - 1 for e in eps])[EP]; L, H = DP.L_HIST, DP.H_PRED; gc = meta["goal_cols"]
    tr_idx, tr_eps = window_index(eps, POS, a.subset, "train", a.match, a.seed)
    if a.tiny:
        by = {t: [i for i in tr_eps if eps[i]["task"] == t] for t in ("reorient", "reposition", "repose")}; rr = []
        while len(rr) < a.tiny and any(by.values()):
            for t in by:
                if by[t] and len(rr) < a.tiny:
                    rr.append(by[t].pop(0))
        tr_eps = sorted(rr); keep = np.isin(EP[tr_idx], tr_eps); tr_idx = tr_idx[keep]
    va_idx, va_eps = (window_index(eps, POS, "all", "val")) if not a.tiny else (tr_idx, tr_eps)
    allowed = set(tr_idx.tolist())
    samp = dict(subset=a.subset, match=a.match, train_windows=int(len(tr_idx)), train_episodes=len(tr_eps), train_ancestors=len({eps[i]["ancestor"] for i in tr_eps}), by_src={s: sum(1 for i in tr_eps if eps[i]["src"] == s) for s in ("demo", "recovery", "dagger")},
                by_task={t: sum(1 for i in tr_eps if eps[i]["task"] == t) for t in ("reorient", "reposition", "repose")}, val_windows=int(len(va_idx)), val_episodes=len(va_eps), data=a.data, no_goal=a.no_goal, tiny=a.tiny)
    assert len(tr_idx) > 0, "empty training subset"
    obs_dim = X.shape[1]; pol = DP.DiffusionPolicy(obs_dim, dims=tuple(int(x) for x in a.dims.split(",")), n_infer=a.n_infer, pred=a.pred) if a.model == "dp" else DP.GMMPolicy(obs_dim)
    O_fit, _ = make_batch(X, A, ep_start, ep_end, tr_idx, L, H, a.no_goal, gc); pol.norm.fit(O_fit.reshape(-1, obs_dim)); del O_fit
    if a.init:
        pol.load_state_dict(torch.load(a.init, map_location="cpu", weights_only=False)["ema"])
    pol.to(dev); ema = DP.build(a.model, pol.cfg).to(dev); ema.load_state_dict(pol.state_dict()); [p.requires_grad_(False) for p in ema.parameters()]
    lr = a.lr or (1e-4 if a.model == "dp" else 3e-4); opt = torch.optim.AdamW(pol.parameters(), lr=lr, weight_decay=1e-6); sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / 500) * 0.5 * (1 + np.cos(np.pi * min(s, a.steps) / a.steps)))
    step = 0; best = np.inf; t_start = time.time(); wall0 = 0.0; seen = np.zeros(0, np.int64); seen_count = 0
    if (out / "ckpt.pt").exists():
        ck = torch.load(out / "ckpt.pt", map_location=dev, weights_only=False); pol.load_state_dict(ck["net"]); ema.load_state_dict(ck["ema"]); opt.load_state_dict(ck["opt"]); sched.load_state_dict(ck["sched"]); step = ck["step"]; best = ck["best"]; wall0 = ck.get("wall", 0.0); torch.set_rng_state(ck["rng"]); np.random.set_state(ck["np_rng"]); seen_count = ck.get("seen", 0); print(f"resumed at step {step}", flush=True)
    (out / "sampler.json").write_text(json.dumps(samp, indent=1)); params = sum(p.numel() for p in pol.parameters())
    cfg = dict(kind=a.model, cfg=pol.cfg, args=vars(a), params=int(params), sampler=samp, goal_cols=gc, obs_dim=obs_dim, com_b=meta["com_b"]); (out / "cfg.json").write_text(json.dumps(cfg, indent=1, default=str))
    rng_v = np.random.default_rng(123); va_sub = va_idx[rng_v.choice(len(va_idx), min(512, len(va_idx)), replace=False)] if len(va_idx) else va_idx
    def evaluate():
        ema.eval(); g = torch.Generator(device=dev).manual_seed(7); O, Ach = make_batch(X, A, ep_start, ep_end, va_sub, L, H, a.no_goal, gc); O = torch.as_tensor(O, device=dev); Ach = torch.as_tensor(Ach, device=dev)
        torch.manual_seed(7); lv = float(ema.loss(O, Ach).item()); S = ema.sample(O, gen=g); e2 = float(((S[:, :2] - Ach[:, :2]) ** 2).mean().item()); e16 = float(((S - Ach) ** 2).mean().item()); return dict(val_loss=lv, val_mse_first2=e2, val_mse_chunk=e16)
    last_ck = time.time(); curve = open(out / "curve.jsonl", "a")
    end_step = min(a.steps, a.stop_at) if a.stop_at else a.steps
    while step < end_step:
        if step % 50 == 0:
            while Path("results/phase_5_5/.pause").exists() or (dev.startswith("cuda") and Path("results/phase_5_5/.pause_gpu").exists()):
                atomic_save(dict(net=pol.state_dict(), ema=ema.state_dict(), opt=opt.state_dict(), sched=sched.state_dict(), step=step, best=best, wall=wall0 + time.time() - t_start, rng=torch.get_rng_state(), np_rng=np.random.get_state(), seen=seen_count, kind=a.model, cfg=pol.cfg), out / "ckpt.pt"); time.sleep(30)
        pol.train(); b = tr_idx[np.random.randint(0, len(tr_idx), a.bs)]
        if step < 200 or step % 500 == 0:
            assert np.isin(b, tr_idx).all() and all(int(x) in allowed for x in b[:16]), "sampler drew a window outside the requested subset"
        seen_count += len(b); O, Ach = make_batch(X, A, ep_start, ep_end, b, L, H, a.no_goal, gc); loss = pol.loss(torch.as_tensor(O, device=dev), torch.as_tensor(Ach, device=dev))
        opt.zero_grad(set_to_none=True); loss.backward(); torch.nn.utils.clip_grad_norm_(pol.parameters(), 1.0); opt.step(); sched.step(); step += 1
        with torch.no_grad():
            dcy = min(0.999, (1 + step) / (10 + step))
            for pe, pp in zip(ema.parameters(), pol.parameters()):
                pe.mul_(dcy).add_(pp.detach(), alpha=1 - dcy)
            for be, bp in zip(ema.buffers(), pol.buffers()):
                be.copy_(bp)
        if not np.isfinite(loss.item()):
            raise RuntimeError(f"non-finite loss at step {step}")
        if step % a.eval_every == 0 or step == end_step:
            ev = evaluate(); row = dict(step=step, train_loss=float(loss.item()), wall=round(wall0 + time.time() - t_start, 1), lr=sched.get_last_lr()[0], seen=int(seen_count), **ev); curve.write(json.dumps(row) + "\n"); curve.flush(); print(json.dumps(row), flush=True)
            if ev["val_mse_first2"] < best:
                best = ev["val_mse_first2"]; atomic_save(dict(net=pol.state_dict(), ema=ema.state_dict(), step=step, kind=a.model, cfg=pol.cfg, metrics=row, goal_cols=gc, no_goal=a.no_goal, com_b=meta["com_b"]), out / "best.pt")
        if time.time() - last_ck > a.ckpt_s:
            atomic_save(dict(net=pol.state_dict(), ema=ema.state_dict(), opt=opt.state_dict(), sched=sched.state_dict(), step=step, best=best, wall=wall0 + time.time() - t_start, rng=torch.get_rng_state(), np_rng=np.random.get_state(), seen=seen_count, kind=a.model, cfg=pol.cfg), out / "ckpt.pt"); last_ck = time.time()
    atomic_save(dict(net=pol.state_dict(), ema=ema.state_dict(), step=step, kind=a.model, cfg=pol.cfg, goal_cols=gc, no_goal=a.no_goal, com_b=meta["com_b"]), out / "last.pt")
    atomic_save(dict(net=pol.state_dict(), ema=ema.state_dict(), opt=opt.state_dict(), sched=sched.state_dict(), step=step, best=best, wall=wall0 + time.time() - t_start, rng=torch.get_rng_state(), np_rng=np.random.get_state(), seen=seen_count, kind=a.model, cfg=pol.cfg), out / "ckpt.pt")
    t_inf = time.time(); O, _ = make_batch(X, A, ep_start, ep_end, va_sub[:1] if len(va_sub) else tr_idx[:1], L, H, a.no_goal, gc); ema_cpu = DP.build(a.model, pol.cfg); ema_cpu.load_state_dict({k: v.cpu() for k, v in ema.state_dict().items()}); ema_cpu.eval(); torch.set_num_threads(1)
    t0 = time.time(); [ema_cpu.sample(torch.as_tensor(O)) for _ in range(5)]; lat = (time.time() - t0) / 5
    (out / "metrics.json").write_text(json.dumps(dict(final=evaluate(), best_first2=best, steps=step, wall_s=round(wall0 + time.time() - t_start, 1), params=int(params), cpu_latency_s_per_chunk=round(lat, 4), sampler=samp), indent=1)); print("done", flush=True)


if __name__ == "__main__":
    main()
