"""Append the closed-loop jobs of one scaling arm (3 scenes per job, FINAL311 order) to jobs/q311b_eval.txt; idempotent."""
import sys
from pathlib import Path
arm = sys.argv[1]; jf = Path("jobs/q311b_eval.txt"); ids = Path("docs/cross_effector_wm_3_11b/THIRD311b_ids.txt").read_text().split()
have = set(l.split()[0] for l in jf.read_text().splitlines() if l.strip() and not l.startswith("#")) if jf.exists() else set()
env = "env OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OPLAY_DEVICE=cpu OMP_NUM_THREADS=1"
new = []
for c in range(0, len(ids), 3):
    n = f"p311b_{arm}_c{c // 3:02d}"
    if n not in have:
        new.append(f"{n} 5G -- {env} python scripts/v311b/eval311s.py --ctrl {arm} --manifest docs/cross_effector_wm_3_11/MANIFEST_311_final.json --seed 0 --out results/phase_3_11b/eval/{arm} --ids {' '.join(ids[c:c + 3])}")
with jf.open("a") as f:
    f.write("".join(l + "\n" for l in new))
print(arm, len(new), "jobs appended")
