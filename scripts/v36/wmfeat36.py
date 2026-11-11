"""Phase 3.6 selection, step A: world-model rollout features of one (task, tool-grasp configuration) pair WITHOUT executing the task.
The environment is built, the tool mounted and settled and the planner constructed exactly as scripts/v36/eval36.py does (same controller spec,
same world model, same staging: a joint goal is scored under the stage-A orientation-only goal, as the controller would at tick 0). Then ONE planning
decision's proposal + explicit filter chain + world-model scoring is run through the planner's own internals (SkillMPC.plan: _propose28 -> _filters ->
_score, which leaves the ensemble rollout in pl._ro = (rollout, predicted goal error per member / candidate / tick, stage cost)). No action is executed.
Record (atomic, skip existing) -> results/phase_3_6/wmfeat/<set>/<task_id>__<cfg with ':' -> '-'>.json with:
  n_proposed, n_feasible, J_best, J_mean, th_now, pred_min_norm (min over candidates and ticks of the member-mean predicted goal error / th_now),
  pred_end_min, pred_end_mean, pred_end_best (deg), progress_best = (th_now - pred_end_best) / max(th_now, 1), dis_mean, dis_best (ensemble
  disagreement, rad), edge_best, edge_mean (MPC36 scene-geometry edge risk of the predicted end position), filter counters, stage, init_collision,
  and the geometry features of phase35.feat35 (task-level names, no skill parameters).
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v36/wmfeat36.py --set cross_dev --ids x36d_000 x36d_001 --cfgs all
  ... --set deploy --ids d36_000 --cfgs shortlist --k 16          (frozen geometry-only shortlist, results/phase_3_6/selection/shortlist_deploy.json)
  ... --set deploy --ids d36_000 --cfgs 042_adjustable_wrench:g1 031_spoon:g2
Shortlist rule (deploy, geometry only, identical for every learned selector): top-k by the SEL-GEO model of select36 fit (results/phase_3_6/selection/
models.json, key "geo": bootstrap mean - 0.5 std of P(success)) when that file exists; otherwise the declared Phase 3.5 geometry rule
z(tip reach) + z(exposed working part) - 0.5 z(tool mass) + 0.5 z(grasp station) (task independent). The shortlist file is written once and reused."""
import argparse, hashlib, json, os, subprocess, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v33"); sys.path.insert(0, "scripts/v36")
from eval33 import atomic_json, GoalSpec, object_spec, TB, R_to_wxyz, wxyz_to_R, PAIR_IDX, aggregate_pairs, label_modes, PhysicalToolGeometry, DT, settle, make_planner
from eval36 import load_set, C35, CAT, H_MAX
from opportunistic_play.phase35.env35 import make_rigid_env
from opportunistic_play.phase35.feat35 import features, NAMES

SEL = Path("results/phase_3_6/selection"); OUT = Path("results/phase_3_6/wmfeat"); K_SHORT = 16
GEO_NAMES = [n for n in NAMES if n not in ("hfrac", "F_target", "lead")]
WM_NAMES = ["n_proposed", "n_feasible", "feasible_frac", "J_best", "J_mean", "th_now", "pred_min_norm", "pred_end_min", "pred_end_mean", "pred_end_best", "progress_best", "progress_min", "dis_mean", "dis_best", "edge_best", "edge_mean", "init_collision", "stageA"]
CFGS = [g for g, v in CAT["grasps"].items() if CAT["tools"][v["tool"]]["status"] == "ok"]


def commit():
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return None


def geo_rule_scores():
    G = {g: CAT["grasps"][g] for g in CFGS}; z = lambda v: (v - v.mean()) / (v.std() + 1e-9)
    reach = np.array([G[g]["tip_reach_m"] for g in CFGS]); expo = np.array([float((G[g].get("exposed") or {}).get("working", 0.0)) for g in CFGS]); mass = np.array([CAT["tools"][G[g]["tool"]]["mass_kg"] for g in CFGS]); stat = np.array([G[g]["station_frac"] for g in CFGS])
    return dict(zip(CFGS, (z(reach) + z(expo) - 0.5 * z(mass) + 0.5 * z(stat)).tolist()))


def geo_vec(t, gid):
    return features(t, CAT["grasps"][gid]["tool"], gid)[:len(GEO_NAMES)]


