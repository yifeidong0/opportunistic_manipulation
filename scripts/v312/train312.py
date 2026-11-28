"""Phase 3.12 DiT training (one guarded GPU unit; resumable from results/<out>/ckpt.pt with model, EMA, optimizer, step and RNG state).
Per step one mask kind is drawn (future / action / config with the given shares) for a balanced batch of chunks (chunks312.Data312.sample),
30 % of the chunks have their history dropped (so the model also works without history), loss = diffusion_loss (MSE on epsilon of the noised
tokens; the deterministic variant regresses the clean values). Validation every --val-every steps on held-out lineages (future mask, EMA
weights, DDIM 10 steps, 4 samples): last-anchor rotation / position error of the sample mean and of the closest sample vs the record, split
by support change, with the no-motion baseline. Coverage audit of the loaded data -> <out>/coverage.json (PLAN_312 §7.1).
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v312/train312.py --out results/phase_3_12/models/dit_s0 --steps 60000
  variants: --det (deterministic Transformer), --masks 1,0,0 (future-mask-only), --nohist, --frac 0.1 (data fraction), --no311"""
import argparse, copy, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src")
from opportunistic_play.phase312 import chunks312 as C, dit312 as M
from opportunistic_play.models import so3
from opportunistic_play.common import dump_json


def atomic_save(obj, f):
    f = Path(f); tmp = f.with_suffix(".tmp"); torch.save(obj, tmp); os.replace(tmp, f)


