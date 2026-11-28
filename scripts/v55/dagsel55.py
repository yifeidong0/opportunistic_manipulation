"""Phase 5.5 policy-DAgger query selection (PLAN_55 §7.3): from learner-visited states saved by dprun55 --dagger-out, choose the states the
teacher will label. Priority: every final state of a failed, non-lost learner trial (recoverable drift / stalls), then a uniform random sample of
the periodic states (so uncertainty cannot hide systematic errors), up to --budget. Selected files are copied (not moved) to --out.
  python scripts/v55/dagsel55.py --src results/phase_5_5/data/dagger1/starts --out results/phase_5_5/data/dagger1/query --budget 300"""
import argparse, glob, json, os
from pathlib import Path

import numpy as np
import torch


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--src", required=True); ap.add_argument("--out", required=True); ap.add_argument("--budget", type=int, default=300); ap.add_argument("--seed", type=int, default=55); ap.add_argument("--task", default=None); a = ap.parse_args()
    files = sorted(glob.glob(f"{a.src}/start_{a.task}_*.pt" if a.task else f"{a.src}/start_*.pt")); fin, per = [], []
    for f in files:
        st = torch.load(f, weights_only=False); (fin if st.get("final") else per).append((f, st.get("task"), float(st.get("J", 0.0))))
    rng = np.random.default_rng(a.seed); sel = list(fin[:a.budget]); rest = a.budget - len(sel)
    if rest > 0 and per:
        idx = rng.choice(len(per), min(rest, len(per)), replace=False); sel += [per[i] for i in sorted(idx)]
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    for f, _, _ in sel:                                                                                   # label budget: the teacher gets >= 400 ticks (learner tick kept as ticks_learner)
        st = torch.load(f, weights_only=False); g = st["goal"]; cap = dict(yaw=900, tilt=1200, pos=900).get(g["kind"]) or (1500 if g.get("needs_face") else 1200)
        st["ticks_learner"] = int(st["ticks"]); st["ticks"] = int(min(st["ticks"], cap - 400)); torch.save(st, str(out / Path(f).name) + ".tmp"); os.replace(str(out / Path(f).name) + ".tmp", out / Path(f).name)
    rec = dict(n_available=len(files), n_final_fail=len(fin), n_periodic=len(per), n_selected=len(sel), by_task={t: sum(1 for x in sel if x[1] == t) for t in ("reorient", "reposition", "repose")}, budget=a.budget, rule="all failed-trial end states first, then a uniform sample of periodic states; label budget: start tick capped at cap - 400")
    nm = f"selection_{a.task}.json" if a.task else "selection.json"; (out / (nm + ".tmp")).write_text(json.dumps(rec, indent=1)); os.replace(out / (nm + ".tmp"), out / nm); print(json.dumps(rec))


if __name__ == "__main__":
    main()
