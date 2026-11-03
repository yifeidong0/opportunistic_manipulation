"""Failure taxonomy of counted trials, from eval.json only: python scripts/v2/failures29.py > docs/cross_effector_wm_2_9/FAILURES.json
Classes, first match wins: invalid start; lost (object left the table or flew); safety stop; no robot contact; reorient never tipped (tilt never above 30 deg); yaw goal knocked over (tilt above 30 deg); tipped but the wrong pose (reorient, tilt reached, final error above 30); close but not held (best error at most 45 deg); no progress."""
import glob, json
from collections import Counter
import numpy as np
from scipy.spatial.transform import Rotation as R
P = json.load(open("docs/cross_effector_wm_2_9/PANELS.json"))["cells"]
def tilt(t):
    q = np.asarray(t["q_hist"]); d = R.from_quat(q[:, [1, 2, 3, 0]]).inv().apply([0, 0, -1.0]); return float(np.degrees(np.arccos(np.clip(d @ d[0], -1, 1))).max())
def cls(t):
    if t["invalid_start"]:
        return "invalid start"
    if t["success30"]:
        return "success"
    if t["reason"] in ("cube_lost", "cube_flew"):
        return "lost"
    if t["reason"]:
        return "safety stop"
    if t["first_contact"] is None:
        return "no robot contact"
    ti = tilt(t)
    if t["goal"] == "reorient" and ti < 30:
        return "reorient never tipped"
    if t["goal"] != "reorient" and ti > 30:
        return "yaw goal knocked over"
    if t["goal"] == "reorient":
        return "tipped, wrong pose or not held"
    if t["th_best_deg"] <= 45:
        return "close but not held"
    return "no progress"
out = {}
for name, pat in (("A test ours29", "results/oplay29/final/A/ours29/test/*/*/eval.json"), ("A test ours28", "results/oplay28c/final/ours/test/*/*/eval.json"), ("A train ours29", "results/oplay29/final/A/ours29/train/*/*/eval.json"), ("A train ours28", "results/oplay28c/final/ours/train/*/*/eval.json"), ("B test ours29", "results/oplay29/final/B/ours29/B_test_*/eval.json"), ("B test ours28", "results/oplay29/final/B/ours28/B_test_*/eval.json")):
    C = Counter(); G = {}
    for f in glob.glob(pat):
        if "B_test" in f:
            k = f.split("/")[-2]
            if not (P[k]["s"] == 0 and k.split("_")[3] in ("0", "1")):
                continue
        for t in json.load(open(f))["trials"]:
            c = cls(t); C[c] += 1; G.setdefault(t["goal"], Counter())[c] += 1
    out[name] = dict(all=dict(C.most_common()), by_goal={g: dict(v.most_common()) for g, v in G.items()})
print(json.dumps(out, indent=1))
