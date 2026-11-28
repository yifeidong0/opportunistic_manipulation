"""Phase 5.1 confirmation statistics (CLAUDE_INSTRUCTIONS_51 §5.1.5, §9.4): per collector mean ± sd over paired seeds of the primary metrics,
paired seed-wise differences against U51, the strongest reproduced graph baseline (G0c51 / GR51, chosen by mean occupied-cell AUC) and M51,
paired bootstrap 95 % intervals over seeds (effect sizes; with three seeds consistency matters more than significance), paired checkpoint
differences along the growth curves (every 1,000 charged ticks), the coverage–connectivity Pareto table, and the registered decision bars
evaluated as falsification thresholds. -> <out>/stats.json and <out>/stats.md
  python3 scripts/v51/stats51.py --metrics results/phase_5_1/analysis/confirm/metrics.json --out results/phase_5_1/analysis/confirm"""
import argparse, json
from collections import defaultdict
from pathlib import Path

import numpy as np

ARMS = ["U51", "G0c51", "GR51", "M51", "Cov51", "Conn51", "Ours51", "Ours51-noDedup"]
LABEL = {"U51": "Uniform play", "G0c51": "Local graph continuation", "GR51": "Global graph reset", "M51": "Matched-sibling play (Phase 5)", "Cov51": "Coverage only", "Conn51": "Connectivity only", "Ours51": "Coverage + connectivity (ours)", "Ours51-noDedup": "Ours without dedup"}
KEYS = dict(cells_r1=("coverage", "cells_r1"), cells_r1_auc=("coverage", "cells_r1_auc"), cells_r0=("coverage", "cells_r0"), cells_r2=("coverage", "cells_r2"), cells_r1_red=("coverage", "cells_r1_red"), effective_cells=("coverage", "effective_cells_r1"), mode_combos=("coverage", "mode_combos"), macro=("coverage", "macro_transitions"),
            reached=("connectivity", "r1", "reached_from_root"), reached_auc=("connectivity", "r1", "reached_auc"), reached_frac=("connectivity", "r1", "union_reference_fraction"), reached_r0=("connectivity", "r0", "reached_from_root"), reached_r2=("connectivity", "r2", "reached_from_root"), wcc=("connectivity", "r1", "wcc_max"), scc=("connectivity", "r1", "scc_max"), bridges=("connectivity", "r1", "bridge_transitions"), landmark_pairs=("connectivity", "r1", "landmark_reachable_pairs"), landmark_all=("connectivity", "r1", "landmark_pairs"),
            near_dup=("efficiency", "executed_near_duplicate_rate"), near_dup_excl=("efficiency", "executed_near_duplicate_rate_excl_boundary"), skipped=("efficiency", "skipped_duplicates"), unique_per_1k=("efficiency", "unique_signatures_per_1k"), loss=("efficiency", "loss_rate"), verification=("efficiency", "verification_ticks"), executed=("efficiency", "executed_discovery"))


def get(r, path):
    x = r
    for k in path:
        x = x.get(k) if isinstance(x, dict) else None
        if x is None:
            return np.nan
    return float(x) if x is not None else np.nan


def curve_at(curve, t):
    v = 0
    for a, b in curve:
        if a <= t:
            v = b
        else:
            break
    return v


