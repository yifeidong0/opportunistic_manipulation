"""Phase 5.7 (after the 12:47 reboot): offline held-out evaluation of a cross-category DiT outcome model (traindit57g.py) with exactly the
per-combination metrics that traingeo57.py computes for the MLP models (validation roots = root % 8 == 7 of every combination's pool;
pc55b.evaluate + grid55b.ev_extra on a pc55b face-head style prediction). The DiT prediction is dit57.pc_dict of K DDIM samples (10 steps,
fixed seed 0), the same predictor the closed loop uses (K = 8). The sample-fraction face score has ties; detect_tiefair (traindit57) is added.
Writes results/phase_5_7/models/geo/<tag>/metrics.json in the traingeo57 format (tag, combos, n, n_per_combo, val[combo]) so that
scripts/v57/res57.py lists it beside the MLP models; skips if it exists.
  bash scripts/guard/launch.sh p57_ditgeo_eval 6G --env opman_gpu --wait -- env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v57/evalditgeo57.py --tag DIT_J5 --n-per-combo 12994"""
import argparse, gc, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v57")
import dit57 as D
import grid55b as GR
import pc55b as PC
import traindit57 as TD
import traingeo57 as TG

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--combos", default=",".join(TG.COMBOS)); ap.add_argument("--n-per-combo", type=int, required=True)
    ap.add_argument("--K", type=int, default=8); ap.add_argument("--ddim-steps", type=int, default=10); ap.add_argument("--seed", type=int, default=0); a = ap.parse_args()
    out = TG.MD / a.tag
    if (out / "metrics.json").exists():
        print("exists", a.tag); sys.exit(0)
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); t0 = time.time(); model, M = D.load_model(out, dev); train_combos = a.combos.split(",")
    res = dict(tag=a.tag, model="dit57", combos=train_combos, n=int(M["info"]["n"]), n_per_combo=a.n_per_combo, geom=False, params=int(M["params"]), eval_args=vars(a), val={})
    for c in TG.COMBOS:
        Pl = torch.load(TG.D / f"pool_{c}.pt", weights_only=False); vi = [i for i, y in enumerate(Pl["Y"]) if TG.is_val(y["root"])]
        if not vi:
            del Pl; continue
        G = Pl["G"]; Ys = [Pl["Y"][i] for i in vi]; X = Pl["X"][vi]; del Pl; gc.collect(); t1 = time.time()
        with torch.no_grad():
            xn = torch.as_tensor(np.clip((X - M["mu"]) / M["sd"], -8, 8), dtype=torch.float32).to(dev); pl = D.p_lost(model, xn).cpu().numpy()
            ys = D.sample(model, xn, K=a.K, steps=a.ddim_steps, seed=a.seed)
        com, Rm = D.decode_samples(ys, Ys, M["y_mu"], M["y_sd"]); P = D.pc_dict(com, Rm, pl)
        res["val"][c] = dict(PC.evaluate(G, Ys, P, "face"), detect=GR.ev_extra(G, Ys, P), detect_tiefair=TD.detect_tiefair(Ys, P), n=len(vi), in_training=c in train_combos, sample_s=round(time.time() - t1, 1))
        v = res["val"][c]; print(a.tag, c, json.dumps(dict(ap=v["detect"]["ap"], tf=v["detect_tiefair"], refine=v["refine"]["rot_med"], other=v["other"]["rot_med"], top1=v["top1_recall"], regret=v["regret_mean"])), flush=True)
        del G, Ys, X, xn, ys; gc.collect()
    res["eval_wall_s"] = round(time.time() - t0, 1)
    TD.atomic_json(res, out / "metrics.json"); print("EVALDITGEO57_DONE", a.tag, res["eval_wall_s"], flush=True)
