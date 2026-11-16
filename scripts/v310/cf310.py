"""Phase 3.10 counterfactual dual-graph collection CF310 (PLAN_310 §C): executor-aligned, same-state candidate sets at training roots.
One job = one TRAIN310 trial (training-split object and tool, the trial's drawn G39 grasp, randomized physics with decomposition mass, its
fixture, convex-decomposition collision). Fine graph: every simulated state reached is kept as a node with its full simulator state (root
lineage recorded). Macro graph: each edge is one complete execution of a v38 primitive by the deployed feedback executor (exec38).
At each decision the planner's DEPLOYED route pool (Planner310.pool: same proposer, quotas, IK walk and filters as the anchor; staged goal
as deployed: orientation first for repose) is built at the current node and EVERY candidate is executed from the saved state; all outcomes
are kept (the counterfactual group). The next node is drawn globally from the job's archive: 0.5 the best child of the current group (on-policy
continuation toward the trial goal), 0.3 a uniformly drawn archived node (global reset, visit cap 2), 0.2 the least-visited node.
Test-retest: two random candidates per decision are executed a second time from the same saved state (restore310 showed same-state outcomes
are history dependent; this measures the label noise at scale). Every simulated tick is charged (branches, retests, settling).
Rows use the planner's own feature function (Planner38._x_row, 157) and seg38's 27 targets, endpoint and 5 flags, so the macro model reads
them unchanged; grp = one counterfactual group. Output results/phase_3_10/data/cf310/<trial>.npz + .json (atomic; existing outputs skipped).
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 python scripts/v310/cf310.py --ids <id> ... [--D 4]"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "scripts/v310"); sys.path.insert(0, "src")
import eval310 as E
from eval310 import E38, CAT, object_spec, R_to_wxyz, settle, GoalSpec, PhysicalToolGeometry, wxyz_to_R, make_rigid_env, DR, R, ObjectModel, Planner310, aggregate_pairs, object_collision_mode
from opportunistic_play.graph213.binning import node_of
from opportunistic_play.phase38.exec38 import run_primitive
from opportunistic_play.phase38.prims38 import ENDPOINTS, FAMILIES, PRIMS38_SHA, u_json

EP_IDX = {e: i for i, e in enumerate(ENDPOINTS)}; FAIL = ("lost", "safety", "aborted", "timeout", "no_contact"); OUT = Path("results/phase_3_10/data/cf310"); CF_VERSION = "cf310_v1"


def targets(rec):
    g = rec["graph"]; q0 = rec["q0"]; p0 = np.asarray(rec["p0"], float); Rb = wxyz_to_R(q0).inv(); R1 = wxyz_to_R(g["q1"]); R2 = wxyz_to_R(g["q2"])
    tcp0 = np.asarray(rec["tcp0"][0]); Rt0 = wxyz_to_R(rec["tcp0"][1]); tcp_e = np.asarray(rec["end"]["tcp_p"]); Rte = wxyz_to_R(rec["end"]["tcp_q"])
    return np.concatenate([(Rb * R1).as_rotvec(), Rb.apply(np.asarray(g["p1"]) - p0), (Rb * R2).as_rotvec(), Rb.apply(np.asarray(g["p2"]) - p0), Rb.apply(tcp_e - tcp0), (Rt0.inv() * Rte).as_rotvec(), Rb.apply(rec["end"]["v"]), Rb.apply(rec["end"]["w"]), [np.log1p(rec["ticks"]), np.log1p(rec["settle_ticks"]), rec["effect"]["tilt_peak"] / 90.0]]).astype(np.float32)


def run_job(t, D, seed=0):
    tool = t["tool"] if t["tool"].startswith("ycb:") else f"ycb:{t['tool']}"; G = CAT["grasps"][t["grasp_id"]]; TL = CAT["tools"][tool]; split = json.loads(E38.TB.read_text()); boxes = t.get("boxes") or None
    fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None; t0 = time.time()
    env = make_rigid_env(tool, np.asarray(G["T_GT"], float), grasp_width=G["width"], tool_collision=TL["collision"], object_spec=DR.sim_spec(object_spec(split, t["asset"]), t.get("phys")), fixtures=fx, **DR.env_kw(t.get("phys"))); u = env.unwrapped
    try:
        q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(t["entry_k"]) + 31 * seed)
        for _ in range(3):
            u.step(torch.zeros(1, 7))
        tc = u.tool_contacts() if hasattr(u, "tool_contacts") else []
        if sorted({c["role"] for c in tc if c["role"] in ("cube", "table", "fixture", "hand", "finger", "nest")}):
            return None, dict(id=t["id"], status="init_collision")
        ok_s, n_s = settle(env, u); m = u.measure(); g = PhysicalToolGeometry(tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); obj = ObjectModel.from_spec(DR.nominal_spec(object_spec(split, t["asset"]), t["phys"]))
        tol = {k: float(t[k]) for k in ("tol_deg", "tol_m", "tol2_deg", "tol2_m") if t.get(k) is not None}; R_goal = R.from_quat(t["q_goal_xyzw"]) if t.get("q_goal_xyzw") is not None else None; p_goal = np.asarray(t["p_goal_xy"], float) if t.get("p_goal_xy") is not None else None
        goal = GoalSpec(p=p_goal, R=R_goal, **tol); goal_A = GoalSpec(p=None, R=R_goal, **tol) if (goal.mask_R and goal.mask_p) else None; bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in (boxes or [])]
        rng = np.random.default_rng(int(hashlib.sha256((t["id"] + ":cf310").encode()).hexdigest()[:8], 16)); pl = Planner310(env, u, g, obj, bx, goal, None, None, None, "ours38", dict(n_first=2, variants=0), rng); com_b = np.asarray(obj.hull.center_mass, float)
        arch = [dict(state=u.get_state_dict(), depth=0, parent=None, visits=0, node=node_of(obj, m, bx))]; cur = 0; rows = []; groups = []; retest = []; charged = int(n_s); X = []; Y = []; FL = []; EP = []; FAM = []; GRP = []; E38s = []; AUX = []
        for d in range(D):
            nd = arch[cur]; nd["visits"] += 1; u.set_state_dict(nd["state"]); u.agent.controller.reset(); m = u.measure(); agg = aggregate_pairs(m); Rc = wxyz_to_R(m["q"]); com = np.asarray(m["p"]) + Rc.apply(com_b)
            gl = goal
            if goal_A is not None:
                eR_, _ = goal.errors(com, Rc); gl = goal_A if eR_ / goal.tol_deg > 0.8 else goal
            pl.set_goal(gl); mt, cands = pl.pool(m, agg); saved = u.get_state_dict(); n_src = node_of(obj, m, bx); outs = []; gid = f"{t['id']}|{d}|{cur}"
            for i, (uu, pr) in enumerate(cands):
                rec, _, end = run_primitive(env, u, g, obj, bx, uu, saved, log=False); charged += int(rec.get("charged", 0))
                if rec["endpoint"] == "entry_fail":
                    outs.append(None); continue
                R2 = wxyz_to_R(rec["graph"]["q2"]); p2 = np.asarray(rec["graph"]["p2"]); eR, ep = gl.errors(p2 + R2.apply(com_b), R2); e38 = float(eR * gl.mask_R + 600.0 * ep * gl.mask_p)
                n_dst = node_of(obj, dict(q=rec["graph"]["q2"], p=rec["graph"]["p2"]), bx); fc = bool(n_src["cell"] != n_dst["cell"] and rec["effect"]["rest"])
                X.append(pl._x_row(mt, uu)); Y.append(targets(rec)); FL.append(np.array([float(fc), float(rec["handoff"]), float(rec["end"]["in_contact"]), float(rec["end"]["step_contact"]), float(rec["effect"]["rest"])], np.float32)); EP.append(EP_IDX.get(rec["endpoint"], EP_IDX["aborted"])); FAM.append(FAMILIES.index(uu["family"])); GRP.append(gid); E38s.append(e38)
                AUX.append([float(R_goal.as_quat()[k]) if R_goal is not None else 0.0 for k in range(4)] + ([float(p_goal[0]), float(p_goal[1])] if p_goal is not None else [0.0, 0.0]) + [float(gl.mask_R), float(gl.mask_p), float(tol.get("tol_deg", 30.0)), float(tol.get("tol_m", 0.03))] + list(np.asarray(m["p"], float)) + list(np.asarray(m["q"], float)))
                outs.append(dict(i=i, family=uu["family"], endpoint=rec["endpoint"], e38=round(e38, 2), fc=fc, tilt=round(float(rec["effect"]["tilt_settled"]), 1), charged=int(rec["charged"]), u=u_json(uu)))
                if end is not None and rec["endpoint"] not in FAIL:
                    arch.append(dict(state=end, depth=nd["depth"] + 1, parent=cur, visits=0, node=n_dst, e38=e38))
                outs[-1]["arch"] = len(arch) - 1 if (end is not None and rec["endpoint"] not in FAIL) else None
            for i in rng.choice([o["i"] for o in outs if o is not None], size=min(2, sum(o is not None for o in outs)), replace=False) if any(o is not None for o in outs) else []:
                rec, _, _ = run_primitive(env, u, g, obj, bx, cands[int(i)][0], saved, log=False); charged += int(rec.get("charged", 0))
                if rec["endpoint"] != "entry_fail":
                    R2 = wxyz_to_R(rec["graph"]["q2"]); p2 = np.asarray(rec["graph"]["p2"]); eR, ep = gl.errors(p2 + R2.apply(com_b), R2); o1 = next(o for o in outs if o is not None and o["i"] == int(i))
                    n_dst = node_of(obj, dict(q=rec["graph"]["q2"], p=rec["graph"]["p2"]), bx)
                    retest.append(dict(group=gid, i=int(i), e38_a=o1["e38"], e38_b=round(float(eR * gl.mask_R + 600.0 * ep * gl.mask_p), 2), ep_a=o1["endpoint"], ep_b=rec["endpoint"], fc_a=o1["fc"], fc_b=bool(n_src["cell"] != n_dst["cell"] and rec["effect"]["rest"])))
            ok = [o for o in outs if o is not None and o["arch"] is not None]; groups.append(dict(group=gid, depth=nd["depth"], node=cur, n_cands=len(cands), n_ok=sum(o is not None for o in outs), staged=("A" if gl is goal_A else "full"), outs=outs, src=n_src["key"]))
            r = rng.random()
            if ok and r < 0.5:
                cur = min(ok, key=lambda o: o["e38"] + 30.0 * float(o["endpoint"] in FAIL))["arch"]; groups[-1]["next"] = "best_child"
            else:
                cand = [k for k, a_ in enumerate(arch) if a_["visits"] < 2]
                if not cand:
                    break
                cur = int(rng.choice(cand)) if r < 0.8 else min(cand, key=lambda k: (arch[k]["visits"], -arch[k]["depth"])); groups[-1]["next"] = "global_uniform" if r < 0.8 else "least_visited"
        meta = dict(id=t["id"], status="ok", version=CF_VERSION, executor=PRIMS38_SHA, collision=object_collision_mode(), asset=t["asset"], tool=tool, grasp_id=t["grasp_id"], fixture=t.get("constraint"), family=t["family"], stratum=t.get("stratum"), phys=t["phys"], D=D, n_rows=len(X), n_groups=len(groups), n_arch=len(arch), charged_ticks=charged, wall_s=round(time.time() - t0, 1), groups=groups, retest=retest, prov=E.code_state())
        arr = dict(X=np.stack(X) if X else np.zeros((0, 157), np.float32), Y=np.stack(Y) if Y else np.zeros((0, 27), np.float32), FL=np.stack(FL) if FL else np.zeros((0, 5), np.float32), EP=np.array(EP, np.int64), FAM=np.array(FAM, np.int64), grp=np.array(GRP), e38=np.array(E38s, np.float32), aux=np.array(AUX, np.float32))
        return arr, meta
    finally:
        env.close()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ids", nargs="+", required=True); ap.add_argument("--D", type=int, default=4); a = ap.parse_args(); OUT.mkdir(parents=True, exist_ok=True)
    assert object_collision_mode() == "decomp"
    for i in a.ids:
        f = OUT / f"{i}.json"
        if f.exists():
            continue
        arr, meta = run_job(E38.TRIALS[i], a.D)
        if arr is not None:
            tmp = OUT / f"{i}.tmp.npz"; np.savez_compressed(tmp, **arr); os.replace(tmp, OUT / f"{i}.npz")
        tmp = OUT / f"{i}.json.tmp"; tmp.write_text(json.dumps(E.jsonable(meta))); os.replace(tmp, f)
        print(f"[cf310] {i} {meta.get('status')} rows {meta.get('n_rows')} groups {meta.get('n_groups')} arch {meta.get('n_arch')} ticks {meta.get('charged_ticks')} retest {len(meta.get('retest', []))} {meta.get('wall_s')}s", flush=True)


if __name__ == "__main__":
    main()
