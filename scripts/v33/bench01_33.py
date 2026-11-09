"""Phase 3.3 second round: benchmark subset BENCH01 of the Phase 3.2 benchmark (same trials, same scenes, so every result stays paired with the 3.2 and
a1 records). Rules (user 2026-11-09, written into CLAUDE.md):
  (1) environments with 0 or 1 fixture only (constraint types none, wall, step, block, rail; corner / channel / gap removed);
  (2) no 'stand a thin lying box upright' goals: face-change trials whose object has thinnest / longest hull extent < 0.4 and whose goal rest pose is
      >= 1.8 x as tall as the start rest pose are removed (geometry rule, no names).
  python scripts/v33/bench01_33.py -> docs/cross_effector_wm_3_3/BENCH01_33.json"""
import hashlib, json, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, "src")
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec

THIN, TALL = 0.4, 1.8


def main():
    TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); M = json.load(open("docs/cross_effector_wm_3_2/MANIFEST_32.json")); T = [t for c in M["cells"].values() for t in c["trials"]]; O = {}
    keep = []; drop = dict(two_fixtures=0, thin_upright=0)
    for t in T:
        if int(t["n_fix"]) > 1:
            drop["two_fixtures"] += 1; continue
        if t.get("stratum") == "face":
            if t["asset"] not in O:
                o = ObjectModel.from_spec(object_spec(TB, t["asset"])); V = np.asarray(o.hull.vertices, float); e = np.sort(np.ptp(V, 0)); O[t["asset"]] = (V, float(e[0] / e[2]))
            V, thin = O[t["asset"]]; hz = lambda q: float(np.ptp(R.from_quat(q).apply(V)[:, 2]))
            if thin < THIN and hz(t["q_goal_xyzw"]) >= TALL * hz(t["q_start_xyzw"]):
                drop["thin_upright"] += 1; continue
        keep.append(t)
    body = dict(kind="phase33_bench01", frozen=time.strftime("%Y-%m-%d %H:%M CET"), source_manifest_sha=M["sha256"], rules=dict(max_fixtures=1, thin_ratio=THIN, tall_ratio=TALL), dropped=drop, n=len(keep), trials=keep)
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest(); out = Path("docs/cross_effector_wm_3_3/BENCH01_33.json"); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(body, default=float)); tmp.replace(out)
    from collections import Counter
    print(len(keep), "trials kept; dropped", drop, dict(Counter((t["family"], t.get("stratum")) for t in keep)), dict(Counter(t["grasp_split"] for t in keep)), body["sha256"][:12])


if __name__ == "__main__":
    main()
