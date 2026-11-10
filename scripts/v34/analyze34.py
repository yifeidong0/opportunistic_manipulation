"""Phase 3.4 tables from validated records -> docs/cross_effector_wm_3_4/RESULTS_34.md (atomic) and results/phase_3_4/summary_34.json.
Dev: crossed matrix (selection opportunity, ranking quality per outer-score variant, execution ceiling). Test: every selector on the same eligible
tasks, end-to-end success over requested eligible task scenes; paired McNemar, task and object-clustered bootstrap, interactions.
  python scripts/v34/analyze34.py [--sel main] [--variant J1]"""
import argparse, json, os, subprocess, sys, time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
sys.path.insert(0, "scripts/v34")
from lib34 import BYID, CAT, CID, FIXS, GRASPS, NAMES, RES, TOOLS, D4, J, admissible, cfg, eff, exec_id, load_outcomes, load_scores, reach, tasks
from stats34 import auc_within, boot_diff, boot_stat, mcnemar, wilson

VARIANTS = ["J0", "J1", "Jmin", "J2", "J2m", "J0+a", "J1+a", "Jmin+a", "J2+a", "J2m+a", "J1+ar", "J2+ar", "R+a"]; ARMS = ["fixed", "wm_T", "wm_G", "wm_F", "wm_TG", "wm_TF", "wm_GF", "wm_TGF"]; SHORTN = {c: c.replace("043_phillips_screwdriver", "screwdriver").replace("048_hammer", "hammer").replace("033_spatula", "spatula").replace("025_mug", "mug") for c in CID}
TOOLN = {t: t[8:].replace("phillips_screwdriver", "screwdriver") for t in TOOLS}


def pct(k, n):
    return f"{k}/{n} = {100 * k / n:.1f} %" if n else "–"


def ci(k, n):
    lo, hi = wilson(k, n); return f"[{lo:.1f}, {hi:.1f}]" if n else ""


def ret_table(S_, O, exclude=None):
    """(predicted first-primitive slip, drop) over executed dev episodes with a manipulation phase, optionally excluding one task."""
    X = []
    for x, r in O.items():
        tid, ck = x.split("__")
        if tid == exclude or r["acq_fail"]:
            continue
        cid = next(c for c in CID if c.replace("|", "-") == ck); sc = (S_.get(tid) or {}).get(cid)
        if sc and sc[0].get("d1"):
            X.append((float(np.mean([s_["d1"]["slip_mm"] for s_ in sc if s_.get("d1")])), int(r["reason"] == "drop")))
    return X


_RET_CACHE = {}


def loto_ret(tid, S_, O):
    """Retention model fitted on dev episodes of all OTHER tasks (leave-one-task-out, so the dev AUC of +ar variants is not in-sample)."""
    if tid not in _RET_CACHE:
        from lib34 import fit_logistic
        X = ret_table(S_, O, exclude=tid); _RET_CACHE[tid] = fit_logistic([a for a, _ in X], [b for _, b in X])
    return _RET_CACHE[tid]


def catalog_section(L):
    M = json.load(open(D4 / "MANIFEST_34.json")); ACQ = json.load(open(D4 / "ACQ_PRIOR_34.json"))["grasps"]; W = json.load(open("results/phase_3_2/wm/w32/data_manifest.json"))
    L += ["## Table 1 — configuration catalog, screening and provenance", "", "| tool | grasp | family · exposed end | family in W32 play data | screening worst transport slip (mm / deg) | acquisition + transport in Phase 3.3 records |", "|---|---|---|---|---|---|"]
    for t_ in TOOLS:
        for g in CAT["grasps"][t_]:
            a = ACQ[g["id"]]; L.append(f"| {TOOLN[t_]} | {g['id'].split(':')[1]} ({g['slot']}) | {g['family']} · {g['affordance']} | {'yes' if g['split32'] == 'train' else 'no (held-out family in Phase 3.2)'} | {g['transport_worst'][0]:.2f} / {g['transport_worst'][1]:.2f} | {a['acquired_and_transported']}/{a['trials']} |")
    fa = M["fixture_admissible"]; L += ["", f"Fixture options: none; wall +x (far side); wall −y. Admissible walls (geometry only, before outcomes): dev +x {fa['dev']['wall_px']}/{M['by_split']['dev']}, −y {fa['dev']['wall_my']}/{M['by_split']['dev']}; test +x {fa['test']['wall_px']}/{M['by_split']['test']}, −y {fa['test']['wall_my']}/{M['by_split']['test']} (rejections: " + ", ".join(f"{k} {v}" for k, v in M["fixture_rejections"].items()) + ").",
          f"Tasks: dev {M['by_split']['dev']} ({', '.join(f'{k} {v}' for k, v in M['by_stratum']['dev'].items())}), test {M['by_split']['test']} in blocks {M.get('by_block')} ({', '.join(f'{k} {v}' for k, v in M['by_stratum']['test'].items())}); thin-box-upright exclusions {M['dropped']['thin_upright']}. Objects (all in W32 play, so new scenes test task generalisation only): {', '.join(M['objects'])}.",
          f"World model W32: {W['episodes']} play episodes, {W['ticks']} ticks, {len(W['objects'])} objects × {len(W['tools'])} tools; no Phase 3.4 data used for training.", ""]


