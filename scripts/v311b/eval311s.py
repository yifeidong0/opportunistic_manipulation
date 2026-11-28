"""Phase 3.11b data-scaling ablation, closed loop: the Phase 3.11 development evaluator (scripts/v311/eval311g.py, loaded as a module: eval311.py
unchanged + fix311 for the edge-flip a_w crash; boundary guard and targeted candidates inactive for these controllers) with the arms of
docs/cross_effector_wm_3_11b/CONTROLLERS_311b.json merged in. Only on FINAL311 scenes listed in THIRD311b_ids.txt (a previously evaluated panel:
the result is a within-panel ablation, not a new benchmark claim); output only under results/phase_3_11b/eval/. Resume = rerun the same command.
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 python scripts/v311b/eval311s.py --ctrl ours_x1 --manifest docs/cross_effector_wm_3_11/MANIFEST_311_final.json --seed 0 --out results/phase_3_11b/eval/ours_x1 --ids ..."""
import importlib.util, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts/v311"))
argv = sys.argv; ctrl = argv[argv.index("--ctrl") + 1]; out = argv[argv.index("--out") + 1]; man = argv[argv.index("--manifest") + 1]
C = json.loads((ROOT / "docs/cross_effector_wm_3_11b/CONTROLLERS_311b.json").read_text()); third = set((ROOT / "docs/cross_effector_wm_3_11b/THIRD311b_ids.txt").read_text().split())
ids = argv[argv.index("--ids") + 1:] if "--ids" in argv else []
ids = [i for i in ids if not i.startswith("--")]
assert ctrl in C and not ctrl.startswith("_") and "/phase_3_11b/eval/" in out and man.endswith("MANIFEST_311_final.json"), "3.11b scaling arms only, output under results/phase_3_11b/eval/"
assert all(i in third for i in ids), "scene outside the registered third"
_s = importlib.util.spec_from_file_location("eval311g_mod", ROOT / "scripts/v311/eval311g.py"); G = importlib.util.module_from_spec(_s); _s.loader.exec_module(G)
for k, v in C.items():
    if not k.startswith("_"):
        assert k not in G.E311.C311; G.E311.C311[k] = v
G.E311.main()
