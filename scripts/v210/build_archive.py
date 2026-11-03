"""Contact-effect archive for the transfer library (bench210/transfer210.py) from Phase 2.9 labelled play of the 8 benchmark tools on training objects
(rounds f1, f2, u1, c1). The RQ2 adaptation tool (042_adjustable_wrench) and every non-training tool are excluded. At most 4000 contact events per object.
  python scripts/v210/build_archive.py -> results/oplay210/lib/archive.npz"""
import glob, json, sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, "src")
from opportunistic_play.bench210.transfer210 import features
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec
from opportunistic_play.play.play210 import effect_bin
SP = json.load(open("docs/cross_effector_wm_2_10/SPLITS_210.json")); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json"))
tools = [t.split(":")[1] for t in SP["tools"]["train"] if "042_adjustable_wrench" not in t and "005_tomato" not in t]; rng = np.random.default_rng(0)
A, X, B, TH, SZ = [], [], [], [], []
for asset in SP["targets"]["train"]:
    size = float(ObjectModel.from_spec(object_spec(TB, asset)).size); recs = []
    for rnd in ("f1", "f2", "u1", "c1"):
        for t in tools:
            for f in sorted(glob.glob(f"results/oplay29/play/{rnd}/{asset}/{t}/ds/rec_*.json")):
                recs += [r for r in json.load(open(f)) if r["effect"]["contact"] > 0 and r["reason"] is None]
    if len(recs) > 4000:
        recs = [recs[i] for i in rng.choice(len(recs), 4000, replace=False)]
    for r in recs:
        g = r["graph"]; q0 = R.from_quat(np.asarray(g["q0"])[[1, 2, 3, 0]]); q2 = R.from_quat(np.asarray(g["q2"])[[1, 2, 3, 0]]); e = r["effect"]
        dyaw = float(np.degrees((q2 * q0.inv()).as_euler("zyx")[0])); dxy = float(np.linalg.norm(np.asarray(g["p2"])[:2] - np.asarray(g["p0"])[:2]) * 100)
        X.append(features(r["theta"], q0, size)); B.append(effect_bin(dxy, dyaw, e["tilt_settled"], e["env"])); TH.append(json.dumps(r["theta"])); A.append(asset); SZ.append(size)
    print(asset, len(recs), flush=True)
Path("results/oplay210/lib").mkdir(parents=True, exist_ok=True); tmp = "results/oplay210/lib/archive.tmp.npz"
np.savez_compressed(tmp, X=np.array(X, np.float32), bin=np.array(B), theta=np.array(TH), asset=np.array(A), size=np.array(SZ)); Path(tmp).replace("results/oplay210/lib/archive.npz")
from collections import Counter; print(len(X), Counter(B).most_common(12))
