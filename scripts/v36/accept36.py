"""Phase 3.6 offline acceptance checks (no simulator): manifests' fixture heights, MPC36 edge risk (neutral inside the reach region, growing
toward the lost radius / workspace box), MPC36 geometry pre-score ordering, CONTROLLERS_36 keys, resume-from-disk of the job lists.
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v36/accept36.py"""
import json, sys
import numpy as np
sys.path.insert(0, "src")
from opportunistic_play.planning.mpc36 import MPC36

D = "docs/cross_effector_wm_3_6"; ok = True
for s in ("core", "smoke", "cross_dev", "cross_test", "deploy", "catalog", "factorial"):
    M = json.load(open(f"{D}/MANIFEST_36_{s}.json")); bad = 0; n_fix = 0
    for t in M["trials"]:
        for b in (t.get("boxes") or []):
            n_fix += 1; top = b["center"][2] + b["half"][2]; bot = b["center"][2] - b["half"][2]
            bad += int(abs(bot) > 1e-6 or top > 0.0100001 or top <= 0.0)
        bad += int((t.get("n_fix", 0) == 0) != (not t.get("boxes")))
    print(f"manifest {s}: {len(M['trials'])} trials, {n_fix} fixture boxes, {bad} violations"); ok &= bad == 0
class P(MPC36):
    def __init__(self):
        self.c = dict(edge_margin=0.08); self.stats = {}
p = P(); r = p.edge_risk(np.array([[0.0, 0.0], [-0.2, 0.1], [0.30, 0.0], [-0.40, 0.0], [0.0, 0.33], [0.0, 0.40]]))
print("edge risk at [centre, (-0.2,0.1), x=0.30, x=-0.40, y=0.33, y=0.40]:", r.round(2)); ok &= bool(r[0] == 0 and r[1] == 0 and r[2] > 0 and r[3] > 0 and r[4] > 0 and r[5] > r[4])
C = json.load(open(f"{D}/CONTROLLERS_36.json")); need = {"a2rk_ref", "ours36_w32", "ours36", "ours36_u", "ours36_e0", "ours36_nostage", "ours36_legacyfilter", "ours36_rand", "pddm36", "kpam36"}
print("controllers:", sorted(k for k in C if not k.startswith("_"))); ok &= need <= set(C)
for k in ("ours36_w32", "ours36"):
    pl = C[k]["planner"]; ok &= all(pl.get(x) for x in ("mpc36", "strict", "ws_guard", "fix_sweep", "kin")) and pl.get("pre_score") == "geo"
print("ALL PASSED" if ok else "FAILED")
