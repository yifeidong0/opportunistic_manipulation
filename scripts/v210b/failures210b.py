"""Failure taxonomy of Phase 2.10b trial records (valid trials that did not succeed), first matching class:
  safety stop (80 N stop) | object lost (left the table area) | no contact (the tool never touched the object) | support lost (a goal that keeps
  the support face: the object ended tipped onto another face, > 25 deg change of the gravity direction in its body frame) | face change missed (a
  goal on another support face: the object ended on a different face than the goal's) | close, not held (best masked error within 1.5 tolerances,
  never the 3 settled ticks) | partial progress (best error at most half the initial) | no progress.
  python scripts/v210b/failures210b.py --ctrl ours210 --sub dev_t800 [--cap 600] -> results/oplay210b/failures_<ctrl>_<sub>.json"""
import argparse, json
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

D = Path("docs/cross_effector_wm_2_11")


def classify(r, t, cap):
    L = r["log"]; n = min(len(L["q"]), cap + 1) if cap else len(L["q"]); q = L["q"][n - 1]; Rf = R.from_quat([q[1], q[2], q[3], q[0]]); Rs = R.from_quat(t["q_start_xyzw"])
    g = lambda Rm: Rm.inv().apply([0, 0, -1.0]); tilt = float(np.degrees(np.arccos(np.clip(g(Rf) @ g(Rs), -1, 1))))
    eR = np.array(L["eR"][:n]); ep = np.array(L["ep"][:n]); e = eR * (t.get("q_goal_xyzw") is not None) / 30.0 + ep * (t.get("p_goal_xy") is not None) / 0.03; e0 = e[0]
    rs = str(r.get("reason"))
    if rs in ("cube_lost", "cube_flew") or abs(L["p"][n - 1][0]) > 0.4 or abs(L["p"][n - 1][1]) > 0.4:
        return "object lost"
    if r.get("reason"):
        return "safety stop (" + rs + ")"
    if r.get("first_contact") is None or r["first_contact"] >= n:
        return "no contact"
    keep = t["family"] == "reposition" or t.get("stratum") == "yaw"
    if keep and tilt > 25:
        return "support lost (tipped over)"
    if t.get("stratum") == "face":
        Rg = R.from_quat(t["q_goal_xyzw"]); fg = float(np.degrees(np.arccos(np.clip(g(Rf) @ g(Rg), -1, 1))))
        if fg > 25:
            return "face change missed"
    if e.min() <= 1.5:
        return "close, not held"
    if e.min() <= 0.5 * e0:
        return "partial progress"
    return "no progress"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", required=True); ap.add_argument("--sub", required=True); ap.add_argument("--cap", type=int, default=None); a = ap.parse_args()
    man = a.sub.split("_t")[0]; M = json.loads((D / f"MANIFEST_210B_{man}.json").read_text()); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}
    vf = D / f"VALIDITY_210B_{man}.json"; V = json.loads(vf.read_text())["trials"] if vf.exists() else {}; rows = []
    for f in sorted(Path(f"results/oplay210b/eval/{a.ctrl}/{a.sub}").glob("*.json")):
        r = json.loads(f.read_text()); t = T[r["id"]]
        if V and not V.get(r["id"], {}).get("valid", True):
            continue
        ok = r["success"] and (a.cap is None or r["t_success"] <= a.cap)
        if not ok:
            rows.append(dict(id=r["id"], family=t["family"], stratum=t.get("stratum"), fix=t["n_fix"] > 0, cls=classify(r, t, a.cap)))
    out = dict(ctrl=a.ctrl, sub=a.sub, cap=a.cap, n_fail=len(rows), all=Counter(x["cls"] for x in rows), by_family={f: Counter(x["cls"] for x in rows if x["family"] == f) for f in ("reorientation", "reposition", "repose")},
               fixture=Counter(x["cls"] for x in rows if x["fix"]), trials=rows)
    p = Path(f"results/oplay210b/failures_{a.ctrl}_{a.sub}{'_c' + str(a.cap) if a.cap else ''}.json"); p.write_text(json.dumps(out, indent=1)); print(json.dumps({k: v for k, v in out.items() if k != "trials"}))


if __name__ == "__main__":
    main()
