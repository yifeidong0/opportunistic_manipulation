"""Phase 3.10 route-pool coverage on CF310 (offline, measured outcomes only): for every same-state group, does ANY executed candidate of the
deployed route pool end within the goal tolerance (settled pose from the measured outcome targets; rotation <= tol_deg when rotation is scored,
planar position <= tol_m when position is scored), and does the measured best candidate improve on the group's start state? Per root: does any
state reached anywhere in its explored tree (D = 6 decisions, next node chosen partly by the measured best child) satisfy the tolerance?
If few groups contain a within-tolerance candidate, better ranking of the same pool cannot raise success much (coverage bound).
Also on closed-loop states: the route pools oracle310 simulated during its development face-change runs (inloop()).
  python3 scripts/v310/cover310.py [--json results/phase_3_10/analysis/cover310.json]"""
import argparse, json, os
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as Rot

CF = Path("results/phase_3_10/data/cf310"); FAIL = {2, 4, 5, 6, 7}
FAMILIES = ("tpivot", "hpivot", "seat", "poke", "slide", "recontact")   # opportunistic_play.phase38.prims38.FAMILIES (torch-free copy)


def geo_deg(Ra, Rb):
    c = (np.einsum("bij,bij->b", Ra, Rb) - 1.0) / 2.0; return np.degrees(np.arccos(np.clip(c, -1.0, 1.0)))


def inloop(ctrl="oracle310", st="dev", near=30.0):
    """The same question on closed-loop states: oracle310 executes every route candidate from the saved state at each route decision of its
    development runs and logs the measured outcomes (planner.trace[*].oracle = [family, endpoint, e38, risk, ticks]). Per face-change trial:
    decisions where some candidate ends within `near` e38 units (deg + 600 x m; = the 30 deg rotation tolerance for rotation-only goals, a looser
    proxy where position is also scored), and whether such a decision ever occurred; successes split by that."""
    D_ = Path("docs/cross_effector_wm_3_10"); T = {t["id"]: t for t in json.loads((D_ / "MANIFEST_310_full.json").read_text())["trials"]}
    face = {i for i in (l.strip() for l in open(D_ / "DEV310_ids.txt")) if i and T[i].get("stratum") == "face"} | {l.strip() for l in open(D_ / "DEVFACE310_ids.txt") if l.strip()}
    n = dict(trials=0, decisions=0, near=0, first_near=0, trials_near=0, succ_near=0, succ_other=0, beats_mpc10=0, with_e36=0)
    for f in sorted(Path(f"results/phase_3_10/eval/{st}/{ctrl}").glob("*.json")):
        if f.stem not in face:
            continue
        r = json.loads(f.read_text())
        if r.get("invalid_start") or r.get("init_status", "ok") != "ok":
            continue
        n["trials"] += 1; hit = False
        for k, d in enumerate(r["planner"]["trace"]):
            o = d.get("oracle") or []
            if not o:
                continue
            best = min(x[2] + (30.0 if x[1] in ("lost", "aborted", "timeout", "safety", "no_contact") else 0.0) for x in o); n["decisions"] += 1; w = best <= near
            n["near"] += w; n["first_near"] += bool(w and k == 0); hit |= w
            if d.get("e36") is not None:
                n["with_e36"] += 1; n["beats_mpc10"] += bool(d["e36"] - best > 10.0)
        n["trials_near"] += hit; n["succ_near" if hit else "succ_other"] += bool(r["success"])
    return n


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--json", default=None); x = ap.parse_args()
    per = defaultdict(lambda: defaultdict(list)); roots = defaultdict(list); fam_best = defaultdict(lambda: defaultdict(int))
    for jf in sorted(CF.glob("*.json")):
        m = json.loads(jf.read_text())
        if m.get("status") != "ok" or not (jf.with_suffix(".npz")).exists():
            continue
        z = np.load(jf.with_suffix(".npz")); X, Y, A, EP, G, FAM = z["X"], z["Y"], z["aux"], z["EP"], z["grp"], z["FAM"]
        if len(X) == 0:
            continue
        B = len(X); R0 = X[:, 0:9].reshape(B, 3, 3); p0 = A[:, 10:13]; qg = A[:, 0:4].copy(); qg[np.linalg.norm(qg, axis=1) < 1e-6] = [0, 0, 0, 1.0]; Rg = Rot.from_quat(qg).as_matrix(); pg = A[:, 4:6]; mR, mp, td, tm = A[:, 6], A[:, 7], np.maximum(A[:, 8], 1.0), np.maximum(A[:, 9], 0.005)
        R2 = R0 @ Rot.from_rotvec(Y[:, 6:9]).as_matrix(); p2 = p0 + np.einsum("bij,bj->bi", R0, Y[:, 9:12])
        ang2, dp2 = geo_deg(R2, Rg), np.linalg.norm(p2[:, :2] - pg, axis=1); ang0, dp0 = geo_deg(R0, Rg), np.linalg.norm(p0[:, :2] - pg, axis=1)
        ok = ((mR == 0) | (ang2 <= td)) & ((mp == 0) | (dp2 <= tm)) & ~np.isin(EP, list(FAIL))
        c2 = mR * ang2 / td + mp * dp2 / tm + 30.0 * np.isin(EP, list(FAIL)); c0 = mR * ang0 / td + mp * dp0 / tm
        stratum = "face" if m.get("stratum") == "face" else (m.get("family") or "other"); any_ok = False
        for g in np.unique(G):
            ii = np.where(G == g)[0]; depth = int(str(g).split("|")[1]) if "|" in str(g) else -1; k = ii[np.argmin(c2[ii])]
            r = dict(any_ok=bool(ok[ii].any()), best_improves=bool(c2[k] < c0[ii[0]] - 0.25), n=len(ii), frac_ok=float(ok[ii].mean()))
            per[(stratum, "depth0" if depth == 0 else "deeper")]["rows"].append(r); per[(stratum, "all")]["rows"].append(r); fam_best[stratum][FAMILIES[int(FAM[k])]] += 1
            any_ok |= r["any_ok"]
        roots[stratum].append(any_ok)
    out = dict(groups={}, roots={}, best_family={k: dict(v) for k, v in fam_best.items()})
    for (s, d), v in sorted(per.items()):
        rs = v["rows"]; out["groups"][f"{s}:{d}"] = dict(n_groups=len(rs), any_within_tol=sum(r["any_ok"] for r in rs), best_improves_on_start=sum(r["best_improves"] for r in rs), mean_frac_within_tol=float(np.mean([r["frac_ok"] for r in rs])), mean_pool=float(np.mean([r["n"] for r in rs])))
        print(f"{s:12s} {d:7s} groups {len(rs):4d}  any candidate within tolerance {out['groups'][f'{s}:{d}']['any_within_tol']:4d}  best improves on start {out['groups'][f'{s}:{d}']['best_improves_on_start']:4d}  mean pool {out['groups'][f'{s}:{d}']['mean_pool']:.1f}")
    for s, v in sorted(roots.items()):
        out["roots"][s] = dict(n_roots=len(v), tree_reaches_tol=int(sum(v))); print(f"roots {s:12s} {sum(v)} / {len(v)} explored trees contain a within-tolerance outcome")
    print("best candidate family by stratum", out["best_family"])
    out["inloop_oracle_dev_face"] = inloop(); print("in-loop (oracle310, valid development face-change trials):", out["inloop_oracle_dev_face"])
    if x.json:
        p = Path(x.json); tmp = p.with_name(p.name + ".tmp"); tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, p)


if __name__ == "__main__":
    main()
