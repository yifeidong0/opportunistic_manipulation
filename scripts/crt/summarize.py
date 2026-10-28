"""Collect every CRT run into Markdown tables (included by docs/crt/REPORT.md) and results/crt/summary.json.
Runs: results/crt/runs/<task>/<student>/<arm>_s<seed>/.
  python scripts/crt/summarize.py

Success (primary) = goal reached, no explosion / fall and no sustained contact force above the limit (v2 heldout.json
"success"; v1 files: "success" and fail != "unsafe_force"); goal success (secondary) = goal reached with any force.
Arm comparison per task: on the matched (student, seed) cells in which every arm of the table has a plan (headline), and
intention-to-treat over every run of the students that planned in at least one arm (a no-plan run = 0 / held-out starts).
The run is the unit of uncertainty (all held-out starts of a run execute one plan): two-stage cluster bootstrap (students
with replacement, then each drawn student's runs); arm - goal differences by the same bootstrap, paired over the matched cells.
"""
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
RUNS = REPO / "results" / "crt" / "runs"; DOC = REPO / "docs" / "crt"
ARMS = ["goal", "roles", "subgoals", "traj", "all"]
ARM_NAME = dict(goal="goal only", roles="+ teacher roles", subgoals="+ teacher subgoals", traj="+ teacher trajectory (soft)", all="+ roles, subgoals, trajectory",
                constraints="+ teacher constraints (C)", wrench="+ teacher wrench (C)", transitions="+ teacher transitions (C)", physics="+ physics teacher (C)")
TASKS = ["box_tip", "box_flip", "box_turn_air", "tile_slot", "plate_flip", "bar_insert", "ball_stairs"]
HELDOUT = 12                    # plan.py --heldout: denominator of a no-plan run when no planned run of the task shows it
NBOOT = 4000


def load():
    from bdex.crt.student import STUDENTS
    rows = []
    for h in sorted(RUNS.glob("*/*/*/heldout.json")):
        run = h.parent; m = re.match(r"(\w+?)_s(\d+)(_\w+)?$", run.name)
        if not m or m.group(3):
            continue
        hj = json.loads(h.read_text()); s = hj["summary"]; H = hj.get("rollouts", [])
        bj = json.loads((run / "best.json").read_text()) if (run / "best.json").exists() else {}
        sj = json.loads((run / "search.json").read_text()) if (run / "search.json").exists() else {}
        vj = json.loads((run / "validation.json").read_text()) if (run / "validation.json").exists() else []
        arm, n, note = m.group(1), s.get("n", 0), s.get("note", "")
        # format: v2 files carry goal_success / cem counts; v1 "success" ignored the sustained-force flag
        v2 = "n_goal_success" in s or "cem_rollouts_to_first_success" in s or any("goal_success" in x for x in H) or "follow" in sj
        fmt = "v2" if v2 else ("v1" if n else "?")          # a no-plan run without new keys cannot be dated
        if v2:
            succ = s.get("n_success", sum(bool(x["success"]) for x in H)); gsucc = s.get("n_goal_success", sum(bool(x.get("goal_success", x["success"])) for x in H))
        else:
            gsucc = s.get("n_success", 0); succ = sum(1 for x in H if x["success"] and x.get("fail") != "unsafe_force")
        first, nval = s.get("rollouts_to_first_success"), s.get("validation_rollouts")
        if "cem_rollouts_to_first_success" in s:
            first_cem = s["cem_rollouts_to_first_success"]
        else:                                                 # v1: first = validation rollouts + CEM index
            first_cem = first - nval if first is not None and nval is not None else None
        status = "planned" if n else ("no_teacher" if note.startswith("no valid teacher") else "no_plan")
        fol = sj.get("follow")
        if fol is None and arm in ("traj", "all") and status != "no_teacher" and sj:
            fol = dict(kept="follow" in sj.get("candidates", []), inferred=True)     # v1: kept = among the candidates
        acts = {(v["seq"], v["action"]) for v in vj}; acts_ok = {(v["seq"], v["action"]) for v in vj if v["validated"]}
        rows.append(dict(task=run.parts[-3], student=run.parts[-2], label=STUDENTS[run.parts[-2]]["label"], arm=arm, seed=int(m.group(2)), fmt=fmt,
                         status=status, n=n, n_cfg=n or s.get("n_heldout"), succ=succ, goal_succ=gsucc, rate=succ / n if n else 0.0, grate=gsucc / n if n else 0.0,
                         first=first, first_cem=first_cem, val_rollouts=nval, rollouts=s.get("rollouts_search"),
                         fix=s.get("fix_frac"), tfix=s.get("tfix_frac"), role_sim=s.get("role_sim"), ref_pos=s.get("ref_pos_cm"), ref_rot=s.get("ref_rot_deg"),
                         seq=bj.get("sequence", "none"), validated=bj.get("validated"), n_goal_seqs=sj.get("n_reaching_goal"), n_cand=len(sj.get("candidates", [])),
                         follow=fol, val_n=len(vj), val_ok=sum(v["validated"] for v in vj), act_n=len(acts), act_ok=len(acts_ok),
                         wall=hj.get("wall_clock_s", 0.0), note=note, nom_fail=bj.get("nominal", {}).get("fail", "")))
    for t in {r["task"] for r in rows}:                       # denominator of no-plan runs: the task's usual held-out count
        ns = Counter(r["n"] for r in rows if r["task"] == t and r["n"]); d = ns.most_common(1)[0][0] if ns else HELDOUT
        for r in rows:
            if r["task"] == t and not r["n_cfg"]:
                r["n_cfg"] = d
    return rows


