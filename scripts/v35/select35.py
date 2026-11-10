"""Phase 3.5 tool/grasp selection on the broad selection suite (MANIFEST_35_selection, 1,039 tasks; the historical tool is never read).
Arms (same task starts/goals/fixtures, same frozen inner controller):
  fixed   universal fixed configuration = best dev (smoke) success of the frozen controller among the 24 smoke configurations
  catfix  configuration per morphological bin (object thinness quantile bin of the 6 dev objects; dev-only choice)
  random  seeded random admissible (tool, grasp) from the catalog (170)
  geo     geometry rule: z(tip reach) + z(exposed working part) - 0.5 z(tool mass) + 0.5 z(grasp station), no outcome labels
  T       learned V35 over tools (reference grasp per tool);  G  learned V35 over the grasps of the fixed tool;  TG  learned V35 over all 170
V35 = bootstrap-ensemble L2 logistic regression on feat35 geometry features, fitted on the dev (smoke) outcomes of the frozen controller
(+ O35 P(face change) as a feature for face tasks); frozen before any selection-suite outcome is read. Selection score = mean - 0.5 std.
  python scripts/v35/select35.py fit --ctrl <frozen ctrl> -> results/phase_3_5/scores/v35.json
  python scripts/v35/select35.py select -> results/phase_3_5/scores/selections.json + plan.json (task -> deduplicated cfg list)"""
import argparse, hashlib, json, sys, time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v35")
from opportunistic_play.phase35.feat35 import features, NAMES, obj_geom
from o35 import logit_fit, auc

D = Path("docs/cross_effector_wm_3_5"); CAT = json.load(open(D / "CATALOG_35.json")); S = Path("results/phase_3_5/scores"); S.mkdir(parents=True, exist_ok=True)
CFGS = [g for g, v in CAT["grasps"].items() if CAT["tools"][v["tool"]]["status"] == "ok"]
TASK_NAMES = [n for n in NAMES if n not in ("hfrac", "F_target", "lead")]


def task_feat(t, tool, gid, o35=None):
    f = features(t, tool, gid); f = f[:len(TASK_NAMES)]
    if o35 is not None:
        z = (np.array(features(t, tool, gid)) - np.array(o35["mu"])) / np.array(o35["sd"]); p = float(np.mean([1 / (1 + np.exp(-(np.r_[z, 1.0] @ np.array(w)))) for w in o35["heads"]["face"]["w"]]))
        f = f + [p if t.get("stratum") == "face" else 0.0]
    return f


def fit(a):
    SM = {t["id"]: t for t in json.load(open(D / "MANIFEST_35_smoke.json"))["trials"]}; o35 = json.load(open("results/phase_3_5/models/o35.json")) if Path("results/phase_3_5/models/o35.json").exists() else None
    rows = []
    for f in sorted(Path(f"results/phase_3_5/eval/smoke/{a.ctrl}").glob("*.json")):
        r = json.load(open(f))
        if r["id"] in SM:
            t = SM[r["id"]]; rows.append(dict(x=task_feat(t, r["tool"], r["grasp_id"], o35), y=int(r["success"]), obj=t["asset"], tool=r["tool"], id=r["id"]))
    X = np.array([r["x"] for r in rows], float); y = np.array([r["y"] for r in rows], float); mu = X.mean(0); sd = X.std(0) + 1e-6; Z = (X - mu) / sd; rng = np.random.default_rng(0)
    W = [logit_fit(Z[idx], y[idx], a.l2).tolist() for idx in (rng.integers(0, len(y), len(y)) for _ in range(5))]
    # leave-one-tool-out and leave-one-object-out estimates (held-out ranking of configurations within a task is what matters)
    def loo(key):
        s = np.zeros(len(y))
        for v in sorted({r[key] for r in rows}):
            te = np.array([r[key] == v for r in rows]); w = logit_fit(Z[~te], y[~te], a.l2); s[te] = 1 / (1 + np.exp(-(np.c_[Z[te], np.ones(te.sum())] @ w)))
        return s
    out = dict(ctrl=a.ctrl, n=len(rows), rate=float(y.mean()), names=TASK_NAMES + (["o35_face"] if o35 else []), mu=mu.tolist(), sd=sd.tolist(), w=W, generated=time.strftime("%Y-%m-%d %H:%M CET"))
    for key in ("tool", "obj"):
        s = loo(key); out[f"loo_{key}_auc"] = auc(y, s); out[f"loo_{key}_brier"] = float(np.mean((s - y) ** 2))
        # within-task ranking: tasks sharing scene/object/goal (pair_id) across tool-grasps
        by = defaultdict(list)
        for r, sc in zip(rows, s):
            by[SM[r["id"]]["pair_id"] + "|" + SM[r["id"]]["cell"]["context"]].append((sc, r["y"]))
        pairs = [(1.0 if si > sj else 0.5 if si == sj else 0.0) for v in by.values() for (si, yi) in v for (sj, yj) in v if yi == 1 and yj == 0]
        out[f"loo_{key}_within_task_auc"] = float(np.mean(pairs)) if pairs else float("nan")
    (S / "v35.json").write_text(json.dumps(out)); print({k: v for k, v in out.items() if k not in ("mu", "sd", "w", "names")})


