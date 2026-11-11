"""Phase 3.6 tool/grasp SELECTION (instruction §6): selectors over the crossed outcome panel, offline test by lookup, deployment plan.
Labels: results/phase_3_6/eval/cross_dev/<ctrl>/<trial>.json (MANIFEST_36_cross_dev; task_id groups the configurations of one task): success,
object loss (reason contains 'lost'), t_success (censored: None for failures), init_collision (counted as failure). WM rollout features of the same
(task, cfg) pairs: results/phase_3_6/wmfeat/<set>/<task>__<cfg>.json (scripts/v36/wmfeat36.py; never executed outcomes).
Selectors (same allowed candidates, same labels):
  geo      SEL-GEO: L2 logistic (o35.logit_fit) on feat35 geometry/task features (+ grasp-family one-hots), 5 task-bootstrap members, score = mean - 0.5 std
  wm       SEL-WM (no fitting): progress_best - LAM_LOSS * edge_best - LAM_U * dis_best / 0.1 (wmfeat36 record; infeasible / init collision = -inf)
  wmo      SEL-WM+OUTCOME: pairwise ranker, logistic on z(x_a) - z(x_b) over [geo + WM] features for within-task pairs with different outcomes
           (both orders, 5 category-balanced task-bootstrap members); score = mean member w . z(x); calibrated success / loss heads if >= MIN_HEADS labels
  catfix   category-fixed: per target category (CATALOG_36 targets) the configuration with the best training success (rate, n); fallback fixed36
  fixed36  universal fixed: best single configuration on cross_dev (rate, n, name); wrench_hist = historical 042_adjustable_wrench:g1
  random   seeded uniform choice among the allowed candidates
  python scripts/v36/select36.py fit  [--ctrl ours36_w32]      -> results/phase_3_6/selection/models.json (+ grouped CV on dev: 5-fold by task, leave-one-category-out)
  python scripts/v36/select36.py test [--ctrl ours36_w32]      -> results/phase_3_6/selection/test_36.json + Markdown table (lookup of executed cross_test outcomes)
  python scripts/v36/select36.py plan [--dedup]                -> results/phase_3_6/selection/plan.json (deploy arms; reads only wmfeat records + geometry)
  --root <dir> redirects eval/, wmfeat/ and selection/ (self-test)."""
import argparse, glob, hashlib, json, os, subprocess, sys, time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v35")
from opportunistic_play.phase35.feat35 import features, NAMES
from o35 import logit_fit, auc

D = Path("docs/cross_effector_wm_3_6"); CAT = json.load(open("docs/cross_effector_wm_3_5/CATALOG_35.json")); C36 = json.load(open(D / "CATALOG_36.json"))
CFGS = [g for g, v in CAT["grasps"].items() if CAT["tools"][v["tool"]]["status"] == "ok"]; TOOL = {g: CAT["grasps"][g]["tool"] for g in CFGS}
GEO_NAMES = [n for n in NAMES if n not in ("hfrac", "F_target", "lead")]
WM_USE = ["n_feasible", "feasible_frac", "J_best", "pred_min_norm", "progress_best", "progress_min", "dis_mean", "dis_best", "edge_best", "edge_mean", "init_collision"]
LAM_LOSS = 1.0; LAM_U = 0.15; K_SHORT = 16; HIST = "042_adjustable_wrench:g1"; L2 = 2.0; MEMBERS = 5; MIN_HEADS = 100; SEED = 0; FOLDS = 5
ARMS = ["primary", "fixed36", "catfix36", "geo36", "wm36", "random36", "wrench_hist"]


def atomic(obj, f):
    f = Path(f); f.parent.mkdir(parents=True, exist_ok=True); tmp = f.with_suffix(f.suffix + ".tmp"); tmp.write_text(json.dumps(obj, indent=0)); os.replace(tmp, f)


def commit():
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return None


def cat_of(asset):
    return (C36["targets"].get(asset) or {}).get("category", "unknown")


def tasks_of(name):
    M = json.load(open(D / f"MANIFEST_36_{name}.json")); out = {}
    for t in M["trials"]:
        out.setdefault(t.get("task_id", t.get("pair_id", t["id"])), t)
    return out, {t["id"]: t for t in M["trials"]}


