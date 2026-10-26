"""Tumble against a 5 mm stop (extrinsic pivot): per-seed held-out success, stop use, pooled Wilson intervals and paired sign tests.
Runs: plans/cube_dc1_jaw_ledge_flipx-90_stoprp{rf,nf}_s<k> (rf = fixture contact required in M). Writes results/wvm/stop_summary.json.
  python scripts/contact_redistribution/stop_summary.py"""
import json
from math import comb, sqrt
from pathlib import Path

PL = Path("results/contact_redistribution/plans")


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [(c - h) / d, (c + h) / d]


def sign_p(b, w):
    n = b + w
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(0, min(b, w) + 1)) / 2 ** n)


out = {}
for var in ("rf", "nf"):
    rows = {}
    for s in range(15):
        f = PL / f"cube_dc1_jaw_ledge_flipx-90_stoprp{var}_s{s}" / "plans.json"
        if not f.exists():
            continue
        d = json.loads(f.read_text())
        for m, r in d["methods"].items():
            h = r["heldout"]
            rows.setdefault(m, []).append(dict(seed=s, succ=h["success_rate"], n=h["n"], stop_used=h.get("wall_used_rate", 0.0), face=int(r["P"][0][0]),
                                               max_f_stop=h.get("max_f_wall_max", 0.0), max_f_robot=h.get("max_f_robot_max", 0.0)))
    arms = {}
    for m, lst in rows.items():
        k = sum(round(x["succ"] * x["n"]) for x in lst); n = sum(x["n"] for x in lst)
        arms[m] = dict(per_seed=[round(x["succ"], 3) for x in lst], mean=k / n, wilson=wilson(k, n), push_into_stop_seeds=sum(x["face"] == 3 for x in lst),
                       seeds=len(lst), stop_used=[round(x["stop_used"], 2) for x in lst], faces=[x["face"] for x in lst])
    if "wvm_teacher_WVM" in rows and "wvm_task_WVM" in rows:
        a = [x["succ"] for x in rows["wvm_teacher_WVM"]]; b = [x["succ"] for x in rows["wvm_task_WVM"]]
        bt = sum(x > y for x, y in zip(a, b)); wt = sum(x < y for x, y in zip(a, b))
        arms["paired_teacher_vs_task"] = dict(better=bt, worse=wt, ties=len(a) - bt - wt, sign_p=sign_p(bt, wt))
    out[var] = arms
a = [x for v in ("rf", "nf") for x in out[v]["wvm_teacher_WVM"]["per_seed"]]; b = [x for v in ("rf", "nf") for x in out[v]["wvm_task_WVM"]["per_seed"]]
bt = sum(x > y for x, y in zip(a, b)); wt = sum(x < y for x, y in zip(a, b))
out["pooled_teacher_vs_task"] = dict(better=bt, worse=wt, ties=len(a) - bt - wt, sign_p=sign_p(bt, wt))
g = out["rf"]["goal_only"]["per_seed"]      # goal-only does not depend on the M requirement: compare both teacher variants against it
for v in ("rf", "nf"):
    t = out[v]["wvm_teacher_WVM"]["per_seed"]; bt = sum(x > y for x, y in zip(t, g)); wt = sum(x < y for x, y in zip(t, g))
    out[v]["paired_teacher_vs_goal_only"] = dict(better=bt, worse=wt, ties=len(t) - bt - wt, sign_p=sign_p(bt, wt))
Path("results/wvm/stop_summary.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