def dev_section(L, summ):
    D = tasks("dev"); O = load_outcomes("dev"); S, el = load_scores([0, 1]); Dk = [t for t in D if el.get(t["id"], True)]
    rows = {t["id"]: {c: O.get(exec_id(t["id"], c)) for c in CID if admissible(t, c)} for t in Dk}; comp = [t for t in Dk if all(v is not None for v in rows[t["id"]].values())]
    n_rec = sum(1 for t in Dk for v in rows[t["id"]].values() if v is not None); n_all = sum(len(rows[t["id"]]) for t in Dk)
    L += [f"## Dev crossed matrix (pilot)", "", f"Records {n_rec} / {n_all} admissible (task, configuration) episodes; complete task rows {len(comp)} / {len(Dk)} (eligible dev tasks; {len(D) - len(Dk)} ineligible by the robot-free settle check)." , ""]
    if not comp:
        return
    sv = lambda t, c: float(O[exec_id(t["id"], eff(t, c))]["success"])
    # per configuration (with no-fixture fallback where a wall is inadmissible)
    L += ["### Success per configuration (complete dev rows; an inadmissible wall falls back to no fixture)", "", "| configuration | success | rate [95 %] | admissible as listed |", "|---|---|---|---|"]
    cs = {c: [sv(t, c) for t in comp] for c in CID}; order = sorted(CID, key=lambda c: -np.mean(cs[c]))
    for c in order:
        k = int(sum(cs[c])); L.append(f"| {SHORTN[c]} | {pct(k, len(comp))} | {ci(k, len(comp))} | {sum(admissible(t, c) for t in comp)}/{len(comp)} |")
    L.append("")
    # marginal by tool / grasp slot / fixture
    L += ["### Marginals (mean over the other two choices, complete rows)", "", "| choice | success rate |", "|---|---|"]
    for t_ in TOOLS:
        L.append(f"| tool {TOOLN[t_]} | {100 * np.mean([cs[c] for c in CID if BYID[c]['tool'] == t_]):.1f} % |")
    for j in range(2):
        L.append(f"| grasp slot {'ab'[j]} ({', '.join(GRASPS[t_][j].split(':')[1] for t_ in TOOLS)}) | {100 * np.mean([cs[c] for c in CID if BYID[c]['grasp_id'] == GRASPS[BYID[c]['tool']][j]]):.1f} % |")
    for f in FIXS:
        Tf = [t for t in comp if t["fixture_options"][f]["ok"]]
        if Tf:
            L.append(f"| fixture {f} (tasks where admissible: {len(Tf)}) | {100 * np.mean([float(O[exec_id(t['id'], c)]['success']) for t in Tf for c in CID if BYID[c]['fixture'] == f]):.1f} % |")
    L.append("")
    # how much of the outcome variance is explained by the task, the configuration, or neither (linear-probability two-way fixed effects, executed cells)
    cells_ = [(t["id"], c, float(O[exec_id(t["id"], c)]["success"])) for t in comp for c in CID if admissible(t, c)]
    if cells_:
        ti = {k: i for i, k in enumerate(sorted({x[0] for x in cells_}))}; cidx = {k: i for i, k in enumerate(CID)}; y_ = np.array([x[2] for x in cells_])
        def r2(use_t, use_c):
            cols = [np.ones(len(y_))]
            if use_t:
                cols += [np.array([float(ti[x[0]] == k) for x in cells_]) for k in range(1, len(ti))]
            if use_c:
                cols += [np.array([float(cidx[x[1]] == k) for x in cells_]) for k in range(1, len(cidx))]
            X_ = np.stack(cols, 1); b_, *_ = np.linalg.lstsq(X_, y_, rcond=None); res = y_ - X_ @ b_; return 1 - res.var() / max(y_.var(), 1e-12)
        rt, rc_, rtc = r2(True, False), r2(False, True), r2(True, True); summ["dev_variance"] = dict(task=rt, config=rc_, both=rtc, n=len(cells_))
        L += [f"**What explains the outcome?** Over the {len(cells_)} executed dev cells (success 0/1), a task-only model explains {100 * rt:.0f} % of the variance, a configuration-only model {100 * rc_:.0f} %, both together {100 * rtc:.0f} %; the remaining {100 * (1 - rtc):.0f} % is task × configuration interaction plus run-to-run randomness (the seed-1 replicate separates the two).", ""]
    # fixture effect, paired within task and tool-grasp (dev): wall vs no fixture on tasks where the wall is admissible
    L += ["### Fixture effect on dev (paired: same task, same tool and grasp)", "", "| comparison | pairs | success with wall | success without | Δ pp [95 %] | McNemar p | drops with / without | fixture-object contact in wall episodes |", "|---|---|---|---|---|---|---|---|"]; summ["dev_fixture"] = {}
    for f in ("wall_px", "wall_my"):
        a_, b_, dr_a, dr_b, envc = [], [], 0, 0, []
        for t in comp:
            if not t["fixture_options"][f]["ok"]:
                continue
            for t_ in TOOLS:
                for g in GRASPS[t_]:
                    x = O[exec_id(t["id"], cfg(t_, g, f))]; y_ = O[exec_id(t["id"], cfg(t_, g, "none"))]; a_.append(int(x["success"])); b_.append(int(y_["success"])); dr_a += int(x["drop"]); dr_b += int(y_["drop"]); envc.append(int((x.get("env_ticks") or 0) > 0))
        if a_:
            p_, n10, n01 = mcnemar(a_, b_); lo, hi = boot_diff(a_, b_); summ["dev_fixture"][f] = dict(n=len(a_), with_=float(np.mean(a_)), without=float(np.mean(b_)), p=p_)
            L.append(f"| {f} vs none | {len(a_)} | {100 * np.mean(a_):.1f} % | {100 * np.mean(b_):.1f} % | {100 * (np.mean(a_) - np.mean(b_)):+.1f} [{lo:+.1f}, {hi:+.1f}] | {p_:.3f} | {dr_a} / {dr_b} | {sum(envc)}/{len(envc)} episodes |")
    L.append("")
    # best tool-grasp per object and per stratum in hindsight (dev, fixture marginalised with the no-fixture fallback)
    TG = [(t_, g) for t_ in TOOLS for g in GRASPS[t_]]; tg_s = lambda ts, t_, g: [sv(t, cfg(t_, g, f)) for t in ts for f in FIXS]
    L += ["### Best tool and grasp per object and per task type in hindsight (dev; successes over tasks × 3 fixture options)", "", "| group | n tasks | " + " | ".join(f"{TOOLN[t_]} :{g.split(':')[1]}" for t_, g in TG) + " | best |", "|---|---|" + "---|" * (len(TG) + 1)]; summ["dev_best_tg"] = {}
    for key, grp_ in [("object", sorted({t["asset"] for t in comp})), ("stratum", ["pos", "yaw", "face", "pose_yaw"])]:
        for gv in grp_:
            ts = [t for t in comp if (t["asset"] if key == "object" else t["strat"]) == gv]
            if not ts:
                continue
            vals = [np.mean(tg_s(ts, t_, g)) for t_, g in TG]; b = int(np.argmax(vals)); tie = [i for i, v in enumerate(vals) if v >= vals[b] - 1e-9]
            summ["dev_best_tg"][f"{key}:{gv}"] = dict(best=[f"{TG[i][1]}" for i in tie], rate=float(vals[b]), n=len(ts))
            L.append(f"| {key}: {gv[:26]} | {len(ts)} | " + " | ".join(f"{100 * v:.0f} %" for v in vals) + f" | {', '.join(f'{TOOLN[TG[i][0]]} :{TG[i][1].split(chr(58))[1]}' for i in tie)} |")
    L.append("")
    # opportunity / ceiling / ranking
    best = [max(sv(t, c) for c in CID) for t in comp]; mean_c = [np.mean([sv(t, c) for c in CID]) for t in comp]; univ = order[0]
    L += ["### Selection opportunity, execution ceiling, ranking quality", "", f"* Hindsight oracle (any configuration succeeds; optimistic, chosen and scored on the same single-seed runs): {pct(int(sum(best)), len(comp))}.",
          f"* Best single configuration in hindsight ({SHORTN[univ]}, in-sample): {pct(int(sum(cs[univ])), len(comp))}; mean configuration (= random expectation): {100 * np.mean(mean_c):.1f} %.",
          f"* Execution ceiling: {len(comp) - int(sum(best))} / {len(comp)} tasks where no configuration succeeds; {sum(1 for t in comp if all(sv(t, c) for c in CID))} tasks where every configuration succeeds; informative tasks (mixed outcomes): {sum(1 for t in comp if 0 < np.mean([sv(t, c) for c in CID]) < 1)}.", ""]
    by_s = defaultdict(list)
    for t, b, m in zip(comp, best, mean_c):
        by_s[t["strat"]].append((b, m, sv(t, univ)))
    L += ["| stratum | tasks | oracle | best fixed (in-sample) | mean configuration |", "|---|---|---|---|---|"]
    for s_, v in sorted(by_s.items()):
        L.append(f"| {s_} | {len(v)} | {100 * np.mean([x[0] for x in v]):.0f} % | {100 * np.mean([x[2] for x in v]):.0f} % | {100 * np.mean([x[1] for x in v]):.0f} % |")
    L.append("")
    L += ["**Ranking quality of the outer score variants on dev** (within-task AUC over admissible configurations; top-1 = success of the configuration each variant ranks first, by lookup in the crossed matrix).", "",
          "| variant | tasks scored | within-task AUC (mean over informative tasks) | pair-weighted AUC | top-1 success | top-1 on informative tasks |", "|---|---|---|---|---|---|"]; summ["dev_rank"] = {}
    for reps in (((0,), (0, 1)) if any((RES / "scores" / "r1").glob("*.json")) else ((0,),)):
        S_, _ = load_scores(list(reps))
        for v in VARIANTS:
            R_ = []; top = []; topi = []
            for t in comp:
                if t["id"] not in S_ or any(c not in S_[t["id"]] for c in rows[t["id"]]):
                    continue
                ret = loto_ret(t["id"], S_, O) if (v.endswith("+ar") or v == "R+a") else None
                C = list(rows[t["id"]]); Jv = [J(S_[t["id"]][c], v, BYID[c]["grasp_id"], ret) for c in C]; y = [int(O[exec_id(t["id"], c)]["success"]) for c in C]; R_.append((Jv, y)); k = int(np.argmin(Jv)); top.append(y[k])
                if 0 < np.mean(y) < 1:
                    topi.append(y[k])
            if not R_:
                continue
            a, n_inf, aw = auc_within(R_); summ["dev_rank"][f"{v}_r{len(reps)}"] = dict(auc=a, n=n_inf, auc_w=aw, top1=float(np.mean(top)), n_top=len(top))
            L.append(f"| {v} (reps {'+'.join(map(str, reps))}) | {len(R_)} | {a:.3f} ({n_inf} tasks) | {aw:.3f} | {pct(int(sum(top)), len(top))} | {pct(int(sum(topi)), len(topi))} |")
    L.append("")
    S4, _ = load_scores([4])                                                   # horizon diagnostic: imagined closed loop of up to 4 decisions (rep 4)
    if S4:
        L += ["**Ranking quality vs imagined horizon** (score files of the 4-decision imagined closed loop; same complete dev rows):", "", "| score | tasks | within-task AUC | pair-weighted AUC | top-1 success |", "|---|---|---|---|---|"]; summ["dev_horizon"] = {}
        for v in ["H1", "H2", "H3", "H4", "J4", "J4best", "J4+a", "H1+a"]:
            R_ = []; top = []
            for t in comp:
                if t["id"] not in S4 or any(c not in S4[t["id"]] for c in rows[t["id"]]):
                    continue
                C = list(rows[t["id"]]); Jv = [J(S4[t["id"]][c], v, BYID[c]["grasp_id"]) for c in C]; y = [int(O[exec_id(t["id"], c)]["success"]) for c in C]; R_.append((Jv, y)); top.append(y[int(np.argmin(Jv))])
            if R_:
                a_, n_inf, aw = auc_within(R_); summ["dev_horizon"][v] = dict(auc=a_, n=n_inf, auc_w=aw, top1=float(np.mean(top)), n_top=len(top))
                L.append(f"| {v} | {len(R_)} | {a_:.3f} ({n_inf} informative) | {aw:.3f} | {pct(int(sum(top)), len(top))} |")
        L.append("")
    # first-step diagnostic: predicted vs realized progress of the first intention, and realized first progress vs end-to-end success (within task)
    try:
        from scipy.stats import spearmanr
        R0_ = {f.stem: json.load(open(f)) for f in (RES / "eval" / "dev" / "physical").glob("*.json")}; S0_, _ = load_scores([0]); rho_pr, rho_ps, n_ep, agree, predm, realm = [], [], 0, 0, [], []
        for t in comp:
            V = []
            for c in rows[t["id"]]:
                r_ = R0_.get(exec_id(t["id"], c)); sc = (S0_.get(t["id"]) or {}).get(c)
                if not r_ or not sc or not sc[0].get("d1") or not (r_.get("planner") or {}).get("intents"):
                    continue
                it = r_["planner"]["intents"][0]; d1 = sc[0]["d1"]; V.append((sc[0]["e0"] - d1["e_mean"], (it[6] - it[7]) / 30.0, int(r_["success"]))); n_ep += 1; agree += int(d1["src"] == it[0])
            if len(V) >= 6:
                V = np.array(V, float); predm.append(V[:, 0].mean()); realm.append(V[:, 1].mean())
                if V[:, 0].std() > 0 and V[:, 1].std() > 0:
                    rho_pr.append(spearmanr(V[:, 0], V[:, 1]).correlation)
                if 0 < V[:, 2].mean() < 1 and V[:, 1].std() > 0:
                    rho_ps.append(spearmanr(V[:, 1], V[:, 2]).correlation)
        if rho_pr:
            summ["dev_first_step"] = dict(rho_pred_real=float(np.mean(rho_pr)), n_pr=len(rho_pr), rho_real_success=float(np.mean(rho_ps)) if rho_ps else None, n_ps=len(rho_ps), agree=agree, n_ep=n_ep, pred=float(np.mean(predm)), real=float(np.mean(realm)))
            L += [f"**First-step diagnostic** ({n_ep} dev episodes with both an imagined and an executed first decision): the imagined first decision uses the same proposal type as the executed one in {agree}/{n_ep}; within a task, W32's predicted progress of the first primitive vs the realized progress of the executed first intention: mean Spearman ρ = {np.mean(rho_pr):.2f} over {len(rho_pr)} tasks (predicted {np.mean(predm):.2f} vs realized {np.mean(realm):.2f} tolerance units on average); realized first-step progress vs end-to-end success: mean ρ = {np.mean(rho_ps) if rho_ps else float('nan'):.2f} over {len(rho_ps)} informative tasks.", ""]
    except Exception as e:
        L.append(f"(first-step diagnostic failed: {e})")
    # reach and screening as rankers (geometry ingredients) for comparison
    R_ = []
    for t in comp:
        if t["id"] in S and all(c in S[t["id"]] for c in rows[t["id"]]):
            C = list(rows[t["id"]]); R_.append(([-reach(S[t["id"]][c]) for c in C], [int(O[exec_id(t["id"], c)]["success"]) for c in C]))
    if R_:
        a, n_inf, aw = auc_within(R_); L += [f"Reach fraction alone (geometry ingredient) as a ranker: within-task AUC {a:.3f} ({n_inf} tasks), pair-weighted {aw:.3f}.", ""]
    # outcomes taxonomy over the whole matrix
    rs = Counter(("success" if x["success"] else (x["reason"] or ("invalid_start" if x["inv"] else "timeout"))) for t in comp for c in CID if admissible(t, c) for x in [O[exec_id(t["id"], c)]])
    L += ["Outcome taxonomy over all complete-row dev episodes: " + ", ".join(f"{k} {v}" for k, v in rs.most_common()) + ".", ""]
    try:                                                                       # crossed-matrix heatmap (figure for the page)
        import svg34
        selp = RES / "selections_main.json"; var = json.load(open(selp))["variant"] if selp.exists() else "J1+a"; S0, _ = load_scores([0])
        comp_s = sorted(comp, key=lambda t: (["pos", "yaw", "face", "pose_yaw"].index(t["strat"]) if t["strat"] in ("pos", "yaw", "face", "pose_yaw") else 9, t["id"]))
        cells = [[(int(O[exec_id(t["id"], c)]["success"]) if admissible(t, c) else None) for c in CID] for t in comp_s]; marks = {}
        for i, t in enumerate(comp_s):
            if t["id"] in S0 and all(c in S0[t["id"]] for c in CID if admissible(t, c)):
                C = [c for c in CID if admissible(t, c)]; k = min(C, key=lambda c: J(S0[t["id"]][c], var, BYID[c]["grasp_id"])); marks[(i, CID.index(k))] = "●"
            j = CID.index(eff(t, univ)); marks[(i, j)] = "★" if marks.get((i, j)) == "●" else "◆"
        svg = svg34.heatmap([f"{t['strat']} · {t['asset'][:14]}" for t in comp_s], [SHORTN[c] for c in CID], cells, marks, title="dev crossed matrix")
        f = RES / "figures" / "dev_matrix.svg"; f.parent.mkdir(parents=True, exist_ok=True); tmp = f.with_suffix(".tmp"); tmp.write_text(svg); os.replace(tmp, f)
    except Exception as e:
        L.append(f"(heatmap not drawn: {e})")
    # repeatability (seed-1 replicate of no-fixture configurations on face / joint-pose / yaw dev tasks)
    O1 = load_outcomes("dev_a1_s1")
    if O1:
        pairs = [(x, O[x], O1[x]) for x in O1 if x in O]; a0 = np.array([int(p0["success"]) for _, p0, _ in pairs]); a1 = np.array([int(p1["success"]) for _, _, p1 in pairs])
        L += [f"### Repeatability: seed-1 replicate ({len(pairs)} (task, configuration) pairs, no-fixture configurations, face / joint-pose / yaw dev tasks)", ""]
        if len(pairs):
            agree = float((a0 == a1).mean()); p11 = float(a1[a0 == 1].mean()) if (a0 == 1).any() else float("nan"); p10 = float(a1[a0 == 0].mean()) if (a0 == 0).any() else float("nan"); pe = a0.mean() * a1.mean() + (1 - a0.mean()) * (1 - a1.mean()); kappa = (agree - pe) / max(1 - pe, 1e-9)
            tk = sorted({x.split("__")[0] for x, _, _ in pairs}); orc0 = []; orc1 = []; fix1 = []
            nf = [c for c in CID if BYID[c]["fixture"] == "none"]; succ0 = {c: np.mean([int(O[exec_id(t_, c)]["success"]) for t_ in tk if exec_id(t_, c) in O1]) for c in nf}; cbest = max(nf, key=lambda c: succ0[c])
            for t_ in tk:
                C_ = [c for c in nf if exec_id(t_, c) in O1]
                if not C_:
                    continue
                y0 = {c: int(O[exec_id(t_, c)]["success"]) for c in C_}; y1 = {c: int(O1[exec_id(t_, c)]["success"]) for c in C_}; orc0.append(max(y0.values())); pick = next((c for c in C_ if y0[c]), C_[0]); orc1.append(y1[pick]); fix1.append(y1.get(cbest, 0))
            summ["dev_repeat"] = dict(n=len(pairs), agree=agree, kappa=kappa, p_s1_given_s0=p11, p_s1_given_f0=p10, rate0=float(a0.mean()), rate1=float(a1.mean()), oracle_s0=float(np.mean(orc0)), oracle_s0_on_s1=float(np.mean(orc1)), best_fixed_s0=cbest, best_fixed_on_s1=float(np.mean(fix1)), tasks=len(orc0))
            L += [f"* Same outcome on both seeds: {100 * agree:.1f} % (Cohen's κ {kappa:.2f}); success rate seed 0 {100 * a0.mean():.1f} % vs seed 1 {100 * a1.mean():.1f} %; P(success on seed 1 | success on seed 0) = {100 * p11:.1f} %, P(success on seed 1 | failure on seed 0) = {100 * p10:.1f} %.",
                  f"* Honest oracle over these {len(orc0)} tasks and the 8 no-fixture configurations: choosing a configuration that succeeded on seed 0 and running it again on seed 1 succeeds in {100 * np.mean(orc1):.1f} % (vs {100 * np.mean(orc0):.1f} % in hindsight on seed 0); the best single configuration on seed 0 ({SHORTN[cbest]}) succeeds in {100 * np.mean(fix1):.1f} % on seed 1.", ""]
            byt = {}
            for x, p0, p1 in pairs:
                byt.setdefault(x.split("__")[0], []).append((int(p0["success"]), int(p1["success"])))
            L += ["| configurations succeeding on seed 0 (of 8) | tasks | P(success on seed 1 · success on seed 0) | P(success on seed 1 · failure on seed 0) |", "|---|---|---|---|"]; summ["dev_repeat"]["by_k"] = {}
            for lo_, hi_, nm in ((0, 0, "0"), (1, 2, "1–2"), (3, 5, "3–5"), (6, 8, "6–8")):
                V_ = [v for v in byt.values() if lo_ <= sum(a for a, _ in v) <= hi_]; s0 = [b for v in V_ for a, b in v if a]; f0 = [b for v in V_ for a, b in v if not a]
                summ["dev_repeat"]["by_k"][nm] = dict(tasks=len(V_), p_s=(float(np.mean(s0)) if s0 else None), n_s=len(s0), p_f=(float(np.mean(f0)) if f0 else None), n_f=len(f0))
                L.append(f"| {nm} | {len(V_)} | {(f'{100 * np.mean(s0):.0f} % ({sum(s0)}/{len(s0)})') if s0 else '–'} | {(f'{100 * np.mean(f0):.0f} % ({sum(f0)}/{len(f0)})') if f0 else '–'} |")
            L += ["", "Rare successes (tasks where only 1–2 of 8 configurations succeed) mostly do not repeat: the per-task selection opportunity visible in hindsight is largely run-to-run randomness on hard tasks, while on easy tasks every configuration succeeds.", ""]
    summ["dev"] = dict(complete=len(comp), oracle=float(np.mean(best)), best_fixed_insample=float(np.mean(cs[univ])), univ=univ, mean_config=float(np.mean(mean_c)), ceiling=len(comp) - int(sum(best)), config_success={c: float(np.mean(cs[c])) for c in CID})


