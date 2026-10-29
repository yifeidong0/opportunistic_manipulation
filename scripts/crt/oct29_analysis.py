"""oct29 analysis: every table of docs/oct29 from the runs on disk (intrinsic vs extrinsic dexterity, hypotheses H1-H5, the
design proposers and the boundary sweeps).

  python scripts/crt/oct29_analysis.py      -> docs/oct29/auto_*.md (Markdown and raw-HTML heat tables), results/crt/oct29/analysis.json

Success is always the v2 held-out success (goal at rest, no explosion / fall, no sustained force above 80 N) over the 12
held-out starts of a run (k/12); "goal" counts the goal reached at rest regardless of force. A missing cell = not run (yet).
"""

from __future__ import annotations

import glob
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from bdex.crt.design import EFF_NAMES, EFFECTORS
from bdex.crt.student import STUDENTS, TASK_STUDENTS
from bdex.crt.tasks import BALL_STEPS_CM, BOX_MUS, BOX_SCALES, PLATE_MM, TASKS
from bdex.gct.objects import REPO

N_SCREEN = 3
BOX_MUS_RUN = (0.1, 0.5)          # the μ_obj 1.0 column of the family was cut to fit the 12 h budget
RUNS = REPO / "results" / "crt" / "runs"; DOC = REPO / "docs" / "oct29"; OUT = REPO / "results" / "crt" / "oct29"
BASE = ["box_tip", "box_flip", "box_turn_air", "ball_stairs", "tile_slot", "bar_insert", "plate_flip"]
SHORT = dict(box_tip="box tip 90°", box_flip="box flip 180°", box_turn_air="box turn (in air)", ball_stairs="ball up stairs",
             tile_slot="tile slot to slot", bar_insert="bar upright in tube", plate_flip="plate flip")
RAMP = ["#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7", "#3987e5", "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281", "#0d366b"]
EFF_OF = {v: k for k, v in EFFECTORS.items()}


def jl(p):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def held(task, student, run):
    d = jl(RUNS / task / student / run / "heldout.json")
    if d is None:
        return None
    s = d["summary"]
    return dict(k=int(s.get("n_success", 0) or 0), n=int(s.get("n", 0) or 0), goal=int(s.get("n_goal_success", 0) or 0),
                note=s.get("note"), fix=s.get("fix_frac"), total_s=(s.get("stage_s") or {}).get("total"), rollouts=(s.get("stage_rollouts") or {}).get("total"))


def screen(task, student, run="goal_s0_screen"):
    return jl(RUNS / task / student / run / "screen.json")


def kn(r, goal=False):
    if r is None:
        return "–"
    if r["n"] == 0:
        return "no plan"
    return "%d/%d" % (r["goal"] if goal else r["k"], r["n"])


def heat(rows, cols, cell, caption="", corner=""):
    """Raw-HTML heat table: cell(r, c) -> None or (k, n, title); fill from k/n on the blue ramp, the number always printed."""
    h = ['<div class="tbl heat"><table>', "<thead><tr><th>%s</th>%s</tr></thead><tbody>" % (corner, "".join("<th>%s</th>" % c for c in cols))]
    for rl, r in rows:
        tds = []
        for cl, c in cols_keys(cols):
            v = cell(r, c)
            if v is None:
                tds.append('<td class="v">–</td>'); continue
            k, n, title = v
            if n == 0:
                tds.append('<td class="v" title="%s">no plan</td>' % title); continue
            f = k / n; i = int(round(f * (len(RAMP) - 1)))
            col = RAMP[i] if k > 0 else "transparent"
            tds.append('<td class="v%s" style="background:%s" title="%s">%d/%d</td>' % (" dk" if i >= 7 else (" f" if k > 0 else ""), col, title, k, n))
        h.append('<tr><td class="k">%s</td>%s</tr>' % (rl, "".join(tds)))
    h.append("</tbody>%s</table></div>" % ("<caption>%s</caption>" % caption if caption else ""))
    md = ["| %s | %s |" % (corner.replace("\\", "/") or " ", " | ".join(cols)), "|---|" + "---|" * len(cols)]
    for rl, r in rows:
        vals = []
        for c in cols:
            v = cell(r, c)
            vals.append("–" if v is None else ("no plan" if v[1] == 0 else "%d/%d" % (v[0], v[1])))
        md.append("| %s | %s |" % (rl, " | ".join(vals)))
    flat = "\n".join(md) + ("\n\n*%s*" % caption if caption else "")
    return "<!--raw-->\n" + "\n".join(h) + "\n<!--/raw-->\n<!--flat-->\n" + flat + "\n<!--/flat-->\n"


