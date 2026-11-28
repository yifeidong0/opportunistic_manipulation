"""Phase 5 trainer for one track and one model class on the scalar chunks (PLAN_5 §4.2, 5.18 / 5.19): --model ens (fresh ensemble MLP,
phase5/ens5) or dit (prediction-only DiT, phase5/dit5), identical data roots, split (chunks41 rules: val lineages 20 %, scene-level test),
token construction (chunks5), sampler and step / batch budgets. Resumable from <out>/ckpt.pt (model, EMA for the DiT, optimizer, step, RNG).
Validation every --val-every steps on --n-val fixed held-out chunks: rotation / position error at ticks 10 / 20 / 40, support-change split,
closest sample, spread (phase41/metrics41 on the member / sample predictions). --overfit N trains on N fixed chunks and validates on the same
chunks (the tiny-set fit test of 5.18 / 5.19). Examples processed and wall-clock are logged next to steps.
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v5/train5.py --model dit --roots results/phase_5/5.12/B/r0 ... --out results/phase_5/5.19/B/dit_s0 --steps 3000
  PYTHONPATH=src python scripts/v5/train5.py --model ens --roots ... --out results/phase_5/5.18/B/ens_s0 --steps 3000 --overfit 64"""
import argparse, copy, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src")
from opportunistic_play.phase5 import chunks5 as C5, dit5 as M5, ens5 as E5
from opportunistic_play.phase41 import metrics41 as X
from opportunistic_play.common import dump_json

CLAMP = 8.0


def atomic_save(obj, f):
    f = Path(f); tmp = f.with_suffix(".tmp"); torch.save(obj, tmp); os.replace(tmp, f)


def batch(D, spec, dev, rng, hist_drop):
    tok = D.build5(spec, dev); tok = M5.prepare5(tok, dev); B = len(spec["ep"]); keep = torch.as_tensor((rng.random(B) >= hist_drop), device=dev)[:, None].float() if hist_drop > 0 else torch.ones(B, 1, device=dev)
    hist_ok = tok["hist_ok"] * keep; tok["hist"] = tok["hist"] * hist_ok[..., None]; tok["hist_ok"] = hist_ok
    for k in ("ctx", "hist", "appr", "act", "fut"):
        if tok.get(k) is not None:
            tok[k] = tok[k].clamp(-CLAMP, CLAMP)
    return tok


@torch.no_grad()
def predict(model, kind, tok, n_samp, steps, gen):
    if kind == "dit":
        flags = M5.make_flags5(tok["ctx"].shape[0], tok["hist_ok"], tok["ctx"].device); return M5.sample5(model, tok, flags, n=n_samp, steps=steps, gen=gen)
    return model(tok)


