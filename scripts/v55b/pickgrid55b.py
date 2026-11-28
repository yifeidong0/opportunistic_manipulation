"""Phase 5.5b: pick the best N = 10 000 grid cell by the rule fixed in PLAN_55b_DATA.md (written 13:52, before any grid result): maximise
natural held-out face-change average precision among cells whose refinement and other-motion median rotation errors are each within 1 deg of
the best cell's; ties (AP within 0.005) broken by same-root top-1 recall. Seed-0 cells with n = 10 000 only.
  python3 scripts/v55b/pickgrid55b.py -> results/phase_5_5b/analysis/grid_pick.json (prints the chosen cell tag)"""
import glob, json, os
from pathlib import Path

A = Path("results/phase_5_5b/analysis")
cells = {}
for f in glob.glob("results/phase_5_5b/models/grid/*/metrics.json"):
    m = json.loads(Path(f).read_text())
    if m.get("seed") or m["args"]["n"] != 10000 or m["g"] < 0:
        continue
    nat = m["natural"]; cells[m["tag"]] = dict(ap=nat["detect"]["ap"], refine=nat["refine"]["rot_med"], other=nat["other"]["rot_med"], top1=nat["top1_recall"], f=m["f"], g=m["g"])
assert len(cells) == 12, f"expected 12 grid cells, found {len(cells)}: {sorted(cells)}"
best_ref = min(c["refine"] for c in cells.values()); best_oth = min(c["other"] for c in cells.values())
ok = {k: c for k, c in cells.items() if c["refine"] <= best_ref + 1.0 and c["other"] <= best_oth + 1.0}
top_ap = max(c["ap"] for c in ok.values()); tied = {k: c for k, c in ok.items() if c["ap"] >= top_ap - 0.005}
pick = max(tied, key=lambda k: tied[k]["top1"])
out = dict(rule="max natural AP among cells with refinement and other median errors within 1 deg of the best; ties (AP within 0.005) by top-1 recall",
           best_refine=best_ref, best_other=best_oth, eligible=sorted(ok), tied=sorted(tied), pick=pick, cells=cells)
t = A / "grid_pick.json.tmp"; t.write_text(json.dumps(out, indent=1)); os.replace(t, A / "grid_pick.json"); print(pick)
