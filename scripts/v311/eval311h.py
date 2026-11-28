"""Phase 3.11 development evaluator for the route-pool ablation A1 (ITERATION_311.md): installs phase311/abl311.py (drops route candidates
whose tag is in the controller's planner.drop_tags; counts in each record's pool_stats) and then runs scripts/v311/eval311g.py unchanged as
__main__ (development controllers, fix311, its FINAL311 guard). Development panels only.
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v311/eval311h.py --ctrl ours311_nodp --manifest docs/cross_effector_wm_3_11/MANIFEST_311_dev.json --seed 0 --out results/phase_3_11/eval/dev/ours311_nodp --ids ..."""
import runpy, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src"))
assert "MANIFEST_311_final" not in " ".join(sys.argv), "development ablation: never on FINAL311"
from opportunistic_play.phase311 import abl311

abl311.install()
sys.argv[0] = str(ROOT / "scripts/v311/eval311g.py")
runpy.run_path(str(ROOT / "scripts/v311/eval311g.py"), run_name="__main__")
