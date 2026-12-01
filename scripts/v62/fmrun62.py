"""Phase 6.2 planner adapter for GiC-style flow-matching outcome models (scripts/v62/fm62.py, family "o_fm_geo61"): runs scripts/v61/mpc61.py
unchanged, except that a model of family o_fm* is sampled with fm62.fm_sample (10 Euler steps of the learned velocity field, fixed seed) instead
of the DDIM sampler dit57.sample that pred61.G61Pred would otherwise use. Everything else (features, geometry, plan_dict decoding, hinge cost,
controller) is identical to the OMO-WM runs. Entry for scripts/v62/q62fm.sh; controller scripts/v62/wscheck_fm62.py."""
import runpy, sys
from pathlib import Path

import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v57"); sys.path.insert(0, "scripts/v61"); sys.path.insert(0, "scripts/v62")
import dit57 as D7
import fm62 as FM
import pred61 as PR

_ddim = D7.sample; FLAG = dict(fm=False)


def sample(model, xn, K=8, steps=10, seed=0, *a, **k):
    return FM.fm_sample(model, xn, K, steps, seed) if FLAG["fm"] else _ddim(model, xn, K, steps, seed, *a, **k)


_init = PR.G61Pred.__init__


def init(self, path, *a, **k):
    _init(self, path, *a, **k); FLAG["fm"] = str(self.B.get("family", "")).startswith("o_fm")
    print("FMRUN62 family", self.B.get("family"), "-> sampler", "fm_sample (Euler)" if FLAG["fm"] else "DDIM", flush=True)


D7.sample = sample; PR.G61Pred.__init__ = init

if __name__ == "__main__":
    sys.argv = ["scripts/v61/mpc61.py"] + sys.argv[1:]; runpy.run_path("scripts/v61/mpc61.py", run_name="__main__")
