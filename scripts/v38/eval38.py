"""Phase 3.8 evaluation on FULL38 / SMOKE38_DEV trials with the v38 primitive planners (planning/mpc38.Planner38: ours38, flat38, longflat38)
or the frozen Phase 3.6 controller (ours36, delegated unchanged to scripts/v36/eval36.run on the same trial). Same scene construction, start
validation, success gate (3 consecutive at-rest in-tolerance ticks after first contact), orientation-first staging, safety monitor and record
schema as eval36; records add the planner trace (routes, costs, chosen primitive, IK reconstruction failures) and per-primitive executor events.
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OPLAY_DEVICE=cpu python scripts/v38/eval38.py --ctrl flat38 --ids <id> ... [--out results/phase_3_8/eval/dev/flat38]"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v33")
import eval36 as E36
from eval36 import atomic_json, invalid_start, Gate, GoalSpec, forces, object_spec, R_to_wxyz, geodesic_deg, wxyz_to_R, PAIR_IDX, aggregate_pairs, label_modes, PhysicalToolGeometry, DT, MedianReflex, SafetyMonitor, robot_force, settle, CAT, H_MAX, rel
from scipy.spatial.transform import Rotation as R
from opportunistic_play.phase35.env35 import make_rigid_env
from opportunistic_play.envs.cube_scene import object_collision_mode
from opportunistic_play.phase38.prims38 import PRIMS38_SHA, u_json
from opportunistic_play.planning.mpc38 import Planner38
from opportunistic_play.objects import ObjectModel
from opportunistic_play.phase39 import dr39 as DR

D = Path("docs/cross_effector_wm_3_8"); C38 = json.load(open(D / "CONTROLLERS_38.json")); M38 = json.loads(Path(os.environ.get("OPLAY_MANIFEST", str(D / "MANIFEST_38_full.json"))).read_text()); TRIALS = {t["id"]: t for t in M38["trials"]}; TB = Path(os.environ.get("OPLAY_SPLIT", "docs/cross_object_2_8b/SPLIT_V3.json"))

_C39 = Path("docs/cross_effector_wm_3_9/CONTROLLERS_39.json"); C38.update(json.loads(_C39.read_text()) if _C39.exists() else {})


def trial_for(i, spec):
    """The FULL38 / FULL39 trial; a Phase 3.9 grasp policy (spec grasp_policy = opt39) replaces the drawn grasp by the tool's optimized grasp."""
    t = TRIALS[i]
    if spec.get("grasp_policy") == "opt39":
        opt = json.loads(Path(spec.get("grasp_opt", "docs/cross_effector_wm_3_9/GRASP_OPT_39.json")).read_text())["choice"]; t = dict(t, grasp_id=opt[t["tool"]], grasp_split="opt39", grasp_drawn=t["grasp_id"])
    return t


def jsonable(x):
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, (np.floating, np.integer, np.bool_)):
        return x.item()
    return x