def shortlist(T, k):
    """Frozen geometry-only shortlist per deploy task: written once to SEL/shortlist_deploy.json and reused afterwards."""
    f = SEL / "shortlist_deploy.json"
    if f.exists():
        S = json.load(open(f))
        if S["k"] == k:
            return S
        f = SEL / f"shortlist_deploy_k{k}.json"
        if f.exists():
            return json.load(open(f))
    mf = SEL / "models.json"; M = json.load(open(mf)) if mf.exists() else None; geo = (M or {}).get("geo")
    rule = geo_rule_scores(); S = dict(k=k, source=(f"sel_geo:{M['sha'][:12]}" if geo else "rule35_geometry"), frozen=time.strftime("%Y-%m-%d %H:%M CET"), tasks={}, scores={})
    for t in T.values():
        if geo:
            mu, sd = np.array(geo["mu"]), np.array(geo["sd"]); sc = {}
            for g in CFGS:
                z = (np.array(geo_vec(t, g)) - mu) / sd; p = np.array([1 / (1 + np.exp(-(np.r_[z, 1.0] @ np.array(w)))) for w in geo["w"]]); sc[g] = float(p.mean() - 0.5 * p.std())
        else:
            sc = rule
        top = sorted(CFGS, key=lambda g: (-sc[g], g))[:k]; S["tasks"][t["id"]] = top; S["scores"][t["id"]] = {g: round(sc[g], 5) for g in top}
    SEL.mkdir(parents=True, exist_ok=True); atomic_json(S, f); print(f"[wmfeat36] shortlist written {f} source={S['source']} k={k}", flush=True)
    return S


def one_decision(pl, m, agg, modes, R_plan, eff):
    """SkillMPC._plan's proposal / filter / scoring part for one decision (no action executed, no intent kept)."""
    c = pl.c; Rc = wxyz_to_R(m["q"])
    if getattr(pl, "goal", None) is not None and pl.goal.R is not None:
        a_ = Rc.inv().apply([0, 0, -1.0]); b_ = pl.goal.R.inv().apply([0, 0, -1.0]); pl._need_tilt = float(np.degrees(np.arccos(np.clip(a_ @ b_, -1.0, 1.0))))
    else:
        pl._need_tilt = 0.0
    R_goal = R_plan if getattr(pl, "mask_R", True) else Rc
    th_now = float(pl._goal_err(m, Rc, R_goal)); pl.gen.H = c["horizon"]; pl.gen.mpc_mode = True; n_cand = int(c["candidates"])
    pl.gen.env_contact_normal = agg["n_w"][PAIR_IDX["step"]].copy() if bool(agg["active"][PAIR_IDX["step"]]) else None
    props = pl._propose28(m, agg, R_goal, Rc, n_cand + int(c.get("kin_extra", 12))); n_prop = len(props)
    cands = pl._filters(props, m, R_goal, n_cand) if c.get("kin", False) else props[:n_cand]
    if not cands:
        return dict(th_now=th_now, n_proposed=n_prop, n_feasible=0)
    J, A, info = pl._score(cands, m, agg, modes, R_goal, eff); J = np.asarray(J, float); k = int(np.argmin(J)); ro = getattr(pl, "_ro", None)
    out = dict(th_now=th_now, n_proposed=n_prop, n_feasible=len(cands), J_best=float(J[k]), J_mean=float(J.mean()), best_source=cands[k]["meta"].get("source"), best_family=cands[k]["family"], sources=sorted({str(cc["meta"].get("source")) for cc in cands}))
    if ro is not None and ro[1].shape[1] == len(cands):
        thm = np.asarray(ro[1], float).mean(0); dis = np.asarray(ro[0]["disagreement"], float).mean(1); end = np.asarray(ro[0]["cube_p"], float)[:, -1, :2]; d = max(th_now, 1.0)
        out.update(pred_min_norm=float(thm.min() / d), pred_end_min=float(thm[:, -1].min()), pred_end_mean=float(thm[:, -1].mean()), pred_end_best=float(thm[k, -1]), progress_best=float((th_now - thm[k, -1]) / d), progress_min=float((th_now - thm.min()) / d),
                   dis_mean=float(dis.mean()), dis_best=float(dis[k]), pred_end=[round(float(x), 2) for x in thm[:, -1]], J=[round(float(x), 4) for x in J])
        if hasattr(pl, "edge_risk"):
            er = np.asarray(pl.edge_risk(end), float); out.update(edge_best=float(er[k]), edge_mean=float(er.mean()), edge_hits=int((er > 0).sum()))
    return out


