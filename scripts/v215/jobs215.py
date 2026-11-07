"""Phase 2.15 job lists rebuilt from disk.  python scripts/v215/jobs215.py mpc --ctrl ours215 [--subset all|face] [--chunk 3] -> jobs/p215_mpc_<ctrl>.txt"""
import argparse, json, subprocess
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("what", choices=["mpc"]); ap.add_argument("--ctrl", nargs="+", required=True); ap.add_argument("--subset", default="all"); ap.add_argument("--chunk", type=int, default=3); ap.add_argument("--mem", default="4G"); ap.add_argument("--out", default=None); ap.add_argument("--manifest", default="official"); a = ap.parse_args()
M = json.load(open(f"docs/cross_effector_wm_2_11/MANIFEST_210B_{a.manifest}.json")); T = [t for c in M["cells"].values() for t in c["trials"]]; sel = {"all": lambda t: True, "face": lambda t: t.get("stratum") == "face", "face_fixture": lambda t: t.get("stratum") == "face" and t.get("n_fix", 0) > 0}[a.subset]
run = subprocess.run(["systemctl", "--user", "list-units", "bdex-p215m*", "--no-legend", "--plain"], capture_output=True, text=True).stdout; L = []; E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OPLAY_DEVICE=cpu PYTHONPATH=src"
for ctrl in a.ctrl:
    out = Path(f"results/phase_2_15/mpc/{ctrl}/{a.manifest}_t600"); todo = [t["id"] for t in T if sel(t) and not (out / f"{t['id']}.json").exists() and f"p215m_{ctrl}_{t['id']}" not in run]
    for j in range(0, len(todo), a.chunk):
        ch = todo[j:j + a.chunk]; L.append(f"p215m_{ctrl}_{ch[0]} {a.mem} -- {E} python scripts/v215/eval215.py --ctrl {ctrl} --manifest {a.manifest} --ids {' '.join(ch)}")
f = Path(a.out or f"jobs/p215_mpc_{'_'.join(a.ctrl)}.txt"); f.write_text("".join(x + "\n" for x in L)); Path(str(f) + ".done").unlink(missing_ok=True); print(f, len(L), "jobs")
