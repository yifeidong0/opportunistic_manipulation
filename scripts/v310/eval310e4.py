"""Phase 3.10 table-edge evaluation with edge flip v4 (RESULTS §17): as scripts/v310/eval310e3.py (edge scene, edge-aware planning costs,
eval310e2 unchanged), with the edge-flip class that eval310e2 imports for version "v3" (edge310c.EdgeFlip310c, looked up at call time)
replaced in this process by edge310d.EdgeFlip310d (v4; records carry u.version = eflip_v4). Used by edge_eflip310da.
  python scripts/v310/eval310e4.py --ctrl edge_eflip310da --seed 0 --out results/phase_3_10/eval/edge_dev/edge_eflip310da --ids ..."""
import runpy, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from opportunistic_play.phase310 import edge310, edge310aware, edge310c, edge310d
edge310.install_edge_scene(); edge310aware.install(); edge310c.EdgeFlip310c = edge310d.EdgeFlip310d
E = runpy.run_path(str(ROOT / "scripts/v310/eval310e2.py"), run_name="eval310e2_lib")["E"]

if __name__ == "__main__":
    E.main()
