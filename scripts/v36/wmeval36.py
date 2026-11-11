"""Phase 3.6 matched world-model evaluation: every model (W32 legacy, W35u / W35g / W35gb / W35 pooled) on the SAME held-out set = the
hash-defined 20 % validation episodes of the union of the low-fixture U and G play (never in any W36 training set; W32 / W35 never saw low fixtures).
Free-running open-loop errors at horizons 1 / 5 / 10 ticks (all windows, contact windows), no-motion baseline, plus a ranking-regret proxy:
within held-out decision groups, does the model's predicted rotation progress rank the executed branches like the measured one.
  OPLAY_SPLIT=... PYTHONPATH=src OPLAY_DEVICE=cuda python scripts/v35/wmeval36.py -> results/phase_3_6/analysis/wmeval36.json"""
import json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v31")
from train31 import open_loop31
import opportunistic_play.models.train28 as T28
from opportunistic_play.models.wm28 import load_any
from opportunistic_play.models import so3

OUT = Path("results/phase_3_6/analysis"); OUT.mkdir(parents=True, exist_ok=True)


def no_motion(D, horizons=(1, 5, 10, 20), n=1024, seed=1, regime="all"):
    H = max(horizons); rng = np.random.default_rng(seed); ok = D.val & (D.left_np >= H)
    if regime == "contact":
        ok = ok & D.contact
    idx = rng.choice(np.where(ok)[0], min(n, int(ok.sum())), replace=False); i0 = torch.as_tensor(idx, device=D.dev); s0 = D.state(i0); out = {}
    for h in horizons:
        t = D.state(i0 + h); e = torch.rad2deg(so3.geodesic(s0["cR"], t["cR"])); p = 100 * (s0["com"] - t["com"]).norm(dim=-1); out[f"h{h}"] = dict(rot_deg=float(e.mean()), pos_cm=float(p.mean()), n=int(len(idx)))
    return out


def main():
    dev = os.environ.get("OPLAY_DEVICE", "cpu"); roots = [f"results/phase_3_6/wmdata/{a}" for a in ("U", "G")]; dirs = sorted(p.parent for r in roots for p in Path(r).glob("*/*/ds/index.json"))
    models = {k: p for k, p in dict(W32="results/phase_3_2/wm/w32", W35="results/phase_3_5/models/w35", W36u="results/phase_3_6/models/w36_U", W36g="results/phase_3_6/models/w36_G", W36="results/phase_3_6/models/w36", W36gr="results/phase_3_6/models/w36_GR").items() if Path(p, "ensemble.pt").exists() and (not os.environ.get("WMEVAL_ONLY") or k in os.environ["WMEVAL_ONLY"].split(","))}
    res = dict(generated=time.strftime("%Y-%m-%d %H:%M CET"), datasets=len(dirs), models={})
    for name, p in models.items():
        wm = load_any(p); wm.to(dev); wm.freeze_rel = True; D = T28.Data(wm, dirs, dev, seed=0)                     # the object / tool index tables are per model: one Data per model, identical hash-defined held-out episodes
        if "held_out_ticks" not in res:
            res["held_out_ticks"] = int(D.val.sum()); res["held_out_contact_ticks"] = int((D.val & D.contact).sum()); res["no_motion"] = dict(all=no_motion(D), contact=no_motion(D, regime="contact"))
        try:
            r = dict(all=open_loop31(wm, D, horizons=(1, 5, 10, 20), n=1024, regime="all", freeze_rel=True), contact=open_loop31(wm, D, horizons=(1, 5, 10, 20), n=1024, regime="contact", freeze_rel=True))
        except Exception as e:
            r = dict(error=repr(e)[:300])
        res["models"][name] = r; print(name, json.dumps({k: {kk: round(vv["rot_deg"], 2) for kk, vv in v.items()} for k, v in r.items() if isinstance(v, dict)}), flush=True)
    fn = OUT / (os.environ.get("WMEVAL_OUT") or "wmeval36.json"); json.dump(res, open(str(fn) + ".tmp", "w"), indent=1); os.replace(str(fn) + ".tmp", fn); print("saved", fn)


if __name__ == "__main__":
    main()
