"""Shadow decision suite (Phase 2.10): frozen candidate sets from the planner's own decisions on development trials, every candidate labelled by
simulation from the saved decision state (offline diagnostic only; no deployed controller reads these labels).

collect: run controller --ctrl closed loop on manifest trials; at each of the first --decisions decisions save the measured state, the goal and the
         full scored candidate set, and execute every candidate in the simulator from the saved state with the execution rules of the planner
         (closed-loop intention, force reflex, at most intent_timeout ticks), then back the tool off 5 cm and let the object settle (up to 20 ticks).
         Label = masked goal error after settling (deg + 600 deg/m), the rotation and position parts, and whether it is within tolerance at rest.
         The trial then continues with the controller's own choice. Output results/oplay210/shadow/<suite>/<trial id>.pkl (atomic).
score:   rescore the stored candidate sets with any controller of CONTROLLERS.json (same candidates, its own models and score) and report, per decision
         set where at least one candidate is within tolerance (a "winnable" set): share winnable, top-1 within-tolerance rate, mean regret of the
         top-1 to the best label (deg-equivalent), by family and fixture count.
  python scripts/v210/shadow210.py collect --manifest dev --ids ... --ctrl base29 --suite s1
  python scripts/v210/shadow210.py score --suite s1 --ctrl base29 tw ... --out results/oplay210/shadow/s1_score.json"""
from __future__ import annotations

import argparse, json, os, pickle, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

from opportunistic_play.bench210.eval210 import load_ctrl, run_trial, TB
from opportunistic_play.bench210.goals210 import GoalSpec, DEG_PER_M, TOL_DEG, TOL_M, V_REST, W_REST
from opportunistic_play.common import wxyz_to_R, geodesic_deg
from opportunistic_play.contacts.extract import PAIR_IDX, aggregate_pairs
from opportunistic_play.envs.robot_controller import MedianReflex


def label(pl, cands, goal, n_settle=20):
    """Execute each candidate from the saved state; returns list of dicts (e, eR, ep, ok, ticks)."""
    env = pl.env; u = env.unwrapped; saved = u.get_state_dict(); com_b = np.asarray(pl.obj.hull.center_mass, float); out = []
    for c in cands:
        u.set_state_dict(saved); m = u.measure(); agg = aggregate_pairs(m); reflex = MedianReflex()
        it = dict(wps=c["wps"], until=c["until"], jaw=c["jaw"], family=c["family"], expected=c["expected"], target_patch=c["target_patch"], meta=c["meta"], ticks=0, k=0, trail=[], actions=np.asarray(c["actions"]))
        T = int(pl.c.get("intent_timeout", 90))
        while it["ticks"] < T and it["wps"] is not None:
            pl._progress(it, m, bool(agg["active"][PAIR_IDX["robot"]])); cc = pl.gen.from_waypoints(m, it["wps"][it["k"]:], it["jaw"], it["family"], it["expected"], it["until"], it["target_patch"], it["meta"])
            if cc is None or pl._done(it, m):
                break
            for a in cc["actions"][:2]:
                a = np.asarray(a, np.float32).copy()
                if pl.mask_jaw:
                    a[6] = 0.0
                env.step(torch.as_tensor(reflex(a, m))[None]); m = u.measure(); agg = aggregate_pairs(m); it["ticks"] += 1; it["touch_n"] = it.get("touch_n", 0) + 1 if bool(agg["active"][PAIR_IDX["robot"]]) else 0
            it["trail"].append(np.asarray(m["tcp_p"]).copy()); nb = max(1, pl.c["stall_ticks"] // 2)
            if len(it["trail"]) > nb and np.linalg.norm(it["trail"][-1] - it["trail"][-1 - nb]) < 0.003 and it["k"] == len(it["wps"]) - 1:
                break
        th = c["meta"].get("theta"); Rt = wxyz_to_R(m["tcp_q"]); rp = np.asarray(m["tcp_p"], float) - (0.05 * wxyz_to_R(m["q"]).apply(np.asarray(th["a"], float)) if th is not None else 0.0); rp[2] += 0.03
        for k in range(8 + n_settle):
            if k < 8:
                cc = pl.gen.from_waypoints(m, [(rp, Rt)], it["jaw"], it["family"], it["expected"], it["until"], it["target_patch"], it["meta"]); a = cc["actions"][0] if cc is not None else np.zeros(7, np.float32)
            else:
                a = np.zeros(7, np.float32)
                if np.linalg.norm(m["v"]) < V_REST / 2 and np.linalg.norm(m["w"]) < W_REST / 2 and k > 10:
                    break
            a = np.asarray(a, np.float32).copy()
            if pl.mask_jaw:
                a[6] = 0.0
            env.step(torch.as_tensor(a)[None]); m = u.measure()
        Rc = wxyz_to_R(m["q"]); com = np.asarray(m["p"], float) + Rc.apply(com_b); eR, ep = goal.errors(com, Rc); rest = np.linalg.norm(m["v"]) < V_REST and np.linalg.norm(m["w"]) < W_REST
        out.append(dict(e=float(eR * goal.mask_R + DEG_PER_M * ep * goal.mask_p), eR=float(eR), ep=float(ep), ok=bool(rest and eR <= TOL_DEG and ep <= TOL_M), ticks=int(it["ticks"]), lost=bool(abs(m["p"][0]) > 0.4 or abs(m["p"][1]) > 0.4)))
    u.set_state_dict(saved)
    return out


def collect(a):
    M = json.loads(Path(f"docs/cross_effector_wm_2_10/MANIFEST_{a.manifest}.json").read_text()); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}; C, wm, pom = load_ctrl(a.ctrl); C["name"] = a.ctrl
    out = Path("results/oplay210/shadow") / a.suite; out.mkdir(parents=True, exist_ok=True)
    import opportunistic_play.planning.mpc210 as P
    for i in a.ids:
        f = out / f"{i}.pkl"
        if f.exists():
            continue
        D = []; orig = P.MPC210._score28
        def hooked(self, cands, m, agg, modes, R_goal, eff_index):
            J, A, info = orig(self, cands, m, agg, modes, R_goal, eff_index)
            if len(D) < a.decisions:
                t0 = time.time(); L = label(self, cands, self.goal); D.append(dict(m={k: (np.array(v) if isinstance(v, np.ndarray) else v) for k, v in m.items() if k != "contacts"}, contacts=m["contacts"], R_plan=R_goal.as_quat(), goal_p=(None if self.goal.p is None else np.asarray(self.goal.p)), goal_R=(None if self.goal.R is None else self.goal.R.as_quat()), cands=cands, J=np.asarray(J), labels=L, z_rest=self.z_rest, t_label=time.time() - t0, source=[c["meta"].get("source") for c in cands]))
            return J, A, info
        P.MPC210._score28 = hooked
        try:
            r = run_trial(dict(T[i], seed=0), C, wm, pom, out)
        finally:
            P.MPC210._score28 = orig
        body = dict(trial=T[i], ctrl=a.ctrl, result={k: r[k] for k in ("success", "invalid_start", "n_actions", "eR_final", "ep_final")}, decisions=D)
        tmp = Path(str(f) + ".tmp"); pickle.dump(body, open(tmp, "wb")); os.replace(tmp, f)
        print(i, len(D), "decisions", sum(any(l["ok"] for l in d["labels"]) for d in D), "winnable", f"{sum(d['t_label'] for d in D):.0f}s", flush=True)