# ---------------------------------------------------------------- run-level uncertainty
def boot_idx(students, seed=0):
    """Two-stage cluster bootstrap: per resample, draw students with replacement, then each drawn student's runs (seeds)
    with replacement. Returns NBOOT x (n_students * max runs) run indices and 0/1 weights (a drawn student keeps its run
    count). Student-to-student and seed-to-seed differences both count as noise; with one run per student this is the
    plain bootstrap over runs. (Stratifying by student instead drops the student differences: with 2 agreeing seeds per
    student, one student's gain gave a zero-width interval.)"""
    rng = np.random.default_rng(seed)
    order = list(dict.fromkeys(students)); runs = [np.flatnonzero(np.asarray(students) == s) for s in order]
    cnt = np.array([len(r) for r in runs]); m = cnt.max(); tab = np.zeros((len(order), m), int)
    for i, r in enumerate(runs):
        tab[i, :len(r)] = r
    S = rng.integers(0, len(order), (NBOOT, len(order)))                         # stage 1: students
    U = (rng.random((NBOOT, len(order), m)) * cnt[S][..., None]).astype(int)    # stage 2: runs of each drawn student
    return tab[S[..., None], U].reshape(NBOOT, -1), (np.arange(m) < cnt[S][..., None]).reshape(NBOOT, -1).astype(float)


def boot_rate(k, n, students):
    """95 % bootstrap interval (students, then their runs) of the pooled rate sum(k) / sum(n); None with fewer than 2 runs."""
    k, n = np.asarray(k, float), np.asarray(n, float)
    if len(k) < 2 or n.sum() == 0:
        return None
    I, w = boot_idx(students); return tuple(np.percentile((k[I] * w).sum(1) / np.maximum((n[I] * w).sum(1), 1), [2.5, 97.5]))


def boot_diff(ka, na, kg, ng, students):
    """Pooled rate difference (arm - goal) on matched cells and its 95 % paired bootstrap interval (cells resampled together)."""
    ka, na, kg, ng = (np.asarray(x, float) for x in (ka, na, kg, ng))
    d = ka.sum() / na.sum() - kg.sum() / ng.sum()
    if len(ka) < 2:
        return d, None
    I, w = boot_idx(students); b = (ka[I] * w).sum(1) / (na[I] * w).sum(1) - (kg[I] * w).sum(1) / (ng[I] * w).sum(1)
    return d, tuple(np.percentile(b, [2.5, 97.5]))


def fmt_rate(k, n, ci):
    return "%d/%d = %.2f" % (k, n, k / n) + (" [%.2f, %.2f]" % ci if ci else " (1 run)")


