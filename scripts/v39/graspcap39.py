"""Phase 3.9 grasp optimization by repertoire capability (PLAN_39.md §3, H2). For one core tool: K states drawn with the FULL39 generator
under a separate salt (names cap39_<tool>_*), training-split objects only, randomized physics, fixture none / in-domain pool; every G39
grasp of the tool is evaluated on the SAME states: scene built with that grasp, start settled (a start where the tool already touches the
object / table / fixture counts as infeasible), then every proposal of the v38 route pool is executed in the simulator from the saved
state (Planner38.plan_routes_oracle, privileged simulation used only to *design* the grasp choice, never at evaluation time).
Per (grasp, state): e0 = current goal error (deg + 600 x m), best = lowest measured terminal error among candidates without a failure
endpoint, progress = clip((e0 - best) / e0, 0, 1), executable fraction. No DEV39 / LOCKED39 trial or outcome is used.
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v39/graspcap39.py --tool ycb:032_knife --k 8 --out results/phase_3_9/graspcap"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v39"); sys.path.insert(0, "scripts/v38"); sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v33")
os.environ.setdefault("OPLAY_CATALOG", "docs/cross_effector_wm_3_9/CATALOG_39.json")
import manifest39 as M39
import eval38 as E
from scipy.spatial.transform import Rotation as R
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.mpc38 import Planner38
from opportunistic_play.phase39 import dr39 as DR

BAD = ("lost", "safety", "aborted", "timeout", "no_contact")


def states(tool, k):
    """k training-object states for one tool: reorientation (face / yaw alternating), repose, reposition; fixture none / in-domain pool."""
    SP = M39.M.SP; out = []; fams = ["reorientation", "reorientation", "repose", "reposition"]
    for j in range(k):
        fam = fams[j % 4]; pool = None if (j // 4) % 2 == 0 else SP["fixtures"]["id"]
        out += M39.draw39(f"cap39_{tool[4:]}_{j:02d}", SP["targets"]["train"], [tool], fam, pool, 1)
    return [t for t in out if not t.get("excluded")]


def evaluate(t, gid):
    G = M39.CAT39["grasps"][gid]; TL = M39.CAT39["tools"][t["tool"]]; T_GT = np.asarray(G["T_GT"], float); split = json.loads(E.TB.read_text()); boxes = t.get("boxes") or None; ph = t["phys"]
    fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(boxes)] if boxes else None
    env = E.make_rigid_env(t["tool"], T_GT, grasp_width=G["width"], tool_collision=TL["collision"], object_spec=DR.sim_spec(E.object_spec(split, t["asset"]), ph), fixtures=fx, **DR.env_kw(ph)); u = env.unwrapped
    try:
        q0 = R.from_quat(t["q_start_xyzw"]); u.set_start(np.array([*t["origin_xy"], 0.03]), E.R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(t["entry_k"]))
        for _ in range(3):
            u.step(torch.zeros(1, 7))
        tc = u.tool_contacts() if hasattr(u, "tool_contacts") else []
        if any(c["role"] in ("cube", "table", "fixture") for c in tc):
            return dict(feasible=False, reason="init_contact")
        E.settle(env, u); m = u.measure(); g = E.PhysicalToolGeometry(t["tool"], u.tool_info, m["T_GT"], working=(0.0, 0.3))
        obj = ObjectModel.from_spec(DR.nominal_spec(E.object_spec(split, t["asset"]), ph)); com_b = np.asarray(obj.hull.center_mass, float); Rs = E.wxyz_to_R(m["q"]); c0 = np.asarray(m["p"], float) + Rs.apply(com_b)
        R_goal = R.from_quat(t["q_goal_xyzw"]) if t.get("q_goal_xyzw") is not None else None; p_goal = np.asarray(t["p_goal_xy"], float) if t.get("p_goal_xy") is not None else None
        tol = {k: float(t[k]) for k in ("tol_deg", "tol_m", "tol2_deg", "tol2_m") if t.get(k) is not None}; goal = E.GoalSpec(p=p_goal, R=R_goal, **tol); eR0, ep0 = goal.errors(c0, Rs); e0 = float(eR0 * goal.mask_R + 600.0 * ep0 * goal.mask_p)
        bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in (boxes or [])]
        pl = Planner38(env, u, g, obj, bx, goal, None, None, None, "ours38", {}, np.random.default_rng(7)); agg = E.aggregate_pairs(m); t0 = time.time()
        _, rr = pl.plan_routes_oracle(m, agg); O = rr.get("oracle") or []; ok = [o for o in O if o is not None and o[1] not in BAD]
        best = min([o[2] for o in ok], default=e0); fams = {}
        for o in ok:
            fams[o[0]] = min(fams.get(o[0], e0), o[2])
        return dict(feasible=True, e0=round(e0, 2), best=round(float(best), 2), progress=round(float(np.clip((e0 - best) / max(e0, 1e-6), 0.0, 1.0)), 4), n_cands=len(O), n_exec=len([o for o in O if o is not None]), n_ok=len(ok),
                    best_by_family={k: round(float(v), 2) for k, v in fams.items()}, plan_s=round(time.time() - t0, 1))
    finally:
        env.close()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tool", required=True); ap.add_argument("--k", type=int, default=8); ap.add_argument("--out", default="results/phase_3_9/graspcap"); x = ap.parse_args()
    out = Path(x.out); out.mkdir(parents=True, exist_ok=True); f = out / f"{x.tool[4:]}.json"; res = json.loads(f.read_text()) if f.exists() else dict(tool=x.tool, k=x.k, states=None, grasps={})
    S = states(x.tool, x.k); res["states"] = [dict(id=t["id"], asset=t["asset"], family=t["family"], stratum=t.get("stratum"), constraint=t["constraint"], phys=t["phys"]) for t in S]
    for gid in M39.CAT39["tools"][x.tool]["grasp_ids_39"]:
        R_ = res["grasps"].setdefault(gid, {})
        for t in S:
            if t["id"] in R_:
                continue
            R_[t["id"]] = evaluate(t, gid); tmp = f.with_suffix(".tmp"); tmp.write_text(json.dumps(res)); os.replace(tmp, f)
            print(x.tool, gid, t["id"], R_[t["id"]].get("progress"), R_[t["id"]].get("reason", ""), flush=True)
        P = [v.get("progress", 0.0) if v.get("feasible") else 0.0 for v in R_.values()]
        print(f"== {gid} mean progress {np.mean(P):.3f} feasible {sum(v.get('feasible', False) for v in R_.values())}/{len(R_)}", flush=True)
    res["status"] = "COMPLETE"; tmp = f.with_suffix(".tmp"); tmp.write_text(json.dumps(res)); os.replace(tmp, f)


if __name__ == "__main__":
    main()
