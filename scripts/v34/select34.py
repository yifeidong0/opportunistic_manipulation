"""Phase 3.4 selections. Dev-chosen fixed configurations (universal, object-specific, task-type-specific, per-tool reference grasp) from the dev
crossed matrix (seed 0), then per task of --split the configuration of every selector (eight WM arms, sequential WM, random, geometry/screening,
fixed baselines). Writes results/phase_3_4/selections_<name>.json with the union of (task, configuration) episodes to execute.
  python scripts/v34/select34.py --split test --variant J1 --name main"""
import argparse, json, os, sys, time
from collections import Counter
from pathlib import Path

import numpy as np
sys.path.insert(0, "scripts/v34")
from lib34 import BYID, CID, FIXS, GRASPS, RES, TOOLS, J, admissible, cfg, eff, exec_id, geo_score, load_outcomes, load_scores, random_choice, tasks

STRAT_MAP = dict(pos="pos", yaw="yaw", face="face", pose_yaw="pose_yaw", pose_face="face")      # pose_face has no dev task: its support-change part rules


def dev_tables(variant, reps):
    D = tasks("dev"); O = load_outcomes("dev"); S, el = load_scores(reps); D = [t for t in D if el.get(t["id"], True)]
    def succ(t, c):
        x = O.get(exec_id(t["id"], eff(t, c))); return None if x is None else float(x["success"])
    def mean_s(ts, c):
        v = [succ(t, c) for t in ts]; v = [x for x in v if x is not None]; return (float(np.mean(v)) if v else -1.0), len(v)
    def mean_J(ts, c):
        v = [J(S[t["id"]][eff(t, c)], variant, BYID[c]["grasp_id"]) for t in ts if t["id"] in S and eff(t, c) in S[t["id"]]]; return float(np.mean(v)) if v else 9e9
    def best(ts, prefer=None):
        sc = {c: mean_s(ts, c)[0] for c in CID}; top = max(sc.values()); tie = [c for c in CID if sc[c] >= top - 1e-12]
        if prefer is not None and prefer in tie:
            return prefer, sc
        return min(tie, key=lambda c: (mean_J(ts, c), CID.index(c))), sc
    univ, sc_u = best(D); gref = {}
    for t_ in TOOLS:
        a = [np.mean([succ(t, cfg(t_, g, f)) or 0.0 for t in D for f in FIXS]) for g in GRASPS[t_]]; gref[t_] = GRASPS[t_][int(np.argmax(a))] if a[1] > a[0] else GRASPS[t_][0]
    objfix = {o: best([t for t in D if t["asset"] == o], univ)[0] for o in sorted({t["asset"] for t in D})}
    stratfix = {s: best([t for t in D if t["strat"] == s], univ)[0] for s in sorted({t["strat"] for t in D})}
    n_dev = sum(1 for t in D for c in CID if exec_id(t["id"], eff(t, c)) in O)
    wm_univ = min(CID, key=lambda c: (mean_J(D, c), CID.index(c)))                         # regime 1/2 with the world model instead of dev outcomes: lowest mean predicted score over dev tasks
    wm_objfix = {o: min(CID, key=lambda c: (mean_J([t for t in D if t["asset"] == o], c), CID.index(c))) for o in sorted({t["asset"] for t in D})}
    return dict(univ=univ, univ_dev_success=sc_u[univ], gref=gref, objfix=objfix, stratfix=stratfix, wm_univ=wm_univ, wm_objfix=wm_objfix, dev_records=len(O), dev_tasks=len(D), dev_pairs_found=n_dev, config_dev_success=sc_u)


def select_fixed(task, ref, objfix, stratfix, wm_univ=None, wm_objfix=None):
    """Selectors that need no per-task score: dev-chosen fixed configurations, WM-chosen fixed configurations (dev scores only), random."""
    sel = dict(fixed=eff(task, ref), random=random_choice(task), objfix=eff(task, objfix.get(task["asset"], ref)), stratfix=eff(task, stratfix.get(STRAT_MAP[task["strat"]], ref)))
    if wm_univ is not None:
        sel["wm_univ"] = eff(task, wm_univ); sel["wm_objfix"] = eff(task, (wm_objfix or {}).get(task["asset"], wm_univ))
    return sel


