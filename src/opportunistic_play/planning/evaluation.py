"""Closed-loop evaluation in the REAL simulator: observe -> plan over the learned model -> execute the prefix -> observe.
Fixed goal set (yaw-90, yaw-180, flip-90) and held-out initial states; success = geodesic error <= 30 deg (secondary 15 deg)
held for >= 0.3 s with the cube on the table. Records per-tick errors, predicted vs actual orientation, planner stats and
optional videos and candidate traces."""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import R_to_wxyz, dump_json, face_up_front, geodesic_deg, manifest, wxyz_to_R
from opportunistic_play.contacts.archive import ContactArchive
from opportunistic_play.contacts.extract import aggregate_pairs, label_modes
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.envs.effectors import EFFECTOR_IDS, EffectorGeometry, effector_index
from opportunistic_play.envs.robot_controller import DT, SafetyMonitor, force_reflex
from opportunistic_play.play.candidate_generator import CandidateGenerator
from opportunistic_play.play.collector import rest_quats
from opportunistic_play.planning.cem_mpc import CEMPlanner, RandomCandidatePolicy, SimOracleModel, StaticPolicy

GOAL_CLASSES = {
    "yaw90": [("z", 90.0), ("z", -90.0)],
    "yaw180": [("z", 180.0)],
    "flip90": [("x", 90.0), ("x", -90.0), ("y", 90.0), ("y", -90.0)],
}
# held-out initial states: resting-face index (modulo the object's number of stable faces), yaw (deg), xy offset. Play uses random
# yaws / offsets; these specific values are fixed. (For the cube: 0 red, 1 orange, 2 blue, 3 green, 4 white, 5 yellow face DOWN.)
EVAL_STARTS = [(5, 12.0, (0.01, -0.02)), (1, -33.0, (-0.02, 0.015)), (3, 58.0, (0.015, 0.02)),
               (4, -77.0, (-0.015, -0.015)), (2, 101.0, (0.0, 0.025)), (0, -140.0, (0.02, 0.0)),
               (5, 166.0, (-0.025, 0.01)), (1, 41.0, (0.01, 0.01)), (3, -8.0, (-0.01, -0.025)), (4, 125.0, (0.025, -0.01))]


# long-horizon goal classes (Phase 2.2): two consecutive face changes (object upside down) and a face change followed by a quarter yaw.
# "x+z" = a rotation about x by the angle, then +90 deg about world z. 360 deg about one axis is the identity and 270 = -90, so they are not goals.
GOAL_CLASSES_LONG = {
    "flip180": [("x", 180.0), ("y", 180.0)],
    "flip90_yaw90": [("x+z", 90.0), ("y+z", 90.0), ("x+z", -90.0), ("y+z", -90.0)],
}


def goal_set(n_starts: int, seed: int = 0, classes: dict | None = None):
    """Deterministic list of (start_name, yaw_deg, xy, goal_class, axis, angle) trials: every goal class per start."""
    rng = np.random.default_rng(seed); trials = []
    for si in range(n_starts):
        s = EVAL_STARTS[si % len(EVAL_STARTS)]
        yaw = s[1] + (0 if si < len(EVAL_STARTS) else float(rng.uniform(-180, 180)))
        for gc, opts in (classes or GOAL_CLASSES).items():
            ax, ang = opts[int(rng.integers(len(opts)))]
            trials.append(dict(start=s[0], yaw_deg=float(yaw), xy=list(s[2]), goal_class=gc, axis=ax, angle_deg=float(ang)))
    return trials


def start_pose(trial, obj):
    rq = list(rest_quats(obj).values()); q0 = wxyz_to_R(rq[int(trial["start"]) % len(rq)]); Rs = R.from_euler("z", trial["yaw_deg"], degrees=True) * q0
    p = np.array([-0.10 + trial["xy"][0], 0.0 + trial["xy"][1], 0.03])
    return p, R_to_wxyz(Rs), Rs


def goal_rotation_for(trial, Rs: R) -> R:
    ax = trial["axis"]
    if "+" in ax:                                                    # composite: flip about the first axis, then +90 deg yaw about world z
        a1, a2 = ax.split("+")
        return R.from_euler(a2, 90.0, degrees=True) * R.from_euler(a1, trial["angle_deg"], degrees=True) * Rs
    return R.from_euler(ax, trial["angle_deg"], degrees=True) * Rs


