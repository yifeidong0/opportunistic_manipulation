"""Phase 2.10 closed-loop trials from a frozen manifest (scripts/v210/make_manifest.py), one masked goal for all task families.

Per trial: build the scene (object, held tool, 0-2 fixture boxes), place the start, settle (Phase 2.8 rule), fix the goal relative to the settled
state (rotation applied to the settled orientation, position = settled COM xy + d), run the controller for at most 300 control ticks with the
Phase 2.9 force reflex (median of 3 ticks, 45 N) and the unchanged 80 N safety stop. Success gate: bench210/goals210.py. A start is invalid when it
does not settle, drifts before the first robot contact (15 mm / 8 deg), or begins already within 1.5 tolerances of an orientation goal (45 deg) or
1.5 tolerances of a position goal (7.5 cm); invalid starts are recorded, scored separately and not replaced (same manifest for every controller).
Each trial is written atomically to <out>/<trial id>.json; a finished trial is skipped on resume.
  python -m opportunistic_play.bench210.eval210 --manifest docs/cross_effector_wm_2_10/MANIFEST_dev.json --ids dev_rot_none_00 dev_rot_none_01 --ctrl base29 --out results/oplay210/eval/base29/dev"""
from __future__ import annotations

import argparse, json, os, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

from opportunistic_play.bench210.goals210 import GoalSpec, Gate, DEG_PER_M
from opportunistic_play.common import R_to_wxyz, geodesic_deg, wxyz_to_R
from opportunistic_play.contacts.extract import aggregate_pairs, label_modes, PAIR_IDX
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.envs.effectors import EffectorGeometry
from opportunistic_play.envs.robot_controller import DT, MedianReflex, SafetyMonitor, force_reflex, robot_force
from opportunistic_play.planning.eval28 import object_spec, settle

CTRL = Path(__file__).resolve().parents[3] / "docs" / "cross_effector_wm_2_10" / "CONTROLLERS.json"
CTRL_210B = Path(__file__).resolve().parents[3] / "docs" / "cross_effector_wm_2_11" / "CONTROLLERS_210B.json"   # Phase 2.10b registry, looked up first
TB = Path(__file__).resolve().parents[3] / "docs" / "cross_object_2_8b" / "SPLIT_V3.json"


def invalid_start(settled, drifted, mask_R, eR0, mask_p, ep0):
    """Pre-registered validity: settled, no drift before the first contact, and at least 1.5 tolerances from the goal in every masked part (45 deg, 7.5 cm).
    The position threshold was 2 tolerances (10 cm) until 18:12 on 2026-11-03, which contradicted the manifest's 8-15 cm repose moves; records are re-scored
    from their stored initial errors (DECISIONS_210 12)."""
    return bool((not settled) or drifted or (mask_R and eR0 < 45.0) or (mask_p and ep0 < 0.075))


def atomic_json(obj, path):
    tmp = Path(str(path) + ".tmp"); tmp.write_text(json.dumps(obj, default=lambda x: x.item() if hasattr(x, "item") else (x.tolist() if hasattr(x, "tolist") else str(x)))); os.replace(tmp, path)


def forces(m):
    """Simulated normal force on the object per tick from the reported contact impulses (N), robot and fixtures separately, with the force-weighted
    contact point and summed normal: [|F|, fx, fy, fz, x, y, z] or None. Simulator quantities for drawing; not a sensor."""
    out = {}
    for pair in ("robot", "step"):
        C = [c for c in m["contacts"] if c["pair"] == pair]
        if not C:
            out[pair] = None; continue
        J = np.array([c["J"] for c in C]); f = sum(c["n"] * c["J"] for c in C) * 500.0; x = (np.array([c["x"] for c in C]) * J[:, None]).sum(0) / max(J.sum(), 1e-12)
        out[pair] = [round(float(J.sum() * 500.0), 2)] + [round(float(v), 2) for v in f] + [round(float(v), 4) for v in x]
    return out


def load_ctrl(name):
    reg = json.loads(CTRL_210B.read_text()) if CTRL_210B.exists() else {}
    C = dict(reg[name]) if name in reg else json.loads(CTRL.read_text())[name]; wm = pom = None
    if C.get("om"):
        from opportunistic_play.models.pom28 import POM
        if (Path(C["om"]) / "om.pt").exists():
            from opportunistic_play.models.om29 import OM29
            pom = OM29.load(C["om"])
        else:
            pom = POM.load(C["om"])
    if C.get("checkpoint"):
        from opportunistic_play.models.wm28 import load_any
        wm = load_any(C["checkpoint"])
    return C, wm, pom


