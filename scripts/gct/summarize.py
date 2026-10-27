"""Collect every GCT run into tables (Markdown fragments included by docs/gct/REPORT.md) and results/gct/summary.json.
Run directories: results/gct/runs/<teacher>/<student>/<arm>_s<seed>[_<tag>]; tag "fc" = force-regulated pushes, no tag = fixed depth.
  python scripts/gct/summarize.py
"""
import json
import re
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
RUNS = REPO / "results/gct/runs"; DOC = REPO / "docs/gct"; MEDIA = REPO / "results/gct/media"
TEACHERS = ["cube_tumble", "ball_spin", "cyl_lift", "bowl_tilt"]
TNAME = dict(cube_tumble="cube tumble (DexCanvas 9611)", ball_spin="ball 360° spin (human video)", cyl_lift="cylinder pick-swing-place (DexCanvas 82452)",
             bowl_tilt="bowl drag and rim tilt (DexCanvas 94789)")
ARMS = ["goal", "V", "VM", "VMW"]
ARM_NAME = dict(goal="goal only", V="teacher V", VM="teacher V + M", VMW="teacher V + M + W")
ABL = ("jaw_table", "push_table", "push_wall")
FIXTURE_STUDENTS = ("wall", "corner", "stop")


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def sign_p(b, w):
    from scipy.stats import binomtest
    return binomtest(b, b + w).pvalue if b + w else 1.0


def load():
    rows = []
    for h in sorted(RUNS.glob("*/*/*/heldout.json")):
        run = h.parent; m = re.match(r"(\w+?)_s(\d+)(?:_(\w+))?$", run.name)
        if not m or (run / "best.json").exists() is False:
            continue
        hj = json.loads(h.read_text()); bj = json.loads((run / "best.json").read_text()); H = hj["rollouts"]
        cem = json.loads((run / "cem.json").read_text()) if (run / "cem.json").exists() else {}
        fx = None
        if (run / "best_trace.npz").exists():
            z = np.load(run / "best_trace.npz"); fx = int((np.linalg.norm(z["W_fixture"][:, :3], axis=1) > 0.5).sum())
        rows.append(dict(teacher=run.parts[-3], student=run.parts[-2], arm=m.group(1), seed=int(m.group(2)), tag=m.group(3) or "",
                         robust="robust" in cem, run=str(run.relative_to(REPO)), name=run.name, kinds=bj["kinds"], label=bj["student"]["label"],
                         n=len(H), succ=int(sum(r["success"] for r in H)),
                         strict=int(sum(r["success"] and r["max_pos_cm"] <= 5.0 and r["max_rot_deg"] <= 30.0 for r in H)),
                         maxrot=float(np.mean([r["max_rot_deg"] for r in H])), maxpos=float(np.mean([r["max_pos_cm"] for r in H])),
                         V=float(np.mean([r["V_score"] for r in H])), M=float(np.mean([r["M_score"] for r in H])), W=float(np.mean([r["W_score"] for r in H])),
                         pos=float(np.mean([r["pos_err_cm"] for r in H])), rot=float(np.mean([r["rot_err_deg"] for r in H])),
                         fpos=float(np.mean([r["final_pos_cm"] for r in H])), frot=float(np.mean([r["final_rot_deg"] for r in H])),
                         fails=sum(r["fail"] in ("explosion", "fell", "unsafe_force") for r in H), fixture_frames=fx, theta=bj["theta_deg"],
                         wall=hj.get("wall_clock_s", 0.0)))
    return rows


def plan_str(k):
    out = []
    for x in k:
        y = {"none": "wait", "push": "push", "grasp": "grasp"}[x]
        if not (out and out[-1] == y == "wait"):
            out.append(y)
    while out and out[0] == "wait":
        out.pop(0)
    while out and out[-1] == "wait":
        out.pop()
    return " → ".join(out) or "wait"


VARIANT_NAME = {"": "fixed depth", "fc": "force-regulated", "rc": "contact recovery", "fl": "force, long budget", "v2": "non-prehensile, fitted walls",
                "v3": "non-prehensile, table + walls", "v4": "non-prehensile, merged segments", "v5": "non-prehensile, in place", "v6": "non-prehensile, whole-motion cost",
                "v7": "non-prehensile, physics contact probe", "v8": "non-prehensile, probe + strict cost",
                "v9": "YCB tool, probe + strict cost + slide-under", "v10": "non-prehensile, probe hybrids + strict cost", "v11": "YCB tool, probe hybrids + strict cost + slide-under",
                "p": "probe hybrids + strict cost"}
