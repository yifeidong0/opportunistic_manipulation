"""Collect every CRT run into Markdown tables (included by docs/crt/REPORT.md) and results/crt/summary.json.
Runs: results/crt/runs/<task>/<student>/<arm>_s<seed>/.
  python scripts/crt/summarize.py
"""
import json
import re
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
RUNS = REPO / "results" / "crt" / "runs"; DOC = REPO / "docs" / "crt"
ARMS = ["goal", "roles", "subgoals", "traj", "all"]
ARM_NAME = dict(goal="goal only", roles="+ teacher roles", subgoals="+ teacher subgoals", traj="+ teacher trajectory (soft)", all="+ roles, subgoals, trajectory")
TASKS = ["box_tip", "box_flip", "box_turn_air", "tile_slot", "plate_flip", "bar_insert", "ball_stairs"]


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def load():
    from bdex.crt.student import STUDENTS
    rows = []
    for h in sorted(RUNS.glob("*/*/*/heldout.json")):
        run = h.parent; m = re.match(r"(\w+?)_s(\d+)(_\w+)?$", run.name)
        if not m or m.group(3):
            continue
        hj = json.loads(h.read_text()); s = hj["summary"]
        bj = json.loads((run / "best.json").read_text()) if (run / "best.json").exists() else {}
        sj = json.loads((run / "search.json").read_text()) if (run / "search.json").exists() else {}
        vj = json.loads((run / "validation.json").read_text()) if (run / "validation.json").exists() else []
        rows.append(dict(task=run.parts[-3], student=run.parts[-2], label=STUDENTS[run.parts[-2]]["label"], arm=m.group(1), seed=int(m.group(2)),
                         n=s.get("n", 0), succ=s.get("n_success", 0), rate=s.get("success_rate", 0.0), first=s.get("rollouts_to_first_success"),
                         rollouts=s.get("rollouts_search"), fix=s.get("fix_frac"), role_sim=s.get("role_sim"), ref_pos=s.get("ref_pos_cm"),
                         ref_rot=s.get("ref_rot_deg"), seq=bj.get("sequence", "none"), validated=bj.get("validated"), n_goal_seqs=sj.get("n_reaching_goal"),
                         n_cand=len(sj.get("candidates", [])), val_n=len(vj), val_ok=sum(v["validated"] for v in vj), wall=hj.get("wall_clock_s", 0.0),
                         note=s.get("note", ""),
                         # held-out successes without a sustained contact force above the limit (robot 80 N / fixture 160 N, 4-step mean)
                         clean=sum(1 for h in hj.get("rollouts", []) if h["success"] and h.get("fail") != "unsafe_force"),
                         nom_fail=bj.get("nominal", {}).get("fail", "")))
    return rows


FIXTURE_WORDS = ("stop", "wall", "corner", "rails")


def demo_runs(rows, t):
    """Clips shown for task t: per student the best run (held-out success, then fewer rollouts to the first success); only
    runs that reach the goal on >= 3 of 12 held-out starts, and for a fixture student only if the fixture carries force."""
    best = {}
    for r in rows:
        if r["task"] != t or not r["n"]:
            continue
        k = (r["succ"], -(r["first"] or 10 ** 6), r["arm"] == "goal")
        if r["student"] not in best or k > best[r["student"]][0]:
            best[r["student"]] = (k, r)
    out = []
    for st, (_, r) in best.items():
        if r["succ"] < 3:
            continue
        if any(w in r["label"] for w in FIXTURE_WORDS) and (r["fix"] or 0) < 0.02:
            continue
        out.append(r)
    return sorted(out, key=lambda r: -r["succ"])