def fmt_search(P):
    """CEM search: runs (of the planned ones) whose search found a success, and the median CEM rollouts to it among them."""
    if not P:
        return "–"
    x = [r["first_cem"] for r in P if r["first_cem"] is not None]
    return "%d/%d" % (len(x), len(P)) + ((", median %g" % np.median(x)) if x else "")


# ---------------------------------------------------------------- matched set / intention-to-treat
def arms_of(R):
    """Arms of a task's comparison: every arm with a run that was not skipped for lack of a valid teacher."""
    return [a for a in ARMS if any(r["arm"] == a and r["status"] != "no_teacher" for r in R)]


def matched_cells(R, arms):
    """(student, seed) cells in which every arm of the comparison has a run with a plan (n > 0)."""
    have = {(r["student"], r["seed"], r["arm"]) for r in R if r["n"]}
    return sorted(c for c in {(r["student"], r["seed"]) for r in R} if all(c + (a,) in have for a in arms))


def matched_rows(R, cells, a):
    ix = {(r["student"], r["seed"]): r for r in R if r["arm"] == a}
    return [ix[c] for c in cells]


def itt_cells(R, arms):
    """Intention-to-treat cells: (student, seed) cells in which every arm of the comparison has a run (with or without a
    plan) and whose student has a plan in at least one arm; a seed run by one arm only (e.g. goal-only seeds) stays out."""
    planned = {r["student"] for r in R if r["n"]}
    have = {(r["student"], r["seed"], r["arm"]) for r in R if r["status"] != "no_teacher"}
    return sorted(c for c in {(r["student"], r["seed"]) for r in R} if c[0] in planned and all(c + (a,) in have for a in arms))


FIXTURE_WORDS = ("stop", "wall", "corner", "rails")


def demo_runs(rows, t):
    """Clips shown for task t: per student the best run (held-out success, then goal success with any force, then fewer CEM
    rollouts to the first search success); only runs that succeed on >= 3 of 12 held-out starts, and for a fixture student
    only if its fixture carries force."""
    best = {}
    for r in rows:
        if r["task"] != t or not r["n"]:
            continue
        k = (r["succ"], r["goal_succ"], -(r["first_cem"] if r["first_cem"] is not None else 10 ** 6), r["arm"] == "goal")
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
        md.append("*Which surface holds which role, as a share of the time with a hand / robot contact (computed from the simulation in the same way for teacher and students). Student columns: the runs selected for the clips below, in the same order.*")
    tg = REPO / "results" / "crt" / "media" / f"transfer_{t}.mp4"
    if tg.exists():                                         # one teacher -> every student of the task (scripts/crt/gallery.py)
        md.append("@video[%s](One teacher, every student of this task: top left the MANO teacher (one force arrow per body, coloured by role, and its role timeline); every other cell one student's best run from the nominal start — green bar: success without a force flag, red: failure and its measured cause; under each panel the student's role timeline and which surface holds the teacher's current role.)" % tg.relative_to(REPO))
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
            md.append("@video[%s](Teacher (left, aligned by object-motion progress) and student (right): %s, %s; plan %s; held-out success %d/%d without a sustained force flag (goal reached with any force: %d/%d)%s%s%s.)" % (
                v.relative_to(REPO), r["label"], ARM_NAME[r["arm"]], r["seq"], r["succ"], r["n"], r["goal_succ"], r["n"],
                (", the student's fixture carries force on %.0f %% of the frames" % (100 * r["fix"])) if r["fix"] else "",
                " (v1 run)" if r["fmt"] == "v1" else "",
                "; **this rollout pushes with a sustained force above the 80 N limit**" if r["nom_fail"] == "unsafe_force" else ""))
    return "\n\n".join(md) + "\n" if md else "*Clips pending.*\n"


