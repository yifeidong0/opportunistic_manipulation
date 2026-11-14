"""Phase 3.9 renderer wrapper: scripts/v36/video36.py (grid / concat) with the FULL39 and TRAIN39 trials, CATALOG_39 and the Phase 3.9 method
names registered. Objects are rendered from each record's randomized physics (dr39.sim_spec): the textured scan at the simulated scale, collision as recorded (object_collision; one hull before 2026-11-14).
  PYTHONPATH=src python scripts/v39/video39.py grid --spec <spec.json> --out <out.mp4> --only <k>"""
import argparse, importlib.util, json, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; os.environ.setdefault("OPLAY_CATALOG", "docs/cross_effector_wm_3_9/CATALOG_39.json"); os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts/v36"))
_argv = list(sys.argv); sys.argv = [sys.argv[0]]
_s = importlib.util.spec_from_file_location("video36", ROOT / "scripts/v36/video36.py"); v36 = importlib.util.module_from_spec(_s); _s.loader.exec_module(v36); sys.argv = _argv
sys.path.insert(0, str(ROOT / "scripts/v38")); sys.path.insert(0, str(ROOT / "scripts/v39")); import plans38
for f, tag in (("docs/cross_effector_wm_3_9/MANIFEST_39_full.json", "full39"), ("docs/cross_effector_wm_3_9/MANIFEST_39_train.json", "train39"), ("docs/cross_effector_wm_3_9/MANIFEST_39_drprobe.json", "drprobe")):
    if (ROOT / f).exists():
        for _t in json.loads((ROOT / f).read_text())["trials"]:
            v36.T36[_t["id"]] = dict(_t, set36=tag)
v36.METHOD.update(plans38.METHOD)
try:
    import plans39
    v36.METHOD.update(plans39.METHOD)
except ImportError:
    pass

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["grid", "concat"]); ap.add_argument("--spec", required=True); ap.add_argument("--out", required=True); ap.add_argument("--only", type=int, default=None); a = ap.parse_args()
    v36.grid36(json.loads(Path(a.spec).read_text()), a.out, a.only, a.mode == "concat")
