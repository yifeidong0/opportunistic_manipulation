"""EARLY_ABLATIONS_210B.md from results/oplay210b/early.json (scripts/v210b/early210b.py). Verified counts only; partial runs say so.
  python scripts/v210b/early_md210b.py"""
import json, time
from pathlib import Path

E = json.loads(Path("results/oplay210b/early.json").read_text()); OUT = Path("docs/cross_effector_wm_2_11/EARLY_ABLATIONS_210B.md")


def cell(r):
    return f"{r['k']}/{r['n']} ({r['pct']} %, {r['ci'][0]}-{r['ci'][1]})" if r["n"] else "-"


def main():
    C = E["caps"]; L = [f"# Phase 2.10b early ablations: episode cap and scored proposals", "",
         f"Updated {time.strftime('%Y-%m-%d %H:%M')} CET. Development panel `MANIFEST_210B_dev.json` (144 trials: in-domain = training objects x 2.10 training tools x none / training-recipe fixture; development OOD = 3 development objects x 3 tools unseen by the 2.10 world model x none / development-OOD fixture; reorientation and repose 14 per cell, reposition 8). All trials valid by the controller-free check. Controller: the Phase 2.10 frozen controller (`ours210`: c5w world model + 2.10 planner, 24 scored proposals) under the 2.10b protocol (random stable goals, 30 deg / 3 cm, stop at the validated success). Counts are successes / trials (95 % Wilson interval).", ""]
    L += ["## Episode cap 300 / 400 / 600 / 800 control ticks", "",
          f"One 800-tick run, read at each cap: the controller's decisions never use the cap and a trial stops at its validated success, so the outcome under cap T is success by tick T. {'Check: a separate 300-tick run of ' + str(C['check_300']['n']) + ' trials reproduced ' + str(C['check_300']['identical']) + ' outcomes and success ticks exactly.' if C.get('check_300') else ''} Trials finished: {C['n']} of 144{' (partial)' if C['n'] < 144 else ''}.", "",
          "| Group | 300 | 400 | 600 | 800 |", "|---|---|---|---|---|"]
    for g in ("all", "ID", "OOD", "reorientation", "reposition", "repose", "no_fixture", "fixture"):
        L.append(f"| {g.replace('_', ' ')} | " + " | ".join(cell(C["by_cap"][str(T)][g]) if str(T) in C["by_cap"] else cell(C["by_cap"][T][g]) for T in (300, 400, 600, 800)) + " |")
    L += ["", f"Success rate (%) by tick, every 50 ticks from 0 to 800: {C['curve_every_50']}; area under the curve (mean) {C['auc_0_800']} %. Successful trials: median {C['median_t']} ticks, 90th percentile {C['p90_t']}. Failures that reach 800 ticks: {round(100 * C['timeout_frac_800'], 1)} % of trials; safety stops: {C['safety_stops']}. Mean simulated ticks per trial under each cap: {C['mean_ticks_cap']}; mean wall time per trial at 800: {C['mean_wall_s']} s.", ""]
    L += ["## Scored proposals K = 24 / 48 / 96 / 192 (600 ticks)", "",
          "Same generator, world model, outcome model, horizon and execution; the cheap pool before the inverse-kinematics filter is 1.5 K (K = 24: 36). Paired with K = 24 on the same trials (K = 24 read from the 800-tick run at 600).", "",
          "| K | trials | success | ID | OOD | reorientation | reposition | repose | paired vs K=24 (points, 95 % CI) | only K / only 24 | planning ms per call | wall s per trial | successes per wall hour |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, v in sorted(E["K"].items(), key=lambda x: int(x[0])):
        s = v["sr"]; L.append(f"| {k} | {v['n']}{' (partial)' if v['n'] < 144 else ''} | {cell(s['all'])} | {cell(s['ID'])} | {cell(s['OOD'])} | {cell(s['reorientation'])} | {cell(s['reposition'])} | {cell(s['repose'])} | {v['paired_pts']} [{v['paired_ci'][0]}, {v['paired_ci'][1]}] | {v['only_k']} / {v['only_k24']} | {v['plan_ms']} | {v['wall_s']} | {v['succ_per_wall_hour']} |")
    L += ["", "Large-scale default stays 600 ticks unless the user changes it. A K is adopted only if it beats K = 24 on paired trials beyond noise at acceptable compute; otherwise the smaller K is kept with this table as the reason.", ""]
    tmp = OUT.with_suffix(".tmp"); tmp.write_text("\n".join(L)); tmp.replace(OUT); print(OUT)


if __name__ == "__main__":
    main()
