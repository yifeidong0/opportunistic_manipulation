"""Phase 3.4 world-model configuration scorer (no simulated dynamics; the simulator is used only for the robot's kinematic model in the frozen
controller's IK filter and to let the object come to rest at its start pose).
For every task and admissible configuration c = (tool, grasp, fixture) it imagines the post-transport state: robot at the ready pose (START_QPOS),
tool held at the grasp's SCREENING realized transform (Phase 3.2 bank `T_GT_after_lift`, independent screening; never a Phase 3.4 execution),
object at rest at its start, fixture installed. It runs the frozen controller a1's own first decision on that state (same proposals, filters and
pool-normalised choice, same w_slip term) and re-rolls the chosen proposal with W32 plus a 15-tick release tail. Outputs per configuration:
  e1  per ensemble member: masked normalised goal error at the end of the tail (geodesic / tol_deg + planar COM error / tol_m), plus mean / std;
  emin  best proposal of the pool at the primitive end (ensemble mean; no tail), the optimistic variant;
  e2  (opt.) the same after a second imagined decision from the predicted end state (ensemble-mean state, contacts cleared);
  slip_mm  predicted relative tool translation at the end of the chosen rollout; reach = proposals passing the IK walk / proposals walked;
  sweep_rej, n_cands, chosen source, plan time. Scene eligibility (robot-free settle drift) is recorded per task.
Records -> results/phase_3_4/scores/r<rep>/<task>.json (atomic; existing skipped).
  PYTHONPATH=src python scripts/v34/score34.py --ids <task ids> [--rep 0] [--depth2]"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v33")
import eval33 as E
from opportunistic_play.bench210.eval210 import atomic_json, GoalSpec, object_spec, TB
from opportunistic_play.common import R_to_wxyz, geodesic_deg, wxyz_to_R
from opportunistic_play.contacts.extract import aggregate_pairs, label_modes
from opportunistic_play.envs.effectors import EFFECTORS, ensure_registered
from opportunistic_play.envs.physical_tool import PhysicalToolGeometry, make_phys_env, tool_assets
from opportunistic_play.envs.robot_controller import DT, waypoint_actions
from opportunistic_play.planning.mpc28 import make_planner

D4 = Path("docs/cross_effector_wm_3_4"); CAT = json.load(open(D4 / "CATALOG_34.json")); MAN = json.load(open(D4 / "MANIFEST_34.json")); BANK = E.BANK
TASKS = {t["id"]: t for t in MAN["tasks"]}
if (D4 / "XFER_34.json").exists():                                             # transfer tasks (conditional H5 set)
    TASKS.update({t["id"]: t for t in json.load(open(D4 / "XFER_34.json"))["tasks"]})
if (D4 / "XFER2_34.json").exists():                                            # transfer extension (declared 08:16)
    TASKS.update({t["id"]: t for t in json.load(open(D4 / "XFER2_34.json"))["tasks"]})
CTRL = os.environ.get("P34_CTRL", "a1"); SPEC = dict(E.C31[CTRL], name=CTRL); TAIL = 15; OUT = Path("results/phase_3_4/scores")
_TI = {}


def tinfo(tool):
    if tool not in _TI:
        ensure_registered(tool); _TI[tool] = tool_assets(EFFECTORS[tool]["asset"], BANK["tools"][tool]["collision"], 0.04)
    return _TI[tool]


def T_screen(gid):
    g = BANK["grasps"][gid]; T = g.get("T_GT_after_lift") or g["T_GT_requested"]; return np.asarray(json.loads(T) if isinstance(T, str) else T, float)


def exec_id(task_id, cfg_id):
    return f"{task_id}__{cfg_id.replace('|', '-')}"


def goal_of(t):
    R_goal = R.from_quat(t["q_goal_xyzw"]) if t.get("q_goal_xyzw") is not None else None; p_goal = np.asarray(t["p_goal_xy"], float) if t.get("p_goal_xy") is not None else None
    tol = {k: float(t[k]) for k in ("tol_deg", "tol_m", "tol2_deg", "tol2_m") if t.get(k) is not None}; return GoalSpec(p=p_goal, R=R_goal, **tol), R_goal, p_goal, tol


def build_planner(env, u, t, cfg, wm, rng_seed, boxes):
    """The frozen controller exactly as eval33.run_branch builds it, for configuration cfg, fixture boxes installed in the planner's scene geometry."""
    tool = cfg["tool"]; g = PhysicalToolGeometry(tool, tinfo(tool), T_screen(cfg["grasp_id"]), working=tuple(BANK["tools"][tool]["working"])); obj = u.obj
    goal, R_goal, p_goal, tol = goal_of(t); plcfg = dict(SPEC["planner"], mpc210=True, fixture_set=True); rng = np.random.default_rng(rng_seed)
    wm.set_object(obj); wm.ensure_effector(tool); wm.freeze_rel = bool(SPEC.get("freeze_rel", False))
    saved = list(u.fixture_specs or []); u.fixture_specs = [dict(center=list(b["center"]), half=list(b["half"]), yaw=float(b["yaw"])) for b in (boxes or [])]
    try:
        pl = make_planner(SPEC["policy"], env, u, g, obj, tool, wm, None, plcfg, rng=rng, mask=False, record=True, pom=None)
    finally:
        u.fixture_specs = saved
    pl.tool_name = tool; pl.set_goal(goal); pl.cf = None; pl.traj = None; pl.reset()
    if SPEC.get("gen_cfg"):
        pl.gen.cfg.update(SPEC["gen_cfg"])
    w_slip = float(SPEC.get("w_slip", 0.0))
    if w_slip > 0 and hasattr(wm, "rollout_core"):                               # same retention-risk term as eval33.run_branch
        orig_rc = type(wm).rollout_core.__get__(wm); last = {}
        def rc(*a_, **k_):
            ro = orig_rc(*a_, **k_); last["slip"] = ro.get("tool_slip"); return ro
        wm.rollout_core = rc; orig_wc = pl._wm_cost
        def wc(cands, m_, A_, Rg_, th_, c_):
            J = orig_wc(cands, m_, A_, Rg_, th_, c_); s_ = last.get("slip")
            if s_ is not None and len(s_) == len(J):
                r_ = np.asarray(s_).mean(1) / 0.005; r_ = (r_ - r_.mean()) / max(float(r_.std()), 1e-6); J = J + w_slip * r_
            return J
        pl._wm_cost = wc
    return pl, g, goal