def cols_keys(cols):
    return [(c, c) for c in cols]


# ------------------------------------------------------------------------------------------------ hand students (v2 / v3)

def hand_table():
    rows, out = [], {}
    for t in BASE:
        for s in TASK_STUDENTS[t]:
            v2, v3 = held(t, s, "goal_s0"), held(t, s, "goal_s0_v3")
            out["%s|%s" % (t, s)] = dict(v2=v2, v3=v3)
            rows.append("| %s | %s | %s | %s |" % (SHORT[t], STUDENTS[s]["label"], kn(v2), kn(v3)))
    md = ["| task | hand-made student | oct28 planner (v2) | oct29 planner (v3) |", "|---|---|---|---|"] + rows
    return out, "\n".join(md) + "\n"


# ------------------------------------------------------------------------------------------------ designs

def design_rows():
    """Every design screened or planned: task, proposer, effector, fixtures, screen, full-run result."""
    out = []
    for t in BASE:
        for f in sorted((REPO / "results" / "crt" / "design" / t).glob("*.json")):
            if f.stem.startswith("grid_") or int(f.stem.rsplit("_", 1)[1]) >= N_SCREEN:   # placement grid (not a proposer); equal budget: the first N_SCREEN
                continue
            d = json.loads(f.read_text()); sid = "d_" + f.stem
            sc = screen(t, sid); fu = held(t, sid, "goal_s0")
            out.append(dict(task=t, id=f.stem, proposer=d["proposer"], effector=d["effector_id"], fixtures=[x["type"] for x in d["fixtures"]],
                            rationale=d.get("rationale", ""), notes=d.get("notes", []), screen=None if sc is None else sc["score"],
                            validated=None if sc is None else any(sc["validated"]), n_feasible=None if sc is None else sc["n_feasible"],
                            full=fu, design=d))
        for s in TASK_STUDENTS[t]:                     # hand-made students (full runs: planner v3 where re-run, else oct28 v2)
            sc = screen(t, s); st = STUDENTS[s]
            out.append(dict(task=t, id=s, proposer="hand", effector=EFF_OF.get(st["effector"]), fixtures=st["fixtures"], rationale=st["label"], notes=[],
                            screen=None if sc is None else sc["score"], validated=None if sc is None else any(sc["validated"]),
                            n_feasible=None if sc is None else sc["n_feasible"], full=held(t, s, "goal_s0_v3") or held(t, s, "goal_s0"), design=None))
    return out


BASE_PROPS = ["hand", "roles", "random", "llm_geom_q3", "llm_named_q3", "llm_geom_q25", "llm_named_q25"]
YCB_PROPS = ["random", "llm_named_q25", "randomy", "llm_geom_q25y", "llm_named_q25y", "llm_geom_q3y", "llm_named_q3y"]


def design_tables(D, props=BASE_PROPS):
    props = [p for p in props if any(r["proposer"] == p for r in D)]
    md = ["| proposer | designs | screened | LP-feasible | fully validated | planned in full | best held-out per task (" + ", ".join(SHORT[t] for t in BASE) + ") | tasks with ≥ 6/12 |",
          "|---|---|---|---|---|---|---|---|"]
    summ = {}
    for p in props:
        R = [r for r in D if r["proposer"] == p]; sc = [r for r in R if r["screen"] is not None]
        best = []
        for t in BASE:
            ks = [r["full"]["k"] for r in R if r["task"] == t and r["full"] and r["full"]["n"]]
            best.append(max(ks) if ks else None)
        summ[p] = dict(n=len(R), screened=len(sc), feasible=sum(r["screen"] > -0.5 for r in sc), validated=sum(bool(r["validated"]) for r in sc),
                       full=sum(r["full"] is not None for r in R), best=best, solved=sum(b is not None and b >= 6 for b in best))
        s = summ[p]
        md.append("| %s | %d | %d | %d | %d | %d | %s | %d |" % (p, s["n"], s["screened"], s["feasible"], s["validated"], s["full"],
                                                            " · ".join("–" if b is None else "%d" % b for b in best), s["solved"]))
    # effector choices
    effs = [e for e in EFFECTORS if any(r["effector"] == e for r in D if r["proposer"] in props)]
    md2 = ["| proposer | " + " | ".join("%s %s" % (e, EFF_NAMES[e]) for e in effs) + " | fixtures per design | stop / wall / rail_pair |", "|---|" + "---|" * (len(effs) + 2)]
    for p in props:
        R = [r for r in D if r["proposer"] == p]
        if not R:
            continue
        ce = Counter(r["effector"] for r in R); cf = Counter(x for r in R for x in r["fixtures"])
        md2.append("| %s | %s | %.2f | %s |" % (p, " | ".join(str(ce.get(e, 0)) for e in effs), np.mean([len(r["fixtures"]) for r in R]),
                                               " / ".join(str(sum(v for k, v in cf.items() if k.startswith(x))) for x in ("stop", "wall", "rail"))))
    return summ, "\n".join(md) + "\n", "\n".join(md2) + "\n"


