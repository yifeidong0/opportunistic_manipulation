"""Physics similarity (hypothesis C) of every finished CRT run, post hoc: the nominal rollout (best_trace.npz) against the
teacher's physics description (bdex.crt.teacher_physics: constraints, transitions, wrench / force redistribution), beside
the run's held-out success; per task the Spearman rank correlation of each similarity — and of the logged role similarity —
with held-out success, pooled over runs and within (student) cells (each measure and the success rate minus the cell mean).

  python scripts/crt/physics_similarity.py [--runs DIR] [--teachers DIR] [--tasks box_tip ...] [--describe box_tip ...]
  -> results/crt/physics_similarity.json (rows, correlations, compact teacher descriptions)

Only the nominal rollout's trace is stored, so post hoc the similarity is that of the nominal start; runs planned with the
physics code also log the held-out means (heldout.json phys_*), copied into the rows. Correlations use runs with >= 12
held-out starts only (smoke runs are listed, not correlated). Reads the runs and teachers read-only.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from bdex.crt import teacher_physics as TP
from bdex.crt.tasks import TASKS
from bdex.gct.objects import REPO, load_object

MEAS = ("role_sim", "sim_constraints", "sim_wrench", "sim_transitions")


def load_trace(f):
    z = np.load(f)
    return {k: z[k] for k in z.files if z[k].ndim and k != "phase"}


def spearman(x, y):
    from scipy.stats import spearmanr
    x, y = np.asarray(x, float), np.asarray(y, float); ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 4 or np.ptp(x[ok]) == 0 or np.ptp(y[ok]) == 0:
        return None
    r, p = spearmanr(x[ok], y[ok])
    return dict(rho=round(float(r), 3), p=round(float(p), 4), n=int(ok.sum()))


def correlations(rows):
    out = {}
    for task in sorted({r["task"] for r in rows}):
        R = [r for r in rows if r["task"] == task and r["n"] >= 12 and "error" not in r]
        if len(R) < 4:
            continue
        y = np.array([r["success_rate"] for r in R]); cell = [r["student"] for r in R]
        dm = lambda v: np.array([v[i] - np.nanmean([v[j] for j in range(len(R)) if cell[j] == cell[i]]) for i in range(len(R))])
        res = {}
        for m in MEAS:
            x = np.array([np.nan if r.get(m) is None else r[m] for r in R], float)
            res[m] = dict(pooled=spearman(x, y), within_student=spearman(dm(x), dm(y)))
        out[task] = dict(n_runs=len(R), n_students=len(set(cell)), **res)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default=str(REPO / "results" / "crt" / "runs")); ap.add_argument("--teachers", default=str(REPO / "results" / "crt" / "teachers"))
    ap.add_argument("--tasks", nargs="*", default=None); ap.add_argument("--describe", nargs="*", default=None, help="print these teachers' descriptions")
    ap.add_argument("--out", default=str(REPO / "results" / "crt" / "physics_similarity.json"))
    a = ap.parse_args(); runs, teach = Path(a.runs), Path(a.teachers); t_start = time.time()
    for task in a.describe or []:
        print(TP.text(TP.describe_teacher(task, teach), task), "\n")
    if a.describe is not None and a.tasks is None:
        return
    tasks = a.tasks or sorted(p.name for p in runs.iterdir() if p.is_dir())
    rows, teachers = [], {}
    for task in tasks:
        tj = teach / task / "teacher.json"
        if not tj.exists() or not json.loads(tj.read_text())["eval"]["success"]:
            print("skip", task, "(no valid teacher)"); continue
        T = TP.describe_teacher(task, teach); teachers[task] = TP.compact(T); obj = load_object(TASKS[task]["object"])
        for d in sorted(runs.glob(f"{task}/*/*")):
            if not (d / "heldout.json").exists() or not (d / "best_trace.npz").exists() or not (d / "best.json").exists():
                continue
            arm, _, rest = d.name.partition("_s"); seed, _, tag = rest.partition("_")
            H = json.loads((d / "heldout.json").read_text()); s = H["summary"]; b = json.loads((d / "best.json").read_text())
            row = dict(task=task, student=d.parent.name, arm=arm, seed=int(seed) if seed.isdigit() else seed, tag=tag, n=s.get("n", 0),
                       n_success=s.get("n_success"), n_goal_success=s.get("n_goal_success"), success_rate=s.get("success_rate"), role_sim=s.get("role_sim"),
                       sequence=b.get("sequence"), **{k: s[k] for k in s if k.startswith("phys_")})
            try:
                c = TP.compare(T, TP.describe_trace(load_trace(d / "best_trace.npz"), obj, b["fixtures"]))
                row.update({k: (round(v, 4) if isinstance(v, float) else v) for k, v in c.items()})
            except Exception as e:
                row["error"] = repr(e)[:200]
            rows.append(row)
            print("%-13s %-14s %-22s %2s/%2s  role %s  cons %s  wrench %s  trans %s" % (task, row["student"], d.name, row["n_success"], row["n"],
                  *("%.2f" % row[m] if row.get(m) is not None else "  - " for m in MEAS)), flush=True)
    C = correlations(rows)
    for task, c in C.items():
        print("%s (%d runs, %d students): " % (task, c["n_runs"], c["n_students"]) + "  ".join(
            "%s pooled %s / within %s" % (m, *("%+.2f" % c[m][k]["rho"] if c[m][k] else "-" for k in ("pooled", "within_student"))) for m in MEAS))
    Path(a.out).write_text(json.dumps(dict(rows=rows, correlations=C, teachers=teachers, runs=str(runs), wall_clock_s=round(time.time() - t_start, 1)), indent=1, default=float))
    print("wrote", a.out, "(%d runs, %.0f s)" % (len(rows), time.time() - t_start))


if __name__ == "__main__":
    main()