def run(t, spec, wm, gid, seed, out_f, short_meta=None):
    tool = CAT["grasps"][gid]["tool"]; G = CAT["grasps"][gid]; TL = CAT["tools"][tool]; T_GT = np.asarray(G["T_GT"], float); split = json.loads(TB.read_text()); boxes = t.get("boxes") or None
    for b in (boxes or []):
        assert abs(b["center"][2] - b["half"][2]) < 1e-4 and 0 < b["center"][2] + b["half"][2] <= H_MAX + 1e-4, f"fixture height out of band: {b}"
    fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None
    task_id = t.get("task_id", t.get("pair_id", t["id"])); geo = dict(zip(GEO_NAMES, [float(x) for x in geo_vec(t, gid)]))
    base = dict(task_id=task_id, trial_id=t["id"], asset=t["asset"], cfg=gid, tool=tool, grasp_family=G["family"], family=t["family"], stratum=t.get("stratum"), n_fix=t["n_fix"], constraint=t.get("constraint"), seed=seed, ctrl=spec["name"], checkpoint=spec.get("wm"), checkpoint_sha=spec.get("wm_sha"),
                catalog_sha=CAT["sha256"], commit=commit(), geo=geo, geo_names=GEO_NAMES, wm_names=WM_NAMES, shortlist=short_meta, generated=time.strftime("%Y-%m-%d %H:%M:%S"))
    env = make_rigid_env(tool, T_GT, grasp_width=G["width"], tool_collision=TL["collision"], object_spec=object_spec(split, t["asset"]), fixtures=fx, render=False); u = env.unwrapped; t_wall = time.time()
    try:
        q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(t["entry_k"]) + 31 * seed)
        for _ in range(3):
            u.step(torch.zeros(1, 7))
        tc = u.tool_contacts() if hasattr(u, "tool_contacts") else []; init_touch = sorted({c["role"] for c in tc if c["role"] in ("cube", "table", "fixture", "hand", "finger", "nest")})
        if init_touch:
            atomic_json(dict(base, init_collision=True, init_touch=init_touch, n_proposed=0, n_feasible=0, wall_s=time.time() - t_wall), out_f); print(f"[wmfeat36] {task_id} {gid} init collision {init_touch}", flush=True); return
        settled, n_settle = settle(env, u); m = u.measure()
        g = PhysicalToolGeometry(tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); obj = u.obj; Rs = wxyz_to_R(m["q"]); com_b = np.asarray(obj.hull.center_mass, float); c0 = np.asarray(m["p"], float) + Rs.apply(com_b)
        R_goal = R.from_quat(t["q_goal_xyzw"]) if t.get("q_goal_xyzw") is not None else None; p_goal = np.asarray(t["p_goal_xy"], float) if t.get("p_goal_xy") is not None else None
        tol = {k: float(t[k]) for k in ("tol_deg", "tol_m", "tol2_deg", "tol2_m") if t.get(k) is not None}; goal = GoalSpec(p=p_goal, R=R_goal, **tol); eR0, ep0 = goal.errors(c0, Rs)
        plcfg = dict(spec["planner"], mpc210=True, fixture_set=True); rng = np.random.default_rng(int.from_bytes(t["id"].encode(), "little") % (2 ** 31) + seed)
        wm.set_object(obj); wm.ensure_effector(tool); wm.freeze_rel = bool(spec.get("freeze_rel", True))
        pl = make_planner(spec["policy"], env, u, g, obj, tool, wm, None, plcfg, rng=rng, mask=False, record=False, pom=None)
        pl.tool_name = tool; pl.set_goal(goal); pl.cf = None; pl.traj = None; pl.reset()
        if spec.get("gen_cfg") and getattr(pl, "gen", None) is not None:
            pl.gen.cfg.update(spec["gen_cfg"])
        stg = spec.get("stage"); stage = "joint" if (goal.mask_R and goal.mask_p) else ("R" if goal.mask_R else "p")
        if stg and goal.mask_R and goal.mask_p:
            goal_A = GoalSpec(p=None, R=R_goal, **tol) if stg.get("order", "R") == "R" else GoalSpec(p=p_goal, R=None, **tol); pl.set_goal(goal_A); stage = "A"
            if stg.get("keep") and stg.get("order", "R") == "R":
                pl.p_keep = (p_goal.copy(), max(float(stg.get("keep_min", 0.06)), float(stg["keep"]) * ep0))
        agg = aggregate_pairs(m); modes, _ = label_modes(None, agg, m["w"], DT); R_plan = R_goal if R_goal is not None else Rs; t_dec = time.time()
        with torch.no_grad():
            d = one_decision(pl, m, agg, modes, R_plan, wm.ensure_effector(tool))
        st = getattr(pl, "stats", {}) or {}
        rec = dict(base, init_collision=False, settled=bool(settled), eR0=float(eR0), ep0=float(ep0), stage=stage, stageA=float(stage == "A"), need_tilt=float(getattr(pl, "_need_tilt", 0.0)), **d, feasible_frac=float(d["n_feasible"] / max(d["n_proposed"], 1)),
                   filters={k: v for k, v in st.items() if isinstance(v, (int, float)) and (k.startswith("f_") or k in ("edge_hits", "kin_seen", "kin_kept", "ws_rej", "sweep_rej"))}, decision_s=time.time() - t_dec, wall_s=time.time() - t_wall)
        atomic_json(rec, out_f)
        print(f"[wmfeat36] {task_id} {gid} {t['family']} {t.get('stratum')} stage={stage} prop={d['n_proposed']} feas={d['n_feasible']} J={d.get('J_best', float('nan')):.3f} th={d['th_now']:.1f} end_best={d.get('pred_end_best', float('nan')):.1f} prog={d.get('progress_best', float('nan')):.2f} dis={d.get('dis_best', float('nan')):.3f} edge={d.get('edge_best', float('nan')):.2f} {rec['wall_s']:.1f}s (dec {rec['decision_s']:.1f}s)", flush=True)
    finally:
        env.close()