def run_trial(t, C, wm, pom, out_dir, max_actions=300, video_every=0, record=False, cam=None, render_size=None, post_success=12):
    """post_success: control ticks run after the validated success before stopping; 12 in Phase 2.10, 0 (stop at once) in Phase 2.10b. A trial may
    give an absolute goal (q_goal_xyzw, p_goal_xy; Phase 2.10b stable random goals) instead of one relative to the settled start, and its own
    tolerances (tol_deg, tol_m, tol2_deg, tol2_m)."""
    from opportunistic_play.planning.mpc28 import make_planner
    split = json.loads(TB.read_text()); boxes = t.get("boxes") or None; fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None
    kw = {"cam": cam} if cam is not None else {}
    if render_size is not None:
        kw["render_size"] = tuple(render_size)
    env = make_env(t["tool"], step=fx is not None, render=video_every > 0, object_spec=object_spec(split, t["asset"]), fixtures=fx, **kw); u = env.unwrapped
    g = EffectorGeometry(t["tool"]); obj = u.obj; mask = g.fixed_aperture is not None; t_wall = time.time()
    if wm is not None and hasattr(wm, "set_object"):
        wm.set_object(obj)
    q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(t["entry_k"]))
    settled, n_settle = settle(env, u); m = u.measure(); Rs = wxyz_to_R(m["q"]); com_b = np.asarray(obj.hull.center_mass, float); com = lambda m_: np.asarray(m_["p"], float) + wxyz_to_R(m_["q"]).apply(com_b)
    c0 = com(m); R_goal = (R.from_rotvec(t["rotvec_goal_w"]) * Rs) if t.get("rotvec_goal_w") is not None else None; p_goal = (c0[:2] + np.asarray(t["d_goal"], float)) if t.get("d_goal") is not None else None
    if t.get("q_goal_xyzw") is not None:
        R_goal = R.from_quat(t["q_goal_xyzw"])
    if t.get("p_goal_xy") is not None:
        p_goal = np.asarray(t["p_goal_xy"], float)
    tol = {k: float(t[k]) for k in ("tol_deg", "tol_m", "tol2_deg", "tol2_m") if t.get(k) is not None}
    goal = GoalSpec(p=p_goal, R=R_goal, **tol); eR0, ep0 = goal.errors(c0, Rs)
    plcfg = dict(C["planner"], mpc210=True, fixture_set=True); seed = int(t.get("seed", 0))
    pl = make_planner(C["policy"], env, u, g, obj, t["tool"], wm, None, plcfg, rng=np.random.default_rng(int.from_bytes(t["id"].encode(), "little") % (2 ** 31) + seed), mask=mask, record=record, pom=pom)
    pl.tool_name = t["tool"]; pl.set_goal(goal); pl.cf = None; pl.traj = None; pl.reset(); safety = SafetyMonitor(); safety.reset(); agg = aggregate_pairs(m); modes, _ = label_modes(None, agg, m["w"], DT); prev = agg
    reflex = MedianReflex() if C["planner"].get("reflex") == "median" else force_reflex; gate = Gate(goal)
    R_plan = R_goal if R_goal is not None else Rs                                                    # MPC210 replaces it by the measured orientation when the goal has none
    log = dict(q=[m["q"].round(5).tolist()], p=[m["p"].round(5).tolist()], com=[c0.round(5).tolist()], tcp=[m["tcp_p"].round(5).tolist()], tcpq=[m["tcp_q"].round(5).tolist()], eR=[round(eR0, 2)], ep=[round(ep0, 4)], F=[forces(m)], dec=[], reflex=[], qpos=[np.round(m["qpos"], 4).tolist()])
    n_act = 0; first_contact = None; drifted = False; p_start = np.asarray(m["p"], float).copy(); reason = None; frames = []; peak_f = 0.0; plan_time = []; contact_ticks = env_ticks = 0
    while n_act < max_actions and settled:
        t0 = time.time(); acts, info = pl.plan(m, agg, modes, R_plan, (wm.ensure_effector(t["tool"]) if (wm is not None and hasattr(wm, "ensure_effector")) else 0)); plan_time.append(time.time() - t0)
        if pl.intent is not None and (not log["dec"] or log["dec"][-1][1] != id(pl.intent)):
            log["dec"].append([n_act, id(pl.intent), pl.intent["meta"].get("source"), round(float(pl.intent.get("J", 0.0)), 3)])
        for a in acts:
            if mask:
                a = np.array(a, np.float32); a[6] = 0.0
            a2 = reflex(a, m)
            if a2 is not a:
                log["reflex"].append(n_act)
            env.step(torch.as_tensor(np.asarray(a2, np.float32))[None]); n_act += 1
            m = u.measure(); agg = aggregate_pairs(m); modes, _ = label_modes(prev, agg, m["w"], DT); prev = agg; Rc = wxyz_to_R(m["q"]); cc = com(m); eR, ep = goal.errors(cc, Rc)
            log["q"].append(m["q"].round(5).tolist()); log["p"].append(m["p"].round(5).tolist()); log["com"].append(cc.round(5).tolist()); log["tcp"].append(m["tcp_p"].round(5).tolist()); log["tcpq"].append(m["tcp_q"].round(5).tolist()); log["eR"].append(round(eR, 2)); log["ep"].append(round(ep, 4)); log["F"].append(forces(m)); log["qpos"].append(np.round(m["qpos"], 4).tolist())
            touch = any(c["pair"] == "robot" for c in m["contacts"])
            if first_contact is None and not touch and (np.linalg.norm(np.asarray(m["p"]) - p_start) > 0.015 or geodesic_deg(Rc, Rs) > 8.0):
                drifted = True
            if first_contact is None and touch:
                first_contact = n_act
            contact_ticks += int(bool(agg["active"][PAIR_IDX["robot"]])); env_ticks += int(bool(agg["active"][PAIR_IDX["step"]])); peak_f = max(peak_f, robot_force(m))
            gate.update(n_act, cc, Rc, m, first_contact is not None)
            if video_every and n_act % video_every == 0:
                im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); frames.append(np.asarray(im)[..., :3].copy())
            reason = safety.check(m)
            if reason or n_act >= max_actions or (post_success == 0 and gate.t1 is not None):
                break
        if reason or (gate.t1 is not None and n_act - gate.t1 >= post_success):
            break
    invalid = invalid_start(settled, drifted, goal.mask_R, eR0, goal.mask_p, ep0)
    eRa, epa = np.array(log["eR"]), np.array(log["ep"])
    res = dict(id=t["id"], asset=t["asset"], tool=t["tool"], family=t["family"], rot_kind=t.get("rot_kind"), direction=t.get("direction"), n_fix=t["n_fix"], recipe=t.get("recipe"), ctrl=C.get("name"),
               settled=bool(settled), n_settle=n_settle, drifted=drifted, invalid_start=bool(invalid), eR0=eR0, ep0=ep0, success=gate.t1 is not None, success_strict=gate.t2 is not None, success_free=gate.t1_free is not None,
               t_success=gate.t1, eR_final=float(eRa[-1]), ep_final=float(epa[-1]), best=float((eRa * goal.mask_R + goal.deg_per_m * epa * goal.mask_p).min()), n_actions=n_act, reason=reason, first_contact=first_contact,
               contact_ticks=contact_ticks, env_ticks=env_ticks, peak_force=peak_f, n_reflex=len(log["reflex"]), plan_ms=float(1000 * np.mean(plan_time)) if plan_time else 0.0, n_decisions=getattr(pl, "n_decisions", None),
               stats={k: v for k, v in (getattr(pl, "stats", None) or {}).items() if k not in ("log", "miss", "shadow")}, q_goal=(R_to_wxyz(R_goal).tolist() if R_goal is not None else None), p_goal=(p_goal.tolist() if p_goal is not None else None),
               wall_s=time.time() - t_wall, log=log, video_every=video_every)
    if record and getattr(pl, "trace", None):
        res["trace"] = pl.trace
    if frames:
        import imageio
        vd = Path(out_dir) / "video"; vd.mkdir(parents=True, exist_ok=True); fn = vd / f"{t['id']}.mp4"; imageio.mimwrite(fn, frames, fps=max(1, int(round(10 / video_every))), codec="libx264", quality=8); res["video"] = str(fn)
    env.close()
    return res


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--manifest", required=True); ap.add_argument("--ids", nargs="+", required=True); ap.add_argument("--ctrl", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--max-actions", type=int, default=300); ap.add_argument("--video-every", type=int, default=0); ap.add_argument("--record", action="store_true"); ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(); M = json.loads(Path(a.manifest).read_text()); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}; out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    C, wm, pom = load_ctrl(a.ctrl); C["name"] = a.ctrl
    for i in a.ids:
        f = out / f"{i}.json"
        if f.exists():
            continue
        t = dict(T[i], seed=a.seed); r = run_trial(t, C, wm, pom, out, a.max_actions, a.video_every, a.record); r["manifest_sha"] = M["sha256"]; r["max_actions"] = a.max_actions; r["ctrl_cfg"] = C; atomic_json(r, f)
        print(f"[eval210 {a.ctrl}] {i} {t['family']} {t.get('rot_kind')} nfix={t['n_fix']} ok={r['success']} inv={r['invalid_start']} eR={r['eR_final']:.0f} ep={100*r['ep_final']:.1f}cm n={r['n_actions']} reason={r['reason']} {r['wall_s']:.0f}s", flush=True)


if __name__ == "__main__":
    main()
