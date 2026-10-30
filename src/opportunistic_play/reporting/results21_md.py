"""Markdown tables for Phase 2.1 from the aggregated metrics (docs/cross_effector_wm_2_1/RESULTS_TABLES.md)."""
import json
from pathlib import Path
from opportunistic_play.common import REPO

M = json.loads((REPO / "artifacts/cross-effector-wm-2-1/data/metrics.json").read_text())
EFFS = ["004_sugar_box", "013_apple", "040_large_marker", "030_fork"]
f = lambda v, d=1: "—" if v is None else f"{v:.{d}f}"
print(f"# Phase 2.1 result tables (generated, commit {M['git_commit']})\n")
print("## Closed-loop success (SR@30°, 15 trials per cell: yaw90 / yaw180 / flip90)\n")
print("| policy | " + " | ".join(EFFS) + " |\n|---|" + "---|" * len(EFFS))
for pol, cells in M["evals"].items():
    row = []
    for e in EFFS:
        x = cells.get(e, {})
        row.append(f"{x['summary']['overall']['k30']}/{x['summary']['overall']['n']} ({x['summary']['by_goal']['yaw90']['k30']}/{x['summary']['by_goal']['yaw180']['k30']}/{x['summary']['by_goal']['flip90']['k30']})" if x.get("status") == "done" else "not run")
    print(f"| {pol} | " + " | ".join(row) + " |")
for tag, title in (("evals10", "FINAL 30-trial cells (10 held-out starts × 3 goals, 120 actions)"), ("evals200", "action-budget ceiling: 200 actions (5 starts × 3 goals)")):
    if M.get(tag):
        print(f"\n## {title}\n\n| policy | " + " | ".join(EFFS) + " | total |\n|---|" + "---|" * (len(EFFS) + 1))
        for pol, cells in M[tag].items():
            k = sum(x["summary"]["overall"]["k30"] for x in cells.values() if x.get("status") == "done"); n = sum(x["summary"]["overall"]["n"] for x in cells.values() if x.get("status") == "done")
            print(f"| {pol} | " + " | ".join((f"{x['summary']['overall']['k30']}/{x['summary']['overall']['n']} ({x['summary']['by_goal']['yaw90']['k30']}/{x['summary']['by_goal']['yaw180']['k30']}/{x['summary']['by_goal']['flip90']['k30']})" if x.get("status") == "done" else "not run") for x in (cells.get(e, {}) for e in EFFS)) + f" | {k}/{n} |")
if M.get("evals_ood"):
    OODE = M["split"]["ood_familiar"] + M["split"]["ood_novel"]
    print("\n## Zero-shot CONTROL on unseen effectors (15 trials per cell, 120 actions)\n\n| policy | " + " | ".join(OODE) + " | total |\n|---|" + "---|" * (len(OODE) + 1))
    for pol, cells in M["evals_ood"].items():
        k = sum(x["summary"]["overall"]["k30"] for x in cells.values() if x.get("status") == "done"); n = sum(x["summary"]["overall"]["n"] for x in cells.values() if x.get("status") == "done")
        print(f"| {pol} | " + " | ".join((f"{x['summary']['overall']['k30']}/{x['summary']['overall']['n']}" if x.get("status") == "done" else "not run") for x in (cells.get(e, {}) for e in OODE)) + f" | {k}/{n} |")
for tag, title in (("evals_v1", "v1 planner (before the yaw-oriented primitive mix; generator v3)"), ("evals_v0", "v0 (generator before the edge-press fix)")):
    if M.get(tag):
        print(f"\n### Earlier evaluation versions — {title}\n\n| policy | " + " | ".join(EFFS) + " |\n|---|" + "---|" * len(EFFS))
        for pol, cells in M[tag].items():
            print(f"| {pol} | " + " | ".join((f"{x['summary']['overall']['k30']}/{x['summary']['overall']['n']}" if x.get("status") == "done" else "not run") for x in (cells.get(e, {}) for e in EFFS)) + " |")