def design_heat(D, props=BASE_PROPS):
    props = [p for p in props if any(r["proposer"] == p for r in D)]

    def cell(t, p):
        R = [r for r in D if r["task"] == t and r["proposer"] == p and r["full"] is not None and r["full"]["n"]]
        if not R:
            R0 = [r for r in D if r["task"] == t and r["proposer"] == p and r["full"] is not None]
            return (0, 0, "no plan") if R0 else None
        b = max(R, key=lambda r: (r["full"]["k"], r["full"]["goal"]))
        return (b["full"]["k"], b["full"]["n"], "%s: %s + %s" % (b["id"], b["effector"], ", ".join(b["fixtures"]) or "no fixture"))
    return heat([(SHORT[t], t) for t in BASE], props, cell, "Best held-out success (k/12) among each proposer's fully planned designs (hand: the "
                "best hand-made student, planner v3 where re-run). Hover a cell for the design.", "task \\ proposer")


def design_detail(D):
    md = ["| task | design | proposer | effector | fixtures | screen score | held-out | rationale (proposer's) |", "|---|---|---|---|---|---|---|---|"]
    for r in sorted([r for r in D if r["full"] is not None and r["proposer"] != "hand"], key=lambda r: (BASE.index(r["task"]), -(r["full"]["k"] if r["full"]["n"] else -1))):
        fx = "; ".join("%s h %.0f mm, gap %.0f mm, side %s" % (x["type"], 1000 * x["height"], 1000 * x["offset"], _side(x["anchor"])) for x in r["design"]["fixtures"]) or "none"
        md.append("| %s | %s | %s | %s | %s | %.2f | %s | %s |" % (SHORT[r["task"]], r["id"], r["proposer"], "%s (%s)" % (r["effector"], EFF_NAMES[r["effector"]]), fx,
                                                             r["screen"] if r["screen"] is not None else float("nan"), kn(r["full"]), r["rationale"].replace("|", "/")[:160]))
    return "\n".join(md) + "\n"


def _side(a):
    k = int(np.argmax(np.abs(a)))
    return {(0, 1): "far", (0, -1): "near", (1, 1): "left", (1, -1): "right"}[(k, 1 if a[k] > 0 else -1)]


def screen_calibration(D):
    """Does the screen score predict the full-run outcome? Designs with both."""
    R = [r for r in D if r["screen"] is not None and r["full"] is not None and r["full"]["n"]]
    rows = []
    for lo, hi, lab in ((-2, -0.25, "no feasible sequence (score < 0)"), (-0.25, 1.95, "feasible, no fully validated sequence"), (1.95, 9, "a fully validated sequence")):
        S = [r for r in R if lo <= r["screen"] < hi]
        if S:
            rows.append("| %s | %d | %.2f | %d |" % (lab, len(S), np.mean([r["full"]["k"] / r["full"]["n"] for r in S]), sum(r["full"]["k"] >= 6 for r in S)))
    return "| screen outcome | designs planned in full | mean held-out success | with ≥ 6/12 |\n|---|---|---|---|\n" + "\n".join(rows) + "\n"


def llm_validity():
    md = ["| model | variant | task | parsed (outer JSON / items recovered) | valid / proposed | numbers repaired | thinking cut | gen. time (s) | tokens |", "|---|---|---|---|---|---|---|---|---|"]
    tot = {}
    for tag in ("q3", "q25"):
        V = jl(REPO / "results" / "crt" / "design" / ("llm_validity_%s.json" % tag))
        if not V:
            continue
        for k, v in V.items():
            t, arm = k.split("|")
            md.append("| %s | %s | %s | %s | %d/%d | %d | %s | %s | %s |" % (v.get("model", tag), arm.split("_")[1], SHORT[t], "no" if not v["parsed"] else ("items recovered" if v.get("recovered") else "yes"),
                                                                    v["valid"], v["n"], v["repaired"], {True: "yes", False: "no"}.get(v.get("forced"), "–"), v.get("gen_s"), v.get("tokens")))
            T = tot.setdefault(arm, dict(valid=0, n=0, parsed=0, prompts=0)); T["valid"] += v["valid"]; T["n"] += v["n"]; T["parsed"] += v["parsed"]; T["prompts"] += 1
    return tot, "\n".join(md) + "\n"


