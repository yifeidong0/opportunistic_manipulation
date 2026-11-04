"""H2 proposal-coverage diagnostic (offline; privileged simulator labels, never read by a deployed controller). On development trials, at the
first decision of a run with the 256-proposal cheap pool, the same frozen pool is ordered by four rankers: generator order (as M0/M1 see it),
outcome-model successor distance (M2), V of the outcome-model successor (M3), random. The union of each ranker's first --head proposals that pass
the fixture sweep and the arm's inverse kinematics is executed in the simulator from the saved state (scripts/v210/shadow210.label: closed-loop
intention, reflex, back-off, settling). Per ranker: within-tolerance coverage of its head, best masked error in its head, progress coverage
(a proposal ending >= 20 deg-equivalent closer to the goal).
  python scripts/v210b/cov210b.py collect --manifest dev --ids ... --suite c1 --head 12
  python scripts/v210b/cov210b.py score --suite c1"""
from __future__ import annotations

import argparse, json, os, pickle, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, "scripts/v210")
D = Path("docs/cross_effector_wm_2_11"); OUT = Path("results/oplay210b/cov")


def collect(a):
    from opportunistic_play.bench210.eval210 import load_ctrl, run_trial
    import opportunistic_play.planning.mpc210 as P
    from shadow210 import label
    M = json.loads((D / f"MANIFEST_210B_{a.manifest}.json").read_text()); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}; C, wm, pom = load_ctrl("m3_val"); C["name"] = "m3_val"
    out = OUT / a.suite; out.mkdir(parents=True, exist_ok=True)
    for i in a.ids:
        f = out / f"{i}.pkl"
        if f.exists():
            continue
        rec = {}; orig = P.MPC210._filters

        def hooked(self, cands, m, R_goal, K):
            if rec or len(cands) <= K:
                return orig(self, cands, m, R_goal, K)
            t0 = time.time(); pool = list(cands); heads = {}
            for name, mode in (("gen", None), ("geo", "geo"), ("val", "value"), ("rand", "random")):
                if mode is None:
                    order = pool
                else:
                    self.c["prerank"] = mode; order = self._prerank(pool, m, R_goal, K)
                heads[name] = self._filters210(order[:3 * a.head], m, R_goal, a.head)                     # sweep + IK walk, first `head` feasible
            self.c["prerank"] = "value"; U = []; ids = {}
            for name, H in heads.items():
                for c in H:
                    if id(c) not in ids:
                        ids[id(c)] = len(U); U.append(c)
            import shadow210 as SH; SH.DEG_PER_M = self.goal.deg_per_m; SH.TOL_DEG = self.goal.tol_deg; SH.TOL_M = self.goal.tol_m       # 2.10b tolerances (30 deg / 3 cm)
            L = label(self, U, self.goal); e0 = float(self._goal_err(m, __import__("opportunistic_play.common", fromlist=["wxyz_to_R"]).wxyz_to_R(m["q"]), R_goal))
            rec.update(e0=e0, n_pool=len(pool), labels=L, heads={k: [ids[id(c)] for c in H] for k, H in heads.items()}, sec=time.time() - t0)
            return orig(self, cands, m, R_goal, K)
        P.MPC210._filters = hooked
        try:
            r = run_trial(dict(T[i], seed=0), C, wm, pom, out, max_actions=int(a.max_actions), post_success=0)
        finally:
            P.MPC210._filters = orig
        body = dict(id=i, family=T[i]["family"], n_fix=T[i]["n_fix"], status=i.split("_")[1], rec=rec, success=r["success"])
        tmp = Path(str(f) + ".tmp"); pickle.dump(body, open(tmp, "wb")); os.replace(tmp, f); print(i, rec.get("n_pool"), {k: len(v) for k, v in rec.get("heads", {}).items()}, f"{rec.get('sec', 0):.0f}s", flush=True)


def score(a):
    rows = [pickle.load(open(f, "rb")) for f in sorted((OUT / a.suite).glob("*.pkl"))]; rows = [r for r in rows if r["rec"]]; res = {}
    for name in ("gen", "geo", "val", "rand"):
        ok = []; best = []; prog = []; nh = []
        for r in rows:
            L = r["rec"]["labels"]; H = r["rec"]["heads"][name]; e0 = r["rec"]["e0"]
            if not H:
                ok.append(False); best.append(e0); prog.append(False); nh.append(0); continue
            ok.append(any(L[j]["ok"] for j in H)); best.append(min(L[j]["e"] for j in H)); prog.append(any(L[j]["e"] <= e0 - 20.0 for j in H)); nh.append(len(H))
        res[name] = dict(n=len(rows), within_tol=int(sum(ok)), progress20=int(sum(prog)), best_err_median=round(float(np.median(best)), 1) if best else None, head_mean=round(float(np.mean(nh)), 1) if nh else None)
    union_ok = sum(any(l["ok"] for l in r["rec"]["labels"]) for r in rows); res["_union_within_tol"] = int(union_ok); res["_e0_median"] = round(float(np.median([r["rec"]["e0"] for r in rows])), 1) if rows else None
    out = OUT / f"{a.suite}_score.json"; out.write_text(json.dumps(res, indent=1)); print(json.dumps(res))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["collect", "score"]); ap.add_argument("--manifest", default="dev"); ap.add_argument("--ids", nargs="*", default=[]); ap.add_argument("--suite", default="c1")
    ap.add_argument("--head", type=int, default=12); ap.add_argument("--max-actions", dest="max_actions", type=int, default=1); a = ap.parse_args()
    collect(a) if a.mode == "collect" else score(a)