def wm_vec(rec):
    """wmfeat36 record -> WM_USE vector; None record -> None. Infeasible records (no candidates) get neutral values with n_feasible = 0."""
    if rec is None:
        return None
    v = []
    for k in WM_USE:
        x = rec.get(k)
        if k == "init_collision":
            x = float(bool(x))
        if x is None or (isinstance(x, float) and not np.isfinite(x)):
            x = 0.0
        v.append(float(x))
    return v


def wm_score(rec):
    if rec is None:
        return None
    if rec.get("init_collision") or not rec.get("n_feasible") or rec.get("progress_best") is None:
        return -1e9
    return float(rec["progress_best"] - LAM_LOSS * float(rec.get("edge_best", 0.0)) - LAM_U * float(rec.get("dis_best", 0.0)) / 0.1)


def load_rows(root, name, ctrl):
    """One row per executed (task, cfg): labels from the eval record, geometry features, WM features when the wmfeat record exists."""
    T, trials = tasks_of(name); rows = []; W = Path(root) / "wmfeat" / name
    for f in sorted(glob.glob(str(Path(root) / "eval" / name / ctrl / "*.json"))):
        r = json.load(open(f)); t = trials.get(r["id"])
        if t is None:
            continue
        gid = r.get("grasp_id") or t["grasp_id"]; tid = t.get("task_id", t.get("pair_id")); wf = W / f"{tid}__{gid.replace(':', '-')}.json"; wr = json.load(open(wf)) if wf.exists() else None
        rows.append(dict(task=tid, cfg=gid, tool=TOOL.get(gid, r.get("tool")), cat=cat_of(t["asset"]), asset=t["asset"], success=int(bool(r.get("success"))), loss=int("lost" in str(r.get("reason") or "")), t_success=r.get("t_success"), init=int(r.get("init_status") == "init_collision"),
                         x_geo=[float(v) for v in features(t, TOOL.get(gid, r.get("tool")), gid)[:len(GEO_NAMES)]], x_wm=wm_vec(wr), s_wm=wm_score(wr)))
    return rows, T


# ------------------------------------------------------------------ fitting
def zfit(X):
    X = np.asarray(X, float); return dict(mu=X.mean(0).tolist(), sd=(X.std(0) + 1e-6).tolist())


def z(x, nz):
    return (np.asarray(x, float) - np.array(nz["mu"])) / np.array(nz["sd"])


def task_boot(rows, rng, balance):
    """Task-level bootstrap: tasks drawn with replacement (balance: probability inversely proportional to the category count)."""
    tasks = sorted({r["task"] for r in rows}); cat = {r["task"]: r["cat"] for r in rows}; n_cat = defaultdict(int)
    for t in tasks:
        n_cat[cat[t]] += 1
    p = np.array([1.0 / n_cat[cat[t]] if balance else 1.0 for t in tasks]); p /= p.sum(); pick = rng.choice(len(tasks), len(tasks), replace=True, p=p); cnt = defaultdict(int)
    for i in pick:
        cnt[tasks[i]] += 1
    return cnt


def fit_geo(rows, rng):
    nz = zfit([r["x_geo"] for r in rows]); W = []
    for _ in range(MEMBERS):
        cnt = task_boot(rows, rng, False); idx = [i for i, r in enumerate(rows) for _ in range(cnt[r["task"]])]
        X = np.array([z(rows[i]["x_geo"], nz) for i in idx]); y = np.array([rows[i]["success"] for i in idx], float)
        W.append(logit_fit(X, y, L2).tolist() if 0 < y.sum() < len(y) else (np.r_[np.zeros(X.shape[1]), np.log(max(y.mean(), 1e-3) / max(1 - y.mean(), 1e-3))]).tolist())
    return dict(names=GEO_NAMES, mu=nz["mu"], sd=nz["sd"], w=W, n=len(rows))


