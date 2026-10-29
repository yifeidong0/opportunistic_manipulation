"""Held-out world-model test on a dataset that was NOT used for training (e.g. OOD effector play data): rollout errors at 1/5/10/15
steps vs persistence, by contact mode. Writes <out>.json.  python -m opportunistic_play.reporting.wm_test CKPT DATASET OUT.json"""
import json, sys
from pathlib import Path
import numpy as np
from opportunistic_play.common import dump_json
from opportunistic_play.models.dataset import TransitionSet, load_episodes
from opportunistic_play.models.ensemble_world_model import EnsembleWorldModel
from opportunistic_play.models.trainer import persistence_errors, rollout_errors

ckpt, ds, out = sys.argv[1], sys.argv[2], sys.argv[3]
wm = EnsembleWorldModel.load(ckpt); eps = load_episodes([ds])
eff = eps[0]["effector"]; ids = list(getattr(wm, "effector_ids", []))
if eff not in ids:                                     # zero-shot: the effector's descriptor is appended to the model's table (geometry conditioning only)
    from opportunistic_play.envs.effectors import EffectorGeometry
    import torch
    g = EffectorGeometry(eff); wm.desc = torch.cat([wm.desc, torch.as_tensor(g.descriptor())[None]]); wm.curv = torch.cat([wm.curv, torch.as_tensor(g.curvature())[None]])
    ids = ids + [eff]; wm.effector_ids = ids
ts = TransitionSet(eps, eff_map={e: i for i, e in enumerate(ids)})
res = dict(checkpoint=ckpt, dataset=ds, effector=eff, zero_shot=eff not in wm.cfg.get("effector_ids", []), n_transitions=int(len(ts.t_idx)),
           model=rollout_errors(wm, ts, horizons=(1, 5, 10, 15), n=512, rng=np.random.default_rng(3)), persistence=persistence_errors(ts, horizons=(1, 5, 10, 15), n=512, rng=np.random.default_rng(3)))
dump_json(res, out); print(json.dumps({k: round(v["mean"], 2) for k, v in res["model"]["overall"].items() if k.startswith("rot")}), "persistence", {k: round(v, 2) for k, v in res["persistence"].items() if k.startswith("rot")})