def test_section(L, summ, sel_name, label="test"):
    f = RES / f"selections_{sel_name}.json"
    if not f.exists():
        L += [f"## {label.capitalize()} comparison", "", "Not started (selections not frozen yet).", ""]; return
    SEL = json.load(open(f)); sub = "test" if SEL["split"] == "test" else SEL["split"]; O = load_outcomes(sub); Pall = SEL["per_task"]; Tm = {t["id"]: t for t in tasks(SEL["split"])}
    PRIMARY = ["fixed", "random", "geo", "wm_TGF"]; pend = len(set(SEL["execute"]) - set(O))
    miss = set(SEL.get("missing", []))
    doneP = [tid for tid in Pall if tid not in miss and all(exec_id(tid, Pall[tid][k]) in O for k in PRIMARY)]; done = [tid for tid in Pall if tid not in miss and Tm[tid].get("block") != "B" and all(exec_id(tid, c) in O for c in Pall[tid].values())]
    L += [f"## {label.capitalize()} comparison (selection file selections_{sel_name}.json, score variant {SEL['variant']}, reps {SEL['reps']})", "",
          f"Status: primary selectors complete on {len(doneP)} / {len(Pall)} eligible tasks;" + (f" all selectors complete on {len(done)} block-A tasks;" if label == "test" else "") + f" {pend} of {len(SEL['execute'])} declared episodes pending; ineligible (robot-free settle drift) {len(SEL['ineligible'])}. Universal fixed configuration (dev-chosen): **{SHORTN.get(SEL['univ'], SEL['univ'])}** (dev success {100 * SEL['univ_dev_success']:.1f} %, in-sample). Reference grasps: " + ", ".join(f"{TOOLN[t]} {g.split(':')[1]}" for t, g in SEL["gref"].items()) + ".", ""]
    if doneP:
        yP = lambda k: [int(O[exec_id(tid, Pall[tid][k])]["success"]) for tid in doneP]; gP = [Tm[tid]["asset"] for tid in doneP]; base = yP("fixed"); summ[label + "_primary"] = {}
        L += [(f"**Primary comparison (H1, H2) on all {len(doneP)} tasks with the primary selectors complete (blocks A + B):**" if label == "test" else f"**{'Transfer extension' if label == 'transfer2' else 'Transfer'} (H5, exploratory): primary selectors on all {len(doneP)} tasks (objects outside W32 training):**"), "", "| selector | end-to-end success [95 %] | vs universal fixed: Δ pp [task bootstrap] [object-clustered] | discordant (+/−) | McNemar p |", "|---|---|---|---|---|"]
        for k in PRIMARY:
            v = yP(k); p_, n10, n01 = mcnemar(v, base); lo, hi = boot_diff(v, base); clo, chi = boot_diff(v, base, gP); summ[label + "_primary"][k] = dict(k=int(sum(v)), n=len(v), d=100 * (np.mean(v) - np.mean(base)), ci=[lo, hi], ci_obj=[clo, chi], p=p_, plus=n10, minus=n01)
            L.append(f"| {NAMES[k]} (`{k}`) | {pct(int(sum(v)), len(v))} {ci(int(sum(v)), len(v))} | {100 * (np.mean(v) - np.mean(base)):+.1f} [{lo:+.1f}, {hi:+.1f}] [{clo:+.1f}, {chi:+.1f}] | {n10} / {n01} | {p_:.3f} |")
        v = yP("wm_TGF"); g_ = yP("geo"); p2, n10, n01 = mcnemar(v, g_); lo, hi = boot_diff(v, g_); clo, chi = boot_diff(v, g_, gP); p1 = summ[label + "_primary"]["wm_TGF"]["p"]
        ps = sorted([("H1", p1), ("H2", p2)], key=lambda x: x[1]); holm = {ps[0][0]: min(1.0, 2 * ps[0][1]), ps[1][0]: min(1.0, max(2 * ps[0][1], ps[1][1]))}
        summ[label + "_primary"]["H2"] = dict(d=100 * (np.mean(v) - np.mean(g_)), ci=[lo, hi], ci_obj=[clo, chi], p=p2, plus=n10, minus=n01); summ[label + "_primary"]["holm"] = holm
        if label == "test":
            L += ["", f"* **H1** WM TGF vs universal fixed: {summ[label + '_primary']['wm_TGF']['d']:+.1f} pp, McNemar p {p1:.3f}, Holm-adjusted {holm['H1']:.3f}.", f"* **H2** WM TGF vs geometry/screening: {100 * (np.mean(v) - np.mean(g_)):+.1f} pp [{lo:+.1f}, {hi:+.1f}] (object-clustered [{clo:+.1f}, {chi:+.1f}]), discordant {n10}/{n01}, McNemar p {p2:.3f}, Holm-adjusted {holm['H2']:.3f}.", ""]
        else:
            L += ["", f"* Transfer: WM TGF vs universal fixed {summ[label + '_primary']['wm_TGF']['d']:+.1f} pp (McNemar p {p1:.3f}); vs geometry {100 * (np.mean(v) - np.mean(g_)):+.1f} pp (p {p2:.3f}); exploratory, {len(doneP)} tasks on 4 objects.", ""]
            return
    P = {tid: Pall[tid] for tid in done}
    L += [f"### All selectors on block A ({len(done)} tasks complete)", ""]
    if not done:
        return
    y = lambda k: [int(O[exec_id(tid, P[tid][k])]["success"]) for tid in done]; grp = [Tm[tid]["asset"] for tid in done]
    sels = [k for k in ["fixed", "objfix", "stratfix", "wm_univ", "wm_objfix", "random", "geo", "seq"] + ARMS[1:] if k in P[done[0]]]
    L += ["| selector | end-to-end success [95 %] | vs universal fixed: Δ pp [task bootstrap] [object-clustered] | discordant (+/−) | McNemar p |", "|---|---|---|---|---|"]; base = y("fixed"); summ[label] = {}
    for k in sels:
        v = y(k); p, n10, n01 = mcnemar(v, base); lo, hi = boot_diff(v, base); clo, chi = boot_diff(v, base, grp)
        summ[label][k] = dict(k=int(sum(v)), n=len(v), d=100 * (np.mean(v) - np.mean(base)), ci=[lo, hi], ci_obj=[clo, chi], p=p, plus=n10, minus=n01)
        L.append(f"| {NAMES[k]} (`{k}`) | {pct(int(sum(v)), len(v))} {ci(int(sum(v)), len(v))} | {100 * (np.mean(v) - np.mean(base)):+.1f} [{lo:+.1f}, {hi:+.1f}] [{clo:+.1f}, {chi:+.1f}] | {n10} / {n01} | {p:.3f} |")
    L.append("")
    # interactions
    Y = {k: np.array(y(k), float) for k in ARMS}; n = len(done)
    def inter(a, b, ab):
        f_ = lambda I: 100 * (Y[ab][I].mean() - Y[a][I].mean() - Y[b][I].mean() + Y["fixed"][I].mean()); return f_(np.arange(n)), boot_stat(f_, n)
    L += ["**Eight-arm decomposition** (WM selection inside nested candidate sets around the universal fixed configuration):", "", "| arm | success | gain over fixed (pp) |", "|---|---|---|"]
    for k in ARMS:
        L.append(f"| {k} | {pct(int(Y[k].sum()), n)} | {100 * (Y[k].mean() - Y['fixed'].mean()):+.1f} |")
    L.append("")
    for a, b, ab in (("wm_T", "wm_G", "wm_TG"), ("wm_T", "wm_F", "wm_TF"), ("wm_G", "wm_F", "wm_GF")):
        v, (lo, hi) = inter(a, b, ab); L.append(f"* Interaction I_{ab[3:]} = S_{ab[3:]} − S_{a[3:]} − S_{b[3:]} + S_fixed = {v:+.1f} pp [{lo:+.1f}, {hi:+.1f}] (exploratory).")
    L.append("")
    # strata
    L += ["| stratum | n | " + " | ".join(sels) + " |", "|---|---|" + "---|" * len(sels)]
    for s_ in ["pos", "yaw", "face", "pose_yaw", "pose_face"]:
        I = [i for i, tid in enumerate(done) if Tm[tid]["strat"] == s_]
        if I:
            L.append(f"| {s_} | {len(I)} | " + " | ".join(f"{100 * np.mean([y(k)[i] for i in I]):.0f} %" for k in sels) + " |")
    L.append("")
    L += ["| object | n | " + " | ".join(sels) + " |", "|---|---|" + "---|" * len(sels)]
    for o in sorted(set(grp)):
        I = [i for i, g_ in enumerate(grp) if g_ == o]; L.append(f"| {o[:28]} | {len(I)} | " + " | ".join(f"{100 * np.mean([y(k)[i] for i in I]):.0f} %" for k in sels) + " |")
    L.append(f"| macro-average over objects | {len(set(grp))} | " + " | ".join(f"{100 * np.mean([np.mean([y(k)[i] for i, g_ in enumerate(grp) if g_ == o]) for o in sorted(set(grp))]):.1f} %" for k in sels) + " |")
    L.append("")
    # ranking on test: within-task AUC of the frozen score over the configurations executed for that task (block A; subset chosen by the selectors)
    Sx, _ = load_scores([0]); Rk = []
    for tid in done:
        C = sorted({c for c in P[tid].values()}); y_ = [int(O[exec_id(tid, c)]["success"]) for c in C]
        if len(C) >= 2 and tid in Sx and all(c in Sx[tid] for c in C):
            Rk.append(([J(Sx[tid][c], SEL["variant"], BYID[c]["grasp_id"]) for c in C], y_))
    if Rk:
        a_, n_inf, aw = auc_within(Rk); summ[label]["rank_auc"] = dict(auc=a_, n=n_inf, auc_w=aw)
        L += [f"**Ranking on test** (frozen score {SEL['variant']}, within-task over the 2–{max(len(r[0]) for r in Rk)} configurations executed per block-A task): mean AUC {a_:.3f} over {n_inf} tasks with mixed outcomes, pair-weighted {aw:.3f}.", ""]
    # failure taxonomy per selector
    L += ["| selector | success | timeout | drop | object lost | acquisition fail | transport drop | workspace | invalid start | other |", "|---|---|---|---|---|---|---|---|---|---|"]
    for k in sels:
        c = Counter()
        for tid in done:
            x = O[exec_id(tid, P[tid][k])]; r = "success" if x["success"] else ("acquisition_failed" if x["reason"] == "acquisition_failed" else x["reason"] or ("invalid_start" if x["inv"] else "timeout")); c[r] += 1
        L.append(f"| {k} | {c['success']} | {c['timeout']} | {c['drop']} | {c['cube_lost']} | {c['acquisition_failed']} | {c['dropped_in_transport']} | {c['tcp_out_of_workspace']} | {c['invalid_start']} | {sum(c.values()) - sum(c[q] for q in ('success','timeout','drop','cube_lost','acquisition_failed','dropped_in_transport','tcp_out_of_workspace','invalid_start'))} |")
    L.append("")
    # selection frequencies
    L += ["**What the WM TGF selector chose** (counts over complete tasks):", "", "| object | tools chosen | grasps chosen | fixtures chosen |", "|---|---|---|---|"]
    for o in sorted(set(grp)):
        C = [BYID[P[tid]["wm_TGF"]] for tid in done if Tm[tid]["asset"] == o]
        L.append(f"| {o[:28]} | " + ", ".join(f"{TOOLN[k]} {v}" for k, v in Counter(c["tool"] for c in C).most_common()) + " | " + ", ".join(f"{k.split(':')[1]} {v}" for k, v in Counter(c["grasp_id"] for c in C).most_common()) + " | " + ", ".join(f"{k} {v}" for k, v in Counter(c["fixture"] for c in C).most_common()) + " |")
    L.append("")
    summ[label]["n_tasks"] = len(done)
    # compute: selection (scorer) and execution time
    sc_files = [json.load(open(f)) for f in (RES / "scores" / "r0").glob("v34[tu]_*.json")]
    if sc_files:
        per_cfg = [v["s"] for d in sc_files for v in d["configs"].values()]; per_task = [d["wall_s"] for d in sc_files]; ex = [O[x]["wall_s"] for x in O if O[x].get("wall_s")]
        L += [f"**Compute.** WM selection: {np.mean(per_task):.0f} s per task on one CPU core (median {np.median(per_task):.0f} s; {np.mean([len(d['configs']) for d in sc_files]):.1f} configurations; {np.mean(per_cfg):.1f} s per configuration for two imagined controller decisions, each = proposal generation + IK walk + W32 rollouts of ≈ 24 proposals × 5 members + the re-roll with release tail; 16 parallel jobs share 16 cores, so single-job times are ≈ 2–3× the uncontended ones). Execution: {np.mean(ex):.0f} s wall per episode (acquisition + transport + ≤ 600 actions). Fixed, random and lookup selectors cost no model evaluation; the geometry selector reuses the reach count of the scorer's IK walk.", ""]