@torch.no_grad()
def validate(model, kind, D, spec, dev, n_samp=8, steps=10, seed=1):
    rng = np.random.default_rng(seed); tok = batch(D, spec, dev, rng, 0.0); gen = torch.Generator(device=dev); gen.manual_seed(seed); S = predict(model, kind, tok, n_samp, steps, gen); meta = tok["meta"]
    comS = []; RS = []
    for k in range(S.shape[0]):
        c_, R_ = C5.decode_future(S[k], meta); comS.append(c_.cpu()); RS.append(R_.cpu())
    st = dict(cR=meta["R_d"].cpu(), com=meta["com_d"].cpu()); rows = X.physical(torch.stack(comS), torch.stack(RS), D, spec, meta["tau"], st); summ = X.summarize(rows, meta["src"], rows["face_true"])
    keep = ("n", "rot40", "rot40_med", "rot20", "rot10", "pos40", "nm_rot40", "nm_rot10", "best", "spread", "face_recall", "land1"); return {k: {kk: summ[k][kk] for kk in keep if kk in summ[k]} for k in summ if k in ("all", "face", "noface")}, X.ranking(rows, meta["grp"], meta["src"])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--model", required=True, choices=["dit", "ens"]); ap.add_argument("--roots", nargs="+", required=True); ap.add_argument("--out", required=True); ap.add_argument("--steps", type=int, default=3000); ap.add_argument("--batch", type=int, default=128); ap.add_argument("--lr", type=float, default=2e-4); ap.add_argument("--wd", type=float, default=0.01); ap.add_argument("--warmup", type=int, default=300); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--h", type=int, default=256); ap.add_argument("--depth", type=int, default=8); ap.add_argument("--heads", type=int, default=4); ap.add_argument("--members", type=int, default=5); ap.add_argument("--ens-h", type=int, default=512); ap.add_argument("--ens-depth", type=int, default=3); ap.add_argument("--ema", type=float, default=0.999)
    ap.add_argument("--val-every", type=int, default=500); ap.add_argument("--ckpt-every", type=int, default=250); ap.add_argument("--log-every", type=int, default=50); ap.add_argument("--hist-drop", type=float, default=0.3); ap.add_argument("--amp", type=int, default=1); ap.add_argument("--n-val", type=int, default=256); ap.add_argument("--overfit", type=int, default=0); ap.add_argument("--mid-frac", type=float, default=0.2); ap.add_argument("--samples", type=int, default=8); ap.add_argument("--pred", default="eps", choices=["eps", "x0"])
    a = ap.parse_args(); dev = os.environ.get("OPLAY_DEVICE", "cpu"); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); torch.manual_seed(a.seed); np.random.seed(a.seed)
    if dev.startswith("cuda") and torch.cuda.is_available():
        torch.cuda.set_per_process_memory_fraction(float(os.environ.get("OPLAY_GPU_FRACTION", "0.6")))
    t_start = time.time(); D = C5.Data5(a.roots); D.feat.to(dev); cov = D.coverage(); dump_json(dict(coverage=cov, roots=a.roots, model=a.model, args=vars(a), n_ticks=D.n_ticks, n_episodes=D.n_ep, load_s=time.time() - t_start), out / "coverage.json")
    if a.model == "dit":
        model = M5.DiT5(h=a.h, depth=a.depth, heads=a.heads, pred=a.pred).to(dev); ema = copy.deepcopy(model).eval()
        for p in ema.parameters():
            p.requires_grad_(False)
    else:
        model = E5.Ens5(a.members, a.ens_h, a.ens_depth).to(dev); ema = None
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=a.wd, betas=(0.9, 0.95)); rng = np.random.default_rng(a.seed); gen = torch.Generator(device=dev); gen.manual_seed(a.seed); start = 0; log = []
    vrng = np.random.default_rng(1)
    if a.overfit:
        tr = np.where(D.e["split"] == 0)[0]; fix_ep = vrng.choice(tr, min(a.overfit, len(tr)), replace=False); vspec = D.fixed41(fix_ep); train_pool = fix_ep
    else:
        vpool = np.where(D.e["split"] == 1)[0]; vep = vrng.choice(vpool, min(a.n_val, len(vpool)), replace=len(vpool) < min(a.n_val, len(vpool))); vspec = D.fixed41(vep); train_pool = None
    ck = out / "ckpt.pt"
    if ck.exists():
        d = torch.load(ck, map_location=dev, weights_only=False); model.load_state_dict(d["net"]); opt.load_state_dict(d["opt"]); start = int(d["step"]) + 1; rng = np.random.default_rng(); rng.bit_generator.state = d["rng"]; gen.set_state(d["gen"].cpu()); log = d.get("log", [])
        if ema is not None and d.get("ema") is not None:
            ema.load_state_dict(d["ema"])
        print(f"resumed at step {start}", flush=True)
    lr_at = lambda s: a.lr * min(1.0, (s + 1) / a.warmup) * (0.5 * (1 + np.cos(np.pi * min(1.0, s / max(1, a.steps)))) * 0.95 + 0.05)
    print(f"[{a.model}] {model.n_params() / 1e6:.2f} M params, data {D.n_ep} episodes / {D.n_ticks} ticks, splits {np.bincount(D.e['split'], minlength=4).tolist()}, device {dev}, overfit {a.overfit}", flush=True)
    bw = None
    if a.model == "ens":                                                                                   # bootstrap re-weighting per member: Poisson(1) counts over a fixed seeded hash of the episode index
        hs = np.random.default_rng(a.seed + 7).poisson(1.0, size=(a.members, D.n_ep)).astype(np.float32); bw = torch.as_tensor(hs, device=dev)
    run = []; t0 = time.time(); B = a.batch; pause = Path("results/phase_4_1/models/.pause"); seen = 0
    for step in range(start, a.steps):
        while pause.exists() and dev.startswith("cuda"):                                              # thermal pause applies to GPU trainers only
            time.sleep(5); t0 += 5
        for g in opt.param_groups:
            g["lr"] = lr_at(step)
        if train_pool is not None:
            ep = rng.choice(train_pool, B); spec = D.fixed41(ep)
        else:
            spec = D.sample41(B, rng, mid_frac=a.mid_frac)
        tok = batch(D, spec, dev, rng, a.hist_drop); model.train(); opt.zero_grad(set_to_none=True)
        with torch.autocast(device_type="cuda" if dev.startswith("cuda") else "cpu", dtype=torch.bfloat16, enabled=bool(a.amp) and dev.startswith("cuda")):
            if a.model == "dit":
                L, lg = M5.diffusion_loss5(model, tok, M5.make_flags5(B, tok["hist_ok"], dev), gen=gen)
            else:
                L, lg = model.loss(tok, member_weights=bw[:, torch.as_tensor(spec["ep"], device=dev)])
        L.backward(); gn = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step(); seen += B
        if ema is not None:
            with torch.no_grad():
                beta = min(a.ema, (1.0 + step) / (10.0 + step))
                for pe, pm in zip(ema.parameters(), model.parameters()):
                    pe.mul_(beta).add_(pm.detach(), alpha=1 - beta)
        run.append(float(L))
        if step % a.log_every == 0 or step == a.steps - 1:
            print(json.dumps(dict(step=step, lr=lr_at(step), t=round(time.time() - t0, 1), seen=seen, gn=float(gn), loss=round(float(np.mean(run[-50:])), 5))), flush=True)
        if (step % a.val_every == 0 and step > 0) or step == a.steps - 1:
            v, rk = validate(ema if ema is not None else model, a.model, D, vspec, dev, n_samp=a.samples); log.append(dict(step=step, seen=seen, t=round(time.time() - t0, 1), val=v, rank=rk.get("all"))); print(json.dumps(log[-1]), flush=True)
        if (step % a.ckpt_every == 0 and step > 0) or step == a.steps - 1:
            atomic_save(dict(net=model.state_dict(), ema=(ema.state_dict() if ema is not None else None), opt=opt.state_dict(), step=step, rng=rng.bit_generator.state, gen=gen.get_state(), log=log, args=vars(a)), ck)
            (M5.save(model, ema, out, extra=dict(args=vars(a), step=step, log=log, roots=a.roots)) if a.model == "dit" else E5.save(model, out, extra=dict(args=vars(a), step=step, log=log, roots=a.roots)))
            dump_json(dict(it=step, steps=a.steps, finished=step == a.steps - 1, wall_s=time.time() - t_start, seen=seen), out / "train_state.json")
    v, rk = validate(ema if ema is not None else model, a.model, D, vspec, dev, n_samp=a.samples, seed=2); dump_json(dict(final_val=v, final_rank=rk, log=log, wall_s=time.time() - t_start, seen=seen, n_params=model.n_params(), model=a.model, args=vars(a), steps=a.steps, overfit=a.overfit), out / "metrics.json"); print("final", json.dumps(v["all"]), json.dumps(rk.get("all")), flush=True)


if __name__ == "__main__":
    main()
