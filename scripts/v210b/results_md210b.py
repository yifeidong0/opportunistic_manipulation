"""PHASE_2_10B_RESULTS.md from the derived result files (early.json, summary.json, value_eval.json, failures_*.json, h1 / official tables when
present). Verified numbers only; every table states its denominators and whether the run is complete.
  python scripts/v210b/results_md210b.py "<status sentence>" """
import json, sys, time
from pathlib import Path

R = Path("results/oplay210b"); D = Path("docs/cross_effector_wm_2_11"); J = lambda p: json.loads(Path(p).read_text()) if Path(p).exists() else None


def cell(r):
    return f"{r['k']}/{r['n']} ({r['pct']} %)" if r and r.get("n") else "-"


def main():
    status = sys.argv[1] if len(sys.argv) > 1 else "running"; E = J(R / "early.json"); S = J(R / "summary.json") or {}; VE = J(R / "value/v1/value_eval.json"); F = J(R / "failures_ours210_dev_t800_c600.json")
    L = [f"# Phase 2.10b results (research iteration 2.11)", "", f"Updated {time.strftime('%Y-%m-%d %H:%M')} CET. **Status: {status}.** Run 2026-11-04 13:47 to 2026-11-05 09:47 CET. Page: https://claude.ai/artifact/BpqkyYjw62bPefqKMDDkNC. Method: `PHASE_2_10B_METHOD.md`; plan and gates: `PLAN_210B.md`; decisions: `DECISIONS_210B.md`. Simulation only. Development-panel numbers are not official results; the official matrix is run once, after the freeze.", ""]
    O = S.get("official")
    L += ["## Verdict", "", (S.get("verdict_md") or "Pending: no official result yet. Development results below."), ""]
    if E:
        C = E["caps"]; g = lambda T, k: C["by_cap"][str(T)][k]
        L += ["## Early ablations (development panel, Phase 2.10 frozen controller under the 2.10b protocol)", "", f"Details: `EARLY_ABLATIONS_210B.md`. Episode cap, {C['n']} valid trials: 300 ticks {cell(g(300, 'all'))}, 400 {cell(g(400, 'all'))}, 600 {cell(g(600, 'all'))}, 800 {cell(g(800, 'all'))}; repose 300 -> 800: {cell(g(300, 'repose'))} -> {cell(g(800, 'repose'))}. Median success tick {C['median_t']}."]
        for k, v in sorted(E.get("K", {}).items(), key=lambda x: int(x[0])):
            L.append(f"- K = {k}: {cell(v['sr']['all'])} on {v['n']} trials; paired vs K = 24: {v['paired_pts']} points [{v['paired_ci'][0]}, {v['paired_ci'][1]}] ({v['only_k']} only K / {v['only_k24']} only 24); planning {v['plan_ms']} ms per call.")
        L.append("")
    if VE:
        va, ge = VE["value"], VE["geometric"]
        L += ["## H2: reachability V from play (held-out objects)", "", "| goals | AUC h1 V / distance | h2 | h4 | Brier h2 V / distance |", "|---|---|---|---|---|"]
        for k in ("all", "achieved_goals", "distractors", "support_change", "with_fixture"):
            if k in va:
                L.append(f"| {k} | {va[k]['h1']['auc']:.3f} / {ge[k]['h1']['auc']:.3f} | {va[k]['h2']['auc']:.3f} / {ge[k]['h2']['auc']:.3f} | {va[k]['h4']['auc']:.3f} / {ge[k]['h4']['auc']:.3f} | {va[k]['h2']['brier']:.3f} / {ge[k]['h2']['brier']:.3f} |")
        L.append("")
    H2 = S.get("h2_dev")
    if H2:
        L += ["## H2 in closed loop (development panel, 600 ticks)", "", "| planner | trials | success | ID | OOD | repose | fixture | paired vs M0 (points [CI], only/only) | planning ms |", "|---|---|---|---|---|---|---|---|---|"]
        for c, v in H2.items():
            p = v.get("vs_m0"); L.append(f"| {v['name']} | {v['n']} | {cell(v['sr']['all'])} | {v['sr']['ID']['pct']} % | {v['sr']['OOD']['pct']} % | {v['sr']['repose']['pct']} % | {v['sr']['fixture']['pct']} % | {(str(p['pts']) + ' [' + str(p['ci'][0]) + ', ' + str(p['ci'][1]) + '], ' + str(p['only_a']) + '/' + str(p['only_b'])) if p else '-'} | {v['plan_ms']:.0f} |")
        L.append("")
    for key, title in (("cov_md", "H2 proposal coverage (offline, simulator-labelled)"), ("h1_md", "H1: transfer-guided play for new held tools"), ("fix_md", "Fixture utility (paired, same goals)"), ("official_md", "Official evaluation"), ("wm_md", "Held-out world-model prediction (ID / OOD)")):
        if S.get(key):
            L += [f"## {title}", "", S[key], ""]
    if F:
        L += ["## Failure taxonomy (Phase 2.10 controller, development panel, 600 ticks)", "", f"{F['n_fail']} failed valid trials: " + ", ".join(f"{k} {v}" for k, v in sorted(F["all"].items(), key=lambda x: -x[1])) + ". By family: " + "; ".join(f"{f}: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items(), key=lambda x: -x[1])) for f, c in F["by_family"].items()) + ".", ""]
    out = D / "PHASE_2_10B_RESULTS.md"; tmp = out.with_suffix(".tmp"); tmp.write_text("\n".join(L)); tmp.replace(out); print(out)


if __name__ == "__main__":
    main()