def testcross_section(L, summ):
    """Independent crossed matrix on 24 test tasks (declared 06:14): opportunity, ranking over ALL configurations, regret, variance decomposition."""
    f = RES / "selections_testcross.json"
    if not f.exists():
        return
    TC = json.load(open(f)); O = load_outcomes("test"); S, _ = load_scores([0]); SEL = json.load(open(RES / "selections_main.json")); Tm = {t["id"]: t for t in tasks("test")}
    comp = [tid for tid in TC["tasks"] if all(exec_id(tid, c) in O for c in CID if admissible(Tm[tid], c))]
    L += [f"## Independent crossed matrix on test tasks (exploratory diagnostic, declared 06:14)", "", f"{len(comp)} / {len(TC['tasks'])} test tasks complete with every admissible configuration ({TC['rule']}).", ""]
    if not comp:
        return
    sv = lambda tid, c: int(O[exec_id(tid, eff(Tm[tid], c))]["success"]); best = [max(sv(t, c) for c in CID) for t in comp]; mean_c = [np.mean([sv(t, c) for c in CID]) for t in comp]
    sel_rates = {k: np.mean([sv(t, SEL["per_task"][t][k]) for t in comp]) for k in ("fixed", "wm_TGF", "geo", "random", "wm_univ")}
    R_ = [([J(S[t][c], SEL["variant"], BYID[c]["grasp_id"]) for c in CID if admissible(Tm[t], c)], [sv(t, c) for c in CID if admissible(Tm[t], c)]) for t in comp]; a, n_inf, aw = auc_within(R_)
    cells_ = [(t, c, float(sv(t, c))) for t in comp for c in CID if admissible(Tm[t], c)]; ti = {k: i for i, k in enumerate(sorted({x[0] for x in cells_}))}; cidx = {k: i for i, k in enumerate(CID)}; y_ = np.array([x[2] for x in cells_])
    def r2(ut, uc):
        cols = [np.ones(len(y_))] + ([np.array([float(ti[x[0]] == k) for x in cells_]) for k in range(1, len(ti))] if ut else []) + ([np.array([float(cidx[x[1]] == k) for x in cells_]) for k in range(1, len(cidx))] if uc else [])
        X_ = np.stack(cols, 1); b_, *_ = np.linalg.lstsq(X_, y_, rcond=None); return 1 - (y_ - X_ @ b_).var() / max(y_.var(), 1e-12)
    rt, rc_, rtc = r2(True, False), r2(False, True), r2(True, True)
    summ["test_cross"] = dict(n=len(comp), oracle=float(np.mean(best)), mean_config=float(np.mean(mean_c)), selectors={k: float(v) for k, v in sel_rates.items()}, auc=a, auc_w=aw, n_inf=n_inf, var_task=rt, var_config=rc_, var_both=rtc, ceiling=len(comp) - int(sum(best)))
    L += [f"* Hindsight oracle {100 * np.mean(best):.1f} %, average configuration {100 * np.mean(mean_c):.1f} %, no configuration succeeds on {len(comp) - int(sum(best))} tasks; on these tasks: universal fixed {100 * sel_rates['fixed']:.1f} %, WM TGF {100 * sel_rates['wm_TGF']:.1f} %, geometry {100 * sel_rates['geo']:.1f} %, random {100 * sel_rates['random']:.1f} %, WM-chosen universal {100 * sel_rates['wm_univ']:.1f} %.",
          f"* Ranking of ALL admissible configurations by the frozen score: within-task AUC {a:.3f} over {n_inf} informative tasks (pair-weighted {aw:.3f}).",
          f"* Outcome variance: task {100 * rt:.0f} %, configuration {100 * rc_:.0f} %, both {100 * rtc:.0f} % (dev: 57 / 3 / 60 %).", ""]


