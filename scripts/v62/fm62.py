"""Phase 6.2 E2.2: GiC-style flow-matching skill-effect model -- OUR RE-IMPLEMENTATION, not the original code of "Grounded in Contact"
(paper Table II row; docs/cross_effector_wm_6_2/EXECUTION_62.md). Everything is identical to OMO-WM (DiT57 architecture, planning features +
PointNet geometry, 9-D standardized outcome, loss-probability head, train62 data filters and weights) except the generative objective:
  training   rectified flow: s ~ U(0, 1), e ~ N(0, I), y_s = (1 - s) e + s y, the network (DiT57.eps, time input s * (T - 1)) predicts the
             velocity y - e; MSE over non-lost samples + BCE of the loss head over all (as dit57.losses);
  sampling   fm_sample: 10 Euler steps of the velocity field from Gaussian noise (fixed CPU seed, deterministic), K samples per row.
Run exactly like train62 (all train62 / train61 flags pass through), e.g. the matched per-step subset of Table II:
  OPLAY_DEVICE=cuda PYTHONPATH=src ... python scripts/v62/fm62.py --tag F62m_s0 --seed 0 --steps 40000 --step-subset 2500 --plain --shards <dir>
The saved model.pt gets family "o_fm_geo61" (loaders must sample with fm_sample, never with the DDIM sampler)."""
import json, runpy, sys
from pathlib import Path

import torch
import torch.nn.functional as Fn

sys.path.insert(0, "scripts/v57"); sys.path.insert(0, "scripts/v62")
import dit57 as D7


def fm_losses(model, xn, y, lost, gen):
    B = xn.shape[0]; dev = xn.device
    s = torch.rand(B, device=dev, generator=gen); e = torch.randn(y.shape, device=dev, generator=gen); ys = (1 - s)[:, None] * e + s[:, None] * y
    le = ((model.eps(xn, ys, s * (model.T - 1)) - (y - e)) ** 2).mean(-1); m = 1.0 - lost; Ld = (le * m).sum() / m.sum().clamp_min(1.0)
    Lb = Fn.binary_cross_entropy_with_logits(model.lost_logit(xn), lost); return Ld + Lb, Ld, Lb


@torch.no_grad()
def fm_sample(model, xn, K=8, steps=10, seed=0, clamp=12.0, chunk=4096):
    """Euler integration of the learned velocity field from noise (s = 0) to data (s = 1); returns (K, N, D_Y) standardized outcomes."""
    N = xn.shape[0]; dev = xn.device; D = D7.D_Y; out = torch.empty(K, N, D, device=dev)
    noise = torch.randn(K, N, D, generator=torch.Generator().manual_seed(seed)).to(dev); ds = 1.0 / steps
    for a in range(0, N, chunk):
        xc = xn[a:a + chunk]; n = xc.shape[0]; xr = xc.repeat(K, 1); x = noise[:, a:a + n].reshape(K * n, D)
        for i in range(steps):
            s = torch.full((K * n,), i * ds * (model.T - 1), device=dev); x = (x + ds * model.eps(xr, x, s)).clamp(-clamp, clamp)
        out[:, a:a + n] = x.reshape(K, n, D)
    return out


if __name__ == "__main__":
    tag = sys.argv[sys.argv.index("--tag") + 1]
    D7.losses = fm_losses                                                                             # train61.main calls D7.losses for the o_dit family
    sys.argv[0] = "scripts/v62/train62.py"; runpy.run_path("scripts/v62/train62.py", run_name="__main__")
    f = Path("results/phase_6_2/models") / tag / "model.pt"
    if f.exists():
        B = torch.load(f, weights_only=False, map_location="cpu"); B["family"] = "o_fm_geo61"; B["fm62"] = dict(objective="rectified_flow", sampler="euler", steps=10)
        t = f.with_suffix(".tmp"); torch.save(B, t); t.replace(f); (f.parent / "fm62.json").write_text(json.dumps(B["fm62"]))
        print("FM62_DONE", tag, flush=True)