def teachers_table():
    """One row per task: the oracle teacher's nominal outcome, robustness, duration, peak hand force, contact episodes."""
    import sys
    sys.path.insert(0, str(REPO / "scripts" / "crt"))
    from plan import teacher_info
    from bdex.crt.tasks import TASKS as TT
    md = ["| task | teacher program | nominal demonstration reaches the goal | robust success (8 noisy starts) | duration | peak force of one finger or the palm | contact episodes (object motion) | used as teacher |",
          "|---|---|---|---|---|---|---|---|"]
    valid = {}
    for t in TASKS:
        f = REPO / "results" / "crt" / "teachers" / t / "teacher.json"
        if not f.exists():
            md.append("| %s | %s | not built | – | – | – | – | no |" % (t, TT[t]["teacher"])); valid[t] = False; continue
        tj = json.loads(f.read_text()); ok = tj["eval"]["success"]; rob = tj.get("robust_success_8")
        try:
            types = " → ".join(teacher_info(t)["types"]) or "–"
        except Exception:
            types = "–"
        valid[t] = bool(ok)                         # one demonstration that reaches the goal; robustness reported
        md.append("| %s | %s | %s | %s | %.1f s | %.0f N | %s | %s |" % (t, tj["program"], "yes" if ok else "**no**", ("%.2f" % rob) if rob == rob else "–",
                  tj["duration_s"], tj["fmax_N"], types, "yes" if ok else "**no**"))
    (DOC / "results_teachers.md").write_text("\n".join(md) + "\n")
    return valid


def task_table(R):
    """Per-student table of one task: one cell per arm (all seeds pooled)."""
    studs = sorted({r["student"] for r in R}, key=lambda s: [r["label"] for r in R if r["student"] == s][0])
    md = ["| student | " + " | ".join(ARM_NAME[a] for a in ARMS) + " | plan of the best run | student-fixture contact (best run) | task-fixture contact (best run) | search: runs with a success, median CEM rollouts to it |",
          "|---|" + "---|" * len(ARMS) + "---|---|---|---|"]
    for st in studs:
        S = [r for r in R if r["student"] == st]; P = [r for r in S if r["n"]]
        cells = []
        for a in ARMS:
            A = [r for r in S if r["arm"] == a]; Ap = [r for r in A if r["n"]]
            npl = sum(r["status"] == "no_plan" for r in A)
            if not A:
                cells.append("–")
            elif not Ap:
                cells.append(("no sequence" if all(r["n_goal_seqs"] == 0 for r in A if r["status"] == "no_plan") else "no plan") if npl else "no valid teacher")
            else:
                cells.append("%d/%d (%d)" % (sum(r["succ"] for r in Ap), sum(r["n"] for r in Ap), sum(r["goal_succ"] for r in Ap)) + (" + %d no plan" % npl if npl else ""))
        if P:                                       # best run among the runs with a plan only
            b = max(P, key=lambda r: (r["rate"], r["grate"], -(r["first_cem"] if r["first_cem"] is not None else 1e9), r["arm"] == "goal"))
            plan = "%s (%s)" % (b["seq"], b["arm"])
            fx = ("%.0f %%" % (100 * b["fix"])) if b["fix"] is not None else "–"; tf = ("%.0f %%" % (100 * b["tfix"])) if b["tfix"] is not None else "–"
        else:
            nseq = any(r["status"] == "no_plan" and r["n_goal_seqs"] == 0 for r in S)
            plan = "; ".join(x for x in (("no goal sequence in the search" if nseq else "no candidate with LP-feasible contacts") if any(r["status"] == "no_plan" for r in S) else "",
                                         "no valid teacher (teacher arms)" if any(r["status"] == "no_teacher" for r in S) else "") if x); fx = tf = "–"
        md.append("| %s | %s | %s | %s | %s | %s |" % (S[0]["label"], " | ".join(cells), plan, fx, tf, fmt_search(P)))
    md.append("\n*Cells: held-out successes (goal reached, no explosion or fall, and no sustained contact force above the limit — robot 80 N or fixture 160 N averaged over 4 control steps) / held-out starts, pooled over seeds; in brackets: goal reached with any force. "
              "no sequence: the transition search (pivots, slides, carries for students that can grasp) found no sequence of resting states that reaches the goal; no plan: sequences exist, but none has LP-feasible robot contacts; no valid teacher: the arm was not run because the teacher demonstration does not reach the goal; –: not run. "
              "Best run: the highest success among the runs with a plan (arm in brackets). Fixture contact: share of the frames in which the student's own fixtures (stop, wall, rails) or the task's fixtures (platform, stairs, slots, receptacle) carry > 0.3 N. "
              "Search: CEM samples (validation rollouts not counted) until the first sample that reaches the goal from a noisier start during the search — not a held-out success; runs without one are counted, not dropped.*")
    if any(r["fmt"] == "v1" for r in R):
        md.append("\n*v1 runs (stopped after the code review): success = goal reached without the force flag recomputed from the rollouts; fixture contact counts all fixtures (task fixtures included), the task-fixture column is empty; the search success ignored the force flag.*")
    return md


