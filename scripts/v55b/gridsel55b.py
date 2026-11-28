"""Phase 5.5b grid cell selection, the rule written in PLAN_55b_DATA.md before any grid result: among the N = 10 000 cells whose natural
held-out refinement AND other-motion median rotation errors are each within 1 deg of the best value over all cells, the best cell maximises
natural face-change average precision; ties (|dAP| < 0.005) by same-root top-1 recall. Also lists, for the selected face-change share, the cells
of every refinement share (for the placement panel). -> results/phase_5_5b/analysis/grid_best.json.   python3 scripts/v55b/gridsel55b.py"""
import glob, json, os
from pathlib import Path


def main():
    cells = [json.loads(Path(p).read_text()) for p in glob.glob("results/phase_5_5b/models/grid/*/metrics.json")]; cells = [c for c in cells if c["args"]["n"] == 10000 and not c.get("seed")]
    rmin = min(c["natural"]["refine"]["rot_med"] for c in cells); omin = min(c["natural"]["other"]["rot_med"] for c in cells)
    ok = [c for c in cells if c["natural"]["refine"]["rot_med"] <= rmin + 1.0 and c["natural"]["other"]["rot_med"] <= omin + 1.0]
    ok.sort(key=lambda c: (-round(c["natural"]["detect"]["ap"] / 0.005), -c["natural"]["top1_recall"])); best = ok[0]
    same_f = sorted([c["tag"] for c in cells if c["f"] == best["f"]]); out = dict(rule="PLAN_55b_DATA decision rule", n_cells=len(cells), eligible=[c["tag"] for c in ok], best=best["tag"], best_f=best["f"], best_g=best["g"], panel_cells=same_f,
                                                                                    refine_min=rmin, other_min=omin, best_ap=best["natural"]["detect"]["ap"], best_top1=best["natural"]["top1_recall"])
    p = Path("results/phase_5_5b/analysis/grid_best.json"); Path(str(p) + ".tmp").write_text(json.dumps(out, indent=1)); os.replace(str(p) + ".tmp", p); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