NONPREHENSILE_FIRST = ("cyl_lift", "bowl_tilt")


def demo_selection(rows, t, media=None, need_clip=True):
    """Students shown in the demo for teacher t: per student the best plan (strict, then mean-error successes, then V score) among
    V + M seed-0 plans that have a rendered clip; only plans that follow the whole motion (>= 3/12 strict) and, for fixture
    students, touch their fixture; for the cylinder
    and the bowl, grasping plans are left out when at least two non-prehensile plans work."""
    media = media or MEDIA
    best = {}
    for r in rows:
        # V + M seed 0 is the main table; a plan of another arm / seed (V, V + M + W, seed 1) replaces it only with more strict successes
        if r["teacher"] != t or r["arm"] not in ("V", "VM", "VMW"):
            continue
        if need_clip and not (media / f"{t}__{r['student']}__{r['name']}_student.mp4").exists():
            continue
        k = r["student"]; main = r["arm"] == "VM" and r["seed"] == 0
        key = (r["strict"], main, r["succ"], r["V"])
        if k not in best or key > best[k][0]:
            best[k] = (key, r)
    best = {k: v[1] for k, v in best.items()}
    ok = [r for r in best.values() if r["strict"] >= 3]          # strict only (mean-error passes can skip the tilt); 1-2/12 is simulator noise (§3.9)
    # a wall / corner / stop strategy is shown only if its fixture carries force in the rollout (otherwise it is not that strategy)
    ok = [r for r in ok if not any(f in r["student"] for f in FIXTURE_STUDENTS) or (r["fixture_frames"] or 0) > 0]
    if t in NONPREHENSILE_FIRST:
        np_ok = [r for r in ok if "grasp" not in r["kinds"]]
        if len(np_ok) >= 2:
            ok = np_ok
    return sorted(ok, key=lambda r: (-r["strict"], -r["succ"], -r["V"]))


def get(rows, **kw):
    return [r for r in rows if all(r[k] == v for k, v in kw.items())]


def one(rows, **kw):
    R = get(rows, **kw)
    return R[0] if R else None


def fx_str(r):
    if not any(f in r["student"] for f in FIXTURE_STUDENTS):
        return "–"
    return "never touched" if not r["fixture_frames"] else "%d frames" % r["fixture_frames"]


