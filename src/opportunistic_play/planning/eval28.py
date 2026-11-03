"""Phase 2.8 closed-loop evaluation on the frozen benchmark (docs/cross_object_2_8/SPLIT.json).
One cell = (target object, held tool, start indices). Differences to planning/evaluation.py, all geometry-generic:
  * start and goal come from the frozen trial table; the object is SETTLED before the goal is fixed (at most 60 ticks; rest = |v| < 5 mm/s and
    |w| < 0.02 rad/s for 3 consecutive control ticks = 150 physics substeps). A start that does not settle, or that drifts more than 15 mm or 8 deg before the first robot contact, is recorded as invalid, scored separately and replaced by the next frozen start of the same goal;
  * goal = frozen relative world rotation applied to the settled orientation; the initial error must exceed 45 deg;
  * success = geodesic error <= 30 deg (15 deg secondary) for 3 consecutive ticks while the object touches table or step (no height constant);
  * a success before the first robot-object contact is a no_contact_success: counted as failure and reported;
  * identical starts for every method; the planner sees only the measured state and the goal rotation.
  python -m opportunistic_play.planning.eval28 --asset 008_pudding_box --tool ycb:013_apple --policy sim --starts 0 1 --out results/oplay28/x"""
from __future__ import annotations

import argparse, json, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import R_to_wxyz, REPO, dump_json, split_file, geodesic_deg, manifest, wxyz_to_R
from opportunistic_play.contacts.extract import aggregate_pairs, label_modes, PAIR_IDX
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.envs.effectors import EffectorGeometry
from opportunistic_play.envs.robot_controller import DT, MedianReflex, SafetyMonitor, force_reflex, robot_force

SPLIT = split_file()
STEP_SPEC = dict(height=0.015, half_x=0.08, half_y=0.03, center_xy=[-0.10, 0.11], mu=0.6, jitter_y=0.0)


def object_spec(split, asset):
    return dict(kind="mesh", asset=asset, name=asset, stable=split["objects"][asset]["poses"])


def settle(env, u, max_ticks=60, need=3):
    """Rest = three consecutive control ticks (150 substeps) below tolerance: a marginally stable object that is still accelerating from zero velocity does not pass."""
    run = 0
    for k in range(max_ticks):
        env.step(torch.zeros(1, 7)); m = u.measure(); run = run + 1 if np.linalg.norm(m["v"]) < 0.005 and np.linalg.norm(m["w"]) < 0.02 else 0
        if run >= need:
            return True, k + 1
    return False, max_ticks


def contact_log(m):
    """Normal force on the object per control tick, for drawing only: [fx, fy, fz, x, y, z] (N, m) of the robot and of the fixture, None without contact. Same impulse-to-force estimate as robot_force."""
    out = []
    for pair in ("robot", "step"):
        C = [c for c in m["contacts"] if c["pair"] == pair]
        if not C:
            out.append(None); continue
        J = np.array([c["J"] for c in C]); f = sum(c["n"] * c["J"] for c in C) * 500.0; x = (np.array([c["x"] for c in C]) * J[:, None]).sum(0) / J.sum(); out.append([round(float(v), 2) for v in f] + [round(float(v), 4) for v in x])
    return out


