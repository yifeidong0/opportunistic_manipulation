"""Controller-free validity of Phase 2.10b trials (computed once per trial, shared by every controller; Phase 2.10's denominators drifted
because validity was judged inside each controller's run). Per trial, in the simulator with the robot parked:
  start   placed, settled (Phase 2.8 rule), then held 20 control ticks with zero command: valid if settled and it moves < 1 cm and < 5 deg;
  goal    the object placed at the goal pose (goal orientation, goal footprint position) in the same scene, settled and held 20 ticks: valid if it
          stays within 1 cm and 5 deg of the nominal goal (a stable goal, not a balanced one);
  margin  the settled start is at least 1.5 tolerances from every scored goal part (45 deg, 4.5 cm).
Writes results/oplay210b/validity/<manifest>/<id>.json atomically; skipped when present. Aggregate: --collect.
  python scripts/v210b/validity210b.py --manifest dev --ids d_id_none_rot_00 ...
  python scripts/v210b/validity210b.py --manifest dev --collect   -> docs/cross_effector_wm_2_11/VALIDITY_210B_dev.json"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
from opportunistic_play.common import R_to_wxyz, geodesic_deg, wxyz_to_R
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.planning.eval28 import object_spec, settle

D = Path("docs/cross_effector_wm_2_11"); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json"))


def place_and_hold(env, u, xy, q_xyzw, seed, hold=20):
    u.set_start(np.array([*xy, 0.03]), R_to_wxyz(R.from_quat(q_xyzw)), 0.0); env.reset(seed=seed); ok, n = settle(env, u); m0 = u.measure()
    com_b = np.asarray(u.obj.hull.center_mass, float); com = lambda m: np.asarray(m["p"], float) + wxyz_to_R(m["q"]).apply(com_b); c0 = com(m0); R0 = wxyz_to_R(m0["q"])
    for _ in range(hold):
        env.step(torch.zeros((1, 7), dtype=torch.float32)); m = u.measure()
    c1 = com(m); R1 = wxyz_to_R(m["q"])
    return dict(settled=bool(ok), n_settle=int(n), drift_cm=round(float(np.linalg.norm(c1 - c0) * 100), 2), drift_deg=round(float(geodesic_deg(R1, R0)), 2), com=c1.tolist(), q=R1.as_quat().tolist())


def run(t):
    boxes = t.get("boxes") or None; fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None
    env = make_env(t["tool"], step=fx is not None, object_spec=object_spec(TB, t["asset"]), fixtures=fx); u = env.unwrapped; seed = 1000 + int(t["entry_k"])
    s = place_and_hold(env, u, t["origin_xy"], t["q_start_xyzw"], seed)
    qg = t["q_goal_xyzw"] or t["q_start_xyzw"]; gxy = t["goal_origin_xy"]; g = place_and_hold(env, u, gxy, qg, seed)
    eR0 = float(geodesic_deg(R.from_quat(s["q"]), R.from_quat(t["q_goal_xyzw"]))) if t["q_goal_xyzw"] else None
    ep0 = float(np.linalg.norm(np.asarray(s["com"])[:2] - np.asarray(t["p_goal_xy"]))) if t["p_goal_xy"] else None
    g_off_deg = float(geodesic_deg(R.from_quat(g["q"]), R.from_quat(qg)))
    g_off_cm = float(np.linalg.norm(np.asarray(g["com"])[:2] - np.asarray(t["p_goal_xy"])) * 100) if t["p_goal_xy"] else 0.0
    why = []
    if not s["settled"]:
        why.append("start_not_settled")
    if s["drift_cm"] > 1.0 or s["drift_deg"] > 5.0:
        why.append("start_drift")
    if not g["settled"] or g_off_deg > 5.0 or g_off_cm > 1.0 or g["drift_cm"] > 1.0 or g["drift_deg"] > 5.0:
        why.append("goal_unstable")
    if eR0 is not None and eR0 < 45.0:
        why.append("start_near_goal_R")
    if ep0 is not None and ep0 < 0.045:
        why.append("start_near_goal_p")
    env.close()
    return dict(id=t["id"], valid=not why, reasons=why, start=s, goal=g, eR0=eR0, ep0=ep0, goal_offset_deg=round(g_off_deg, 2), goal_offset_cm=round(g_off_cm, 2))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--manifest", required=True); ap.add_argument("--ids", nargs="*"); ap.add_argument("--collect", action="store_true")
    a = ap.parse_args(); M = json.loads((D / f"MANIFEST_210B_{a.manifest}.json").read_text()); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}
    out = Path("results/oplay210b/validity") / a.manifest; out.mkdir(parents=True, exist_ok=True)
    if a.collect:
        V = {i: json.loads((out / f"{i}.json").read_text()) for i in T if (out / f"{i}.json").exists()}; missing = [i for i in T if i not in V]
        reasons = {}
        for v in V.values():
            for r in v["reasons"]:
                reasons[r] = reasons.get(r, 0) + 1
        body = dict(manifest=a.manifest, manifest_sha=M["sha256"], n=len(T), done=len(V), missing=missing, valid=sum(v["valid"] for v in V.values()), reasons=reasons,
                    rule="start settled and still (1 cm / 5 deg over 20 ticks), goal pose stable (1 cm / 5 deg), start >= 1.5 tolerances from every scored goal part",
                    trials={i: dict(valid=v["valid"], reasons=v["reasons"], eR0=v["eR0"], ep0=v["ep0"], goal_offset_deg=v["goal_offset_deg"], goal_offset_cm=v["goal_offset_cm"]) for i, v in V.items()})
        f = D / f"VALIDITY_210B_{a.manifest}.json"; tmp = f.with_suffix(".tmp"); tmp.write_text(json.dumps(body, indent=0)); tmp.replace(f); print(f, body["done"], "/", body["n"], "valid", body["valid"], reasons); return
    for i in a.ids:
        f = out / f"{i}.json"
        if f.exists():
            continue
        r = run(T[i]); tmp = Path(str(f) + ".tmp"); tmp.write_text(json.dumps(r)); os.replace(tmp, f); print(i, r["valid"], r["reasons"], flush=True)


if __name__ == "__main__":
    main()
