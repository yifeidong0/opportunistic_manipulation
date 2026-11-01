"""Diagnostic only, never a deployable model: the outcome model with an object identity input. If regret on seen objects falls to the single-object level, the shape encoder is what limits the cross-object model.  python scripts/v2/pom_id.py --out x.json [--no-id]"""
import argparse, os
import numpy as np
from opportunistic_play.models.pom28 import load_records, train
ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--steps", type=int, default=7000); a = ap.parse_args()
R = [f"results/oplay28/practice/p{i}" for i in range(1, 6)]; data, meta = load_records(R, use_qs=False); O = sorted({m[0] for m in meta}); ix = np.array([O.index(m[0]) for m in meta]); data["P"] = np.concatenate([data["P"], np.eye(len(O), dtype=np.float32)[ix]], 1); print(len(meta), "records", len(O), "objects", flush=True)
train(data, meta, a.out, (), a.steps, 3, 512, device=os.environ.get("OPLAY_DEVICE", "cpu"), n_prim=62 + len(O), n_y=10)