def fit_wmo(rows, rng, names, drop_wm=False):
    rows = [r for r in rows if r["x_wm"] is not None]
    if not rows:
        return None
    X = [r["x_geo"] + ([0.0] * len(WM_USE) if drop_wm else r["x_wm"]) for r in rows]; nz = zfit(X); Z = np.array([z(x, nz) for x in X]); by = defaultdict(list)
    for i, r in enumerate(rows):
        by[r["task"]].append(i)
    pairs = [(i, j) for ix in by.values() for i in ix for j in ix if rows[i]["success"] > rows[j]["success"]]
    if not pairs:
        return dict(names=names, mu=nz["mu"], sd=nz["sd"], w=[], n=len(rows), n_pairs=0, heads=None, drop_wm=drop_wm)
    W = []
    for _ in range(MEMBERS):
        cnt = task_boot(rows, rng, True); P = [(i, j) for (i, j) in pairs for _ in range(cnt[rows[i]["task"]])]
        if not P:
            continue
        Dm = np.array([Z[i] - Z[j] for (i, j) in P]); Dm = np.r_[Dm, -Dm]; y = np.r_[np.ones(len(P)), np.zeros(len(P))]; W.append(logit_fit(Dm, y, L2)[:-1].tolist())
    heads = None
    y_s = np.array([r["success"] for r in rows], float); y_l = np.array([r["loss"] for r in rows], float)
    if len(rows) >= MIN_HEADS:
        heads = {k: (logit_fit(Z, yy, L2).tolist() if 0 < yy.sum() < len(yy) else None) for k, yy in (("success", y_s), ("loss", y_l))}
    return dict(names=names, mu=nz["mu"], sd=nz["sd"], w=W, n=len(rows), n_pairs=len(pairs), heads=heads, drop_wm=drop_wm)


def fit_fixed(rows):
    by = defaultdict(lambda: [0, 0]); bc = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in rows:
        by[r["cfg"]][0] += r["success"]; by[r["cfg"]][1] += 1; bc[r["cat"]][r["cfg"]][0] += r["success"]; bc[r["cat"]][r["cfg"]][1] += 1
    key = lambda d: (lambda c: (d[c][0] / d[c][1], d[c][1], c))
    fixed = max(by, key=key(by)) if by else None; catfix = {c: max(d, key=key(d)) for c, d in bc.items()}
    return dict(fixed=fixed, fixed_dev=by.get(fixed), catfix=catfix, catfix_dev={c: bc[c][g] for c, g in catfix.items()}, hist=HIST, hist_dev=by.get(HIST), n_cfgs=len(by))


def fit_all(rows, seed=SEED):
    rng = np.random.default_rng(seed); M = dict(geo=fit_geo(rows, rng), wmo=fit_wmo(rows, rng, GEO_NAMES + WM_USE), **fit_fixed(rows)); return M


# ------------------------------------------------------------------ scoring
def s_geo(M, r):
    zz = z(r["x_geo"], M["geo"]); p = np.array([1 / (1 + np.exp(-(np.r_[zz, 1.0] @ np.array(w)))) for w in M["geo"]["w"]]); return float(p.mean() - 0.5 * p.std())


def s_wmo(Mw, r):
    if Mw is None or r["x_wm"] is None or not Mw["w"]:
        return None
    x = r["x_geo"] + ([0.0] * len(WM_USE) if Mw.get("drop_wm") else r["x_wm"]); zz = z(x, Mw); return float(np.mean([zz @ np.array(w) for w in Mw["w"]]))


def scores(M, rows, sel, rng=None):
    """Selector -> {cfg: score} for the rows of ONE task (None = selector cannot score this candidate)."""
    if sel == "geo":
        return {r["cfg"]: s_geo(M, r) for r in rows}
    if sel == "wm":
        return {r["cfg"]: r["s_wm"] for r in rows}
    if sel in ("wmo", "wmo_nowm", "wmo_shuf"):
        return {r["cfg"]: s_wmo(M.get(sel if sel != "wmo" else "wmo"), r) for r in rows}
    if sel == "fixed":
        return {r["cfg"]: (1.0 if r["cfg"] == M["fixed"] else None) for r in rows}
    if sel == "hist":
        return {r["cfg"]: (1.0 if r["cfg"] == HIST else None) for r in rows}
    if sel == "catfix":
        c = M["catfix"].get(rows[0]["cat"], M["fixed"]); return {r["cfg"]: (1.0 if r["cfg"] == c else None) for r in rows}
    if sel == "random":
        return {r["cfg"]: float(rng.random()) for r in rows}
    if sel == "oracle":
        return {r["cfg"]: float(r["success"]) for r in rows}
    raise KeyError(sel)


