"""Phase 3.11 episode renderer wrapper: scripts/v36/video36.py (grid / concat of eval records: kinematic replay of logged states, goal / current
object views in the right sidebar, simulated force channels, 1.0x, white separators) with the Phase 3.11 manifests (DEV311, FINAL311),
CATALOG_39, the Phase 3.11 method names and the common finite-table scene installed (records are evaluated in it).
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v311/video311.py grid --spec <spec.json> --out <out.mp4> --only <k>"""
import argparse, importlib.util, json, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; os.environ.setdefault("OPLAY_CATALOG", "docs/cross_effector_wm_3_9/CATALOG_39.json"); os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts/v36"))
from opportunistic_play.phase311 import scene311
scene311.install()
_argv = list(sys.argv); sys.argv = [sys.argv[0]]
_s = importlib.util.spec_from_file_location("video36", ROOT / "scripts/v36/video36.py"); v36 = importlib.util.module_from_spec(_s); _s.loader.exec_module(v36); sys.argv = _argv
for f, tag in (("docs/cross_effector_wm_3_11/MANIFEST_311_dev.json", "dev311"), ("docs/cross_effector_wm_3_11/MANIFEST_311_final.json", "final311")):
    if (ROOT / f).exists():
        for _t in json.loads((ROOT / f).read_text())["trials"]:
            v36.T36[_t["id"]] = dict(_t, set36=tag)
C = json.loads((ROOT / "docs/cross_effector_wm_3_11/CONTROLLERS_311.json").read_text())
v36.METHOD.update({k: v["label"] for k, v in C.items() if not k.startswith("_") and isinstance(v, dict) and "label" in v})

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["grid", "concat"]); ap.add_argument("--spec", required=True); ap.add_argument("--out", required=True); ap.add_argument("--only", type=int, default=None); a = ap.parse_args()
    v36.grid36(json.loads(Path(a.spec).read_text()), a.out, a.only, a.mode == "concat")
