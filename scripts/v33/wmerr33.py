"""World-model open-loop error on given datasets (all episodes treated as held out): object rotation / position and tool-in-hand error at h1/h5/h10,
'all' and 'contact' windows, against the constant-relative tool baseline. Used to measure W32 on the on-policy MPC states (practice set) next to
its play validation numbers, and to compare retrained checkpoints on the same windows.
  python scripts/v33/wmerr33.py --wm results/phase_3_2/wm/w32 --roots results/phase_3_3/practice [--out x.json]"""
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, "src"); sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "v31"))
import opportunistic_play.models.train28 as T28
from opportunistic_play.models.wm28 import load_any
from train31 import open_loop31

ap = argparse.ArgumentParser(); ap.add_argument("--wm", nargs="+", required=True); ap.add_argument("--roots", nargs="+", required=True); ap.add_argument("--n", type=int, default=2048); ap.add_argument("--out"); a = ap.parse_args()
dirs = sorted(p.parent for r in a.roots for p in Path(r).glob("*/*/ds/index.json")); res = {}
for w in a.wm:
    wm = load_any(w); D = T28.Data(wm, dirs, "cpu", val_frac=1.0, seed=0)
    res[w] = {reg: open_loop31(wm, D, n=a.n, regime=reg) for reg in ("all", "contact")}; res[w]["n_datasets"] = len(dirs); res[w]["ticks"] = int(len(D.w))
    print(w, json.dumps({reg: {h: (round(x["rot_deg"], 2), round(x["pos_cm"], 2)) for h, x in res[w][reg].items()} for reg in ("all", "contact")}), flush=True)
if a.out:
    Path(a.out).write_text(json.dumps(res, indent=1))
