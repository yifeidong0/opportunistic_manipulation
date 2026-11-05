"""Phase 2.13 job lists, rebuilt from files on disk (queue .done files are never trusted): one guarded unit per (arm, seed) running the curriculum
(scripts/v213/run_arm.sh), skipped when every context of that arm/seed is COMPLETE or the unit is active.
  python scripts/v213/jobs213.py play --seeds 1 2 [--arms U S G0 G1 G1s]   -> jobs/p213_play.txt"""
import argparse, json, subprocess
from pathlib import Path

D = json.load(open("results/phase_2_13/DESIGN_213.json")); ap = argparse.ArgumentParser(); ap.add_argument("what", choices=["play"]); ap.add_argument("--seeds", nargs="+", type=int, default=[1, 2]); ap.add_argument("--arms", nargs="+", default=["U", "S", "G0", "G1", "G1s"]); ap.add_argument("--snap", default="s1"); a = ap.parse_args()
run = subprocess.run(["systemctl", "--user", "list-units", "bdex-p213_*", "--no-legend", "--plain"], capture_output=True, text=True).stdout; L = []
for s in a.seeds:
    for arm in a.arms:
        out = Path(f"results/phase_2_13/play/{arm}/s{s}"); done = all((lambda f: f.exists() and json.loads(f.read_text()).get("status") == "COMPLETE")(out / c / "index.json") for c in D["curriculum"]); name = f"p213_{arm}_s{s}"
        if done or name in run:
            continue
        L.append(f"{name} {'4G' if arm == 'S' else '3G'} -- env SNAP=results/phase_2_13/snap/{a.snap} results/phase_2_13/snap/{a.snap}/scripts/v213/run_arm.sh {arm} {s}")
f = Path("jobs/p213_play.txt"); f.write_text("".join(x + "\n" for x in L)); Path(str(f) + ".done").unlink(missing_ok=True); print(f, len(L), "jobs")
