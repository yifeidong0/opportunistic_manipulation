"""Phase 2 Markdown tables from artifacts/cross-effector-wm/data/metrics.json.  python -m opportunistic_play.reporting.results2_md > docs/cross_effector_wm/RESULTS_TABLES.md"""
import json, sys
from opportunistic_play.common import REPO

M = json.loads((REPO / "artifacts/cross-effector-wm/data/metrics.json").read_text()); out = []
f = lambda x, d=1: "—" if x is None else f"{x:.{d}f}"; pct = lambda x: "—" if x is None else f"{100 * x:.0f} %"
out.append(f"Generated from the Phase 2 metrics (commit {M['git_commit']}, status {M['status']}).\n")
out.append("### Knowledge-guided sequence (fixed step, 4 000 ticks per effector)\n")
out.append("| # | effector | family | flips | own orientation bins | own contact bins | own step events | contact ticks | MPC SR@30° (play-proposal) |\n|---|---|---|---|---|---|---|---|---|")
for c in M["sequence"]:
    p, o, e = c["play"], c.get("own", {}), c["eval"]
    if p.get("status") == "not_run":
        out.append(f"| {c['index'] + 1} | {c['effector']} | {c['family'] or '—'} | not run | | | | | |"); continue
    out.append(f"| {c['index'] + 1} | {c['effector']} | {c['family'] or '—'} | {p.get('flips', 0)} | {pct(o.get('so3_eff'))} | {o.get('contact_bins_eff', '—')} | {o.get('step_events_eff', '—')} | {pct(p['contact_frac'])} | {('%d/%d' % (e['summary']['overall']['k30'], e['summary']['overall']['n'])) if e.get('status') == 'done' else 'not run'} |")
if M.get("shared_wm", {}).get("status") == "done":
    w = M["shared_wm"]; o = w["heldout"]["overall"]; pr = w.get("persistence", {})
    out.append(f"\nShared model after the latest update: {w['n_train_transitions']} transitions; held-out rotation error 1/5/10/15 steps {f(o['rot_deg_h1']['mean'])} / {f(o['rot_deg_h5']['mean'])} / {f(o['rot_deg_h10']['mean'])} / {f(o['rot_deg_h15']['mean'])}° (persistence {f(pr.get('rot_deg_h5'))} / {f(pr.get('rot_deg_h15'))}° at 5 / 15).\n")
    out.append("| effector (held-out windows) | rot° @5 | rot° @15 | n |\n|---|---|---|---|")
    for k, v in (w["heldout"].get("by_condition") or {}).items():
        out.append(f"| {k} | {f(v['rot_deg_h5'])} | {f(v['rot_deg_h15'])} | {v['n']} |")
out.append("\n### Matched-budget arms (same pretrained model snapshot, same 4 000 new ticks)\n")
out.append("| position / effector | arm | flips | own orientation bins | own contact bins | own step events | WM rot° @5 (held-out) | MPC SR@30° |\n|---|---|---|---|---|---|---|---|")
rows = []
for k, v in M["ablations"].items():
    p, o, w, e = v["play"], v.get("own", {}), v["wm"], v["eval"]
    rows.append((k, f"| {k.split('/')[0]} | {k.split('/')[1]} | {p.get('flips', 0) if p.get('status') != 'not_run' else 'not run'} | {pct(o.get('so3_eff'))} | {o.get('contact_bins_eff', '—')} | {o.get('step_events_eff', '—')} | {f(w['heldout']['overall']['rot_deg_h5']['mean']) if w.get('status') == 'done' else 'not run'} | {('%d/%d' % (e['summary']['overall']['k30'], e['summary']['overall']['n'])) if e.get('status') == 'done' else 'not run'} |"))
for c in M["sequence"]:
    if (c["index"] + 1) in M["split"]["ablation_positions"] and c["play"].get("status") != "not_run":
        o = c.get("own", {}); e = c["eval"]
        rows.append((f"{c['index']:02d}_{c['effector']}/zz", f"| {c['index']:02d}_{c['effector']} | full (sequence) | {c['play'].get('flips', 0)} | {pct(o.get('so3_eff'))} | {o.get('contact_bins_eff', '—')} | {o.get('step_events_eff', '—')} | — | {('%d/%d' % (e['summary']['overall']['k30'], e['summary']['overall']['n'])) if e.get('status') == 'done' else 'not run'} |"))
for _, r in sorted(rows):
    out.append(r)
out.append("\n### Unseen effectors (zero-shot; test-only play data never used for training)\n")
out.append("| effector | group | zero-shot rot° @5 / persistence | @15 / persistence | zero-shot MPC SR@30° |\n|---|---|---|---|---|")
for k, v in M["ood"].items():
    grp = "novel shape" if k in M["split"]["ood_novel"] else "familiar family"; t, e = v["wm_test"], v["eval"]
    out.append(f"| {k} | {grp} | {(f(t['model']['overall']['rot_deg_h5']['mean']) + ' / ' + f(t['persistence']['rot_deg_h5'])) if t.get('status') != 'not_run' else 'not run'} | {(f(t['model']['overall']['rot_deg_h15']['mean']) + ' / ' + f(t['persistence']['rot_deg_h15'])) if t.get('status') != 'not_run' else ''} | {('%d/%d' % (e['summary']['overall']['k30'], e['summary']['overall']['n'])) if e.get('status') == 'done' else 'not run'} |")
sys.stdout.write("\n".join(out) + "\n")
