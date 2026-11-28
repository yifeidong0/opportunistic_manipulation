"""Phase 5.7 item 6 (optional): DiT outcome model on the cross-category data, unchanged DiT recipe of scripts/v57/traindit57.py (train mode only).
The training pool is the same equal-per-combination prefix as scripts/v57/traingeo57.py (validation roots ≡ 7 mod 8 excluded); traindit57.train
is called with its pool loader redirected to that pool (no other change). No geometry vector (the DiT input dimension is fixed).
  bash scripts/guard/launch.sh p57_ditg 8G --env opman_gpu --wait -- env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v57/traindit57g.py \
      --tag DIT_J5 --combos a_B2_flat,b_B2_knife,c_FB_phillips,d_OD_marker,e_CP_wrench --n-per-combo 15000
-> results/phase_5_7/models/geo/<tag>/model.pt (closed loop: scripts/v57/q57sd.sh with --model dit57:<dir>)"""
import argparse, sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v57")
import traindit57 as TD
import traingeo57 as TG

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--combos", required=True); ap.add_argument("--n-per-combo", type=int, default=15000)
    ap.add_argument("--h", type=int, default=192); ap.add_argument("--depth", type=int, default=4); ap.add_argument("--heads", type=int, default=6); ap.add_argument("--T", type=int, default=100)
    ap.add_argument("--ema", type=float, default=0.999); ap.add_argument("--steps", type=int, default=6000); ap.add_argument("--bs", type=int, default=256); ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--seed", type=int, default=0); ap.add_argument("--face-frac", type=float, default=0.25); a = ap.parse_args()
    X, Y = [], []
    for c in a.combos.split(","):
        Pl = torch.load(TG.D / f"pool_{c}.pt", weights_only=False); idx = [i for i, y in enumerate(Pl["Y"]) if not TG.is_val(y["root"])]; tr = TG.take_prefix(Pl["Y"], idx, a.n_per_combo)[:a.n_per_combo]
        X.append(Pl["X"][tr]); Y += [Pl["Y"][i] for i in tr]; print(c, len(tr), flush=True); del Pl
    X = np.concatenate(X); pool = dict(G=None, X=X, Y=Y); orig = torch.load
    TD.torch.load = lambda p, *ar, **kw: pool if str(p).endswith("grid_pool.pt") else orig(p, *ar, **kw)
    TD.GR.source_of = lambda G, y: "geo"; TD.MD = TG.MD; a.sources = "geo"; a.mode = "train"
    TD.train(a)
