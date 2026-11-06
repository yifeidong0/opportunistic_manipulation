"""Phase 2.14 extension (DECISIONS 18): the Phase 2.10b official benchmark with a registered controller plus an optional proposal filter, applied as a
wrapper around the frozen planner (no change to the planner code):
  --filter side : for a trial whose goal needs a support-face change, candidates whose object-surface normal at the contact point faces up in the
                  world (n_z > 0.7, i.e. the tool would press the top face) are dropped while the object still rests on its start face; the proposal
                  count is kept by asking the generator for extra candidates and trimming after the filter. Everything else is the controller's.
Records -> results/oplay210b/eval/<ctrl>__<filter>/official_t600/<trial>.json (2.10b record format, plus the filter counts).
  python scripts/v214/eval_old214.py --manifest official --ctrl r1_m3h --filter side --ids <trial ids> --max-actions 600"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
sys.path.insert(0, "src")
from opportunistic_play.bench210.eval210 import atomic_json, load_ctrl, run_trial
import opportunistic_play.planning.mpc28 as M28

D = Path("docs/cross_effector_wm_2_11")


def support_face(obj, R):
    return int(np.argmax(obj.face_normals @ (R.inv().apply([0, 0, -1.0]))))


def wrap_side(pl, stats):
    from opportunistic_play.common import wxyz_to_R
    orig = pl._propose28; P = np.asarray(pl.obj.surface_p, float); N = np.asarray(pl.obj.surface_n, float)

    def propose(m, agg, R_goal, Rc, n_cand):
        goal = getattr(pl, "goal", None); Rg = goal.R if goal is not None else R_goal
        need = support_face(pl.obj, Rg) != support_face(pl.obj, Rc) if Rg is not None else False
        if not need:
            return orig(m, agg, R_goal, Rc, n_cand)
        out = orig(m, agg, R_goal, Rc, int(n_cand * 4)); keep = []; dropped = 0   # the generator proposes mostly top-face contacts (smoke: 2,301 of 2,545 dropped), so oversample 4x
        for c in out:
            th = c["meta"].get("theta")
            if th is None or th.get("s") is None:
                keep.append(c); continue
            s = np.asarray(th["s"], float); j = int(np.argmin(np.linalg.norm(P - s, axis=1))); nz = float(Rc.apply(N[j])[2])
            if nz > 0.7:
                dropped += 1; continue
            keep.append(c)
        stats["side_decisions"] = stats.get("side_decisions", 0) + 1; stats["side_dropped"] = stats.get("side_dropped", 0) + dropped; stats["side_kept"] = stats.get("side_kept", 0) + len(keep)
        return keep[:n_cand] if len(keep) >= n_cand else keep
    pl._propose28 = propose; return pl


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--manifest", default="official"); ap.add_argument("--ctrl", required=True); ap.add_argument("--filter", default="none", choices=["none", "side"]); ap.add_argument("--ids", nargs="+", required=True); ap.add_argument("--max-actions", type=int, default=600); ap.add_argument("--seed", type=int, default=0); a = ap.parse_args()
    M = json.loads((D / f"MANIFEST_210B_{a.manifest}.json").read_text()); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}; C, wm, pom = load_ctrl(a.ctrl); name = a.ctrl + ("" if a.filter == "none" else "__" + a.filter); C["name"] = name
    out = Path("results/oplay210b/eval") / name / f"{a.manifest}_t{a.max_actions}"; out.mkdir(parents=True, exist_ok=True)
    if a.filter == "side" and not getattr(M28.make_planner, "_side214", False):
        orig = M28.make_planner
        def mp(*args, **kw):
            pl = orig(*args, **kw); return wrap_side(pl, pl.stats)
        mp._side214 = True; M28.make_planner = mp
    for i in a.ids:
        f = out / f"{i}.json"
        if f.exists():
            continue
        t0 = time.time(); t = dict(T[i], seed=a.seed); r = run_trial(t, C, wm, pom, out, a.max_actions, 0, False, post_success=0)
        r.update(manifest_sha=M["sha256"], max_actions=a.max_actions, filter=a.filter, base_ctrl=a.ctrl, side=({k: v for k, v in (r.get("stats") or {}).items() if k.startswith("side")}))
        r["log"] = {k: v for k, v in r["log"].items() if k in ("q", "p", "com", "eR", "ep", "dec", "reflex", "qpos", "tcp", "tcpq", "F")}; atomic_json(r, f)
        print(f"[eval_old214 {name}] {i} {t['family']} {t.get('stratum')} ok={r['success']} t={r['t_success']} inv={r['invalid_start']} eR={r['eR_final']:.0f} ep={100 * r['ep_final']:.1f}cm n={r['n_actions']} side={r['side']} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
