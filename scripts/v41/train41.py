"""Phase 4.1 training of one PLAN_41 §6 variant (one guarded GPU unit; resumable from <out>/ckpt.pt with model, EMA, optimizer, step and RNG).
Future-only training on the admitted development data (scripts/v41/data41.py roots; A10+ add the matched-sibling play). Every step draws one
batch of fixed-horizon chunks (chunks41.Data41.sample41: 20 % start mid-interaction; A0 uses the 3.12 natural / random horizons with 8 anchors),
drops the history of 30 % of the chunks, runs the mode pass (mode=first) and the denoising pass, and sums the losses (PLAN_41 §5). Validation
every --val-every steps on 256 fixed held-out chunks (EMA weights, 4 DDIM-10 samples, predicted-mode conditioning): rotation / position
Recipe v2 (00:35): token values clamped to +-8, lr 2e-4, warm-up 500, EMA warm-up; v1 (lr 3e-4) diverged on the 74-token layout (A1).
error at ticks 10 / 20 / 40, support-change split, mode F1. Coverage audit -> <out>/coverage.json.
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v41/train41.py --variant A7 --out results/phase_4_1/models/A7 --steps 3000
Variants: A0 3.12-style reference | A1 fixed 40-tick dense horizon | A2 +flat 9-label head | A3 +factorized heads | A4 mode-first, teacher-forced
| A5 predicted-mode conditioning | A6 scheduled mixing | A7 +local patch tokens | A8 A7 without pooled geometry | A9 +transition-cell sampler
| A10 +matched counterfactual data | A11 +physics auxiliaries."""
import argparse, copy, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src")
from opportunistic_play.phase41 import chunks41 as C, dit41 as M, metrics41 as X
from opportunistic_play.common import dump_json

ROOTS41 = ["results/phase_4_1/data/adm_phase_3_8", "results/phase_4_1/data/adm_phase_3_11"]; ROOT_M = "results/phase_4_1/play/M"; CLAMP = 8.0
BASE = dict(n_anch=20, pooled=True, local=False, mode="none", cond="none", aux=False, sampler="class", data="base", chunk="fixed")
VARIANTS = {
    "A0": dict(BASE, n_anch=8, chunk="nat"), "A1": dict(BASE), "A2": dict(BASE, mode="flat"), "A3": dict(BASE, mode="fact"), "A4": dict(BASE, mode="first", cond="gt"), "A5": dict(BASE, mode="first", cond="pred"),
    "A6": dict(BASE, mode="first", cond="sched"), "A7": dict(BASE, mode="first", cond="sched", local=True), "A8": dict(BASE, mode="first", cond="sched", local=True, pooled=False), "A9": dict(BASE, mode="first", cond="sched", local=True, sampler="cell"),
    "A10": dict(BASE, mode="first", cond="sched", local=True, sampler="cell", data="withM"), "A11": dict(BASE, mode="first", cond="sched", local=True, sampler="cell", data="withM", aux=True)}


def atomic_save(obj, f):
    f = Path(f); tmp = f.with_suffix(".tmp"); torch.save(obj, tmp); os.replace(tmp, f)


def batch(D, spec, model, v, dev, rng, hist_drop):
    tok = D.build41(spec, dev, n_anch=v["n_anch"], local=v["local"]); B = len(spec["ep"]); tok = M.prepare41(tok, model, dev)
    keep = torch.as_tensor((rng.random(B) >= hist_drop), device=dev)[:, None].float() if hist_drop > 0 else torch.ones(B, 1, device=dev); hist_ok = tok["hist_ok"] * keep; tok["hist"] = tok["hist"] * hist_ok[..., None]; tok["hist_ok"] = hist_ok
    tok["meta"]["oid_t"] = torch.as_tensor(tok["meta"]["oid"], device=dev)
    for k in ("ctx", "hist", "appr", "act", "fut", "grasp", "fix", "pscal"):                   # bounded token values (A1 diverged at 3e-4 / bf16 with unbounded far-away held states)
        if tok.get(k) is not None:
            tok[k] = tok[k].clamp(-CLAMP, CLAMP)
    if tok.get("lsets"):
        tok["lsets"] = {k: v.clamp(-CLAMP, CLAMP) for k, v in tok["lsets"].items()}
    return tok


