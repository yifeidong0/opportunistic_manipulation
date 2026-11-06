"""Phase 2.14 closed-loop MPC trials (Experiment 3): MANIFEST_214.json trials under the 2.10b protocol (bench210/eval210.run_trial, stop at the
validated success, 600-tick cap) with the controllers of CONTROLLERS_214.json: the frozen Phase 2.10b planner `ours210` (24 scored proposals,
outcome model) with (a) the world-model checkpoint swapped for the matched Phase 2.14 fine-tune and (b) an optional graph cache (play graphs of
one arm, all 18 primary contexts of one seed set) whose candidates REPLACE the planner's own proposals (same scored count; graph213/graph_mpc with
the replacement rule). Records -> results/phase_2_14/mpc/<ctrl>/<trial>.json (atomic; a finished trial is skipped).
  python scripts/v214/eval214.py --ctrl M_G0c --ids T0-O0-i_rot_1 ..."""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
sys.path.insert(0, "src")
from opportunistic_play.bench210.eval210 import atomic_json, load_ctrl, run_trial
import opportunistic_play.planning.mpc28 as M28

M = json.load(open("docs/cross_effector_wm_2_14/MANIFEST_214.json")); C214 = json.load(open("docs/cross_effector_wm_2_14/CONTROLLERS_214.json")); D = json.load(open("results/phase_2_14/DESIGN_214.json"))


def wrap_replace(pl, lib, k, trust=False):
    """graph213.graph_mpc.wrap_planner, then force replacement: the proposal list is cut to the planner's own count so graph candidates never add scored compute."""
    from opportunistic_play.graph213.graph_mpc import wrap_planner
    pl = wrap_planner(pl, lib, k=k, trust=trust); prop = pl._propose28

    def propose(m, agg, R_goal, Rc, n_cand):
        out = prop(m, agg, R_goal, Rc, n_cand); n_own = sum(1 for c in out if not c["meta"].get("g_from")); keep = out[:max(n_own, 1)] if len(out) > n_own else out
        pl.stats["graph_replaced"] = pl.stats.get("graph_replaced", 0) + (len(out) - len(keep)); return keep
    pl._propose28 = propose; return pl


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", required=True, choices=[k for k in C214 if not k.startswith("_")]); ap.add_argument("--ids", nargs="+", required=True); ap.add_argument("--max-actions", type=int, default=600); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--out-suffix", default="", help="records go to mpc/<ctrl><suffix>/ (a second planner seed uses _s1)"); a = ap.parse_args()
    T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}; spec = C214[a.ctrl]; C, wm, pom = load_ctrl(spec["base"]); C["name"] = a.ctrl; out = Path("results/phase_2_14/mpc") / (a.ctrl + a.out_suffix); out.mkdir(parents=True, exist_ok=True); lib = None; used = []
    if spec.get("wm"):
        from opportunistic_play.models.wm28 import load_any
        wm = load_any(spec["wm"]); C["checkpoint"] = spec["wm"]
    if spec.get("graph"):
        from opportunistic_play.graph213.graph_mpc import load_library
        import opportunistic_play.graph213.graph_mpc as GM
        GM.D = D                                                                 # the library's context descriptors come from the 2.14 design
        lib, used = load_library(spec["graph"]["root"], D["primary"], shuffle=spec["graph"]["shuffle"], seed=a.seed + 14); print("library", len(lib), "edges from", len(used), "contexts", flush=True)
        if not getattr(M28.make_planner, "_g214", False):
            orig = M28.make_planner
            def mp(*args, **kw):
                return wrap_replace(orig(*args, **kw), lib, k=int(spec["graph"]["k"]), trust=bool(spec["graph"].get("trust", False)))
            mp._g214 = True; M28.make_planner = mp
    for i in a.ids:
        f = out / f"{i}.json"
        if f.exists():
            continue
        t0 = time.time(); t = dict(T[i], seed=a.seed); r = run_trial(t, C, wm, pom, out, a.max_actions, 0, False, post_success=0)
        src = [d[2] for d in r["log"]["dec"]]; r.update(manifest_sha=M["sha256"], max_actions=a.max_actions, ctx=t["ctx"], role=t.get("role"), stratum=t.get("stratum"), rot=t.get("rot"), d_cm=t.get("d_cm"), start_class=t.get("start_class"), start_ease=t.get("start_ease"), ctrl_cfg=dict(spec, base_cfg=C.get("planner")), library_contexts=used,
                 funnel=dict(decisions=len(src), executed_graph=sum(s == "graph" for s in src), executed_by_source={s: src.count(s) for s in set(src)}, **{k: v for k, v in (r.get("stats") or {}).items() if k.startswith("graph")}))
        r["log"] = {k: v for k, v in r["log"].items() if k in ("q", "p", "com", "eR", "ep", "dec", "reflex", "qpos", "tcp", "tcpq", "F")}; atomic_json(r, f)
        print(f"[eval214 {a.ctrl}] {i} {t['family']} {t.get('stratum')} {t.get('start_class')} ok={r['success']} t={r['t_success']} inv={r['invalid_start']} eR={r['eR_final']:.0f} ep={100 * r['ep_final']:.1f}cm n={r['n_actions']} graph_exec={r['funnel']['executed_graph']}/{len(src)} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
