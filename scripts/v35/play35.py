"""Phase 3.5 play collection under the rigid attachment: Phase 3.1/2.9 collector (K labelled branches per decision from a saved simulator
state, counterfactual branching declared) with
  arm U  : uniform label set, uniform continuation (control);
  arm G  : uniform label set, G0c continuation (Phase 2.13/2.14 score, 0.8 best / 0.2 random);
  arm GB : G0c continuation + boundary/on-policy label set: 3 uniform feasible proposals, 3 tip35 teacher branches with perturbed parameters
           (contact height, force target, lead, fall direction toward the fixture or the intention), 2 on-policy a1f-MPC branches.
Every executed branch is charged (branch ticks + settle); restores are counted. Output = train28 shards (per-tick state with constant T_GT) +
rec_*.json branch records with graph nodes (graph213 keys + contact-mode fields) and tip35 skill summaries + graph.json (visits).
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v35/play35.py --arm GB --tool ycb:043_phillips_screwdriver --grasp 043_phillips_screwdriver:g0 \
      --asset 008_pudding_box --fixture wall --ticks 12000 --seed 1 --out results/phase_3_5/play/GB/s1/<ctx>"""
import argparse, hashlib, json, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v31"); sys.path.insert(0, "scripts/v33")
import play31 as P31
import opportunistic_play.play.play29 as P29
from play31 import EpisodeLog31, tilt_between, aggregate_pairs, label_modes, DT, SafetyMonitor, MedianReflex, robot_force, wxyz_to_R, R_to_wxyz, geodesic_deg, settle, PhysicalToolGeometry, THETA_KEYS, PI
from opportunistic_play.bench210.fixtures210 import realize
from opportunistic_play.envs.scenes29 import world_hull
from opportunistic_play.graph213.binning import node_of, canon_perm
from opportunistic_play.phase35.env35 import make_rigid_env
from opportunistic_play.phase35.tip35 import Tip35, rot_about, _unit
from opportunistic_play.bench210.goals210 import GoalSpec

PhysicalToolGeometry.DEFAULT_TIP_RULE = "far_end"


EpisodeLog35 = EpisodeLog31                                                        # the base log already records qpos per tick; saving it in the shards lets the renderer replay play branches
P29.SAVE = tuple(P29.SAVE) + ("qpos",)
D = Path("docs/cross_effector_wm_3_5"); CAT = json.load(open(D / "CATALOG_35.json")); C35 = json.load(open(D / "CONTROLLERS_35.json")); POOL = json.load(open("docs/cross_effector_wm_3_2/FIXTURE_POOLS_32.json"))
TEACHER_GRID = dict(contact_hfrac=(0.6, 0.8, 0.9), F_target_N=(3.0, 5.0, 8.0), lead_deg=(5.0, 8.0, 12.0))


def cont_value(node, visits):
    return 1.0 / np.sqrt(1.0 + visits.get(node["key"], 0)) + 0.5 * min(node["tip_ease"] / 3.0, 1.0) + 0.3 * float(node["gap_bin"] in ("touch", "near")) - 0.5 * float(not node["settled"])


