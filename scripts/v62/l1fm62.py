"""Phase 6.2 per-step flow-matching baseline (user 12-02 09:44: new Table I / II row "per-step flow-matching WM"): identical to the per-step
diffusion WM P62_l1dit (scripts/v62/l162.py --family dit: same L1DiT network, PointNet geometry, per-tick data of the matched subset K = 2500,
discrete heads, plan-start mix, 80k steps, best-validation checkpoint) except the continuous objective, as ours (fm62) differs from DDIM:
  training   rectified flow on the standardized 24-d delta: s ~ U(0, 1), e ~ N(0, I), y_s = (1 - s) e + s y; the network output (L1DiT.x0, time
             input s (T - 1)) regresses the velocity y - e (MSE); the mode / loss / end heads are unchanged;
  sampling   l158.L1DiT.sample with core.fm = True: Euler steps of the velocity field from noise, as many network calls as the DDIM sampler
             (planning uses 4); l161.load sets core.fm from the model's "l1fm62" marker, so every consumer (pred61, evalood61, rank62) samples right.
  OPLAY_DEVICE=cuda PYTHONPATH=src ... python scripts/v62/l1fm62.py train --step-subset 2500 --family dit --tag P62_l1fm_s0 --seed 0 --steps 80000"""
import inspect, os, runpy, sys
from pathlib import Path

import torch

sys.path.insert(0, "scripts/v62"); sys.path.insert(0, "scripts/v61"); sys.path.insert(0, "scripts/v58")
import l161 as L

OLD = """tdf = torch.randint(0, core.T, (len(e),), device=dev, generator=g); ab = core.abar[tdf][:, None]; ns = torch.randn(len(e), L1.DY, device=dev, generator=g)
            x0 = core.x0(s_in, m_in, act, c, ab.sqrt() * y_b + (1 - ab).sqrt() * ns, tdf); Lc = ((x0 - y_b) ** 2).mean()"""
NEW = """sf = torch.rand(len(e), device=dev, generator=g); ns = torch.randn(len(e), L1.DY, device=dev, generator=g)
            v = core.x0(s_in, m_in, act, c, (1 - sf)[:, None] * ns + sf[:, None] * y_b, sf * (core.T - 1)); Lc = ((v - (y_b - ns)) ** 2).mean()"""
src = inspect.getsource(L.train); assert src.count(OLD) == 1, "l161.train changed; update l1fm62"
src = src.replace(OLD, NEW)
if os.environ.get("L1FM_HOST") == "1":
    # 12-02 19:30 (user: per-step FM before per-step diffusion; GPU memory held by other projects): keep the training tables in HOST memory and
    # move only the indexed rows of each batch to the GPU. Same batches, same arithmetic, same recipe; only where the tables live (slower).
    H = [("tt = lambda x, dt=torch.float32: torch.as_tensor(x, dtype=dt, device=dev)", "tt = lambda x, dt=torch.float32: torch.as_tensor(x, dtype=dt, device='cpu')"),
         ("Y=(tt(Tk.Y) - core.nm.y_mu) / core.nm.y_sd", "Y=(tt(Tk.Y) - core.nm.y_mu.cpu()) / core.nm.y_sd.cpu()"),
         ("nom=torch.as_tensor(Tk.nom, device=dev),", "nom=torch.as_tensor(Tk.nom),"),
         ("eid=torch.as_tensor(Tk.eid, device=dev), tau=torch.as_tensor(Tk.tau, device=dev),", "eid=torch.as_tensor(Tk.eid), tau=torch.as_tensor(Tk.tau),"),
         ("A = table(T); B = table(V);", "A = _host(table(T), dev); B = _host(table(V), dev);"),
         ('PS = {k: (torch.as_tensor(v, device=dev) if k in ("e", "M0", "M1") else tt(v)) for k, v in L1.plan_start_table(D, T).items()}; PS["yn"] = (PS["Y"] - core.nm.y_mu) / core.nm.y_sd',
          'PS = {k: (torch.as_tensor(v) if k in ("e", "M0", "M1") else tt(v)) for k, v in L1.plan_start_table(D, T).items()}; PS["yn"] = (PS["Y"] - core.nm.y_mu.cpu()) / core.nm.y_sd.cpu(); PS = _host(PS, dev)')]
    for a_, b_ in H:
        assert src.count(a_) == 1, a_[:60]; src = src.replace(a_, b_)


class _HostT:
    """A host tensor whose indexing returns the selected rows on the training device."""
    def __init__(self, t, dev):
        self.t, self.dev = t, dev                                                         # 20:23: no pin_memory (it copies the whole table; host OOM-kill)

    def __getitem__(self, i):
        return self.t[i.cpu() if torch.is_tensor(i) else i].to(self.dev)

    def __len__(self):
        return len(self.t)


def _host(d, dev):
    return {k: _HostT(v, dev) for k, v in d.items()}


ns_ = vars(L); ns_["_host"] = _host; exec(src, ns_); L.train = ns_["train"]

if __name__ == "__main__":
    assert "--family" in sys.argv and sys.argv[sys.argv.index("--family") + 1] == "dit", "per-step flow matching uses the dit network"
    tag = sys.argv[sys.argv.index("--tag") + 1]; sys.argv[0] = "scripts/v62/l162.py"; runpy.run_path("scripts/v62/l162.py", run_name="__main__")
    f = Path("results/phase_6_2/models") / tag / "model.pt"
    if f.exists():
        B = torch.load(f, weights_only=False, map_location="cpu")
        if not B.get("l1fm62"):
            B["l1fm62"] = dict(objective="rectified_flow", sampler="euler"); t = f.with_suffix(".tmp"); torch.save(B, t); t.replace(f)
        print("L1FM62_DONE", tag, flush=True)