def confirm_section(L, summ):
    """Confirmatory block C (declared 07:27): WM-average universal (mug :037, no wall) vs dev-outcome universal (screwdriver :014 + wall -y), new tasks."""
    f = D4 / "CONFIRM_34.json"
    if not f.exists():
        return
    C = json.load(open(f)); O = load_outcomes("confirm"); T = C["tasks"]
    def eid(t, c):
        cc = c if t["fixture_options"][c.split("|")[2]]["ok"] else c.rsplit("|", 1)[0] + "|none"; return exec_id(t["id"], cc)
    done = [t for t in T if all(eid(t, c) in O for c in C["configs"])]
    L += ["## Confirmatory test on new tasks (block C, declared 07:27 before any of its episodes)", "", f"Hypothesis: {C['hypothesis']}. Tasks complete: {len(done)} / {len(T)}.", ""]
    if not done:
        return
    y = {c: [int(O[eid(t, c)]["success"]) for t in done] for c in C["configs"]}; a, b, nw = y[C["configs"][1]], y[C["configs"][0]], y[C["configs"][2]]
    p_, n10, n01 = mcnemar(a, b); lo, hi = boot_diff(a, b); clo, chi = boot_diff(a, b, [t["asset"] for t in done]); p2, m10, m01 = mcnemar(nw, b); lo2, hi2 = boot_diff(nw, b); p3, k10, k01 = mcnemar(a, nw); lo3, hi3 = boot_diff(a, nw)
    summ["confirm"] = dict(n=len(done), wm_univ=dict(k=int(sum(a)), n=len(a)), fixed=dict(k=int(sum(b)), n=len(b)), nowall=dict(k=int(sum(nw)), n=len(nw)), d=100 * (np.mean(a) - np.mean(b)), ci=[lo, hi], ci_obj=[clo, chi], p=p_, plus=n10, minus=n01, d_nowall=100 * (np.mean(nw) - np.mean(b)), p_nowall=p2, d_tool=100 * (np.mean(a) - np.mean(nw)), p_tool=p3)
    L += ["| configuration | block-C success [95 %] |", "|---|---|", f"| dev-outcome universal: screwdriver :014 + wall −y | {pct(int(sum(b)), len(b))} {ci(int(sum(b)), len(b))} |", f"| WM-average universal: mug :037, no wall | {pct(int(sum(a)), len(a))} {ci(int(sum(a)), len(a))} |", f"| screwdriver :014, no wall (secondary) | {pct(int(sum(nw)), len(nw))} {ci(int(sum(nw)), len(nw))} |", "",
          f"* **Confirmatory test:** WM-average universal − dev-outcome universal = {100 * (np.mean(a) - np.mean(b)):+.1f} pp [{lo:+.1f}, {hi:+.1f}] (object-clustered [{clo:+.1f}, {chi:+.1f}]), discordant {n10} / {n01}, exact McNemar p {p_:.3f}.",
          f"* Decomposition (secondary): removing the wall from the dev-outcome configuration {100 * (np.mean(nw) - np.mean(b)):+.1f} pp [{lo2:+.1f}, {hi2:+.1f}] (p {p2:.3f}); mug :037 vs screwdriver :014, both without a wall, {100 * (np.mean(a) - np.mean(nw)):+.1f} pp [{lo3:+.1f}, {hi3:+.1f}] (p {p3:.3f}).", ""]