# ------------------------------------------------------------------------------------------------ boundary sweeps

def boundary():
    out = {}
    sts = ["jaw_table", "push_table", "push_stop", "spatula_table"]
    lab = dict(jaw_table="gripper (grasp + push)", push_table="gripper, push only", push_stop="push + stop", spatula_table="spatula",
               push_rails="push + rails", rod_rails="rod + rails")
    md = []
    for st in sts:
        def cell(s, m, st=st):                         # pooled over the seeds on disk (0: goal_s0; 1-2: goal_s<k>_v3)
            t = "box_tip__s%03d_m%02d" % (round(100 * s), round(10 * m)); src = t
            R = [held(t, st, "goal_s0"), held(t, st, "goal_s1_v3"), held(t, st, "goal_s2_v3")]
            if R[0] is None and abs(s - 1.0) < 1e-9 and abs(m - 0.5) < 1e-9:      # = the benchmark box_tip: its runs
                src = "box_tip"; R = [held("box_tip", st, "goal_s0_v3") or held("box_tip", st, "goal_s0"), held("box_tip", st, "goal_s1_v3"), held("box_tip", st, "goal_s2_v3")]
            ok = [r for r in R if r is not None]
            out["%s|%s" % (t, st)] = R[0]
            out["%s|%s|seeds" % (t, st)] = [None if r is None else r["k"] for r in R]
            if not ok:
                return None
            k = sum(r["k"] for r in ok); n = sum(max(r["n"], 12) if r["n"] else 0 for r in ok)
            if n == 0:
                return (0, 0, "%s, %s: no plan" % (src, st))
            return (k, n, "%s, %s: per seed %s" % (src, st, " / ".join("-" if r is None else ("no plan" if r["n"] == 0 else "%d" % r["k"]) for r in R)))
        md.append("**%s** (pooled over the seeds run: 3 seeds per cell = n 36; hover for the per-seed counts)\n\n" % lab[st] + heat([("box ×%.2f (%.1f × %.1f × %.1f cm)" % (s, 13 * s, 9.5 * s, 8.5 * s), s) for s in BOX_SCALES],
                                                   ["μ_obj %.1f (pair %.2f)" % (m, 0.5 * (m + 0.5)) for m in BOX_MUS_RUN], lambda s, c, cell=cell: cell(s, float(c.split()[1])),
                                                   corner="box size \\ friction"))
    ball_st = ["push_table", "push_rails", "rod_rails"]

    def bcell(st, h):
        t = "ball_stairs__h%02d" % round(10 * float(h.split()[0])); r = held(t, st, "goal_s0"); out["%s|%s" % (t, st)] = r
        return None if r is None else (r["k"], r["n"], "%s, %s: goal reached (any force) %d" % (t, st, r["goal"]))
    md.append("**ball up two steps (28 cm ball)**\n\n" + heat([(lab[s], s) for s in ball_st], ["%g cm steps" % h for h in BALL_STEPS_CM], bcell, corner="student \\ step height"))
    pl_st = ["jaw_table", "push_table", "push_stop", "spatula_table"]

    def pcell(st, c):
        t = "plate_flip__t%02d" % int(c.split()[0]); r = held(t, st, "goal_s0"); out["%s|%s" % (t, st)] = r
        return None if r is None else (r["k"], r["n"], "%s, %s: goal reached (any force) %d" % (t, st, r["goal"]))
    md.append("**plate flip on a platform (20 × 15 cm plate)**\n\n" + heat([(lab[s], s) for s in pl_st], ["%d mm" % t for t in PLATE_MM], pcell, corner="student \\ thickness"))
    return out, "\n".join(md)


# ------------------------------------------------------------------------------------------------ H1, H2, H3, H4, H5

SHARED = ("friction_x0.6", "friction_x1.4", "mass_x0.7", "mass_x1.3", "noise_x2")       # perturbations applied to teacher and students