def arms_tables(rows):
    """Headline: matched cells. Second table: every run (intention-to-treat, no-plan counts, search, teacher path)."""
    A_md = ["| task | information | matched runs | held-out success: pooled k/n = rate [run-level bootstrap 95 %] | minus goal only [paired bootstrap 95 %] | goal reached with any force | runs with any held-out success | role similarity to the teacher | DTW error to the teacher's object path |",
            "|---|---|---|---|---|---|---|---|---|"]
    B_md = ["| task | information | runs: with a plan / no plan / no valid teacher | intention-to-treat success (no plan = 0 / %d) [run-level bootstrap 95 %%] | intention-to-treat goal reached with any force | search: runs with a success, median CEM rollouts to it | validation rollouts (median per run) | teacher path kept as a candidate: runs; success kept vs not |" % HELDOUT,
            "|---|---|---|---|---|---|---|---|"]
    excl = []
    for t in TASKS:
        R = [r for r in rows if r["task"] == t]
        if not R:
            continue
        arms = arms_of(R); cells = matched_cells(R, arms); icells = itt_cells(R, arms)
        G = matched_rows(R, cells, "goal") if "goal" in arms else []
        allc = sorted({(r["student"], r["seed"]) for r in R if r["arm"] in arms})
        if len(cells) < len(allc):
            excl.append("%s: %d of %d (student, seed) cells left out (%s)" % (t, len(allc) - len(cells), len(allc), ", ".join(
                "%s s%d: plan in %s" % (s, sd, "/".join(a for a in arms if any(r["arm"] == a and r["n"] and r["student"] == s and r["seed"] == sd for r in R)) or "no arm")
                for s, sd in allc if (s, sd) not in cells)))
        for a in arms:
            M = matched_rows(R, cells, a)
            if M:
                k = sum(r["succ"] for r in M); n = sum(r["n"] for r in M); g = sum(r["goal_succ"] for r in M); st = [r["student"] for r in M]
                ci = boot_rate([r["succ"] for r in M], [r["n"] for r in M], st); gci = boot_rate([r["goal_succ"] for r in M], [r["n"] for r in M], st)
                if a != "goal" and G:
                    d, dci = boot_diff([r["succ"] for r in M], [r["n"] for r in M], [r["succ"] for r in G], [r["n"] for r in G], st)
                    dtxt = "%+.2f" % d + (" [%+.2f, %+.2f]" % dci if dci else " (1 run)")
                else:
                    dtxt = "–"
                rs = [r["role_sim"] for r in M if r["role_sim"] is not None]; rp = [r["ref_pos"] for r in M if r["ref_pos"] is not None]; rr = [r["ref_rot"] for r in M if r["ref_rot"] is not None]
                A_md.append("| %s | %s | %d | %s | %s | %s | %d/%d | %s | %s |" % (t, ARM_NAME[a], len(M), fmt_rate(k, n, ci), dtxt, fmt_rate(g, n, gci),
                            sum(r["succ"] > 0 for r in M), len(M), "%.2f" % np.mean(rs) if rs else "–", "%.1f cm / %.0f°" % (np.mean(rp), np.mean(rr)) if rp else "–"))
            else:
                A_md.append("| %s | %s | 0 | no cell in which every arm has a plan | – | – | – | – | – |" % (t, ARM_NAME[a]))
        for a in ARMS:
            Aa = [r for r in R if r["arm"] == a]
            if not Aa:
                continue
            P = [r for r in Aa if r["n"]]; npl = sum(r["status"] == "no_plan" for r in Aa); nt = sum(r["status"] == "no_teacher" for r in Aa)
            cnt = "%d / %d / %d" % (len(P), npl, nt)
            if a not in arms:
                B_md.append("| %s | %s | %s | not run: no valid teacher | – | – | – | – |" % (t, ARM_NAME[a], cnt)); continue
            I = matched_rows(R, icells, a)
            if I:
                nn = [r["n"] or r["n_cfg"] for r in I]; st = [r["student"] for r in I]
                itt = fmt_rate(sum(r["succ"] for r in I), sum(nn), boot_rate([r["succ"] for r in I], nn, st))
                gitt = fmt_rate(sum(r["goal_succ"] for r in I), sum(nn), boot_rate([r["goal_succ"] for r in I], nn, st))
            else:
                itt = gitt = "–"
            vr = [r["val_rollouts"] for r in P if r["val_rollouts"] is not None]
            F = [r for r in Aa if r["follow"] is not None]
            if a in ("traj", "all") and F:
                K = [r for r in F if r["follow"].get("kept")]; Kp = [r for r in K if r["n"]]; Np = [r for r in F if r["n"] and r not in K]
                sr = lambda X: "%d/%d" % (sum(r["succ"] for r in X), sum(r["n"] for r in X)) if X else "–"
                fol = "%d/%d; %s vs %s" % (len(K), len(F), sr(Kp), sr(Np)) + (" (v1: from the candidate list)" if any(r["follow"].get("inferred") for r in F) else "")
            else:
                fol = "–"
            B_md.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (t, ARM_NAME[a], cnt, itt, gitt, fmt_search(P), ("%g" % np.median(vr)) if vr else "–", fol))
    A_md.append("\n*Matched runs: per task, only the (student, seed) cells in which every arm of the comparison has a plan, so every arm is scored on the same students, seeds and held-out starts. "
                "Success: goal reached, no explosion or fall, and no sustained contact force above the limit; goal reached with any force is the secondary column. "
                "Intervals are computed over runs, not held-out starts (all starts of a run execute one plan): a two-stage cluster bootstrap (%d resamples: students with replacement, then each drawn student's runs, i.e. seeds, with replacement), so differences between students and between seeds both count as noise and a gain that comes from one or two students does not separate the arms; "
                "minus goal only: the same pooled difference with the matched cells resampled together (paired). An interval that contains 0 does not separate the arms. The traj and all arms also get the teacher's object path as one more candidate sequence.*" % NBOOT)
    if excl:
        A_md.append("\n*Left out of the matched set: " + "; ".join(excl) + ".*")
    B_md.append("\n*Every run. Intention-to-treat: every (student, seed) cell in which every arm of the comparison has a run, for the students that have a plan in at least one arm; a run without a plan counts as 0 successes out of the task's held-out starts (seeds run by one arm only are left out). "
                "Search: runs (of those with a plan) whose CEM found a sample that reaches the goal from a noisier start, and the median number of CEM samples to the first one among them; transition-validation rollouts are listed separately. "
                "Teacher path kept: in how many traj / all runs the teacher's object path ('follow') survived screening and was among the candidate sequences; held-out success of the runs with it vs without it. Where it was not kept, the arm differs from goal only by its soft cost terms and ranking.*")
    if any(r["fmt"] == "v1" for r in rows):
        A_md.append("\n*Runs in the v1 format (stopped after the code review) are included where present; the status line in section 1 gives the counts.*")
    return A_md, B_md


