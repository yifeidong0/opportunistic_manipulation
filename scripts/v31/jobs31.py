"""Phase 3.1 evaluation job lists rebuilt from disk: trials of the frozen manifest with no record for either attachment under a controller.
  python scripts/v31/jobs31.py --ctrl w31 [--subset all|aux] [--chunk 2] -> jobs/p31_eval_<ctrl>.txt"""
import argparse, json, subprocess
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", required=True); ap.add_argument("--attachments", nargs="+", default=["physical", "frozen"]); ap.add_argument("--chunk", type=int, default=2); ap.add_argument("--mem", default="5G"); ap.add_argument("--subset", default="all"); ap.add_argument("--max-actions", type=int, default=600); a = ap.parse_args()
M = json.load(open("docs/cross_effector_wm_3_1/MANIFEST_31.json")); T = [t for c in M["cells"].values() for t in c["trials"]]
if a.subset == "aux":                                                                            # preregistered balanced quarter: seed 0 only, every other cell (all strata kept): 108 attempts
    T = [t for i, t in enumerate(T) if t["seed"] == 0 and (i // 2) % 2 == 0]
run = subprocess.run(["systemctl", "--user", "list-units", "bdex-p31e*", "--no-legend", "--plain"], capture_output=True, text=True).stdout; E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OPLAY_DEVICE=cpu PYTHONPATH=src"
out = Path(f"results/phase_3_1/eval/{a.ctrl}"); todo = [t["id"] for t in T if not all((out / att / f"{t['id']}.json").exists() for att in a.attachments) and f"p31e_{a.ctrl}_{t['id']}" not in run]; L = []
for j in range(0, len(todo), a.chunk):
    ch = todo[j:j + a.chunk]; L.append(f"p31e_{a.ctrl}_{ch[0]} {a.mem} -- {E} python scripts/v31/eval31.py --ctrl {a.ctrl} --ids {' '.join(ch)} --attachments {' '.join(a.attachments)} --max-actions {a.max_actions}")
f = Path(f"jobs/p31_eval_{a.ctrl}{'' if a.subset == 'all' else '_' + a.subset}.txt"); f.write_text("".join(x + "\n" for x in L)); Path(str(f) + ".done").unlink(missing_ok=True); print(f, len(L), "jobs", len(todo), "trials")
