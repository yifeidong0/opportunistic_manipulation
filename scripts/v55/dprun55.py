"""Phase 5.5 Route A closed-loop rollouts (PLAN_55 §7): a goal-conditioned action-chunk policy (Diffusion Policy or BC control) drives the native
pd_ee_delta_pose interface directly, with the same scene, roots, goals (mpc55 rng streams), physical-loss rule, stop-and-hold rule, success rule and
tick caps as the MPC arms. No simulator future, no learned world model, no candidate selection at inference.
Per control tick: measured state -> features (dp55.obs_features, history 4) -> every n_exec ticks ONE sampled chunk of 16 commands -> the common
execution reflex (MedianReflex, counted as an intervention when it changes the command) -> env.step. SafetyMonitor events (sustained force, TCP
outside the workspace) trigger a counted 5-tick zero-command pause and a re-plan. Physical object loss (mpc54 LOSS54) ends the trial.
Common stop rule (as mpc54 STOP54, checked every tick once the object is at rest: |v| < 0.02 m/s, |w| < 0.15 rad/s): rotation <= 8 deg
(reposition: <= 45 deg) and position <= 1.5 cm when scored -> 30 zero-command hold ticks -> success evaluation (rotation <= 15 deg, position
<= 3 cm when scored, no physical loss). At the tick cap the same hold and evaluation apply.
Execution protocol: uninterrupted (no state restores); the Gate 0 audit measured the restore effect on MPC primitives (median 2.3 mm, 0.4 deg).
--dagger-out: saves learner-visited states (every --dagger-every ticks and the final state of a failed, non-lost trial) as continuation start
files for `mpc55.py --start` (teacher labels; the learner's own success counter never receives teacher credit).
  P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v55/dprun55.py \\
    --policy results/phase_5_5/models/dp/A_DP_S/best.pt --task reorient --roots 100-107 --tag A_DP_S --out results/phase_5_5/eval/smoke55"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v54"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5")
import mpc55 as MP
from play36gr import to_np, to_torch
from opportunistic_play.common import R_to_wxyz, wxyz_to_R
from opportunistic_play.contacts.extract import aggregate_pairs, contact_tokens, label_modes
from opportunistic_play.envs.robot_controller import MedianReflex, SafetyMonitor, WORKSPACE
from opportunistic_play.phase55 import dp55 as DP

DPRUN55_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]
REST = dict(v=0.02, w=0.15); PAUSE_TICKS = 5


def ws_reflex(a, m):
    """Common workspace reflex (policy harness, registered 01:10): when the TCP is beyond the x / y workspace limits or the z ceiling (the base
    frame is world-aligned), the outward translation component is replaced by a 0.5 inward command. The table-side z bound is excluded (contact
    pushes legitimately approach it). Returns (action, changed)."""
    p = np.asarray(m["tcp_p"], float); a = np.array(a, np.float32); ch = False
    for i, k in enumerate("xyz"):
        lo, hi = WORKSPACE[k]
        if k != "z" and p[i] < lo and a[i] < 0.5:
            a[i] = 0.5; ch = True
        elif p[i] > hi and a[i] > -0.5:
            a[i] = -0.5; ch = True
    return a, ch


def run_root(a, C, pol, r, out_dir, com_b, start=None):
    f = out_dir / f"root_{r:03d}.json"
    if f.exists():
        return json.loads(f.read_text())
    t_root = time.time(); sc = C.scene5(r); ti = MP.TASKS.index(a.task); rng = np.random.default_rng(sc["seed"] + 311); g_rng = np.random.default_rng(sc["seed"] + 529 + 1000 * ti); gen = torch.Generator().manual_seed(int(sc["seed"]) + 55 + 1000 * ti + a.sample_seed)
    MP.P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{k}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for k, f_ in enumerate(sc["fixtures"])]; bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]; edge_y = float(MP.P311.EDGE_Y)
    env = MP.P38.make_rigid_env(C.a.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
    res = dict(dprun55=DPRUN55_SHA, exec_protocol="uninterrupted_v1", harness="stop-hold + MedianReflex + workspace reflex (x/y limits, z ceiling) + safety pause", scene={k: v for k, v in sc.items() if k != "track"}, root=r, task=a.task, arm="policy", tag=a.tag, policy=str(a.policy), policy_kind=pol.kind, n_exec=a.n_exec, seed=int(sc["seed"]), status="RUNNING", commit=MP.M.commit(), success_rule=MP.SUCCESS54, goal_rule=MP.GOAL54, loss_rule=MP.LOSS54, stop_rule=dict(MP.STOP54, rest=REST), sample_seed=a.sample_seed)
    LOG = {k: [] for k in ("qpos", "cube_p", "cube_q", "cube_v", "cube_w", "tool_p", "tool_q", "tcp_p", "tcp_q", "tcp_v", "tcp_w", "tokens", "agg_J", "phase", "action", "raw_action", "reflex", "replan", "decision", "family")}; CH = [0]
    try:
        RG = MP.P5.RootGen5(env, u, u.obj, C.entry, bx, C.T_GT, rng, pose_i=C.sysd["start_pose_index"]); rec_root = None
        if start is not None:
            u.set_state_dict(to_torch(start["state"], u.get_state_dict())); u.agent.controller.reset(); rec_root = dict(start_file=start.get("source"), tick=int(start.get("ticks", 0)))
        else:
            for _ in range(8):
                rec_root, snap = RG.sample("ordinary", C.a.tool)
                if snap is not None:
                    break
                rec_root = None
        if rec_root is None:
            res.update(status="NO_ROOT"); MP.M.atomic(res, f); return res
        root_state = to_np(u.get_state_dict()); res["root_sha"] = hashlib.sha256(b"".join(np.ascontiguousarray(np.asarray(v_, np.float64).round(7)).tobytes() for _, v_ in sorted(MP.flat_state(root_state).items()))).hexdigest()[:20]
        m = u.measure(); obj = u.obj; R0 = wxyz_to_R(m["q"]); com0 = np.asarray(m["p"], float) + R0.as_matrix() @ com_b; goal = MP.draw_goal54(a.task, r, g_rng, com0, R0, obj, bx, edge_y) if start is None else dict(start["goal"])
        if start is not None:
            com0 = np.asarray(start["com0"], float); R0 = wxyz_to_R(start["q0"]); res["continuation"] = dict(source=start.get("source"), ticks_before=int(start.get("ticks", 0)), kind=start.get("kind"))
        if goal is None:
            res.update(status="NO_GOAL"); MP.M.atomic(res, f); return res
        goal["face"] = goal.get("face") or MP.face_of(goal["Rg"].as_matrix()); face0 = MP.face_of(R0.as_matrix()); lim = dict(MP.limits_of(goal)); cap = int(lim["cap"]); res["limit"] = dict(lim)
        res["start"] = dict(p=np.asarray(m["p"], float).round(5).tolist(), q=np.asarray(m["q"], float).round(5).tolist(), com=com0.round(5).tolist(), face=face0, root=rec_root)
        res["goal"] = dict(kind=goal["kind"], needs_face=goal["needs_face"], scored_pos=goal["scored_pos"], yaw_deg=goal.get("yaw_deg"), xy=np.asarray(goal["xy"], float).round(5).tolist(), q_wxyz=np.asarray(R_to_wxyz(goal["Rg"]), float).round(6).tolist(), face=goal["face"], tilt_sign=goal.get("tilt_sign"), axis_world=goal.get("axis_world"), dist_m=goal.get("dist_m"))
        res["J0"] = MP.cost54(com0, R0.as_matrix(), goal, face0); torch.save(dict(goal=goal, com0=com0, q0=np.asarray(R_to_wxyz(R0), float), face0=face0), out_dir / f"root_{r:03d}_goal.pt.tmp"); os.replace(out_dir / f"root_{r:03d}_goal.pt.tmp", out_dir / f"root_{r:03d}_goal.pt"); res["goal_pickle"] = f"root_{r:03d}_goal.pt"
        prev_agg = None; H = {k: [] for k in DP.OBS_KEYS}; gc = a.goal_cols

        def push(m_, phase_):
            nonlocal prev_agg
            ag_ = aggregate_pairs(m_); md_, _ = label_modes(prev_agg, ag_, m_["w"], MP.M52.DT); prev_agg = ag_; tok = np.asarray(contact_tokens(ag_, md_), np.float32)
            for k, v_ in (("cube_p", m_["p"]), ("cube_q", m_["q"]), ("cube_v", m_["v"]), ("cube_w", m_["w"]), ("tcp_p", m_["tcp_p"]), ("tcp_q", m_["tcp_q"]), ("tcp_v", m_["tcp_v"]), ("tcp_w", m_["tcp_w"]), ("qpos", m_["qpos"])):
                H[k].append(np.asarray(v_, np.float32)); LOG[k].append(np.asarray(v_, np.float32))
            H["tokens"].append(tok); LOG["tokens"].append(tok); LOG["agg_J"].append(np.asarray(ag_["J"], np.float32)); LOG["tool_p"].append(np.asarray(m_["tool_p"], np.float32)); LOG["tool_q"].append(np.asarray(m_["tool_q"], np.float32)); LOG["phase"].append(phase_)
            LOG["action"].append(np.full(7, np.nan, np.float32)); LOG["raw_action"].append(np.full(7, np.nan, np.float32)); LOG["reflex"].append(0); LOG["replan"].append(0); LOG["decision"].append(CH[0]); LOG["family"].append(dict(ROOT="root", POLICY="policy", PAUSE="pause", HOLD="hold").get(phase_, "policy"))

        push(m, "ROOT"); rfx = MedianReflex(); saf = SafetyMonitor(); saf.reset(); tick = int(start.get("ticks", 0)) if start is not None else 0; lost = False; early = False; chunk = None; k_ex = 0; n_reflex = 0; n_ws = 0; n_safety = 0; n_chunks = 0; lat = []; dag = []; jaw = float(getattr(u, "jaw_cmd", -1.0))
        while tick < cap and not lost:
            Rm = wxyz_to_R(m["q"]).as_matrix(); com = np.asarray(m["p"], float) + Rm @ com_b; cur = MP.cost54(com, Rm, goal, MP.face_of(Rm))
            at_rest = float(np.linalg.norm(m["v"])) < REST["v"] and float(np.linalg.norm(m["w"])) < REST["w"]
            if at_rest and cur["rot"] <= MP.STOP54["rot_deg"] * (MP.GOAL54["loose_rot_deg"] / MP.STOP54["rot_deg"] if goal["kind"] == "pos" else 1.0) and (not goal["scored_pos"] or cur["pos_cm"] <= MP.STOP54["pos_cm"]):
                early = True; break
            if a.dagger_out and tick > 0 and tick % a.dagger_every == 0:
                dag.append((tick, to_np(u.get_state_dict()), cur["J"]))
            if chunk is None or k_ex >= a.n_exec:
                Sx = {k: np.stack(H[k][-DP.L_HIST:]) for k in DP.OBS_KEYS}; n_ = len(Sx["cube_p"]); fn = DP.face_need_of(Sx["cube_q"], goal); Xf = DP.obs_features(Sx, goal, com_b, cap, fn, t0_ticks=tick - n_ + 1)
                Xh = DP.stack_history(Xf, n_ - 1)
                if a.no_goal:
                    Xh = Xh.copy(); Xh[:, gc[0]:gc[1]] = 0.0
                t_ = time.time(); chunk = pol.sample(torch.as_tensor(Xh[None]), gen=gen)[0].numpy(); lat.append(time.time() - t_); k_ex = 0; n_chunks += 1; CH[0] = n_chunks; LOG["replan"][-1] = 1
            a7 = np.zeros(7, np.float32); a7[:DP.A_DIM] = chunk[k_ex]; a7[6] = jaw; a_r = rfx(a7, m); k_ex += 1; ch_ = bool(np.abs(np.asarray(a_r) - a7).max() > 1e-6); n_reflex += int(ch_)
            a_r, wch = ws_reflex(a_r, m); n_ws += int(wch); ch_ = ch_ or wch
            LOG["raw_action"][-1] = a7; LOG["action"][-1] = np.asarray(a_r, np.float32); LOG["reflex"][-1] = int(ch_)
            env.step(torch.as_tensor(np.asarray(a_r, np.float32))[None]); tick += 1; m = u.measure(); push(m, "POLICY")
            Rm = wxyz_to_R(m["q"]).as_matrix(); com = np.asarray(m["p"], float) + Rm @ com_b
            if MP.phys_lost(com, com0, edge_y):
                lost = True; break
            reason = saf.check(m)
            if reason is not None:
                n_safety += 1; res.setdefault("safety_events", []).append(dict(tick=tick, reason=reason))
                if reason in ("cube_lost", "cube_flew"):
                    lost = bool(MP.phys_lost(com, com0, edge_y)) or reason == "cube_lost"
                    if lost:
                        break
                if reason == "tcp_out_of_workspace":                                                    # handled by the workspace reflex (counted, no pause)
                    saf.reset(); continue
                for _ in range(PAUSE_TICKS):
                    if tick >= cap:
                        break
                    LOG["action"][-1] = np.zeros(7, np.float32); env.step(torch.zeros(1, 7)); tick += 1; m = u.measure(); push(m, "PAUSE")
                saf.reset(); chunk = None; rfx.reset()
        hold = 0
        if not lost:
            for _ in range(MP.HOLD_TICKS):
                LOG["action"][-1] = np.zeros(7, np.float32); env.step(torch.zeros(1, 7)); hold += 1; m = u.measure(); push(m, "HOLD")
            Rm3 = wxyz_to_R(m["q"]).as_matrix(); com3 = np.asarray(m["p"], float) + Rm3 @ com_b; fin = MP.cost54(com3, Rm3, goal, MP.face_of(Rm3)); fin["face"] = MP.face_of(Rm3); dn, _ = MP.M52.desc_now(m, None, obj, bx, edge_y, MP.D.canon_perm(obj.hull)[0]); fin["stable"] = bool(dn.get("stable"))
            if MP.phys_lost(com3, com0, edge_y):
                lost = True
        if lost:
            fin = dict(J=MP.COST54["lost"], rot=None, pos_cm=None, face=None, stable=False)
        succ = MP.success54(fin, goal, lost)
        res.update(final=fin, lost=bool(lost), early_stop=bool(early), ticks=int(tick), hold_ticks=hold, success=succ, rot_ok=bool(not lost and fin["rot"] is not None and fin["rot"] <= MP.SUCCESS54["rot_deg"]), pos_ok=bool(not lost and fin.get("pos_cm") is not None and (fin["pos_cm"] <= MP.SUCCESS54["pos_cm"] if goal["scored_pos"] else True)),
                   face_change=bool(not lost and fin.get("face") is not None and fin["face"] != face0 and fin.get("stable", True)), goal_face_reached=bool(not lost and fin.get("face") == goal["face"]), interventions=dict(reflex_ticks=n_reflex, workspace_reflex_ticks=n_ws, safety_events=n_safety, safety_pauses=sum(1 for e_ in res.get("safety_events", []) if e_["reason"] != "tcp_out_of_workspace"), ticks=int(tick)), chunks=n_chunks,
                   latency_s=dict(n=len(lat), mean=float(np.mean(lat)) if lat else None, max=float(np.max(lat)) if lat else None), status="DONE", wall=round(time.time() - t_root, 1), n_decisions=n_chunks)
        if a.dagger_out:
            dd = Path(a.dagger_out); dd.mkdir(parents=True, exist_ok=True)
            if not succ and not lost:
                dag.append((tick, to_np(u.get_state_dict()), fin["J"]))
            for j, (tk, st, J_) in enumerate(dag):
                cid = int(a.cont_base + 1000 * r + j) if a.task == "reorient" else int(a.cont_base + 1000 * r + j + (300 if a.task == "reposition" else 600))
                torch.save(dict(state=st, goal=goal, com0=com0, q0=np.asarray(R_to_wxyz(R0), float), ticks=int(tk), cont_id=cid, ancestor_root=r, scene_root=r, task=a.task, J=float(J_), learner=a.tag, final=bool(tk == tick)), dd / f"start_{a.task}_{r:04d}_{j:02d}.pt.tmp"); os.replace(dd / f"start_{a.task}_{r:04d}_{j:02d}.pt.tmp", dd / f"start_{a.task}_{r:04d}_{j:02d}.pt")
            res["dagger_starts"] = len(dag)
    finally:
        env.close()
    arr = {k: (np.asarray(v_, np.float32) if k not in ("phase", "family", "decision") else np.asarray(v_)) for k, v_ in LOG.items()}; res.setdefault("decisions", []); np.savez_compressed(out_dir / f"root_{r:03d}_log.tmp.npz", **arr); os.replace(out_dir / f"root_{r:03d}_log.tmp.npz", out_dir / f"root_{r:03d}_log.npz"); res["log"] = f"root_{r:03d}_log.npz"; res["log_ticks"] = len(LOG["phase"])
    MP.M.atomic(res, f); print(f"[dprun55 {a.task} {a.tag}] root {r} success {res.get('success')} lost {res.get('lost')} final {res.get('final')} ticks {res.get('ticks')} reflex {res['interventions']['reflex_ticks']} safety {res['interventions']['safety_pauses']} chunks {res.get('chunks')} wall {res.get('wall')}s", flush=True); return res


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--policy", required=True); ap.add_argument("--task", required=True, choices=MP.TASKS); ap.add_argument("--roots", default=None); ap.add_argument("--tag", required=True); ap.add_argument("--out", required=True); ap.add_argument("--seed", type=int, default=5590)
    ap.add_argument("--n-exec", type=int, default=2); ap.add_argument("--sample-seed", type=int, default=0); ap.add_argument("--dagger-out", default=None); ap.add_argument("--dagger-every", type=int, default=40); ap.add_argument("--cont-base", type=int, default=10_000_000); ap.add_argument("--start-file", default=None); ap.add_argument("--n-infer", type=int, default=None)
    a = ap.parse_args(); torch.set_num_threads(1); split = json.loads(MP.P38.P31.split_file().read_text()); sysd = MP.P5.ASSETS["systems"]["B"]; grasp = MP.P38.CAT["grasps"][MP.P5.ASSETS["chosen_grasp"]]
    ns = argparse.Namespace(asset=sysd["asset"], tool=MP.P5.ASSETS["tool"], seed=a.seed, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = MP.P5.Collector5(ns, split, grasp, "B"); pol, ck = DP.load_policy(a.policy, "cpu")
    if a.n_infer and hasattr(pol, "n_infer"):
        pol.n_infer = a.n_infer
    a.no_goal = bool(ck.get("no_goal", False)); a.goal_cols = ck.get("goal_cols") or list(DP.GOAL_SLICE); com_b = np.asarray(ck.get("com_b"), float)
    out_dir = Path(a.out) / a.task / a.tag; out_dir.mkdir(parents=True, exist_ok=True)
    MP.M.atomic(dict(args=vars(a), dprun55=DPRUN55_SHA, policy=a.policy, policy_step=ck.get("step"), policy_cfg=ck.get("cfg"), commit=MP.M.commit(), com_b=com_b.tolist(), stop=MP.STOP54, hold=MP.HOLD_TICKS, limits=MP.LIMITS54, success=MP.SUCCESS54), out_dir / "manifest.json")
    if a.start_file:
        import glob as _g
        for fp in sorted(_g.glob(a.start_file)):
            st_ = torch.load(fp, weights_only=False)
            if st_.get("task", a.task) != a.task:
                continue
            while Path("results/phase_5_5/.pause").exists():
                time.sleep(30)
            run_root(a, C, pol, int(st_["cont_id"]), out_dir, com_b, start=dict(st_, source=str(fp)))
    else:
        for r in MP.M.parse_roots(a.roots):
            while Path("results/phase_5_5/.pause").exists():
                time.sleep(30)
            run_root(a, C, pol, r, out_dir, com_b)
    print("done", flush=True)


if __name__ == "__main__":
    from opportunistic_play.envs.cube_scene import object_collision_mode
    assert object_collision_mode() == "decomp"
    main()
