"""Phase 3.3 closed-loop evaluation, PHYSICAL grasp only (the frozen-tool branch is gone). Same trial procedure as scripts/v32/eval32.py
(one physical acquisition of the requested grasp, transport, settle, saved post-transport state, controller, success = 30 deg / 3 cm with 3 settled
ticks AND tool retained) with: controllers from docs/cross_effector_wm_3_3/CONTROLLERS_33.json; trials from the Phase 3.2 manifest (benchmark) or
the Phase 3.3 dev set; the planner's per-intention log (source, end reason, ticks, goal error at start / end) and option events saved in the record;
an optional measured slip guard (slip_guard: in-hand slip of the realized grasp faster than sg_mm per sg_ticks while touching -> back off, re-plan).
Records -> results/phase_3_3/eval/<set>/<ctrl>/<trial>.json (atomic; existing records are skipped).
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v33/eval33.py --ctrl w32 --set dev --ids <trial ids>"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
from opportunistic_play.bench210.eval210 import atomic_json, invalid_start, Gate, GoalSpec, forces, object_spec, TB
from opportunistic_play.common import R_to_wxyz, geodesic_deg, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX, aggregate_pairs, label_modes
from opportunistic_play.envs.physical_tool import make_phys_env, PhysicalToolGeometry
PhysicalToolGeometry.DEFAULT_TIP_RULE = "far_end"                                   # Phase 3.2: the exposed end of the realized grasp is the working part
from opportunistic_play.envs.robot_controller import DT, MedianReflex, SafetyMonitor, robot_force
from opportunistic_play.planning.eval28 import settle
from opportunistic_play.planning.mpc28 import make_planner

D = Path("docs/cross_effector_wm_3_2"); D3 = Path("docs/cross_effector_wm_3_3"); C31 = json.load(open(D3 / "CONTROLLERS_33.json")); BANK = json.load(open(D / "GRASP_SPLIT_32.json"))
SETS = dict(bench=D / "MANIFEST_32.json", dev=D3 / "DEVSET_33.json", prac=D3 / "PRACTICE_33.json", devface=D3 / "DEVFACE_33.json", bench01=D3 / "BENCH01_33.json")
DS_KEYS = ("cube_p", "cube_q", "cube_v", "cube_w", "tcp_p", "tcp_q", "tcp_v", "tcp_w", "tokens", "modes", "agg_J", "action", "tool_p", "tool_q", "tool_v", "tool_w", "T_GT", "retained", "jaw_cmd"); DS_DIR = os.environ.get("P33_DS")


def rel(T_a, T_b):
    d = np.linalg.inv(np.asarray(T_a)) @ np.asarray(T_b); return 1000 * float(np.linalg.norm(d[:3, 3])), float(np.degrees(np.linalg.norm(R.from_matrix(d[:3, :3]).as_rotvec())))


def run_branch(env, u, t, spec, wm, g, attachment, S0, acq, max_actions, seed):
    """One controller branch from the saved post-lift state. Returns the record."""
    u.set_state_dict(S0); u.agent.controller.reset(); u.jaw_cmd = 1.0
    if attachment == "frozen":
        T_frz = u.freeze_tool()
        for _ in range(3):
            u.step(torch.zeros(1, 7))
    m = u.measure(); g.update(m["T_GT"]); obj = u.obj; Rs = wxyz_to_R(m["q"]); com_b = np.asarray(obj.hull.center_mass, float); com = lambda m_: np.asarray(m_["p"], float) + wxyz_to_R(m_["q"]).apply(com_b)
    c0 = com(m); R_goal = R.from_quat(t["q_goal_xyzw"]) if t.get("q_goal_xyzw") is not None else None; p_goal = np.asarray(t["p_goal_xy"], float) if t.get("p_goal_xy") is not None else None
    tol = {k: float(t[k]) for k in ("tol_deg", "tol_m", "tol2_deg", "tol2_m") if t.get(k) is not None}; goal = GoalSpec(p=p_goal, R=R_goal, **tol); eR0, ep0 = goal.errors(c0, Rs)
    plcfg = dict(spec["planner"], mpc210=True, fixture_set=True); rng = np.random.default_rng(int.from_bytes(t["id"].encode(), "little") % (2 ** 31) + seed)
    if wm is not None:
        wm.set_object(obj); wm.ensure_effector(t["tool"]); wm.freeze_rel = bool(spec.get("freeze_rel", False))
    pl = make_planner(spec["policy"], env, u, g, obj, t["tool"], wm, None, plcfg, rng=rng, mask=False, record=bool(os.environ.get("P33_TRACE")), pom=None); pl.tool_name = t["tool"]; pl.set_goal(goal); pl.cf = None; pl.traj = None; pl.reset()
    if spec.get("gen_cfg"):
        pl.gen.cfg.update(spec["gen_cfg"])
    w_slip = float(spec.get("w_slip", 0.0))
    if w_slip > 0 and wm is not None and hasattr(wm, "rollout_core"):                 # declared retention-risk term: predicted relative-pose drift over the horizon, z-normalised like the other cost terms
        orig_rc = wm.rollout_core; last = {}
        def rc(*a_, **k_):
            ro = orig_rc(*a_, **k_); last["slip"] = ro.get("tool_slip"); return ro
        wm.rollout_core = rc; orig_wc = pl._wm_cost
        def wc(cands, m_, A_, Rg_, th_, c_):
            J = orig_wc(cands, m_, A_, Rg_, th_, c_); s_ = last.get("slip")
            if s_ is not None and len(s_) == len(J):
                r_ = np.asarray(s_).mean(1) / 0.005; r_ = (r_ - r_.mean()) / max(float(r_.std()), 1e-6); J = J + w_slip * r_
            return J
        pl._wm_cost = wc
    safety = SafetyMonitor(); safety.reset(); agg = aggregate_pairs(m); modes, _ = label_modes(None, agg, m["w"], DT); prev = agg; reflex = MedianReflex(); gate = Gate(goal); R_plan = R_goal if R_goal is not None else Rs
    T_ref = np.asarray(m["T_GT"]); log = dict(q=[m["q"].round(5).tolist()], p=[m["p"].round(5).tolist()], com=[c0.round(5).tolist()], tcp=[m["tcp_p"].round(5).tolist()], tcpq=[m["tcp_q"].round(5).tolist()], qpos=[m["qpos"].round(5).tolist()], tool_p=[m["tool_p"].round(5).tolist()], tool_q=[m["tool_q"].round(5).tolist()], eR=[round(eR0, 2)], ep=[round(ep0, 4)], F=[forces(m)], Ff=[round(m["acc"].get("finger|tool", {}).get("F_mean", 0.0), 2)], slip=[0.0], retained=[bool(m["retained"])], dec=[], reflex=[])
    sg_on = bool(spec.get("slip_guard", False)); sg_mm = float(spec.get("sg_mm", 3.0)); sg_deg = float(spec.get("sg_deg", 4.0)); sg_n = int(spec.get("sg_ticks", 5)); sg_hist = []; sg_cool = 0; sg_events = []; sg_back = 0
    ds = {k: [] for k in DS_KEYS} if DS_DIR else None
    def ds_add(m_, agg_, modes_):
        if ds is None:
            return
        from opportunistic_play.contacts.extract import contact_tokens
        for k_, x_ in (("cube_p", m_["p"]), ("cube_q", m_["q"]), ("cube_v", m_["v"]), ("cube_w", m_["w"]), ("tcp_p", m_["tcp_p"]), ("tcp_q", m_["tcp_q"]), ("tcp_v", m_["tcp_v"]), ("tcp_w", m_["tcp_w"]), ("tool_p", m_["tool_p"]), ("tool_q", m_["tool_q"]), ("tool_v", m_["tool_v"]), ("tool_w", m_["tool_w"])):
            ds[k_].append(np.asarray(x_, np.float32))
        ds["tokens"].append(contact_tokens(agg_, modes_)); ds["modes"].append(modes_); ds["agg_J"].append(agg_["J"]); ds["T_GT"].append(np.asarray(m_["T_GT"], np.float32).reshape(16)); ds["retained"].append(float(m_["retained"])); ds["jaw_cmd"].append(float(u.jaw_cmd))
    ds_add(m, agg, modes)
    n_act = 0; first_contact = None; drifted = False; p_start = np.asarray(m["p"], float).copy(); reason = None; peak_f = 0.0; plan_time = []; contact_ticks = env_ticks = finger_cube = 0; slip_max = (0.0, 0.0); drop_tick = None; t_wall = time.time()
    while n_act < max_actions:
        t0 = time.time(); g.update(m["T_GT"]); acts, info = pl.plan(m, agg, modes, R_plan, (wm.ensure_effector(t["tool"]) if wm is not None else 0)); plan_time.append(time.time() - t0)
        if pl.intent is not None and (not log["dec"] or log["dec"][-1][1] != id(pl.intent)):
            log["dec"].append([n_act, id(pl.intent), pl.intent["meta"].get("source"), round(float(pl.intent.get("J", 0.0)), 3)])
        for a in acts:
            a2 = reflex(a, m)
            if sg_back > 0:
                d_ = np.asarray(m["tcp_p"], float) - np.asarray(m["p"], float); n_ = float(np.linalg.norm(d_)); a2 = np.array(a2, np.float32); a2[:3] = np.clip(d_ / max(n_, 1e-6) * 0.3, -1, 1) if n_ > 1e-6 else 0.0; a2[3:6] = 0.0; sg_back -= 1
            if a2 is not a:
                log["reflex"].append(n_act)
            env.step(torch.as_tensor(np.asarray(a2, np.float32))[None]); n_act += 1
            m = u.measure(); agg = aggregate_pairs(m); modes, _ = label_modes(prev, agg, m["w"], DT); prev = agg
            if ds is not None:
                ds["action"].append(np.asarray(a2, np.float32)); ds_add(m, agg, modes)
            Rc = wxyz_to_R(m["q"]); cc = com(m); eR, ep = goal.errors(cc, Rc); mm, dg = rel(T_ref, m["T_GT"]); slip_max = (max(slip_max[0], mm), max(slip_max[1], dg))
            for k, v in (("q", m["q"]), ("p", m["p"]), ("com", cc), ("tcp", m["tcp_p"]), ("tcpq", m["tcp_q"]), ("qpos", m["qpos"]), ("tool_p", m["tool_p"]), ("tool_q", m["tool_q"])):
                log[k].append(np.asarray(v).round(5).tolist())
            log["eR"].append(round(eR, 2)); log["ep"].append(round(ep, 4)); log["F"].append(forces(m)); log["Ff"].append(round(m["acc"].get("finger|tool", {}).get("F_mean", 0.0), 2)); log["slip"].append(round(mm, 2)); log["retained"].append(bool(m["retained"]))
            touch = any(c["pair"] == "robot" for c in m["contacts"])
            if sg_on:
                sg_hist = (sg_hist + [np.asarray(m["T_GT"], float)])[-(sg_n + 1):]; sg_cool = max(0, sg_cool - 1)
                if touch and sg_cool == 0 and len(sg_hist) > sg_n:
                    dm, dd = rel(sg_hist[0], sg_hist[-1])
                    if dm > sg_mm or dd > sg_deg:
                        sg_events.append([n_act, round(dm, 2), round(dd, 2)]); sg_cool = 20; sg_back = 3; pl.intent = None
            finger_cube += int(any(c["pair"] == "robot" and c["link"] != "tool" for c in m["contacts"]))
            if first_contact is None and not touch and (np.linalg.norm(np.asarray(m["p"]) - p_start) > 0.015 or geodesic_deg(Rc, Rs) > 8.0):
                drifted = True
            if first_contact is None and touch:
                first_contact = n_act
            contact_ticks += int(bool(agg["active"][PAIR_IDX["robot"]])); env_ticks += int(bool(agg["active"][PAIR_IDX["step"]])); peak_f = max(peak_f, robot_force(m))
            gate.update(n_act, cc, Rc, m, first_contact is not None); reason = safety.check(m)
            if attachment == "physical" and not m["retained"] and drop_tick is None:
                drop_tick = n_act; reason = reason or "drop"
            if reason or n_act >= max_actions or gate.t1 is not None:
                break
        if reason or gate.t1 is not None:
            break
    if ds is not None and len(ds["action"]) >= 8:
        d_ = Path(DS_DIR) / t["id"] / "x" / "ds"; d_.mkdir(parents=True, exist_ok=True); arrs = {k: np.asarray(v) for k, v in ds.items()}; arrs["action"] = arrs["action"].reshape(-1, 7)
        tmp = d_ / "sc_00000.tmp.npz"; np.savez_compressed(tmp, **arrs); os.replace(tmp, d_ / "sc_00000.npz")
        atomic_json(dict(manifest=dict(object_spec=object_spec(json.loads(TB.read_text()), t["asset"]), source="phase33 on-policy MPC", ctrl=spec["name"], trial=t["id"]), episodes=[dict(file="sc_00000.npz", effector_id=t["tool"], n_ticks=int(len(arrs["action"])), fixtures=t.get("boxes"), scene=0, grasp_id=t["grasp_id"])], status="COMPLETE"), d_ / "index.json")
    st = getattr(pl, "stats", {}) or {}; pstats = dict(ends=st.get("ends", {}), intents=[list(x) for x in st.get("log", [])][:200], counts={k: v for k, v in st.items() if isinstance(v, (int, float))}, slip_guard=sg_events)
    if os.environ.get("P33_TRACE"):                                           # diagnostic: predicted goal-error curve of the chosen proposal vs the measured error at the intention's end
        tr_ = []
        for d_ in getattr(pl, "trace", []):
            vz = d_.get("viz") or {}; k_ = d_.get("k"); tp_ = (vz.get("th_pred") or [None] * (k_ + 1 if isinstance(k_, int) else 1))
            cur = tp_[k_] if isinstance(k_, int) and k_ < len(tp_) else None; src_ = (vz.get("source") or [None] * 99)[k_] if isinstance(k_, int) else None
            alls = [[round(float(min(x)), 1), round(float(x[-1]), 1)] for x in (vz.get("th_pred") or []) if x]
            tr_.append(dict(tick=d_.get("tick"), th_now=round(float(d_.get("th_now", 0.0)), 1), src=src_, pred=(cur[::5] if cur else None), end=d_.get("end"), th_end=d_.get("th_end"), tick_end=d_.get("tick_end"), cand=alls))
        pstats["trace"] = tr_
    retained_end = bool(m["retained"]) if attachment == "physical" else True; success_task = gate.t1 is not None; success = bool(success_task and retained_end and drop_tick is None)
    eRa, epa = np.array(log["eR"]), np.array(log["ep"]); invalid = invalid_start(True, drifted, goal.mask_R, eR0, goal.mask_p, ep0)
    return dict(id=t["id"], pair_id=t["pair_id"], attachment=attachment, asset=t["asset"], tool=t["tool"], family=t["family"], stratum=t.get("stratum"), grasp_id=t["grasp_id"], grasp_split=t["grasp_split"], n_fix=t["n_fix"], seed=seed, ctrl=spec["name"],
                acquisition=acq, drifted=drifted, invalid_start=bool(invalid), eR0=eR0, ep0=ep0, success=success, success_task=success_task, success_strict=bool(gate.t2 is not None and success), t_success=gate.t1, eR_final=float(eRa[-1]), ep_final=float(epa[-1]), best=float((eRa * goal.mask_R + goal.deg_per_m * epa * goal.mask_p).min()),
                n_actions=n_act, reason=reason, drop_tick=drop_tick, retained_end=retained_end, slip_max_mm=round(slip_max[0], 2), slip_max_deg=round(slip_max[1], 2), T_GT_start=np.asarray(T_ref).round(5).tolist(), T_GT_end=np.asarray(m["T_GT"]).round(5).tolist(), finger_cube_ticks=finger_cube,
                first_contact=first_contact, contact_ticks=contact_ticks, env_ticks=env_ticks, peak_force=peak_f, n_reflex=len(log["reflex"]), plan_ms=float(1000 * np.mean(plan_time)) if plan_time else 0.0, n_decisions=getattr(pl, "n_decisions", None), q_goal=(R_to_wxyz(R_goal).tolist() if R_goal is not None else None), p_goal=(p_goal.tolist() if p_goal is not None else None),
                wall_s=time.time() - t_wall, log=log, checkpoint=spec.get("wm"), bank_sha=BANK.get("sha256"), fixtures=t.get("boxes"), planner=pstats, family_stratum=[t["family"], t.get("stratum")], constraint=t.get("constraint"), grasp_family=t.get("grasp_family"))


def run_pair(t, spec, wm, attachments, max_actions, seed, out):
    split = json.loads(TB.read_text()); boxes = t.get("boxes") or None; fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None
    gsp = BANK["grasps"][t["grasp_id"]]; env = make_phys_env(t["tool"], tool_collision=BANK["tools"][t["tool"]]["collision"], object_spec=object_spec(split, t["asset"]), fixtures=fx); u = env.unwrapped
    try:
        q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(t["entry_k"]) + 31 * seed); acq = None; attempts = []
        for att in range(2):
            a_ = u.acquire(np.asarray(gsp["T_GT_requested"])); attempts.append(dict(ok=a_["ok"], reason=a_["reason"], ticks=a_["ticks"], T_GT_after_lift=a_.get("T_GT_after_lift"), slip_close_to_lift_mm=a_.get("slip_close_to_lift_mm")))
            if a_["ok"]:
                acq = a_; break
            env.reset(seed=1000 + int(t["entry_k"]) + 31 * seed + 7 * (att + 1))
        acq_rec = dict(attempts=attempts, ok=acq is not None, first_attempt_ok=bool(attempts[0]["ok"]), T_GT_requested=gsp["T_GT_requested"], T_GT_after_lift=(acq["T_GT_after_lift"] if acq else None), ticks=sum(x["ticks"] for x in attempts))
        if acq is None:
            for att_ in attachments:
                atomic_json(dict(id=t["id"], pair_id=t["pair_id"], attachment=att_, asset=t["asset"], tool=t["tool"], family=t["family"], stratum=t.get("stratum"), grasp_id=t["grasp_id"], grasp_split=t["grasp_split"], n_fix=t["n_fix"], seed=seed, ctrl=spec["name"], acquisition=acq_rec, invalid_start=False, acquisition_failed=True, success=False, success_task=False, n_actions=0, reason="acquisition_failed", log={}), out / att_ / f"{t['id']}.json")
            print(f"[eval33 {spec['name']}] {t['id']} acquisition failed ({attempts[-1]['reason']})", flush=True); return
        ok_r, n_r, ret_r = u.go_ready(); acq_rec["ready"] = dict(reached=ok_r, ticks=n_r, retained=ret_r); acq_rec["ticks"] += n_r
        if not ret_r:
            for att_ in attachments:
                atomic_json(dict(id=t["id"], pair_id=t["pair_id"], attachment=att_, asset=t["asset"], tool=t["tool"], family=t["family"], stratum=t.get("stratum"), grasp_id=t["grasp_id"], grasp_split=t["grasp_split"], n_fix=t["n_fix"], seed=seed, ctrl=spec["name"], acquisition=acq_rec, invalid_start=False, acquisition_failed=True, success=False, success_task=False, n_actions=0, reason="dropped_in_transport", log={}), out / att_ / f"{t['id']}.json")
            print(f"[eval33 {spec['name']}] {t['id']} dropped in transport", flush=True); return
        settled, n_settle = settle(env, u); m = u.measure(); acq_rec["settled"] = bool(settled); acq_rec["T_GT_at_S0"] = np.asarray(m["T_GT"]).round(5).tolist(); S0 = u.get_state_dict()
        g = PhysicalToolGeometry(t["tool"], u.tool_info, m["T_GT"], working=tuple(BANK["tools"][t["tool"]]["working"]))
        for att_ in attachments:
            f = out / att_ / f"{t['id']}.json"
            if f.exists():
                continue
            t0 = time.time(); r = run_branch(env, u, t, spec, wm, g, att_, S0, acq_rec, max_actions, seed); r["settled"] = bool(settled); atomic_json(r, f)
            print(f"[eval33 {spec['name']}] {t['id']} {att_:8s} {t['family']} {t.get('stratum')} {t['grasp_split']} ok={r['success']} task={r['success_task']} t={r['t_success']} inv={r['invalid_start']} eR={r['eR_final']:.0f} ep={100 * r['ep_final']:.1f}cm n={r['n_actions']} slip={r['slip_max_mm']}mm/{r['slip_max_deg']}deg drop={r['drop_tick']} {time.time() - t0:.0f}s", flush=True)
            if att_ == "frozen" and u.freeze_drive is not None:
                try:
                    u.freeze_drive.disable()
                except Exception:
                    pass
                u.freeze_drive = None; u.T_GT_frozen = None
    finally:
        env.close()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="dev", choices=sorted(SETS)); ap.add_argument("--ctrl", required=True); ap.add_argument("--ids", nargs="+", required=True); ap.add_argument("--max-actions", type=int, default=600); ap.add_argument("--seed", type=int, default=0); a = ap.parse_args()
    M = json.loads(Path(SETS[a.set]).read_text()); T = {t["id"]: t for t in (M["trials"] if "trials" in M else [t for c in M["cells"].values() for t in c["trials"]])}; spec = dict(C31[a.ctrl], name=a.ctrl); wm = None
    if spec.get("wm"):
        from opportunistic_play.models.wm28 import load_any
        wm = load_any(spec["wm"])
    out = Path("results/phase_3_3/eval") / a.set / a.ctrl; (out / "physical").mkdir(parents=True, exist_ok=True)
    for i in a.ids:
        if (out / "physical" / f"{i}.json").exists():
            continue
        run_pair(T[i], spec, wm, ["physical"], a.max_actions, a.seed, out)


if __name__ == "__main__":
    main()
