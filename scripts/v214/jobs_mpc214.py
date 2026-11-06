"""Phase 2.14 MPC / WM job lists rebuilt from records on disk.
  python scripts/v214/jobs_mpc214.py mpc --ctrl M_U M_G0c M_Gg [--subset face_repose|all|primary|ood] [--chunk 3] -> jobs/p214_mpc.txt
  python scripts/v214/jobs_mpc214.py wm --arms U G0c Gg -> jobs/p214_wm.txt"""
import argparse, json, subprocess
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("what", choices=["mpc", "wm"]); ap.add_argument("--ctrl", nargs="+", default=["M_U", "M_G0c", "M_Gg"]); ap.add_argument("--subset", default="all"); ap.add_argument("--chunk", type=int, default=3); ap.add_argument("--mem", default="4G"); ap.add_argument("--arms", nargs="+", default=["U", "G0c", "Gg"]); ap.add_argument("--steps", type=int, default=600); ap.add_argument("--out", default=None); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--suffix", default=""); a = ap.parse_args()
run = subprocess.run(["systemctl", "--user", "list-units", "bdex-p214*", "--no-legend", "--plain"], capture_output=True, text=True).stdout; L = []; E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OPLAY_DEVICE=cpu PYTHONPATH=src"
if a.what == "wm":
    for arm in a.arms:
        out = Path(f"results/phase_2_14/wm/{arm}"); roots = " ".join(f"results/phase_2_14/wmdata/{arm}_s{s}" for s in (1, 2, 3) if Path(f"results/phase_2_14/wmdata/{arm}_s{s}").exists())
        if not (out / "ensemble.pt").exists() and f"p214w_{arm}" not in run and roots:
            L.append(f"p214w_{arm} 6G -- {E} python -m opportunistic_play.models.train28 --roots {roots} --out {out} --steps {a.steps} --init results/oplay210/wm/c5w --lr 2e-4 --n-fix 1 --seed 0")
    f = Path(a.out or "jobs/p214_wm.txt")
else:
    M = json.load(open("docs/cross_effector_wm_2_14/MANIFEST_214.json")); T = [t for c in M["cells"].values() for t in c["trials"]]
    sel = {"all": lambda t: True, "face_repose": lambda t: t.get("stratum") == "face" or t["family"] == "repose", "primary": lambda t: t["role"] == "primary", "ood": lambda t: t["role"] != "primary", "face": lambda t: t.get("stratum") == "face"}[a.subset]; ids = [t["id"] for t in T if sel(t)]
    for ctrl in a.ctrl:
        todo = [i for i in ids if not Path(f"results/phase_2_14/mpc/{ctrl}{a.suffix}/{i}.json").exists() and f"p214m_{ctrl}{a.suffix}_{i}" not in run]
        for j in range(0, len(todo), a.chunk):
            ch = todo[j:j + a.chunk]; L.append(f"p214m_{ctrl}{a.suffix}_{ch[0]} {a.mem} -- {E} python scripts/v214/eval214.py --ctrl {ctrl} --ids {' '.join(ch)} --seed {a.seed} --out-suffix '{a.suffix}'")
    f = Path(a.out or "jobs/p214_mpc.txt")
f.write_text("".join(x + "\n" for x in L)); Path(str(f) + ".done").unlink(missing_ok=True); print(f, len(L), "jobs")