def posthoc_section(L, summ, sel_name):
    """Post-hoc follow-up (declared 06:11 after block A): wm_univ and wm_F, observed on block A, executed on block B with the frozen selections."""
    f = RES / f"selections_{sel_name}.json"
    if not f.exists() or not (RES / "selections_posthoc_B.json").exists():
        return
    SEL = json.load(open(f)); O = load_outcomes("test"); Tm = {t["id"]: t for t in tasks("test")}; P = SEL["per_task"]
    Bt = [tid for tid in P if Tm[tid].get("block") == "B" and all(exec_id(tid, P[tid][k]) in O for k in ("fixed", "wm_univ", "wm_F", "wm_TGF"))]
    L += ["## Post-hoc follow-up on block B (exploratory; declared 06:11 after block A, before any of these episodes ran)", "", f"Block-A observations re-tested on the {len(Bt)} block-B tasks (not used to form them), frozen selections:", "", "| selector | block-B success | vs universal fixed Δ pp [task bootstrap] | discordant (+/−) | McNemar p |", "|---|---|---|---|---|"]
    if not Bt:
        L += ["| (pending) | | | | |", ""]; return
    y = lambda k: [int(O[exec_id(tid, P[tid][k])]["success"]) for tid in Bt]; base = y("fixed"); summ["posthoc_B"] = {}
    for k in ("fixed", "wm_univ", "wm_F", "wm_TGF"):
        v = y(k); p_, n10, n01 = mcnemar(v, base); lo, hi = boot_diff(v, base); summ["posthoc_B"][k] = dict(k=int(sum(v)), n=len(v), d=100 * (np.mean(v) - np.mean(base)), ci=[lo, hi], p=p_)
        L.append(f"| {NAMES[k]} (`{k}`) | {pct(int(sum(v)), len(v))} {ci(int(sum(v)), len(v))} | {100 * (np.mean(v) - np.mean(base)):+.1f} [{lo:+.1f}, {hi:+.1f}] | {n10} / {n01} | {p_:.3f} |")
    A = [tid for tid in P if Tm[tid].get("block") != "B" and all(exec_id(tid, P[tid][k]) in O for k in ("fixed", "wm_univ", "wm_F"))]; AB = A + Bt
    if AB:
        yy = lambda k: [int(O[exec_id(tid, P[tid][k])]["success"]) for tid in AB]; b_ = yy("fixed"); L.append("")
        for k in ("wm_univ", "wm_F"):
            v = yy(k); p_, n10, n01 = mcnemar(v, b_); lo, hi = boot_diff(v, b_); summ["posthoc_B"][k + "_AB"] = dict(k=int(sum(v)), n=len(v), d=100 * (np.mean(v) - np.mean(b_)), ci=[lo, hi], p=p_)
            L.append(f"* Blocks A + B ({len(AB)} tasks; A generated the hypothesis, so this pooled value is descriptive): `{k}` {pct(int(sum(v)), len(v))} vs fixed {pct(int(sum(b_)), len(b_))}, {100 * (np.mean(v) - np.mean(b_)):+.1f} pp [{lo:+.1f}, {hi:+.1f}], p {p_:.3f}.")
    L.append("")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--sel", default="main"); ap.add_argument("--xfer", default=None); a = ap.parse_args(); summ = {}
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception:
        commit = "?"
    L = [f"# Phase 3.4 results (generated {time.strftime('%Y-%m-%d %H:%M CET')}, commit {commit}, scripts/v34/analyze34.py)", "",
         "End-to-end success = sustained goal (30° / 3 cm, 3 settled ticks) AND tool retained, over requested eligible task scenes; acquisition / transport failures, drops, object loss, timeouts and workspace stops are failures. Inner controller for every configuration: a1 (Phase 3.3).", ""]
    catalog_section(L); dev_section(L, summ); test_section(L, summ, a.sel)
    posthoc_section(L, summ, a.sel); confirm_section(L, summ); testcross_section(L, summ)
    try:                                                                       # offline outcome-model diagnostic (scripts/v34/outcome34.py), kept across reruns
        prev = json.load(open(RES / "summary_34.json")).get("offline_outcome")
        if prev:
            summ["offline_outcome"] = prev
            L += ["## Offline diagnostic: a success model trained on development outcomes (exploratory, post-hoc)", "",
                  f"L2 logistic models trained on the 640 dev + 192 replicate episodes, ranking the executed block-A test configurations (same within-task AUC protocol): configuration + task-type prior {prev['prior']['auc']:.3f} (pair-weighted {prev['prior']['auc_w']:.3f}), world-model imagined features {prev['wm']['auc']:.3f} ({prev['wm']['auc_w']:.3f}), both {prev['both']['auc']:.3f} ({prev['both']['auc_w']:.3f}), frozen world-model score {prev['frozen_wm_score']['auc']:.3f} ({prev['frozen_wm_score']['auc_w']:.3f}); {prev['prior']['n']} informative tasks. On this selection-biased subset the outcome prior ranked best; none is strong. Computed after the test outcomes were known, on the test configurations the selectors happened to execute: descriptive only."] + ([f"On the independent crossed test subset (every configuration executed, so no selection bias; 24 tasks, {prev['cross_frozen']['n']} informative): prior model AUC {prev['cross_prior']['auc']:.3f} (top-1 success {100 * prev['cross_prior']['top1']:.0f} %), WM-feature model {prev['cross_wm']['auc']:.3f} ({100 * prev['cross_wm']['top1']:.0f} %), both {prev['cross_both']['auc']:.3f} ({100 * prev['cross_both']['top1']:.0f} %), frozen WM score {prev['cross_frozen']['auc']:.3f} ({100 * prev['cross_frozen']['top1']:.0f} %) — without selection bias the rankers are indistinguishable (AUC 0.60–0.65), so the outcome prior's edge above is not robust."] if "cross_frozen" in prev else []) + [""]
    except Exception:
        pass
    if a.xfer:
        test_section(L, summ, a.xfer, label="transfer")
        if (RES / "selections_xfer2.json").exists():
            test_section(L, summ, "xfer2", label="transfer2")
            Pp = []
            for sel_, sub_ in (("xfer", "xfer"), ("xfer2", "xfer2")):
                S_ = json.load(open(RES / f"selections_{sel_}.json")); O_ = load_outcomes(sub_)
                for tid, s_ in S_["per_task"].items():
                    if all(exec_id(tid, s_[k]) in O_ for k in ("fixed", "random", "geo", "wm_TGF")):
                        Pp.append({k: int(O_[exec_id(tid, s_[k])]["success"]) for k in ("fixed", "random", "geo", "wm_TGF")})
            if Pp:
                yy = lambda k: [r[k] for r in Pp]; b_ = yy("fixed"); L += [f"**Transfer, both sets pooled ({len(Pp)} tasks on 8 objects outside W32 training):** " + "; ".join(f"`{k}` {pct(sum(yy(k)), len(Pp))}" for k in ("fixed", "random", "geo", "wm_TGF")) + f"; WM TGF − fixed {100 * (np.mean(yy('wm_TGF')) - np.mean(b_)):+.1f} pp {list(np.round(boot_diff(yy('wm_TGF'), b_), 1))}, McNemar p {mcnemar(yy('wm_TGF'), b_)[0]:.3f}; WM TGF − geometry {100 * (np.mean(yy('wm_TGF')) - np.mean(yy('geo'))):+.1f} pp (p {mcnemar(yy('wm_TGF'), yy('geo'))[0]:.3f}).", ""]
                summ["transfer_pooled"] = {k: dict(k=sum(yy(k)), n=len(Pp)) for k in ("fixed", "random", "geo", "wm_TGF")}
    p = D4 / "RESULTS_34.md"; tmp = p.with_suffix(".tmp"); tmp.write_text("\n".join(L) + "\n"); os.replace(tmp, p)
    q = RES / "summary_34.json"; tmp = q.with_suffix(".tmp"); tmp.write_text(json.dumps(summ, indent=1, default=float)); os.replace(tmp, q); print("\n".join(L[:60]))


if __name__ == "__main__":
    main()
