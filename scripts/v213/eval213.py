"""Phase 2.13 closed-loop MPC trials (H3): MANIFEST_213.json trials under the 2.10b protocol (bench210/eval210.run_trial, stop at the validated
success, 600-tick cap) with the controllers of CONTROLLERS_213.json. M1 / M2 wrap the planner's proposal method with graph candidates
(graph213/graph_mpc.wrap_planner); everything else is the frozen `ours210` controller. Records -> results/phase_2_13/mpc/<ctrl>/<id>.json
(atomic; a finished trial is skipped), including the proposal funnel (graph retrieved -> instantiated -> executed decisions by source).
  python scripts/v213/eval213.py --ctrl M1 --ids m_A-1-i_rot_0 m_A-1-i_pose_0"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
sys.path.insert(0, "src")
from opportunistic_play.bench210.eval210 import atomic_json, load_ctrl, run_trial
import opportunistic_play.planning.mpc28 as M28

M = json.load(open("docs/cross_effector_wm_2_13/MANIFEST_213.json")); C213 = json.load(open("docs/cross_effector_wm_2_13/CONTROLLERS_213.json")); D = json.load(open("results/phase_2_13/DESIGN_213.json"))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", required=True, choices=["M0", "M1", "M2", "M3"]); ap.add_argument("--ids", nargs="+", required=True); ap.add_argument("--max-actions", type=int, default=600); ap.add_argument("--seed", type=int, default=0); a = ap.parse_args()
    T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}; spec = C213[a.ctrl]; C, wm, pom = load_ctrl(spec["base"]); C["name"] = a.ctrl; out = Path("results/phase_2_13/mpc") / a.ctrl; out.mkdir(parents=True, exist_ok=True); lib = None; used = []
    if spec["graph"]:
        from opportunistic_play.graph213.graph_mpc import load_library, wrap_planner
        lib, used = load_library(spec["graph"]["root"], D["curriculum"], shuffle=spec["graph"]["shuffle"], seed=a.seed + 13); print("library", len(lib), "edges from", len(used), "contexts", flush=True)
        if not getattr(M28.make_planner, "_g213", False):
            orig = M28.make_planner
            def mp(*args, **kw):
                return wrap_planner(orig(*args, **kw), lib, k=int(spec["graph"]["k"]), trust=bool(spec["graph"].get("trust", False)))
            mp._g213 = True; M28.make_planner = mp
    for i in a.ids:
        f = out / f"{i}.json"
        if f.exists():
            continue
        t0 = time.time(); t = dict(T[i], seed=a.seed); r = run_trial(t, C, wm, pom, out, a.max_actions, 0, False, post_success=0)
        src = [d[2] for d in r["log"]["dec"]]; r.update(manifest_sha=M["sha256"], max_actions=a.max_actions, ctx=t["ctx"], stratum=t.get("stratum"), rot=t.get("rot"), d_cm=t.get("d_cm"), ctrl_cfg=dict(spec, base_cfg=C.get("planner")), library_contexts=used,
                 funnel=dict(decisions=len(src), executed_graph=sum(s == "graph" for s in src), executed_by_source={s: src.count(s) for s in set(src)}, **{k: v for k, v in (r.get("stats") or {}).items() if k.startswith("graph")}))
        r["log"] = {k: v for k, v in r["log"].items() if k in ("q", "p", "com", "eR", "ep", "dec", "reflex", "qpos", "tcp", "tcpq", "F")}; atomic_json(r, f)
        print(f"[eval213 {a.ctrl}] {i} {t['family']} {t.get('stratum')} ok={r['success']} t={r['t_success']} inv={r['invalid_start']} eR={r['eR_final']:.0f} ep={100 * r['ep_final']:.1f}cm n={r['n_actions']} graph_exec={r['funnel']['executed_graph']}/{len(src)} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
