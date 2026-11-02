"""One cell of the Phase 2.9 scene panels: same evaluation as eval28.run_cell, in the cell's frozen fixture scene with its frozen trials. An invalid start is scored as invalid and not replaced.
  python -m opportunistic_play.planning.eval29 --cell B_test_00_0_1_0 --policy pom --planner-json '{...}' --checkpoint X --pom Y --out results/oplay29/final/B/ours29/B_test_00_0_1_0"""
from __future__ import annotations

import argparse, json
from pathlib import Path

from opportunistic_play.envs.scenes29 import env_fixtures
from opportunistic_play.planning.eval28 import run_cell


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cell", required=True); ap.add_argument("--policy", default="pom"); ap.add_argument("--planner-json", default="{}"); ap.add_argument("--checkpoint"); ap.add_argument("--pom"); ap.add_argument("--out", required=True); ap.add_argument("--panels", default="docs/cross_effector_wm_2_9/PANELS.json"); ap.add_argument("--video-every", type=int, default=0); ap.add_argument("--max-actions", type=int, default=300)
    a = ap.parse_args(); c = json.loads(Path(a.panels).read_text())["cells"][a.cell]; wm = pom = None
    if a.pom:
        if (Path(a.pom) / "om.pt").exists():
            from opportunistic_play.models.om29 import OM29
            pom = OM29.load(a.pom)
        else:
            from opportunistic_play.models.pom28 import POM
            pom = POM.load(a.pom)
    if a.checkpoint:
        from opportunistic_play.models.wm28 import load_any
        wm = load_any(a.checkpoint)
    fx = env_fixtures(c["scene"]); pl = dict(json.loads(a.planner_json), fixture_set=True)
    run_cell(c["asset"], c["tool"], a.out, policy=a.policy, planner=pl, wm=wm, pom=pom, trials=c["trials"], fixtures=fx, no_fixture=fx is None, max_actions=a.max_actions, video_every=a.video_every, verbose=False)


if __name__ == "__main__":
    main()
