"""Same-scene clip selection for the Phase 2.9 page, from counted Panel B and C trials of both controllers, by fixed rules in sorted cell order; no clip is chosen by its look.
  one fixture helps: 2.9 succeeds with fixture contact in a 1-fixture scene where 2.8 fails;  several fixtures: same with 2-3 fixtures;  no fixture: a 0-fixture trial 2.9 fails;
  fixtures hurt: a 2-3 fixture trial both fail with the most fixture contact;  never tips: a reorient trial of 2.9 whose tilt never exceeds 30 deg.
  python scripts/v2/pick_clips29.py > docs/cross_effector_wm_2_9/CLIPS.json"""
import glob, json
import numpy as np
from scipy.spatial.transform import Rotation as R
P = json.load(open("docs/cross_effector_wm_2_9/PANELS.json"))["cells"]
def load(m):
    T = {}
    for f in sorted(glob.glob(f"results/oplay29/final/[BC]/{m}/*/eval.json")):
        k = f.split("/")[-2]
        for t in json.load(open(f))["trials"]:
            T[(k, t["k"], t["goal"])] = t
    return T
A, B = load("ours29"), load("ours28"); K = sorted(set(A) & set(B)); out = []
def tilt(t):
    q = np.asarray(t["q_hist"]); Rq = R.from_quat(q[:, [1, 2, 3, 0]]); d = Rq.inv().apply([0, 0, -1.0]); return float(np.degrees(np.arccos(np.clip(d @ d[0], -1, 1))).max())
rules = [("one fixture helps", lambda k, a, b: P[k[0]]["n"] == 1 and a["success30"] and not b["success30"] and a["env_ticks"] > 0),
         ("several fixtures help", lambda k, a, b: P[k[0]]["n"] >= 2 and a["success30"] and not b["success30"] and a["env_ticks"] > 0),
         ("no fixture, failure", lambda k, a, b: P[k[0]]["n"] == 0 and not a["success30"]),
         ("fixtures hurt", lambda k, a, b: P[k[0]]["n"] >= 2 and not a["success30"] and not b["success30"] and a["env_ticks"] > 60),
         ("reorient never tips", lambda k, a, b: k[2] == "reorient" and not a["success30"] and tilt(a) < 30)]
used = set()
for name, f in rules:
    C = [k for k in K if not A[k]["invalid_start"] and not B[k]["invalid_start"] and k not in used and f(k, A[k], B[k])]
    if name == "fixtures hurt":
        C = sorted(C, key=lambda k: -A[k]["env_ticks"])
    if C:
        k = C[0]; used.add(k); a, b = A[k], B[k]; out.append(dict(kind=name, cell=k[0], k=k[1], goal=k[2], asset=P[k[0]]["asset"], tool=P[k[0]]["tool"], n_fixtures=P[k[0]]["n"], arrangement=P[k[0]]["scene"]["arrangement"], ours29=dict(success=a["success30"], t=a["t_success30"], th_best=round(a["th_best_deg"], 1), env_ticks=a["env_ticks"], n_actions=a["n_actions"]), ours28=dict(success=b["success30"], t=b["t_success30"], th_best=round(b["th_best_deg"], 1), env_ticks=b["env_ticks"], n_actions=b["n_actions"]), candidates=len(C)))
print(json.dumps(out, indent=1))
