"""Phase 5.2 paired statistics and registered decision bars (CLAUDE_INSTRUCTIONS_52 §8.4) from metrics52.py output: per-collector mean ± sd
over paired seeds, paired seed-wise differences with bootstrap 95 % intervals, checkpoint differences of the orientation-cell curve, and the
five bars for Ours52 vs U52 and G3R52 (orientation + support-transition AUC >= +25 %, stable face changes per 1k >= +50 %, unique effective
signatures per 1k >= +20 %, loss <= +5 pp vs the strongest safe baseline, >= 2 replayable routes — the last from replay52 results if present).
  python3 scripts/v52/stats52.py --metrics results/phase_5_2/analysis/confirm/metrics.json --out results/phase_5_2/analysis/confirm [--replay results/phase_5_2/analysis/replay]"""
import argparse, json
from collections import defaultdict
from pathlib import Path

import numpy as np

ARMS = ["U52", "G3R52", "Cov51R52", "Ours52", "Ours52-noNovelty"]; LABEL = {"U52": "Uniform play", "G3R52": "Phase 3 graph continuation (reproduced)", "Cov51R52": "Phase 5.1 coverage-only (reproduced)", "Ours52": "Staged rare-transition coverage (ours)", "Ours52-noNovelty": "Ours without novelty cache"}
KEYS = dict(cells_se3=("state", "cells_se3"), orient=("state", "orient_cells"), orient_auc=("state", "orient_auc"), orient_raw=("state", "orient_cells_raw"), orient5=("state", "orient_cells_5deg"), orient30=("state", "orient_cells_30deg"), faces=("state", "support_faces_stable_n"), trans=("state", "support_transitions_distinct"), fc=("state", "face_changes_stable"), fc_per_1k=("state", "face_changes_per_1k"), os_auc=("state", "orient_support_auc"),
            modes=("state", "contact_modes_distinct"), mode_cells=("state", "mode_cells"), reached=("state", "reached_cells"), orient_reached=("state", "orient_cells_reached"), orient_constructed=("state", "orient_cells_constructed_only"), chains=("state", "complete_route_chains"), orient_stable=("state", "orient_cells_stable"), orient_transient=("state", "orient_cells_transient"),
            sigs=("action", "signature_cells"), sig_entropy=("action", "signature_entropy"), sig_per_1k=("action", "unique_signatures_per_1k"), eff_sig_per_1k=("action", "unique_effective_signatures_per_1k"), eff_rate=("action", "effective_rate"), patches=("action", "patch_cells"), cones=("action", "approach_cones"), dirs=("action", "direction_bins"), mags=("action", "magnitude_bins"), durs=("action", "duration_bins"), axes=("action", "pivot_axes"), near_dup=("action", "near_duplicate_rate"), near_dup_excl=("action", "near_duplicate_rate_excl_boundary"), skipped=("action", "skipped_duplicates"), no_contact=("action", "no_contact_rate"), no_motion=("action", "no_motion_rate"), abort=("action", "safety_abort_rate"), loss=("action", "loss_rate"))


def get(r, path):
    x = r
    for k in path:
        x = x.get(k) if isinstance(x, dict) else None
        if x is None:
            return np.nan
    return float(x)


def boot_ci(d, n=4000, seed=0):
    d = np.asarray(d, float); rng = np.random.default_rng(seed)
    if len(d) == 0:
        return (np.nan, np.nan)
    m = [rng.choice(d, len(d), replace=True).mean() for _ in range(n)]; return (float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5)))