def h1():
    """Teacher vs student robustness under the same perturbations (fixed plans; teacher 12 starts, students 8 (oct28) or 12):
    the mean success rate over SHARED (the contact-offset perturbations have no hand counterpart)."""
    md = ["| task | teacher (MANO hand) nominal | teacher robustness | students' robustness (goal arm, nominal ≥ 75 %): mean [min, max] (n plans) | most robust student |", "|---|---|---|---|---|"]
    out = {}
    for t in BASE:
        tp = jl(REPO / "results" / "crt" / "teacher_perturb" / (t + ".json"))
        S = []
        for f in glob.glob(str(RUNS / t / "*" / "goal_s0" / "perturb.json")):
            d = jl(f)
            P = (d or {}).get("perturbations", {})
            if d and d.get("robustness") is not None and P.get("none", {}).get("k", 0) >= 0.75 * P.get("none", {}).get("n", 8):
                S.append((float(np.mean([P[n]["k"] / P[n]["n"] for n in SHARED if n in P])), f.split("/")[-3]))   # the teacher's perturbations only
        out[t] = dict(teacher=None if tp is None else tp["robustness"], teacher_nom=None if tp is None else tp["perturbations"]["none"]["k"], students=S)
        md.append("| %s | %s | %s | %s | %s |" % (SHORT[t], "–" if tp is None else "%d/12" % tp["perturbations"]["none"]["k"], "–" if tp is None else "%.2f" % tp["robustness"],
                                                   "%.2f [%.2f, %.2f] (%d)" % (np.mean([s for s, _ in S]), min(s for s, _ in S), max(s for s, _ in S), len(S)) if S else "no student with a nominal plan",
                                                   "%s %.2f" % (max(S)[1], max(S)[0]) if S else "–"))
    det = ["| task | perturbation | teacher | " + "students (goal arm)", "|---|---|---|---|"]
    for t in BASE:
        tp = jl(REPO / "results" / "crt" / "teacher_perturb" / (t + ".json"))
        if tp is None:
            continue
        for n, P in tp["perturbations"].items():
            ss = []
            for f in sorted(glob.glob(str(RUNS / t / "*" / "goal_s0" / "perturb.json"))):
                d = jl(f)
                if d and n in d["perturbations"]:
                    ss.append("%s %d/%d" % (f.split("/")[-3], d["perturbations"][n]["k"], d["perturbations"][n]["n"]))
            det.append("| %s | %s | %d/%d | %s |" % (SHORT[t], n, P["k"], P["n"], ", ".join(ss) or "–"))
    return out, "\n".join(md) + "\n", "\n".join(det) + "\n"


def h2():
    cfg = {"box_flip": ["push_stops", "push_stop", "spatula_table", "hook_table"], "box_tip": ["push_stop", "spatula_table", "hook_table"],
           "box_turn_air": ["push_stop"], "bar_insert": ["jaw_table"]}
    rows, out = [], {}

    def cell(r, d):
        t, s = r.split("|"); run = {"1": "goal_s0_d1", "2": "goal_s0_d2", "3": "goal_s0_v3"}[d[0]]
        x = held(t, s, run) or (held(t, s, "goal_s0") if d[0] == "3" else None)    # depth 3: v3 re-run, else oct28 (no fixture: same planner)
        out["%s|%s" % (r, d)] = x
        return None if x is None else (x["k"], x["n"], "%s %s depth %s" % (t, s, d[0]))
    for t, ss in cfg.items():
        for s in ss:
            rows.append(("%s — %s" % (SHORT[t], STUDENTS[s]["label"]), "%s|%s" % (t, s)))
    return out, heat(rows, ["1 action", "2 actions", "3 actions"], cell, "Held-out success with the transition search limited to 1, 2 or 3 actions "
                     "(resting states between actions); depth 3 = the main protocol (planner v3 re-run, or the oct28 run for students without fixtures, which v3 does not change).", "task — student \\ max. actions")


