"""Phase 3.10 renderer wrapper: scripts/v36/video36.py (grid / concat) with the FULL310 / DEVFACE310 / TRAIN310 trials, CATALOG_39 and the
Phase 3.10 method names registered. Objects are rendered from their textured scans at the record's scale and collide as recorded
(object_collision = decomp for every Phase 3.10 record); sidebar goal / now views are drawn from the textured scan (ScanThumb).
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v310/video310.py grid --spec <spec.json> --out <out.mp4> --only <k>"""
import argparse, importlib.util, json, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; os.environ.setdefault("OPLAY_CATALOG", "docs/cross_effector_wm_3_9/CATALOG_39.json"); os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts/v36"))
if os.environ.get("OPLAY_EDGE_SCENE") == "1":
    # table-edge records (RESULTS §17): render in the same finite-table scene they were evaluated in
    from opportunistic_play.phase310 import edge310
    edge310.install_edge_scene()
_argv = list(sys.argv); sys.argv = [sys.argv[0]]
_s = importlib.util.spec_from_file_location("video36", ROOT / "scripts/v36/video36.py"); v36 = importlib.util.module_from_spec(_s); _s.loader.exec_module(v36); sys.argv = _argv
sys.path.insert(0, str(ROOT / "scripts/v38")); sys.path.insert(0, str(ROOT / "scripts/v39")); sys.path.insert(0, str(ROOT / "scripts/v310")); import plans38
for f, tag in (("docs/cross_effector_wm_3_10/MANIFEST_310_full.json", "full310"), ("docs/cross_effector_wm_3_10/MANIFEST_310_devface.json", "devface310"), ("docs/cross_effector_wm_3_10/MANIFEST_310_train.json", "train310"), ("docs/cross_effector_wm_3_10/MANIFEST_310_freshface.json", "freshface310"), ("docs/cross_effector_wm_3_10/MANIFEST_310_edgedev.json", "edgedev310"), ("docs/cross_effector_wm_3_10/MANIFEST_310_edgefresh.json", "edgefresh310")):
    if (ROOT / f).exists():
        for _t in json.loads((ROOT / f).read_text())["trials"]:
            v36.T36[_t["id"]] = dict(_t, set36=tag)
v36.METHOD.update(plans38.METHOD)
import plans310
v36.METHOD.update(plans310.METHOD)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["grid", "concat"]); ap.add_argument("--spec", required=True); ap.add_argument("--out", required=True); ap.add_argument("--only", type=int, default=None); a = ap.parse_args()
    v36.grid36(json.loads(Path(a.spec).read_text()), a.out, a.only, a.mode == "concat")