def evaluate(M, rows, sels, seed=SEED):
    """Lookup evaluation on executed outcomes: per task argmax of the selector's score among the executed configurations."""
    by = defaultdict(list)
    for r in rows:
        by[r["task"]].append(r)
    tasks = sorted(by); out = {}; n_all1 = sum(all(r["success"] for r in by[t]) for t in tasks); n_all0 = sum(not any(r["success"] for r in by[t]) for t in tasks)
    for sel in sels:
        rng = np.random.default_rng(seed + 17); ch = {}; auc_pairs = []; auc_tasks = []; top = {1: [], 2: []}; chosen_cfg = {}
        for t in tasks:
            rs = by[t]; sc = scores(M, rs, sel, rng); ok = [r for r in rs if sc[r["cfg"]] is not None]
            if not ok:
                continue
            order = sorted(ok, key=lambda r: (-sc[r["cfg"]], r["cfg"])); ch[t] = order[0]; chosen_cfg[t] = order[0]["cfg"]
            if any(r["success"] for r in rs):
                for k in top:
                    top[k].append(int(any(r["success"] for r in order[:k])))
            P = [r for r in ok if r["success"]]; N = [r for r in ok if not r["success"]]
            if P and N:
                pp = [1.0 if sc[p["cfg"]] > sc[n["cfg"]] else 0.5 if sc[p["cfg"]] == sc[n["cfg"]] else 0.0 for p in P for n in N]; auc_pairs += pp; auc_tasks.append(float(np.mean(pp)))
        n = len(ch); succ = sum(r["success"] for r in ch.values()); orc = sum(max(r["success"] for r in by[t]) for t in ch); loss = sum(r["loss"] for r in ch.values())
        cats = defaultdict(lambda: [0, 0, 0])
        for t, r in ch.items():
            c = cats[r["cat"]]; c[0] += r["success"]; c[1] += max(x["success"] for x in by[t]); c[2] += 1
        out[sel] = dict(n=n, coverage=f"{n}/{len(tasks)}", success=succ, oracle=orc, rate=(succ / n if n else None), oracle_rate=(orc / n if n else None), regret=((orc - succ) / n if n else None), loss=loss,
                        auc_pairs=(float(np.mean(auc_pairs)) if auc_pairs else None), auc_tasks=(float(np.mean(auc_tasks)) if auc_tasks else None), n_auc_tasks=len(auc_tasks), top1=(float(np.mean(top[1])) if top[1] else None), top2=(float(np.mean(top[2])) if top[2] else None), n_top=len(top[1]),
                        tools=len({TOOL.get(c, c) for c in chosen_cfg.values()}), cfgs=len(set(chosen_cfg.values())), macro_cat={c: dict(success=v[0], oracle=v[1], n=v[2]) for c, v in sorted(cats.items())}, chosen=chosen_cfg)
    return out, dict(n_tasks=len(tasks), n_rows=len(rows), all_success=n_all1, all_fail=n_all0, informative=len(tasks) - n_all1 - n_all0)


def table(res, meta, title):
    L = [f"### {title}", f"tasks {meta['n_tasks']} (rows {meta['n_rows']}; uninformative: all-success {meta['all_success']}, all-fail {meta['all_fail']}; informative {meta['informative']})", "",
         "| selector | covered | success | oracle | regret | loss | within-task AUC (pairs / tasks, n) | top-1 | top-2 | tools / cfgs |", "|---|---|---|---|---|---|---|---|---|---|"]
    f = lambda x, d=3: ("-" if x is None else f"{x:.{d}f}")
    for s, v in res.items():
        L.append(f"| {s} | {v['coverage']} | {v['success']}/{v['n']} = {f(v['rate'])} | {f(v['oracle_rate'])} | {f(v['regret'])} | {v['loss']} | {f(v['auc_pairs'])} / {f(v['auc_tasks'])} ({v['n_auc_tasks']}) | {f(v['top1'])} | {f(v['top2'])} ({v['n_top']}) | {v['tools']} / {v['cfgs']} |")
    return "\n".join(L)


def strip(res):
    return {s: {k: v for k, v in r.items() if k != "chosen"} for s, r in res.items()}