def pairs_for(a, T):
    """(task_id, task record, [cfg ids]) for every requested task."""
    out = []; by_task = {}
    for t in T.values():
        by_task.setdefault(t.get("task_id", t.get("pair_id", t["id"])), []).append(t)
    S = shortlist({x[0]["id"]: x[0] for x in by_task.values()}, a.k) if (a.set == "deploy" and a.cfgs == ["shortlist"]) else None
    for i in a.ids:
        ts = by_task.get(i) or ([T[i]] if i in T else None)
        if ts is None:
            raise SystemExit(f"unknown task {i} in set {a.set}")
        t = ts[0]
        if a.cfgs == ["all"]:
            cf = sorted({x["grasp_id"] for x in ts if x.get("grasp_id")}) if a.set != "deploy" else list(CFGS)
        elif a.cfgs == ["shortlist"]:
            cf = S["tasks"][t["id"]]
        else:
            cf = [c if c in CAT["grasps"] else f"{c.split(':')[0]}:{c.split(':')[-1]}" for c in a.cfgs]
        out.append((t.get("task_id", t.get("pair_id", t["id"])), t, cf, (dict(source=S["source"], k=S["k"], cfgs=cf) if S else None)))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="cross_dev", choices=("cross_dev", "cross_test", "deploy", "smoke", "core")); ap.add_argument("--ids", nargs="+", required=True, help="task ids (task_id; a trial id is accepted too)"); ap.add_argument("--cfgs", nargs="+", default=["all"], help="'all' (the task's executed configurations; deploy: all 170), 'shortlist' (deploy) or grasp ids")
    ap.add_argument("--k", type=int, default=K_SHORT); ap.add_argument("--ctrl", default="ours36_w32"); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--out", default=None); a = ap.parse_args()
    T = load_set(a.set); spec = dict(C35[a.ctrl], name=a.ctrl)
    from opportunistic_play.models.wm28 import load_any
    wm = load_any(spec["wm"]); spec["wm_sha"] = hashlib.sha256(open(Path(spec["wm"]) / "ensemble.pt", "rb").read()).hexdigest()[:16]
    if spec.get("wm_sha_expected"):
        assert spec["wm_sha"] == spec["wm_sha_expected"], f"checkpoint hash mismatch {spec['wm_sha']} != {spec['wm_sha_expected']}"
    out = Path(a.out or OUT / a.set); out.mkdir(parents=True, exist_ok=True); times = []
    for task_id, t, cfgs, meta in pairs_for(a, T):
        for gid in cfgs:
            f = out / f"{task_id}__{gid.replace(':', '-')}.json"
            if f.exists():
                continue
            t0 = time.time(); run(t, spec, wm, gid, a.seed, f, meta); times.append(time.time() - t0)
    if times:
        print(f"[wmfeat36] {len(times)} pairs, {np.mean(times):.1f} s/pair (min {min(times):.1f}, max {max(times):.1f})", flush=True)


if __name__ == "__main__":
    main()
