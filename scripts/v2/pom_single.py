"""Learnability test: fit the outcome model on one object's practice records, score on held-out states of the same object. If regret falls far below the cross-object model, the inputs are sufficient and cross-object generalisation is the limit; if not, the inputs or the model class are.  python scripts/v2/pom_single.py <object> --out x.json"""
import argparse, json, os
import numpy as np
from opportunistic_play.models.pom28 import load_records, train
ap = argparse.ArgumentParser(); ap.add_argument("object"); ap.add_argument("--out", required=True); ap.add_argument("--steps", type=int, default=5000); a = ap.parse_args()
R = [f"results/oplay28/practice/p{i}" for i in range(1, 6)]; data, meta = load_records(R, objects=[a.object], use_qs=False); print(len(meta), "records", flush=True); train(data, meta, a.out, (), a.steps, 3, 512, device=os.environ.get("OPLAY_DEVICE", "cpu"), n_prim=52, n_y=10)
