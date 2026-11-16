"""Phase 3.10 Gate A.3 — exact-state restore for same-state candidate evaluation (oracle310, shadow audit, CF310 collection). For each trial:
settle the scene as eval310 does, build the anchor's route pool at the start state, then (i) execute every candidate from the saved state
(audit), restore, and compare the restored measurement with the saved one (object pose / velocities, TCP, joints, tool pose); (ii) execute
the pool a second time and compare the measured outcomes of the two passes (endpoint label, goal error, charged ticks).
Output results/phase_3_10/audit/restore310.json.
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 python scripts/v310/restore310.py --n 6"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "scripts/v310"); sys.path.insert(0, "src")
import eval310 as E
from eval310 import E38, CAT, object_spec, R_to_wxyz, settle, GoalSpec, PhysicalToolGeometry, wxyz_to_R, make_rigid_env, DR, R, ObjectModel, Planner310, aggregate_pairs


def diff(m0, m1):
    return {k: float(np.max(np.abs(np.asarray(m0[k], float) - np.asarray(m1[k], float)))) for k in ("p", "q", "v", "w", "tcp_p", "tcp_q", "qpos", "tool_p", "tool_q")}


def one(t):
    tool = t["tool"] if t["tool"].startswith("ycb:") else f"ycb:{t['tool']}"; G = CAT["grasps"][t["grasp_id"]]; TL = CAT["tools"][tool]; split = json.loads(E38.TB.read_text()); boxes = t.get("boxes") or None
    fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None
    env = make_rigid_env(tool, np.asarray(G["T_GT"], float), grasp_width=G["width"], tool_collision=TL["collision"], object_spec=DR.sim_spec(object_spec(split, t["asset"]), t.get("phys")), fixtures=fx, **DR.env_kw(t.get("phys"))); u = env.unwrapped
    try:
        q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(t["entry_k"]))
        for _ in range(3):
            u.step(torch.zeros(1, 7))
        if MODE in ("nosleep", "pack_nosleep"):
            for c in list(u.scene.px.rigid_dynamic_components) + list(u.agent.robot._objs):
                c.set_sleep_threshold(0.0)
        if MODE in ("pack", "pack_nosleep"):
            gs, ss = u.get_state_dict, u.set_state_dict
            u.get_state_dict = lambda: dict(gs(), _px=u.scene.px.pack())
            def _set(st, env_idx=None):
                ss({k: v for k, v in st.items() if k != "_px"}); u.scene.px.unpack(st["_px"])
            u.set_state_dict = _set
        settle(env, u); m = u.measure(); g = PhysicalToolGeometry(tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); obj = ObjectModel.from_spec(DR.nominal_spec(object_spec(split, t["asset"]), t["phys"]))
        goal = GoalSpec(p=np.asarray(t["p_goal_xy"], float) if t.get("p_goal_xy") is not None else None, R=R.from_quat(t["q_goal_xyzw"]) if t.get("q_goal_xyzw") is not None else None, **{k: float(t[k]) for k in ("tol_deg", "tol_m", "tol2_deg", "tol2_m") if t.get(k) is not None})
        bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in (boxes or [])]; pl = Planner310(env, u, g, obj, bx, goal, None, None, None, "ours38", dict(n_first=2, variants=0), np.random.default_rng(0))
        mt, cands = pl.pool(m, aggregate_pairs(m)); pl.primer = PRIMER; t0 = time.time(); a1 = pl.audit(cands); m1 = u.measure(); a2 = pl.audit(cands); m2 = u.measure(); dt = time.time() - t0
        same = [((x is None and y is None) or (x is not None and y is not None and x[1] == y[1] and abs(x[2] - y[2]) < 0.5 and x[4] == y[4])) for x, y in zip(a1, a2)]
        de = [abs(x[2] - y[2]) for x, y in zip(a1, a2) if x is not None and y is not None]
        return dict(id=t["id"], n_cands=len(cands), restore_maxdiff=diff(m, m1), restore_maxdiff_2=diff(m, m2), identical_outcomes=int(sum(same)), max_e38_diff=float(max(de)) if de else 0.0, wall_s=round(dt, 1), pass1=a1, pass2=a2)
    finally:
        env.close()


PRIMER = False
MODE = ""


def main():
    global PRIMER, MODE
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=6); ap.add_argument("--primer", default=""); ap.add_argument("--mode", default=""); a = ap.parse_args(); PRIMER = a.primer or False; MODE = a.mode
    ids = [l.strip() for l in open("docs/cross_effector_wm_3_10/SMOKE310_ids.txt") if l.strip()]; T = [E38.TRIALS[i] for i in ids if E38.TRIALS[i].get("q_goal_xyzw") is not None][: a.n]; rows = []
    for t in T:
        r = one(t); rows.append(r); print(t["id"], r["n_cands"], "identical", r["identical_outcomes"], "max e38 diff", round(r["max_e38_diff"], 3), "restore", {k: f"{v:.1e}" for k, v in r["restore_maxdiff"].items()}, f"{r['wall_s']}s", flush=True)
    out = Path(f"results/phase_3_10/audit/restore310{('_' + str(PRIMER)) if PRIMER else ''}{('_' + MODE) if MODE else ''}.json"); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(rows, indent=1)); os.replace(tmp, out)


if __name__ == "__main__":
    main()
