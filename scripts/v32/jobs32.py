"""Phase 3.2 evaluation job lists: 3 trials of one grasp cell per job (both attachments by default); --subset aux = the pre-registered control subset
(trials k in {0, 4, 8} of every grasp: one per task family, a quarter of the matrix). Finished trials (records for every requested attachment) are skipped.
  python3 scripts/v32/jobs32.py --ctrl w32 [--subset aux --attachments physical] [--per-job 3]"""
import argparse, json, subprocess
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", required=True); ap.add_argument("--subset", default="all"); ap.add_argument("--attachments", nargs="+", default=["physical", "frozen"]); ap.add_argument("--per-job", type=int, default=3); ap.add_argument("--mem", default="5G"); a = ap.parse_args()
M = json.load(open("docs/cross_effector_wm_3_2/MANIFEST_32.json")); out = Path(f"results/phase_3_2/eval/{a.ctrl}"); L = []
E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OPLAY_DEVICE=cpu OPLAY_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=src"
for cname, c in M["cells"].items():
    T = [t for t in c["trials"] if a.subset == "all" or int(t["id"].split("_")[-2]) in (0, 4, 8)]
    T = [t for t in T if not all((out / att / f"{t['id']}.json").exists() for att in a.attachments)]
    for i in range(0, len(T), a.per_job):
        ids = [t["id"] for t in T[i:i + a.per_job]]; name = f"p32e_{a.ctrl}_{cname[4:]}_{i // a.per_job}"
        L.append(f"{name} {a.mem} -- {E} python scripts/v32/eval32.py --ctrl {a.ctrl} --attachments {' '.join(a.attachments)} --ids {' '.join(ids)}")
f = Path(f"jobs/p32_eval_{a.ctrl}{'_aux' if a.subset == 'aux' else ''}.txt"); f.write_text("".join(x + "\n" for x in L)); print(f, len(L), "jobs")