def imagined_measure(m0, T_GT, width):
    m = dict(m0); T_WT = np.asarray(m0["T_WG"], float) @ T_GT; z3 = np.zeros(3)
    m.update(T_GT=T_GT, tool_p=T_WT[:3, 3].copy(), tool_q=np.asarray(R_to_wxyz(R.from_matrix(T_WT[:3, :3])), float), tool_v=z3, tool_w=z3, retained=True, gap=float(width), tcp_v=z3, tcp_w=z3, v=z3, w=z3,
             contacts=[c for c in m0["contacts"] if c["pair"] == "table"], tool_contacts=[], finger_links_on_tool=["left_finger", "right_finger"], acc={})
    return m


def norm_err(Rm, Pm, goal, R_goal, p_goal):
    """Rm (..., 3, 3), Pm (..., 3) -> masked normalised goal error (tolerance units)."""
    e = np.zeros(Rm.shape[:-2])
    if R_goal is not None:
        G = R_goal.as_matrix(); tr = np.einsum("...ij,ij->...", Rm, G); e = e + np.degrees(np.arccos(np.clip((tr - 1) / 2, -1, 1))) / float(goal.tol_deg)
    if p_goal is not None:
        e = e + np.linalg.norm(Pm[..., :2] - p_goal, axis=-1) / float(goal.tol_m)
    return e


