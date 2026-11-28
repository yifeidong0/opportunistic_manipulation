"""Phase 5.5 world-model trainer (PLAN_55 §8): scripts/v54/train54.py (identical data loading, split, sampler, schedule, validation, checkpoints)
plus two optional Route B terms, both OFF by default (so the defaults reproduce the Full54 recipe on any data):
  --prec-w l_p    small-motion precision: the terminal pose loss of episodes whose physical mode is no-motion / small planar / yaw (modes 0-2) is
                  multiplied by (1 + l_p) (scale-aware emphasis on refinement outcomes);
  --rank-w l_r    same-root goal-cost ranking on recorded candidate groups (mpc55 --record decision files under --rank-src): for every decision the
                  simulator settled-end goal cost J_i of each candidate (Phase 5.4 cost54: rotation error + position terms + 180 x physical loss)
                  under the trial's true goal and --relabel extra random goals (yaw / planar / tilt) is compared with the model's expected cost
                  (members x mixture modes); loss = mean over pairs J_i + delta < J_j of log(1 + exp((Jhat_i - Jhat_j) / T_r)) (delta 5, T_r 10).
Ranking groups come only from TRAIN-panel roots (1000-1999); the ranking diagnostic is reported on held-out groups (--rank-val).
Phase 5.4 trainer description follows.
Phase 5.4 world-model trainer (PLAN_54 §5): Ens54 (phase54/model54) on Data54 tokens. Same lineage / sibling-group split, fixed validation
set, sampler, optimiser, learning-rate schedule, bootstrap member weights, step budget, resumable ckpt.pt / best.pt / last.pt and convergence
diagnosis as the Phase 5.2 trainer (scripts/v52/train52.py). Variants: --head tick | term | mix | shared; --prim (A3 primitive tokens);
--geom (A4 local geometry); --no-nominal (A3-primitive: nominal commands dropped); --score window | term; --w-term terminal-loss weight.
Validation adds terminal metrics on the fixed val chunks: settled-end rotation / position error (all, face-change, no-face), support-face
accuracy, loss Brier, and same-start ranking by the predicted settled-end rotation magnitude. Registered composite (lower is better):
  head tick: Phase 5.2 composite (rot40 on face-change chunks + same-start regret at 40 ticks)
  other heads: terminal rotation error on face-change chunks + same-start terminal regret (deg).
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v54/train54.py --roots results/phase_5_4/wm/data/Balanced54 --out results/phase_5_4/wm/models/A2_term --head term --prim"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v55")
import train52 as T52
from opportunistic_play.phase54 import model54 as W
from opportunistic_play.models import so3
from opportunistic_play.common import dump_json

CLAMP = 8.0; PAUSE = Path("results/phase_5_5/.pause")
import rank55 as RK


def batch(D, spec, dev, rng, hist_drop):
    tok = D.build54(spec, dev); B = len(spec["ep"]); keep = torch.as_tensor((rng.random(B) >= hist_drop), device=dev)[:, None].float() if hist_drop > 0 else torch.ones(B, 1, device=dev)
    hist_ok = tok["hist_ok"] * keep; tok["hist"] = tok["hist"] * hist_ok[..., None]; tok["hist_ok"] = hist_ok
    for k in ("ctx", "hist", "appr", "act", "fut", "prim", "geom"):
        if tok.get(k) is not None:
            tok[k] = tok[k].clamp(-CLAMP, CLAMP)
    return tok


T52_batch_orig = T52.batch


def term_predict(model, tok):
    """Ensemble terminal prediction (mean over members; mixture: probability-weighted over modes) -> dict of world COM / rotation / p_lost / face probs, and the
    per-member rotations for the spread."""
    P = model(tok); meta = tok["meta"]; head = model.cfg["head"]
    if head == "mix":
        pm = P["mode"].float().softmax(-1); dt = W.decode_term(P["term_m"].float(), dict(RF=meta["RF"][:, None], com_d=meta["com_d"][:, None], R_d=meta["R_d"][:, None]))   # (M, B, K, ...)
        com = (pm[..., None] * dt["com"]).sum(2)
        k_star = pm.mean(0).argmax(-1); Rsel = dt["R"][:, torch.arange(len(k_star)), k_star]; Rm_all = Rsel; p_lost = (pm * dt["p_lost"]).sum(-1); face = (pm[..., None] * dt["face"]).sum(2)
        return dict(com=com.mean(0), R=so3.mean_rotation(Rm_all, 0), R_members=Rm_all, p_lost=p_lost.mean(0), face=face.mean(0), mode=pm.mean(0))
    dt = W.decode_term(P["term"].float(), meta); out = dict(com=dt["com"].mean(0), R=so3.mean_rotation(dt["R"], 0), R_members=dt["R"], p_lost=dt["p_lost"].mean(0), face=dt["face"].mean(0))
    if "mode" in P:
        out["mode"] = P["mode"].float().softmax(-1).mean(0)
    return out


@torch.no_grad()
def validate54(model, D, vspec, dev, seed=1):
    out = T52.validate(model_fut(model), D, vspec, dev, seed) if True else {}
    if model.cfg["head"] == "tick":
        return out
    rng = np.random.default_rng(seed); B = len(vspec["ep"]); rot = []; pos = []; fa = []; lb = []; mag_p = []; mag_t = []
    for i in range(0, B, 256):
        sp = {k: np.asarray(v)[i:i + 256] for k, v in vspec.items()}; tok = batch(D, sp, dev, rng, 0.0); pr = term_predict(model, tok); meta = tok["meta"]
        t = tok["term"].float(); tr = W.decode_term(torch.cat([t[:, :12], torch.zeros_like(t[:, 12:13]), t[:, 13:16] * 0, torch.zeros(t.shape[0], 6, device=t.device)], -1), meta)
        rot.append(torch.rad2deg(so3.geodesic(pr["R"], tr["R"])).cpu()); pos.append((100 * (pr["com"][:, :2] - tr["com"][:, :2]).norm(dim=-1)).cpu())
        fa.append((pr["face"].argmax(-1) == tok["face_end"]).float().cpu()); lb.append(((pr["p_lost"] - t[:, 12]) ** 2).cpu())
        mag_p.append(torch.rad2deg(so3.geodesic(pr["R"], meta["R_d"])).cpu()); mag_t.append(torch.rad2deg(so3.geodesic(tr["R"], meta["R_d"])).cpu())
    rot = torch.cat(rot).numpy(); pos = torch.cat(pos).numpy(); fa = torch.cat(fa).numpy(); lb = torch.cat(lb).numpy(); mp = torch.cat(mag_p).numpy(); mt = torch.cat(mag_t).numpy(); ep = np.asarray(vspec["ep"]); face = D.mode[ep] == 3
    grp = D.e["grp"][ep]; regs = []
    for g in np.unique(grp):
        idx = np.where(grp == g)[0]
        if len(idx) >= 3 and np.ptp(mt[idx]) > 1.0:
            regs.append(float(mt[idx].max() - mt[idx][int(np.argmax(mp[idx]))]))
    term = dict(rot_all=float(rot.mean()), rot_face=float(rot[face].mean()) if face.sum() else None, rot_noface=float(rot[~face].mean()) if (~face).sum() else None, pos_all=float(pos.mean()), face_acc=float(fa.mean()), lost_brier=float(lb.mean()), regret=float(np.mean(regs)) if regs else None, n=int(B), n_face=int(face.sum()), n_groups=len(regs))
    out["term"] = term; fr = term["rot_face"] if (term["n_face"] >= 20) else term["rot_all"]; out["composite_tick"] = out["composite"]; out["composite"] = float(fr + (term["regret"] or 0.0)); out["composite_parts"] = dict(term_rot_face=fr, term_regret=term["regret"], n_face=term["n_face"]); return out


class model_fut(torch.nn.Module):
    """Adapter: Ens54 -> the Ens52 interface (forward returns the stacked fut predictions; loss as Ens54) for the Phase 5.2 validation code."""

    def __init__(self, m):
        super().__init__(); self.m = m

    def forward(self, tok):
        return self.m(tok)["fut"].float()

    def loss(self, tok, w_fut_pose=2.0):
        return self.m.loss(tok, w_fut_pose=w_fut_pose)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--roots", nargs="+", required=True); ap.add_argument("--out", required=True); ap.add_argument("--h", type=int, default=512); ap.add_argument("--depth", type=int, default=3); ap.add_argument("--members", type=int, default=5)
    ap.add_argument("--head", default="term", choices=["tick", "term", "mix", "shared"]); ap.add_argument("--prim", action="store_true"); ap.add_argument("--geom", action="store_true"); ap.add_argument("--no-nominal", action="store_true"); ap.add_argument("--no-desc", action="store_true"); ap.add_argument("--score", default="term", choices=["term", "window"]); ap.add_argument("--w-term", type=float, default=1.0)
    ap.add_argument("--steps", type=int, default=6000); ap.add_argument("--min-steps", type=int, default=1500); ap.add_argument("--patience", type=int, default=6); ap.add_argument("--batch", type=int, default=128); ap.add_argument("--lr", type=float, default=2e-4); ap.add_argument("--wd", type=float, default=0.01); ap.add_argument("--warmup", type=int, default=300); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--val-every", type=int, default=250); ap.add_argument("--ckpt-every", type=int, default=250); ap.add_argument("--log-every", type=int, default=100); ap.add_argument("--hist-drop", type=float, default=0.3); ap.add_argument("--amp", type=int, default=1); ap.add_argument("--n-val", type=int, default=384); ap.add_argument("--n-groups", type=int, default=64); ap.add_argument("--mid-frac", type=float, default=0.2)
    ap.add_argument("--max-episodes", type=int, default=0); ap.add_argument("--pose-weight", type=float, default=2.0)
    ap.add_argument("--onpol-filter", default="all", choices=["all", "selected", "random", "none"], help="A1 variants: which on-policy branch episodes enter the TRAIN pool (play episodes always do)"); ap.add_argument("--cap-total", type=int, default=0, help="A1 matched-count: deterministic subsample of the whole TRAIN pool to this many episodes"); ap.add_argument("--cap-like", default=None, help="model dir whose coverage.json train_episodes gives --cap-total")
    ap.add_argument("--prec-w", type=float, default=0.0); ap.add_argument("--rank-w", type=float, default=0.0); ap.add_argument("--rank-src", nargs="*", default=[]); ap.add_argument("--rank-val", nargs="*", default=[]); ap.add_argument("--rank-groups", type=int, default=8); ap.add_argument("--relabel", type=int, default=2)
    ap.add_argument("--frac", type=float, default=0.0, help="data-size study: keep this fraction of the TRAIN sibling groups, stratified flip / planar, nested (fixed hash order)")
    a = ap.parse_args()
    T52.POSE_W = a.pose_weight; dev = os.environ.get("OPLAY_DEVICE", "cpu"); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); torch.manual_seed(a.seed); np.random.seed(a.seed)
    if dev.startswith("cuda") and torch.cuda.is_available():
        torch.cuda.set_per_process_memory_fraction(float(os.environ.get("OPLAY_GPU_FRACTION", "0.6")))
    t_start = time.time(); D = W.Data54(a.roots, need_geom=True); D.feat.to(dev); tr_pool = np.where(D.e["split"] == 0)[0]; va_pool = np.where(D.e["split"] == 1)[0]
    keep = ~D.onpol | {"all": D.onpol, "selected": D.b_sel, "random": D.b_sel | D.b_rand, "none": np.zeros(D.n_ep, bool)}[a.onpol_filter]; tr_pool = tr_pool[keep[tr_pool]]
    if a.cap_like:
        a.cap_total = int(json.loads((Path(a.cap_like) / "coverage.json").read_text())["train_episodes"])
    if a.cap_total and len(tr_pool) > a.cap_total:
        keyf = lambda i: hashlib.sha256(f"cap54|{D.e['ctx'][i]}|{D.e['scene'][i]}|{D.e['traj'][i]}".encode()).hexdigest(); tr_pool = np.array(sorted(tr_pool, key=keyf)[:a.cap_total])
    if a.frac and a.frac < 1.0:
        flip = np.isin(D.prim[tr_pool][:, :10].argmax(1), [3, 4, 5, 8, 9]); grp = D.e["grp"][tr_pool]; keep_g = set()
        for stratum in (True, False):
            gs = sorted({int(g) for g in grp[flip == stratum]}, key=lambda g: hashlib.sha256(f"frac54|{g}|{D.e['ctx'][tr_pool][grp == g][0]}".encode()).hexdigest()); keep_g |= set(gs[:int(np.ceil(a.frac * len(gs)))])
        tr_pool = tr_pool[np.isin(grp, list(keep_g))]
    if a.max_episodes and len(tr_pool) > a.max_episodes:
        keyf = lambda i: hashlib.sha256(f"sub52|{D.e['ctx'][i]}|{D.e['scene'][i]}|{D.e['traj'][i]}".encode()).hexdigest(); tr_pool = np.array(sorted(tr_pool, key=keyf)[:a.max_episodes])
    vrng = np.random.default_rng(1); vep = T52.val_groups(D, vrng, a.n_val, a.n_groups, va_pool); vspec = D.fixed41(vep)
    restricted = bool(len(tr_pool) < int((D.e["split"] == 0).sum())); w_pool = D.weights[tr_pool].astype(float); w_pool = (w_pool / w_pool.sum()) if w_pool.sum() > 0 else None
    print(f"[train55] training pool {len(tr_pool)} of {int((D.e['split'] == 0).sum())} train episodes; restricted sampler {restricted}", flush=True)
    dump_json(dict(roots=a.roots, args=vars(a), n_ticks=D.n_ticks, n_episodes=D.n_ep, train_episodes=int(len(tr_pool)), train_ticks=int(D.e["T"][tr_pool].sum()), train_onpol=int(D.onpol[tr_pool].sum()), train_play=int((~D.onpol[tr_pool]).sum()), onpol_filter=a.onpol_filter, cap_total=a.cap_total, restricted_sampler=bool(len(tr_pool) < int((D.e['split'] == 0).sum())), frac=a.frac, train_groups=int(len(set(D.e['grp'][tr_pool].tolist()))), val_chunks=int(len(vep)), modes=np.bincount(D.mode[tr_pool], minlength=W.N_MODES).tolist(), data_sha=hashlib.sha256(json.dumps(sorted(map(str, zip(D.e["ctx"][tr_pool], D.e["scene"][tr_pool], D.e["traj"][tr_pool])))).encode()).hexdigest()[:16]), out / "coverage.json")
    RG = RK.Groups(a.rank_src, a.relabel, seed=a.seed, split="train") if (a.rank_w > 0 and a.rank_src) else None; RV = RK.Groups(a.rank_val, 0, seed=1, split="any") if a.rank_val else None
    model = W.Ens54(a.members, a.h, a.depth, head=a.head, use_prim=a.prim, use_geom=a.geom, use_nominal=not a.no_nominal, use_desc=not a.no_desc, score=a.score).to(dev); opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=a.wd, betas=(0.9, 0.95)); rng = np.random.default_rng(a.seed); start = 0; log = []; best = (np.inf, -1); since_best = 0
    ck = out / "ckpt.pt"
    if ck.exists():
        d = torch.load(ck, map_location=dev, weights_only=False); model.load_state_dict(d["net"]); opt.load_state_dict(d["opt"]); start = int(d["step"]) + 1; rng = np.random.default_rng(); rng.bit_generator.state = d["rng"]; log = d.get("log", []); best = tuple(d.get("best", best)); since_best = d.get("since_best", 0)
        if d.get("stopped"):
            print("already stopped", flush=True); return
    lr_at = lambda s: a.lr * min(1.0, (s + 1) / a.warmup) * (0.5 * (1 + np.cos(np.pi * min(1.0, s / max(1, a.steps)))) * 0.95 + 0.05)
    print(f"[ens55 {a.head} prec={a.prec_w} rank={a.rank_w} prim={a.prim} geom={a.geom} nominal={not a.no_nominal} w{a.h}] {model.n_params() / 1e6:.2f} M params, train {len(tr_pool)} episodes, val {len(vep)} chunks, device {dev}", flush=True)
    hs = np.random.default_rng(a.seed + 7).poisson(1.0, size=(a.members, D.n_ep)).astype(np.float32); bw = torch.as_tensor(hs, device=dev); run = []; t0 = time.time(); B = a.batch; seen = 0; stopped = False
    for step in range(start, a.steps):
        while (PAUSE.exists() or Path("results/phase_5_5/.pause_gpu").exists()) and dev.startswith("cuda"):
            time.sleep(5); t0 += 5
        for g in opt.param_groups:
            g["lr"] = lr_at(step)
        if restricted:                                                                                   # subset runs (frac / cap / on-policy filter): sample ONLY the restricted pool, with the loader's class-floor weights renormalised over it (fix 16:40)
            ep = rng.choice(tr_pool, B, p=w_pool); T_ = D.e["T"][ep]; ta_ = D.e["t_acq"][ep]; mid = rng.random(B) < a.mid_frac; t0_ = np.where(mid, ta_ + (rng.random(B) * np.clip(T_ - 5 - ta_, 0, None)).astype(int), ta_)
            spec = dict(ep=ep, td=np.where(mid, t0_, 0), t0=t0_, Hc=np.full(B, T52.C52.C5.H41 if hasattr(T52.C52.C5, "H41") else 40, dtype=int))
        else:
            ep = rng.choice(tr_pool, B); spec = D.fixed41(ep) if (a.mid_frac <= 0 or a.max_episodes) else D.sample41(B, rng, mid_frac=a.mid_frac)
        if a.max_episodes or a.mid_frac <= 0:
            spec = D.fixed41(ep)
        if restricted:
            assert np.isin(spec["ep"], tr_pool).all(), "training batch drawn outside the restricted pool"          # regression guard for the 16:40 sampler bug
        tok = batch(D, spec, dev, rng, a.hist_drop); model.train(); opt.zero_grad(set_to_none=True)
        with torch.autocast(device_type="cuda" if dev.startswith("cuda") else "cpu", dtype=torch.bfloat16, enabled=bool(a.amp) and dev.startswith("cuda")):
            mw = bw[:, torch.as_tensor(spec["ep"], device=dev)]
            if a.prec_w > 0:
                L, lg = RK.loss_prec(model, tok, a.pose_weight, a.w_term, mw, a.prec_w)
            else:
                L, lg = model.loss(tok, w_fut_pose=a.pose_weight, w_term=a.w_term, member_weights=mw)
            if a.rank_w > 0 and RG is not None:
                Lr, rk = RG.loss(model, rng, a.rank_groups, dev); L = L + a.rank_w * Lr; lg.update(rank=float(Lr), rank_pairs=rk)
        L.backward(); gn = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step(); seen += B; run.append(float(L))
        if step % a.log_every == 0 or step == a.steps - 1:
            print(json.dumps(dict(step=step, lr=round(lr_at(step), 6), t=round(time.time() - t0, 1), loss=round(float(np.mean(run[-50:])), 5), **{k: round(v, 4) for k, v in lg.items()})), flush=True)
        last_step = step == a.steps - 1
        if (step % a.val_every == 0 and step > 0) or last_step:
            model.eval(); v = validate54(model, D, vspec, dev)
            if RV is not None:
                v["rank_val"] = RV.evaluate(model, dev)
            v.update(step=step, seen=seen, t=round(time.time() - t0, 1), train_loss=float(np.mean(run[-a.val_every:]))); log.append(v); print(json.dumps(dict(step=step, composite=round(v["composite"], 3), parts=v["composite_parts"], term=v.get("term"), rank_val=v.get("rank_val"))), flush=True)
            if v["composite"] < best[0]:
                best = (v["composite"], step); since_best = 0; W.save(model, out, extra=dict(args=vars(a), step=step, composite=v["composite"], val=v, roots=a.roots), name="best.pt")
            else:
                since_best += 1
            if since_best >= a.patience and step >= a.min_steps:
                stopped = True
        if (step % a.ckpt_every == 0 and step > 0) or last_step or stopped:
            T52.atomic_save(dict(net=model.state_dict(), opt=opt.state_dict(), step=step, rng=rng.bit_generator.state, log=log, args=vars(a), best=best, since_best=since_best, stopped=stopped or last_step), ck)
            if dev.startswith("cuda"):
                torch.cuda.empty_cache(); W.save(model, out, extra=dict(args=vars(a), step=step), name="last.pt")
            dump_json(dict(it=step, steps=a.steps, finished=last_step or stopped, wall_s=time.time() - t_start, seen=seen, best_composite=best[0], best_step=best[1]), out / "train_state.json")
        if stopped:
            print(f"early stop at step {step} (best {best[0]:.2f} at {best[1]})", flush=True); break
    dump_json(dict(log=log, best_composite=best[0], best_step=best[1], final_step=log[-1]["step"] if log else None, diagnosis=T52.diagnose(log), stopped_early=stopped, wall_s=time.time() - t_start, seen=seen, n_params=model.n_params(), cfg=model.cfg), out / "metrics.json")


T52.batch = batch                                                                                 # the Phase 5.2 validation code builds Data54 tokens (prim / geom / nominal)

if __name__ == "__main__":
    main()
