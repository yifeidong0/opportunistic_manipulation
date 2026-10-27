"""Mechanical probe for the non-prehensile bowl tilt with a wall: can one push contact tip the bowl toward the wall until its rim
rests on the wall (as in the teacher, 53 deg)? Contact families picked from geometry only (atlas patch position / normal at the
start pose, relative to the direction the teacher tips the bowl):
  press_in  : inner surface on the tipping side beyond the base radius, push into it (down/outward)  -> tips toward the wall
  lift_out  : outer surface under the rim on the opposite side, push into it (up/inward)              -> lifts the far rim
  top_push  : outer upper wall on the opposite side, push into it (toward the wall)                     -> tips over the base edge
Every candidate runs as a single push segment over the whole motion, nominal start (no noise), with the fitted wall and the
wall-projected reference. Reports max tilt, tilt error at the teacher's peak, fraction of frames with measured wall contact.
  python scripts/gct/probe_bowl_wall.py --student push_wall --theta 150
"""
import argparse
import json

import numpy as np

from bdex.gct import reference as rf
from bdex.gct.motion import wxyz_to_R
from bdex.gct.objects import REPO, load_object
from bdex.gct.students import STUDENTS, Pool, place_fixtures, project_to_walls, start_xy_for


def tilt_deg(quat):
    Rs = wxyz_to_R(quat); up0 = Rs[0].inv().apply([0, 0, 1.0])
    return np.degrees(np.arccos(np.clip(Rs.apply(up0)[:, 2], -1, 1)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--student", default="push_wall"); ap.add_argument("--theta", type=float, default=150.0)
    ap.add_argument("--workers", type=int, default=3); ap.add_argument("--per-family", type=int, default=3)
    a = ap.parse_args()
    ref0, meta = rf.load("bowl_tilt"); obj = load_object(meta["object"]); st = STUDENTS[a.student]
    th = np.deg2rad(a.theta)
    ref = rf.retarget(ref0, th, start_xy_for(ref0, th))
    fx = place_fixtures(st["fixtures"], obj, ref, fit=True)
    ref = project_to_walls(ref, obj, fx)
    T_tilt = tilt_deg(ref["quat"]); kpk = int(np.argmax(T_tilt))
    Rs = wxyz_to_R(ref["quat"]); up_pk = Rs[kpk].apply(Rs[0].inv().apply([0, 0, 1.0]))
    tip_w = np.r_[up_pk[:2], 0]; tip_w /= np.linalg.norm(tip_w)                    # world direction the top tips toward
    tip_o = Rs[0].inv().apply(tip_w)                                                 # same direction in the object frame
    at = obj.atlas(seed=0); P, N = at["p"], at["n"]
    zc = P[:, 2] - obj.hull_pts[:, 2].min()
    side = P[:, :2] @ tip_o[:2]; r = np.linalg.norm(P[:, :2], axis=1)
    fam = {
        "press_in": (side > 0.04) & (N[:, 2] > 0.2) & (N[:, :2] @ tip_o[:2] < 0),                 # inner surface, tipping side
        "lift_out": (side < -0.06) & (N[:, 2] < -0.2) & (zc > 0.03),                              # under the far rim, outside
        "top_push": (side < -0.06) & (N[:, :2] @ tip_o[:2] < -0.5) & (zc > 0.03) & (N[:, 2] > -0.3) & (r > 0.07),
    }
    cands = []
    for name, m in fam.items():
        idx = np.flatnonzero(m)
        order = idx[np.argsort(-np.abs(side[idx]))][: a.per_family]
        for i in order:
            for depth in (0.004, 0.010):
                for a1 in (0.0, 0.4):
                    n = N[i]; t1 = np.cross(n, [0, 0, 1.0]) if abs(n[2]) < 0.9 else np.cross(n, [1.0, 0, 0]); t1 /= np.linalg.norm(t1)
                    # tangent component toward the up direction of the object (a1 > 0 adds an upward / along-the-wall push)
                    t_up = np.cross(n, np.cross([0, 0, 1.0], n)); t_up = t_up / (np.linalg.norm(t_up) + 1e-9)
                    d = -n + a1 * t_up; d /= np.linalg.norm(d)
                    seg = dict(kind="push", t0=0.0, t1=float(ref["t"][-1]), p_obj=P[i].tolist(), n_obj=n.tolist(), d_obj=d.tolist(), face=0,
                               depth=depth, f_target=2.0 + 1150.0 * depth, psi=0.0, beta=0.5)
                    plan = dict(s=3.0, lead=0.1, k_fb=0.5, segments=[seg], force_ctl=True, recover=True, budget="long")
                    cands.append((name, int(i), depth, a1, plan))
    print("tip direction (object frame)", np.round(tip_o, 2), "teacher peak tilt %.1f at t %.2f" % (T_tilt[kpk], ref["t"][kpk]),
          "candidates per family", {k: int(v.sum()) for k, v in fam.items()}, flush=True)
    cfg = dict(object=meta["object"], fixtures=fx, effector=st["effector"], ref={k: ref[k] for k in ("t", "pos", "quat")})
    pool = Pool(cfg, a.workers)
    trs = pool.run([(c[4], 0, 0.0) for c in cands]); pool.close()
    rows = []
    for (name, i, depth, a1, _), tr in zip(cands, trs):
        S_tilt = tilt_deg(tr["q"].astype(float))
        wall = np.linalg.norm(tr["W_fixture"][:, :3], axis=1) > 0.05
        robot = np.linalg.norm(tr["W_robot"][:, :3], axis=1) > 0.05
        tpk = float(ref["t"][kpk]); j = int(np.argmin(np.abs(tr["tau"] - tpk)))                 # tau = reference clock of the tracker
        row = dict(family=name, patch=i, depth=depth, a1=a1, max_tilt=float(S_tilt.max()), tilt_at_peak=float(S_tilt[min(j, len(S_tilt) - 1)]),
                   wall_frac=float(wall.mean()), robot_frac=float(robot.mean()), slide_cm=float(100 * np.linalg.norm(tr["p"][-1, :2] - tr["p"][0, :2])),
                   fail=str(tr["fail"]))
        rows.append(row)
        print(json.dumps(row), flush=True)
    out = REPO / ("results/gct/probe_bowl_wall_%s_%d.json" % (a.student, int(a.theta)))
    out.write_text(json.dumps(dict(theta=a.theta, fixtures=fx, teacher_peak_tilt=float(T_tilt[kpk]), rows=rows), indent=1))
    print("wrote", out)


if __name__ == "__main__":
    main()