def boot_ci(d, n=4000, seed=0):
    d = np.asarray(d, float); rng = np.random.default_rng(seed)
    if len(d) == 0:
        return (np.nan, np.nan)
    m = [rng.choice(d, len(d), replace=True).mean() for _ in range(n)]; return (float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5)))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--metrics", required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
    M = json.loads(Path(a.metrics).read_text()); budget = M["budget"]; by = defaultdict(dict)
    for r in M["runs"]:
        by[r["arm"]][int(r["seed"])] = r
    seeds = sorted(set.intersection(*[set(by[a_].keys()) for a_ in ARMS if a_ in by and a_ != "Ours51-noDedup"])) if by else []
    table = {}
    for arm in ARMS:
        if arm not in by:
            continue
        table[arm] = {}
        for k, path in KEYS.items():
            vals = [get(by[arm][s], path) for s in sorted(by[arm])]; table[arm][k] = dict(mean=float(np.nanmean(vals)), sd=float(np.nanstd(vals)) if len(vals) > 1 else 0.0, n=len(vals), values=vals)
    graph_best = max([a_ for a_ in ("G0c51", "GR51") if a_ in table], key=lambda a_: table[a_]["cells_r1_auc"]["mean"]) if any(a_ in table for a_ in ("G0c51", "GR51")) else None
    paired = {}
    for ref in [x for x in ("U51", graph_best, "M51", "Cov51", "Conn51", "Ours51-noDedup") if x and x in by]:
        for arm in ("Ours51", "Cov51", "Conn51"):
            if arm not in by or arm == ref:
                continue
            common = sorted(set(by[arm]) & set(by[ref])); row = {}
            for k in ("cells_r1", "cells_r1_auc", "reached", "reached_auc", "macro", "near_dup_excl", "loss", "landmark_pairs", "unique_per_1k"):
                d = [get(by[arm][s], KEYS[k]) - get(by[ref][s], KEYS[k]) for s in common]; rel = [(get(by[arm][s], KEYS[k]) - get(by[ref][s], KEYS[k])) / max(abs(get(by[ref][s], KEYS[k])), 1e-9) for s in common]
                row[k] = dict(seeds=common, diff=d, mean=float(np.mean(d)) if d else np.nan, ci=boot_ci(d), rel_mean=float(np.mean(rel)) if rel else np.nan, consistent=bool(all(x > 0 for x in d) or all(x < 0 for x in d)) if d else False)
            paired[f"{arm} - {ref}"] = row
    # checkpoint differences along the growth curves (every 1000 ticks) for Ours51 vs U51 and vs the graph baseline
    ckpt = {}
    for ref in [x for x in ("U51", graph_best, "Cov51") if x and x in by]:
        for arm in ("Ours51", "Cov51", "Conn51"):
            if arm not in by or arm == ref:
                continue
            common = sorted(set(by[arm]) & set(by[ref])); rows = []
            for t in range(1000, budget + 1, 1000):
                dc = [curve_at(by[arm][s]["coverage"]["cells_r1_curve"], t) - curve_at(by[ref][s]["coverage"]["cells_r1_curve"], t) for s in common]; dr = [curve_at(by[arm][s]["connectivity"]["r1"]["reached_curve"], t) - curve_at(by[ref][s]["connectivity"]["r1"]["reached_curve"], t) for s in common]
                rows.append(dict(ticks=t, cells_diff_mean=float(np.mean(dc)), cells_diff=dc, reached_diff_mean=float(np.mean(dr)), reached_diff=dr))
            ckpt[f"{arm} - {ref}"] = rows
    # decision bars
    bars = {}
    if "Ours51" in table and "M51" in table:
        bars["near_duplicate_reduction_vs_M51"] = dict(value=1 - table["Ours51"]["near_dup_excl"]["mean"] / max(table["M51"]["near_dup_excl"]["mean"], 1e-9), bar=0.5, passed=bool(1 - table["Ours51"]["near_dup_excl"]["mean"] / max(table["M51"]["near_dup_excl"]["mean"], 1e-9) >= 0.5), value_including_boundary_probes=1 - table["Ours51"]["near_dup"]["mean"] / max(table["M51"]["near_dup"]["mean"], 1e-9))
    for ref in [x for x in ("U51", graph_best) if x and x in table]:
        if "Ours51" in table:
            bars[f"auc_gain_vs_{ref}"] = dict(cells_auc_rel=table["Ours51"]["cells_r1_auc"]["mean"] / max(table[ref]["cells_r1_auc"]["mean"], 1e-9) - 1, reached_auc_rel=table["Ours51"]["reached_auc"]["mean"] / max(table[ref]["reached_auc"]["mean"], 1e-9) - 1, bar=0.2)
            bars[f"auc_gain_vs_{ref}"]["passed"] = bool(bars[f"auc_gain_vs_{ref}"]["cells_auc_rel"] >= 0.2 and bars[f"auc_gain_vs_{ref}"]["reached_auc_rel"] >= 0.2)
    if "Ours51" in table and graph_best:
        bars["object_loss_increase_pp_vs_graph_best"] = dict(value=100 * (table["Ours51"]["loss"]["mean"] - table[graph_best]["loss"]["mean"]), bar=5, passed=bool(100 * (table["Ours51"]["loss"]["mean"] - table[graph_best]["loss"]["mean"]) <= 5))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); (out / "stats.json").write_text(json.dumps(dict(budget=budget, seeds=seeds, graph_best=graph_best, table=table, paired=paired, checkpoints=ckpt, bars=bars), indent=1, default=float))
    fm = lambda t, k, d=1: f"{t[k]['mean']:.{d}f} ± {t[k]['sd']:.{d}f}"
    L = [f"| collector | seeds | cells 10 mm / 15° (reduced) | cell AUC | root-reachable cells (frac of union) | reached AUC | macro transitions | mode combos | landmark pairs reachable | exec. near-dup rate (excl. boundary probes) | skipped dup | unique sig / 1k | loss rate | verification ticks |", "|---|---:|---|---:|---|---:|---:|---:|---|---|---:|---:|---:|---:|"]
    for arm in ARMS:
        if arm in table:
            t = table[arm]; L.append(f"| {LABEL[arm]} ({arm}) | {t['cells_r1']['n']} | {fm(t, 'cells_r1')} ({fm(t, 'cells_r1_red')}) | {fm(t, 'cells_r1_auc')} | {fm(t, 'reached')} ({t['reached_frac']['mean']:.2f}) | {fm(t, 'reached_auc')} | {fm(t, 'macro')} | {fm(t, 'mode_combos')} | {t['landmark_pairs']['mean']:.1f} / {t['landmark_all']['mean']:.0f} | {t['near_dup']['mean']:.2f} ({t['near_dup_excl']['mean']:.2f}) | {fm(t, 'skipped', 0)} | {fm(t, 'unique_per_1k')} | {t['loss']['mean']:.2f} ± {t['loss']['sd']:.2f} | {fm(t, 'verification', 0)} |")
    L.append(f"\nPaired seed-wise differences (mean [bootstrap 95 % CI over seeds]; 'consistent' = same sign in every seed); strongest reproduced graph baseline by cell AUC: {graph_best}.\n")
    L.append("| contrast | cells 10 mm | cell AUC | root-reachable | reached AUC | macro transitions | near-dup (excl. probes) | loss |"); L.append("|---|---|---|---|---|---|---|---|")
    for name, row in paired.items():
        cell = lambda k: f"{row[k]['mean']:+.1f} [{row[k]['ci'][0]:+.1f}, {row[k]['ci'][1]:+.1f}]{' ✓' if row[k]['consistent'] else ''}"
        L.append(f"| {name} | {cell('cells_r1')} | {cell('cells_r1_auc')} | {cell('reached')} | {cell('reached_auc')} | {cell('macro')} | {row['near_dup_excl']['mean']:+.2f} | {row['loss']['mean']:+.2f} |")
    L.append("\nCheckpoint differences along the growth curves (cells / root-reachable, mean over seeds):")
    for name, rows in ckpt.items():
        L.append(f"- {name}: " + "; ".join(f"{r['ticks']}: {r['cells_diff_mean']:+.1f} / {r['reached_diff_mean']:+.1f}" for r in rows))
    L.append("\nRegistered decision bars:")
    for k, v in bars.items():
        L.append(f"- {k}: " + ", ".join(f"{kk} {vv:.3f}" if isinstance(vv, float) else f"{kk} {vv}" for kk, vv in v.items()))
    (out / "stats.md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