def validation_table(rows):
    md = ["| task | validation rollouts (one per step and contact candidate) that pass | steps with at least one passing contact | runs whose chosen plan was validated: success > 0 | not validated: success > 0 | pooled held-out success, validated vs not | same, only students with both kinds of runs |",
          "|---|---|---|---|---|---|---|"]
    for t in TASKS:
        R = [r for r in rows if r["task"] == t]; P = [r for r in R if r["n"]]
        if not P:
            continue
        vn = sum(r["val_n"] for r in R); vo = sum(r["val_ok"] for r in R); an = sum(r["act_n"] for r in R); ao = sum(r["act_ok"] for r in R)
        vs = [r for r in P if r["validated"]]; nv = [r for r in P if not r["validated"]]
        both = {r["student"] for r in vs} & {r["student"] for r in nv}
        rate = lambda X: "%d/%d (%d)" % (sum(r["succ"] for r in X), sum(r["n"] for r in X), sum(r["goal_succ"] for r in X)) if X else "–"
        md.append("| %s | %d/%d (%.0f %%) | %d/%d (%.0f %%) | %d/%d | %d/%d | %s vs %s | %s |" % (t, vo, vn, 100 * vo / max(vn, 1), ao, an, 100 * ao / max(an, 1),
                  sum(r["succ"] > 0 for r in vs), len(vs), sum(r["succ"] > 0 for r in nv), len(nv), rate(vs), rate(nv),
                  ("%s vs %s (%d students)" % (rate([r for r in vs if r["student"] in both]), rate([r for r in nv if r["student"] in both]), len(both))) if both else "–"))
    md.append("\n*A validation rollout runs one step of a candidate sequence with one candidate contact from its resting start; a step passes when any of its contacts passes. "
              "Arms of the same student often screen the same sequences, so the pooled counts repeat those checks. Success counts: held-out successes without the force flag (goal reached with any force in brackets). "
              "'Validated' is also a 3× prior when the CEM picks a sequence, so the last two columns are not an independent prediction test.*")
    return md