def v35_score(V, x):
    z = (np.array(x) - np.array(V["mu"])) / np.array(V["sd"]); p = np.array([1 / (1 + np.exp(-(np.r_[z, 1.0] @ np.array(w)))) for w in V["w"]]); return float(p.mean() - 0.5 * p.std()), float(p.mean())


def select(a):
    T = json.load(open(D / "MANIFEST_35_selection.json"))["tasks"]; V = json.load(open(S / "v35.json")); o35 = json.load(open("results/phase_3_5/models/o35.json")) if "o35_face" in V["names"] else None
    SM = json.load(open(D / "MANIFEST_35_smoke.json")); smoke = {}
    for f in Path(f"results/phase_3_5/eval/smoke/{V['ctrl']}").glob("*.json"):
        r = json.load(open(f)); smoke[r["id"]] = r
    # dev choices: universal fixed and per-thinness-bin fixed (6 bins = the 6 dev objects' thinness quantiles)
    by_cfg = defaultdict(lambda: [0, 0]); by_bin = defaultdict(lambda: defaultdict(lambda: [0, 0])); dev_objs = SM["objects"]; thin_dev = [obj_geom(o)["thin"] for o in dev_objs]
    for t in SM["trials"]:
        r = smoke.get(t["id"])
        if r is None:
            continue
        c = f"{t['tool'][4:]}:{t['grasp_id'].split(':')[-1]}" if False else t["grasp_id"]; by_cfg[c][0] += int(r["success"]); by_cfg[c][1] += 1; by_bin[dev_objs.index(t["asset"])][c][0] += int(r["success"]); by_bin[dev_objs.index(t["asset"])][c][1] += 1
    fixed = max(by_cfg, key=lambda c: (by_cfg[c][0] / max(by_cfg[c][1], 1), by_cfg[c][1], c)); catfix = {b: max(d, key=lambda c: (d[c][0] / max(d[c][1], 1), d[c][1], c)) for b, d in by_bin.items()}
    bin_of = lambda asset: int(np.argmin([abs(obj_geom(asset)["thin"] - x) for x in thin_dev]))
    # geometry rule z-scores over the catalog
    G = {g: CAT["grasps"][g] for g in CFGS}; reach = np.array([G[g]["tip_reach_m"] for g in CFGS]); expo = np.array([float((G[g].get("exposed") or {}).get("working", 0.0)) for g in CFGS]); mass = np.array([CAT["tools"][G[g]["tool"]]["mass_kg"] for g in CFGS]); stat = np.array([G[g]["station_frac"] for g in CFGS])
    z = lambda v: (v - v.mean()) / (v.std() + 1e-9); geo_s = z(reach) + z(expo) - 0.5 * z(mass) + 0.5 * z(stat); geo_cfg = CFGS[int(np.argmax(geo_s))]
    refs = {tool: v["reference_grasp"] for tool, v in CAT["tools"].items() if v["status"] == "ok"}; fixed_tool = CAT["grasps"][fixed]["tool"]
    sel = defaultdict(dict); scores = {}; t0 = time.time()
    for i, t in enumerate(T):
        rng = np.random.default_rng(int(hashlib.sha1(("sel35" + t["id"]).encode()).hexdigest()[:8], 16)); sel["fixed"][t["id"]] = fixed; sel["catfix"][t["id"]] = catfix.get(bin_of(t["asset"]), fixed); sel["random"][t["id"]] = CFGS[int(rng.integers(len(CFGS)))]; sel["geo"][t["id"]] = geo_cfg
        sc = {g: v35_score(V, task_feat(t, G[g]["tool"], g, o35)) for g in CFGS}; scores[t["id"]] = {g: round(v[1], 4) for g, v in sc.items()}
        sel["TG"][t["id"]] = max(CFGS, key=lambda g: (sc[g][0], g)); sel["T"][t["id"]] = max(refs.values(), key=lambda g: (sc[g][0], g)); sel["G"][t["id"]] = max([g for g in CFGS if G[g]["tool"] == fixed_tool], key=lambda g: (sc[g][0], g))
        if i % 100 == 0:
            print(i, f"{time.time() - t0:.0f}s", flush=True)
    plan = {t["id"]: sorted({sel[arm][t["id"]] for arm in sel}) for t in T}; n_unique = sum(len(v) for v in plan.values())
    body = dict(generated=time.strftime("%Y-%m-%d %H:%M CET"), ctrl=V["ctrl"], fixed=fixed, fixed_dev=by_cfg[fixed], catfix=catfix, geo_cfg=geo_cfg, n_tasks=len(T), n_unique_runs=n_unique, arms=dict(sel), diversity={arm: len(set(sel[arm].values())) for arm in sel},
                tools_chosen={arm: sorted({CAT["grasps"][g]["tool"][4:] for g in sel[arm].values()}) for arm in sel}, scores_v35=scores, v35_sha=hashlib.sha256((S / "v35.json").read_bytes()).hexdigest()[:12])
    (S / "selections.json").write_text(json.dumps(body)); (S / "plan.json").write_text(json.dumps(plan)); print("fixed", fixed, by_cfg[fixed], "geo", geo_cfg, "unique runs", n_unique, "diversity", body["diversity"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["fit", "select"]); ap.add_argument("--ctrl", default="t35"); ap.add_argument("--l2", type=float, default=2.0); a = ap.parse_args()
    fit(a) if a.cmd == "fit" else select(a)
