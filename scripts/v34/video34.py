"""Phase 3.4 videos: the Phase 3.3 renderer (scripts/v33/video33.py: render-only replay of logged robot qpos, object pose and tool pose in the
physical-tool scene; sidebar with goal / current orientation, measured status, object, tool, grasp, fixture, simulated finger-tool force and tool slip;
'slimforce' style draws the simulated tool-object and fixture-object contact forces) with the Phase 3.4 episodes registered: trial = task + configuration
(exec id <task>__<tool>-<grasp>-<fixture>). The Phase 3.2 bank's 'test' grasps (families held out of W32 training) are shown as held-out families.
  PYTHONPATH=src python scripts/v34/video34.py grid --spec spec.json --out out.mp4 [--only i]   /   concat"""
import argparse, json, sys
from pathlib import Path

HERE = Path(__file__).resolve(); sys.path.insert(0, str(HERE.parents[2] / "src")); sys.path.insert(0, str(HERE.parents[1] / "v33")); sys.path.insert(0, str(HERE.parent))
import video33 as V3
import eval34

FIXN = dict(none="none", wall_px="wall, +x side (far)", wall_my="wall, -y side")
for _tid, _task in eval34.tasks().items():
    for _ck, _c in eval34.CFG.items():
        if _task["fixture_options"][_c["fixture"]]["ok"]:
            _tr = eval34.trial(_task, _ck); _tr["constraint"] = FIXN[_c["fixture"]]; _tr["affordance"] = V3.BANK["grasps"][_c["grasp_id"]]["affordance"]; V3.T31[_tr["id"]] = _tr

_init = V3.v.Episode.__init__


def _init34(self, *a, **k):
    _init(self, *a, **k)
    gs = self.r.get("grasp_split")
    if gs in ("train", "test"):
        self.r["grasp_split"] = "seen" if gs == "train" else "held_out"


V3.v.Episode.__init__ = _init34

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["grid", "concat"]); ap.add_argument("--spec", required=True); ap.add_argument("--out", required=True); ap.add_argument("--only", type=int, default=None); a = ap.parse_args()
    V3.grid31(json.loads(Path(a.spec).read_text()), a.out, a.only, a.mode == "concat")