def curve_at(c, t):
    v = 0
    for a, b in c:
        if a <= t:
            v = b
        else:
            break
    return v


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--metrics", required=True); ap.add_argument("--out", required=True); ap.add_argument("--replay", default=None); a = ap.parse_args()
    M = json.loads(Path(a.metrics).read_text()); budget = M["budget"]; by = defaultdict(dict)
    for r in M["runs"]:
        by[r["arm"]][int(r["seed"])] = r
    table = {}
    for arm in ARMS:
        if arm in by:
            table[arm] = {k: dict(mean=float(np.nanmean([get(by[arm][s], p) for s in by[arm]])), sd=float(np.nanstd([get(by[arm][s], p) for s in by[arm]])) if len(by[arm]) > 1 else 0.0, n=len(by[arm]), values=[get(by[arm][s], p) for s in sorted(by[arm])]) for k, p in KEYS.items()}
    paired = {}
    for ref in [x for x in ("U52", "G3R52", "Cov51R52") if x in by]:
        for arm in ("Ours52", "Cov51R52"):
            if arm not in by or arm == ref:
                continue
            common = sorted(set(by[arm]) & set(by[ref])); row = {}
            for k in ("orient", "orient_auc", "os_auc", "faces", "trans", "fc_per_1k", "modes", "reached", "chains", "sigs", "eff_sig_per_1k", "near_dup_excl", "loss", "cells_se3"):
                d = [get(by[arm][s], KEYS[k]) - get(by[ref][s], KEYS[k]) for s in common]; rel = [(get(by[arm][s], KEYS[k]) - get(by[ref][s], KEYS[k])) / max(abs(get(by[ref][s], KEYS[k])), 1e-9) for s in common]
                row[k] = dict(seeds=common, diff=d, mean=float(np.mean(d)) if d else np.nan, ci=boot_ci(d), rel_mean=float(np.mean(rel)) if rel else np.nan, consistent=bool(all(x > 0 for x in d) or all(x < 0 for x in d)) if d else False)
            paired[f"{arm} - {ref}"] = row
    ckpt = {}
    for ref in [x for x in ("U52", "G3R52", "Cov51R52") if x in by]:
        if "Ours52" in by and ref != "Ours52":
            common = sorted(set(by["Ours52"]) & set(by[ref])); ckpt[f"Ours52 - {ref}"] = [dict(ticks=t, orient_diff=float(np.mean([curve_at(by["Ours52"][s]["state"]["orient_curve"], t) - curve_at(by[ref][s]["state"]["orient_curve"], t) for s in common]))) for t in range(4000, budget + 1, 4000)]
    bars = {}
    if "Ours52" in table:
        safe = min([x for x in ("U52", "G3R52", "Cov51R52") if x in table], key=lambda x: table[x]["loss"]["mean"]); o = table["Ours52"]
        for ref in [x for x in ("U52", "G3R52") if x in table]:
            t = table[ref]; bars[f"vs_{ref}"] = dict(orient_support_auc_rel=o["os_auc"]["mean"] / max(t["os_auc"]["mean"], 1e-9) - 1, fc_per_1k_rel=o["fc_per_1k"]["mean"] / max(t["fc_per_1k"]["mean"], 1e-9) - 1 if t["fc_per_1k"]["mean"] > 0 else (np.inf if o["fc_per_1k"]["mean"] > 0 else 0.0), eff_sig_per_1k_rel=o["eff_sig_per_1k"]["mean"] / max(t["eff_sig_per_1k"]["mean"], 1e-9) - 1)
            bars[f"vs_{ref}"]["pass_auc_25"] = bool(bars[f"vs_{ref}"]["orient_support_auc_rel"] >= 0.25); bars[f"vs_{ref}"]["pass_fc_50"] = bool(bars[f"vs_{ref}"]["fc_per_1k_rel"] >= 0.5); bars[f"vs_{ref}"]["pass_sig_20"] = bool(bars[f"vs_{ref}"]["eff_sig_per_1k_rel"] >= 0.2)
        bars["loss_vs_safest"] = dict(safest=safe, increase_pp=100 * (o["loss"]["mean"] - table[safe]["loss"]["mean"]), passed=bool(100 * (o["loss"]["mean"] - table[safe]["loss"]["mean"]) <= 5))
        if a.replay:
            rep = {}
            for f in Path(a.replay).glob("Ours52*/replay.json"):
                r = json.loads(f.read_text()).get("summary", {}); rep.update({k: v for k, v in r.get("by_category", {}).items()})
            bars["replayable_routes"] = dict(by_category=rep, n_routes_with_completed_chain=sum(1 for k, v in rep.items() if k in ("table_pivot", "fixture_pivot", "edge_pivot") and v.get("completed", 0) > 0), passed=bool(sum(1 for k, v in rep.items() if k in ("table_pivot", "fixture_pivot", "edge_pivot") and v.get("completed", 0) > 0) >= 2))
        bars["all_passed"] = bool(all(bars[f"vs_{ref}"][k] for ref in ("U52", "G3R52") if f"vs_{ref}" in bars for k in ("pass_auc_25", "pass_fc_50", "pass_sig_20")) and bars["loss_vs_safest"]["passed"] and bars.get("replayable_routes", {}).get("passed", False))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); (out / "stats.json").write_text(json.dumps(dict(budget=budget, table=table, paired=paired, checkpoints=ckpt, bars=bars), indent=1, default=float))
    fm = lambda t, k, d=1: f"{t[k]['mean']:.{d}f} ± {t[k]['sd']:.{d}f}"
    L = ["| collector | seeds | SE(3) cells | orientation cells 15° (5° / 30°) | orient AUC | stable support faces | support transitions | stable face changes (per 1k) | contact modes | mode cells | reached cells | orient cells reached / constructed-only | complete route chains | signature cells | unique eff. sig / 1k | effective rate | near-dup (excl. probes) | loss |", "|---|---:|---:|---|---:|---:|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---|---:|"]
    for arm in ARMS:
        if arm in table:
            t = table[arm]; L.append(f"| {LABEL[arm]} ({arm}) | {t['orient']['n']} | {fm(t, 'cells_se3')} | {fm(t, 'orient')} ({t['orient5']['mean']:.0f} / {t['orient30']['mean']:.0f}) | {fm(t, 'orient_auc')} | {fm(t, 'faces')} | {fm(t, 'trans')} | {fm(t, 'fc')} ({t['fc_per_1k']['mean']:.2f} ± {t['fc_per_1k']['sd']:.2f}) | {fm(t, 'modes')} | {fm(t, 'mode_cells')} | {fm(t, 'reached')} | {t['orient_reached']['mean']:.0f} / {t['orient_constructed']['mean']:.0f} | {fm(t, 'chains')} | {fm(t, 'sigs', 0)} | {fm(t, 'eff_sig_per_1k')} | {t['eff_rate']['mean']:.2f} | {t['near_dup']['mean']:.2f} ({t['near_dup_excl']['mean']:.2f}) | {t['loss']['mean']:.2f} ± {t['loss']['sd']:.2f} |")
    L.append("\nPaired seed-wise differences (mean [bootstrap 95 % CI]; ✓ = same sign in every seed):\n"); L.append("| contrast | orientation cells | orient AUC | orient + support-transition AUC | stable faces | support transitions | face changes / 1k | contact modes | reached cells | complete chains | unique eff. sig / 1k | near-dup excl. | loss |"); L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for name, row in paired.items():
        c = lambda k, d=1: f"{row[k]['mean']:+.{d}f} [{row[k]['ci'][0]:+.{d}f}, {row[k]['ci'][1]:+.{d}f}]{' ✓' if row[k]['consistent'] else ''}"
        L.append(f"| {name} | {c('orient')} | {c('orient_auc')} | {c('os_auc')} | {c('faces')} | {c('trans')} | {c('fc_per_1k', 2)} | {c('modes')} | {c('reached')} | {c('chains')} | {c('eff_sig_per_1k')} | {row['near_dup_excl']['mean']:+.2f} | {row['loss']['mean']:+.2f} |")
    L.append("\nCheckpoint differences of orientation cells (Ours52 − reference, mean over seeds): " + "; ".join(f"{k}: " + ", ".join(f"{r['ticks']}: {r['orient_diff']:+.1f}" for r in v) for k, v in ckpt.items()))
    L.append("\nRegistered decision bars (Ours52): " + json.dumps(bars, default=float)); (out / "stats.md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
