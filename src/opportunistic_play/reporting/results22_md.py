"""Markdown tables of all finished Phase 2.2 cells (from data/metrics.json) -> docs/cross_effector_wm_2_2/RESULTS_TABLES.md."""
import json
from collections import defaultdict
from pathlib import Path

M = json.loads((Path(__file__).resolve().parents[3] / "artifacts/cross-effector-wm-2-2/data/metrics.json").read_text())
out = ["# Phase 2.2 result tables (generated; all cells measured, 15 trials per cell unless stated)", ""]
groups = defaultdict(lambda: defaultdict(dict))
for k, c in M["evals"].items():
    g, pol, eff = k.split("/"); groups[g][pol][eff] = c
for g in sorted(groups):
    out += [f"## {g}", "", "| selector @actions | " + " | ".join(sorted({e for p in groups[g].values() for e in p})) + " | total | by goal | safety stops |", "|---|" + "---|" * (len({e for p in groups[g].values() for e in p}) + 3)]
    effs = sorted({e for p in groups[g].values() for e in p})
    for pol in sorted(groups[g]):
        K = N = S = 0; bg = defaultdict(lambda: [0, 0]); cells = []
        for e in effs:
            c = groups[g][pol].get(e)
            if not c or c.get("status") != "done":
                cells.append("not run"); continue
            K += c["k30"]; N += c["n"]; S += c.get("safety", 0) or 0; cells.append(f"{c['k30']}/{c['n']}")
            for gc, v in c["by_goal"].items():
                bg[gc][0] += v[0]; bg[gc][1] += v[1]
        if N:
            out.append(f"| {pol} | " + " | ".join(cells) + f" | {K}/{N} ({100 * K / N:.0f} %) | " + ", ".join(f"{gc} {v[0]}/{v[1]}" for gc, v in bg.items()) + f" | {S} |")
    out.append("")
out += ["## Play passes", "", "| pass | effector | ticks | primitives | effect bins | rot ≥ 45° | flips | fixture | completed | wall s |", "|---|---|---|---|---|---|---|---|---|---|"]
for pas, effs in M["play"].items():
    for e, p in sorted(effs.items()):
        if p.get("status") == "not_run":
            continue
        l = p.get("lib", {})
        out.append(f"| {pas} | {e} | {p.get('ticks')} | {l.get('n_records')}{' (own; seeded)' if l.get('pooled') else ''} | {l.get('n_bins')} | {l.get('n_rot45')} | {l.get('n_flips')} | {l.get('n_env') if l.get('n_env') is not None else '—'} | {100 * (l.get('completion') or 0):.0f} % | {p.get('wall_s', 0):.0f} |")
out += ["", "## Models", ""]
for k, m in M["models"].items():
    h = m.get("heldout", {}).get("overall", {}) if isinstance(m.get("heldout"), dict) else {}
    out.append(f"- **{k}**: {m.get('status')}; train transitions {m.get('n_train_transitions', '—')}; held-out rotation error 1/5/15 steps: " + ", ".join(f"{h.get(f'rot_deg_h{x}', {}).get('mean', float('nan')):.2f}°" for x in (1, 5, 15) if h) + (f"; wall {m.get('wall_s', 0) / 60:.0f} min" if m.get('wall_s') else ""))
print("\n".join(out))