print("\n## Shared models\n\n| model | transitions | members × width | steps | held-out rot° @1/5/10/15 | persistence @5/15 |\n|---|---|---|---|---|---|")
for k, m in M["models"].items():
    if m.get("status") == "done":
        o = m["heldout"]["overall"]; p = m.get("persistence", {})
        print(f"| {k} | {m['n_train_transitions']} | {m['cfg']['n_members']} × {m['cfg']['width']} | {m['steps']} | {f(o['rot_deg_h1']['mean'])} / {f(o['rot_deg_h5']['mean'])} / {f(o['rot_deg_h10']['mean'])} / {f(o['rot_deg_h15']['mean'])} | {f(p.get('rot_deg_h5'))} / {f(p.get('rot_deg_h15'))} |")
    else:
        print(f"| {k} | {m.get('status')} | | | | |")
print("\n## Flip recall on the held-out test pass B23 (16-step open-loop, contact-constrained TCP)\n\n| model | windows (flip / no flip) | recall mean traj. | recall majority | any member | FPR | error at flips ° | error no flip ° | persistence at flips ° |\n|---|---|---|---|---|---|---|---|---|")
for k, t in (M["flip_recall"].get("test") or {}).items():
    if t and t.get("projected"):
        o = t["projected"]["overall"]
        print(f"| {k} | {o['n_flip']} / {o['n_noflip']} | {f(100*o['recall_mean'],0)} % | {f(100*o['recall_majority'],0)} % | {f(100*o['recall_any_member'],0)} % | {f(100*o['fpr_mean'],0)} % | {f(o['err_flip_deg'],0)} | {f(o['err_noflip_deg'],0)} | {f(o['persist_err_flip_deg'],0)} |")
    else:
        print(f"| {k} | not run | | | | | | | |")
print("\n## Play passes (flips per 4 000 ticks; press-drag started / completed / flips)\n\n| effector | Phase 2 | pass A | pass B22 | pass C24 | test B23 |\n|---|---|---|---|---|---|")
for e in M["split"]["sequence"]:
    cells = []
    for k in ("phase2", "a", "b22", "c24", "b23"):
        x = M["data"].get(k, {}).get(e, {})
        pd = (x.get("intents_by_family") or {}).get("press_drag", {})
        cells.append(f"{x['flips']} ({pd.get('started', 0)}/{pd.get('completed', 0)}/{pd.get('flips', 0)})" if x.get("status") and x["status"] != "not_run" else "not run")
    print(f"| {e} | " + " | ".join(cells) + " |")
print("\n## Transfer arms\n\n| position / effector | arm | flips | flips near step | own orientation bins | own contact bins | step events | WM rot° @5 | skill-MPC SR |\n|---|---|---|---|---|---|---|---|---|")
for k, v in M["transfer"].items():
    for arm, a in v["arms"].items():
        p = a["play"]; own = p.get("own") or {}; w = a["wm"]; e = a["eval"]
        if p.get("status") in (None, "not_run"):
            print(f"| {v['position']} {v['effector']} | {arm} | not run | | | | | | |"); continue
        print(f"| {v['position']} {v['effector']} | {arm} | {p['flips']} | {p.get('step_flips', '—')} | {f(100*own['so3_eff'],0) + ' %' if own.get('so3_eff') is not None else '—'} | {own.get('contact_bins_eff', '—')} | {own.get('step_events_eff', '—')} | {f(w['heldout']['overall']['rot_deg_h5']['mean']) if w.get('status') == 'done' else '—'} | {str(e['summary']['overall']['k30']) + '/' + str(e['summary']['overall']['n']) if e.get('status') == 'done' else 'not run'} |")
print("\n## Primitive unit tests (closed-loop, starts near the step, 90 ticks)\n\n| primitive / effector | flips / attempts | mean max tilt ° | max force N |\n|---|---|---|---|")
for k, rows in M["primitive_tests"].items():
    if rows:
        print(f"| {k.replace('prim_', '')} | {sum(r['flip'] for r in rows)} / {len(rows)} | {f(sum(r.get('tilt_max', 0) for r in rows)/len(rows), 0)} | {f(max(r.get('fmax', 0) for r in rows), 0)} |")