def h3():
    """Contact-mode connectivity funnel over every planned run of oct29 (v3 hand, designs, boundary, depth)."""
    R = []
    for f in glob.glob(str(RUNS / "*" / "*" / "goal_s0*" / "heldout.json")):
        run = Path(f).parent
        nm, stu, tk = run.name, run.parent.name, run.parent.parent.name     # oct29 runs only: v3 re-runs, depth runs, designs, boundary
        if not (nm in ("goal_s0_v3", "goal_s0_d1", "goal_s0_d2") or (nm == "goal_s0" and (stu.startswith("d_") or "__" in tk))):
            continue
        s = jl(run / "search.json"); h = jl(f)["summary"]
        if s is None:
            continue
        st = s.get("search_stats", {})
        R.append(dict(run=str(run.relative_to(RUNS)), reach=s.get("n_reaching_goal", 0), feasible=len(s.get("candidates", [])),
                      states=st.get("states"), validated=None,
                      k=int(h.get("n_success", 0) or 0), n=int(h.get("n", 0) or 0)))
        v = jl(run / "validation.json")
        if v:
            by = defaultdict(lambda: defaultdict(bool))
            for x in v:
                by[x["seq"]][x["action"]] |= bool(x["validated"])
            R[-1]["validated"] = any(all(a.values()) for a in by.values()) if by else False
    stages = [("no resting-state path to the goal (search)", lambda r: r["reach"] == 0),
              ("paths exist, no LP-feasible contacts", lambda r: r["reach"] > 0 and r["feasible"] == 0),
              ("LP-feasible, no sequence validated action by action", lambda r: r["feasible"] > 0 and not r["validated"]),
              ("a fully validated sequence", lambda r: r["feasible"] > 0 and bool(r["validated"]))]
    md = ["| where the run stops | runs | runs with ≥ 1/12 | runs with ≥ 6/12 | mean held-out success |", "|---|---|---|---|---|"]
    for lab, fn in stages:
        S = [r for r in R if fn(r)]
        if S:
            md.append("| %s | %d | %d | %d | %.2f |" % (lab, len(S), sum(r["k"] >= 1 for r in S), sum(r["k"] >= 6 for r in S), np.mean([r["k"] / max(r["n"], 1) for r in S])))
    # connectivity: number of goal-reaching resting-state sequences
    md2 = ["| goal-reaching sequences found by the search | runs | mean held-out success | with ≥ 6/12 |", "|---|---|---|---|"]
    for lo, hi in ((0, 1), (1, 4), (4, 20), (20, 10 ** 6)):
        S = [r for r in R if lo <= r["reach"] < hi]
        if S:
            md2.append("| %s | %d | %.2f | %d |" % ("%d" % lo if hi == lo + 1 else ("%d–%d" % (lo, hi - 1) if hi < 10 ** 6 else "≥ %d" % lo), len(S), np.mean([r["k"] / max(r["n"], 1) for r in S]), sum(r["k"] >= 6 for r in S)))
    return R, "\n".join(md) + "\n", "\n".join(md2) + "\n"


def h4():
    from_ctl = {}
    conds = ["none", "obs_1mm", "obs_2mm", "obs_5mm", "obs_10mm", "bias_1cm", "blind", "act_10", "act_noise", "noise_x3"]
    lab = dict(none="nominal", obs_1mm="pose noise 1 mm / 0.5°", obs_2mm="pose noise 2 mm / 1°", obs_5mm="pose noise 5 mm / 3°", obs_10mm="pose noise 10 mm / 6°",
               bias_1cm="pose bias 1 cm", blind="no object feedback", act_10="action noise 10 %", act_noise="action noise 30 %", noise_x3="start noise ×3")
    rows = []
    for f in sorted(glob.glob(str(RUNS / "*" / "*" / "*" / "perturb_ctl.json"))):
        d = jl(f); p = Path(f).parent
        d2 = jl(p / "perturb_ctl2.json")                # dose-response follow-up (obs_1mm, obs_2mm, act_10)
        if d2:
            d["perturbations"].update(d2["perturbations"])
        fix = (jl(p / "heldout.json") or {}).get("summary", {}).get("fix_frac") or 0.0
        key = "%s|%s|%s" % (p.parent.parent.name, p.parent.name, p.name); from_ctl[key] = dict(fix=fix, P={n: (v["k"], v["n"]) for n, v in d["perturbations"].items()})
        rows.append(("%s — %s%s" % (SHORT.get(p.parent.parent.name, p.parent.parent.name), p.parent.name, " (fixture contact %.0f %%)" % (100 * fix) if fix > 0.05 else ""), key))

    def cell(key, c):
        P = from_ctl[key]["P"]; n = [k for k in conds if lab[k] == c][0]
        return None if n not in P else (P[n][0], P[n][1], "%s %s" % (key, n))
    tab = heat(rows, [lab[c] for c in conds], cell, "Each row: one finished plan re-executed on the same 12 held-out starts with what the tracker sees "
               "or sends degraded (the simulated object is nominal). Fixture contact: share of held-out steps with a student-fixture force.", "plan \\ condition") if rows else ""
    md = ["| group | plans | " + " | ".join(lab[c] for c in conds) + " |", "|---|---|" + "---|" * len(conds)]
    for g, fn in (("uses a fixture (fixture contact > 5 %)", lambda v: v["fix"] > 0.05), ("no fixture", lambda v: v["fix"] <= 0.05)):
        S = [v for v in from_ctl.values() if fn(v)]
        if S:
            md.append("| %s | %d | %s |" % (g, len(S), " | ".join("%.2f" % np.mean([v["P"][c][0] / v["P"][c][1] for v in S if c in v["P"]]) if any(c in v["P"] for v in S) else "–" for c in conds)))
    return from_ctl, tab, "\n".join(md) + "\n"


