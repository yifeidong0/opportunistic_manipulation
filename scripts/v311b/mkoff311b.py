"""Append the three offline-metric jobs of one tick model to jobs/q311b_off.txt (idempotent)."""
import sys
from pathlib import Path
tag, model = sys.argv[1], sys.argv[2]; jf = Path("jobs/q311b_off.txt")
have = set(l.split()[0] for l in jf.read_text().splitlines() if l.strip() and not l.startswith("#")) if jf.exists() else set()
env = "env OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OPLAY_DEVICE=cpu OMP_NUM_THREADS=1"
new = [f"p311b_off_{p}_{tag} 8G -- {env} python scripts/v311b/wmoff311b.py --part {p} --model {model} --tag {tag}" for p in ("val38", "play311", "rank311") if f"p311b_off_{p}_{tag}" not in have]
with jf.open("a") as f:
    f.write("".join(l + "\n" for l in new))
print(tag, len(new), "offline jobs appended")
