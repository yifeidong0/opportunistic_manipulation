"""Phase 3.7 closed-loop evaluation (copy of scripts/v36/eval36.py with three additions, Phase 3.6 scripts untouched): controllers from
CONTROLLERS_37.json; `planner.mpc37` swaps the planner class to MPC37 (hierarchical L2 depth-2 cost on top of the frozen MPC36);
`cf` = inherited event-guarded contact-phase executor (Phase 2.3, simulated contact feedback, privileged contact normal) applied to every
commanded tick with a bounded re-acquire budget per primitive (cf.reacquire_cap ticks) and per episode (cf.episode_cap); records add cf counts
and macro-search statistics. Records -> results/phase_3_7/eval/<set>/<ctrl>/<id>.json. Trial sets are the frozen Phase 3.6 manifests.
  OPLAY_SPLIT=... PYTHONPATH=src OPLAY_DEVICE=cpu python scripts/v37/eval37.py --set smoke --ctrl hmlp37 --ids <ids>
Original header: Phase 3.6 closed-loop evaluation: fresh low-fixture tasks (MANIFEST_36_*), rigid attachment at a catalog grasp OR the bare closed gripper
(tool == "bare"), controllers from CONTROLLERS_36.json (policies wm / pddm / kpam). Derived from scripts/v35/eval35.py (same trial procedure,
success gate and record format) with: fixture-height acceptance check at every reset (bottom on the table, top <= 10 mm), world-model checkpoint
hash in every record, explicit filter counters (MPC36), extra record keys height_m / cond / task_id.
Records -> results/phase_3_6/eval/<set>/<ctrl>/<id>[__<cfg>].json (atomic; skip done).
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v36/eval36.py --ctrl ours36 --set core --ids <ids>
  ... --set deploy --ids <ids> --cfg 043_phillips_screwdriver:g0 | --cfg bare
Trial procedure: object start pose, tool mounted, 3 free ticks + settle, init check (tool must not touch object / fixture / table at the start:
otherwise status init_collision, counted), controller loop (<= --max-actions ticks, 0.1 s each), success = goal within 30 deg / 3 cm with 3 settled
ticks (Gate). Records (eval33 format + attachment="rigid", mount drift) -> results/phase_3_5/eval/<set>/<ctrl>/<id>[__<cfg>].json (atomic; skip done).
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v35/eval35.py --ctrl a1f --set core --ids <ids>          (task's own tool / reference grasp)
  ... --set selection --ids <ids> --cfg 043_phillips_screwdriver:g0      (selection suite: configuration given explicitly)"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v33")
import eval33 as E
from eval33 import atomic_json, invalid_start, Gate, GoalSpec, forces, object_spec, TB, R_to_wxyz, geodesic_deg, wxyz_to_R, PAIR_IDX, aggregate_pairs, label_modes, PhysicalToolGeometry, DT, MedianReflex, SafetyMonitor, robot_force, settle, make_planner
from opportunistic_play.phase35.env35 import make_rigid_env

D = Path("docs/cross_effector_wm_3_6"); C35 = json.load(open("docs/cross_effector_wm_3_7/CONTROLLERS_37.json")); CAT = json.load(open("docs/cross_effector_wm_3_5/CATALOG_35.json")); H_MAX = 0.010
SETS = {k: D / f"MANIFEST_36_{k}.json" for k in ("core", "smoke", "cross_dev", "cross_test", "deploy", "catalog", "factorial")}
DS_KEYS = ("cube_p", "cube_q", "cube_v", "cube_w", "tcp_p", "tcp_q", "tcp_v", "tcp_w", "tokens", "modes", "agg_J", "action", "tool_p", "tool_q", "tool_v", "tool_w", "T_GT"); DS_DIR = os.environ.get("P36_DS")


def load_set(name):
    M = json.loads(Path(SETS[name]).read_text())
    return {t["id"]: t for t in M["trials"]}


def rel(T_a, T_b):
    d = np.linalg.inv(np.asarray(T_a)) @ np.asarray(T_b); return 1000 * float(np.linalg.norm(d[:3, 3])), float(np.degrees(np.linalg.norm(R.from_matrix(d[:3, :3]).as_rotvec())))


def make_skill(spec, env, u, g, goal, obj, rng, t):
    if not spec.get("skill"):
        return None
    from opportunistic_play.phase35.tip35 import Tip35
    cfg = dict(spec.get("skill_cfg") or {}, grasp_id=t.get("grasp_id"))
    if cfg.get("prestage") == "drive":
        class Composite:
            def __init__(s_):
                s_.a = Tip35(env, u, g, goal, obj, rng, cfg=dict(cfg, drive_only=True, start_after=0, max_attempts=1, min_ticks_left=150), task=t); s_.b = Tip35(env, u, g, goal, obj, rng, cfg=dict(cfg, drive_only=False), task=t)
            def plan(s_, *a_):
                acts, src = s_.a.plan(*a_)
                return (acts, src) if acts is not None else s_.b.plan(*a_)
            def observe(s_, *a_):
                s_.a.observe(*a_); s_.b.observe(*a_)
            def mode_label(s_):
                return s_.a.mode_label() if s_.a.stage not in ("IDLE", "DONE") else s_.b.mode_label()
            def summary(s_):
                return dict(prestage=s_.a.summary(), fallback=s_.b.summary(), attempts=s_.a.attempts + s_.b.attempts, outcome=s_.b.outcome or s_.a.outcome, events=(s_.a.events + s_.b.events)[-60:], support=s_.a.support, pivot_kind=s_.b.pivot_kind or s_.a.pivot_kind)
        return Composite()
    return Tip35(env, u, g, goal, obj, rng, cfg=cfg, task=t)


def run(t, spec, wm, cfg_key, max_actions, seed, out_f):
    bare = (cfg_key == "bare") or (not cfg_key and t.get("tool") == "bare")
    if bare:
        tool = "bare"; gid = None; G = dict(family="bare", T_GT=np.eye(4).tolist(), width=0.0); TL = dict(collision="finger")
    else:
        tool = cfg_key.split(":")[0] if cfg_key else t["tool"]; tool = tool if tool.startswith("ycb:") else f"ycb:{tool}"; gid = cfg_key if cfg_key else t["grasp_id"]; gid = gid if gid in CAT["grasps"] else f"{tool[4:]}:{gid.split(':')[-1]}"
        G = CAT["grasps"][gid]; TL = CAT["tools"][tool]
    T_GT = np.asarray(G["T_GT"], float); split = json.loads(TB.read_text()); boxes = t.get("boxes") or None
    for b in (boxes or []):
        assert abs(b["center"][2] - b["half"][2]) < 1e-4 and 0 < b["center"][2] + b["half"][2] <= H_MAX + 1e-4, f"fixture height out of band: {b}"
    fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None
    base = dict(id=t["id"], pair_id=t.get("pair_id", t["id"]), attachment="rigid", asset=t["asset"], tool=tool, family=t["family"], stratum=t.get("stratum"), grasp_id=gid, grasp_split=t.get("grasp_split", "catalog"), grasp_family=G["family"], n_fix=t["n_fix"], seed=seed, ctrl=spec["name"],
                cfg=cfg_key, tool_hist=t.get("tool_hist"), constraint=t.get("constraint"), family_stratum=[t["family"], t.get("stratum")], fixtures=boxes, checkpoint=spec.get("wm"), checkpoint_sha=spec.get("wm_sha"), catalog_sha=CAT["sha256"], T_GT_declared=T_GT.round(6).tolist(), source=t.get("source"), attachment_version=("bare_closed_gripper" if bare else "rigid_v2_inertia_floor_1e-3"),
                height_m=float(t.get("height_m", 0.0)), cond=t.get("cond"), task_id=t.get("task_id", t.get("pair_id")), policy=spec.get("policy"))
    RD = os.environ.get("P36_RENDER"); cam = [[0.75, -0.85, 0.55], [-0.05, -0.1, 0.06]] if RD else None
    if bare:
        from opportunistic_play.phase36.bare36 import make_bare_env
        env = make_bare_env(object_spec=object_spec(split, t["asset"]), fixtures=fx, render=bool(RD), render_size=(960, 720), cam=cam)
    else:
        env = make_rigid_env(tool, T_GT, grasp_width=G["width"], tool_collision=TL["collision"], object_spec=object_spec(split, t["asset"]), fixtures=fx, render=bool(RD), render_size=(960, 720), cam=cam)
    u = env.unwrapped; t_wall = time.time()
    for fg in (u.fixture_geometry() if (fx and hasattr(u, "fixture_geometry")) else []) or []:
        c_, h_ = np.asarray(fg["center"], float), np.asarray(fg["half"], float); assert abs(c_[2] - h_[2]) < 1e-4 and c_[2] + h_[2] <= H_MAX + 1e-4, f"scene fixture out of band {fg}"
    def snap(k):
        if RD:
            try:
                import imageio; fr = env.render(); fr = fr[0] if hasattr(fr, "shape") and fr.ndim == 4 else fr; fr = fr.cpu().numpy() if hasattr(fr, "cpu") else np.asarray(fr); Path(RD).mkdir(parents=True, exist_ok=True); imageio.imwrite(f"{RD}/{t['id'][:40]}_{k:04d}.png", fr[..., :3].astype(np.uint8))
            except Exception as e:
                print("render failed", repr(e)[:120], flush=True)
    try:
        q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(t["entry_k"]) + 31 * seed)
        for _ in range(3):
            u.step(torch.zeros(1, 7))
        tc = u.tool_contacts() if hasattr(u, "tool_contacts") else []; init_touch = sorted({c["role"] for c in tc if c["role"] in ("cube", "table", "fixture", "hand", "finger", "nest")})
        if init_touch:
            atomic_json(dict(base, invalid_start=True, init_status="init_collision", init_touch=init_touch, success=False, success_task=False, reason="init_collision", n_actions=0, wall_s=time.time() - t_wall), out_f); print(f"[eval37 {spec['name']}] {t['id']} {cfg_key or ''} init collision {init_touch}", flush=True); return
        settled, n_settle = settle(env, u); m = u.measure(); S0 = u.get_state_dict()
        if bare:
            from opportunistic_play.phase36.bare36 import BareGeometry
            g = BareGeometry("bare", u.tool_info, m["T_GT"], working=(0.0, 0.3))
        else:
            g = PhysicalToolGeometry(tool, u.tool_info, m["T_GT"], working=(0.0, 0.3))
        obj = u.obj; Rs = wxyz_to_R(m["q"]); com_b = np.asarray(obj.hull.center_mass, float); com = lambda m_: np.asarray(m_["p"], float) + wxyz_to_R(m_["q"]).apply(com_b)
        c0 = com(m); R_goal = R.from_quat(t["q_goal_xyzw"]) if t.get("q_goal_xyzw") is not None else None; p_goal = np.asarray(t["p_goal_xy"], float) if t.get("p_goal_xy") is not None else None
        tol = {k: float(t[k]) for k in ("tol_deg", "tol_m", "tol2_deg", "tol2_m") if t.get(k) is not None}; goal = GoalSpec(p=p_goal, R=R_goal, **tol); eR0, ep0 = goal.errors(c0, Rs)
        plcfg = dict(spec["planner"], mpc210=True, fixture_set=True); rng = np.random.default_rng(int.from_bytes(t["id"].encode(), "little") % (2 ** 31) + seed)
        if wm is not None:
            wm.set_object(obj); wm.ensure_effector(tool); wm.freeze_rel = bool(spec.get("freeze_rel", True))
        if spec["policy"] == "pddm":
            from opportunistic_play.planning.pddm36 import make_pddm36
            pl = make_pddm36(env, u, g, obj, tool, wm, plcfg, rng)
        elif spec["policy"] == "kpam":
            from opportunistic_play.planning.kpam36 import KPAM36
            pl = KPAM36(env, u, g, obj, cfg=plcfg)
        else:
            pl = make_planner(spec["policy"], env, u, g, obj, tool, wm, None, plcfg, rng=rng, mask=False, record=False, pom=None)
        if spec.get("planner", {}).get("mpc37"):
            from opportunistic_play.planning.mpc37 import MPC37
            pl.__class__ = MPC37
        pl.tool_name = tool; pl.set_goal(goal); pl.cf = None; pl.traj = None; pl.reset()
        cf = None; cf_ticks = 0; cf_ep = 0; cf_counts = {}
        if spec.get("cf"):
            from opportunistic_play.planning.contact_executor import ContactPhaseExecutor
            cf = ContactPhaseExecutor(obj, mode=spec["cf"].get("mode", "privileged"), cfg=spec["cf"].get("cfg"))
        if spec.get("gen_cfg") and getattr(pl, "gen", None) is not None:
            pl.gen.cfg.update(spec["gen_cfg"])
        skill = make_skill(spec, env, u, g, goal, obj, np.random.default_rng(int.from_bytes(t["id"].encode(), "little") % (2 ** 31) + 7919 + seed), dict(t, grasp_id=gid, tool=tool))
        safety = SafetyMonitor(); safety.reset(); agg = aggregate_pairs(m); modes, _ = label_modes(None, agg, m["w"], DT); prev = agg; reflex = MedianReflex(); gate = Gate(goal); R_plan = R_goal if R_goal is not None else Rs
        T_ref = np.asarray(m["T_GT"]); log = dict(q=[m["q"].round(5).tolist()], p=[m["p"].round(5).tolist()], com=[c0.round(5).tolist()], tcp=[m["tcp_p"].round(5).tolist()], tcpq=[m["tcp_q"].round(5).tolist()], qpos=[m["qpos"].round(5).tolist()], tool_p=[m["tool_p"].round(5).tolist()], tool_q=[m["tool_q"].round(5).tolist()],
                   eR=[round(eR0, 2)], ep=[round(ep0, 4)], F=[forces(m)], Ff=[0.0], slip=[0.0], retained=[True], dec=[], reflex=[], mode=[], skill=[])
        ds = {k: [] for k in DS_KEYS} if DS_DIR else None
        def ds_add(m_, agg_, modes_):
            if ds is None:
                return
            from opportunistic_play.contacts.extract import contact_tokens
            for k_, x_ in (("cube_p", m_["p"]), ("cube_q", m_["q"]), ("cube_v", m_["v"]), ("cube_w", m_["w"]), ("tcp_p", m_["tcp_p"]), ("tcp_q", m_["tcp_q"]), ("tcp_v", m_["tcp_v"]), ("tcp_w", m_["tcp_w"]), ("tool_p", m_["tool_p"]), ("tool_q", m_["tool_q"]), ("tool_v", m_["tool_v"]), ("tool_w", m_["tool_w"])):
                ds[k_].append(np.asarray(x_, np.float32))
            ds["tokens"].append(contact_tokens(agg_, modes_)); ds["modes"].append(modes_); ds["agg_J"].append(agg_["J"]); ds["T_GT"].append(np.asarray(m_["T_GT"], np.float32).reshape(16))
        ds_add(m, agg, modes)
        n_act = 0; cur_sub = None; first_contact = None; drifted = False; p_start = np.asarray(m["p"], float).copy(); reason = None; peak_f = 0.0; plan_time = []; contact_ticks = env_ticks = 0; drift_max = (0.0, 0.0); skill_ticks = 0; skill_events = []
        stg = spec.get("stage"); st_phase = None; st_switches = 0; goal_A = None
        if stg and goal.mask_R and goal.mask_p:
            goal_A = GoalSpec(p=None, R=R_goal, **tol) if stg.get("order", "R") == "R" else GoalSpec(p=p_goal, R=None, **tol); st_phase = "A"; pl.set_goal(goal_A); log["dec"].append([0, 0, "stage:A", 0.0])
            if stg.get("keep") and stg.get("order", "R") == "R":
                pl.p_keep = (p_goal.copy(), max(float(stg.get("keep_min", 0.06)), float(stg["keep"]) * ep0))
        goal_cur = lambda: goal if st_phase in (None, "B") else goal_A
        goal_B = GoalSpec(p=p_goal, R=None, **tol) if goal_A is not None else None

        def set_stage(ph):
            """Hand the planner the goal of stage ph ('A', 'B' or None = unstaged) and the stage's cost overrides (stage keys b_mode / b_dpm)."""
            if ph == "B" and stg.get("b_mode") == "p_keepR":
                pl.set_goal(goal_B); pl.R_keep = (R_goal.as_matrix(), float(stg.get("keepR_deg", 15.0)))
            else:
                pl.set_goal(goal_cur()); pl.R_keep = None
            if ph == "B" and stg.get("b_dpm"):
                pl.dpm = float(stg["b_dpm"])
        while n_act < max_actions:
            t0 = time.time(); acts = None; src = None
            if skill is not None:
                acts, src = skill.plan(m, agg, modes, n_act, max_actions)
                if acts is None and isinstance(src, tuple) and src[0] == "subgoal":          # two-stage mode planning: the MPC pursues a yaw subgoal (fall direction toward the fixture)
                    R_sub = src[1]
                    if R_sub is not None and cur_sub is None:
                        pl.set_goal(GoalSpec(p=None, R=R_sub, **tol)); pl.intent = None; cur_sub = R_sub; log["dec"].append([n_act, 0, "subgoal:align", 0.0])
                    elif R_sub is None and cur_sub is not None:
                        set_stage(st_phase); pl.intent = None; cur_sub = None; log["dec"].append([n_act, 0, "subgoal:restore", 0.0])
                    src = None
            if acts is None and st_phase is not None and cur_sub is None:
                eR_, ep_ = goal.errors(com(m), wxyz_to_R(m["q"])); part = eR_ / goal.tol_deg if stg.get("order", "R") == "R" else ep_ / goal.tol_m
                if st_phase == "A" and part <= float(stg.get("enter", 0.8)):
                    st_phase = "B"; st_switches += 1; set_stage("B"); pl.intent = None; pl.p_keep = None; log["dec"].append([n_act, 0, "stage:B", round(part, 3)])
                elif st_phase == "B" and part > float(stg.get("exit", 1.5)):
                    st_phase = "A"; st_switches += 1; set_stage("A"); pl.intent = None; log["dec"].append([n_act, 0, "stage:A", round(part, 3)])
                    if stg.get("keep") and stg.get("order", "R") == "R":
                        pl.p_keep = (p_goal.copy(), max(float(stg.get("keep_min", 0.06)), float(stg["keep"]) * ep0))
            if acts is None:
                acts, info = pl.plan(m, agg, modes, (cur_sub if cur_sub is not None else R_plan), (wm.ensure_effector(tool) if wm is not None else 0)); src = "mpc"
            else:
                if cur_sub is not None:
                    set_stage(st_phase); cur_sub = None
                pl.intent = None; skill_ticks += len(acts)
            plan_time.append(time.time() - t0)
            if cf is not None and src == "mpc":
                cf.reset(); cf_ticks = 0
            if src == "mpc" and pl.intent is not None and (not log["dec"] or log["dec"][-1][1] != id(pl.intent)):
                log["dec"].append([n_act, id(pl.intent), pl.intent["meta"].get("source"), round(float(pl.intent.get("J", 0.0)), 3)])
            for a in acts:
                a2 = reflex(a, m)
                if cf is not None:
                    a3 = cf.filter(a2, m, agg)
                    if cf.phase == "reacquire":
                        cf_ticks += 1; cf_ep += 1
                    if cf.phase == "reacquire" and (cf_ticks > int(spec["cf"].get("reacquire_cap", 40)) or cf_ep > int(spec["cf"].get("episode_cap", 200))):
                        a3 = a2; cf_counts["exhausted"] = cf_counts.get("exhausted", 0) + 1
                    if not np.allclose(a3, a2):
                        cf_counts["modified"] = cf_counts.get("modified", 0) + 1
                    cf_counts[cf.phase] = cf_counts.get(cf.phase, 0) + 1; a2 = a3
                if a2 is not a:
                    log["reflex"].append(n_act)
                env.step(torch.as_tensor(np.asarray(a2, np.float32))[None]); n_act += 1
                if RD and n_act % int(os.environ.get("P36_RENDER_EVERY", "10")) == 0:
                    snap(n_act)
                m = u.measure(); agg = aggregate_pairs(m); modes, _ = label_modes(prev, agg, m["w"], DT); prev = agg
                if ds is not None:
                    ds["action"].append(np.asarray(a2, np.float32)); ds_add(m, agg, modes)
                Rc = wxyz_to_R(m["q"]); cc = com(m); eR, ep = goal.errors(cc, Rc); mm, dg = rel(T_ref, m["T_GT"]); drift_max = (max(drift_max[0], mm), max(drift_max[1], dg))
                for k, v in (("q", m["q"]), ("p", m["p"]), ("com", cc), ("tcp", m["tcp_p"]), ("tcpq", m["tcp_q"]), ("qpos", m["qpos"]), ("tool_p", m["tool_p"]), ("tool_q", m["tool_q"])):
                    log[k].append(np.asarray(v).round(5).tolist())
                log["eR"].append(round(eR, 2)); log["ep"].append(round(ep, 4)); log["F"].append(forces(m)); log["Ff"].append(0.0); log["slip"].append(round(mm, 2)); log["retained"].append(True); log["skill"].append(src if src != "mpc" else None)
                if skill is not None:
                    skill.observe(m, agg, modes, n_act)
                    log["mode"].append(skill.mode_label())
                touch = any(c["pair"] == "robot" for c in m["contacts"])
                if first_contact is None and not touch and (np.linalg.norm(np.asarray(m["p"]) - p_start) > 0.015 or geodesic_deg(Rc, Rs) > 8.0):
                    drifted = True
                if first_contact is None and touch:
                    first_contact = n_act
                contact_ticks += int(bool(agg["active"][PAIR_IDX["robot"]])); env_ticks += int(bool(agg["active"][PAIR_IDX["step"]])); peak_f = max(peak_f, robot_force(m))
                gate.update(n_act, cc, Rc, m, first_contact is not None); reason = safety.check(m)
                if reason or n_act >= max_actions or gate.t1 is not None:
                    break
            if reason or gate.t1 is not None:
                break
        if ds is not None and len(ds["action"]) >= 8:
            d_ = Path(DS_DIR) / (t["id"] + ("__" + cfg_key.replace(":", "-") if cfg_key else "")) / "x" / "ds"; d_.mkdir(parents=True, exist_ok=True); arrs = {k: np.asarray(v) for k, v in ds.items()}; arrs["action"] = arrs["action"].reshape(-1, 7)
            tmp = d_ / "sc_00000.tmp.npz"; np.savez_compressed(tmp, **arrs); os.replace(tmp, d_ / "sc_00000.npz")
            atomic_json(dict(manifest=dict(object_spec=object_spec(split, t["asset"]), source="phase36 on-policy", ctrl=spec["name"], trial=t["id"]), episodes=[dict(file="sc_00000.npz", key=0, effector_id=tool, n_ticks=int(len(arrs["action"])), fixtures=boxes, scene=0, grasp_id=gid)], status="COMPLETE"), d_ / "index.json")
        st = getattr(pl, "stats", {}) or {}; pstats = dict(ends=st.get("ends", {}), intents=[list(x) for x in st.get("log", [])][:200], counts={k: v for k, v in st.items() if isinstance(v, (int, float))}, skill=(skill.summary() if skill is not None else None))
        success_task = gate.t1 is not None; success = bool(success_task); eRa, epa = np.array(log["eR"]), np.array(log["ep"]); invalid = invalid_start(True, drifted, goal.mask_R, eR0, goal.mask_p, ep0)
        rec = dict(base, init_status="ok", settled=bool(settled), drifted=drifted, invalid_start=bool(invalid), eR0=eR0, ep0=ep0, success=success, success_task=success_task, success_strict=bool(gate.t2 is not None and success), t_success=gate.t1, eR_final=float(eRa[-1]), ep_final=float(epa[-1]),
                   best=float((eRa * goal.mask_R + goal.deg_per_m * epa * goal.mask_p).min()), n_actions=n_act, reason=reason, drop_tick=None, retained_end=True, slip_max_mm=round(drift_max[0], 2), slip_max_deg=round(drift_max[1], 2), mount_drift_mm=round(drift_max[0], 2), mount_drift_deg=round(drift_max[1], 2),
                   mount_drift_flag=bool(drift_max[0] > 2.0 or drift_max[1] > 2.0), T_GT_start=np.asarray(T_ref).round(5).tolist(), T_GT_end=np.asarray(m["T_GT"]).round(5).tolist(), first_contact=first_contact, contact_ticks=contact_ticks, env_ticks=env_ticks, peak_force=peak_f, n_reflex=len(log["reflex"]),
                   plan_ms=float(1000 * np.mean(plan_time)) if plan_time else 0.0, n_decisions=getattr(pl, "n_decisions", None), q_goal=(R_to_wxyz(R_goal).tolist() if R_goal is not None else None), p_goal=(p_goal.tolist() if p_goal is not None else None), skill_ticks=skill_ticks, stage_final=st_phase, stage_switches=st_switches, wall_s=time.time() - t_wall, log=log, planner=pstats)
        rec.update(cf=cf_counts if cf is not None else None, cf_reacquire_ticks=cf_ep, macro_trace=getattr(pl, "_macro_trace", None)); atomic_json(rec, out_f)
        print(f"[eval37 {spec['name']}] {t['id']} {cfg_key or ''} {t['family']} {t.get('stratum')} fx={t.get('constraint')} ok={success} t={gate.t1} inv={bool(invalid)} eR={rec['eR_final']:.0f} ep={100 * rec['ep_final']:.1f}cm n={n_act} drift={drift_max[0]:.1f}mm/{drift_max[1]:.1f}deg skill={skill_ticks} {rec['wall_s']:.0f}s", flush=True)
    finally:
        env.close()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="smoke", choices=sorted(SETS)); ap.add_argument("--ctrl", required=True); ap.add_argument("--ids", nargs="+", required=True); ap.add_argument("--cfg", default=None, help="selection suite: <asset>:g<k>")
    ap.add_argument("--max-actions", type=int, default=600); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--out", default=None); a = ap.parse_args()
    T = load_set(a.set); spec = dict(C35[a.ctrl], name=a.ctrl); wm = None
    if spec.get("wm"):
        from opportunistic_play.models.wm28 import load_any
        import hashlib
        wm = load_any(spec["wm"]); spec["wm_sha"] = hashlib.sha256(open(Path(spec["wm"]) / "ensemble.pt", "rb").read()).hexdigest()[:16]
        if spec.get("wm_sha_expected"):
            assert spec["wm_sha"] == spec["wm_sha_expected"], f"checkpoint hash mismatch {spec['wm_sha']} != {spec['wm_sha_expected']}"
    out = Path(a.out or f"results/phase_3_7/eval/{a.set}/{a.ctrl}"); out.mkdir(parents=True, exist_ok=True)
    for i in a.ids:
        f = out / (f"{i}__{a.cfg.replace(':', '-')}.json" if a.cfg else f"{i}.json")
        if f.exists():
            continue
        run(T[i], spec, wm, a.cfg, a.max_actions, a.seed, f)


if __name__ == "__main__":
    main()
