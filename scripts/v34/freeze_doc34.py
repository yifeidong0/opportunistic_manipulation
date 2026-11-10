"""Write the freeze section of PLAN_34.md from the dev results (run once at the freeze, before any test outcome is read)."""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, "scripts/v34")
from lib34 import D4, RES

V = sys.argv[1]; S = json.load(open(RES / "summary_34.json")); SEL = json.load(open(RES / "selections_main.json")); RET = json.load(open(D4 / "RET_34.json")); dv = S["dev"]
rows = sorted([(k[:-3], v) for k, v in S["dev_rank"].items() if k.endswith("_r1")], key=lambda x: -x[1]["auc_w"])
txt = f"""

## Freeze ({time.strftime('%Y-%m-%d %H:%M CET')}, before any test outcome was read)
* Dev crossed matrix complete: {dv['complete']} task rows. Hindsight oracle {100 * dv['oracle']:.1f} %, best single configuration in hindsight {dv['univ']} {100 * dv['best_fixed_insample']:.1f} % (in-sample), mean configuration {100 * dv['mean_config']:.1f} %, tasks with no successful configuration {dv['ceiling']}.
* **Frozen outer-score variant: `{V}`** (declared rule: highest pair-weighted within-task dev AUC). Dev ranking (pair-weighted AUC / mean AUC / top-1): """ + "; ".join(f"{k} {v['auc_w']:.3f} / {v['auc']:.3f} / {100 * v['top1']:.0f} %" for k, v in rows) + f""".
* Retention model (variants '+ar', 'R+a'): P(drop) = sigmoid({RET['model']['b0']:.3f} + {RET['model']['b1']:.3f} × predicted slip mm), {RET['data']}.
* Universal fixed configuration (dev-chosen, also the reference of the arms): **{SEL['univ']}** (dev success {100 * SEL['univ_dev_success']:.1f} %). Reference grasp per tool: {', '.join(f'{t[4:]} {g.split(":")[1]}' for t, g in SEL['gref'].items())}.
* Object-specific fixed (dev): {json.dumps(SEL['objfix'])}. Task-type-specific fixed (dev): {json.dumps(SEL['stratfix'])}.
* WM-chosen universal configuration (lowest mean frozen score over dev tasks): {SEL['wm_univ']}; WM-chosen object-specific: {json.dumps(SEL['wm_objfix'])}.
* Test sample sizes (declared now, not changed on results): block A 96 tasks × every selector; block B 96 tasks × primary set {{universal fixed, random, geometry, WM TGF}}; H1 and H2 on A + B (192 tasks), Holm over {{H1, H2}}; decomposition / specialisation tables on block A. Transfer (22 tasks, primary set) only after block B if time allows. Seed-1 dev replicate (repeatability) after block B.
"""
p = D4 / "PLAN_34.md"; s = p.read_text() + txt; tmp = p.with_suffix(".tmp"); tmp.write_text(s); os.replace(tmp, p); print(txt)
