"""Phase 3.12 renderer wrapper: scripts/v311/video311.py (video36 grid / concat; kinematic replay of logged states, goal / current views in the
right sidebar, simulated force channels, 1.0x, white separators, synchronised freeze) with the Phase 3.12 arm labels added.
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OPLAY_OBJ_COLLISION=decomp python scripts/v312/video312.py grid --spec <spec> --out <mp4> --only <k>"""
import importlib.util, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_argv = list(sys.argv); sys.argv = [sys.argv[0]]
_s = importlib.util.spec_from_file_location("video311", ROOT / "scripts/v311/video311.py"); V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V); sys.argv = _argv
for cf in ("docs/cross_effector_wm_3_11b/CONTROLLERS_311b.json", "docs/cross_effector_wm_3_12/CONTROLLERS_312.json"):
    C = json.loads((ROOT / cf).read_text()); V.v36.METHOD.update({k: v["label"] for k, v in C.items() if not k.startswith("_") and isinstance(v, dict) and "label" in v})
if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["grid", "concat"]); ap.add_argument("--spec", required=True); ap.add_argument("--out", required=True); ap.add_argument("--only", type=int, default=None); a = ap.parse_args()
    V.v36.grid36(json.loads(Path(a.spec).read_text()), a.out, a.only, a.mode == "concat")
