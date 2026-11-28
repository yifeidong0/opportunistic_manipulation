"""Phase 5.7: count recorded candidates (sum of counts.simulated over decisions of finished roots with a _dec.npz record) for one combination;
write results/phase_5_7/data/geo/STOP_<combo> when the count reaches the target.   python3 scripts/v57/count57.py <combo> <target>"""
import glob, json, os, sys
from pathlib import Path
combo, target = sys.argv[1], int(sys.argv[2]); base = Path("results/phase_5_7/data/geo"); n = 0; roots = 0
for f in glob.glob(str(base / combo / "*" / "T57" / "root_*.json")):
    if f.endswith("_dec.json") or not os.path.exists(f.replace(".json", "_dec.npz")):
        continue
    try:
        r = json.load(open(f))
    except Exception:
        continue
    roots += 1; n += sum(int(d.get("counts", {}).get("simulated", 0)) for d in r.get("decisions", []))
print(combo, roots, n)
if n >= target:
    tmp = base / f".STOP_{combo}.tmp"; tmp.write_text(f"{n} candidates from {roots} trials >= target {target}\n"); os.replace(tmp, base / f"STOP_{combo}")
