"""Smoke test of the Phase 3.6 PDDM baseline (planning/pddm36.py) on one Phase 3.5 smoke trial, constructed as scripts/v35/eval35.py constructs its
planner (rigid attachment, controller a2rk's world model results/phase_3_2/wm/w32). Three plan() calls (bounds, finiteness, transitions, wall time),
then a short closed-loop run (<= --ticks ticks: reflex, env.step, measure) on a reposition trial, printing the position error at start and end.
  OMP_NUM_THREADS=1 OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v36/test_pddm36.py [--id <trial>] [--ticks 150]"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v33"); sys.path.insert(0, "scripts/v35")
from eval33 import GoalSpec, object_spec, TB, R_to_wxyz, wxyz_to_R, aggregate_pairs, label_modes, PhysicalToolGeometry, DT, MedianReflex, SafetyMonitor, settle, Gate
from eval35 import C35, CAT, load_set
from opportunistic_play.phase35.env35 import make_rigid_env
from opportunistic_play.models.wm28 import load_any
from opportunistic_play.planning.pddm36 import make_pddm36

DEFAULT_ID = "s35_043_phillips_screwdriver-g1_BUNNY_RATTLE_none_v2_o_tete_none_pos_09"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--id", default=DEFAULT_ID); ap.add_argument("--ticks", type=int, default=150); ap.add_argument("--seed", type=int, default=0); a = ap.parse_args()
    t = load_set("smoke")[a.id]; spec = dict(C35["a2rk"], name="a2rk"); wm = load_any(spec["wm"]); seed = a.seed
    assert t["family"] == "reposition", f"reachable-case check needs a reposition trial, got {t['family']}"
    tool = t["tool"] if t["tool"].startswith("ycb:") else f"ycb:{t['tool']}"; gid = t["grasp_id"]; gid = gid if gid in CAT["grasps"] else f"{tool[4:]}:{gid.split(':')[-1]}"
    G = CAT["grasps"][gid]; TL = CAT["tools"][tool]; T_GT = np.asarray(G["T_GT"], float); split = json.loads(TB.read_text()); boxes = t.get("boxes") or None
    fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None
    env = make_rigid_env(tool, T_GT, grasp_width=G["width"], tool_collision=TL["collision"], object_spec=object_spec(split, t["asset"]), fixtures=fx, render=False); u = env.unwrapped
    try:
        q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(t["entry_k"]) + 31 * seed)
        for _ in range(3):
            u.step(torch.zeros(1, 7))
        tc = u.tool_contacts(); init_touch = sorted({c["role"] for c in tc if c["role"] in ("cube", "table", "fixture", "hand", "finger", "nest")}); assert not init_touch, f"init collision {init_touch}"
        settled, n_settle = settle(env, u); m = u.measure()
        g = PhysicalToolGeometry(tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); obj = u.obj; Rs = wxyz_to_R(m["q"]); com_b = np.asarray(obj.hull.center_mass, float); com = lambda m_: np.asarray(m_["p"], float) + wxyz_to_R(m_["q"]).apply(com_b)
        c0 = com(m); R_goal = R.from_quat(t["q_goal_xyzw"]) if t.get("q_goal_xyzw") is not None else None; p_goal = np.asarray(t["p_goal_xy"], float) if t.get("p_goal_xy") is not None else None
        tol = {k: float(t[k]) for k in ("tol_deg", "tol_m", "tol2_deg", "tol2_m") if t.get(k) is not None}; goal = GoalSpec(p=p_goal, R=R_goal, **tol); eR0, ep0 = goal.errors(c0, Rs)
        plcfg = dict(spec["planner"], mpc210=True, fixture_set=True); rng = np.random.default_rng(int.from_bytes(t["id"].encode(), "little") % (2 ** 31) + seed)
        wm.set_object(obj); wm.ensure_effector(tool); wm.freeze_rel = bool(spec.get("freeze_rel", True))
        pl = make_pddm36(env, u, g, obj, tool, wm, plcfg, rng, mask=False); pl.tool_name = tool; pl.set_goal(goal); pl.cf = None; pl.traj = None; pl.reset()
        if spec.get("gen_cfg"):
            pl.gen.cfg.update(spec["gen_cfg"])
        agg = aggregate_pairs(m); modes, _ = label_modes(None, agg, m["w"], DT); R_plan = R_goal if R_goal is not None else Rs; eff = wm.ensure_effector(tool)
        print(f"trial {t['id']} family={t['family']} n_fix={t['n_fix']} tool={tool} grasp={gid} eR0={eR0:.1f} ep0={100 * ep0:.2f}cm cfg={pl.c}")
        for k in range(3):
            tr0 = pl.stats["model_transitions"]; t0 = time.time(); acts, info = pl.plan(m, agg, modes, R_plan, eff); dt = time.time() - t0
            A = np.stack(acts); assert A.shape == (int(pl.c["execute"]), 7), A.shape; assert np.isfinite(A).all(); assert (np.abs(A) <= 1.0 + 1e-6).all(), A
            print(f"plan {k}: transitions={pl.stats['model_transitions'] - tr0} wall={dt:.2f}s J={info['J']:.3f} source={pl.intent['meta']['source']} a0={np.round(A[0], 3).tolist()}")
        pl.reset(); safety = SafetyMonitor(); safety.reset(); reflex = MedianReflex(); gate = Gate(goal); prev = agg; n_act = 0; reason = None; ep_min = ep0; eps = [ep0]; t_wall = time.time()
        while n_act < a.ticks:
            acts, info = pl.plan(m, agg, modes, R_plan, eff)
            for a_ in acts:
                a2 = reflex(a_, m); env.step(torch.as_tensor(np.asarray(a2, np.float32))[None]); n_act += 1
                m = u.measure(); agg = aggregate_pairs(m); modes, _ = label_modes(prev, agg, m["w"], DT); prev = agg
                Rc = wxyz_to_R(m["q"]); cc = com(m); eR, ep = goal.errors(cc, Rc); eps.append(ep); ep_min = min(ep_min, ep)
                gate.update(n_act, cc, Rc, m, any(c["pair"] == "robot" for c in m["contacts"])); reason = safety.check(m)
                if reason or n_act >= a.ticks or gate.t1 is not None:
                    break
            if reason or gate.t1 is not None:
                break
        st = pl.stats; ep1 = eps[-1]
        print(f"reachable case: ticks={n_act} ep_start={100 * ep0:.2f}cm ep_end={100 * ep1:.2f}cm ep_min={100 * ep_min:.2f}cm decreased={ep1 < ep0} success={gate.t1 is not None} t_success={gate.t1} reason={reason} eR_end={eR:.1f}")
        print(f"stats: n_plans={st['n_plans']} transitions/plan={st['model_transitions'] / max(1, st['n_plans'] - st['holds']):.0f} s/plan={st['wall_s'] / max(1, st['n_plans']):.3f} holds={st['holds']} loop_wall={time.time() - t_wall:.1f}s")
    finally:
        env.close()


if __name__ == "__main__":
    main()
