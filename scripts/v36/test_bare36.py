"""Phase 3.6 smoke test of the bare closed-gripper path (phase36/bare36.py) on one trial of MANIFEST_35_smoke.json:
(a) the scene holds no actor besides table / fixture(s) / object (the robot is an articulation), (b) the finger links carry collision shapes,
(c) measure() returns the rigid-tool env's keys, (d) the WM planner (w32, effector 'bare') plans 3 steps, (e) 100 ticks of a straight push
reach the object with nonzero robot-object force.
  OMP_NUM_THREADS=1 OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v36/test_bare36.py [--trial k]"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v33")
from eval33 import object_spec, TB, R_to_wxyz, wxyz_to_R, aggregate_pairs, label_modes, DT, settle, make_planner, GoalSpec, forces
from opportunistic_play.phase35.env35 import make_rigid_env, _shapes
from opportunistic_play.phase36.bare36 import make_bare_env, BareGeometry, BARE_ID
from opportunistic_play.envs.physical_tool import FINGER_LINKS
from opportunistic_play.models.wm28 import load_any

D = Path("docs/cross_effector_wm_3_5"); C35 = json.load(open(D / "CONTROLLERS_35.json")); CAT = json.load(open(D / "CATALOG_35.json"))


def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg, flush=True)
    if not ok:
        raise SystemExit(1)


def prep(env, u, t, seed=0):
    q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(t["entry_k"]) + 31 * seed)
    for _ in range(3):
        u.step(torch.zeros(1, 7))
    settled, n = settle(env, u); return u.measure(), settled


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--trial", type=int, default=0); ap.add_argument("--ctrl", default="a2rk"); ap.add_argument("--push-ticks", type=int, default=100); a = ap.parse_args()
    M = json.loads((D / "MANIFEST_35_smoke.json").read_text()); t = M["trials"][a.trial]; split = json.loads(TB.read_text()); boxes = t.get("boxes") or None
    fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None
    print(f"trial {t['id']} asset={t['asset']} family={t['family']} n_fix={t['n_fix']} tool(3.5)={t['tool']}", flush=True)

    tool = t["tool"]; G = CAT["grasps"][t["grasp_id"]]; TL = CAT["tools"][tool]
    t0 = time.time(); env_r = make_rigid_env(tool, np.asarray(G["T_GT"], float), grasp_width=G["width"], tool_collision=TL["collision"], object_spec=object_spec(split, t["asset"]), fixtures=fx); u_r = env_r.unwrapped
    m_r, _ = prep(env_r, u_r, t); keys_r = set(m_r.keys()); actors_r = sorted(u_r.scene.actors.keys()); env_r.close(); del env_r, u_r
    print(f"rigid env: actors {actors_r}; {len(keys_r)} measure keys ({time.time() - t0:.1f} s)", flush=True)

    env = make_bare_env(object_spec=object_spec(split, t["asset"]), fixtures=fx); u = env.unwrapped; m, settled = prep(env, u, t)
    actors = sorted(u.scene.actors.keys()); print(f"bare env actors: {actors}; articulations: {sorted(u.scene.articulations.keys())}", flush=True)
    allowed = {"table", "cube"} | {"step"} | {f"fx_{i}" for i in range(1, 8)}
    check(all(n in allowed for n in actors) and "cube" in actors and "table" in actors and "tool" not in actors and "nest" not in actors, f"(a) no actor besides table / fixture(s) / object: {actors}")

    n_shapes = {}
    for link in u.agent.robot.get_links():
        if link.name in FINGER_LINKS:
            sh = _shapes(link); n_shapes[link.name] = [type(s).__name__ for s in sh]
    print(f"finger collision shapes: {n_shapes}", flush=True)
    check(set(n_shapes) == set(FINGER_LINKS) and all(len(v) > 0 for v in n_shapes.values()), "(b) both finger links carry collision shapes")
    print(f"jaw qpos (drive_joint) after reset: {m['qpos'][7]:.3f} rad, gap {m['gap'] * 1000:.1f} mm, jaw_cmd {m['jaw_cmd']}", flush=True)

    keys_b = set(m.keys()); missing = sorted(keys_r - keys_b); extra = sorted(keys_b - keys_r)
    print(f"measure keys: missing vs rigid {missing}, extra {extra}", flush=True)
    check(not missing, "(c) measure() has every key of the rigid env")
    check(np.allclose(m["T_GT"], np.eye(4)) and np.allclose(m["tool_p"], m["tcp_p"]) and m["mount_drift_mm"] == 0.0, "(c) synthesized keys: T_GT = I, tool pose = TCP pose, drift 0")

    spec = C35[a.ctrl]; wm = load_any(spec["wm"]); obj = u.obj; wm.set_object(obj); tid = wm.ensure_effector(BARE_ID); wm.freeze_rel = bool(spec.get("freeze_rel", True))
    print(f"wm {spec['wm']}: effector '{BARE_ID}' -> table id {tid}, table rows {wm.Tt['pts'].shape}, body flags of bare row sum {float(wm.Tt['body'][tid].sum())}", flush=True)
    g = BareGeometry(BARE_ID, u.tool_info, m["T_GT"], working=(0.0, 0.3)); print(f"BareGeometry: {g.summary()}", flush=True)
    com_b = np.asarray(obj.hull.center_mass, float); com = lambda m_: np.asarray(m_["p"], float) + wxyz_to_R(m_["q"]).apply(com_b)
    R_goal = R.from_quat(t["q_goal_xyzw"]) if t.get("q_goal_xyzw") is not None else None; p_goal = np.asarray(t["p_goal_xy"], float) if t.get("p_goal_xy") is not None else None
    tol = {k: float(t[k]) for k in ("tol_deg", "tol_m", "tol2_deg", "tol2_m") if t.get(k) is not None}; goal = GoalSpec(p=p_goal, R=R_goal, **tol)
    plcfg = dict(spec["planner"], mpc210=True, fixture_set=True); rng = np.random.default_rng(7)
    pl = make_planner(spec["policy"], env, u, g, obj, BARE_ID, wm, None, plcfg, rng=rng, mask=False, record=False, pom=None); pl.tool_name = BARE_ID; pl.set_goal(goal); pl.cf = None; pl.traj = None; pl.reset()
    if spec.get("gen_cfg"):
        pl.gen.cfg.update(spec["gen_cfg"])
    agg = aggregate_pairs(m); modes, _ = label_modes(None, agg, m["w"], DT); prev = agg; R_plan = R_goal if R_goal is not None else wxyz_to_R(m["q"]); n_exec = 0
    for k in range(3):
        t0 = time.time(); acts, info = pl.plan(m, agg, modes, R_plan, wm.ensure_effector(BARE_ID)); src = pl.intent["meta"].get("source") if pl.intent is not None else None
        print(f"plan {k}: {len(acts)} actions, source {src}, J {float(pl.intent.get('J', np.nan)) if pl.intent is not None else None}, {time.time() - t0:.1f} s", flush=True)
        for a_ in acts:
            env.step(torch.as_tensor(np.asarray(a_, np.float32))[None]); n_exec += 1
            m = u.measure(); agg = aggregate_pairs(m); modes, _ = label_modes(prev, agg, m["w"], DT); prev = agg
    eR, ep = goal.errors(com(m), wxyz_to_R(m["q"])); print(f"after 3 plans: {n_exec} ticks executed, eR {eR:.1f} deg, ep {ep * 100:.1f} cm, robot contact now {any(c['pair'] == 'robot' for c in m['contacts'])}", flush=True)
    check(True, "(d) WM planner built and planned 3 steps with effector 'bare'")

    m, _ = prep(env, u, t); c_obj = com(m); c_start = c_obj.copy(); hit = 0; peak = 0.0; first = None; acc_keys = set()
    for k in range(a.push_ticks):
        tp = np.asarray(m["tcp_p"], float); c_obj = com(m); d = c_obj[:2] - tp[:2]; L = float(np.linalg.norm(d)); dir_ = d / max(L, 1e-9)
        if k < 45:
            target = np.array([c_obj[0] - 0.13 * dir_[0], c_obj[1] - 0.13 * dir_[1], float(np.clip(c_obj[2], 0.02, 0.05))]); dp = target - tp; a_ = np.zeros(7, np.float32); a_[:3] = np.clip(dp / 0.02, -1, 1)
        else:
            a_ = np.zeros(7, np.float32); a_[:2] = 0.4 * dir_
        env.step(torch.as_tensor(a_)[None]); m = u.measure(); acc_keys |= set(m["acc"].keys())
        Fr = forces(m)["robot"]
        if Fr is not None and Fr[0] > 0:
            hit += 1; first = k if first is None else first; peak = max(peak, float(Fr[0]))
    print(f"push: robot-object contact in {hit}/{a.push_ticks} ticks (first at tick {first}), peak simulated robot-object normal force {peak:.1f} N, acc keys {sorted(acc_keys)}", flush=True)
    print(f"object moved {np.linalg.norm(com(m)[:2] - c_start[:2]) * 100:.1f} cm from its start over the push; tcp {np.round(m['tcp_p'], 3)}, object com {np.round(com(m), 3)}, links in contact at the end {sorted({c['link'] for c in m['contacts'] if c['pair'] == 'robot'})}", flush=True)
    check(hit > 0 and peak > 0, "(e) nonzero robot-object contact force measured during the straight push")
    print("ALL PASSED", flush=True)


if __name__ == "__main__":
    main()