@torch.no_grad()
def validate(model, data, dev, n=512, seed=1, n_samp=4, steps=10):
    rng = np.random.default_rng(seed); spec = data.sample(n, rng, split=None, mid_frac=0.0, nat_frac=1.0); tok = data.build(spec, dev); B = len(spec["ep"])
    flags = M.make_flags(B, "future", tok["hist_ok"], dev); tp = M.prepare(tok, "future", rng, dev, goal_mode=None); gen = torch.Generator(device=dev); gen.manual_seed(seed)
    S = M.sample(model, tp, flags, "future", n=n_samp, steps=steps, gen=gen)["fut"]                                        # (n, B, 8, 81)
    meta = tok["meta"]; com_t, R_t = C.decode_future(tok["fut"], meta); out = {}
    comS = []; RS = []
    for k in range(n_samp):
        c_, R_ = C.decode_future(S[k], meta); comS.append(c_); RS.append(R_)
    comS = torch.stack(comS); RS = torch.stack(RS); Rm = so3.mean_rotation(RS[:, :, -1], 0); cm = comS[:, :, -1].mean(0)
    e_mean = torch.rad2deg(so3.geodesic(Rm, R_t[:, -1])); p_mean = 100 * (cm - com_t[:, -1]).norm(dim=-1)
    e_all = torch.rad2deg(so3.geodesic(RS[:, :, -1], R_t[None, :, -1])); e_best = e_all.min(0).values; spread = torch.rad2deg(so3.geodesic(RS[:, :, -1], Rm[None].expand_as(RS[:, :, -1]))).mean(0)
    e_nm = torch.rad2deg(so3.geodesic(meta["R_d"], R_t[:, -1])); p_nm = 100 * (meta["com_d"] - com_t[:, -1]).norm(dim=-1); face = torch.as_tensor(meta["face"], device=dev)
    for name, sel in (("all", torch.ones(B, dtype=torch.bool, device=dev)), ("face", face), ("noface", ~face)):
        if sel.any():
            out[name] = dict(n=int(sel.sum()), rot_mean=float(e_mean[sel].mean()), rot_median=float(e_mean[sel].median()), rot_best=float(e_best[sel].mean()), pos_cm=float(p_mean[sel].mean()), spread=float(spread[sel].mean()), nm_rot=float(e_nm[sel].mean()), nm_pos_cm=float(p_nm[sel].mean()))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--roots38", nargs="*", default=C.ROOTS38); ap.add_argument("--roots311", nargs="*", default=C.ROOTS311); ap.add_argument("--no311", action="store_true")
    ap.add_argument("--steps", type=int, default=60000); ap.add_argument("--batch", type=int, default=256); ap.add_argument("--lr", type=float, default=3e-4); ap.add_argument("--wd", type=float, default=0.01); ap.add_argument("--warmup", type=int, default=1000); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--masks", default="0.65,0.25,0.10"); ap.add_argument("--det", action="store_true"); ap.add_argument("--nohist", action="store_true"); ap.add_argument("--frac", type=float, default=1.0); ap.add_argument("--max-ctx", type=int, default=None)
    ap.add_argument("--h", type=int, default=256); ap.add_argument("--depth", type=int, default=8); ap.add_argument("--heads", type=int, default=4); ap.add_argument("--pw", type=int, default=64); ap.add_argument("--ema", type=float, default=0.999)
    ap.add_argument("--val-every", type=int, default=2000); ap.add_argument("--ckpt-every", type=int, default=1000); ap.add_argument("--log-every", type=int, default=100); ap.add_argument("--hist-drop", type=float, default=0.3); ap.add_argument("--h-inf-frac", type=float, default=0.2); ap.add_argument("--amp", type=int, default=1)
    a = ap.parse_args(); dev = os.environ.get("OPLAY_DEVICE", "cpu"); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); torch.manual_seed(a.seed); np.random.seed(a.seed)
    if dev.startswith("cuda") and torch.cuda.is_available():
        torch.cuda.set_per_process_memory_fraction(float(os.environ.get("OPLAY_GPU_FRACTION", "0.6")))
    masks = np.array([float(x) for x in a.masks.split(",")]); masks = masks / masks.sum(); roots = list(a.roots38) + ([] if a.no311 else list(a.roots311))
    t_start = time.time(); data = C.Data312(roots, frac=a.frac, max_ctx=a.max_ctx); data.feat.to(dev); cov = data.coverage(); dump_json(dict(coverage=cov, roots=roots, args=vars(a), n_ticks=data.n_ticks, n_episodes=data.n_ep, load_s=time.time() - t_start), out / "coverage.json")
    model = M.DiT312(a.h, a.depth, a.heads, a.pw, det=a.det).to(dev); ema = copy.deepcopy(model).eval()
    for p in ema.parameters():
        p.requires_grad_(False)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=a.wd, betas=(0.9, 0.95)); rng = np.random.default_rng(a.seed); gen = torch.Generator(device=dev); gen.manual_seed(a.seed); start = 0; log = []
    ck = out / "ckpt.pt"
    if ck.exists():
        d = torch.load(ck, map_location=dev, weights_only=False); model.load_state_dict(d["net"]); ema.load_state_dict(d["ema"]); opt.load_state_dict(d["opt"]); start = int(d["step"]) + 1; rng = np.random.default_rng(); rng.bit_generator.state = d["rng"]; gen.set_state(d["gen"].cpu()); log = d.get("log", []); print(f"resumed at step {start}", flush=True)
    lr_at = lambda s: a.lr * min(1.0, (s + 1) / a.warmup) * (0.5 * (1 + np.cos(np.pi * min(1.0, s / max(1, a.steps)))) * 0.95 + 0.05)
    print(f"model {model.n_params() / 1e6:.2f} M params, det={a.det}, masks={masks.round(3).tolist()}, data {data.n_ep} episodes / {data.n_ticks} ticks, device {dev}", flush=True)
    run = {m: [] for m in M.MASKS}; t0 = time.time(); B = a.batch
    for step in range(start, a.steps):
        mask = M.MASKS[int(rng.choice(3, p=masks))]
        for g in opt.param_groups:
            g["lr"] = lr_at(step)
        spec = data.sample(B, rng, h_inf_frac=a.h_inf_frac); tok = data.build(spec, dev)
        keep = torch.as_tensor((rng.random(B) >= a.hist_drop) & (not a.nohist), device=dev)[:, None].float(); hist_ok = tok["hist_ok"] * keep
        flags = M.make_flags(B, mask, hist_ok, dev); tp = M.prepare(tok, mask, rng, dev); tp["hist"] = tp["hist"] * hist_ok[..., None]
        model.train(); opt.zero_grad(set_to_none=True)
        with torch.autocast(device_type="cuda" if dev.startswith("cuda") else "cpu", dtype=torch.bfloat16, enabled=bool(a.amp) and dev.startswith("cuda")):
            L, lg = M.diffusion_loss(model, tp, flags, mask, gen=gen)
        L.backward(); gn = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step()
        with torch.no_grad():
            for pe, pm in zip(ema.parameters(), model.parameters()):
                pe.mul_(a.ema).add_(pm.detach(), alpha=1 - a.ema)
        run[mask].append(float(L))
        if step % a.log_every == 0 or step == a.steps - 1:
            rec = dict(step=step, lr=lr_at(step), t=round(time.time() - t0, 1), gn=float(gn), **{m: (round(float(np.mean(v[-50:])), 4) if v else None) for m, v in run.items()}, last=lg); print(json.dumps(rec), flush=True)
        if (step % a.val_every == 0 and step > 0) or step == a.steps - 1:
            v = validate(ema, data, dev); rec = dict(step=step, val=v); log.append(rec); print(json.dumps(rec), flush=True)
        if (step % a.ckpt_every == 0 and step > 0) or step == a.steps - 1:
            atomic_save(dict(net=model.state_dict(), ema=ema.state_dict(), opt=opt.state_dict(), step=step, rng=rng.bit_generator.state, gen=gen.get_state(), log=log, args=vars(a)), ck)
            M.save(model, ema, out, extra=dict(args=vars(a), step=step, log=log, coverage=cov, roots=roots)); dump_json(dict(it=step, steps=a.steps, finished=step == a.steps - 1, wall_s=time.time() - t_start), out / "train_state.json")
    v = validate(ema, data, dev, n=1024, seed=2); dump_json(dict(final_val=v, log=log, wall_s=time.time() - t_start, n_params=model.n_params(), args=vars(a)), out / "metrics.json"); print("final", json.dumps(v), flush=True)


if __name__ == "__main__":
    main()
