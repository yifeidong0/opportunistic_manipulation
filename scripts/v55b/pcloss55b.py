"""Phase 5.5b held-out physical-loss prediction of the planning-consistent models (same held-out set as pc55b / wmoff_pcval): Brier score,
AUROC, mean predicted vs observed loss rate, and the predicted probability on candidates that were in fact lost (median).
  PYTHONPATH=src python scripts/v55b/pcloss55b.py --models pc_face pc_term"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")
import pc55b as PC
from pcan55b import auroc


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--models", nargs="+", default=["pc_face", "pc_term"]); ap.add_argument("--cache", default="results/phase_5_5b/data/pc_cache.pt"); ap.add_argument("--out", default="results/phase_5_5b/analysis/pcloss"); a = ap.parse_args()
    C = torch.load(a.cache, weights_only=False); Xv, Yv = C["Xv"], C["Yv"]; y = np.array([bool(t["lost"]) for t in Yv]); out = dict(n=int(len(y)), n_lost=int(y.sum()), observed_rate=float(y.mean()), models={})
    for m in a.models:
        M = torch.load(Path("results/phase_5_5b/models") / m / "model.pt", weights_only=False, map_location="cpu"); nets = [PC.Net(M["d_in"], M["head"]) for _ in M["nets"]]
        for n, sd in zip(nets, M["nets"]):
            n.load_state_dict(sd); n.eval()
        with torch.no_grad():
            P = PC.decode(torch.stack([n(torch.as_tensor(np.clip((Xv - M["mu"]) / M["sd"], -8, 8), dtype=torch.float32)) for n in nets]), Yv, M["head"])
        p = np.asarray(P["p_lost"], float); out["models"][m] = dict(brier=float(np.mean((p - y) ** 2)), auroc=auroc(p, y), mean_pred=float(p.mean()), p_on_lost_med=float(np.median(p[y])) if y.any() else None, p_on_kept_med=float(np.median(p[~y])))
        print(m, out["models"][m], flush=True)
    Path(a.out + ".json.tmp").write_text(json.dumps(out, indent=1)); os.replace(a.out + ".json.tmp", a.out + ".json"); print("PCLOSS_DONE", flush=True)


if __name__ == "__main__":
    main()
