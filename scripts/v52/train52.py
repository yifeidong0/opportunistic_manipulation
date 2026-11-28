"""Phase 5.2 ensemble trainer (CLAUDE_INSTRUCTIONS_52 §9.2–9.3): Ens52 (phase52/ens52) on chunks52 tokens; identical data roots → lineage /
sibling-group split (chunks41 rules: val lineages h16(root) % 5 == 0, test = whole shards), fixed validation set (n-val held-out chunks +
same-start sibling groups for ranking), matched sampler / batch / optimizer / step rule; --max-episodes deterministically subsamples the TRAIN
episodes (sha256 order) for the matched-count control. Validation every --val-every steps: train / val loss (+ parts), position and SO(3) errors
at 10 / 20 / 40 ticks (all / face-change subset / no-face), landing-face recall and Brier, same-start ranking (Spearman ρ, top-1 regret, top-1 /
top-3), ensemble spread vs realised error, lr, wall. Registered composite (lower is better) = rot40 on the face-change subset (deg; all chunks if
the subset has < 20 chunks) + same-start top-1 regret (deg). `best.pt` by composite, `last.pt`, resumable `ckpt.pt`; early stop after --patience
validations without composite improvement (after --min-steps). Convergence diagnosis written to metrics.json (converged / overfit / underfit).
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v52/train52.py --roots results/phase_5_2/wm/data/Ours52 --out results/phase_5_2/wm/models/Ours52_w256 --h 256 --depth 3"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src")
from opportunistic_play.phase52 import chunks52 as C52, ens52 as E52
from opportunistic_play.phase41 import metrics41 as X
from opportunistic_play.common import dump_json

CLAMP = 8.0; PAUSE = Path("results/phase_4_1/models/.pause"); POSE_W = 2.0


def atomic_save(obj, f):
    f = Path(f); tmp = f.with_suffix(".tmp"); torch.save(obj, tmp); os.replace(tmp, f)


def batch(D, spec, dev, rng, hist_drop):
    tok = D.build52(spec, dev); B = len(spec["ep"]); keep = torch.as_tensor((rng.random(B) >= hist_drop), device=dev)[:, None].float() if hist_drop > 0 else torch.ones(B, 1, device=dev)
    hist_ok = tok["hist_ok"] * keep; tok["hist"] = tok["hist"] * hist_ok[..., None]; tok["hist_ok"] = hist_ok
    for k in ("ctx", "hist", "appr", "act", "fut"):
        if tok.get(k) is not None:
            tok[k] = tok[k].clamp(-CLAMP, CLAMP)
    return tok


def val_groups(D, rng, n_val, n_groups, pool):
    """Fixed validation chunks: n_val random held-out episodes + up to n_groups same-start sibling groups (>= 3 members, spread of theta) from the pool."""
    sel = [rng.choice(pool, min(n_val, len(pool)), replace=False)] if len(pool) else []; e = D.e
    order = np.argsort(e["grp"][pool], kind="stable"); gs = e["grp"][pool][order]; cuts = np.flatnonzero(np.diff(gs)) + 1; members = np.split(pool[order], cuts) if len(pool) else []; cand = [m for m in members if len(m) >= 3 and np.ptp(e["theta"][m]) > 1.0]; rng.shuffle(cand)
    for m in cand[:n_groups]:
        sel.append(m)
    return np.unique(np.concatenate(sel)) if sel else np.array([], int)


@torch.no_grad()
def validate(model, D, vspec, dev, seed=1):
    rng = np.random.default_rng(seed); out = {}; B = len(vspec["ep"]); comS = []; RS = []; losses = []; parts = {}
    for i in range(0, B, 256):
        sp = {k: np.asarray(v)[i:i + 256] for k, v in vspec.items()}; tok = batch(D, sp, dev, rng, 0.0); L, pr = model.loss(tok, w_fut_pose=POSE_W); losses.append(float(L) * len(sp["ep"]))
        for k, v in pr.items():
            parts[k] = parts.get(k, 0.0) + v * len(sp["ep"])
        S = model(tok)
        cs = []; rs = []
        for k in range(S.shape[0]):
            c_, R_ = C52.decode_future(S[k], tok["meta"]); cs.append(c_.cpu()); rs.append(R_.cpu())
        comS.append(torch.stack(cs)); RS.append(torch.stack(rs))
    comS = torch.cat(comS, 1); RS = torch.cat(RS, 1); st, _ = D.state_actions(vspec, "cpu"); tau = np.ceil(np.arange(1, C52.C5.N41 + 1)[None, :] * np.asarray(vspec["Hc"])[:, None] / C52.C5.N41).astype(int)
    rows = X.physical(comS, RS, D, vspec, tau, st); summ = X.summarize(rows, D.e["src"][np.asarray(vspec["ep"])], rows["face_true"]); rk = X.ranking(rows, D.e["grp"][np.asarray(vspec["ep"])], D.e["src"][np.asarray(vspec["ep"])])
    keep = ("n", "rot10", "rot20", "rot40", "rot40_med", "pos10", "pos20", "pos40", "nm_rot40", "nm_pos40", "best", "spread", "face_recall", "face_brier", "land1", "nll"); out["val"] = {k: {kk: summ[k].get(kk) for kk in keep} for k in ("all", "face", "noface") if k in summ}
    out["val_loss"] = sum(losses) / B; out["val_parts"] = {k: v / B for k, v in parts.items()}; out["rank"] = rk.get("all"); face = summ.get("face", {}); fc_rot = face["rot40"] if face.get("n", 0) >= 20 else summ["all"]["rot40"]
    out["composite"] = float(fc_rot + (rk.get("all", {}).get("regret") or 0.0)); out["composite_parts"] = dict(rot40_face=float(fc_rot), regret=float(rk.get("all", {}).get("regret") or 0.0), face_n=int(face.get("n", 0)))
    # spread vs error calibration: Spearman between per-chunk ensemble spread and realised rotation error at 40 ticks
    from scipy.stats import spearmanr
    out["spread_err_rho"] = float(spearmanr(rows["spread"], rows["rot40"]).correlation) if B > 3 else None; return out


def diagnose(log):
    if len(log) < 3:
        return "insufficient validations"
    tr = [l["train_loss"] for l in log]; va = [l["val_loss"] for l in log]; comp = [l["composite"] for l in log]; k = max(1, len(log) // 4); recent_tr = np.mean(tr[-k:]) - np.mean(tr[-2 * k:-k]); recent_va = np.mean(va[-k:]) - np.mean(va[-2 * k:-k]); best_i = int(np.argmin(comp))
    if recent_tr < -0.002 and recent_va > 0.002:
        return "overfit: train loss still falling while validation loss rises over the last quarter of the validations"
    if recent_tr < -0.005 and recent_va < -0.005 and best_i >= len(log) - 2:
        return "underfit / not converged: train and validation losses still descending at the step cap (extend training)"
    if best_i < len(log) - 1:
        return f"converged: composite plateaued (best at validation {best_i + 1} of {len(log)})"
    return "plateau not reached within the budget but losses flat"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--roots", nargs="+", required=True); ap.add_argument("--out", required=True); ap.add_argument("--h", type=int, default=256); ap.add_argument("--depth", type=int, default=3); ap.add_argument("--members", type=int, default=5); ap.add_argument("--no-desc", action="store_true")
    ap.add_argument("--steps", type=int, default=6000); ap.add_argument("--min-steps", type=int, default=1500); ap.add_argument("--patience", type=int, default=6); ap.add_argument("--batch", type=int, default=128); ap.add_argument("--lr", type=float, default=2e-4); ap.add_argument("--wd", type=float, default=0.01); ap.add_argument("--warmup", type=int, default=300); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--val-every", type=int, default=250); ap.add_argument("--ckpt-every", type=int, default=250); ap.add_argument("--log-every", type=int, default=50); ap.add_argument("--hist-drop", type=float, default=0.3); ap.add_argument("--amp", type=int, default=1); ap.add_argument("--n-val", type=int, default=384); ap.add_argument("--n-groups", type=int, default=64); ap.add_argument("--mid-frac", type=float, default=0.2); ap.add_argument("--max-episodes", type=int, default=0, help="matched-count control: deterministic subsample of the TRAIN episodes"); ap.add_argument("--pose-weight", type=float, default=2.0, help="loss weight of the object pose part of the future tokens (repair w1 uses 6.0)")
    a = ap.parse_args(); global POSE_W; POSE_W = a.pose_weight; dev = os.environ.get("OPLAY_DEVICE", "cpu"); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); torch.manual_seed(a.seed); np.random.seed(a.seed)
    if dev.startswith("cuda") and torch.cuda.is_available():
        torch.cuda.set_per_process_memory_fraction(float(os.environ.get("OPLAY_GPU_FRACTION", "0.6")))
    t_start = time.time(); D = C52.Data52(a.roots); D.feat.to(dev); cov = D.coverage(); tr_pool = np.where(D.e["split"] == 0)[0]; va_pool = np.where(D.e["split"] == 1)[0]
    if a.max_episodes and len(tr_pool) > a.max_episodes:
        keyf = lambda i: hashlib.sha256(f"sub52|{D.e['ctx'][i]}|{D.e['scene'][i]}|{D.e['traj'][i]}".encode()).hexdigest(); tr_pool = np.array(sorted(tr_pool, key=keyf)[:a.max_episodes])
    vrng = np.random.default_rng(1); vep = val_groups(D, vrng, a.n_val, a.n_groups, va_pool); vspec = D.fixed41(vep)
    dump_json(dict(coverage=cov, roots=a.roots, args=vars(a), n_ticks=D.n_ticks, n_episodes=D.n_ep, train_episodes=int(len(tr_pool)), train_ticks=int(D.e["T"][tr_pool].sum()), val_chunks=int(len(vep)), val_groups=int(len({int(g) for g in D.e["grp"][vep]})), routes=dict(zip(*[x.tolist() for x in np.unique(D.route.astype(str), return_counts=True)])), constructed=int(D.constructed.sum()), load_s=time.time() - t_start), out / "coverage.json")
    model = E52.Ens52(a.members, a.h, a.depth, use_desc=not a.no_desc).to(dev); opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=a.wd, betas=(0.9, 0.95)); rng = np.random.default_rng(a.seed); start = 0; log = []; best = (np.inf, -1); since_best = 0
    ck = out / "ckpt.pt"
    if ck.exists():
        d = torch.load(ck, map_location=dev, weights_only=False); model.load_state_dict(d["net"]); opt.load_state_dict(d["opt"]); start = int(d["step"]) + 1; rng = np.random.default_rng(); rng.bit_generator.state = d["rng"]; log = d.get("log", []); best = tuple(d.get("best", (np.inf, -1))); since_best = int(d.get("since_best", 0)); print(f"resumed at step {start}", flush=True)
        if d.get("stopped"):
            print("already stopped", flush=True); return
    lr_at = lambda s: a.lr * min(1.0, (s + 1) / a.warmup) * (0.5 * (1 + np.cos(np.pi * min(1.0, s / max(1, a.steps)))) * 0.95 + 0.05)
    print(f"[ens52 w{a.h} d{a.depth} x{a.members}] {model.n_params() / 1e6:.2f} M params ({model.n_params() // a.members / 1e6:.2f} M per member), train {len(tr_pool)} episodes / {int(D.e['T'][tr_pool].sum())} ticks, val {len(vep)} chunks, device {dev}", flush=True)
    hs = np.random.default_rng(a.seed + 7).poisson(1.0, size=(a.members, D.n_ep)).astype(np.float32); bw = torch.as_tensor(hs, device=dev); run = []; t0 = time.time(); B = a.batch; seen = 0; stopped = False
    for step in range(start, a.steps):
        while PAUSE.exists() and dev.startswith("cuda"):
            time.sleep(5); t0 += 5
        for g in opt.param_groups:
            g["lr"] = lr_at(step)
        ep = rng.choice(tr_pool, B); spec = D.fixed41(ep) if a.mid_frac <= 0 else D.sample41(B, rng, mid_frac=a.mid_frac)
        if a.max_episodes:
            spec = D.fixed41(ep)                                                                          # the matched-count control samples only its subset (pre-contact starts)
        tok = batch(D, spec, dev, rng, a.hist_drop); model.train(); opt.zero_grad(set_to_none=True)
        with torch.autocast(device_type="cuda" if dev.startswith("cuda") else "cpu", dtype=torch.bfloat16, enabled=bool(a.amp) and dev.startswith("cuda")):
            L, lg = model.loss(tok, w_fut_pose=a.pose_weight, member_weights=bw[:, torch.as_tensor(spec["ep"], device=dev)])
        L.backward(); gn = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step(); seen += B; run.append(float(L))
        if step % a.log_every == 0 or step == a.steps - 1:
            print(json.dumps(dict(step=step, lr=lr_at(step), t=round(time.time() - t0, 1), seen=seen, gn=float(gn), loss=round(float(np.mean(run[-50:])), 5), pose=round(lg["pose"], 4), contact=round(lg["contact"], 4))), flush=True)
        last_step = step == a.steps - 1
        if (step % a.val_every == 0 and step > 0) or last_step:
            model.eval(); v = validate(model, D, vspec, dev); v.update(step=step, seen=seen, t=round(time.time() - t0, 1), lr=lr_at(step), train_loss=float(np.mean(run[-a.val_every:]))); log.append(v); print(json.dumps(dict(step=step, composite=round(v["composite"], 2), val_loss=round(v["val_loss"], 4), rot40=round(v["val"]["all"]["rot40"], 2), rot40_face=v["val"].get("face", {}).get("rot40"), regret=v["rank"].get("regret") if v["rank"] else None, rho=v["rank"].get("rho") if v["rank"] else None, spread_rho=v["spread_err_rho"])), flush=True)
            if v["composite"] < best[0]:
                best = (v["composite"], step); since_best = 0; E52.save(model, out, extra=dict(args=vars(a), step=step, composite=v["composite"], val=v, roots=a.roots), name="best.pt")
            else:
                since_best += 1
            if since_best >= a.patience and step >= a.min_steps:
                stopped = True
        if (step % a.ckpt_every == 0 and step > 0) or last_step or stopped:
            atomic_save(dict(net=model.state_dict(), opt=opt.state_dict(), step=step, rng=rng.bit_generator.state, log=log, args=vars(a), best=best, since_best=since_best, stopped=stopped or last_step), ck); E52.save(model, out, extra=dict(args=vars(a), step=step, log=log, roots=a.roots), name="last.pt")
            dump_json(dict(it=step, steps=a.steps, finished=last_step or stopped, wall_s=time.time() - t_start, seen=seen, best_composite=best[0], best_step=best[1]), out / "train_state.json"); dump_json(dict(log=log, args=vars(a)), out / "curves.json")
        if stopped:
            print(f"early stop at step {step}: no composite improvement for {a.patience} validations (best {best[0]:.2f} at step {best[1]})", flush=True); break
    diag = diagnose(log); dump_json(dict(log=log, best_composite=best[0], best_step=best[1], final_step=log[-1]["step"] if log else None, diagnosis=diag, stopped_early=stopped, wall_s=time.time() - t_start, seen=seen, n_params=model.n_params(), n_params_member=model.n_params() // a.members, args=vars(a), train_episodes=int(len(tr_pool))), out / "metrics.json"); print("final", diag, "best", best, flush=True)


if __name__ == "__main__":
    main()