class Collector35(P31.Collector31):
    def __init__(self, a, split, grasp):
        P29.Collector.__init__(self, a, split); self.grasp = grasp; self.T_GT = np.asarray(grasp["T_GT"], float); self.acq_log = []; self.visits = {}; self.edges = []; self.wm = None; self.perm = None
        if a.arm == "GB":
            from opportunistic_play.models.wm28 import load_any
            self.wm = load_any(C35["a1f"]["wm"])

    # ------------------------------------------------------------------ scene with one declared fixture category
    def scene(self, i):
        sc = P29.Collector.scene(self, i); cat = self.a.fixture; sc["constraint"] = cat; sc["arrangement"] = cat
        if cat == "none":
            sc["fixtures"] = []; return sc
        rng = np.random.default_rng(int(sc["seed"]) + 17); pool = POOL["pools"]["play"][cat]; Vs = world_hull(self.V, R.from_quat(sc["q_start_xyzw"]), sc["xy"]); boxes = None
        for _ in range(60):
            rec = pool[int(rng.integers(len(pool)))]; boxes, _turn = realize(rec, Vs)
            if boxes is not None:
                sc["recipe"] = rec["hash"]; break
        sc["fixtures"] = [dict(center=list(map(float, b["center"])), half=list(map(float, b["half"])), yaw=float(b.get("yaw", 0.0)), mu=float(b.get("mu", 0.6))) for b in (boxes or [])][:1]
        if not boxes:
            sc["constraint"] = "none (no layout fitted)"
        return sc

    def node(self, u, m, sc, settled):
        if self.perm is None:
            self.perm, _ = canon_perm(u.obj.hull)
        return node_of(u.obj, m, [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]], self.perm, settled)

    # ------------------------------------------------------------------ teacher branch: tip35 from the saved state
    def rollout_teacher(self, env, u, saved, R_goal, sc, params, rng):
        u.set_state_dict(saved); u.agent.controller.reset(); m = u.measure(); agg = aggregate_pairs(m); tl = EpisodeLog35(u.obj); pv = agg; md, cf = label_modes(None, agg, m["w"], DT); tl.add_state(m, agg, md, cf, 0)
        goal = GoalSpec(p=None, R=R_goal, tol_deg=30.0, tol_m=0.03); sk = Tip35(env, u, self.g, goal, u.obj, rng, cfg=dict(params, min_ticks_left=0, max_attempts=1)); q0 = np.asarray(m["q"], float).copy(); p0 = np.asarray(m["p"], float).copy(); R0 = wxyz_to_R(q0)
        safety = SafetyMonitor(); safety.reset(); reflex = MedianReflex(); reason = None; nrc = 0; envc = False; fmax = 0.0; peak = 0.0; n = 0; seq = []; n_fx = len(sc["fixtures"])
        while n < 400 and reason is None:
            acts, src = sk.plan(m, agg, md, n, 600)
            if acts is None:
                break
            for a in acts:
                a = reflex(np.array(a, np.float32), m); env.step(torch.as_tensor(a)[None]); n += 1; m = u.measure(); agg = aggregate_pairs(m); md, cf = label_modes(pv, agg, m["w"], DT); pv = agg; tl.add_action(a, "tip35", "contact", 0.0); tl.add_state(m, agg, md, cf, n); sk.observe(m, agg, md, n)
                k_ = P29.contact_key(m, n_fx)[0]
                if not seq or seq[-1] != k_:
                    seq.append(k_)
                nrc += int(bool(agg["active"][PI["robot"]])); envc = envc or bool(agg["active"][PI["step"]]); fmax = max(fmax, float(robot_force(m))); peak = max(peak, tilt_between(R0, wxyz_to_R(m["q"]))); reason = reason or safety.check(m)
        q1 = np.asarray(m["q"], float).copy(); p1 = np.asarray(m["p"], float).copy(); e1 = u.get_state_dict() if reason is None else None; n_set = 0
        for _ in range(int(self.a.settle)):
            if reason:
                break
            a = np.zeros(7, np.float32); env.step(torch.as_tensor(a)[None]); n_set += 1; m = u.measure(); agg = aggregate_pairs(m); md, cf = label_modes(pv, agg, m["w"], DT); pv = agg; tl.add_action(a, "tip35", "contact", 0.0); tl.add_state(m, agg, md, cf, n + n_set)
            if np.linalg.norm(m["v"]) < 0.01 and np.linalg.norm(m["w"]) < 0.05 and n_set >= 3:
                break
        q2 = np.asarray(m["q"], float); p2 = np.asarray(m["p"], float); rest = np.linalg.norm(m["v"]) < 0.02 and np.linalg.norm(m["w"]) < 0.15; summ = sk.summary(); oc = summ.get("outcome") or {}
        ev = [e["ev"] for e in summ["events"]]; stages = [e.get("stage") for e in summ["events"] if e["ev"] == "stage"]
        rec = dict(eff=self.g.eid, source="tip35", theta=None, params={k: params[k] for k in TEACHER_GRID}, fall_dir=params.get("_u"), arm_reset=False, reason=reason,
                   effect=dict(contact=nrc, env=bool(envc), force=fmax, ticks=int(n), settle_ticks=n_set, status="tip35", tilt_end=tilt_between(R0, wxyz_to_R(q1)), tilt_settled=tilt_between(R0, wxyz_to_R(q2)), tilt_peak=peak, rest=bool(rest), ang_settled=float(geodesic_deg(R0, wxyz_to_R(q2))), seq="".join(seq)),
                   graph=dict(q0=q0.tolist(), p0=p0.tolist(), q1=q1.tolist(), p1=p1.tolist(), q2=q2.tolist(), p2=p2.tolist(), pre_p=None, pre_q=None, q_goal=np.asarray(R_to_wxyz(R_goal), float).tolist()),
                   skill=dict(outcome=oc, stages=stages, support=summ.get("support"), pivot_kind=summ.get("pivot_kind"), complete_sequence=bool("ROTATE" in stages and "RELEASE" in stages and "SETTLE" in stages), events=summ["events"][-30:], trace=summ.get("trace", [])[:120]),
                   tool=dict(slip_max_mm=0.0, retained_end=True, T_GT_end=np.asarray(m["T_GT"]).round(5).tolist()))
        return rec, tl, e1, (u.get_state_dict() if reason is None else None)

    # ------------------------------------------------------------------ on-policy branch: a1f MPC from the saved state for one intention
    def rollout_policy(self, env, u, pl_wm, saved, R_goal, sc, rng):
        u.set_state_dict(saved); u.agent.controller.reset(); m = u.measure(); agg = aggregate_pairs(m); tl = EpisodeLog35(u.obj); pv = agg; md, cf = label_modes(None, agg, m["w"], DT); tl.add_state(m, agg, md, cf, 0)
        goal = GoalSpec(p=None, R=R_goal, tol_deg=30.0, tol_m=0.03); pl_wm.set_goal(goal); pl_wm.intent = None; pl_wm.reset(); q0 = np.asarray(m["q"], float).copy(); p0 = np.asarray(m["p"], float).copy(); R0 = wxyz_to_R(q0)
        safety = SafetyMonitor(); safety.reset(); reflex = MedianReflex(); reason = None; nrc = 0; envc = False; fmax = 0.0; peak = 0.0; n = 0; seq = []; n_fx = len(sc["fixtures"]); had = False; src = None
        while n < 120 and reason is None:
            self.g.update(m["T_GT"]); acts, info = pl_wm.plan(m, agg, md, R_goal, self.wm.ensure_effector(self.a.tool))
            if pl_wm.intent is not None:
                had = True; src = pl_wm.intent["meta"].get("source")
            elif had:
                break
            for a in acts:
                a = reflex(np.array(a, np.float32), m); env.step(torch.as_tensor(a)[None]); n += 1; m = u.measure(); agg = aggregate_pairs(m); md, cf = label_modes(pv, agg, m["w"], DT); pv = agg; tl.add_action(a, "a1f", "contact", 0.0); tl.add_state(m, agg, md, cf, n)
                k_ = P29.contact_key(m, n_fx)[0]
                if not seq or seq[-1] != k_:
                    seq.append(k_)
                nrc += int(bool(agg["active"][PI["robot"]])); envc = envc or bool(agg["active"][PI["step"]]); fmax = max(fmax, float(robot_force(m))); peak = max(peak, tilt_between(R0, wxyz_to_R(m["q"]))); reason = reason or safety.check(m)
                if reason:
                    break
        q1 = np.asarray(m["q"], float).copy(); p1 = np.asarray(m["p"], float).copy(); e1 = u.get_state_dict() if reason is None else None; n_set = 0
        for _ in range(int(self.a.settle)):
            if reason:
                break
            a = np.zeros(7, np.float32); env.step(torch.as_tensor(a)[None]); n_set += 1; m = u.measure(); agg = aggregate_pairs(m); md, cf = label_modes(pv, agg, m["w"], DT); pv = agg; tl.add_action(a, "a1f", "contact", 0.0); tl.add_state(m, agg, md, cf, n + n_set)
            if np.linalg.norm(m["v"]) < 0.01 and np.linalg.norm(m["w"]) < 0.05 and n_set >= 3:
                break
        q2 = np.asarray(m["q"], float); p2 = np.asarray(m["p"], float); rest = np.linalg.norm(m["v"]) < 0.02 and np.linalg.norm(m["w"]) < 0.15
        rec = dict(eff=self.g.eid, source=f"a1f:{src}", theta=None, arm_reset=False, reason=reason,
                   effect=dict(contact=nrc, env=bool(envc), force=fmax, ticks=int(n), settle_ticks=n_set, status="a1f", tilt_end=tilt_between(R0, wxyz_to_R(q1)), tilt_settled=tilt_between(R0, wxyz_to_R(q2)), tilt_peak=peak, rest=bool(rest), ang_settled=float(geodesic_deg(R0, wxyz_to_R(q2))), seq="".join(seq)),
                   graph=dict(q0=q0.tolist(), p0=p0.tolist(), q1=q1.tolist(), p1=p1.tolist(), q2=q2.tolist(), p2=p2.tolist(), pre_p=None, pre_q=None, q_goal=np.asarray(R_to_wxyz(R_goal), float).tolist()), tool=dict(slip_max_mm=0.0, retained_end=True, T_GT_end=np.asarray(m["T_GT"]).round(5).tolist()))
        return rec, tl, e1, (u.get_state_dict() if reason is None else None)

    def teacher_goal(self, m, R_goal, sc, rng):
        """Goal for a teacher branch: the intention when it needs a face change, else a 90-degree tilt whose fall direction points at the fixture
        (p 0.7, if any) or is random; returns (R_goal_used, u)."""
        Rc = wxyz_to_R(m["q"]); d_g = Rc.apply(R_goal.inv().apply([0, 0, -1.0]))
        if np.degrees(np.arccos(np.clip(-d_g[2], -1, 1))) > 25.0:
            return R_goal, _unit([d_g[0], d_g[1], 0.0]).round(3).tolist()
        p = np.asarray(m["p"], float); com = p + Rc.apply(np.asarray(u_obj_com(self), float)); u_ = None
        if sc["fixtures"] and rng.random() < 0.7:
            b = sc["fixtures"][0]; c = np.asarray(b["center"], float); dv = c - com; dv[2] = 0.0; u_ = _unit(dv) if np.linalg.norm(dv) > 1e-6 else None
        if u_ is None:
            th = rng.uniform(-np.pi, np.pi); u_ = np.array([np.cos(th), np.sin(th), 0.0])
        a = _unit(np.cross([0, 0, 1.0], u_)); Rg = rot_about(a, np.radians(90.0)) * Rc; d_g = Rc.apply(Rg.inv().apply([0, 0, -1.0]))
        if _unit([d_g[0], d_g[1], 0]) @ u_ < 0:
            Rg = rot_about(a, np.radians(-90.0)) * Rc
        return Rg, u_.round(3).tolist()

    # ------------------------------------------------------------------ scene loop
    def run_scene(self, i):
        from opportunistic_play.planning.mpc28 import make_planner
        a = self.a; sc = self.scene(i); rng = np.random.default_rng(sc["seed"]); fx = [dict(name=f"fx{k}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for k, f in enumerate(sc["fixtures"])] or None; q = sc["q_start_xyzw"]
        env = make_rigid_env(a.tool, self.T_GT, grasp_width=self.grasp["width"], tool_collision=CAT["tools"][a.tool]["collision"], object_spec=self.spec, fixtures=fx); u = env.unwrapped; out_r, out_t = [], []
        stat = dict(decisions=0, invalid=0, acq_attempts=0, acq_ok=1, acq_ticks=0, drops=0, restores=0, teacher=0, teacher_complete=0, teacher_face=0, policy=0, uniform=0, face_changes=0, contact_loss=0, pivot_slip=0); t0 = time.time()
        try:
            u.set_start(np.array([*sc["xy"], 0.03]), np.array([q[3], q[0], q[1], q[2]]), 0.0); env.reset(seed=int(rng.integers(1 << 31)))
            for _ in range(3):
                u.step(torch.zeros(1, 7))
            if any(c["role"] in ("cube", "table", "fixture") for c in u.tool_contacts()):
                sc["start_valid"] = False; sc["init_status"] = "init_collision"; stat["invalid"] = 1; return sc, out_r, out_t, stat
            ok, _ = settle(env, u); m = u.measure(); start_valid = bool(ok) and abs(m["p"][0]) < 0.4 and abs(m["p"][1]) < 0.4; sc["start_valid"] = start_valid; sc["grasp_id"] = self.grasp["id"]
            if not start_valid:
                stat["invalid"] = 1; return sc, out_r, out_t, stat
            self.g = PhysicalToolGeometry(a.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); bx = u.fixture_geometry() if hasattr(u, "fixture_geometry") else None
            pl = make_planner("oracle", env, u, self.g, u.obj, a.tool, None, None, dict(candidates=a.k, frac_arc=0.7, frac_chain=0.0, frac_direct=0.0, w_library=0.0, w_chain=0.0, rising=True, fixture_set=True, min_turn=True, fly_turn=True, mem=False), rng=rng, mask=False); pl.reset(); pl.gen.H = 60; pl.gen.mpc_mode = True; pl.gen.cfg.update(dict(arc_tip=True))
            pl_wm = None
            if self.wm is not None:
                self.wm.set_object(u.obj); self.wm.ensure_effector(a.tool); self.wm.freeze_rel = True
                pl_wm = make_planner("wm", env, u, self.g, u.obj, a.tool, self.wm, None, dict(C35["a1f"]["planner"], mpc210=True, fixture_set=True), rng=np.random.default_rng(sc["seed"] + 5), mask=False, record=False, pom=None); pl_wm.gen.cfg.update(C35["a1f"]["gen_cfg"])
            for d in range(int(a.decisions)):
                if time.time() - t0 > float(a.scene_limit):
                    break
                m = u.measure(); self.g.update(m["T_GT"]); agg = aggregate_pairs(m); Rc = wxyz_to_R(m["q"]); R_goal = self.intention(rng, Rc); pl.z_rest = pl.z_rest or float(m["p"][2]); saved = u.get_state_dict(); pl.gen.env_contact_normal = agg["n_w"][PI["step"]].copy() if bool(agg["active"][PI["step"]]) else None
                settled_now = np.linalg.norm(m["v"]) < 0.02 and np.linalg.norm(m["w"]) < 0.15; n_src = self.node(u, m, sc, settled_now); self.visits[n_src["key"]] = self.visits.get(n_src["key"], 0) + 1
                cands, kind = self.pool(pl, m, Rc, R_goal, bx, rng); ok_c = []
                for c in cands:
                    if self.walk(pl, c, m) is not None:
                        ok_c.append(c)
                    if len(ok_c) >= 2 * int(a.pool) // 3:
                        break
                n_uni = int(a.k) if a.arm in ("U", "G") else 3; branches = []
                if ok_c:
                    sel = rng.choice(len(ok_c), min(n_uni, len(ok_c)), replace=False)
                    for j in sel:
                        branches.append(("uniform", ok_c[int(j)], float(min(n_uni, len(ok_c)) / len(ok_c))))
                if a.arm == "GB":
                    Rg_t, u_t = self.teacher_goal(m, R_goal, sc, rng)
                    for _ in range(3):
                        pr = {k: float(rng.choice(v)) for k, v in TEACHER_GRID.items()}; pr["_u"] = u_t; branches.append(("teacher", (Rg_t, pr), 1.0 / 27))
                    for _ in range(2):
                        branches.append(("policy", None, 1.0))
                if not branches:
                    break
                stat["decisions"] += 1; ends = []
                for src, c, prob in branches:
                    stat["restores"] += 1
                    if src == "uniform":
                        rec, tl, e1, e2 = self.rollout(pl, c, saved, R_goal, None, sc, False); stat["uniform"] += 1
                    elif src == "teacher":
                        rec, tl, e1, e2 = self.rollout_teacher(env, u, saved, c[0], sc, c[1], rng); stat["teacher"] += 1; stat["teacher_complete"] += int(rec["skill"]["complete_sequence"]); stat["teacher_face"] += int(bool((rec["skill"]["outcome"] or {}).get("face_changed")))
                        stat["contact_loss"] += sum(1 for e in rec["skill"]["events"] if e["ev"] == "recover"); stat["pivot_slip"] += int(((rec["skill"]["outcome"] or {}).get("pivot_slip_mm") or 0) > 10)
                    else:
                        rec, tl, e1, e2 = self.rollout_policy(env, u, pl_wm, saved, R_goal, sc, rng); stat["policy"] += 1
                    m2 = u.measure(); n_dst = self.node(u, m2, sc, bool(rec["effect"]["rest"]) and rec["reason"] is None)
                    rec.update(scene=i, decision=d, kind=kind, group=f"{i}:{d}", grasp_id=self.grasp["id"], branch_source=src, sample_prob=prob, node_src=n_src, node_dst=n_dst, face_change=bool(n_src["cell"] != n_dst["cell"] and n_dst["settled"]))
                    stat["face_changes"] += int(rec["face_change"]); rec["bin"] = self.bin_of(rec); out_r.append(rec); ends.append((rec, e1, e2, n_dst))
                    if rec["effect"]["contact"] > 0 or rng.random() < 0.2:
                        z = tl.arrays(); out_t.append({k: (z[k].astype(np.float32) if z[k].dtype == np.float64 else z[k]) for k in list(P29.SAVE) + [k for k in P31.TOOL_KEYS if k in z]})
                    self.edges.append(dict(src=n_src["key"], dst=n_dst["key"], source=src, scene=i, decision=d, face_change=rec["face_change"], reason=rec["reason"], ticks=rec["effect"]["ticks"] + rec["effect"]["settle_ticks"]))
                ok_e = [x for x in ends if x[2] is not None]
                if not ok_e:
                    break
                if a.arm in ("G", "GB") and rng.random() > 0.2:
                    bonus = {}
                    if a.arm == "GB":
                        tr = [x for x in ends if x[0]["branch_source"] == "teacher"]; oks = [bool((x[0]["skill"]["outcome"] or {}).get("face_changed")) for x in tr]
                        if tr and any(oks) and not all(oks):
                            for x in tr:
                                bonus[id(x[0])] = 0.4
                    r = max(ok_e, key=lambda x: cont_value(x[3], self.visits) + bonus.get(id(x[0]), 0.0) + 1e-3 * rng.random())
                else:
                    r = ok_e[int(rng.integers(len(ok_e)))]
                r[0]["chosen"] = True
                for x in ends:
                    self.counts[x[0]["bin"]] = self.counts.get(x[0]["bin"], 0) + 1
                stat["restores"] += 1; u.set_state_dict(r[1] if (r[1] is not None and rng.random() < float(a.p_hold)) else r[2])
        finally:
            env.close()
        return sc, out_r, out_t, stat


def u_obj_com(self):
    from opportunistic_play.objects import ObjectModel
    if not hasattr(self, "_com_b"):
        self._com_b = np.asarray(ObjectModel.from_spec(self.spec).hull.center_mass, float)
    return self._com_b


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--arm", required=True, choices=["U", "G", "GB"]); ap.add_argument("--tool", required=True); ap.add_argument("--grasp", required=True); ap.add_argument("--asset", required=True); ap.add_argument("--fixture", default="none")
    ap.add_argument("--ticks", type=int, default=12000); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--out", required=True); ap.add_argument("--pool", type=int, default=30); ap.add_argument("--k", type=int, default=8); ap.add_argument("--decisions", type=int, default=12)
    ap.add_argument("--settle", type=int, default=14); ap.add_argument("--scene-limit", type=float, default=600); ap.add_argument("--max-scenes", type=int, default=40); x = ap.parse_args()
    split = json.loads(P31.split_file().read_text()); grasp = CAT["grasps"][x.grasp]
    a = argparse.Namespace(asset=x.asset, tool=x.tool, seed=x.seed, pool=x.pool, k=x.k, decisions=x.decisions, settle=x.settle, scene_limit=x.scene_limit, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm=x.arm, fixture=x.fixture)
    out = Path(x.out); out.mkdir(parents=True, exist_ok=True); f = out / "index.json"; C = Collector35(a, split, grasp)
    I = json.loads(f.read_text()) if f.exists() else dict(manifest=dict(object_spec=C.spec, args=vars(x), tool=x.tool, grasp_id=x.grasp, T_GT=grasp["T_GT"], catalog_sha=CAT["sha256"], attachment="rigid_v2_inertia_floor_1e-3", play_version="35", arm=x.arm, fixture=x.fixture), episodes=[], scenes=[], seconds=0.0, counts={}, ticks=0, acq_ticks=0, restores=0, status="RUNNING", stat_total={})
    C.counts = dict(I.get("counts", {})); i = len(I["scenes"]); t_job = time.time()
    gf = out / "graph.json"
    if gf.exists():
        G = json.loads(gf.read_text()); C.visits = G.get("visits", {}); C.edges = G.get("edges", [])
    while I["ticks"] < x.ticks and i < x.max_scenes:
        t0 = time.time(); sc, recs, trajs, stat = C.run_scene(i); fn = f"sc_{i:05d}.npz"; fr = f"rec_{i:05d}.json"
        arrs = {f"{j}/{k}": v for j, z in enumerate(trajs) for k, v in z.items()}
        if arrs:
            P29.atomic_savez(out / fn, **arrs)
        P29.atomic_json(recs, out / fr); F = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
        I["episodes"] += [dict(file=fn, key=j, effector_id=x.tool, n_ticks=int(len(z["action"])), fixtures=F, scene=i, grasp_id=x.grasp, grasp_split="catalog") for j, z in enumerate(trajs)]
        n_t = sum(int(r["effect"]["ticks"] + r["effect"]["settle_ticks"]) for r in recs); I["scenes"].append(dict(sc, n_rec=len(recs), stat=stat, wall=round(time.time() - t0, 1), ticks=n_t)); I["ticks"] += n_t; I["restores"] += stat["restores"]; I["counts"] = C.counts; I["seconds"] += time.time() - t0
        for k_, v_ in stat.items():
            I["stat_total"][k_] = I["stat_total"].get(k_, 0) + v_
        P29.atomic_json(dict(visits=C.visits, edges=C.edges, n_nodes=len(C.visits), n_edges=len(C.edges)), gf); P29.atomic_json(I, f); i += 1
        print(f"[play35 {x.arm} {x.tool} {x.asset} {x.fixture}] scene {i} valid={sc.get('start_valid')} decisions {stat['decisions']} recs {len(recs)} teacher {stat['teacher_complete']}/{stat['teacher']} complete, face {stat['face_changes']} ticks {I['ticks']}/{x.ticks} wall {time.time() - t_job:.0f}s", flush=True)
    I["status"] = "COMPLETE"; P29.atomic_json(I, f); print("done", len(I["scenes"]), "scenes", I["ticks"], "ticks", flush=True)


if __name__ == "__main__":
    main()
