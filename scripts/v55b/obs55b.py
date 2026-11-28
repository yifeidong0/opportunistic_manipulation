"""Phase 5.5b H6 observability: in the planning-time input space (normalised flattened tokens, the model input), nearest-neighbour pairs among
training candidates and how often their simulated outcomes diverge (different settled support face; settled rotation difference > 30 deg),
binned by input distance. Also the nearest-training-neighbour distance of every held-out (Dev55) candidate, for the H7 shift analysis.
  PYTHONPATH=src python scripts/v55b/obs55b.py"""
import json, os
from pathlib import Path

import sys
sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55")
import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

C = torch.load("results/phase_5_5b/data/pc_cache.pt", weights_only=False); Xt, Yt, Xv, Yv = C["Xt"], C["Yt"], C["Xv"], C["Yv"]
mu = Xt.mean(0); sd = Xt.std(0).clip(1e-2); n = lambda X: torch.as_tensor(np.clip((X - mu) / sd, -8, 8), dtype=torch.float32)
At = n(Xt); Av = n(Xv); dim = At.shape[1]; print("train", At.shape, "val", Av.shape, flush=True)
rng = np.random.default_rng(0); qi = rng.choice(len(At), min(6000, len(At)), replace=False)
geod = lambda a, b: float(np.degrees((R.from_matrix(a) * R.from_matrix(b).inv()).magnitude()))
face = lambda Rm: (lambda v: f"{'+' if v[int(np.argmax(np.abs(v)))] >= 0 else '-'}c{int(np.argmax(np.abs(v)))}")(-np.asarray(Rm)[2, :])
pairs = []
for s in range(0, len(qi), 500):
    q = At[qi[s:s + 500]]; d = torch.cdist(q, At) / np.sqrt(dim); d[torch.arange(len(q)), torch.as_tensor(qi[s:s + 500])] = 1e9
    # exclude siblings from the same decision group (identical state, different candidate) to focus on different states / candidates
    gq = np.array([Yt[i]["g"] for i in qi[s:s + 500]]); ga = np.array([y["g"] for y in Yt]); same = torch.as_tensor(gq[:, None] == ga[None, :]); d[same] = 1e9
    v, j = d.min(1)
    for a_, b_, dd in zip(qi[s:s + 500], j.numpy(), v.numpy()):
        ya, yb = Yt[a_], Yt[b_]
        if ya["lost"] or yb["lost"]:
            continue
        pairs.append(dict(dist=float(dd), face_diff=face(ya["Re"]) != face(yb["Re"]), face_a=ya["mode"] == 3, dR=abs(geod(ya["Re"], ya["R0"]) - geod(yb["Re"], yb["R0"])), same_family=ya["family"] == yb["family"]))
dist = np.array([p["dist"] for p in pairs]); bins = np.percentile(dist, [0, 10, 25, 50, 75, 100]); out = dict(n_pairs=len(pairs), dist_quantiles=bins.tolist(), bins=[])
for lo, hi in zip(bins[:-1], bins[1:]):
    ps = [p for p in pairs if lo <= p["dist"] <= hi]; out["bins"].append(dict(lo=float(lo), hi=float(hi), n=len(ps), face_outcome_differs=float(np.mean([p["face_diff"] for p in ps])), motion_mag_diff_gt30=float(np.mean([p["dR"] > 30 for p in ps])), same_family=float(np.mean([p["same_family"] for p in ps]))))
fp = [p for p in pairs if p["face_a"]]; out["flip_queries"] = dict(n=len(fp), nn_face_differs=float(np.mean([p["face_diff"] for p in fp])) if fp else None, nn_dist_med=float(np.median([p["dist"] for p in fp])) if fp else None)
dv = []
for s in range(0, len(Av), 1000):
    dv.append((torch.cdist(Av[s:s + 1000], At) / np.sqrt(dim)).min(1).values.numpy())
dv = np.concatenate(dv); out["val_nn_dist_quantiles"] = np.percentile(dv, [10, 25, 50, 75, 90]).tolist()
np.save("results/phase_5_5b/analysis/val_nn_dist.npy", dv); Path("results/phase_5_5b/analysis/observability.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
