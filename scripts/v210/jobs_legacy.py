"""Legacy Panel A (Phase 2.8/2.9 step benchmark, cells unchanged) for a Phase 2.10 controller, rebuilt from outputs on disk.
Refuses without docs/cross_effector_wm_2_10/FROZEN_210.json. Same cells, starts and seeds as scripts/v2/jobs29_eval.py panel_a; the controller's planner
config, world model and outcome model come from CONTROLLERS.json. Records: results/oplay210/legacyA/<ctrl>/<split>/<object>/<tool>/eval.json.
  python scripts/v210/jobs_legacy.py --ctrl ours --snap TAG"""
import argparse, json
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", required=True); ap.add_argument("--snap", required=True); ap.add_argument("--splits", nargs="+", default=["test", "train"]); a = ap.parse_args()
assert json.loads(Path("docs/cross_effector_wm_2_10/FROZEN_210.json").read_text()).get("frozen"), "freeze first"
SP = "docs/cross_object_2_8b/SPLIT_V3.json"; S = json.load(open(SP)); T = S["tools"]; C = json.loads(Path("docs/cross_effector_wm_2_10/CONTROLLERS.json").read_text())[a.ctrl]
pl = json.dumps(dict(C["planner"], mpc29=True, mpc210=True)); tail = f"--policy {C['policy']} --planner-json '{pl}' --video-every 0" + (f" --checkpoint {C['checkpoint']}" if C.get("checkpoint") else "") + (f" --pom {C['om']}" if C.get("om") else "")
L = []; n_done = 0
for split in a.splits:
    n = 0
    for i, t in enumerate(T):
        for o in S[split]:
            out = f"results/oplay210/legacyA/{a.ctrl}/{split}/{o}/{t.split(':')[1]}"
            if (Path(out) / "eval.json").exists():
                n_done += 1; n += 1; continue
            L.append(f"p210lg_{a.ctrl}_{split}_{n:03d} 3G -- env PYTHONPATH=results/oplay210/snap/{a.snap}/src OPLAY_SPLIT={SP} python -m opportunistic_play.planning.eval28 --asset {o} --tool {t} --starts {2 * i} {2 * i + 1} --out {out} {tail}"); n += 1
Path(f"jobs/p210_legacy_{a.ctrl}.txt").write_text("\n".join(L) + "\n"); Path(f"jobs/p210_legacy_{a.ctrl}.txt.done").unlink(missing_ok=True); print(len(L), "jobs to run,", n_done, "cells on disk")