RES = [("R0", "gripper only", lambda e, fx, tb: e in ("E1", "E2") and not fx and not tb), ("R1", "gripper + fixtures", lambda e, fx, tb: e in ("E1", "E2") and fx and not tb),
       ("R2", "one tool", lambda e, fx, tb: e in ("E3", "E4", "E5") and not fx and not tb), ("R3", "one tool + fixtures", lambda e, fx, tb: e in ("E3", "E4", "E5") and fx and not tb),
       ("R4", "tool changes (toolbox)", lambda e, fx, tb: tb)]


def h5(D):
    """Best held-out success per task and resource level, over every goal-arm seed-0 run (oct28 v2, oct29 v3, designs)."""
    best = {}
    for t in BASE:
        for sdir in (RUNS / t).iterdir():
            s = sdir.name
            for run in ("goal_s0", "goal_s0_v3"):
                h = held(t, s, run)
                if h is None or h["n"] == 0:
                    continue
                if s.startswith("d_"):
                    d = jl(REPO / "results" / "crt" / "design" / t / (s[2:] + ".json"))
                    if d is None:
                        continue
                    e, fx, tb = d["effector_id"], bool(d["fixtures"]), False
                elif s in STUDENTS:
                    st = STUDENTS[s]; tb = st["effector"] == "toolbox"; e = None if tb else EFF_OF[st["effector"]]; fx = bool(st["fixtures"])
                else:
                    continue
                for rk, _, fn in RES:
                    if fn(e, fx, tb):
                        b = best.get((t, rk))
                        if b is None or (h["k"], h["goal"]) > (b[0], b[1]):
                            best[(t, rk)] = (h["k"], h["goal"], h["n"], "%s/%s" % (s, run))
    teach = {t: (jl(REPO / "results" / "crt" / "teacher_perturb" / (t + ".json")) or {}).get("perturbations", {}).get("none") for t in BASE}

    def cell(t, c):
        if c == "MANO hand (teacher)":
            v = teach[t]
            return None if v is None else (v["k"], v["n"], "teacher program re-simulated on the 12 held-out starts")
        rk = c.split()[0]; b = best.get((t, rk))
        return None if b is None else (b[0], b[2], "%s (goal reached with any force %d)" % (b[3], b[1]))
    cols = ["MANO hand (teacher)"] + ["%s %s" % (rk, lab) for rk, lab, _ in RES]
    return {"%s|%s" % k: v for k, v in best.items()}, heat([(SHORT[t], t) for t in BASE], cols, cell, "Best held-out success per resource level (goal-only planning, "
                                                                                             "seed 0, any planner version, any proposer or placement-grid design; hover for the run).", "task \\ resources")


SEED_CELLS = [("box_tip", "push_table"), ("box_tip", "push_stop"), ("box_tip", "spatula_table"), ("box_tip", "spatula_stop"),
              ("box_flip", "push_table"), ("box_flip", "push_stops"), ("box_flip", "spatula_table"), ("box_flip", "spatula_stop"),
              ("box_turn_air", "push_table"), ("box_turn_air", "push_stop"), ("box_turn_air", "spatula_stop"),
              ("box_tip__s100_m01", "push_stop"), ("box_tip__s100_m01", "spatula_table"), ("box_tip__s080_m05", "jaw_table"), ("box_tip__s100_m05", "jaw_table"),
              ("box_tip", "d_roles_0"), ("box_turn_air", "d_roles_0")]


def seeds():
    """Seed 0 (planner v3 where re-run, else oct28) and seeds 1-2 (v3) of the cells the conclusions rest on; pooled k / n."""
    md = ["| task | student | seed 0 | seed 1 | seed 2 | pooled | runs with ≥ 6/12 |", "|---|---|---|---|---|---|---|"]
    out = {}
    for t, st in SEED_CELLS:
        R = [held(t, st, "goal_s0_v3") or held(t, st, "goal_s0"), held(t, st, "goal_s1_v3"), held(t, st, "goal_s2_v3")]
        ok = [r for r in R if r is not None]
        k = sum(r["k"] for r in ok); n = sum(max(r["n"], 12) for r in ok)
        out["%s|%s" % (t, st)] = [None if r is None else r["k"] for r in R]
        lab = STUDENTS[st]["label"] if st in STUDENTS else "design " + st[2:]
        md.append("| %s | %s | %s | %s | %s | %s | %d/%d |" % (TASKS[t]["desc"] if "__" in t else SHORT[t], lab, kn(R[0]), kn(R[1]), kn(R[2]),
                                                               "%d/%d = %.2f" % (k, n, k / n) if n else "–", sum(r["k"] >= 6 for r in ok), len(ok)))
    return out, "\n".join(md) + "\n"