def videos_md(rows, t):
    md = []
    rf = REPO / "results" / "crt" / "fig" / f"roles_{t}.png"
    if rf.exists():
        md.append("![](%s)" % rf.relative_to(REPO))
        md.append("*Which surface holds which role, as a share of the time with a hand / robot contact (computed from the simulation in the same way for teacher and students; the student columns are the clips below).*")
    tv = REPO / "results" / "crt" / "teachers" / t / "teacher.mp4"
    tj = REPO / "results" / "crt" / "teachers" / t / "teacher.json"
    if tv.exists() and tj.exists() and json.loads(tj.read_text())["eval"]["success"]:     # failed teachers: table and caveats only
        j = json.loads(tj.read_text())
        md.append("@video[%s](Teacher: simulated MANO hand, physics, %s; %s. Arrows: measured contact normal forces on the object, per finger; green = table / fixture. Roles at the top: the contact state M_t computed from the simulation.)" % (
            tv.relative_to(REPO), "reaches the goal" if j["eval"]["success"] else "**does not reach the goal (not used as a teacher)**",
            "robust on %.0f %% of 8 noisy starts" % (100 * j["robust_success_8"]) if j.get("robust_success_8") == j.get("robust_success_8") else "robustness not tested"))
    for r in demo_runs(rows, t):
        v = REPO / "results" / "crt" / "media" / f"{t}__{r['student']}__{r['arm']}_s{r['seed']}.mp4"
        if v.exists():
            md.append("@video[%s](Teacher (left, aligned by object-motion progress) and student (right): %s, %s; plan %s; held-out goal success %d/%d (%d without a sustained force flag)%s%s.)" % (
                v.relative_to(REPO), r["label"], ARM_NAME[r["arm"]], r["seq"], r["succ"], r["n"], r["clean"],
                (", fixture carries force on %.0f %% of the frames" % (100 * r["fix"])) if r["fix"] else "",
                "; **this rollout pushes with a sustained force above the 80 N limit**" if r["nom_fail"] == "unsafe_force" else ""))
    return "\n\n".join(md) + "\n" if md else "*Clips pending.*\n"


def fmt_first(xs):
    xs = [x for x in xs if x is not None]
    return "–" if not xs else ("%d" % np.median(xs) if len(xs) > 1 else "%d" % xs[0])


def teachers_table():
    """One row per task: the oracle teacher's nominal outcome, robustness, duration, peak hand force, contact episodes."""
    import sys
    sys.path.insert(0, str(REPO / "scripts" / "crt"))
    from plan import teacher_info
    from bdex.crt.tasks import TASKS as TT
    md = ["| task | teacher program | nominal demonstration reaches the goal | robust success (8 noisy starts) | duration | peak hand force | contact episodes (object motion) | used as teacher |",
          "|---|---|---|---|---|---|---|---|"]
    for t in TASKS:
        f = REPO / "results" / "crt" / "teachers" / t / "teacher.json"
        if not f.exists():
            md.append("| %s | %s | not built | – | – | – | – | no |" % (t, TT[t]["teacher"])); continue
        tj = json.loads(f.read_text()); ok = tj["eval"]["success"]; rob = tj.get("robust_success_8")
        try:
            types = " → ".join(teacher_info(t)["types"]) or "–"
        except Exception:
            types = "–"
        used = ok                                   # one demonstration that reaches the goal; robustness reported
        md.append("| %s | %s | %s | %s | %.1f s | %.0f N | %s | %s |" % (t, tj["program"], "yes" if ok else "**no**", ("%.2f" % rob) if rob == rob else "–",
                  tj["duration_s"], tj["fmax_N"], types, "yes" if used else "**no**"))
    (DOC / "results_teachers.md").write_text("\n".join(md) + "\n")


