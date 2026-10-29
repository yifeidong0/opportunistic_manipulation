"""Render the measured result tables (Markdown) from the site's metrics.json, for inclusion in docs/opportunistic_play/RESULTS.md.
  python -m opportunistic_play.reporting.results_md > docs/opportunistic_play/RESULTS_TABLES.md"""
from __future__ import annotations

import json
import sys

from opportunistic_play.common import SITE


def f(x, d=1):
    return "—" if x is None else f"{x:.{d}f}"


def pct(x):
    return "—" if x is None else f"{100 * x:.0f} %"


def main():
    M = json.loads((SITE / "data" / "metrics.json").read_text()); out = []
    out.append(f"Generated from `artifacts/opportunistic-play/data/metrics.json` (commit {M['git_commit']}).\n")
    out.append("### Play (goal-free) per condition\n")
    out.append("| stage / condition | ticks | contact ticks | flips | flat orientation bins visited | resting states | configurations | contact bins | fixture contact events | object rotation / 1k ticks | resets | status |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
    for s, S in M["stages"].items():
        for n, p in S.get("play", {}).items():
            if p.get("status") == "not_run":
                out.append(f"| {s} / {n} | — | — | — | — | — | — | — | not run |"); continue
            a = p["archive"]
            out.append(f"| {s} / {n} | {p['ticks']} | {pct(p['contact_frac'])} | {p.get('flips', 0)} | {pct(a.get('so3_coverage_flat'))} | {a.get('n_rest_states', '—')}/24 | {a.get('n_configs', '—')} | {a['n_cov_bins']} | {a.get('pair_counts', {}).get('step', 0)} | {f(p['cube_rotation_deg_per_1k'], 0)}° | {', '.join(k + ' ' + str(v) for k, v in p['resets'].items())} | {p['status']} |")
    a0 = M.get("ablations", {}).get("A0_random_walk_jaw")
    if a0:
        a = a0["archive"]; out.append(f"| A0 TCP random walk (jaw) | {a0['ticks']} | {pct(a0['contact_frac'])} | {a0.get('flips', 0)} | {pct(a.get('so3_coverage_flat'))} | {a.get('n_rest_states', '—')}/24 | {a.get('n_configs', '—')} | {a['n_cov_bins']} | 0 | {f(a0['cube_rotation_deg_per_1k'], 0)}° | — | done |")
    for k, v1 in sorted(M.get("ablations", {}).items()):
        if k.startswith("v1_") and v1.get("status") in ("done", "partial"):
            a = v1["archive"]; out.append(f"| {k.replace('_', ' ')} (v1 objective) | {v1['ticks']} | {pct(v1['contact_frac'])} | {v1.get('flips', 0)} | {pct(a.get('so3_coverage_flat'))} | {a.get('n_rest_states', '—')}/24 | — | {a['n_cov_bins']} | {a.get('pair_counts', {}).get('step', 0)} | {f(v1['cube_rotation_deg_per_1k'], 0)}° | — | baseline |")
    out.append("\n### World models (held-out open-loop error on real trajectories, mean)\n")
    out.append("| model | train eps / transitions | rot° @1 | rot° @5 | rot° @10 | rot° @15 | persistence @5 / @15 | pos cm @5 |\n|---|---|---|---|---|---|---|---|")
    for s, S in M["stages"].items():
        for n, w in S.get("wm", {}).items():
            if w.get("status") != "done" or not w.get("heldout"):
                out.append(f"| {s} / {n} | — | not run | | | | | |"); continue
            o = w["heldout"]["overall"]; pr = w.get("persistence") or {}
            out.append(f"| {s} / {n} | {w['n_train_eps']} / {w['n_train_transitions']} | {f(o['rot_deg_h1']['mean'])} | {f(o['rot_deg_h5']['mean'])} | {f(o['rot_deg_h10']['mean'])} | {f(o['rot_deg_h15']['mean'])} | {f(pr.get('rot_deg_h5'))} / {f(pr.get('rot_deg_h15'))} | {f(o['pos_cm_h5']['mean'], 2)} |")
    out.append("\n### Closed-loop evaluation (real simulator, 30 trials per cell unless noted)\n")
    out.append("| cell | SR@30° k/n [Wilson 95 %] | SR@15° | yaw-90 | yaw-180 | flip-90 | median start → final → best (°) | median time to success | safety stops |\n|---|---|---|---|---|---|---|---|---|")
    for s, S in M["stages"].items():
        for n, e in S.get("eval", {}).items():
            if e.get("status") != "done":
                out.append(f"| {s} / {n} | not run | | | | | | | |"); continue
            o = e["summary"]["overall"]; g = e["summary"]["by_goal"]
            gs = " | ".join(f"{g[k]['k30']}/{g[k]['n']}" for k in ("yaw90", "yaw180", "flip90"))
            out.append(f"| {s} / {n} | {o['k30']}/{o['n']} = {pct(o['sr30'])} [{pct(o['sr30_ci'][0])}, {pct(o['sr30_ci'][1])}] | {o['k15']}/{o['n']} | {gs} | {f(o['median_th0_deg'], 0)} → {f(o['median_final_deg'], 0)} → {f(o['median_best_deg'], 0)} | {('%.1f s' % (o['median_t_success30'] / 10)) if o['median_t_success30'] else '—'} | {o['safety_failures']} |")
    T = M.get("transfer", {}).get("tr")
    if T:
        out.append("\n### Transfer jaw → apple (no step)\n")
        out.append("| arm | apple ticks n | total ticks (jaw 10 000 + n) | apple SR@30° k/n [95 %] | WM rot° @5 (held-out apple) | status |\n|---|---|---|---|---|---|")
        for k, c in sorted(T.items(), key=lambda kv: (int(kv[0].split('_n')[1].split('_s')[0]), kv[0])):
            arm = k.rsplit("_n", 1)[0]; n = int(k.split("_n")[1].split("_s")[0]); e = c["eval"]; w = c["wm"]
            pre = arm in ("both", "wm_only")
            if e.get("status") != "done":
                out.append(f"| {arm} | {n} | {10000 * pre + n} | not run | | {e.get('status')} |"); continue
            o = e["summary"]["overall"]; wr = w.get("heldout", {}).get("overall", {}).get("rot_deg_h5", {}).get("mean") if w.get("status") == "done" else None
            out.append(f"| {arm} | {n} | {10000 * pre + n} | {o['k30']}/{o['n']} = {pct(o['sr30'])} [{pct(o['sr30_ci'][0])}, {pct(o['sr30_ci'][1])}] | {f(wr)} | done{' (zero-shot, OOD)' if n == 0 else ''} |")
    sys.stdout.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
