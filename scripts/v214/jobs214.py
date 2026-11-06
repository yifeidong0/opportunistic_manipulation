"""Phase 2.14 job lists, rebuilt from files on disk (queue .done files are never trusted): one guarded unit per (arm, seed) running a context list
(scripts/v214/run_arm214.sh), skipped when every context of that arm/seed is COMPLETE or the unit is active.
  python scripts/v214/jobs214.py play --arms U G0c Ua Gg --seeds 1 2 3 [--ctxs primary|ood|T0-O0-i,...] [--root R] [--tag t] [--extra "--window 600 --rank predictor"] [--lib results/phase_2_14/play/G0c] -> jobs/p214_play.txt"""
import argparse, json, subprocess
from pathlib import Path

D = json.load(open("results/phase_2_14/DESIGN_214.json")); ap = argparse.ArgumentParser(); ap.add_argument("what", choices=["play"]); ap.add_argument("--arms", nargs="+", default=["U", "G0c", "Ua", "Gg"]); ap.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3])
ap.add_argument("--ctxs", default="primary"); ap.add_argument("--root", default="results/phase_2_14/play"); ap.add_argument("--tag", default=""); ap.add_argument("--extra", default=""); ap.add_argument("--lib", default=None, help="Gt/Gts: root of the G0c source graphs (per seed: <lib>/s<seed>)"); ap.add_argument("--snap", default="."); ap.add_argument("--mem", default="3G"); ap.add_argument("--out", default="jobs/p214_play.txt"); a = ap.parse_args()
ctxs = D["primary"] if a.ctxs == "primary" else (D["ood"] if a.ctxs == "ood" else a.ctxs.split(",")); run = subprocess.run(["systemctl", "--user", "list-units", "bdex-p214*", "--no-legend", "--plain"], capture_output=True, text=True).stdout; L = []
for s in a.seeds:
    for arm in a.arms:
        out = Path(f"{a.root}/{arm}/s{s}"); done = all((lambda f: f.exists() and json.loads(f.read_text()).get("status") == "COMPLETE")(out / c / "index.json") for c in ctxs); name = f"p214_{a.tag}{arm}_s{s}"
        if done or name in run:
            continue
        env = f"SNAP={a.snap} CTXS={','.join(ctxs)}" + (f" LIB={a.lib}/s{s}" if a.lib else "")
        L.append(f"{name} {a.mem} -- env {env} {a.snap}/scripts/v214/run_arm214.sh {arm} {s} {a.root} {a.extra}".rstrip())
f = Path(a.out); f.write_text("".join(x + "\n" for x in L)); Path(str(f) + ".done").unlink(missing_ok=True); print(f, len(L), "jobs")