def main():
    rows = load(); DOC.mkdir(parents=True, exist_ok=True)
    teachers_table()
    (REPO / "results" / "crt" / "summary.json").write_text(json.dumps(rows, indent=1, default=float))
    for t in TASKS:
        R = [r for r in rows if r["task"] == t]
        if not R:
            (DOC / f"results_{t}.md").write_text("*Runs pending.*\n"); continue
        studs = sorted({r["student"] for r in R}, key=lambda s: [r["label"] for r in R if r["student"] == s][0])
        md = ["| student | " + " | ".join(ARM_NAME[a] for a in ARMS) + " | plan of the best run | fixture contact (best) | rollouts to first success (median) |",
              "|---|" + "---|" * len(ARMS) + "---|---|---|"]
        for st in studs:
            S = [r for r in R if r["student"] == st]
            cells = []
            for a in ARMS:
                A = [r for r in S if r["arm"] == a]
                cells.append("%d/%d (%d)" % (sum(r["succ"] for r in A), sum(r["n"] for r in A), sum(r["clean"] for r in A)) if A and sum(r["n"] for r in A) else ("no plan" if A else "–"))
            b = max(S, key=lambda r: (r["rate"], -(r["first"] or 1e9)))
            md.append("| %s | %s | %s | %s | %s |" % (S[0]["label"], " | ".join(cells), b["seq"] if b["n"] else ("no feasible candidate" if b["note"] else "–"),
                                                      ("%.0f %%" % (100 * b["fix"])) if b["fix"] is not None and b["n"] else "–", fmt_first([r["first"] for r in S])))
        md.append("\n*Cells: held-out goal successes / held-out starts (in brackets: successes without a sustained contact force above the limit, robot 80 N or fixture 160 N averaged over 4 control steps).*")
        (DOC / f"results_{t}.md").write_text("\n".join(md) + "\n")
    for t in TASKS:
        (DOC / f"videos_{t}.md").write_text(videos_md(rows, t))
    json.dump({t: [dict(student=r["student"], arm=r["arm"], seed=r["seed"]) for r in demo_runs(rows, t)] for t in TASKS},
              open(REPO / "results" / "crt" / "demo_runs.json", "w"), indent=1)
    # arm comparison pooled over tasks / students
    md = ["| task | information | runs | held-out goal success (pooled, Wilson 95 %) | of which without a sustained force flag | runs with any held-out success | rollouts to first success (median) | role similarity to the teacher | DTW error to the teacher's object path |",
          "|---|---|---|---|---|---|---|---|---|"]
    for t in TASKS:
        R = [r for r in rows if r["task"] == t and r["n"]]
        for a in ARMS:
            A = [r for r in R if r["arm"] == a]
            if not A:
                continue
            k = sum(r["succ"] for r in A); n = sum(r["n"] for r in A); lo, hi = wilson(k, n)
            rs = [r["role_sim"] for r in A if r["role_sim"] is not None]; rp = [r["ref_pos"] for r in A if r["ref_pos"] is not None]; rr = [r["ref_rot"] for r in A if r["ref_rot"] is not None]
            c = sum(r["clean"] for r in A); clo, chi = wilson(c, n)
            md.append("| %s | %s | %d | %d/%d = %.2f [%.2f, %.2f] | %d/%d = %.2f [%.2f, %.2f] | %d/%d | %s | %s | %s |" % (
                t, ARM_NAME[a], len(A), k, n, k / n, lo, hi, c, n, c / n, clo, chi, sum(r["succ"] > 0 for r in A), len(A), fmt_first([r["first"] for r in A]),
                "%.2f" % np.mean(rs) if rs else "–", "%.1f cm / %.0f°" % (np.mean(rp), np.mean(rr)) if rp else "–"))
    (DOC / "results_arms.md").write_text("\n".join(md) + "\n")
    # transition validation: how often an LP-feasible action survives its physics rollout
    md = ["| task | validation rollouts | actions validated in physics | runs whose chosen plan was validated: held-out success > 0 | runs whose chosen plan was not validated: held-out success > 0 | pooled held-out success, validated vs not |",
          "|---|---|---|---|---|---|"]
    for t in TASKS:
        R = [r for r in rows if r["task"] == t and r["n"]]
        if not R:
            continue
        vn = sum(r["val_n"] for r in R); vo = sum(r["val_ok"] for r in R); vs = [r for r in R if r["validated"]]; nv = [r for r in R if not r["validated"]]
        rate = lambda X: (sum(r["succ"] for r in X), sum(r["n"] for r in X))
        md.append("| %s | %d | %d (%.0f %%) | %d/%d | %d/%d | %d/%d vs %d/%d |" % (t, vn, vo, 100 * vo / max(vn, 1), sum(r["succ"] > 0 for r in vs), len(vs),
                  sum(r["succ"] > 0 for r in nv), len(nv), *rate(vs), *rate(nv)))
    (DOC / "results_validation.md").write_text("\n".join(md) + "\n")
    print("runs", len(rows), "->", DOC)


if __name__ == "__main__":
    main()