def main():
    rows = load(); DOC.mkdir(parents=True, exist_ok=True)
    (REPO / "results/gct/summary.json").write_text(json.dumps(rows, indent=1, default=float))
    # ---------------- per teacher: every student, three execution variants (fixed depth, force-regulated, fixed depth + contact recovery)
    VAR = [("", "fixed depth"), ("fc", "force-regulated"), ("rc", "contact recovery"), ("fl", "force-regulated, long budget"), ("v2", "non-prehensile, fitted walls")]
    md = []
    for t in TEACHERS:
        studs = sorted({r["student"] for r in get(rows, teacher=t, arm="VM", seed=0)})
        if not studs:
            continue
        md.append(f"::: details All {len(studs)} student strategies for the {TNAME[t]} (teacher V + M, seed 0, 12 held-out starts per plan)")
        md.append("| student (effector, fixtures) | fixed depth | force-regulated | contact recovery | force, long budget | non-prehensile, fitted walls | best (any variant): strict success | V score | mean pose error | largest error | M agreement | W score | contact sequence (best) | fixture contact (best) |")
        md.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        lines = []
        for st in studs:
            V = {tag: one(rows, teacher=t, student=st, arm="VM", seed=0, tag=tag) for tag, _ in VAR}
            allv = [x for x in get(rows, teacher=t, student=st, arm="VM", seed=0)]
            r = max(allv, key=lambda x: (x["strict"], x["succ"], x["V"]))
            cell = lambda x: "%d/%d" % (x["succ"], x["n"]) if x else "–"
            lines.append((r["succ"] + r["V"], "| %s | %s | %s | %s | %s | %s | %d/%d | %.2f | %.1f cm, %.0f° | %.1f cm, %.0f° | %.0f %% | %.2f | %s | %s |" % (
                r["label"], cell(V[""]), cell(V["fc"]), cell(V["rc"]), cell(V["fl"]), cell(V["v2"]), r["strict"], r["n"], r["V"], r["pos"], r["rot"], r["maxpos"], r["maxrot"], 100 * r["M"], r["W"],
                plan_str(r["kinds"]), fx_str(r))))
        md += [l for _, l in sorted(lines, key=lambda x: -x[0])]
        md.append(":::"); md.append("")
    (DOC / "results_A.md").write_text("\n".join(md))
    # ---------------- headline
    md = ["| teacher | students planned | students tracking the teacher on ≥ 1 of 12 held-out starts (depth / force / recovery / force + long budget / non-prehensile fitted walls) | best student (variant, held-out success, mean pose error) | students with ≥ 6/12 (any variant) | students with ≥ 6/12 strict (max error ≤ 5 cm, 30°) |",
          "|---|---|---|---|---|---|"]
    for t in TEACHERS:
        R = {tag: get(rows, teacher=t, arm="VM", seed=0, tag=tag) for tag, _ in VAR}
        allr = sum(R.values(), [])
        if not allr:
            continue
        b = max(allr, key=lambda r: (r["succ"], r["V"]))
        best_per, best_strict = {}, {}
        for r in allr:
            best_per[r["student"]] = max(best_per.get(r["student"], 0), r["succ"]); best_strict[r["student"]] = max(best_strict.get(r["student"], 0), r["strict"])
        md.append("| %s | %d | %s | %s, %s (%d/%d, %.1f cm / %.0f°) | %d | %d |" % (
            TNAME[t], len(best_per), " / ".join(str(sum(r["succ"] > 0 for r in R[tag])) if R[tag] else "–" for tag, _ in VAR), b["label"],
            dict(VAR)[b["tag"]], b["succ"], b["n"], b["pos"], b["rot"], sum(v >= 6 for v in best_per.values()), sum(v >= 6 for v in best_strict.values())))
    (DOC / "results_headline.md").write_text("\n".join(md))
    # ---------------- execution variants, paired by teacher x student
    lines = []
    for tag, name in VAR[1:]:
        pairs = [(a, one(rows, teacher=a["teacher"], student=a["student"], arm="VM", seed=0, tag=tag)) for a in get(rows, arm="VM", seed=0, tag="") if a["robust"]]
        pairs = [(a, c) for a, c in pairs if c]
        if pairs:
            b = sum(c["succ"] > a["succ"] for a, c in pairs); w = sum(c["succ"] < a["succ"] for a, c in pairs)
            ka, kc, n = sum(a["succ"] for a, _ in pairs), sum(c["succ"] for _, c in pairs), sum(a["n"] for a, _ in pairs)
            lines.append("- %s vs fixed depth, %d paired plans (same teacher and student): held-out success %d/%d vs %d/%d; better on %d plans, worse on %d (sign test p = %.2g)." % (
                name, len(pairs), kc, n, ka, n, b, w, sign_p(b, w)))
    if lines:
        lines.append("- The contact-recovery and long-budget variants also ran with the 3× episode budget, so their comparison with fixed depth mixes the execution change with the budget change; only robust-selection fixed-depth plans are paired.")
    (DOC / "results_exec.md").write_text("\n".join(lines) + "\n" if lines else "Execution-variant comparison pending.\n")
    # ---------------- information ablation (force-regulated executor)
    md = ["| teacher | information given to the planner | plans | held-out success (pooled, Wilson 95 %) | strict success (max error ≤ 5 cm, 30°) | V score | mean pose error | largest pose error | M agreement | W score |", "|---|---|---|---|---|---|---|---|---|---|"]
    for t in TEACHERS:
        for arm in ARMS:
            R = [r for r in get(rows, teacher=t, arm=arm, tag="fl") if r["student"] in ABL]
            if not R:
                continue
            k = sum(r["succ"] for r in R); n = sum(r["n"] for r in R); lo, hi = wilson(k, n); ks = sum(r["strict"] for r in R)
            md.append("| %s | %s | %d | %d/%d = %.2f [%.2f, %.2f] | %d/%d | %.2f | %.1f cm, %.0f° | %.1f cm, %.0f° | %.0f %% | %.2f |" % (
                TNAME[t], ARM_NAME[arm], len(R), k, n, k / max(n, 1), lo, hi, ks, n, np.mean([r["V"] for r in R]), np.mean([r["pos"] for r in R]),
                np.mean([r["rot"] for r in R]), np.mean([r["maxpos"] for r in R]), np.mean([r["maxrot"] for r in R]), 100 * np.mean([r["M"] for r in R]), np.mean([r["W"] for r in R])))
    (DOC / "results_B.md").write_text("\n".join(md))
    lines = []
    for x, y in (("VM", "goal"), ("V", "goal"), ("VM", "V"), ("VMW", "VM")):
        P = []
        for r in get(rows, arm=x, tag="fl"):
            if r["student"] not in ABL:
                continue
            g = one(rows, teacher=r["teacher"], student=r["student"], seed=r["seed"], arm=y, tag="fl")
            if g:
                P.append((r, g))
        if P:
            b = sum(r["V"] > g["V"] for r, g in P); w = sum(r["V"] < g["V"] for r, g in P)
            bs = sum(r["succ"] > g["succ"] for r, g in P); ws = sum(r["succ"] < g["succ"] for r, g in P)
            bt = sum(r["strict"] > g["strict"] for r, g in P); wt = sum(r["strict"] < g["strict"] for r, g in P)
            lines.append("- %s vs %s, %d paired plans (same teacher, student, seed): higher V score in %d, lower in %d (sign test p = %.2g); more held-out successes in %d, fewer in %d (p = %.2g); more strict successes in %d, fewer in %d (p = %.2g)." % (
                ARM_NAME[x], ARM_NAME[y], len(P), b, w, sign_p(b, w), bs, ws, sign_p(bs, ws), bt, wt, sign_p(bt, wt)))
    # pooled strict successes: teachers whose path the goal does not imply (ball, cylinder, bowl) vs the cube
    from scipy.stats import fisher_exact
    pooled = []
    for group, ts in (("ball, cylinder and bowl (the goal pose does not imply the path)", ("ball_spin", "cyl_lift", "bowl_tilt")), ("cube tumble (the goal pose nearly fixes the path)", ("cube_tumble",))):
        cnt, plans = {}, {}
        for arm in ARMS:
            R = [r for r in rows if r["tag"] == "fl" and r["student"] in ABL and r["arm"] == arm and r["teacher"] in ts]
            cnt[arm] = (sum(r["strict"] for r in R), sum(r["n"] for r in R))
            plans[arm] = (sum(r["strict"] >= 6 for r in R), len(R))
        if all(cnt[a][1] for a in ARMS):
            def fe(a, b):
                return fisher_exact([[cnt[a][0], cnt[a][1] - cnt[a][0]], [cnt[b][0], cnt[b][1] - cnt[b][0]]])[1]
            pooled.append("- %s, strict successes pooled over students and seeds: goal only %d/%d, teacher V %d/%d, V + M %d/%d, V + M + W %d/%d "
                          "(Fisher exact: V vs goal p = %.2g, V + M vs V p = %.2g, V + M + W vs V + M p = %.2g)." % (
                              group, *cnt["goal"], *cnt["V"], *cnt["VM"], *cnt["VMW"], fe("V", "goal"), fe("VM", "V"), fe("VMW", "VM"))
                          + " Plans with ≥ 6/12 strict successes: goal only %d/%d, V %d/%d, V + M %d/%d, V + M + W %d/%d. Held-out starts of one plan are correlated, so the rollout-level p-values overstate the evidence; the plan counts are the conservative reading." % (
                              *plans["goal"], *plans["V"], *plans["VM"], *plans["VMW"]))
    lines = pooled + lines
    (DOC / "results_B_paired.md").write_text("\n".join(lines) + "\n" if lines else "Paired comparison pending.\n")
    # ---------------- ball: W from the video vs W found by the planner
    md = ["| ball student | wrench information | seeds | held-out success | V score | mean pose error | M agreement | W score |", "|---|---|---|---|---|---|---|---|"]
    for st in ABL:
        for arm in ("VM", "VMW"):
            R = [r for r in get(rows, teacher="ball_spin", student=st, arm=arm, tag="fl")]
            if not R:
                continue
            md.append("| %s | %s | %d | %d/%d | %.2f | %.1f cm, %.0f° | %.0f %% | %.2f |" % (
                R[0]["label"], "video estimate as a target (V + M + W)" if arm == "VMW" else "found by the planner (V + M)", len(R), sum(r["succ"] for r in R),
                sum(r["n"] for r in R), np.mean([r["V"] for r in R]), np.mean([r["pos"] for r in R]), np.mean([r["rot"] for r in R]),
                100 * np.mean([r["M"] for r in R]), np.mean([r["W"] for r in R])))
    (DOC / "results_ball_W.md").write_text("\n".join(md))
    # ---------------- videos per teacher
    md = []
    for t in TEACHERS:
        R = get(rows, teacher=t, arm="VM", seed=0)
        if not R:
            continue
        R = demo_selection(rows, t)
        md.append(f"#### {TNAME[t]}")
        g = MEDIA / f"grid_{t}.mp4"
        if g.exists():
            md.append(f"@video[results/gct/media/grid_{t}.mp4](Student strategies that reproduce the {TNAME[t]} (at least 3 of 12 held-out starts under the strict criterion — 1–2/12 is within simulator noise, §3.9 — and, for a wall, corner or stop student, measured fixture force; the best plan of any information arm and seed per student, the main V + M seed-0 plan unless another has more strict successes), one cell each with its best variant; students that failed are only in the table below. For the cylinder and the bowl, grasping students are left out when two non-prehensile students work. Top left is the teacher. Orange outline: the teacher's object pose at the aligned instant. Blue: student object path and robot force. Green: fixture force, drawn only when the fixture is touched.)")
        shown = 0
        for r in R:
            v = MEDIA / f"{t}__{r['student']}__{r['name']}.mp4"
            if not v.exists() or shown >= 3:
                continue
            fx = "" if fx_str(r) == "–" else (" The fixture is never touched." if fx_str(r) == "never touched" else " The fixture carries force on %d frames of this rollout." % r["fixture_frames"])
            cj = json.loads(v.with_suffix(".json").read_text()) if v.with_suffix(".json").exists() else {}
            shown_start = ("held-out start %d, re-simulated and strict in the render simulator" % cj["start"]) if cj.get("verified_strict") else "the plan's nominal start"
            md.append("@video[results/gct/media/%s__%s__%s.mp4](Teacher (left) and student (right): %s, %s, contact sequence %s; held-out success %d/%d (strict %d), mean pose error %.1f cm / %.0f°, M agreement %.0f %%, W score %.2f.%s The clip shows %s; the plots share the DTW-aligned time axis, the red line is the current frame.)" % (
                t, r["student"], r["name"], r["label"], VARIANT_NAME[r["tag"]] + ("" if r["tag"].startswith("v") else " executor"), plan_str(r["kinds"]), r["succ"], r["n"], r["strict"],
                r["pos"], r["rot"], 100 * r["M"], r["W"], fx.replace("this rollout", "the nominal rollout"), shown_start))
            shown += 1
        md.append("")
    (DOC / "results_videos.md").write_text("\n".join(md))
    puck_table(rows)
    print("runs", len(rows), "->", DOC)


