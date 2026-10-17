"""Aggregate benchmark sweep rows: per-task stage feasibility by tool / grasp, quality gates, failure modes.

  python scripts/analyze_bench.py results/bench_v0  -> results/bench_v0/summary.json (+ printed tables)
"""
import json
import sys, sys
from collections import defaultdict
from pathlib import Path

import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # noqa: E402
from bdex.envs.tasks import ONE_PASS  # noqa: E402

root = Path(sys.argv[1] if len(sys.argv) > 1 else "results/bench_v0")


def load(task):
    f = root / task / "rows.jsonl"
    rows, screens = [], []
    if not f.exists():
        return rows, screens
    for l in f.read_text().splitlines():
        try:
            r = json.loads(l)
        except json.JSONDecodeError:
            continue
        (screens if r.get("cid") == "__screen__" else rows).append(r)
    return rows, screens


def stage_ok(r, k):
    return bool(r["eval"].get(f"stage{k}"))


out = {}
for task in ("slot_extract_align", "edge_lift_seat", "recessed_dial_slide"):
    rows, screens = load(task)
    if not rows:
        continue
    seeds = sorted({r["seed"] for r in rows})
    T = dict(n_rows=len(rows), seeds=seeds)
    two_stage = task not in ONE_PASS
    # per tool / stage success (over executed options and over seeds: "any grasp works")
    per = defaultdict(lambda: defaultdict(list))
    per_seed = defaultdict(lambda: defaultdict(lambda: defaultdict(bool)))
    for r in rows:
        st = r["stage"]
        for k in ((1, 2) if not two_stage else (st,)):
            ok = stage_ok(r, k)
            per[(k, r["tool"])]["runs"].append(ok)
            per_seed[k][r["seed"]][r["tool"]] |= ok
            per[(k, r["tool"], r["grasp"] + ("|flip" if r["flip"] else ""))]["runs"].append(ok)
    tools = sorted({r["tool"] for r in rows})
    tab = {}
    for k in (1, 2):
        tab[k] = {t: dict(option_success=float(np.mean(per[(k, t)]["runs"])) if per[(k, t)]["runs"] else None,
                          n_options=len(per[(k, t)]["runs"]),
                          seeds_solved=sum(per_seed[k][s][t] for s in seeds)) for t in tools}
    T["by_tool"] = tab
    # screened-in counts per stage
    T["screen"] = {k: dict(feasible=float(np.mean([s["screen"]["feasible"] for s in screens if s["stage"] == k] or [0])),
                           n=float(np.mean([s["screen"]["n"] for s in screens if s["stage"] == k] or [0])))
                   for k in (1, 2)}
    # gates
    useful = {k: sorted({t for t in tools if tab[k][t]["seeds_solved"] > 0}) for k in (1, 2)}
    fam = {r["tool"]: r["family"] for r in rows}
    T["gate_affordance_diversity"] = {k: sorted({fam[t] for t in useful[k]}) for k in (1, 2)}
    sw = []
    for s in seeds:
        s1 = {t for t in tools if per_seed[1][s][t]}
        s2 = {t for t in tools if per_seed[2][s][t]}
        single = sorted(s1 & s2)
        sw.append(dict(seed=s, stage1_tools=sorted(s1), stage2_tools=sorted(s2), single_tool_both=single,
                       needs_switch=bool(s1 and s2 and not single), solvable=bool(s1 and s2)))
    T["per_seed"] = sw
    T["seeds_solvable"] = sum(x["solvable"] for x in sw)
    T["seeds_needing_switch"] = sum(x["needs_switch"] for x in sw)
    T["seeds_single_tool_ok"] = sum(bool(x["single_tool_both"]) for x in sw)
    # failure modes (stage 1 and 2): grasp slip, fixture force, B pushed but wrong
    fm = defaultdict(int)
    for r in rows:
        k = r["stage"]
        if stage_ok(r, k):
            continue
        if not r.get("path_executed"):
            fm["path_not_executed(IK/tracking)"] += 1
        elif r.get("grasp_rot_drift_deg", 0) > 5 or r.get("grasp_drift_m", 0) > 0.01:
            fm["tool_slipped_in_grasp"] += 1
        elif r.get("max_f_tool_B", 0) < 0.5:
            fm["never_touched_B"] += 1
        elif r.get("max_f_tool_fixture", 0) > 30:
            fm["tool_jammed_on_fixture"] += 1
        else:
            fm["B_moved_wrong(rotation/jam)"] += 1
    T["failure_modes"] = dict(fm)
    out[task] = T
    print(f"\n=== {task}: {len(rows)} executed options over {len(seeds)} seeds; solvable {T['seeds_solvable']}, "
          f"needs switch {T['seeds_needing_switch']}, single tool ok {T['seeds_single_tool_ok']}")
    for k in (1, 2):
        print(f" stage {k}: " + ", ".join(f"{t}={v['seeds_solved']}/{len(seeds)}({v['option_success']:.2f})"
                                        for t, v in tab[k].items() if v["n_options"]))
    print(" failures:", dict(fm))
(root / "summary.json").write_text(json.dumps(out, indent=1, default=float))