def status_md(rows, valid):
    """Generated status lines for section 1: what is on disk, in which format, and which teachers are used."""
    c = Counter(r["status"] for r in rows); f = Counter(r["fmt"] for r in rows if r["n"])
    tasks = [t for t in TASKS if any(r["task"] == t for r in rows)]
    md = ["*Generated by scripts/crt/summarize.py from the runs on disk.*", "",
          "- **Main-protocol runs on disk (k_seq 4, no tag; the k_seq 1, ablation, perturbation and tool-change runs are counted in 3.8–3.10 and Appendix A):** %d (%s): %d with a plan, %d without (no sequence with LP-feasible contacts), %d not run (no valid teacher). Runs with a plan by format: %d v2, %d v1 (stopped after the code review)." % (
              len(rows), ", ".join(tasks) or "none", c["planned"], c["no_plan"], c["no_teacher"], f["v2"], f["v1"]),
          "- **Teachers:** reach the goal and are used — %s; do not reach it, students run goal-only — %s (3.2, 3.11)." % (
              ", ".join(t for t in TASKS if valid.get(t)) or "none", ", ".join(t for t in TASKS if not valid.get(t)) or "none")]
    if f["v2"] and f["v1"]:
        md.append("- **The tables mix v1 and v2 runs; v1 numbers are not comparable with v2 (caveats).**")
    elif f["v1"] and not f["v2"]:
        md.append("- **Every table below shows v1 runs** (stopped after the code review); they are kept for reference only and support no claim.")
    return md


def main():
    rows = load(); DOC.mkdir(parents=True, exist_ok=True)
    valid = teachers_table()
    (REPO / "results" / "crt" / "summary.json").write_text(json.dumps(rows, indent=1, default=float))
    (DOC / "status.md").write_text("\n".join(status_md(rows, valid)) + "\n")
    for t in TASKS:
        R = [r for r in rows if r["task"] == t]
        (DOC / f"results_{t}.md").write_text("\n".join(task_table(R)) + "\n" if R else "*Runs pending.*\n")
    for t in TASKS:
        (DOC / f"videos_{t}.md").write_text(videos_md(rows, t))
    json.dump({t: [dict(student=r["student"], arm=r["arm"], seed=r["seed"]) for r in demo_runs(rows, t)] for t in TASKS},
              open(REPO / "results" / "crt" / "demo_runs.json", "w"), indent=1)
    A_md, B_md = arms_tables(rows)
    (DOC / "results_arms.md").write_text("\n".join(A_md) + "\n\n**Every run: intention-to-treat, runs without a plan, search effort**\n\n" + "\n".join(B_md) + "\n")
    (DOC / "results_validation.md").write_text("\n".join(validation_table(rows)) + "\n")
    print("runs", len(rows), "->", DOC)


if __name__ == "__main__":
    main()
