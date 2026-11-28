"""Phase 3.11 POST-HOC diagnostic A1-F (ITERATION_311.md, registered 2026-11-18 15:35): the route-pool ablation ours311_nodp (phase311/abl311.py)
on the 134 FINAL311 scenes listed in docs/cross_effector_wm_3_11/A1F_ids.json, paired against the registered ours311 records. FINAL311 is a
previously evaluated panel here: the result is a within-scene counterfactual for the deficit attribution, never a new benchmark claim.
Loads scripts/v311/eval311g.py as a module (development controllers, fix311, inactive guard / tgt hooks) and runs eval311.main() with its own
guard: only the FINAL311 manifest, only development controllers, output only under results/phase_3_11/eval/final_posthoc/.
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v311/eval311hf.py --ctrl ours311_nodp --manifest docs/cross_effector_wm_3_11/MANIFEST_311_final.json --seed 0 --out results/phase_3_11/eval/final_posthoc/ours311_nodp --ids ..."""
import importlib.util, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts/v311"))
ctrl = sys.argv[sys.argv.index("--ctrl") + 1]; out = sys.argv[sys.argv.index("--out") + 1]; man = sys.argv[sys.argv.index("--manifest") + 1]
dev = json.loads((ROOT / "docs/cross_effector_wm_3_11/CONTROLLERS_311_dev.json").read_text())
assert man.endswith("MANIFEST_311_final.json") and "/eval/final_posthoc/" in out and ctrl in dev and not ctrl.startswith("_"), "A1-F: FINAL311 post-hoc diagnostic only"
from opportunistic_play.phase311 import abl311

abl311.install()
_s = importlib.util.spec_from_file_location("eval311g_mod", ROOT / "scripts/v311/eval311g.py"); G = importlib.util.module_from_spec(_s); _s.loader.exec_module(G)
G.E311.main()
