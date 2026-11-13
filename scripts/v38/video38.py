"""Phase 3.8 renderer wrapper: scripts/v36/video36.py (grid / concat) with the Phase 3.8 manifest trials and method names registered.
  PYTHONPATH=src python scripts/v38/video38.py grid --spec <spec.json> --out <out.mp4> --only <k>"""
import argparse, importlib.util, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts/v36"))
_argv = list(sys.argv); sys.argv = [sys.argv[0]]
_s = importlib.util.spec_from_file_location("video36", ROOT / "scripts/v36/video36.py"); v36 = importlib.util.module_from_spec(_s); _s.loader.exec_module(v36); sys.argv = _argv
sys.path.insert(0, str(ROOT / "scripts/v38")); import plans38
for _t in json.loads((ROOT / "docs/cross_effector_wm_3_8/MANIFEST_38_full.json").read_text())["trials"]:
    v36.T36[_t["id"]] = dict(_t, set36="dev38")
v36.METHOD.update(plans38.METHOD)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["grid", "concat"]); ap.add_argument("--spec", required=True); ap.add_argument("--out", required=True); ap.add_argument("--only", type=int, default=None); a = ap.parse_args()
    v36.grid36(json.loads(Path(a.spec).read_text()), a.out, a.only, a.mode == "concat")