def select(task, S, variant, ref, gref, objfix, stratfix, wm_univ=None, wm_objfix=None):
    tid = task["id"]; Sx = S[tid]; t0, g0, f0 = BYID[ref]["tool"], BYID[ref]["grasp_id"], BYID[ref]["fixture"]; adm = [c for c in CID if admissible(task, c)]
    Jv = {c: J(Sx[c], variant, BYID[c]["grasp_id"]) for c in adm}
    am = lambda C: min(sorted(set(C), key=CID.index), key=lambda c: Jv[c])
    sel = dict(fixed=eff(task, ref), wm_T=am([eff(task, cfg(t, gref[t], f0)) for t in TOOLS]), wm_G=am([eff(task, cfg(t0, g, f0)) for g in GRASPS[t0]]), wm_F=am([cfg(t0, g0, f) for f in FIXS if admissible(task, cfg(t0, g0, f))]),
               wm_TG=am([eff(task, cfg(t, g, f0)) for t in TOOLS for g in GRASPS[t]]), wm_TF=am([c for c in (cfg(t, gref[t], f) for t in TOOLS for f in FIXS) if admissible(task, c)]),
               wm_GF=am([c for c in (cfg(t0, g, f) for g in GRASPS[t0] for f in FIXS) if admissible(task, c)]), wm_TGF=am(adm))
    ts = am([eff(task, cfg(t, gref[t], f0)) for t in TOOLS]); tsel = BYID[ts]["tool"]; gs = am([eff(task, cfg(tsel, g, f0)) for g in GRASPS[tsel]]); gsel = BYID[gs]["grasp_id"]
    sel["seq"] = am([c for c in (cfg(tsel, gsel, f) for f in FIXS) if admissible(task, c)])
    G_ = geo_score(task, adm, Sx); sel["geo"] = adm[int(np.argmax(G_))]; sel.update(select_fixed(task, ref, objfix, stratfix, wm_univ, wm_objfix))
    return sel, Jv


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--split", default="test"); ap.add_argument("--variant", default="J1"); ap.add_argument("--reps", type=int, nargs="+", default=[0]); ap.add_argument("--name", required=True); ap.add_argument("--primary-only", action="store_true"); a = ap.parse_args()
    dt = dev_tables(a.variant, a.reps); S, el = load_scores(a.reps); out = dict(kind="phase34_selections", made=time.strftime("%Y-%m-%d %H:%M CET"), split=a.split, variant=a.variant, reps=a.reps, **{k: v for k, v in dt.items() if k != "config_dev_success"}, per_task={}, J={}, ineligible=[], missing=[])
    for t in tasks(a.split):
        if t["id"] in el and not el[t["id"]]:
            out["ineligible"].append(t["id"]); continue
        scored = t["id"] in S and all(c in S[t["id"]] for c in CID if admissible(t, c))
        if not scored:                                                         # not scored yet: only the score-independent selectors (eligibility pending)
            out["missing"].append(t["id"]); out["per_task"][t["id"]] = select_fixed(t, dt["univ"], dt["objfix"], dt["stratfix"], dt["wm_univ"], dt["wm_objfix"]); continue
        sel, Jv = select(t, S, a.variant, dt["univ"], dt["gref"], dt["objfix"], dt["stratfix"], dt["wm_univ"], dt["wm_objfix"]); out["per_task"][t["id"]] = sel; out["J"][t["id"]] = {c: round(v, 4) for c, v in Jv.items()}
    PRIMARY = ("fixed", "random", "geo", "wm_TGF"); Tb = {t["id"]: t.get("block") for t in tasks(a.split)}
    keep = lambda tid, k: ((Tb.get(tid) != "B") and not a.primary_only) or (k in PRIMARY)      # block B (and --primary-only sets, e.g. transfer): primary comparison set only (declared 23:54)
    X = sorted({exec_id(tid, c) for tid, s in out["per_task"].items() for k, c in s.items() if keep(tid, k)}); out["execute"] = X; out["n_execute"] = len(X)
    out["execute_A"] = sorted({exec_id(tid, c) for tid, s in out["per_task"].items() for k, c in s.items() if Tb.get(tid) != "B" and keep(tid, k)}); out["execute_B"] = sorted(set(X) - set(out["execute_A"]))
    out["freq"] = {k: dict(Counter(s[k] for s in out["per_task"].values() if k in s)) for k in ("wm_TGF", "geo", "random", "fixed", "objfix", "stratfix", "wm_univ")}
    f = RES / f"selections_{a.name}.json"; tmp = f.with_suffix(".tmp"); tmp.write_text(json.dumps(out, indent=0)); os.replace(tmp, f)
    print(f, "univ", dt["univ"], round(dt["univ_dev_success"], 3), "gref", dt["gref"], "tasks", len(out["per_task"]), "execute", len(X), "missing", len(out["missing"]), "ineligible", len(out["ineligible"]))


if __name__ == "__main__":
    main()
