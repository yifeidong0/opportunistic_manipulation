"""Phase 6.2 planner entry for GiC-style flow-matching outcome models (scripts/v62/fm62.py, model.pt family "o_fm_geo61"): runs
scripts/v61/mpc61.py unchanged, with two run-time patches in this process only:
  * train61.load: records whether the loaded model is a flow-matching model (family starts with "o_fm");
  * dit57.sample: for such a model the K outcome samples come from fm62.fm_sample (10 Euler steps of the learned velocity field, same fixed
    CPU noise seed as DDIM); any other model keeps the DDIM sampler.
Everything else (features, geometry, p_lost head, decoding, plan_dict, controller, scoring) is the OMO-WM path of pred61.G61Pred.
  python scripts/v62/fmrun62.py <mpc61 args>     (one trial job; used by scripts/v62/q62fm.sh / wscheck_fm62.py)"""
import os, runpy, sys
from pathlib import Path

import torch

sys.path.insert(0, "scripts/v57"); sys.path.insert(0, "scripts/v61"); sys.path.insert(0, "scripts/v62")
import dit57 as D7
import fm62
import train61 as T61

FM = dict(on=False); _load = T61.load; _sample = D7.sample


def load(path, dev="cpu"):
    fam = str(torch.load(Path(path) / "model.pt", weights_only=False, map_location="cpu").get("family", ""))
    FM["on"] = fam.startswith("o_fm"); print("[fmrun62] model", path, "family", fam, "flow-matching sampler" if FM["on"] else "DDIM sampler", flush=True)
    return _load(path, dev)


def sample(model, xn, K=8, steps=10, seed=0, clamp=12.0, rows=4096):
    if FM["on"]:                                                                                   # FM_K / FM_STEPS: E65 cheaper sel64 selection runs only (set by sel64.run)
        return fm62.fm_sample(model, xn, K=int(os.environ.get("FM_K", K)), steps=int(os.environ.get("FM_STEPS", 10)), seed=seed, clamp=clamp, chunk=rows)
    return _sample(model, xn, K=K, steps=steps, seed=seed, clamp=clamp, rows=rows)


T61.load = load; D7.sample = sample

if __name__ == "__main__":
    sys.argv = ["scripts/v61/mpc61.py"] + sys.argv[1:]
    runpy.run_path("scripts/v61/mpc61.py", run_name="__main__")