def run_cell(asset, tool, out_dir, policy="sim", starts=(0, 1), goals=("yaw90", "yaw180", "reorient"), planner=None, wm=None, library=None, max_actions=300, video_every=0, seed=0, record=0, verbose=True, split=None, cam=None, pom=None, trials=None, cf=None, deadline=None, traj=None, fixtures=None, no_fixture=False):
    from opportunistic_play.planning.mpc28 import make_planner
    split = split or json.loads(SPLIT.read_text()); out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    env = make_env(tool, step=not no_fixture, render=video_every > 0, step_spec=STEP_SPEC, object_spec=object_spec(split, asset), fixtures=fixtures, **({"cam": cam} if cam is not None else {})); u = env.unwrapped
    g = EffectorGeometry(tool); obj = u.obj; mask = g.fixed_aperture is not None
    if wm is not None and hasattr(wm, "set_object"):
        wm.set_object(obj)
    frozen = trials is None; trials = [t for t in split["objects"][asset]["trials"] if t["k"] in starts and t["goal"] in goals] if frozen else trials
    results = []; vids = []; traces = []; t_wall = time.time()
    for ti, tr in enumerate(trials):
        if deadline is not None and time.time() > deadline:
            break
        q0 = R.from_quat(tr["q_start_xyzw"]); u.set_start(np.array([*tr["origin_xy"], 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(tr["k"]))
        settled, n_settle = settle(env, u); m = u.measure(); Rs = wxyz_to_R(m["q"])
        R_goal = R.from_rotvec(tr["rotvec_goal_w"]) * Rs; th0 = geodesic_deg(Rs, R_goal)
        pl = make_planner(policy, env, u, g, obj, tool, wm, library, planner or {}, rng=np.random.default_rng(seed * 1000 + 7 * dict(yaw90=0, yaw180=1, reorient=2).get(tr["goal"], 3) + int(tr["k"])), mask=mask, record=ti < record, pom=pom)
        pl.cf = cf; pl.traj = traj; pl.p_goal = tr.get("p_goal"); pl.reset(); safety = SafetyMonitor(); safety.reset(); agg = aggregate_pairs(m); modes, _ = label_modes(None, agg, m["w"], DT); prev = agg
        reflex = MedianReflex() if (planner or {}).get("reflex") == "median" else force_reflex
        clog = [None]; th_hist = [th0]; hold = hold15 = 0; t30 = t15 = None; reason = None; frames = []; n_act = 0; plan_time = []; first_contact = None; peak_f = 0.0
        drifted = False; p_start = np.asarray(m["p"], float).copy(); q_hist = [m["q"].tolist()]; p_hist = [m["p"].tolist()]; tcp_hist = [m["tcp_p"].tolist()]; no_contact_success = False; contact_ticks = 0; env_ticks = 0
        while n_act < max_actions and settled:
            t0 = time.time(); acts, info = pl.plan(m, agg, modes, R_goal, (wm.ensure_effector(tool) if (wm is not None and hasattr(wm, "ensure_effector")) else 0)); plan_time.append(time.time() - t0)
            for a in acts:
                if mask:
                    a = np.array(a, np.float32); a[6] = 0.0
                a = reflex(a, m)
                env.step(torch.as_tensor(np.asarray(a, np.float32))[None]); n_act += 1
                m = u.measure(); agg = aggregate_pairs(m); modes, _ = label_modes(prev, agg, m["w"], DT); prev = agg; clog.append(contact_log(m))
                th = geodesic_deg(wxyz_to_R(m["q"]), R_goal); th_hist.append(th); q_hist.append(m["q"].tolist()); p_hist.append(m["p"].tolist()); tcp_hist.append(m["tcp_p"].tolist())
                if first_contact is None and not any(c["pair"] == "robot" for c in m["contacts"]) and (np.linalg.norm(np.asarray(m["p"]) - p_start) > 0.015 or geodesic_deg(wxyz_to_R(m["q"]), Rs) > 8.0):
                    drifted = True                                               # the object left its start with nothing touching it: the start did not hold
                rc = bool(agg["active"][PAIR_IDX["robot"]]); contact_ticks += int(rc); env_ticks += int(bool(agg["active"][PAIR_IDX["step"]])); peak_f = max(peak_f, robot_force(m))
                if first_contact is None and any(c["pair"] == "robot" for c in m["contacts"]):
                    first_contact = n_act                                        # any measured robot-object contact, however light
                supported = any(c["pair"] in ("table", "step") for c in m["contacts"]) and abs(m["p"][0]) < 0.4 and abs(m["p"][1]) < 0.4
                if tr.get("p_goal") is not None:                                 # a goal with a position: the centre of mass must also be within 3 cm
                    com_ = np.asarray(m["p"], float) + wxyz_to_R(m["q"]).apply(np.asarray(obj.hull.center_mass, float)); supported = supported and float(np.linalg.norm(com_[:len(tr["p_goal"])] - np.asarray(tr["p_goal"], float))) <= 0.03
                hold = hold + 1 if (th <= 30.0 and supported) else 0; hold15 = hold15 + 1 if (th <= 15.0 and supported) else 0
                if hold >= 3 and t30 is None:
                    if first_contact is None:
                        no_contact_success = True; hold = 0
                    else:
                        t30 = n_act
                if hold15 >= 3 and t15 is None and first_contact is not None:
                    t15 = n_act
                if video_every and n_act % video_every == 0:
                    im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); frames.append(np.asarray(im)[..., :3].copy())
                reason = safety.check(m)
                if reason or n_act >= max_actions:
                    break
            if reason or (t30 is not None and n_act - t30 >= 12):
                break                                                            # keep a short hold after success, then stop (saves evaluation time)
        res = dict(trial=ti, **{k: tr[k] for k in ("k", "goal", "pose", "yaw_deg")}, target_pose=tr.get("target_pose"), tilt_deg=tr.get("tilt_deg"), asset=asset, tool=tool, settled=bool(settled), n_settle=n_settle, drifted=drifted, invalid_start=(not settled) or th0 < 45.0 or drifted, th0_deg=th0, th_final_deg=th_hist[-1], th_best_deg=float(min(th_hist)),
                   success30=t30 is not None, success15=t15 is not None, t_success30=t30, t_success15=t15, n_actions=n_act, reason=reason, no_contact_success=no_contact_success, first_contact=first_contact, contact_ticks=contact_ticks, env_ticks=env_ticks, peak_force=peak_f,
                   plan_time_s=float(np.mean(plan_time)) if plan_time else 0.0, n_decisions=getattr(pl, "n_decisions", None), stats=getattr(pl, "stats", None), th_hist=th_hist, q_hist=q_hist, p_hist=p_hist, tcp_hist=tcp_hist, q_goal=R_to_wxyz(R_goal).tolist(), video_every=video_every, contact_log=clog)
        res["replaces"] = tr.get("replaces"); results.append(res)
        if res["invalid_start"] and frozen:                                    # pre-registered rule: the next frozen start of the same goal replaces an invalid start
            used = {(t["k"], t["goal"]) for t in trials}; nxt = [t for t in split["objects"][asset]["trials"] if t["goal"] == tr["goal"] and t["k"] > max(tr["k"], split.get("reserve_from", 0) - 1) and (t["k"], t["goal"]) not in used]
            if nxt:
                trials.append(dict(nxt[0], replaces=int(tr["k"])))
        if frames:
            import imageio
            vd = out / "video"; vd.mkdir(exist_ok=True); fn = vd / f"trial{ti:02d}_{tr['goal']}_{'ok' if res['success30'] else 'fail'}.mp4"
            imageio.mimwrite(fn, frames, fps=max(1, int(round(10 / video_every))), codec="libx264", quality=7); vids.append(str(fn)); res["video"] = str(fn)
        if getattr(pl, "record", False) and getattr(pl, "trace", None):
            traces.append(dict(trial=ti, goal=tr["goal"], decisions=pl.trace, th_hist=th_hist))
        if verbose:
            print(f"[eval28 {asset}/{tool}/{policy}] k{tr['k']} {tr['goal']} th0={th0:.0f} final={th_hist[-1]:.0f} best={min(th_hist):.0f} ok={res['success30']} t={t30} fc={first_contact} ct={contact_ticks} env={env_ticks} F={peak_f:.0f} reason={reason} plan {res['plan_time_s']*1000:.0f} ms", flush=True)
    env.close()
    valid = [r for r in results if not r["invalid_start"]]; k = sum(r["success30"] for r in valid)
    summ = dict(n=len(valid), k30=k, k15=sum(r["success15"] for r in valid), invalid=len(results) - len(valid), no_contact_success=sum(r["no_contact_success"] for r in results), by_goal={gc: [sum(r["success30"] for r in valid if r["goal"] == gc), sum(1 for r in valid if r["goal"] == gc)] for gc in goals},
                mean_plan_ms=float(1000 * np.mean([r["plan_time_s"] for r in results])) if results else 0.0, unsafe=sum(1 for r in results if r["reason"]))
    dump_json(dict(manifest=manifest({}, asset=asset, tool=tool, policy=policy, planner=planner, starts=list(starts), max_actions=max_actions, seed=seed), summary=summ, trials=results, videos=vids, wall_s=time.time() - t_wall), out / "eval.json")
    if traces:
        dump_json(traces, out / "candidate_traces.json")
    if verbose:
        print(json.dumps(summ), flush=True)
    return summ


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--asset", required=True); ap.add_argument("--tool", required=True); ap.add_argument("--policy", default="sim"); ap.add_argument("--starts", type=int, nargs="+", default=[0, 1]); ap.add_argument("--goals", nargs="+", default=["yaw90", "yaw180", "reorient"])
    ap.add_argument("--planner-json", default="{}"); ap.add_argument("--checkpoint", default=None); ap.add_argument("--library", default=None); ap.add_argument("--pom", default=None); ap.add_argument("--out", required=True); ap.add_argument("--max-actions", type=int, default=300); ap.add_argument("--video-every", type=int, default=0); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--record", type=int, default=0)
    a = ap.parse_args(); wm = None; lib = None; pom = None
    if a.pom:
        from opportunistic_play.models.pom28 import POM
        if (Path(a.pom) / "om.pt").exists():
            from opportunistic_play.models.om29 import OM29
            pom = OM29.load(a.pom)
        else:
            pom = POM.load(a.pom)
    if a.checkpoint:
        from opportunistic_play.models.wm28 import load_any
        wm = load_any(a.checkpoint)
    if a.library and a.policy == "legacy":                                     # plain text file of effect_library.json paths (the Phase 2.7 global library)
        from opportunistic_play.objects import ObjectModel
        from opportunistic_play.play.effect_library import EffectLibrary
        split = json.loads(SPLIT.read_text()); lib = EffectLibrary.load_many(Path(a.library).read_text().split(), ObjectModel.from_spec(object_spec(split, a.asset)))
    elif a.library:
        from opportunistic_play.play.library28 import Library28
        lib = Library28.load(a.library)
    run_cell(a.asset, a.tool, a.out, policy=a.policy, starts=tuple(a.starts), goals=tuple(a.goals), planner=json.loads(a.planner_json), wm=wm, library=lib, max_actions=a.max_actions, video_every=a.video_every, seed=a.seed, record=a.record, pom=pom)


if __name__ == "__main__":
    main()