# ------------------------------------------------------------------ commands
def cmd_fit(a):
    rows, T = load_rows(a.root, "cross_dev", a.ctrl); SEL = Path(a.root) / "selection"
    if not rows:
        print(f"pending: no cross_dev records under {a.root}/eval/cross_dev/{a.ctrl}"); return
    n_wm = sum(r["x_wm"] is not None for r in rows); tasks = sorted({r["task"] for r in rows}); print(f"[fit] {len(rows)} labelled (task, cfg) rows, {len(tasks)}/{len(T)} tasks, {n_wm} with WM features, success {sum(r['success'] for r in rows)}/{len(rows)}, loss {sum(r['loss'] for r in rows)}")
    M = fit_all(rows); cv = {}
    rng = np.random.default_rng(SEED); perm = rng.permutation(len(tasks)); folds = {tasks[i]: int(k % FOLDS) for k, i in enumerate(perm)}
    for name, split in (("task5fold", folds), ("loco", {t: next(r["cat"] for r in rows if r["task"] == t) for t in tasks})):
        held = []
        for v in sorted(set(split.values()), key=str):
            tr = [r for r in rows if split[r["task"]] != v]; te = [r for r in rows if split[r["task"]] == v]
            if not tr or not te:
                continue
            Mv = fit_all(tr, seed=SEED + 1); res, _ = evaluate(Mv, te, ["geo", "wm", "wmo", "fixed", "catfix", "hist", "random", "oracle"]); held.append(res)
        agg = {}
        for s in ["geo", "wm", "wmo", "fixed", "catfix", "hist", "random", "oracle"]:
            n = sum(h[s]["n"] for h in held); succ = sum(h[s]["success"] for h in held); orc = sum(h[s]["oracle"] for h in held); aucs = [h[s]["auc_pairs"] for h in held if h[s]["auc_pairs"] is not None]
            agg[s] = dict(n=n, success=succ, rate=(succ / n if n else None), oracle_rate=(orc / n if n else None), regret=((orc - succ) / n if n else None), auc_pairs=(float(np.mean(aucs)) if aucs else None), top1=(float(np.mean([h[s]["top1"] for h in held if h[s]["top1"] is not None])) if any(h[s]["top1"] is not None for h in held) else None))
        cv[name] = agg
        print(f"[fit] held-out {name}: " + "  ".join(f"{s}: {v['success']}/{v['n']} auc={v['auc_pairs'] if v['auc_pairs'] is None else round(v['auc_pairs'], 3)}" for s, v in agg.items()))
    body = dict(ctrl=a.ctrl, n_rows=len(rows), n_tasks=len(tasks), n_tasks_manifest=len(T), n_wm_rows=n_wm, n_success=int(sum(r["success"] for r in rows)), n_loss=int(sum(r["loss"] for r in rows)), lam=dict(loss=LAM_LOSS, U=LAM_U), k_short=K_SHORT, l2=L2, members=MEMBERS, min_heads=MIN_HEADS, seed=SEED, wm_use=WM_USE, geo_names=GEO_NAMES,
                dev_cv=cv, commit=commit(), generated=time.strftime("%Y-%m-%d %H:%M CET"), **M)
    body["sha"] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest(); atomic(body, SEL / "models.json")
    print(f"[fit] fixed36={M['fixed']} {M['fixed_dev']} hist={HIST} {M['hist_dev']} catfix={M['catfix']} wmo_pairs={(M['wmo'] or {}).get('n_pairs')} heads={'yes' if (M['wmo'] or {}).get('heads') else 'no'} -> {SEL / 'models.json'}")


def cmd_test(a):
    SEL = Path(a.root) / "selection"; mf = SEL / "models.json"
    if not mf.exists():
        print("pending: no models.json (run fit)"); return
    M = json.load(open(mf)); rows, T = load_rows(a.root, "cross_test", a.ctrl)
    if not rows:
        print(f"pending: no cross_test records under {a.root}/eval/cross_test/{a.ctrl}"); return
    dev, _ = load_rows(a.root, "cross_dev", a.ctrl); rng = np.random.default_rng(SEED + 5); M["wmo_nowm"] = fit_wmo(dev, rng, GEO_NAMES + WM_USE, drop_wm=True)
    sh = [r for r in dev if r["x_wm"] is not None]; perm = rng.permutation(len(sh)); shuf = [dict(r, x_wm=sh[perm[i]]["x_wm"]) for i, r in enumerate(sh)]; M["wmo_shuf"] = fit_wmo(shuf, rng, GEO_NAMES + WM_USE)
    sels = ["wmo", "geo", "wm", "fixed", "catfix", "hist", "random", "oracle", "wmo_nowm", "wmo_shuf"]; res, meta = evaluate(M, rows, sels)
    n_wm = sum(r["x_wm"] is not None for r in rows); md = table(res, meta, f"cross_test lookup ({a.ctrl}; {n_wm}/{len(rows)} rows with WM features; models {M['sha'][:12]})"); print(md)
    print("macro by target category (chosen success / oracle / n):"); print("| selector | " + " | ".join(sorted({r['cat'] for r in rows})) + " |")
    for s in sels:
        print(f"| {s} | " + " | ".join((f"{v['success']}/{v['oracle']}/{v['n']}" if (v := res[s]['macro_cat'].get(c)) else "-") for c in sorted({r['cat'] for r in rows})) + " |")
    atomic(dict(ctrl=a.ctrl, models_sha=M["sha"], n_rows=len(rows), n_wm_rows=n_wm, meta=meta, results=strip(res), chosen={s: res[s]["chosen"] for s in sels}, markdown=md, commit=commit(), generated=time.strftime("%Y-%m-%d %H:%M CET")), SEL / "test_36.json"); print("->", SEL / "test_36.json")


