"""Slip-conditioned W31 metrics (post-hoc, no retraining): open-loop errors on validation windows where the TRUE tool-in-hand pose changes over the
horizon (> 2 mm or > 3 deg at h10), against the constant-relative baseline, plus the fraction of such windows. Same loader and split as the trainer.
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v31/wmslip31.py --wm results/phase_3_1/wm/w31"""
import argparse, json, sys
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v31")
import opportunistic_play.models.train28 as T28
from opportunistic_play.models.wm28 import load_any
from train31 import open_loop31


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--wm", required=True); ap.add_argument("--roots", nargs="+", default=["results/phase_3_1/wmdata"]); ap.add_argument("--H", type=int, default=10); ap.add_argument("--n", type=int, default=1024); a = ap.parse_args()
    import os; dev = os.environ.get("OPLAY_DEVICE", "cpu"); wm = load_any(a.wm); wm.to(dev); wm.net.eval(); dirs = sorted(p.parent for r in a.roots for p in Path(r).glob("*/*/ds/index.json")); D = T28.Data(wm, dirs, dev, seed=0); wm._stack()
    gt = D.s["gt"].cpu().numpy(); gR = D.s["gR"].cpu().numpy(); left = np.asarray(D.left_np); ok = D.val & (left >= a.H); idx = np.where(ok)[0]
    dmm = np.array([1000 * np.linalg.norm(gt[i + a.H] - gt[i]) for i in idx]); ddeg = np.array([np.degrees(np.linalg.norm(R.from_matrix(gR[i + a.H] @ gR[i].T).as_rotvec())) for i in idx])
    slip = (dmm > 2.0) | (ddeg > 3.0); out = dict(H=a.H, n_val_windows=int(len(idx)), n_slip_windows=int(slip.sum()), slip_fraction=float(slip.mean()), true_change_mm_median=float(np.median(dmm)), true_change_mm_p90=float(np.percentile(dmm, 90)), true_change_deg_p90=float(np.percentile(ddeg, 90)))
    # restrict the loader's validation mask to slip windows and reuse open_loop31
    val0 = D.val.copy(); mask = np.zeros_like(val0); mask[idx[slip]] = True; D.val = val0 & mask
    out["slip"] = open_loop31(wm, D, horizons=(1, 5, 10), n=a.n, regime="all"); out["slip_frozen_rel"] = open_loop31(wm, D, horizons=(1, 5, 10), n=a.n, regime="all", freeze_rel=True)
    mask2 = np.zeros_like(val0); mask2[idx[~slip]] = True; D.val = val0 & mask2; out["noslip"] = open_loop31(wm, D, horizons=(1, 5, 10), n=a.n, regime="all"); D.val = val0
    o = Path(a.wm) / "metrics_slip.json"; tmp = o.with_suffix(".tmp"); tmp.write_text(json.dumps(out, indent=1)); tmp.rename(o); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