def run38(t, spec, wm, l2, feat, max_actions, seed, out_f):
    tool = t["tool"] if t["tool"].startswith("ycb:") else f"ycb:{t['tool']}"; gid = t["grasp_id"]; G = CAT["grasps"][gid]; TL = CAT["tools"][tool]; T_GT = np.asarray(G["T_GT"], float); split = json.loads(TB.read_text()); boxes = t.get("boxes") or None
    fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None
    base = dict(id=t["id"], pair_id=t.get("pair_id", t["id"]), attachment="rigid", asset=t["asset"], tool=tool, family=t["family"], stratum=t.get("stratum"), grasp_id=gid, grasp_split=t.get("grasp_split", "reference"), grasp_family=G["family"], n_fix=t["n_fix"], seed=seed, ctrl=spec["name"], cfg=None, constraint=t.get("constraint"), family_stratum=[t["family"], t.get("stratum")], fixtures=boxes, checkpoint=spec.get("wm"), checkpoint_sha=spec.get("wm_sha"), l2=spec.get("l2"), catalog_sha=CAT["sha256"], T_GT_declared=T_GT.round(6).tolist(), source=t.get("source"), attachment_version="rigid_v2_inertia_floor_1e-3", object_collision=object_collision_mode(), height_m=float(t.get("height_m", 0.0)), task_id=t.get("pair_id", t["id"]), policy=spec["mode"], prims_sha=PRIMS38_SHA, split38=t.get("split38"), cell=t.get("cell", {}).get("name"), **({"phys": t["phys"]} if t.get("phys") else {}))
    env = make_rigid_env(tool, T_GT, grasp_width=G["width"], tool_collision=TL["collision"], object_spec=DR.sim_spec(object_spec(split, t["asset"]), t.get("phys")), fixtures=fx, **DR.env_kw(t.get("phys"))); u = env.unwrapped; t_wall = time.time()
    try:
        q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(t["entry_k"]) + 31 * seed)
        for _ in range(3):
            u.step(torch.zeros(1, 7))
        tc = u.tool_contacts() if hasattr(u, "tool_contacts") else []; init_touch = sorted({c["role"] for c in tc if c["role"] in ("cube", "table", "fixture", "hand", "finger", "nest")})
        if init_touch:
            atomic_json(dict(base, invalid_start=True, init_status="init_collision", init_touch=init_touch, success=False, success_task=False, reason="init_collision", n_actions=0, wall_s=time.time() - t_wall), out_f); return
        settled, n_settle = settle(env, u); m = u.measure(); g = PhysicalToolGeometry(tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); obj = u.obj if not t.get("phys") else ObjectModel.from_spec(DR.nominal_spec(object_spec(split, t["asset"]), t["phys"])); Rs = wxyz_to_R(m["q"]); com_b = np.asarray(obj.hull.center_mass, float); com = lambda m_: np.asarray(m_["p"], float) + wxyz_to_R(m_["q"]).apply(com_b)
        c0 = com(m); R_goal = R.from_quat(t["q_goal_xyzw"]) if t.get("q_goal_xyzw") is not None else None; p_goal = np.asarray(t["p_goal_xy"], float) if t.get("p_goal_xy") is not None else None
        tol = {k: float(t[k]) for k in ("tol_deg", "tol_m", "tol2_deg", "tol2_m") if t.get(k) is not None}; goal = GoalSpec(p=p_goal, R=R_goal, **tol); eR0, ep0 = goal.errors(c0, Rs); bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in (boxes or [])]
        rng = np.random.default_rng(int.from_bytes(t["id"].encode(), "little") % (2 ** 31) + seed)
        if wm is not None:
            wm.set_object(obj); wm.ensure_effector(tool); wm.freeze_rel = True
        pl = Planner38(env, u, g, obj, bx, goal, wm, l2, feat, spec["mode"], spec.get("planner"), rng)
        safety = SafetyMonitor(); safety.reset(); agg = aggregate_pairs(m); modes, _ = label_modes(None, agg, m["w"], DT); prev = agg; reflex = MedianReflex(); gate = Gate(goal); T_ref = np.asarray(m["T_GT"])
        log = dict(q=[m["q"].round(5).tolist()], p=[m["p"].round(5).tolist()], com=[c0.round(5).tolist()], tcp=[m["tcp_p"].round(5).tolist()], tcpq=[m["tcp_q"].round(5).tolist()], qpos=[m["qpos"].round(5).tolist()], tool_p=[m["tool_p"].round(5).tolist()], tool_q=[m["tool_q"].round(5).tolist()], eR=[round(eR0, 2)], ep=[round(ep0, 4)], F=[forces(m)], Ff=[0.0], slip=[0.0], retained=[True], dec=[], reflex=[], mode=[], skill=[], prim=[])
        n_act = 0; first_contact = None; drifted = False; p_start = np.asarray(m["p"], float).copy(); reason = None; peak_f = 0.0; contact_ticks = env_ticks = 0; drift_max = (0.0, 0.0); prims = []
        stg = spec.get("stage"); st_phase = None; st_switches = 0; goal_A = GoalSpec(p=None, R=R_goal, **tol) if (stg and goal.mask_R and goal.mask_p) else None
        if goal_A is not None:
            st_phase = "A"; pl.set_goal(goal_A); log["dec"].append([0, 0, "stage:A", 0.0])
        while n_act < max_actions and reason is None and gate.t1 is None:
            if st_phase is not None:
                eR_, ep_ = goal.errors(com(m), wxyz_to_R(m["q"])); part = eR_ / goal.tol_deg
                if st_phase == "A" and part <= float(stg.get("enter", 0.8)):
                    st_phase = "B"; st_switches += 1; pl.set_goal(goal); log["dec"].append([n_act, 0, "stage:B", round(part, 3)])
                elif st_phase == "B" and part > float(stg.get("exit", 1.5)):
                    st_phase = "A"; st_switches += 1; pl.set_goal(goal_A); log["dec"].append([n_act, 0, "stage:A", round(part, 3)])
            prim, info = (pl.plan_oracle(m, agg) if spec["mode"] == "orc38" else pl.plan(m, agg)); log["dec"].append([n_act, pl.n_decisions, info.get("choice") or info["chosen"]["family"], round(float(info.get("chosen", {}).get("J", 0.0)), 3)])
            if prim is None:
                acts = [np.zeros(7, np.float32)] * 3; prim_rec = None
            else:
                acts = None; prim_rec = dict(dec=pl.n_decisions, family=prim.u["family"], u=u_json(prim.u), t0=n_act)
            k_tick = 0
            while n_act < max_actions and reason is None and gate.t1 is None:
                if acts is not None:
                    if k_tick >= len(acts):
                        break
                    a = acts[k_tick]; k_tick += 1
                else:
                    a, pinfo = prim.step(m, agg)
                    if prim.done:
                        prim_rec.update(endpoint=pinfo["endpoint"], reason=pinfo["reason"], ticks=pinfo["t"], events=[f"{x}:{e}" for x, e in pinfo["events"]], theta_max_deg=pinfo["theta_max_deg"], t1=n_act); prims.append(prim_rec); break
                a2 = reflex(np.asarray(a, np.float32), m)
                if a2 is not a:
                    log["reflex"].append(n_act)
                env.step(torch.as_tensor(np.asarray(a2, np.float32))[None]); n_act += 1; m = u.measure(); agg = aggregate_pairs(m); modes, _ = label_modes(prev, agg, m["w"], DT); prev = agg
                Rc = wxyz_to_R(m["q"]); cc = com(m); eR, ep = goal.errors(cc, Rc); mm, dg = rel(T_ref, m["T_GT"]); drift_max = (max(drift_max[0], mm), max(drift_max[1], dg))
                for k, v in (("q", m["q"]), ("p", m["p"]), ("com", cc), ("tcp", m["tcp_p"]), ("tcpq", m["tcp_q"]), ("qpos", m["qpos"]), ("tool_p", m["tool_p"]), ("tool_q", m["tool_q"])):
                    log[k].append(np.asarray(v).round(5).tolist())
                log["eR"].append(round(eR, 2)); log["ep"].append(round(ep, 4)); log["F"].append(forces(m)); log["Ff"].append(0.0); log["slip"].append(round(mm, 2)); log["retained"].append(True); log["skill"].append(None); log["prim"].append(prim.phase if prim is not None else "hold")
                touch = any(c["pair"] == "robot" for c in m["contacts"])
                if first_contact is None and not touch and (np.linalg.norm(np.asarray(m["p"]) - p_start) > 0.015 or geodesic_deg(Rc, Rs) > 8.0):
                    drifted = True
                if first_contact is None and touch:
                    first_contact = n_act
                contact_ticks += int(bool(agg["active"][PAIR_IDX["robot"]])); env_ticks += int(bool(agg["active"][PAIR_IDX["step"]])); peak_f = max(peak_f, robot_force(m))
                gate.update(n_act, cc, Rc, m, first_contact is not None); reason = safety.check(m)
            if prim is not None and not prim.done:
                prim_rec.update(endpoint="cut", reason="episode_end", ticks=prim.t, events=[f"{x}:{e}" for x, e in prim.events], theta_max_deg=prim.theta_max * 180 / np.pi, t1=n_act); prims.append(prim_rec)
        success_task = gate.t1 is not None; success = bool(success_task); eRa, epa = np.array(log["eR"]), np.array(log["ep"]); invalid = invalid_start(True, drifted, goal.mask_R, eR0, goal.mask_p, ep0)
        rec = dict(base, init_status="ok", settled=bool(settled), drifted=drifted, invalid_start=bool(invalid), eR0=eR0, ep0=ep0, success=success, success_task=success_task, success_strict=bool(gate.t2 is not None and success), t_success=gate.t1, eR_final=float(eRa[-1]), ep_final=float(epa[-1]),
                   best=float((eRa * goal.mask_R + goal.deg_per_m * epa * goal.mask_p).min()), n_actions=n_act, reason=reason, drop_tick=None, retained_end=True, slip_max_mm=round(drift_max[0], 2), slip_max_deg=round(drift_max[1], 2), mount_drift_mm=round(drift_max[0], 2), mount_drift_deg=round(drift_max[1], 2), mount_drift_flag=bool(drift_max[0] > 2.0 or drift_max[1] > 2.0),
                   T_GT_start=np.asarray(T_ref).round(5).tolist(), T_GT_end=np.asarray(m["T_GT"]).round(5).tolist(), first_contact=first_contact, contact_ticks=contact_ticks, env_ticks=env_ticks, peak_force=peak_f, n_reflex=len(log["reflex"]), plan_ms=float(1000 * np.mean(pl.plan_s)) if pl.plan_s else 0.0, n_decisions=pl.n_decisions,
                   q_goal=(R_to_wxyz(R_goal).tolist() if R_goal is not None else None), p_goal=(p_goal.tolist() if p_goal is not None else None), skill_ticks=0, stage_final=st_phase, stage_switches=st_switches, wall_s=time.time() - t_wall, log=log, planner=dict(ends={}, intents=[], counts=dict(ik_checks=pl.ik_checks, ik_fail=pl.ik_fail), trace=pl.trace[:60]), prims=prims, cf=None)
        atomic_json(jsonable(rec), out_f)
        print(f"[eval38 {spec['name']}] {t['id']} {t['family']} {t.get('stratum')} fx={t.get('constraint')} ok={success} t={gate.t1} inv={bool(invalid)} eR={rec['eR_final']:.0f} ep={100 * rec['ep_final']:.1f}cm n={n_act} prims={len(prims)} plan={rec['plan_ms'] / 1000:.1f}s {rec['wall_s']:.0f}s", flush=True)
    finally:
        env.close()