def placement():
    """Experiment 2: held-out success over a grid of fixture placements (design files results/crt/design/<task>/grid_*.json)."""
    out, md = {}, []

    def g(task, gid):
        r = held(task, "d_grid_" + gid, "goal_s0"); out["%s|%s" % (task, gid)] = r
        return None if r is None else (r["k"], r["n"], "%s grid_%s (goal reached with any force %d)" % (task, gid, r["goal"]))
    md.append("**Box tip, closed-gripper push + one stop beyond the far edge** (hand-made student: 1 mm, 12 mm)\n\n" + heat(
        [("gap %d mm" % o, o) for o in (1, 5, 10, 20, 40)], ["height %d mm" % h for h in (6, 12, 24)],
        lambda o, c: g("box_tip", "o%02d_h%02d" % (o, int(c.split()[1]))), corner="stop gap \\ height"))
    md.append("**Box turn (in air), spatula + a stop on each side** (the rule design: 2 mm, 8 mm)\n\n" + heat(
        [("gap %d mm" % o, o) for o in (1, 5, 10, 20, 40)], ["height %d mm" % h for h in (8, 16)],
        lambda o, c: g("box_turn_air", "o%02d_h%02d" % (o, int(c.split()[1]))), corner="stop gap \\ height"))
    md.append("**Plate flip, a 12 cm wall on the side the plate tips toward** (a resting place for the plate standing on its edge)\n\n" + heat(
        [("wall gap %d mm" % o, o) for o in (5, 20, 50, 100)], ["E2 push", "E3 spatula"],
        lambda o, c: g("plate_flip", "wall_o%03d_%s" % (o, c.split()[0])), corner="wall gap \\ effector"))
    return out, "\n".join(md)


def main():
    DOC.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    A = {}
    A["hand"], md = hand_table(); (DOC / "auto_hand.md").write_text(md)
    D = design_rows(); A["designs"] = [{k: v for k, v in r.items() if k != "design"} for r in D]
    A["design_summary"], t1, t2 = design_tables(D)
    (DOC / "auto_design.md").write_text(t1 + "\n" + design_heat(D) + "\n**Effector and fixture choices per proposer (all proposed designs)**\n\n" + t2 + "\n")
    (DOC / "auto_design_detail.md").write_text(design_detail(D)); (DOC / "auto_screen_calib.md").write_text(screen_calibration(D))
    A["design_summary_ycb"], t1, t2 = design_tables(D, YCB_PROPS)
    (DOC / "auto_design_ycb.md").write_text(t1 + "\n" + design_heat(D, YCB_PROPS) + "\n**Effector and fixture choices per proposer (extended library; the base-library proposers for reference)**\n\n" + t2 + "\n")
    A["llm"], md = llm_validity(); (DOC / "auto_llm.md").write_text(md)
    A["boundary"], md = boundary(); (DOC / "auto_boundary.md").write_text(md)
    A["h1"], m1, m1d = h1(); (DOC / "auto_h1.md").write_text(m1); (DOC / "auto_h1_detail.md").write_text(m1d)
    A["h2"], md = h2(); (DOC / "auto_h2.md").write_text(md)
    A["h3"], m3, m3b = h3(); (DOC / "auto_h3.md").write_text(m3 + "\n" + m3b)
    A["h4"], tab, md = h4(); (DOC / "auto_h4.md").write_text(md + "\n" + tab)
    A["h5"], md = h5(D); (DOC / "auto_h5.md").write_text(md)
    A["seeds"], md = seeds(); (DOC / "auto_seeds.md").write_text(md)
    A["placement"], md = placement(); (DOC / "auto_placement.md").write_text(md)
    (OUT / "analysis.json").write_text(json.dumps(A, indent=1, default=lambda o: None))
    print("designs", len(D), "| h3 runs", len(A["h3"]), "| h4 plans", len(A["h4"]), "| boundary cells", sum(v is not None for v in A["boundary"].values()))


if __name__ == "__main__":
    main()