@torch.no_grad()
def validate(model, D, spec, v, dev, n_samp=4, steps=10, seed=1):
    rng = np.random.default_rng(seed); tok = batch(D, spec, model, v, dev, rng, 0.0); B = len(spec["ep"]); flags = M.make_flags41(model, B, tok["hist_ok"], dev); fq = M.make_flags41(model, B, tok["hist_ok"], dev, query=True)
    gen = torch.Generator(device=dev); gen.manual_seed(seed); P = M.predict(model, tok, flags, fq, n=n_samp, steps=steps, gen=gen, cond="pred"); meta = tok["meta"]; st = dict(cR=meta["R_d"].cpu(), com=meta["com_d"].cpu())
    comS = []; RS = []
    for k in range(n_samp):
        c_, R_ = C.decode_future(P["fut"][k], meta); comS.append(c_.cpu()); RS.append(R_.cpu())
    rows = X.physical(torch.stack(comS), torch.stack(RS), D, spec, meta["tau"], st); summ = X.summarize(rows, meta["src"], rows["face_true"]); out = {k: {kk: summ[k][kk] for kk in ("n", "rot40", "rot40_med", "rot20", "rot10", "pos40", "nm_rot40", "best", "spread", "face_recall", "land1")} for k in summ if k in ("all", "face", "noface")}
    if P["logits"] is not None and tok.get("mode") is not None:
        mr = X.mode_rows(P["logits"], tok["mode"], tok["trans"], tok["ended_tok"]); ms = X.mode_summary({k: [v_] for k, v_ in mr.items()}); out["mode"] = dict(mode_f1=ms["mode_f1"], rel=ms["rel_macro_f1"], kin=ms["kin_f1"], evt=ms["evt_f1"], timing={k: (t["timing_mae_ticks"], t["recall"]) for k, t in ms["timing"].items()})
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--variant", required=True, choices=sorted(VARIANTS)); ap.add_argument("--out", required=True); ap.add_argument("--steps", type=int, default=3000); ap.add_argument("--batch", type=int, default=192); ap.add_argument("--lr", type=float, default=2e-4); ap.add_argument("--wd", type=float, default=0.01); ap.add_argument("--warmup", type=int, default=500); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--h", type=int, default=256); ap.add_argument("--depth", type=int, default=8); ap.add_argument("--heads", type=int, default=4); ap.add_argument("--pw", type=int, default=64); ap.add_argument("--ema", type=float, default=0.999); ap.add_argument("--val-every", type=int, default=1000); ap.add_argument("--ckpt-every", type=int, default=250); ap.add_argument("--log-every", type=int, default=50)
    ap.add_argument("--hist-drop", type=float, default=0.3); ap.add_argument("--amp", type=int, default=1); ap.add_argument("--n-val", type=int, default=256); ap.add_argument("--frac", type=float, default=1.0); ap.add_argument("--roots", nargs="*", default=None); ap.add_argument("--max-ctx", type=int, default=None); ap.add_argument("--w-mode", type=float, default=0.1)
    ap.add_argument("--subset", default=None, help="Phase 4.2 training subset json: {scene_frac: f} (nested scene-hash fraction of the training episodes) or {keys: ['ctx|scene|traj', ...]}"); ap.add_argument("--cfg-from", default=None, help="take the variant cfg from this model dir's dit.pt (Phase 4.2 frozen winner)")
    a = ap.parse_args(); v = VARIANTS[a.variant]; dev = os.environ.get("OPLAY_DEVICE", "cpu"); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); torch.manual_seed(a.seed); np.random.seed(a.seed)
    if a.cfg_from:
        v = dict(v, **torch.load(Path(a.cfg_from) / "dit.pt", map_location="cpu", weights_only=False)["extra"]["cfg"])
    if dev.startswith("cuda") and torch.cuda.is_available():
        torch.cuda.set_per_process_memory_fraction(float(os.environ.get("OPLAY_GPU_FRACTION", "0.6")))
    roots = a.roots if a.roots is not None else (ROOTS41 + ([ROOT_M] if v["data"] == "withM" else [])); t_start = time.time()
    D = C.Data41(roots, frac=a.frac, max_ctx=a.max_ctx, cell_balance=(v["sampler"] == "cell")); D.feat.to(dev); sub = None
    if a.subset:
        sub = json.loads(Path(a.subset).read_text()); keep = C.subset_mask(D, sub); D.weights = D.weights * keep; D.weights = D.weights / D.weights.sum(); sub["n_train_episodes"] = int(((D.e["split"] == 0) & (keep > 0)).sum()); print(f"[subset] {a.subset}: {sub['n_train_episodes']} training episodes", flush=True)
    cov = D.coverage(); dump_json(dict(coverage=cov, roots=roots, variant=a.variant, cfg=v, args=vars(a), subset=sub, n_ticks=D.n_ticks, n_episodes=D.n_ep, load_s=time.time() - t_start), out / "coverage.json")
    model = M.DiT41(h=a.h, depth=a.depth, heads=a.heads, pw=a.pw, n_anch=v["n_anch"], pooled=v["pooled"], local=v["local"], mode=v["mode"], cond=v["cond"], aux=v["aux"]).to(dev); ema = copy.deepcopy(model).eval()
    for p in ema.parameters():
        p.requires_grad_(False)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=a.wd, betas=(0.9, 0.95)); rng = np.random.default_rng(a.seed); gen = torch.Generator(device=dev); gen.manual_seed(a.seed); start = 0; log = []
    vrng = np.random.default_rng(1); vpool = np.where(D.e["split"] == 1)[0]; vep = vrng.choice(vpool, min(a.n_val, len(vpool)), replace=False); vspec = D.fixed41(vep) if v["chunk"] == "fixed" else D.fixed_nat(vep)
    ck = out / "ckpt.pt"
    if ck.exists():
        d = torch.load(ck, map_location=dev, weights_only=False); model.load_state_dict(d["net"]); ema.load_state_dict(d["ema"]); opt.load_state_dict(d["opt"]); start = int(d["step"]) + 1; rng = np.random.default_rng(); rng.bit_generator.state = d["rng"]; gen.set_state(d["gen"].cpu()); log = d.get("log", []); print(f"resumed at step {start}", flush=True)
    lr_at = lambda s: a.lr * min(1.0, (s + 1) / a.warmup) * (0.5 * (1 + np.cos(np.pi * min(1.0, s / max(1, a.steps)))) * 0.95 + 0.05)
    print(f"[{a.variant}] {model.n_params() / 1e6:.2f} M params, cfg {v}, tokens {model.N}, data {D.n_ep} episodes / {D.n_ticks} ticks, device {dev}", flush=True)
    run = dict(fut=[], mode=[], aux=[]); t0 = time.time(); B = a.batch
    pause = Path("results/phase_4_1/models/.pause"); paused_s = 0.0
    for step in range(start, a.steps):
        if pause.exists():                                                                    # thermal pause (scripts/v41/thermal41.sh): sleep with the data in RAM, GPU idle
            t_p = time.time()
            while pause.exists():
                time.sleep(5)
            paused_s += time.time() - t_p; t0 += time.time() - t_p; print(json.dumps(dict(step=step, paused_s=round(paused_s, 1))), flush=True)
        for g in opt.param_groups:
            g["lr"] = lr_at(step)
        spec = D.sample41(B, rng, mid_frac=0.2) if v["chunk"] == "fixed" else D.sample(B, rng, h_inf_frac=0.2); tok = batch(D, spec, model, v, dev, rng, a.hist_drop)
        flags = M.make_flags41(model, B, tok["hist_ok"], dev); model.train(); opt.zero_grad(set_to_none=True); L_mode = torch.zeros((), device=dev); lm = {}; mode_in = None
        with torch.autocast(device_type="cuda" if dev.startswith("cuda") else "cpu", dtype=torch.bfloat16, enabled=bool(a.amp) and dev.startswith("cuda")):
            if v["mode"] == "first":
                fq = M.make_flags41(model, B, tok["hist_ok"], dev, query=True); logits = M.mode_pass(model, tok, fq); L_mode, lm = M.mode_losses(logits, tok["mode"], tok["trans"])
                if v["cond"] == "gt":
                    mode_in = tok["mode"]
                elif v["cond"] == "pred":
                    mode_in = M.sample_modes(logits.detach(), gen=gen)
                else:
                    p_gt = 1.0 - 0.7 * step / max(1, a.steps); use = (torch.rand(B, 1, 1, device=dev, generator=gen) < p_gt).float(); mode_in = use * tok["mode"] + (1 - use) * M.sample_modes(logits.detach(), gen=gen)
            L_diff, ld, o = M.diffusion_loss41(model, tok, flags, gen=gen, mode_in=mode_in, aux=v["aux"], F=D.feat)
            if v["mode"] in ("flat", "fact"):
                L_mode, lm = M.mode_losses(o["mode"], tok["mode"], tok["trans"], flat=(v["mode"] == "flat"))
            L = L_diff + a.w_mode * L_mode
        L.backward(); gn = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step()
        with torch.no_grad():
            beta = min(a.ema, (1.0 + step) / (10.0 + step))                                  # EMA warm-up: short screening runs must not evaluate initial weights (3.12 lag: 52 deg at 2k steps)
            for pe, pm in zip(ema.parameters(), model.parameters()):
                pe.mul_(beta).add_(pm.detach(), alpha=1 - beta)
        run["fut"].append(ld["fut"]); run["mode"].append(float(L_mode)); run["aux"].append(sum(x for k, x in ld.items() if k != "fut"))
        if step % a.log_every == 0 or step == a.steps - 1:
            rec = dict(step=step, lr=lr_at(step), t=round(time.time() - t0, 1), gn=float(gn), **{k: round(float(np.mean(x[-50:])), 4) for k, x in run.items()}, last=dict(ld, **lm)); print(json.dumps(rec), flush=True)
        if (step % a.val_every == 0 and step > 0) or step == a.steps - 1:
            vl = validate(ema, D, vspec, v, dev); rec = dict(step=step, val=vl); log.append(rec); print(json.dumps(rec), flush=True)
        if (step % a.ckpt_every == 0 and step > 0) or step == a.steps - 1:
            atomic_save(dict(net=model.state_dict(), ema=ema.state_dict(), opt=opt.state_dict(), step=step, rng=rng.bit_generator.state, gen=gen.get_state(), log=log, args=vars(a)), ck)
            M.save(model, ema, out, extra=dict(args=vars(a), variant=a.variant, cfg=v, step=step, log=log, roots=roots)); dump_json(dict(it=step, steps=a.steps, finished=step == a.steps - 1, wall_s=time.time() - t_start), out / "train_state.json")
    vl = validate(ema, D, vspec, v, dev, n_samp=8, seed=2); dump_json(dict(final_val=vl, log=log, wall_s=time.time() - t_start, n_params=model.n_params(), variant=a.variant, cfg=v, args=vars(a), steps=a.steps), out / "metrics.json"); print("final", json.dumps(vl), flush=True)


if __name__ == "__main__":
    main()
