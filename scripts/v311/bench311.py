"""Phase 3.11 throughput and replay audit in the common scene (scene311). For n development trials (EDGEDEV310, previously evaluated):
  * env build time (finite table, decomposed object and tool), settle ticks, raw tick time and closed-loop tick time (measure + contacts);
  * for the first k candidates of the anchor's route pool at the settled start: execute closed-loop from the saved state (run_primitive) and
    record its actions; then compare the final object pose of
      (a) restore -> closed-loop again            (snapshot replay, closed loop),
      (b) restore -> the recorded actions open-loop (snapshot replay, action prefix),
      (c) env.reset (same seed) -> settle -> the recorded actions open-loop  (reset replay, same process),
      (d) new env -> reset -> settle -> the recorded actions open-loop      (rebuild replay, fresh PhysX scene),
    each against the first execution. Output results/phase_3_11/audit/bench311.json (atomic).
  PYTHONPATH=src OMP_NUM_THREADS=1 python scripts/v311/bench311.py --n 3 --k 4"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src")
from opportunistic_play.phase311 import scene311 as S


def pose(u):
    m = u.measure(); return np.concatenate([np.asarray(m["p"], float), np.asarray(m["q"], float)])


def pdiff(a, b):
    from opportunistic_play.common import geodesic_deg, wxyz_to_R
    return dict(mm=round(1000 * float(np.linalg.norm(a[:3] - b[:3])), 3), deg=round(float(geodesic_deg(wxyz_to_R(a[3:]), wxyz_to_R(b[3:]))), 3))


def openloop(env, u, acts):
    for a in acts:
        env.step(torch.as_tensor(np.asarray(a, np.float32))[None])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=3); ap.add_argument("--k", type=int, default=4); ap.add_argument("--out", default="results/phase_3_11/audit/bench311.json"); a = ap.parse_args()
    S.install()
    from opportunistic_play.contacts.extract import aggregate_pairs
    from opportunistic_play.phase38.exec38 import run_primitive
    from opportunistic_play.phase310.plan310 import Planner310
    from opportunistic_play.planning.eval28 import settle
    from opportunistic_play.bench210.eval210 import GoalSpec
    from scipy.spatial.transform import Rotation as R
    M = json.loads(Path("docs/cross_effector_wm_3_10/MANIFEST_310_edgedev.json").read_text()); T = M["trials"][: a.n]; rows = []
    for t in T:
        sc = S.scene_from_trial(t); t0 = time.time(); env, u, info = S.make(sc); t_build = time.time() - t0
        try:
            m, g, obj, bx = S.bodies(sc, u); saved = u.get_state_dict()
            goal = GoalSpec(p=None, R=R.from_quat(t["q_goal_xyzw"]) if t.get("q_goal_xyzw") else None, tol_deg=30.0, tol_m=0.03)
            x_saved = pose(u); pl = Planner310(env, u, g, obj, bx, goal, None, None, None, "ours38", dict(n_first=2, variants=0), np.random.default_rng(0)); mt, cands = pl.pool(m, aggregate_pairs(m)); res = []
            for uu, pr in cands[: a.k]:
                tt = time.time(); rec, tr, _ = run_primitive(env, u, g, obj, bx, uu, saved, log=True); dt_exec = time.time() - tt
                if rec["endpoint"] == "entry_fail" or tr is None:
                    res.append(dict(family=uu["family"], endpoint="entry_fail", reason=rec["reason"])); continue
                x0 = pose(u); acts = tr["action"]
                rec2, _, _ = run_primitive(env, u, g, obj, bx, uu, saved, log=False); xa = pose(u)
                u.set_state_dict(saved); u.agent.controller.reset(); openloop(env, u, acts); xb = pose(u)
                q0 = R.from_quat(sc["q_start_xyzw"]); from opportunistic_play.common import R_to_wxyz
                u.set_start(np.array([*sc["origin_xy"], 0.03]), R_to_wxyz(q0), 0.0); env.reset(seed=1000 + int(sc["entry_k"]) + 31 * int(sc.get("seed", 0)))
                for _ in range(3):
                    u.step(torch.zeros(1, 7))
                settle(env, u); xs = pose(u); openloop(env, u, acts); xc = pose(u)
                env2, u2, _ = S.make(sc); xs2 = pose(u2); openloop(env2, u2, acts); xd = pose(u2); env2.close()
                res.append(dict(family=uu["family"], endpoint=rec["endpoint"], endpoint_a=rec2["endpoint"], ticks=int(len(acts)), exec_s=round(dt_exec, 2), s_per_tick=round(dt_exec / max(1, len(acts)), 4),
                                a_restore_closed=pdiff(x0, xa), b_restore_open=pdiff(x0, xb), c_reset_open=pdiff(x0, xc), d_rebuild_open=pdiff(x0, xd), c_start=pdiff(xs, x_saved), d_start=pdiff(xs2, x_saved), moved_mm=round(1000 * float(np.linalg.norm(x0[:3] - np.asarray(saved["actors"]["cube"][0, :3].cpu().numpy(), float))), 1) if "actors" in saved else None))
                print(t["id"], res[-1], flush=True)
            u.set_state_dict(saved); u.agent.controller.reset(); t1 = time.time()
            for _ in range(50):
                u.step(torch.zeros(1, 7))
            raw = (time.time() - t1) / 50; t1 = time.time()
            for _ in range(50):
                env.step(torch.zeros(1, 7)); m = u.measure(); aggregate_pairs(m)
            loop = (time.time() - t1) / 50
            rows.append(dict(id=t["id"], asset=t["asset"], tool=sc["tool"], build_s=round(t_build, 2), raw_tick_s=round(raw, 4), loop_tick_s=round(loop, 4), n_tool_pieces=info["n_tool_pieces"], settled=info.get("settled"), n_cands=len(cands), cands=res))
            print(t["id"], "build", round(t_build, 2), "raw", round(raw, 4), "loop", round(loop, 4), "pieces", info["n_tool_pieces"], flush=True)
        finally:
            env.close()
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_name(out.name + ".tmp"); tmp.write_text(json.dumps(dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), rows=rows), indent=1)); os.replace(tmp, out)


if __name__ == "__main__":
    main()
