"""Phase 3.10 table-edge evaluation with edge-aware planning costs (RESULTS §17): installs phase310/edge310aware (the declared real edge
added to MPC36's and Planner38's scene-edge terms), then runs scripts/v310/eval310e2.py unchanged (edge scene, relocation, edge-flip v2/v3
with the support-face rule when the controller has "eflip"). Used by edge_anchor310a and edge_eflip310ca.
  python scripts/v310/eval310e3.py --ctrl edge_anchor310a --seed 0 --out results/phase_3_10/eval/edge_dev/edge_anchor310a --ids ..."""
import runpy, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from opportunistic_play.phase310 import edge310, edge310aware
edge310.install_edge_scene(); edge310aware.install()
E = runpy.run_path(str(ROOT / "scripts/v310/eval310e2.py"), run_name="eval310e2_lib")["E"]

if __name__ == "__main__":
    E.main()