def outer(pl, m, wm, goal, R_goal, p_goal):
    it = pl.intent
    if it is None or it.get("wps") is None:
        return None
    Rc = wxyz_to_R(m["q"]); nn = int(it["meta"].get("n_nav", 0)); W = list(it["wps"][nn:]) if nn > 0 else list(it["wps"])
    p0, R0 = (it["wps"][nn][0], it["wps"][nn][1]) if nn > 0 else (np.asarray(m["tcp_p"], float), wxyz_to_R(m["tcp_q"])); th = it["meta"].get("theta")
    if W and th is not None:
        rp = np.array(W[-1][0], float) - 0.05 * Rc.apply(np.asarray(th["a"], float)); rp[2] += 0.03; W.append((rp, W[-1][1]))
    H = int(np.asarray(it["actions"]).shape[0]) + TAIL; core = waypoint_actions(np.asarray(p0, float), R0, W, H, it["jaw"], gain=1.0)[None].astype(np.float32)
    ro = wm.rollout_core(wm.state_from_measure(m, pl.step_geom), core, np.asarray(p0, np.float32)[None], R0.as_matrix().astype(np.float32)[None])
    e = norm_err(ro["cube_R_members"][:, 0, -1], ro["cube_p_members"][:, 0, -1], goal, R_goal, p_goal); eb = norm_err(ro["cube_R_members"][:, 0], ro["cube_p_members"][:, 0], goal, R_goal, p_goal)
    end_R = R.from_matrix(np.asarray(ro["cube_R"][0, -1], float)); end_com = np.asarray(ro["cube_p"][0, -1], float)
    return dict(e=e.round(4).tolist(), e_mean=float(e.mean()), e_std=float(e.std()), e_best_tick=float(eb.mean(0).min()), slip_mm=float(1000 * np.asarray(ro["tool_slip"])[0, -1]), dis_deg=float(np.degrees(np.asarray(ro["disagreement"])[0].mean())),
                src=it["meta"].get("source"), n_ticks=int(H), end_q=R_to_wxyz(end_R).round(5).tolist(), end_com=end_com.round(5).tolist(), wl=(np.asarray(W[-1][0], float).round(5).tolist(), R_to_wxyz(W[-1][1]).round(5).tolist()))