def run_eval(effector, fixture, out_dir, wm=None, archive=None, policy="cem", n_starts=10, max_actions=150, cfg=None, seed=0, video_every=0,
             record_candidates_trials=2, step_spec=None, planner_cfg=None, verbose=True, label=None, object_spec=None, fixtures=None, library=None, goals="standard"):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    env = make_env(effector, step=fixture == "step", render=video_every > 0, step_spec=step_spec, object_spec=object_spec, fixtures=fixtures); u = env.unwrapped
    g = EffectorGeometry(effector); edge = u.cube_edge; obj = u.obj
    if wm is not None and hasattr(wm, "set_object"):
        wm.set_object(obj)                                                     # the model's object-frame features follow the evaluated object (Phase 2.7)
    generic = bool(cfg) and str(cfg.get("generator", "families")) == "generic"
    if generic:                                                   # Phase 2.2: generic contact-screw proposals + effect library (empirical prior, retrieval)
        from opportunistic_play.play.effect_library import EffectLibrary
        from opportunistic_play.play.generic_primitives import GenericContactGenerator
        gen = GenericContactGenerator(g, obj, horizon=15, step=None, rng=rng, lib=library if library is not None else EffectLibrary(obj))
        gen.lib.obj = obj
        if cfg.get("effect_library", {}).get("model", False) and len(gen.lib) >= 40:
            t_fit = time.time(); gen.lib.fit_model(steps=int(cfg["effect_library"].get("model_steps", 800)), seed=seed)
            if verbose:
                print(f"[eval] skill-effect model fitted on {len(gen.lib)} records in {time.time() - t_fit:.0f} s", flush=True)
    else:
        gen = CandidateGenerator(g, obj, horizon=15, step=None, rng=rng)
    mask = g.fixed_aperture is not None
    reflex = bool((cfg or {}).get("force_reflex", False))
    ex_cfg = dict((cfg or {}).get("executor", {}) or {}); ex_mode = str(ex_cfg.pop("mode", "off"))
    executor = None
    if ex_mode != "off":                                              # Phase 2.3 gate 2: event-guarded contact-phase executor below the primitive
        from opportunistic_play.planning.contact_executor import ContactPhaseExecutor
        executor = ContactPhaseExecutor(obj, mode=ex_mode, cfg=ex_cfg)
    if policy.startswith("skill_"):
        planner_cfg = {k: v for k, v in (planner_cfg or {}).items() if k not in ("candidates", "iterations", "elites", "horizon", "execute", "sigma0", "frac_snippets", "frac_geometric")} | dict(cfg.get("skill_mpc", {}) if cfg else {})
    trials = goal_set(n_starts, seed=1234, classes={"standard": None, "long": GOAL_CLASSES_LONG, "all": {**GOAL_CLASSES, **GOAL_CLASSES_LONG}, "flip": {"flip90": GOAL_CLASSES["flip90"]}, "yaw": {"yaw90": GOAL_CLASSES["yaw90"], "yaw180": GOAL_CLASSES["yaw180"]}}[goals])
    if generic and verbose:
        print(f"[eval] generic generator; effect library {len(gen.lib)} records, effectors {gen.lib.summary()['effectors']}", flush=True)
    results = []; vids = []; traces = []
    t_wall = time.time()
    for ti, tr in enumerate(trials):
        p0, q0, Rs = start_pose(tr, obj); R_goal = goal_rotation_for(tr, Rs)
        u.set_start(p0, q0, 0.0); env.reset(seed=1000 + ti); gen.step = u.step_geometry()
        if policy == "cem":
            pl = CEMPlanner(wm, g, gen, archive, edge, u.step_geometry(), cfg=planner_cfg, rng=np.random.default_rng(seed * 1000 + ti), mask_jaw=mask,
                            record_candidates=ti < record_candidates_trials)
        elif policy == "play_mpc":      # PlayPolicy-style: N play proposals (archive snippets + geometric contact candidates), best predicted goal reward, execute prefix
            pl = CEMPlanner(wm, g, gen, archive, edge, u.step_geometry(), cfg=dict(planner_cfg or {}, candidates=128, iterations=1, frac_snippets=0.5, frac_geometric=0.5, sigma0=0.0),
                            rng=np.random.default_rng(seed * 1000 + ti), mask_jaw=mask, record_candidates=ti < record_candidates_trials)
        elif policy == "oracle":        # diagnostic upper bound: real simulator as the model, small CEM budget
            pl = CEMPlanner(SimOracleModel(env, obj), g, gen, archive, edge, u.step_geometry(), cfg=dict(planner_cfg or {}, candidates=16, iterations=2, w_U=0.0),
                            rng=np.random.default_rng(seed * 1000 + ti), mask_jaw=mask, record_candidates=False)
        elif policy.startswith("skill_"):   # Phase 2.1 primitive-level MPC: skill_model | skill_template | skill_random | skill_oracle
            from opportunistic_play.planning.skill_mpc import SkillMPC
            mode = policy.split("_", 1)[1]
            hyb = mode == "hybrid"; mode = "model" if hyb else mode
            if hyb:
                planner_cfg = dict(planner_cfg or {}, w_template=1.0)
            elif mode == "model":
                planner_cfg = dict(planner_cfg or {}, w_template=0.0, w_library=0.0)    # model only: no hand-template and no library prior
            model = SimOracleModel(env, obj) if mode in ("oracle", "sim") else wm
            pl = SkillMPC(model, g, gen, archive, obj, u.step_geometry(), cfg=dict(({"candidates": 8} if mode == "oracle" else {}), **(planner_cfg or {})), rng=np.random.default_rng(seed * 1000 + ti),
                          mask_jaw=mask, mode=mode, env=env, record=ti < record_candidates_trials)
        elif policy == "random":
            pl = RandomCandidatePolicy(gen, archive, np.random.default_rng(seed * 1000 + ti), mask_jaw=mask)
        else:
            pl = StaticPolicy()
        pl.reset(); safety = SafetyMonitor(); safety.reset()
        if executor is not None:
            executor.reset()
        m = u.measure(); agg = aggregate_pairs(m); modes, conf = label_modes(None, agg, m["w"], DT); prev = agg
        th0 = geodesic_deg(wxyz_to_R(m["q"]), R_goal)
        th_hist = [th0]; pred_hist = []; dis_hist = []; frames = []; hold = 0; t_succ30 = None; t_succ15 = None; hold15 = 0; reason = None
        q_hist = [m["q"].tolist()]; p_hist = [m["p"].tolist()]; tcp_hist = [m["tcp_p"].tolist()]
        n_act = 0; plan_time = []
        while n_act < max_actions:
            t0 = time.time(); acts, info = pl.plan(m, agg, modes, R_goal, (wm.ensure_effector(effector) if (wm is not None and hasattr(wm, 'ensure_effector')) else 0)); plan_time.append(time.time() - t0)
            for k, a in enumerate(acts):
                if mask:
                    a = np.array(a, np.float32); a[6] = 0.0
                if executor is not None:
                    a = executor.filter(a, m, agg)
                if reflex:
                    a = force_reflex(a, m)
                env.step(torch.as_tensor(np.asarray(a, np.float32))[None]); n_act += 1
                m = u.measure(); agg = aggregate_pairs(m); modes, conf = label_modes(prev, agg, m["w"], DT); prev = agg
                th = geodesic_deg(wxyz_to_R(m["q"]), R_goal); th_hist.append(th)
                q_hist.append(m["q"].tolist()); p_hist.append(m["p"].tolist()); tcp_hist.append(m["tcp_p"].tolist())
                if info.get("th_pred") is not None and k < len(info["th_pred"]):
                    pred_hist.append(float(info["th_pred"][k]))
                else:
                    pred_hist.append(float("nan"))
                dis_hist.append(float(info.get("disagreement", np.nan)))
                on_table = m["p"][2] < 0.10 and abs(m["p"][0]) < 0.4 and abs(m["p"][1]) < 0.4
                hold = hold + 1 if (th <= 30.0 and on_table) else 0; hold15 = hold15 + 1 if (th <= 15.0 and on_table) else 0
                if hold >= 3 and t_succ30 is None:
                    t_succ30 = n_act
                if hold15 >= 3 and t_succ15 is None:
                    t_succ15 = n_act
                if video_every and n_act % video_every == 0:
                    im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); frames.append(np.asarray(im)[..., :3].copy())
                reason = safety.check(m)
                if reason or n_act >= max_actions:
                    break
            if reason:
                break
        ff = face_up_front(wxyz_to_R(m["q"]))
        res = dict(trial=ti, **tr, th0_deg=th0, th_final_deg=th_hist[-1], th_best_deg=float(min(th_hist)), success30=t_succ30 is not None, success15=t_succ15 is not None,
                   t_success30=t_succ30, t_success15=t_succ15, n_actions=n_act, reason=reason, displacement_m=float(np.linalg.norm(m["p"][:2] - p0[:2])),
                   final_top=ff["top"][0], final_front=ff["front"][0], th_hist=th_hist, th_pred=pred_hist, disagreement=dis_hist, plan_time_s=float(np.mean(plan_time)) if plan_time else 0.0,
                   q_hist=q_hist, p_hist=p_hist, tcp_hist=tcp_hist, q_goal=R_to_wxyz(R_goal).tolist(), video_every=video_every)
        results.append(res)
        if frames:
            import imageio
            vd = out / "video"; vd.mkdir(exist_ok=True)
            fn = vd / f"trial{ti:02d}_{tr['goal_class']}_{'ok' if res['success30'] else 'fail'}.mp4"
            imageio.mimwrite(fn, frames, fps=max(1, int(round(10 / video_every))), codec="libx264", quality=7); vids.append(str(fn))
            res["video"] = str(fn)
        if policy in ("cem", "play_mpc") and pl.record and pl.trace:
            traces.append(dict(trial=ti, goal_class=tr["goal_class"], steps=pl.trace, th_hist=th_hist))
        if policy.startswith("skill_"):
            res["n_decisions"] = pl.n_decisions; res["n_aborts"] = pl.n_aborts
        if executor is not None:
            res["executor_phases"] = dict(executor.counts); res["executor_mode"] = ex_mode
        if policy.startswith("skill_") and getattr(pl, "record", False) and pl.trace:
            traces.append(dict(trial=ti, goal_class=tr["goal_class"], decisions=pl.trace, th_hist=th_hist))
        if verbose:
            print(f"[eval {effector}/{fixture}/{policy}] trial {ti} {tr['goal_class']} th0={th0:.0f} final={th_hist[-1]:.0f} best={min(th_hist):.0f} "
                  f"succ30={res['success30']} t={t_succ30} reason={reason} plan {res['plan_time_s']*1000:.0f} ms", flush=True)
    env.close()
    summ = summarize(results)
    dump_json(dict(manifest=manifest(cfg or {}, effector=effector, fixture=fixture, policy=policy, seed=seed, n_trials=len(results), max_actions=max_actions, label=label, object_spec=(object_spec if object_spec is not None else (cfg or {}).get("object"))),
                   summary=summ, trials=results, videos=vids, wall_s=time.time() - t_wall), out / "eval.json")
    if traces:
        dump_json(traces, out / "candidate_traces.json")
    if verbose:
        print(json.dumps(summ["overall"]), flush=True)
    return summ


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (p, (c - h) / d, (c + h) / d)


def summarize(results):
    def block(rs):
        n = len(rs); k30 = sum(r["success30"] for r in rs); k15 = sum(r["success15"] for r in rs)
        p30 = wilson(k30, n); p15 = wilson(k15, n)
        return dict(n=n, k30=k30, k15=k15, sr30=p30[0], sr30_ci=[p30[1], p30[2]], sr15=p15[0], sr15_ci=[p15[1], p15[2]],
                    median_final_deg=float(np.median([r["th_final_deg"] for r in rs])) if rs else None, median_best_deg=float(np.median([r["th_best_deg"] for r in rs])) if rs else None,
                    median_th0_deg=float(np.median([r["th0_deg"] for r in rs])) if rs else None,
                    median_t_success30=float(np.median([r["t_success30"] for r in rs if r["t_success30"] is not None])) if k30 else None,
                    safety_failures=sum(1 for r in rs if r["reason"]), mean_plan_ms=float(1000 * np.mean([r["plan_time_s"] for r in rs])) if rs else 0.0)
    out = dict(overall=block(results), by_goal={})
    for gc in GOAL_CLASSES:
        out["by_goal"][gc] = block([r for r in results if r["goal_class"] == gc])
    return out
