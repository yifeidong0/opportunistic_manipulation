"""Failure taxonomy of Phase 2.10 trials from the trial files (first matching class):
  invalid start | safety stop | object lost | no contact | close but not held (best masked error within tolerance, never 3 ticks at rest) |
  flip never tipped (support change needed, gravity direction never turned > 30 deg) | tipped to the wrong pose (support changed, final orientation
  error > 30 deg) | turn knocked over (support had to stay, gravity direction turned > 30 deg) | position not reached (orientation within tolerance
  at the end, position not) | no progress (best masked error > 80 % of the initial) | other.
Fixture involvement is reported beside the class: share of ticks with object-fixture contact.
  python scripts/v210/failures210.py --manifest dev --ctrl base29 [--json out]"""
import argparse, json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.bench210.goals210 import DEG_PER_M, TOL_DEG, TOL_M


def tilt_series(q):
    Q = R.from_quat(np.asarray(q)[:, [1, 2, 3, 0]]); g = Q.inv().apply([0, 0, -1.0]); return np.degrees(np.arccos(np.clip(g @ g[0], -1, 1)))


def classify(r):
    r["invalid_start"] = bool((not r["settled"]) or r["drifted"] or (r.get("q_goal") is not None and r["eR0"] < 45.0) or (r.get("p_goal") is not None and r["ep0"] < 0.075))
    if r["invalid_start"]:
        return "invalid start"
    if r["success"]:
        return "success"
    if r["reason"] and "lost" in str(r["reason"]):
        return "object lost"
    if r["reason"]:
        return "safety stop"
    if r["first_contact"] is None:
        return "no contact"
    L = r["log"]; eR = np.array(L["eR"]); ep = np.array(L["ep"]); mR = r["q_goal"] is not None; mp = r["p_goal"] is not None; e = eR * mR + DEG_PER_M * ep * mp
    if (eR * mR <= TOL_DEG).__and__(ep * mp <= TOL_M).any():
        return "close but not held"
    ti = tilt_series(L["q"]); need_flip = r.get("rot_kind") == "flip"
    if mR and need_flip and ti.max() < 30:
        return "flip never tipped"
    if mR and need_flip and eR[-1] > TOL_DEG:
        return "tipped to the wrong pose"
    if mR and not need_flip and ti.max() > 30:
        return "turn knocked over"
    if mp and mR and eR[-1] <= TOL_DEG:
        return "position not reached"
    if e.min() > 0.8 * e[0]:
        return "no progress"
    return "other"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--manifest", default="dev"); ap.add_argument("--ctrl", nargs="+", required=True); ap.add_argument("--json"); a = ap.parse_args(); out = {}
    for c in a.ctrl:
        T = defaultdict(Counter); fx = defaultdict(list)
        for f in Path(f"results/oplay210/eval/{c}/{a.manifest}").glob("*.json"):
            r = json.loads(f.read_text()); k = classify(r); T["all"][k] += 1; T[r["family"]][k] += 1; T[f"n{r['n_fix']}"][k] += 1
            fx[k].append(np.mean([x.get("step") is not None for x in r["log"]["F"]]))
        out[c] = dict(classes={g: dict(v.most_common()) for g, v in T.items()}, fixture_contact_share={k: round(float(np.mean(v)), 3) for k, v in fx.items()})
        print(c, json.dumps(out[c]["classes"]["all"]), "\n  by family:", {g: dict(v.most_common(4)) for g, v in T.items() if g in ("reorientation", "reposition", "repose")}, "\n  by fixtures:", {g: dict(v.most_common(4)) for g, v in T.items() if g.startswith("n")})
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