def cmd_plan(a):
    SEL = Path(a.root) / "selection"; mf = SEL / "models.json"
    if not mf.exists():
        print("pending: no models.json (run fit)"); return
    M = json.load(open(mf)); T, _ = tasks_of("deploy"); W = Path(a.root) / "wmfeat" / "deploy"; sf = SEL / "shortlist_deploy.json"; S = json.load(open(sf)) if sf.exists() else None
    plan = {arm: {} for arm in ARMS}; cands = {}; pending = []; n_wm = 0
    for tid, t in T.items():
        rec = {}; short = None
        for f in W.glob(f"{tid}__*.json"):
            r = json.load(open(f)); rec[r["cfg"]] = r; short = short or (r.get("shortlist") or {}).get("cfgs")
        short = (S["tasks"].get(tid) if S else None) or short
        if short is None:
            pending.append(tid); continue
        cands[tid] = short; rows = [dict(task=tid, cfg=g, tool=TOOL[g], cat=cat_of(t["asset"]), asset=t["asset"], success=None, loss=None, x_geo=[float(v) for v in features(t, TOOL[g], g)[:len(GEO_NAMES)]], x_wm=wm_vec(rec.get(g)), s_wm=wm_score(rec.get(g))) for g in short]
        rng = np.random.default_rng(int(hashlib.sha1(("sel36" + tid).encode()).hexdigest()[:8], 16)); pick = lambda sc: max((g for g in sc if sc[g] is not None), key=lambda g: (sc[g], g), default=None)
        plan["fixed36"][tid] = M["fixed"]; plan["catfix36"][tid] = M["catfix"].get(cat_of(t["asset"]), M["fixed"]); plan["wrench_hist"][tid] = HIST; plan["geo36"][tid] = pick(scores(M, rows, "geo")); plan["random36"][tid] = short[int(rng.integers(len(short)))]
        if all(r["x_wm"] is not None for r in rows):
            n_wm += 1; plan["wm36"][tid] = pick(scores(M, rows, "wm")); p = pick(scores(M, rows, "wmo")); plan["primary"][tid] = p if p is not None else plan["geo36"][tid]
    body = dict(arms=plan, candidates=cands, pending_wmfeat=pending, n_tasks=len(T), n_with_wm=n_wm, k_short=(S or {}).get("k", K_SHORT), shortlist_source=(S or {}).get("source"), frozen=time.strftime("%Y-%m-%d %H:%M CET"), models_sha=M["sha"], commit=commit(), note="selection reads wmfeat records and geometry only; no deploy outcome is read")
    atomic(body, SEL / "plan.json"); dd = {(t, c) for arm in plan for t, c in plan[arm].items() if c}; print(f"[plan] {len(T)} tasks, {len(cands)} with shortlist, {n_wm} with complete WM features, {len(pending)} pending wmfeat; diversity " + ", ".join(f"{arm}={len(set(plan[arm].values()))}" for arm in ARMS) + f" -> {SEL / 'plan.json'}")
    if a.dedup:
        print(f"[plan] distinct (task, cfg) executions needed: {len(dd)} (sum over arms {sum(len(plan[arm]) for arm in ARMS)})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["fit", "test", "plan"]); ap.add_argument("--ctrl", default="ours36_w32"); ap.add_argument("--root", default="results/phase_3_6"); ap.add_argument("--dedup", action="store_true"); a = ap.parse_args()
    dict(fit=cmd_fit, test=cmd_test, plan=cmd_plan)[a.cmd](a)
