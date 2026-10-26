"""Gate 3/4 — automatic contact redistribution: for one (cuboid, effector, wall variant) run every method over the
enumerated contact graphs with the same CEM budget, verify the best plan of every method on held-out starts
(closed loop at phase boundaries), and record videos. Nothing preassigns a wall phase: graphs are candidates, the
physics rollouts decide.

  python plan_and_rollout.py --cuboid cuboid_01 --effector jaw --wall wall --methods functional goal_only trajectory_only direct_contact
Outputs: results/contact_redistribution/plans/<cuboid>_<effector>_<wall>/{plans.json, <method>_<graph>.json, videos/}
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from pathlib import Path

import numpy as np
import torch

from bdex.contact_redistribution import planner as PL
from bdex.contact_redistribution.executor import PlanRunner
from bdex.contact_redistribution.phase_inference import infer_phases
from bdex.contact_redistribution.schemas import StudentPlan, TeacherRecord
from bdex.contact_redistribution.video import frame, label, write_mp4
from bdex.envs.cube_contact_transfer import CFG_DIR, load_config, make_env

TEACHER = Path("results/contact_redistribution/teacher")


def git_rev():
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return "?"


def footprint_ok(c, dims, effector, d1, d2):
    """Robustness proxy for a box contact: the effector's footprint (pad strip 3.2 x 6.4 cm for a side push, 3.2 x 1.0 cm tip for a press;
    2 x 1 cm for a tool tip) shifted by (d1, d2) along the face tangents must stay inside the face."""
    from bdex.contact_redistribution.contacts import FACE_N, FACE_T
    if c.face < 0 or c.face >= 6:
        return True
    half = np.array(dims) / 2; n = FACE_N[c.face]; t1 = FACE_T[c.face]; t2 = np.cross(n, t1); p = np.asarray(c.p_obj)
    fp = (0.01, 0.005) if str(effector).startswith("tool:") else ((0.016, 0.005) if c.kind == "press" else (0.016, 0.032))
    a1 = float(half @ np.abs(t1)); a2 = float(half @ np.abs(t2)); u1 = float(p @ t1) + d1; u2 = float(p @ t2) + d2
    return (abs(u1) + fp[0] <= a1 + 1e-6) and (abs(u2) + fp[1] <= a2 + 1e-6)


def heldout_verify(planner: PL.CEMPlanner, P, seeds):
    n = planner.n
    Pn = np.repeat(P[None], n, 0)
    seeds = list(seeds)
    k = min(len(seeds), n)
    seeds = (seeds + [seeds[-1] + 1 + i for i in range(n)])[:n]      # one seed per env (extra held-out seeds are not reported)
    m, _ = planner.rollout(Pn, seeds=seeds)
    out = {key: v[:k].tolist() if v.ndim == 1 else None for key, v in m.items() if key != "yaw_hist"}
    out = {key: v for key, v in out.items() if v is not None}
    summ = dict(n=k, success_rate=float(m["success"][:k].mean()), strict_yaw_rate=float((m["yaw_err_deg"][:k] <= 5).mean()),
                yaw_err_deg_mean=float(m["yaw_err_deg"][:k].mean()), yaw_err_deg_median=float(np.median(m["yaw_err_deg"][:k])),
                d_xy_mean=float(m["d_xy"][:k].mean()), tilt_deg_mean=float(m["tilt_deg"][:k].mean()), fail_rate=float(m["fail"][:k].mean()),
                wall_used_rate=float((m["wall"][:k].max(1) > 0).mean()), n_transitions_mean=float(m["n_transitions"][:k].mean()),
                max_f_robot_max=float(m["max_f_robot"][:k].max()), max_f_wall_max=float(m["max_f_wall"][:k].max()),
                physics_violation_rate=float(m["physics_violation"][:k].mean()), unsafe_impulse_rate=float(m["unsafe_impulse"][:k].mean()),
                yaw_progress_mean=float(m["yaw_progress"][:k].mean()))
    return summ, out


def record_video(cfg_kw, P, seed, path, title, steps=200, backend="physx_cpu", atlas=None):
    """Replay a plan on a 1-env render environment (its own outcome is shown in the label). Orientation goals are replayed on the GPU
    backend they were planned on (CPU PhysX resolves the edge press differently)."""
    env = make_env(1, backend, render=True, **cfg_kw)
    u = env.unwrapped
    fg = json.loads((CFG_DIR / "finger_geometry.json").read_text())
    runner = PlanRunner(env, u.dims, fg); runner.set_atlas(atlas)
    env.reset(seed=int(seed))
    runner.set_plans(torch.as_tensor(P[None]))
    frames = []
    info = None
    for t in range(steps):
        obs, r, term, trunc, info, a = runner.step()
        if t % 2 == 0:
            frames.append(label(frame(env), [title, f"t={t/20:.1f}s phase={int(runner.phase[0])} yaw_err={float(info['yaw_err_deg'][0]):.1f} deg f_robot={float(info['f_robot'][0]):.1f}N f_wall={float(info['f_wall'][0]):.1f}N",
                                             f"success={bool(info['success'][0])} fail={bool(info['fail'][0])} ({'GPU' if backend == 'physx_cuda' else 'CPU'} replay, seed {seed})"]))
    write_mp4(path, frames, fps=10)
    env.close()
    return dict(success=bool(info["success"][0]), yaw_err_deg=float(info["yaw_err_deg"][0]), fail=bool(info["fail"][0]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cuboid", default="cuboid_01")
    ap.add_argument("--effector", default="jaw")
    ap.add_argument("--wall", default="wall")
    ap.add_argument("--methods", nargs="+", default=["functional", "goal_only", "trajectory_only", "direct_contact"],
                    help="functional | functional_wrench (functional cost, first push seeded by the teacher's measured drive wrench) | task_informed (same cost, functions from the goal, no teacher) | goal_only | trajectory_only | direct_contact")
    ap.add_argument("--proposer", default="agent", choices=["agent", "enumerator"])
    ap.add_argument("--pop", type=int, default=64)
    ap.add_argument("--iters", type=int, default=6)
    ap.add_argument("--K", type=int, default=2)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--heldout", type=int, default=32)
    ap.add_argument("--teacher", default=None, help="teacher record dir (default: synthetic_<cuboid>)")
    ap.add_argument("--tag", default="")
    ap.add_argument("--no-video", action="store_true")
    ap.add_argument("--backend", default="cuda", choices=["cuda", "cpu"], help="cuda: one batched GPU env; cpu: process pool of CPU envs")
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--steps", type=int, default=None, help="rollout length (default 200 for the jaw, 260 for tools: longer transits)")
    ap.add_argument("--dist-max", type=float, default=0.16, help="upper bound of the push distance per phase (m)")
    ap.add_argument("--starts", type=int, default=1, help="starts per candidate plan inside the CEM (cost = mean); pop/starts unique plans per iteration")
    ap.add_argument("--wvm-top", type=int, default=8, help="wvm_*: number of LP-feasible candidates that seed the first phase")
    ap.add_argument("--config", default=None, help="scene variant yaml (default configs/contact_redistribution/cube_v0.yaml)")
    ap.add_argument("--lp-rising-push", action="store_true", help="LP: side pushes may rise with the face (no downward pad drag); default keeps the flat-push drag model")
    ap.add_argument("--require-fixture", action="store_true", help="M: measured fixture contact during the main rotating phase (VM/WVM levels)")
    ap.add_argument("--v-axis", action="store_true", help="add V's rotation-axis constraint to the cost (orientation goals)")
    ap.add_argument("--m-transitions", default="raw", choices=["raw", "debounced"], help="contact transitions counted for M: raw flickers or debounced (>= 0.25 s)")
    ap.add_argument("--wvm-phases", default="first", choices=["first", "repeat"], help="LP prior on the first phase only, or on every phase through the predicted rotations")
    ap.add_argument("--wvm-rank", default="force", choices=["force", "margin"], help="order of the LP-feasible candidates that seed the search")
    ap.add_argument("--wvm-prior", default="top", choices=["top", "families", "mixture", "robust"], help="WVM prior: top-N LP candidates, the best two per (kind, face) family (one shared Gaussian), or a per-family mixture")
    ap.add_argument("--atlas", default=None, help="mesh contact atlas for a non-box object: mesh:<stl path>[:ry90]; patches become the contact candidates")
    ap.add_argument("--goal-yaw", type=float, default=None, help="goal yaw in degrees (default: config)")
    ap.add_argument("--goal", default=None, help="orientation goal: flip:<x|y>:<deg> (tumble about a body axis); default: yaw goal")
    ap.add_argument("--phases", default="auto", choices=["auto", "yaw", "general"], help="phase inference: general = any rotation axis (DexCanvas)")
    a = ap.parse_args()
    if a.config:
        os.environ["BDEX_CONFIG"] = str(Path(a.config).resolve())     # env + spawned pool workers load the scene variant
    cfg = load_config()
    if a.steps is None:
        a.steps = 260 if a.effector.startswith("tool:") else 200
    if a.K > 2:
        a.steps = max(a.steps, 100 * a.K)
    gtag = "" if a.goal is None else "_" + a.goal.replace(":", "")
    out = Path("results/contact_redistribution/plans") / f"{a.cuboid}_{a.effector.replace(':', '-')}_{a.wall}{gtag}{a.tag}"
    out.mkdir(parents=True, exist_ok=True)
    tdir = Path(a.teacher) if a.teacher else TEACHER / f"synthetic_{a.cuboid}"
    rec = TeacherRecord.load(tdir / "teacher_record.json")
    crop = None
    if rec.source == "human_video":
        from bdex.contact_redistribution.teacher_import import crop_to_rotation
        rec, crop = crop_to_rotation(rec, float(np.deg2rad(cfg["task"]["goal_yaw_deg"])))
        print("teacher window", crop, flush=True)
    if a.phases == "general" or (a.phases == "auto" and (rec.source == "dexcanvas" or "DexCanvas" in rec.notes)):
        from bdex.contact_redistribution.dexcanvas_import import infer_phases_general
        phases = infer_phases_general(rec)
    else:
        phases = infer_phases(rec)
    tsum = PL.teacher_summary(rec, phases)
    req = PL.required_functions(phases)
    cfg_kw = dict(cuboid=a.cuboid, effector=a.effector, wall=a.wall)
    if a.goal_yaw is not None:
        cfg_kw["goal_yaw_deg"] = a.goal_yaw
    if a.goal is not None:
        cfg_kw["goal"] = a.goal
    from bdex.contact_redistribution.sim_pool import BatchedSim, PoolSim
    atlas_obj, atlas_d = None, None
    if a.atlas:
        import trimesh
        from bdex.contact_redistribution.contacts import ContactAtlas
        parts = a.atlas.split(":"); mesh = trimesh.load(parts[1], force="mesh")
        if len(parts) > 2 and parts[2] == "ry90":
            mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
        mesh.apply_translation(-mesh.centroid)
        atlas_obj = ContactAtlas.from_mesh(mesh); atlas_d = atlas_obj.runner_dict()
        (out / "atlas.json").write_text(json.dumps(atlas_obj.to_dict(), indent=1))
        print(f"atlas: {len(atlas_obj.contacts)} patches, {int(sum(atlas_d['pushable']))} pushable", flush=True)
    if a.backend == "cpu":
        sim = PoolSim(dict(cfg_kw, atlas=atlas_d) if atlas_d else cfg_kw, a.pop, a.workers, steps=a.steps)
    else:
        env_ = make_env(a.pop, "physx_cuda", render=False, **cfg_kw); env_._bdex_atlas = atlas_d
        sim = BatchedSim(env_, steps=a.steps)
    fg = json.loads((CFG_DIR / "finger_geometry.json").read_text())
    sources = PL.student_sources(cfg, a.wall, a.effector)
    graphs = PL.agent_propose(sources, req, phases) if a.proposer == "agent" else PL.enumerate_graphs(sources, req)
    req_task = PL.task_required_functions("flip" if a.goal else "yaw")
    graphs_task = PL.agent_propose(sources, req_task, phases) if a.proposer == "agent" else PL.enumerate_graphs(sources, req_task)
    seeds_h = list(range(cfg["eval"]["heldout_seeds_start"], cfg["eval"]["heldout_seeds_start"] + a.heldout))
    results = dict(cuboid=a.cuboid, effector=a.effector, wall=a.wall, proposer=a.proposer, goal_yaw_deg=(float(a.goal.split(":")[2]) if a.goal else cfg_kw.get("goal_yaw_deg", cfg["task"]["goal_yaw_deg"])), goal=a.goal, required_functions=req, teacher=str(tdir),
                   graphs=[g.to_dict() for g in graphs], config=a.config, require_fixture=a.require_fixture, lp_rising_push=a.lp_rising_push, wvm_prior=a.wvm_prior, budget=dict(pop=a.pop, iters=a.iters, K=a.K, rollouts=a.pop * a.iters, steps=a.steps, dist_max=a.dist_max, starts=a.starts,
                               executor="v3c: force-limited push (40 N), compliant arm for orientation goals, 6 faces + top press + elevation"),
                   git=git_rev(), teacher_source=rec.source, teacher_crop=crop, methods={})
    results["required_functions_task"] = req_task
    # (W, V, M) specs for the wvm_* methods: teacher (extracted), task (from the goal), shuffled (mirrored teacher); LP-feasible candidates
    wvm_specs, wvm_cands = {}, {}
    if any(mm.startswith("wvm_") for mm in a.methods):
        from bdex.contact_redistribution.wvm import extract_wvm, shuffle_wvm, wvm_from_task
        from bdex.contact_redistribution.contacts import ContactAtlas
        from bdex.contact_redistribution.feasibility import screen_phase
        goal_type = "flip" if a.goal else "yaw"
        axis_signed = np.asarray(getattr(sim, "goal_axis_signed", [0, 0, 1.0]), float)
        angle = float(sim.goal_yaw)
        dims = np.asarray(sim.dims, float); mass = float(getattr(sim, "mass", 0.3))
        t_spec = extract_wvm(rec, phases)
        if not t_spec.phases:
            print("teacher has no rotating phase for WVM; falling back to the task spec", flush=True); t_spec = wvm_from_task(goal_type, axis_signed, angle, dims, mass, a.wall)
        task_ref = wvm_from_task(goal_type, axis_signed, angle, dims, mass, a.wall).phases[0]["W_required"]

        def adapt(spec):
            """Teacher spec -> the student's object: the main rotating phase first; W_required recomputed from the STUDENT's geometry
            (tau_min = its own gravity moment about the pivot), keeping the teacher's dynamic headroom ratio tau_max/tau_min and its
            drift bound scaled by object size; V axis/tip/angle from the student's goal; M as extracted."""
            ph = sorted(spec.phases, key=lambda p: -p["V"]["angle_rad"])
            spec.phases = ph
            scale = float(max(dims) / max(rec.object_dims))
            for p in spec.phases:
                W = p.get("W_required") or {}
                if W:
                    ratio = (W["tau_max"] / W["tau_min"]) if W.get("tau_min", 0) > 1e-6 else 3.0
                    W["tau_min"] = task_ref["tau_min"]; W["tau_max"] = task_ref["tau_min"] * float(np.clip(ratio, 1.0, 4.0))
                    W["translation_bound_m"] = float(p["V"].get("translation_m", 0.0)) * scale + 0.02; W["source"] = "teacher headroom x student geometry"
                p["V"]["translation_m"] = float(p["V"].get("translation_m", 0.0)) * scale
            return spec
        # the student's own goal direction replaces the teacher's axis in V (the demonstration may turn the other way); W and M are kept
        for ph in t_spec.phases:
            ph["V"]["axis_world"] = axis_signed.tolist(); ph["V"]["tip_world"] = (np.cross(axis_signed, [0, 0, 1.0]) / (np.linalg.norm(np.cross(axis_signed, [0, 0, 1.0])) + 1e-9)).tolist() if goal_type == "flip" else [1.0, 0, 0]
            ph["V"]["angle_rad"] = abs(angle)
        atlas = atlas_obj if atlas_obj is not None else ContactAtlas.from_box(dims.tolist())
        Rw0 = np.eye(3); pw0 = np.array([cfg["task"]["start_xy"][0], cfg["task"]["start_xy"][1], dims[2] / 2])
        for src in ("teacher", "task", "shuffled"):
            for level in ("V", "VM", "WVM"):
                mname = f"wvm_{src}_{level}"
                if mname not in a.methods:
                    continue
                if src == "task":
                    spec = wvm_from_task(goal_type, axis_signed, angle, dims, mass, a.wall, level=level)
                elif src == "teacher":
                    spec = extract_wvm(rec, phases, level=level) if extract_wvm(rec, phases).phases else wvm_from_task(goal_type, axis_signed, angle, dims, mass, a.wall, level=level)
                    spec = adapt(spec)
                    for ph in spec.phases:
                        ph["V"]["axis_world"] = axis_signed.tolist(); ph["V"]["tip_world"] = t_spec.phases[0]["V"]["tip_world"]; ph["V"]["angle_rad"] = abs(angle)
                else:
                    spec = adapt(shuffle_wvm(extract_wvm(rec, phases, level=level)))
                    for ph in spec.phases:   # mirrored: the teacher's constraints for the opposite direction, applied to this goal
                        ph["V"]["angle_rad"] = abs(angle)
                        if goal_type == "flip":
                            ph["V"]["axis_world"] = (-axis_signed).tolist(); ph["V"]["tip_world"] = (-np.asarray(t_spec.phases[0]["V"]["tip_world"])).tolist()
                        else:
                            ph["V"]["axis_world"] = (-axis_signed).tolist()
                spec_d = spec.to_dict(); wvm_specs[mname] = spec_d
                ph0 = spec_d["phases"][0]
                if level == "WVM":
                    cands = screen_phase(ph0["W_required"], ph0["V"], ph0.get("M", {}), atlas, Rw0, pw0, a.wall, cfg, mass, effector=a.effector, goal_type=goal_type, top_n=a.wvm_top, rising_push=a.lp_rising_push)
                    feas = [c.to_dict() for c in cands if c.feasible]
                    if a.wvm_rank == "margin" and feas:      # rank by LP slack (largest first) instead of minimal force: E1 and the tool runs showed minimal-force picks marginal contacts
                        feas.sort(key=lambda c: (-c["margin"], c["F"]))
                    if a.wvm_prior == "robust" and feas:
                        # robust ranking (E1): re-screen under sampled perturbations of the object pose (+-3 mm), friction (+-0.1), mass (+-10 %)
                        # and the required moment (+-10 %); rank by the fraction of samples in which the candidate stays feasible, then by force
                        rng = np.random.default_rng(1234); n_s = 16; hits = {c["cid"]: 0 for c in feas}; fsum = {c["cid"]: 0.0 for c in feas}
                        import copy as _copy
                        for _ in range(n_s):
                            cfg_p = _copy.deepcopy(cfg); cub_p = cfg_p["cuboids"][a.cuboid]
                            dmu = float(rng.uniform(-0.1, 0.1)); cub_p["static_friction"] = max(0.05, cub_p["static_friction"] + dmu); cub_p["dynamic_friction"] = max(0.05, cub_p["dynamic_friction"] + dmu)
                            W_p = dict(ph0["W_required"]); sc = float(rng.uniform(0.9, 1.1)); W_p["tau_min"] = W_p["tau_min"] * sc; W_p["tau_max"] = max(W_p["tau_max"] * sc, W_p["tau_min"])
                            pw_p = pw0 + np.array([rng.uniform(-0.003, 0.003), rng.uniform(-0.003, 0.003), 0.0])
                            cs = screen_phase(W_p, ph0["V"], ph0.get("M", {}), atlas, Rw0, pw_p, a.wall, cfg_p, mass * float(rng.uniform(0.9, 1.1)), effector=a.effector, goal_type=goal_type, top_n=a.wvm_top, rising_push=a.lp_rising_push)
                            d1, d2 = float(rng.uniform(-0.003, 0.003)), float(rng.uniform(-0.003, 0.003))   # contact-point shift on the surface
                            for c in cs:
                                if c.cid in hits and c.feasible and footprint_ok(c, dims, a.effector, d1, d2):
                                    hits[c.cid] += 1; fsum[c.cid] += c.F
                        for c in feas:
                            c["p_feasible"] = hits[c["cid"]] / n_s; c["F_mean"] = (fsum[c["cid"]] / hits[c["cid"]]) if hits[c["cid"]] else c["F"]
                        feas.sort(key=lambda c: (-c["p_feasible"], c["F_mean"]))
                        print(f"{mname}: robust ranking over {n_s} samples; top p_feasible " + ", ".join(f"{c['p_feasible']:.2f}" for c in feas[:8]), flush=True)
                    wvm_cands[mname] = feas
                    print(f"{mname}: {len(wvm_cands[mname])} LP-feasible candidates; top: " + ", ".join(f"{c['kind']} f{c['face']} s{c['s']:+.1f} h{c['h']:.2f} ({c['F']:.1f} N)" for c in wvm_cands[mname][:4]), flush=True)
                else:
                    wvm_cands[mname] = []
        results["wvm_specs"] = wvm_specs; results["wvm_candidates"] = {k: v[:16] for k, v in wvm_cands.items()}
    results["drive_wrench"] = tsum.get("drive_wrench")
    print("teacher drive wrench:", tsum.get("drive_wrench"), flush=True)
    results["graphs_task"] = [g.to_dict() for g in graphs_task]
    for method in a.methods:
        per_graph = []
        glist = [PL.ContactGraph("wvm", [s_.source_id for s_ in sources], {}, "wvm: constraints, no graph enumeration", "wvm")] if method.startswith("wvm_") else (graphs_task if method in ("task_informed", "wrench_informed") else graphs)
        for g in glist:
            if method in ("goal_only", "trajectory_only", "direct_contact") and g is not graphs[0]:
                # baselines do not use functional assignments: one unconstrained run (the graph is irrelevant to their cost)
                continue
            pc = PL.PlannerConfig(method=method, K=a.K, pop=a.pop, iters=a.iters, seed=a.seed, steps=a.steps, dist_max=a.dist_max, starts=a.starts,
                                  wvm=wvm_specs.get(method), candidates=wvm_cands.get(method), top_n=a.wvm_top, prior_mode=a.wvm_prior, phase_prior=a.wvm_phases, m_transitions=a.m_transitions, v_axis=a.v_axis, require_fixture=a.require_fixture, atlas=atlas_d)
            pf = out / f"{method}_{g.graph_id.replace('+', '_')}.json"
            if pf.exists():      # resume: a finished (method, graph) run is reused, never recomputed
                sp = StudentPlan.load(pf)
                per_graph.append(dict(graph=g.graph_id, cost=sp.predicted["cost"], planning_success=bool(sp.predicted["planning_rollout"]["success"]),
                                      heldout=sp.measured["heldout"], time_s=sp.meta["time_s"], P=[[p["face"], p["s"], p["h"], p["delta"], p["dist"], p["speed"], p.get("psi", 0.0), p.get("elev", 0.0)] for p in sp.phases]))
                print(f"== {method} {g.graph_id}: resumed from {pf}", flush=True)
                continue
            pl = PL.CEMPlanner(sim, cfg, fg, pc, g, phases=phases, teacher=tsum)
            best = pl.optimize()
            summ, per_env = heldout_verify(pl, best["P"], seeds_h)
            sp = StudentPlan(plan_id=f"{method}_{g.graph_id}", graph=g.to_dict(), effector=a.effector,
                             phases=[dict(face=int(p[0]), s=float(p[1]), h=float(p[2]), delta=float(p[3]), dist=float(p[4]), speed=float(p[5]), psi=float(p[6]) if len(p) > 6 else 0.0, elev=float(p[7]) if len(p) > 7 else 0.0) for p in best["P"]],
                             method=method, predicted=dict(cost=best["cost"], planning_rollout=best["m"], cem_log=best["log"], rollouts_to_first_success=best.get("rollouts_to_first_success"),
                                                           n_success_rollouts=best.get("n_success_rollouts"), per_rollout_success=best.get("per_rollout_success")),
                             measured=dict(heldout=summ, per_env=per_env), meta=dict(seed=a.seed, budget=results["budget"], time_s=best["time_s"], git=results["git"]))
            sp.save(pf)
            per_graph.append(dict(graph=g.graph_id, cost=best["cost"], planning_success=bool(best["m"]["success"]), heldout=summ, time_s=best["time_s"], P=best["P"].tolist()))
            print(f"== {method} {g.graph_id}: cost {best['cost']:.3f} plan-success {best['m']['success']} heldout {summ['success_rate']:.2f} yaw {summ['yaw_err_deg_mean']:.1f}", flush=True)
        if not per_graph:
            print(f"== {method}: no candidate graph provides every required function with these sources; skipped", flush=True)
            continue
        bestg = min(per_graph, key=lambda r: r["cost"])
        results["methods"][method] = dict(per_graph=per_graph, best_graph=bestg["graph"], heldout=bestg["heldout"], planning_success=bestg["planning_success"], P=bestg["P"])
        (out / "plans.json").write_text(json.dumps(results, indent=1))
    sim.close()
    if not a.no_video:
        vd = out / "videos"; vd.mkdir(exist_ok=True)
        for method, r in results["methods"].items():
            # replay the first held-out start the plan succeeded on (so a success is shown when there is one), else the first start
            succ = r["heldout"].get("per_env", {}).get("success") if isinstance(r["heldout"].get("per_env"), dict) else None
            vseed = seeds_h[0]
            try:
                pf = out / f"{method}_{r['best_graph'].replace('+', '_')}.json"
                pe = json.loads(pf.read_text())["measured"]["per_env"].get("success", [])
                ok_idx = [i for i, s_ in enumerate(pe) if s_]
                vseed = seeds_h[ok_idx[0]] if ok_idx else seeds_h[0]
            except Exception:
                pass
            vbackend = "physx_cuda" if (a.goal and a.backend == "cuda") else "physx_cpu"
            v = record_video(cfg_kw, np.array(r["P"], np.float32), vseed, vd / f"{method}.mp4", f"{method} / {r['best_graph']} / {a.cuboid} {a.effector} {a.wall}", steps=a.steps, backend=vbackend, atlas=atlas_d)
            r["video"] = dict(path=str(vd / f"{method}.mp4"), **v)
        (out / "plans.json").write_text(json.dumps(results, indent=1))
    print(json.dumps({m: dict(best_graph=r["best_graph"], heldout_success=r["heldout"]["success_rate"], yaw=r["heldout"]["yaw_err_deg_mean"]) for m, r in results["methods"].items()}, indent=1))


if __name__ == "__main__":
    main()
