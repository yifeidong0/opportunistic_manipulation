"""Append the closed-loop jobs of one Phase 3.12 arm on a panel to jobs/q312_eval.txt (3 scenes per job, panel order); idempotent.
  python3 scripts/v312/mkjobs312.py <arm> quarter|final [--ids id ...]   (quarter = QUARTER312_ids.txt, final = FINAL311_ids.txt)"""
import sys
from pathlib import Path

arm = sys.argv[1]; panel = sys.argv[2]; jf = Path("jobs/q312_eval.txt")
ids = sys.argv[sys.argv.index("--ids") + 1:] if "--ids" in sys.argv else Path({"quarter": "docs/cross_effector_wm_3_12/QUARTER312_ids.txt", "final": "docs/cross_effector_wm_3_11/FINAL311_ids.txt"}[panel]).read_text().split()
have = set(l.split()[0] for l in jf.read_text().splitlines() if l.strip() and not l.startswith("#")) if jf.exists() else set()
env = "env OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OPLAY_DEVICE=cpu OMP_NUM_THREADS=1"
new = []
for c in range(0, len(ids), 3):
    n = f"p312_{panel}_{arm}_c{c // 3:03d}"
    if n not in have:
        new.append(f"{n} 6G -- {env} python scripts/v312/eval312.py --ctrl {arm} --manifest docs/cross_effector_wm_3_11/MANIFEST_311_final.json --seed 0 --out results/phase_3_12/eval/{panel}/{arm} --ids {' '.join(ids[c:c + 3])}")
with jf.open("a") as f:
    f.write("".join(l + "\n" for l in new))
print(arm, panel, len(new), "jobs appended")
