"""Future-readiness probes, labelled apart from the headline benchmark: changed fixture height and pose, no fixture, two fixtures, approach from the other side, a goal with a position, a tool outside the eight. Objects are the exposed ones plus three training objects, so test objects stay untouched.
  python scripts/v2/stress.py --checkpoint X --planner json --out results/oplay28b/stress/<name> [--policy wm]"""
import argparse, json, os
from pathlib import Path
import numpy as np
os.environ.setdefault("OPLAY_SPLIT", "docs/cross_object_2_8b/SPLIT_V3.json")
from scipy.spatial.transform import Rotation as R
from opportunistic_play.planning.eval28 import run_cell
ap = argparse.ArgumentParser(); ap.add_argument("--checkpoint", required=True); ap.add_argument("--planner", required=True); ap.add_argument("--out", required=True); ap.add_argument("--policy", default="wm"); ap.add_argument("--scene"); ap.add_argument("--object"); ap.add_argument("--tool", default="ycb:013_apple"); ap.add_argument("--pom"); a = ap.parse_args()
from opportunistic_play.models.wm28 import load_any
S = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); box = lambda c, h: dict(center=list(c), half=list(h), mu=0.6); ST = ([-0.10, 0.11, 0.0075], [0.08, 0.03, 0.0075])
SC = dict(base=dict(), low=dict(fixtures=[box([-0.10, 0.11, 0.004], [0.08, 0.03, 0.004])]), high=dict(fixtures=[box([-0.10, 0.11, 0.015], [0.08, 0.03, 0.015])]), moved=dict(fixtures=[box([-0.04, 0.13, 0.0075], [0.08, 0.03, 0.0075])]), none=dict(no_fixture=True), rotated=dict(fixtures=[dict(box([-0.10, 0.11, 0.0075], [0.08, 0.03, 0.0075]), yaw=0.52)]), two=dict(fixtures=[box(*ST), box([-0.22, -0.02, 0.0075], [0.03, 0.08, 0.0075])]), other_side=dict(flip_y=True), position=dict(position=True), new_tool=dict(tool="ycb:042_adjustable_wrench"))
sc = SC[a.scene]; tool = sc.get("tool", a.tool); tr = [dict(t) for t in S["objects"][a.object]["trials"] if t["k"] in (20, 21)]
if sc.get("flip_y"):                                                       # the object starts behind the fixture
    for t in tr:
        t["origin_xy"] = [t["origin_xy"][0], 0.22 - t["origin_xy"][1]]
if sc.get("position"):                                                     # yaw 90 goal plus 8 cm along the table
    tr = [dict(t, p_goal=[float(t["origin_xy"][0]) + 0.08, float(t["origin_xy"][1])]) for t in tr if t["goal"] == "yaw90"]
wm = load_any(a.checkpoint); pl = dict(json.loads(a.planner), fixture_set=True); pom = None
if a.pom:
    from opportunistic_play.models.pom28 import POM
    pom = POM.load(a.pom)
run_cell(a.object, tool, Path(a.out) / a.scene / a.object / tool.split(":")[1], policy=a.policy, planner=pl, wm=wm, pom=pom, trials=tr, fixtures=sc.get("fixtures"), no_fixture=sc.get("no_fixture", False), verbose=False)
