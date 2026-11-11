"""Phase 3.6 B2 smoke test: KPAM36 (kPAM 2.0-inspired contact-frame feedback, no world model) on three smoke trials (reposition, yaw, face),
constructed exactly as scripts/v35/eval35.py builds env / u / g / obj; minimal loop (reflex, env.step, measure) for up to --ticks ticks each.
  OMP_NUM_THREADS=1 OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v36/test_kpam36.py [--ticks 200]"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v33")
from eval33 import GoalSpec, Gate, object_spec, TB, R_to_wxyz, wxyz_to_R, aggregate_pairs, label_modes, PhysicalToolGeometry, DT, MedianReflex, SafetyMonitor, robot_force, settle
from opportunistic_play.phase35.env35 import make_rigid_env
from opportunistic_play.planning.kpam36 import KPAM36

D = Path("docs/cross_effector_wm_3_5"); CAT = json.load(open(D / "CATALOG_35.json"))
IDS = ["s35_043_phillips_screwdriver-g1_BUNNY_RATTLE_none_v2_o_tete_none_pos_09", "s35_048_hammer-g0_Epson_DURABr_none_v2_o_tete_none_rot_09", "s35_043_phillips_screwdriver-g0_Markings_Let_none_v2_o_tete_none_rot_14"]


def run(t, max_ticks, seed=0):
    tool = t["tool"]; tool = tool if tool.startswith("ycb:") else f"ycb:{tool}"; gid = t["grasp_id"]; gid = gid if gid in CAT["grasps"] else f"{tool[4:]}:{gid.split(':')[-1]}"
    G = CAT["grasps"][gid]; TL = CAT["tools"][tool]; T_GT = np.asarray(G["T_GT"], float); split = json.loads(TB.read_text()); boxes = t.get("boxes") or None
    fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None
    env = make_rigid_env(tool, T_GT, grasp_width=G["width"], tool_collision=TL["collision"], object_spec=object_spec(split, t["asset"]), fixtures=fx); u = env.unwrapped; t_wall = time.time()
    try:
        q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(t["entry_k"]) + 31 * seed)
        for _ in range(3):
            u.step(torch.zeros(1, 7))
        tc = u.tool_contacts(); init_touch = sorted({c["role"] for c in tc if c["role"] in ("cube", "table", "fixture", "hand", "finger", "nest")})
        if init_touch:
            print(f"{t['id']} init collision {init_touch}"); return None
        settled, n_settle = settle(env, u); m = u.measure()
        g = PhysicalToolGeometry(tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); obj = u.obj; Rs = wxyz_to_R(m["q"]); com_b = np.asarray(obj.hull.center_mass, float); com = lambda m_: np.asarray(m_["p"], float) + wxyz_to_R(m_["q"]).apply(com_b)
        c0 = com(m); R_goal = R.from_quat(t["q_goal_xyzw"]) if t.get("q_goal_xyzw") is not None else None; p_goal = np.asarray(t["p_goal_xy"], float) if t.get("p_goal_xy") is not None else None
        tol = {k: float(t[k]) for k in ("tol_deg", "tol_m", "tol2_deg", "tol2_m") if t.get(k) is not None}; goal = GoalSpec(p=p_goal, R=R_goal, **tol); eR0, ep0 = goal.errors(c0, Rs)
        pl = KPAM36(env, u, g, obj); pl.tool_name = tool; pl.set_goal(goal); pl.cf = None; pl.traj = None; pl.reset()
        safety = SafetyMonitor(); safety.reset(); agg = aggregate_pairs(m); modes, _ = label_modes(None, agg, m["w"], DT); prev = agg; reflex = MedianReflex(); gate = Gate(goal); R_plan = R_goal if R_goal is not None else Rs
        n = 0; first_contact = None; peak = 0.0; reason = None; plan_ms = []
        while n < max_ticks:
            t0 = time.time(); acts, info = pl.plan(m, agg, modes, R_plan, 0); plan_ms.append(1000 * (time.time() - t0))
            for a in acts:
                a2 = reflex(a, m); env.step(torch.as_tensor(np.asarray(a2, np.float32))[None]); n += 1
                m = u.measure(); agg = aggregate_pairs(m); modes, _ = label_modes(prev, agg, m["w"], DT); prev = agg
                Rc = wxyz_to_R(m["q"]); cc = com(m); eR, ep = goal.errors(cc, Rc); touch = any(c["pair"] == "robot" for c in m["contacts"])
                if first_contact is None and touch:
                    first_contact = n
                peak = max(peak, robot_force(m)); gate.update(n, cc, Rc, m, first_contact is not None); reason = safety.check(m)
                if reason or n >= max_ticks or gate.t1 is not None:
                    break
            if reason or gate.t1 is not None:
                break
        eR1, ep1 = goal.errors(com(m), wxyz_to_R(m["q"]))
        rec = dict(id=t["id"], family=t["family"], stratum=t.get("stratum"), asset=t["asset"], tool=tool, grasp=gid, eR0=round(eR0, 1), ep0=round(ep0, 4), eR1=round(eR1, 1), ep1=round(ep1, 4), success=gate.t1 is not None, t_success=gate.t1, first_contact=first_contact, n=n, reason=reason, peak_N=round(peak, 1), stats=pl.stats, plan_ms=round(float(np.mean(plan_ms)), 2), wall_s=round(time.time() - t_wall, 1))
        print(json.dumps(rec), flush=True); return rec
    finally:
        env.close()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ticks", type=int, default=200); ap.add_argument("--ids", nargs="*", default=IDS); a = ap.parse_args()
    T = {t["id"]: t for t in json.loads((D / "MANIFEST_35_smoke.json").read_text())["trials"]}; out = [run(T[i], a.ticks) for i in a.ids]
    rep = [r for r in out if r and r["family"] == "reposition"]
    print("reachable contact case (reposition reduces position error):", all(r["ep1"] < r["ep0"] and r["first_contact"] is not None for r in rep) if rep else "no reposition trial")


if __name__ == "__main__":
    main()