def run_hyb(t, spec, wm36, wm38, l2, feat, max_actions, seed, out_f):
    """Hybrid controller (user design 2026-11-13): the frozen MPC36 local planner (dense proposals, geometry pre-ranking, strict filters, L1 ensemble
    rollouts, CVaR scoring, 2-tick chunks) is the anchor; whenever MPC36 starts a new intention and at least `route_every` ticks passed since the last
    route plan, the v38 route planner (L2 depth-2 contact routes with per-member particles, L1 imagination on the shortlist) proposes a contact-mode
    route; the route is executed closed-loop (v38 executor, chunk-capped) only if its imagined terminal goal error beats MPC36's predicted error by
    `margin` and its macro-cost uncertainty is below `sigma_max` (uncertainty-gated L2 influence); otherwise the MPC36 action runs. Same staging,
    gate, safety and record schema as eval36 / eval38."""
    from opportunistic_play.planning.mpc28 import make_planner
    tool = t["tool"] if t["tool"].startswith("ycb:") else f"ycb:{t['tool']}"; gid = t["grasp_id"]; G = CAT["grasps"][gid]; TL = CAT["tools"][tool]; T_GT = np.asarray(G["T_GT"], float); split = json.loads(TB.read_text()); boxes = t.get("boxes") or None
    fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None; hc = dict(dict(route_every=10, margin=10.0, sigma_max=0.6, chunk=80), **(spec.get("hybrid") or {}))
    base = dict(id=t["id"], pair_id=t.get("pair_id", t["id"]), attachment="rigid", asset=t["asset"], tool=tool, family=t["family"], stratum=t.get("stratum"), grasp_id=gid, grasp_split=t.get("grasp_split", "reference"), grasp_family=G["family"], n_fix=t["n_fix"], seed=seed, ctrl=spec["name"], cfg=None, constraint=t.get("constraint"), family_stratum=[t["family"], t.get("stratum")], fixtures=boxes, checkpoint=spec.get("wm36"), checkpoint_sha=spec.get("wm36_sha"), wm38=spec.get("wm"), l2=spec.get("l2"), catalog_sha=CAT["sha256"], T_GT_declared=T_GT.round(6).tolist(), source=t.get("source"), attachment_version="rigid_v2_inertia_floor_1e-3", object_collision=object_collision_mode(), height_m=float(t.get("height_m", 0.0)), task_id=t.get("pair_id", t["id"]), policy="hyb38", prims_sha=PRIMS38_SHA, split38=t.get("split38"), cell=t.get("cell", {}).get("name"), hybrid=hc, **({"phys": t["phys"]} if t.get("phys") else {}))
    env = make_rigid_env(tool, T_GT, grasp_width=G["width"], tool_collision=TL["collision"], object_spec=DR.sim_spec(object_spec(split, t["asset"]), t.get("phys")), fixtures=fx, **DR.env_kw(t.get("phys"))); u = env.unwrapped; t_wall = time.time()
    try:
        q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(t["entry_k"]) + 31 * seed)
        for _ in range(3):
            u.step(torch.zeros(1, 7))
        tc = u.tool_contacts() if hasattr(u, "tool_contacts") else []; init_touch = sorted({c["role"] for c in tc if c["role"] in ("cube", "table", "fixture", "hand", "finger", "nest")})
        if init_touch:
            atomic_json(dict(base, invalid_start=True, init_status="init_collision", init_touch=init_touch, success=False, success_task=False, reason="init_collision", n_actions=0, wall_s=time.time() - t_wall), out_f); return
        settled, n_settle = settle(env, u); m = u.measure(); g = PhysicalToolGeometry(tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); obj = u.obj if not t.get("phys") else ObjectModel.from_spec(DR.nominal_spec(object_spec(split, t["asset"]), t["phys"])); Rs = wxyz_to_R(m["q"]); com_b = np.asarray(obj.hull.center_mass, float); com = lambda m_: np.asarray(m_["p"], float) + wxyz_to_R(m_["q"]).apply(com_b)
        c0 = com(m); R_goal = R.from_quat(t["q_goal_xyzw"]) if t.get("q_goal_xyzw") is not None else None; p_goal = np.asarray(t["p_goal_xy"], float) if t.get("p_goal_xy") is not None else None
        tol = {k: float(t[k]) for k in ("tol_deg", "tol_m", "tol2_deg", "tol2_m") if t.get(k) is not None}; goal = GoalSpec(p=p_goal, R=R_goal, **tol); eR0, ep0 = goal.errors(c0, Rs); bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in (boxes or [])]
        rng = np.random.default_rng(int.from_bytes(t["id"].encode(), "little") % (2 ** 31) + seed); s36 = dict(E36.C35["ours36"]); s36["planner"] = dict(s36["planner"], **(spec.get("planner36") or {}))
        wm36.set_object(obj); wm36.ensure_effector(tool); wm36.freeze_rel = True
        if wm38 is not wm36:
            wm38.set_object(obj); wm38.ensure_effector(tool); wm38.freeze_rel = True
        plcfg = dict(s36["planner"], mpc210=True, fixture_set=True); pl36 = make_planner("wm", env, u, g, obj, tool, wm36, None, plcfg, rng=rng, mask=False, record=False, pom=None); pl36.tool_name = tool; pl36.set_goal(goal); pl36.cf = None; pl36.traj = None; pl36.reset(); pl36.gen.cfg.update(s36.get("gen_cfg") or {})
        pl38 = Planner38(env, u, g, obj, bx, goal, wm38, l2, feat, "ours38", dict(spec.get("planner") or {}, n_first=2, variants=0), np.random.default_rng(int.from_bytes(t["id"].encode(), "little") % (2 ** 31) + 7 + seed))
        safety = SafetyMonitor(); safety.reset(); agg = aggregate_pairs(m); modes, _ = label_modes(None, agg, m["w"], DT); prev = agg; reflex = MedianReflex(); gate = Gate(goal); T_ref = np.asarray(m["T_GT"]); R_plan = R_goal if R_goal is not None else Rs
        log = dict(q=[m["q"].round(5).tolist()], p=[m["p"].round(5).tolist()], com=[c0.round(5).tolist()], tcp=[m["tcp_p"].round(5).tolist()], tcpq=[m["tcp_q"].round(5).tolist()], qpos=[m["qpos"].round(5).tolist()], tool_p=[m["tool_p"].round(5).tolist()], tool_q=[m["tool_q"].round(5).tolist()], eR=[round(eR0, 2)], ep=[round(ep0, 4)], F=[forces(m)], Ff=[0.0], slip=[0.0], retained=[True], dec=[], reflex=[], mode=[], skill=[], prim=[])
        n_act = 0; first_contact = None; drifted = False; p_start = np.asarray(m["p"], float).copy(); reason = None; peak_f = 0.0; contact_ticks = env_ticks = 0; drift_max = (0.0, 0.0); prims = []; hyb = []; plan_time = []; last_route = -999; last_intent = None; n36 = 0; n38 = 0
        stg = spec.get("stage"); st_phase = None; st_switches = 0; goal_A = GoalSpec(p=None, R=R_goal, **tol) if (stg and goal.mask_R and goal.mask_p) else None
        if goal_A is not None:
            st_phase = "A"; pl36.set_goal(goal_A); pl38.set_goal(goal_A); log["dec"].append([0, 0, "stage:A", 0.0])
        def tick(a, prim_phase):
            nonlocal m, agg, modes, prev, n_act, first_contact, drifted, contact_ticks, env_ticks, peak_f, drift_max, reason
            a2 = reflex(np.asarray(a, np.float32), m)
            if a2 is not a:
                log["reflex"].append(n_act)
            env.step(torch.as_tensor(np.asarray(a2, np.float32))[None]); n_act += 1; m = u.measure(); agg = aggregate_pairs(m); modes, _ = label_modes(prev, agg, m["w"], DT); prev = agg
            Rc = wxyz_to_R(m["q"]); cc = com(m); eR, ep = goal.errors(cc, Rc); mm, dg = rel(T_ref, m["T_GT"]); drift_max = (max(drift_max[0], mm), max(drift_max[1], dg))
            for k, v in (("q", m["q"]), ("p", m["p"]), ("com", cc), ("tcp", m["tcp_p"]), ("tcpq", m["tcp_q"]), ("qpos", m["qpos"]), ("tool_p", m["tool_p"]), ("tool_q", m["tool_q"])):
                log[k].append(np.asarray(v).round(5).tolist())
            log["eR"].append(round(eR, 2)); log["ep"].append(round(ep, 4)); log["F"].append(forces(m)); log["Ff"].append(0.0); log["slip"].append(round(mm, 2)); log["retained"].append(True); log["skill"].append(None); log["prim"].append(prim_phase)
            touch = any(c["pair"] == "robot" for c in m["contacts"])
            if first_contact is None and not touch and (np.linalg.norm(np.asarray(m["p"]) - p_start) > 0.015 or geodesic_deg(Rc, Rs) > 8.0):
                drifted = True
            if first_contact is None and touch:
                first_contact = n_act
            contact_ticks += int(bool(agg["active"][PAIR_IDX["robot"]])); env_ticks += int(bool(agg["active"][PAIR_IDX["step"]])); peak_f = max(peak_f, robot_force(m))
            gate.update(n_act, cc, Rc, m, first_contact is not None); reason = safety.check(m)
        while n_act < max_actions and reason is None and gate.t1 is None:
            if st_phase is not None:
                eR_, ep_ = goal.errors(com(m), wxyz_to_R(m["q"])); part = eR_ / goal.tol_deg
                if st_phase == "A" and part <= float(stg.get("enter", 0.8)):
                    st_phase = "B"; st_switches += 1; pl36.set_goal(goal); pl38.set_goal(goal); pl36.intent = None; log["dec"].append([n_act, 0, "stage:B", round(part, 3)])
                elif st_phase == "B" and part > float(stg.get("exit", 1.5)):
                    st_phase = "A"; st_switches += 1; pl36.set_goal(goal_A); pl38.set_goal(goal_A); pl36.intent = None; log["dec"].append([n_act, 0, "stage:A", round(part, 3)])
            t0 = time.time(); acts, info = pl36.plan(m, agg, modes, R_plan, wm36.ensure_effector(tool)); plan_time.append(time.time() - t0); it = pl36.intent; new_intent = it is not None and id(it) != last_intent; last_intent = id(it) if it is not None else None
            use38 = False
            if new_intent and n_act - last_route >= int(hc["route_every"]):
                t1 = time.time(); prim, rr = pl38.plan_routes_oracle(m, agg) if hc.get("oracle") else pl38.plan_routes(m, agg, n_top=int(hc.get("n_top", 2))); plan_time.append(time.time() - t1); last_route = n_act
                e36 = float(np.min(it["th_pred"])) if it.get("th_pred") is not None else float(pl36._goal_err(m, wxyz_to_R(m["q"]), R_plan)); rr = dict(rr, e36=e36, tick=n_act)
                if prim is not None and rr["e38"] + float(hc["margin"]) < e36 and rr["sigma"] <= float(hc["sigma_max"]):
                    use38 = True
                rr["use38"] = use38; hyb.append(rr); log["dec"].append([n_act, 38 if use38 else 36, ("route:" + rr.get("choice", "none")) if use38 else ("mpc36:" + str(it["meta"].get("source"))), round(rr.get("e38", 0.0) - e36, 1)])
            if use38:
                n38 += 1; pl36.intent = None; prim_rec = dict(dec=len(hyb), family=prim.u["family"], u=u_json(prim.u), t0=n_act); k0 = n_act
                while n_act < max_actions and reason is None and gate.t1 is None and n_act - k0 < int(hc["chunk"]):
                    a, pinfo = prim.step(m, agg)
                    if prim.done:
                        break
                    tick(a, prim.phase)
                prim_rec.update(endpoint=(prim.endpoint if prim.done else "cut"), reason=(prim.reason if prim.done else "chunk"), ticks=prim.t, events=[f"{x}:{e}" for x, e in prim.events], theta_max_deg=prim.theta_max * 180 / np.pi, t1=n_act); prims.append(prim_rec)
            else:
                n36 += 1
                for a in acts:
                    tick(a, "mpc36")
                    if reason or gate.t1 is not None or n_act >= max_actions:
                        break
        success_task = gate.t1 is not None; success = bool(success_task); eRa, epa = np.array(log["eR"]), np.array(log["ep"]); invalid = invalid_start(True, drifted, goal.mask_R, eR0, goal.mask_p, ep0)
        rec = dict(base, init_status="ok", settled=bool(settled), drifted=drifted, invalid_start=bool(invalid), eR0=eR0, ep0=ep0, success=success, success_task=success_task, success_strict=bool(gate.t2 is not None and success), t_success=gate.t1, eR_final=float(eRa[-1]), ep_final=float(epa[-1]),
                   best=float((eRa * goal.mask_R + goal.deg_per_m * epa * goal.mask_p).min()), n_actions=n_act, reason=reason, drop_tick=None, retained_end=True, slip_max_mm=round(drift_max[0], 2), slip_max_deg=round(drift_max[1], 2), mount_drift_mm=round(drift_max[0], 2), mount_drift_deg=round(drift_max[1], 2), mount_drift_flag=bool(drift_max[0] > 2.0 or drift_max[1] > 2.0),
                   T_GT_start=np.asarray(T_ref).round(5).tolist(), T_GT_end=np.asarray(m["T_GT"]).round(5).tolist(), first_contact=first_contact, contact_ticks=contact_ticks, env_ticks=env_ticks, peak_force=peak_f, n_reflex=len(log["reflex"]), plan_ms=float(1000 * np.mean(plan_time)) if plan_time else 0.0, n_decisions=n36 + n38,
                   q_goal=(R_to_wxyz(R_goal).tolist() if R_goal is not None else None), p_goal=(p_goal.tolist() if p_goal is not None else None), skill_ticks=0, stage_final=st_phase, stage_switches=st_switches, wall_s=time.time() - t_wall, log=log, planner=dict(ends=getattr(pl36, "stats", {}).get("ends", {}), intents=[], counts=dict(mpc36_decisions=n36, route_executions=n38, route_plans=len(hyb), ik_checks=pl38.ik_checks, ik_fail=pl38.ik_fail), trace=hyb[:80]), prims=prims, cf=None)
        atomic_json(jsonable(rec), out_f)
        print(f"[eval38 {spec['name']}] {t['id']} {t['family']} {t.get('stratum')} fx={t.get('constraint')} ok={success} t={gate.t1} inv={bool(invalid)} eR={rec['eR_final']:.0f} ep={100 * rec['ep_final']:.1f}cm n={n_act} routes {n38}/{len(hyb)} prims={len(prims)} {rec['wall_s']:.0f}s", flush=True)
    finally:
        env.close()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", required=True); ap.add_argument("--ids", nargs="*", default=[]); ap.add_argument("--ids-file", default=None); ap.add_argument("--max-actions", type=int, default=600); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--out", default=None); a = ap.parse_args()
    ids = list(a.ids) + ([l.strip() for l in open(a.ids_file) if l.strip()] if a.ids_file else []); spec = dict(C38[a.ctrl], name=a.ctrl); out = Path(a.out or f"results/phase_3_8/eval/dev/{a.ctrl}"); out.mkdir(parents=True, exist_ok=True)
    if spec["mode"] == "eval36":
        s36 = dict(E36.C35[spec["ctrl36"]], name=a.ctrl); wm = None
        if s36.get("wm"):
            from opportunistic_play.models.wm28 import load_any
            wm = load_any(s36["wm"]); s36["wm_sha"] = hashlib.sha256(open(Path(s36["wm"]) / "ensemble.pt", "rb").read()).hexdigest()[:16]
        for i in ids:
            f = out / f"{i}.json"
            if not f.exists():
                E36.run(trial_for(i, spec), s36, wm, None, a.max_actions, a.seed, f)
        return
    from opportunistic_play.models.wm28 import load_any
    wm = load_any(spec["wm"]); spec["wm_sha"] = hashlib.sha256(open(Path(spec["wm"]) / "ensemble.pt", "rb").read()).hexdigest()[:16]; l2 = feat = None
    if spec.get("l2"):
        from opportunistic_play.phase38.macro38 import FeatWM, Macro38
        feat = FeatWM(spec.get("feat", "results/phase_3_6/models/w36_G"), "cpu"); l2 = Macro38.load(Path(spec.get("l2_root", "results/phase_3_8/models")) / f"l2_{spec['l2']}", feat, "cpu")
    if spec["mode"] == "hyb38":
        wm36 = wm if spec.get("wm36") in (None, spec["wm"]) else load_any(spec["wm36"]); spec["wm36_sha"] = hashlib.sha256(open(Path(spec.get("wm36") or spec["wm"]) / "ensemble.pt", "rb").read()).hexdigest()[:16]
        for i in ids:
            f = out / f"{i}.json"
            if not f.exists():
                run_hyb(trial_for(i, spec), spec, wm36, wm, l2, feat, a.max_actions, a.seed, f)
        return
    for i in ids:
        f = out / f"{i}.json"
        if f.exists():
            continue
        run38(trial_for(i, spec), spec, wm, l2, feat, a.max_actions, a.seed, f)


if __name__ == "__main__":
    main()