def score(a):
    from opportunistic_play.envs.cube_scene import make_env
    from opportunistic_play.envs.effectors import EffectorGeometry
    from opportunistic_play.planning.eval28 import object_spec
    from opportunistic_play.planning.mpc28 import make_planner
    split = json.loads(TB.read_text()); files = sorted((Path("results/oplay210/shadow") / a.suite).glob("*.pkl")); res = {}
    if a.part:
        k, n = map(int, a.part.split("/")); files = files[k::n]
    models = {c: load_ctrl(c) for c in a.ctrl}
    for f in files:
        B = pickle.load(open(f, "rb")); t = B["trial"]
        if not B["decisions"]:
            continue
        boxes = t.get("boxes") or None; fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None
        env = make_env(t["tool"], step=fx is not None, object_spec=object_spec(split, t["asset"]), fixtures=fx); u = env.unwrapped; g = EffectorGeometry(t["tool"])
        for name, (C, wm, pom) in models.items():
            if wm is not None:
                wm.set_object(u.obj); wm.ensure_effector(t["tool"])
            pl = make_planner(C["policy"], env, u, g, u.obj, t["tool"], wm, None, dict(C["planner"], mpc210=True, fixture_set=True), rng=np.random.default_rng(0), mask=g.fixed_aperture is not None, pom=pom); pl.reset()
            for di, d in enumerate(B["decisions"]):
                goal = GoalSpec(p=d["goal_p"], R=(R.from_quat(d["goal_R"]) if d["goal_R"] is not None else None)); pl.set_goal(goal); pl.z_rest = d["z_rest"]; m = dict(d["m"], contacts=d["contacts"]); Rp = R.from_quat(d["R_plan"])
                cands = [dict(c) for c in d["cands"]]; pl.c["cem_n"] = 0
                J = np.asarray(pl._score210(cands, m, Rp)[0]) if (C["policy"] == "pom" and not getattr(pom, "is_om29", False)) else np.asarray(pl._score28(cands, m, aggregate_pairs(m), None, Rp, 0)[0])
                if C.get("planner", {}).get("retry"):
                    pass
                L = d["labels"]; e = np.array([l["e"] for l in L]); ok = np.array([l["ok"] for l in L]); k = int(np.argmin(J[:len(L)]))
                res.setdefault(name, []).append(dict(trial=t["id"], family=t["family"], n_fix=t["n_fix"], rot_kind=t.get("rot_kind"), dec=di, winnable=bool(ok.any()), top1_ok=bool(ok[k]), regret=float(e[k] - e.min()), share_ok=float(ok.mean())))
        env.close()
    S = {}
    for name, rows in res.items():
        def agg(rs):
            w = [r for r in rs if r["winnable"]]; return dict(n=len(rs), winnable=len(w), top1_ok=sum(r["top1_ok"] for r in w), regret=round(float(np.mean([r["regret"] for r in rs])), 2) if rs else None, base_rate=round(float(np.mean([r["share_ok"] for r in w])), 3) if w else None)
        S[name] = dict(all=agg(rows), **{fam: agg([r for r in rows if r["family"] == fam]) for fam in ("reorientation", "reposition", "repose")}, **{f"n{k}": agg([r for r in rows if r["n_fix"] == k]) for k in (0, 1, 2)}, flip=agg([r for r in rows if r["rot_kind"] == "flip"]))
    print(json.dumps(S, indent=1))
    if a.out:
        Path(a.out).write_text(json.dumps(dict(summary=S, rows=res), indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode"); ap.add_argument("--manifest", default="dev"); ap.add_argument("--ids", nargs="*"); ap.add_argument("--ctrl", nargs="+", default=["base29"]); ap.add_argument("--suite", default="s1"); ap.add_argument("--decisions", type=int, default=3); ap.add_argument("--out"); ap.add_argument("--part", default=None, help="k/n: score every n-th file starting at k")
    a = ap.parse_args()
    if a.mode == "collect":
        a.ctrl = a.ctrl[0]; collect(a)
    else:
        score(a)