def yaw_turn(run):
    """Unwrapped yaw change of the student object over the nominal rollout (deg)."""
    q = np.load(REPO / run / "best_trace.npz")["q"]; w, x, y, z = q.T
    yaw = np.unwrap(np.arctan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)))
    return float(np.degrees(yaw[-1] - yaw[0])), float(np.degrees(yaw.max() - yaw[0]))


def puck_table(rows):
    """Puck video teacher (in-hand turn, +380°): every student (V + M) and the information arms for the jaw and the closed-jaw push."""
    R = [r for r in rows if r["teacher"] == "puck_turn" and r["tag"] == "p" and r["seed"] == 0]
    if not R:
        return
    md = ["| student (effector, fixtures) | information | strict success | held-out success | puck turn, nominal rollout (end / largest) | largest rotation error (mean) | final rotation error (mean) | contact sequence | fixture contact |",
          "|---|---|---|---|---|---|---|---|---|"]
    order = {a: i for i, a in enumerate(ARMS)}
    for r in sorted(R, key=lambda r: (-r["strict"], r["student"], order[r["arm"]])):
        end, big = yaw_turn(r["run"])
        md.append("| %s | %s | **%d/%d** | %d/%d | %+.0f° / %+.0f° | %.0f° | %.0f° | %s | %s |" % (
            r["label"], ARM_NAME[r["arm"]], r["strict"], r["n"], r["succ"], r["n"], end, big, r["maxrot"], r["frot"], plan_str(r["kinds"]), fx_str(r)))
    (DOC / "results_puck.md").write_text("\n".join(md) + "\n")


if __name__ == "__main__":
    main()