def score_task(t, wm, rep, depth2, depthN=0):
    split = json.loads(TB.read_text()); env = make_phys_env(CAT["tools"][0], tool_collision=BANK["tools"][CAT["tools"][0]]["collision"], object_spec=object_spec(split, t["asset"]), fixtures=None); u = env.unwrapped; out = dict(id=t["id"], rep=rep, ctrl=CTRL, configs={})
    try:
        q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(t["entry_k"])); u.park_nest(); P = []
        for k in range(45):
            env.step(torch.zeros(1, 7))
            if k in (9, 44):
                m_ = u.measure(); P.append((np.asarray(m_["p"], float), wxyz_to_R(m_["q"])))
        drift_cm = 100 * float(np.linalg.norm(P[1][0] - P[0][0])); drift_deg = float(geodesic_deg(P[1][1], P[0][1])); out["eligibility"] = dict(drift_cm=round(drift_cm, 3), drift_deg=round(drift_deg, 2), eligible=bool(drift_cm <= 1.5 and drift_deg <= 8.0))
        m0 = u.measure(); goal, R_goal, p_goal, tol = goal_of(t); Rs = wxyz_to_R(m0["q"]); c0 = np.asarray(m0["p"], float) + Rs.apply(np.asarray(u.obj.hull.center_mass, float))
        e0 = float(norm_err(Rs.as_matrix()[None], c0[None], goal, R_goal, p_goal)[0]); out["e0"] = e0; R_plan = R_goal if R_goal is not None else Rs
        for cfg in CAT["configs"]:
            fo = t["fixture_options"][cfg["fixture"]]
            if not fo["ok"]:
                continue
            t0 = time.time(); rs = (int.from_bytes(exec_id(t["id"], cfg["id"]).encode(), "little") % (2 ** 31)) + 7919 * rep
            pl, g, _ = build_planner(env, u, t, cfg, wm, rs, fo["boxes"]); m = imagined_measure(m0, T_screen(cfg["grasp_id"]), BANK["grasps"][cfg["grasp_id"]]["width"]); g.update(m["T_GT"])
            agg = aggregate_pairs(m); modes, _ = label_modes(None, agg, m["w"], DT); eff = wm.ensure_effector(cfg["tool"])
            pl.plan(m, agg, modes, R_plan, eff); r = dict(plan_s=round(time.time() - t0, 2)); st = pl.stats
            r.update(kin_seen=int(st.get("kin_seen", 0)), kin_kept=int(st.get("kin_kept", 0)), sweep_rej=int(getattr(pl, "rej", {}).get("sweep", 0)), n_dec=int(pl.n_decisions))
            ro_all = getattr(pl, "_ro", None)
            if ro_all is not None:
                ro, _, _ = ro_all; E_ = norm_err(ro["cube_R_members"][:, :, -1], ro["cube_p_members"][:, :, -1], goal, R_goal, p_goal); r["emin"] = float(E_.mean(0).min()); r["n_cands"] = int(E_.shape[1]); r["e_pool_mean"] = float(E_.mean())
            o1 = outer(pl, m, wm, goal, R_goal, p_goal); r["d1"] = o1
            if depthN and depthN > 2 and o1 is not None:                         # imagined closed loop of the frozen controller for up to depthN decisions (W32 as the simulator)
                chain = [dict(o1, k=1)]; o = o1
                for k_ in range(2, depthN + 1):
                    Rk = wxyz_to_R(np.asarray(o["end_q"], float)); comk = np.asarray(o["end_com"], float); pk = comk - Rk.apply(np.asarray(u.obj.hull.center_mass, float)); z3 = np.zeros(3)
                    mk = dict(m, q=np.asarray(o["end_q"], float), p=pk, v=z3, w=z3, tcp_p=np.asarray(o["wl"][0], float), tcp_q=np.asarray(o["wl"][1], float), contacts=[]); aggk = aggregate_pairs(mk); modesk, _ = label_modes(None, aggk, z3, DT)
                    pl.intent = None; pl.plan(mk, aggk, modesk, R_plan, eff); ok_ = outer(pl, mk, wm, goal, R_goal, p_goal)
                    if ok_ is None:
                        chain.append(dict(o, k=k_, held=True)); break
                    chain.append(dict(ok_, k=k_)); o = ok_
                r["dN"] = [dict(k=c_["k"], e_mean=c_["e_mean"], e_std=c_["e_std"], slip_mm=c_.get("slip_mm", 0.0), src=c_.get("src"), end_com=c_["end_com"], held=bool(c_.get("held", False))) for c_ in chain]
            if depth2 and o1 is not None:
                R1 = wxyz_to_R(np.asarray(o1["end_q"], float)); com1 = np.asarray(o1["end_com"], float); p1 = com1 - R1.apply(np.asarray(u.obj.hull.center_mass, float)); z3 = np.zeros(3)
                m2 = dict(m, q=np.asarray(o1["end_q"], float), p=p1, v=z3, w=z3, tcp_p=np.asarray(o1["wl"][0], float), tcp_q=np.asarray(o1["wl"][1], float), contacts=[]); agg2 = aggregate_pairs(m2); modes2, _ = label_modes(None, agg2, z3, DT)
                pl.intent = None; pl.plan(m2, agg2, modes2, R_plan, eff); o2 = outer(pl, m2, wm, goal, R_goal, p_goal); r["d2"] = o2 if o2 is not None else dict(e=o1["e"], e_mean=o1["e_mean"], e_std=o1["e_std"], held=True)
            r["s"] = round(time.time() - t0, 2); out["configs"][cfg["id"]] = r
    finally:
        env.close()
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ids", nargs="+", required=True); ap.add_argument("--rep", type=int, default=0); ap.add_argument("--depth2", action="store_true"); ap.add_argument("--depth", type=int, default=0); a = ap.parse_args()
    from opportunistic_play.models.wm28 import load_any
    wm = load_any(SPEC["wm"]); od = OUT / f"r{a.rep}"; od.mkdir(parents=True, exist_ok=True)
    for i in a.ids:
        f = od / f"{i}.json"
        if f.exists():
            continue
        t0 = time.time(); r = score_task(TASKS[i], wm, a.rep, a.depth2, a.depth); r["wall_s"] = round(time.time() - t0, 1); r["depth2"] = bool(a.depth2); r["depth"] = int(a.depth); atomic_json(r, f)
        print(f"[score34] {i} {len(r['configs'])} configs eligible={r['eligibility']['eligible']} {r['wall_s']}s", flush=True)


if __name__ == "__main__":
    main()
