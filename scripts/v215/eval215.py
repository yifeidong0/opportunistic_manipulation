"""Phase 2.15 evaluation on the Phase 2.10b official matrix with the from-scratch pipeline: a registered base controller (r1_m3h planner config) whose
world model, reachability model V, wedge quotas and graph cache are overridden by CONTROLLERS_215.json. Graph candidates replace the planner's
own proposals (eval214.wrap_replace). Records -> results/phase_2_15/mpc/<ctrl>/official_t600/<trial>.json (2.10b record format).
  python scripts/v215/eval215.py --ctrl ours215 --ids <trial ids> [--manifest official --max-actions 600]"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
sys.path.insert(0, "src")
from opportunistic_play.bench210.eval210 import atomic_json, load_ctrl, run_trial
import opportunistic_play.planning.mpc28 as M28

D = Path("docs/cross_effector_wm_2_11"); C215 = json.load(open("docs/cross_effector_wm_2_15/CONTROLLERS_215.json")); D215 = json.load(open("results/phase_2_15/DESIGN_215.json"))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--manifest", default="official"); ap.add_argument("--ctrl", required=True, choices=[k for k in C215 if not k.startswith("_")]); ap.add_argument("--ids", nargs="+", required=True); ap.add_argument("--max-actions", type=int, default=600); ap.add_argument("--seed", type=int, default=0); a = ap.parse_args()
    M = json.loads((D / f"MANIFEST_210B_{a.manifest}.json").read_text()); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}; spec = C215[a.ctrl]; C, wm, pom = load_ctrl(spec["base"]); C["name"] = a.ctrl
    C["planner"] = dict(C["planner"], **spec.get("planner", {}))
    if spec.get("wm"):
        from opportunistic_play.models.wm28 import load_any
        wm = load_any(spec["wm"]); C["checkpoint"] = spec["wm"]
    if spec.get("value_path") is not None:
        C["planner"]["value_path"] = spec["value_path"]
    if spec.get("om"):
        from opportunistic_play.models.pom28 import POM
        pom = POM.load(spec["om"]); C["om"] = spec["om"]
    out = Path("results/phase_2_15/mpc") / a.ctrl / f"{a.manifest}_t{a.max_actions}"; out.mkdir(parents=True, exist_ok=True); used = []
    if spec.get("graph"):
        sys.path.insert(0, "scripts/v214"); from eval214 import wrap_replace
        import opportunistic_play.graph213.graph_mpc as GM
        GM.D = D215; lib, used = GM.load_library(spec["graph"]["root"], D215["primary"], shuffle=spec["graph"].get("shuffle", False), seed=a.seed + 15); print("library", len(lib), "edges from", len(used), "contexts", flush=True)
        if not getattr(M28.make_planner, "_g215", False):
            orig = M28.make_planner
            def mp(*args, **kw):
                return wrap_replace(orig(*args, **kw), lib, k=int(spec["graph"]["k"]), trust=False)
            mp._g215 = True; M28.make_planner = mp
    for i in a.ids:
        f = out / f"{i}.json"
        if f.exists():
            continue
        t0 = time.time(); t = dict(T[i], seed=a.seed); r = run_trial(t, C, wm, pom, out, a.max_actions, 0, False, post_success=0)
        src = [d[2] for d in r["log"]["dec"]]; r.update(manifest_sha=M["sha256"], max_actions=a.max_actions, ctrl_cfg=dict(spec, planner=C["planner"], checkpoint=C.get("checkpoint")), library_contexts=used,
                 funnel=dict(decisions=len(src), executed_by_source={s: src.count(s) for s in set(src)}, **{k: v for k, v in (r.get("stats") or {}).items() if k.startswith("graph") or k.startswith("wedge")}))
        r["log"] = {k: v for k, v in r["log"].items() if k in ("q", "p", "com", "eR", "ep", "dec", "reflex", "qpos", "tcp", "tcpq", "F")}; atomic_json(r, f)
        print(f"[eval215 {a.ctrl}] {i} {t['family']} {t.get('stratum')} ok={r['success']} t={r['t_success']} inv={r['invalid_start']} eR={r['eR_final']:.0f} ep={100 * r['ep_final']:.1f}cm n={r['n_actions']} src={r['funnel']['executed_by_source']} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
