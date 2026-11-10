"""Phase 3.5 videos: the Phase 3.3 renderer (scripts/v33/video33.py, render-only replay of logged robot qpos / object pose / tool pose; sidebar with
goal and current orientation, measured status, object, tool, grasp, fixture; 'slimforce' style draws the simulated tool-object and fixture-object
contact forces) with the Phase 3.5 trials registered (core / smoke / confirmation tasks, and selection runs <task>__<tool>-<grasp>) and the
Phase 3.5 catalog standing in for the Phase 3.2 bank (collision type, grasp family / affordance labels). Rigid attachment: the 'retained' /
slip sidebar fields are constant (no acquisition in this phase).
  PYTHONPATH=src python scripts/v35/video35.py grid --spec spec.json --out out.mp4 [--only i]   /   concat"""
import argparse, json, sys
from pathlib import Path

HERE = Path(__file__).resolve(); sys.path.insert(0, str(HERE.parents[2] / "src")); sys.path.insert(0, str(HERE.parents[1] / "v33"))
import video33 as V3

D = HERE.parents[2] / "docs/cross_effector_wm_3_5"; CAT = json.load(open(D / "CATALOG_35.json"))
for tool, v in CAT["tools"].items():
    if v["status"] == "ok":
        V3.BANK["tools"].setdefault(tool, dict(collision=v["collision"], working=[0.0, 0.3], category=v["category"]))
for gid, g in CAT["grasps"].items():
    V3.BANK["grasps"].setdefault(gid, dict(g, family=g["family"], affordance=g["affordance"], split="catalog"))


def _register():
    for name in ("MANIFEST_35_full.json", "MANIFEST_35_smoke.json"):
        M = json.load(open(D / name))
        for t in M["trials"]:
            V3.T31[t["id"]] = dict(t, grasp_split="catalog")
    for t in json.load(open(D / "MANIFEST_35_dev.json"))["confirm"]:
        V3.T31[t["id"]] = dict(t, grasp_split="catalog")
    S = json.load(open(D / "MANIFEST_35_selection.json"))["tasks"]
    for t in S:
        V3.T31.setdefault(t["id"], dict(t, tool=t.get("tool_hist"), grasp_id=None, grasp_split="catalog"))


_register()
_init = V3.v.Episode.__init__


def _init35(self, *a, **k):
    """Selection records are named <task>__<asset>-g<k>: register the configuration from the record before the base init reads T31."""
    rec_path = Path(a[0]) if a else None; restore = None
    if rec_path is not None and "__" in rec_path.stem:
        r = json.loads(rec_path.read_text()); tid = r["id"]; base = V3.T31.get(tid)
        if base is not None:
            cfg_t = dict(base, tool=r["tool"], grasp_id=r["grasp_id"], grasp_split="catalog"); V3.T31[rec_path.stem] = dict(cfg_t, id=rec_path.stem); restore = (tid, base); V3.T31[tid] = cfg_t
    try:
        _init(self, *a, **k)
    finally:
        if restore is not None:
            V3.T31[restore[0]] = restore[1]
    self.r["grasp_split"] = "catalog"; self.r["retained"] = True


V3.v.Episode.__init__ = _init35

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["grid", "concat"]); ap.add_argument("--spec", required=True); ap.add_argument("--out", required=True); ap.add_argument("--only", type=int, default=None); a = ap.parse_args()
    V3.grid31(json.loads(Path(a.spec).read_text()), a.out, a.only, a.mode == "concat")
