"""Phase 3.3 evaluation job lists (physical grasp only). Trials of a set, optionally a subset (slot0 = first dev grasp of every tool; face = face-change
goals; all), 3 trials per job, jobs of several controllers interleaved so partial paired comparisons stay balanced. Finished trials are skipped.
  python3 scripts/v33/jobs33.py --set dev --subset slot0 --ctrl b32 c1 --name r1"""
import argparse, json
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("--set", default="dev"); ap.add_argument("--subset", default="all"); ap.add_argument("--ctrl", nargs="+", required=True); ap.add_argument("--per-job", type=int, default=3); ap.add_argument("--mem", default="3G"); ap.add_argument("--name", required=True); a = ap.parse_args()
SETS = dict(bench="docs/cross_effector_wm_3_2/MANIFEST_32.json", dev="docs/cross_effector_wm_3_3/DEVSET_33.json", prac="docs/cross_effector_wm_3_3/PRACTICE_33.json", devface="docs/cross_effector_wm_3_3/DEVFACE_33.json", bench01="docs/cross_effector_wm_3_3/BENCH01_33.json"); M = json.load(open(SETS[a.set]))
T = M["trials"] if "trials" in M else [t for c in M["cells"].values() for t in c["trials"]]
if a.subset == "slot0":
    T = [t for t in T if t["slot"] == 0]
elif a.subset == "slot1":
    T = [t for t in T if t["slot"] == 1]
elif a.subset == "face":
    T = [t for t in T if t.get("stratum") == "face"]
E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OPLAY_DEVICE=cpu OPLAY_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=src"; per = {}
for c in a.ctrl:
    out = Path(f"results/phase_3_3/eval/{a.set}/{c}/physical"); todo = [t["id"] for t in T if not (out / f"{t['id']}.json").exists()]
    per[c] = [f"p33_{a.name}_{c}_{i // a.per_job} {a.mem} -- {E} python scripts/v33/eval33.py --set {a.set} --ctrl {c} --ids {' '.join(todo[i:i + a.per_job])}" for i in range(0, len(todo), a.per_job)]
L = [x for k in range(max(len(v) for v in per.values())) for c in a.ctrl for x in per[c][k:k + 1]]
f = Path(f"jobs/p33_{a.name}.txt"); f.write_text("".join(x + "\n" for x in L)); print(f, len(L), "jobs", {c: len(v) for c, v in per.items()})
