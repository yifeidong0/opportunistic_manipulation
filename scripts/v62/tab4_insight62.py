"""Table IV (E64) insight analysis (user 12-03 23:3x). Read-only over the three selection runs SEL64_SEL_F62m_s{0,1,2}: 67 tool-grasps x 150 selection
tasks (50 per object category), same tasks in every seed, each seed with its own trained model. Outcome rule = sel64.outcome (invalid goal/start excluded).
Outputs results/phase_6_2/sel64/insight/insight.json and prints Markdown tables:
  per tool (pooled over grasps, tasks, seeds), per tool-grasp, per category, per task type, reliability across seeds, variance shares,
  per-task complementarity (oracle / greedy cover), skill-family usage per tool.
  python3 scripts/v62/tab4_insight62.py"""
import json, sys, random
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sel64 as S64

SEEDS = (0, 1, 2); OUT = Path("results/phase_6_2/sel64/insight")


def spearman(a, b):
    ra = np.argsort(np.argsort(a)); rb = np.argsort(np.argsort(b)); return float(np.corrcoef(ra, rb)[0, 1])


def main():
    S = S64.load(); tg = [tuple(x) for x in S["tool_grasps"]]; sel = [t for t in S["tasks"] if t["kind"] == "selection"]
    G = json.loads(Path("docs/cross_effector_wm_6_1/GRASPS_61.json").read_text())["grasps"]
    Y = np.full((len(SEEDS), len(tg), len(sel)), np.nan); fam = defaultdict(lambda: defaultdict(int)); famok = defaultdict(lambda: defaultdict(int)); J = np.full_like(Y, np.nan)
    for si, s in enumerate(SEEDS):
        tag = f"SEL64_SEL_F62m_s{s}"
        for i, (tool, g) in enumerate(tg):
            for j, t in enumerate(sel):
                d = S64.rec(tag, S64.trial(t, tool, g, f"s64{t['category']}")); o = S64.outcome(d)
                if o in ("ok", "fail"):
                    Y[si, i, j] = o == "ok"; J[si, i, j] = S64.final_J(d)
                    fs = d.get("families_selected") or []
                    fs = eval(fs) if isinstance(fs, str) else fs
                    for f in fs:
                        if f:
                            fam[tool][f] += 1
    cat = np.array([t["category"] for t in sel]); task = np.array([t["task"] for t in sel]); obj = np.array([t["system"] for t in sel])
    tools = sorted({t for t, _ in tg}); valid = ~np.isnan(Y)
    print("valid executions", int(valid.sum()), "of", Y.size)

    def rate(mask):
        n = int((valid & mask).sum()); k = int(np.nansum(np.where(mask, Y, np.nan))); return k, n
    R = dict(n_valid=int(valid.sum()), n_total=int(Y.size))
    allm = np.ones_like(Y, bool); R["overall"] = rate(allm)
    # per tool-grasp
    rows = []
    for i, (tool, g) in enumerate(tg):
        m = np.zeros_like(Y, bool); m[:, i, :] = True; k, n = rate(m)
        per_seed = [rate(np.isin(np.arange(3)[:, None, None], [s]) & m) for s in range(3)]
        per_cat = {c: rate(m & (cat == c)[None, None, :]) for c in sorted(set(cat))}
        per_task = {tt: rate(m & (task == tt)[None, None, :]) for tt in S64.TASKS}
        gi = G.get(g, {})
        rows.append(dict(tool=tool, grasp=g, k=k, n=n, rate=k / n, per_seed=per_seed, per_cat=per_cat, per_task=per_task, family=gi.get("family"), affordance=gi.get("affordance"),
                         tip_reach_m=gi.get("tip_reach_m"), width_m=gi.get("width"), station_frac=gi.get("station_frac"), roll_deg=gi.get("roll_deg"), meanJ=float(np.nanmean(J[:, i, :]))))
    R["tool_grasp"] = rows
    # per tool
    trow = []
    for tool in tools:
        idx = [i for i, (u, _) in enumerate(tg) if u == tool]; m = np.zeros_like(Y, bool); m[:, idx, :] = True; k, n = rate(m)
        gr = [rows[i]["rate"] for i in idx]
        f = fam[tool]; tot = sum(f.values()) or 1
        trow.append(dict(tool=tool, n_grasps=len(idx), k=k, n=n, rate=k / n, grasp_min=min(gr), grasp_max=max(gr),
                         per_cat={c: rate(m & (cat == c)[None, None, :]) for c in sorted(set(cat))}, per_task={tt: rate(m & (task == tt)[None, None, :]) for tt in S64.TASKS},
                         per_seed=[rate((np.arange(3) == s)[:, None, None] & m) for s in range(3)], skill_share={a: round(b / tot, 3) for a, b in sorted(f.items(), key=lambda x: -x[1])}))
    R["tool"] = trow
    # reliability: per-config rate per seed, Spearman between seeds; split-half over tasks
    P = np.nanmean(Y, axis=2)                                                     # seed x config
    R["seed_spearman"] = {f"{a}-{b}": spearman(P[a], P[b]) for a in range(3) for b in range(a + 1, 3)}
    rng = np.random.default_rng(0); sh = []
    for _ in range(200):
        perm = rng.permutation(len(sel)); h1, h2 = perm[: len(sel) // 2], perm[len(sel) // 2:]
        sh.append(spearman(np.nanmean(Y[:, :, h1], (0, 2)), np.nanmean(Y[:, :, h2], (0, 2))))
    R["split_half_spearman_tasks_mean"] = float(np.mean(sh))
    # variance shares (two-way on the mean over seeds: config x task cells), success rates
    M = np.nanmean(Y, 0); gm = np.nanmean(M); cm = np.nanmean(M, 1); tm = np.nanmean(M, 0)
    ss_tot = np.nansum((M - gm) ** 2); ss_c = np.nansum(((cm - gm) ** 2)[:, None] * ~np.isnan(M)); ss_t = np.nansum(((tm - gm) ** 2)[None, :] * ~np.isnan(M))
    R["variance_share"] = dict(config=ss_c / ss_tot, task=ss_t / ss_tot, interaction_and_seed=1 - (ss_c + ss_t) / ss_tot)
    # tool vs grasp within config variance
    tmean = {tool: np.nanmean(cm[[i for i, (u, _) in enumerate(tg) if u == tool]]) for tool in tools}
    ss_tool = sum((tmean[u] - cm.mean()) ** 2 for u, _ in tg); ss_cfg = float(((cm - cm.mean()) ** 2).sum())
    R["config_variance_tool_share"] = ss_tool / ss_cfg
    # per-task complementarity: tasks solved by any config (seed-majority), greedy cover
    solved = np.nanmean(Y, 0) >= 0.5; anyc = solved.any(0); taskvalid = ~np.isnan(M).all(0)
    R["task_solved_by_any_config"] = [int(anyc[taskvalid].sum()), int(taskvalid.sum())]
    R["task_solved_by_none"] = int((~anyc & taskvalid).sum()); frac = np.nanmean(M, 0)[taskvalid]
    R["task_fraction_of_configs_succeeding_hist"] = np.histogram(frac, bins=[0, .001, .2, .4, .6, .8, .999, 1.0001])[0].tolist()
    cov, chosen, cur = [], [], np.zeros(len(sel), bool)
    for _ in range(6):
        gain = [(solved[i] & ~cur & taskvalid).sum() for i in range(len(tg))]; b = int(np.argmax(gain)); chosen.append("|".join(tg[b])); cur |= solved[b]; cov.append(int((cur & taskvalid).sum()))
    R["greedy_cover"] = dict(configs=chosen, cumulative_tasks=cov, of=int(taskvalid.sum()))
    best1 = int(np.argmax([(solved[i] & taskvalid).sum() for i in range(len(tg))])); R["best_single_cover"] = ["|".join(tg[best1]), int((solved[best1] & taskvalid).sum())]
    # per category / task type
    R["per_cat"] = {c: rate(allm & (cat == c)[None, None, :]) for c in sorted(set(cat))}
    R["per_task"] = {tt: rate(allm & (task == tt)[None, None, :]) for tt in S64.TASKS}
    R["per_object"] = {o: rate(allm & (obj == o)[None, None, :]) for o in sorted(set(obj))}
    # descriptors vs success
    def corr(key):
        xs = [(r[key], r["rate"]) for r in rows if isinstance(r.get(key), (int, float))]
        return (spearman(np.array([a for a, _ in xs]), np.array([b for _, b in xs])), len(xs)) if len(xs) > 5 else None
    R["descriptor_spearman"] = {k: corr(k) for k in ("tip_reach_m", "width_m", "station_frac")}
    byfam = defaultdict(lambda: [0, 0])
    for r in rows:
        byfam[r["family"]][0] += r["k"]; byfam[r["family"]][1] += r["n"]
    R["by_grasp_family"] = {k: v for k, v in byfam.items()}
    byaff = defaultdict(lambda: [0, 0])
    for r in rows:
        byaff[r["affordance"]][0] += r["k"]; byaff[r["affordance"]][1] += r["n"]
    R["by_affordance"] = {k: v for k, v in byaff.items()}
    OUT.mkdir(parents=True, exist_ok=True); t = OUT / "insight.json.tmp"; t.write_text(json.dumps(R, indent=1, default=float)); t.replace(OUT / "insight.json")
    print(json.dumps({k: R[k] for k in ("overall", "seed_spearman", "split_half_spearman_tasks_mean", "variance_share", "config_variance_tool_share", "task_solved_by_any_config",
                                       "task_solved_by_none", "task_fraction_of_configs_succeeding_hist", "greedy_cover", "best_single_cover", "per_cat", "per_task", "descriptor_spearman",
                                       "by_grasp_family", "by_affordance")}, indent=1, default=float))


if __name__ == "__main__":
    main()
