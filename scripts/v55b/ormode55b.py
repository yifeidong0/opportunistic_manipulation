"""Phase 5.5b offline oracle-mode ranking (PLAN_55b step 3, offline counterpart of the closed-loop OM_face arm): on the held-out groups, the
planning-consistent face head's per-face poses are scored with a ONE-HOT true landing face, (a) with the true loss flag (oracle mode) and
(b) with the learned p(loss) (oracle face), against the model's own probabilities. Same-root ranking under the true goal (pc55b.evaluate).
  PYTHONPATH=src python scripts/v55b/ormode55b.py"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")
import pc55b as PC


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--model", default="results/phase_5_5b/models/pc_face"); ap.add_argument("--out", default="results/phase_5_5b/analysis/ormode"); a = ap.parse_args()
    C = torch.load("results/phase_5_5b/data/pc_cache.pt", weights_only=False); Xv, Yv, Gv = C["Xv"], C["Yv"], C["Gv"]; M = torch.load(Path(a.model) / "model.pt", weights_only=False, map_location="cpu")
    nets = [PC.Net(M["d_in"], M["head"]) for _ in M["nets"]]
    for n, sd in zip(nets, M["nets"]):
        n.load_state_dict(sd); n.eval()
    with torch.no_grad():
        P = PC.decode(torch.stack([n(torch.as_tensor(np.clip((Xv - M["mu"]) / M["sd"], -8, 8), dtype=torch.float32)) for n in nets]), Yv, M["head"])
    oh = np.zeros_like(P["face_prob"]); ti = np.array([PC.FACES.index(PC.face_of(y["Re"])) for y in Yv]); oh[np.arange(len(Yv)), ti] = 1.0; lost = np.array([float(y["lost"]) for y in Yv])
    base = dict(P); om = dict(P, face_prob=oh, p_lost=lost, R=P["Rf"][np.arange(len(Yv)), ti], com=P["cf"][np.arange(len(Yv)), ti]); of = dict(om, p_lost=P["p_lost"])
    out = dict(model=a.model, n=len(Yv), results={})
    for name, PP in (("learned (own face probabilities, learned p(loss))", base), ("oracle face (true landing face, learned p(loss))", of), ("oracle mode (true landing face and loss flag)", om)):
        out["results"][name] = PC.evaluate(Gv, Yv, PP, "face"); r = out["results"][name]; print(name, {k: (round(r[k], 3) if isinstance(r[k], float) else r[k]) for k in ("top1_recall", "regret_mean", "regret_median", "n_groups")}, "face rot med", round(r["face"]["rot_med"], 1), flush=True)
    Path(a.out + ".json.tmp").write_text(json.dumps(out, indent=1)); os.replace(a.out + ".json.tmp", a.out + ".json"); print("ORMODE_DONE", flush=True)


if __name__ == "__main__":
    main()
