"""Phase 5.8 Gate B: count simulated candidates (counts.simulated summed over decisions of finished roots that have a _dec.npz record; with
--perturb 0 this equals the number of per-tick branch episodes) for one combination; write results/phase_5_8/data/gb/STOP_<combo> at the target.
  python3 scripts/v58/count58.py <combo> <target>"""
import glob, json, os, sys
from pathlib import Path
combo, target = sys.argv[1], int(sys.argv[2]); base = Path("results/phase_5_8/data/gb"); n = 0; roots = 0
for f in glob.glob(str(base / combo / "*" / "T58" / "root_*.json")):
    if not Path(f).stem.split("_")[-1].isdigit() or not os.path.exists(f.replace(".json", "_dec.npz")):
        continue
    try:
        r = json.load(open(f))
    except Exception:
        continue
    roots += 1; n += sum(int(d.get("counts", {}).get("simulated", 0)) for d in r.get("decisions", []))
print(combo, roots, n)
if n >= target:
    base.mkdir(parents=True, exist_ok=True); tmp = base / f".STOP_{combo}.tmp"; tmp.write_text(f"{n} candidates from {roots} trials >= target {target}\n"); os.replace(tmp, base / f"STOP_{combo}")
