"""Phase 5.6 on-policy held-out evaluation (PLAN_56 §15: did targeted data improve SELECTED-action prediction and ranking on the states the
controller visits?). On-policy collection roots are split by sha256("onpol56|task|root") % 4 == 0 (25 % held out, root-disjoint). Trains
D5_onpol_h = C_all recipe on base + the on-policy increment WITHOUT the held-out roots (scripts/v56/train56x.py internals), then evaluates
C_all, D5_teach (no on-policy data) and D5_onpol_h on the held-out on-policy decision groups: same-group ranking (top-1 recall, regret),
settled-pose error by outcome type, face-change and loss detection.
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v56/onpoleval56.py -> results/phase_5_6/analysis/onpol_heldout.{json,md}"""
import hashlib, json, os, sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v56")
import grid55b as GR
import pc55b as PC
import train56x as TX
from pcan55b import auroc, avg_prec

A = Path("results/phase_5_6/analysis"); C = torch.load("results/phase_5_6/data/cache_onpol.pt", weights_only=False); G, X, Y = C["G"], C["X"], C["Y"]
held = lambda gi: int(hashlib.sha256(f"onpol56|{G.groups[gi]['task']}|{G.groups[gi]['root']}".encode()).hexdigest(), 16) % 4 == 0
hrows = np.array([i for i, y in enumerate(Y) if held(y["g"])]); trows = np.array([i for i, y in enumerate(Y) if not held(y["g"])])
roots_h = sorted({(G.groups[y["g"]]["task"], G.groups[y["g"]]["root"]) for y in (Y[i] for i in hrows)})
print("held-out on-policy rows", len(hrows), "groups", len({Y[i]["g"] for i in hrows}), "roots", len(roots_h), "| training rows kept", len(trows), flush=True)

# --- train D5_onpol_h (C_all recipe, base + on-policy increment minus held-out roots) ---
tag = "D5_onpol_h"; out = Path("results/phase_5_6/models") / tag
if not (out / "model.pt").exists():
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); torch.manual_seed(0); np.random.seed(0)
    Pl = torch.load(GR.D / "grid_pool.pt", weights_only=False); Xb, Yb = Pl["X"], list(Pl["Y"]); Xa = np.concatenate([Xb, X[trows]], 0); Ya = Yb + [Y[i] for i in trows]
    mu = Xa.mean(0); sd = Xa.std(0).clip(1e-2); norm = lambda Z: torch.as_tensor(np.clip((Z - mu) / sd, -8, 8), dtype=torch.float32)
    T = lambda YY, k, dt: torch.as_tensor(np.stack([y[k] for y in YY]) if k in ("res6", "rel6", "dcom") else np.array([y[k] for y in YY]), dtype=dt)
    xt = norm(Xa).to(dev); yt = {k: T(Ya, k, torch.long if k in ("mode", "face") else torch.float32).to(dev) for k in ("mode", "face", "lost", "res6", "rel6", "dcom")}
    isf = np.array([y["mode"] == 3 for y in Ya]); w = np.where(isf, 0.25 / isf.sum(), 0.75 / (~isf).sum())
    nets = [PC.Net(xt.shape[1], "face").to(dev) for _ in range(3)]; opts = [torch.optim.AdamW(n.parameters(), lr=3e-4, weight_decay=1e-4) for n in nets]; brng = np.random.default_rng(0)
    for step in range(6000):
        for n, o in zip(nets, opts):
            b = torch.as_tensor(brng.choice(len(Ya), 256, p=w), device=dev); lr_ = 3e-4 * min(1.0, (step + 1) / 300) * (0.5 * (1 + np.cos(np.pi * step / 6000)) * 0.95 + 0.05)
            for gp in o.param_groups:
                gp["lr"] = lr_
            n.train(); L = PC.losses(n(xt[b]), {k: v[b] for k, v in yt.items()}, "face").mean(); o.zero_grad(); L.backward(); torch.nn.utils.clip_grad_norm_(n.parameters(), 1.0); o.step()
        if step % 2000 == 0:
            print(tag, step, float(L), flush=True)
    out.mkdir(parents=True, exist_ok=True)
    torch.save(dict(nets=[n.cpu().state_dict() for n in nets], mu=mu, sd=sd, head="face", d_in=int(xt.shape[1]), args=dict(tag=tag, heldout_roots=[list(r) for r in roots_h])), out / "model.pt.tmp"); os.replace(out / "model.pt.tmp", out / "model.pt")

# --- evaluate on held-out on-policy rows ---
Yh = [Y[i] for i in hrows]; Xh = X[hrows]; res = {}
for name, path in (("C_all", "results/phase_5_5b/models/ctl/C_all"), ("D5_teach", "results/phase_5_6/models/D5_teach"), ("D5_onpol_h", str(out))):
    M = torch.load(Path(path) / "model.pt", weights_only=False, map_location="cpu"); nets = []
    for sd_ in M["nets"]:
        n = PC.Net(M["d_in"], "face"); n.load_state_dict(sd_); n.eval(); nets.append(n)
    xn = torch.as_tensor(np.clip((Xh - M["mu"]) / M["sd"], -8, 8), dtype=torch.float32)
    with torch.no_grad():
        P = PC.decode(torch.stack([n(xn) for n in nets]), Yh, "face")
    ev = PC.evaluate(G, Yh, P, "face"); det = GR.ev_extra(G, Yh, P); lost = np.array([bool(y["lost"]) for y in Yh])
    res[name] = dict(top1_recall=ev["top1_recall"], regret_mean=ev["regret_mean"], regret_median=ev.get("regret_median"), refine=ev["refine"], other=ev["other"], face=ev["face"], face_ap=det["ap"], face_auroc=det["auroc"],
                     loss_ap=avg_prec(P["p_lost"], lost) if lost.any() else None, loss_auroc=auroc(P["p_lost"], lost) if lost.any() else None, loss_prevalence=float(lost.mean()))
    print(name, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in res[name].items() if not isinstance(v, dict)}), flush=True)
o = dict(heldout_rows=int(len(hrows)), heldout_groups=len({y["g"] for y in Yh}), heldout_roots=len(roots_h), models=res)
t = A / "onpol_heldout.json.tmp"; t.write_text(json.dumps(o, indent=1)); os.replace(t, A / "onpol_heldout.json")
f = lambda v, d=2: "–" if v is None else f"{v:.{d}f}"
L = [f"Held-out on-policy states (L_all controller on training roots, 25 % of collection roots held out by hash): {len(hrows)} labelled candidates in {o['heldout_groups']} decision groups from {len(roots_h)} roots; loss prevalence {f(100 * res['C_all']['loss_prevalence'], 1)} %.", "",
     "| Model | Top-1 recall | Mean regret | Refinement err (med) | Other err (med) | Face-change AP | Loss AP | Loss AUROC |", "|---|---|---|---|---|---|---|---|"]
for k, r in res.items():
    L.append(f"| {k} | {f(r['top1_recall'])} | {f(r['regret_mean'], 1)} | {f(r['refine']['rot_med'], 1)}° | {f(r['other']['rot_med'], 1)}° | {f(r['face_ap'])} | {f(r['loss_ap'])} | {f(r['loss_auroc'])} |")
t = A / "onpol_heldout.md.tmp"; t.write_text("\n".join(L) + "\n"); os.replace(t, A / "onpol_heldout.md"); print("\n".join(L))
