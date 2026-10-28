"""Pipeline evaluation for any set of CRT runs: success, planning time per stage, physics rollouts, contact-mode diversity
and robustness to perturbations, per (cell, condition).

  python scripts/crt/analysis.py [--cells all | box_tip/push_stop,...] [--doc docs/crt/results_ablation.md]
  python scripts/crt/analysis.py --only eSmoke --doc <scratch>.md --fig-prefix smoke      (smoke runs only: *_eSmoke_<flag>)

Runs: results/crt/runs/<task>/<student>/<arm>_s<seed><tag>/ (tags e.g. _k1, _abl_no_lp; smoke-tagged runs are skipped unless
--only selects them, and then their tag names the ablation). Seed 0 only unless --seeds. Conditions, two families with a fixed column order and colour:
  ablation  full (goal, untagged), k_seq 1 (goal_s0_k1), no_search / no_lp / no_val / no_cem (goal_s0_abl_<flag>)
  arms      goal, roles, subgoals, traj, all (untagged)
Metrics per run:
  success     held-out k/n, v2: goal at rest, no explosion / fall / sustained unsafe force ("goal": reached with any force);
              v1 files (success ignored the force flag) are marked
  time        wall clock (heldout.json) and per stage (summary stage_s; older runs: total, search from search_stats)
  rollouts    physics rollouts per stage: validation, CEM, robust selection, held-out (+ nominal) (summary stage_rollouts;
              older runs: derived from validation_rollouts, rollouts_search and cem.json); to the first success: validation +
              CEM rollouts until the first CEM success (no_cem: + robust rollouts until the first robust success)
  diversity   distinct coarse role-phase sequences (student.phase_signatures of the role signatures) and their entropy H
              (bits) among (a) the validated validation rollouts (one action each) and (b) the CEM rollouts that reached the
              goal (any force; no_cem: the robust-selection rollouts); also as mode sets (the set of phase signatures a
              rollout visits, order and repeats ignored: a rollout flickering A B A B C is the set {A, B, C}). Runs from
              before these were logged: n/a, with two proxies: the candidate sequences used by goal-reaching CEM rollouts,
              and the same counts among the goal-reaching held-out rollouts of the one chosen plan (the noise floor: how
              much the labels vary when only the start varies)
  robustness  <run>/perturb.json (scripts/crt/perturb.py): mean success over the 7 perturbations, k/n per perturbation
Writes the Markdown tables and results/crt/fig/ablation_<metric>.png (ablation family), ablation_arms_<metric>.png (arms).
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.patches import Patch

REPO = Path(__file__).resolve().parents[2]
RUNS = REPO / "results" / "crt" / "runs"; FIG = REPO / "results" / "crt" / "fig"
CELLS = ["box_tip/push_stop", "box_tip/spatula_table", "box_tip/hook_table", "box_tip/rod_stop", "box_flip/push_stops",
         "box_flip/spatula_stop", "box_flip/hook_table", "box_turn_air/push_stop"]
PAL = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]      # validated categorical slots 1-6 (light)
FAMILIES = {
    "ablation": [("full", "full (goal)", ("goal", "")), ("k1", "k_seq 1", ("goal", "_k1")), ("no_search", "no search", ("goal", "_abl_no_search")),
                 ("no_lp", "no LP", ("goal", "_abl_no_lp")), ("no_val", "no validation", ("goal", "_abl_no_val")), ("no_cem", "no CEM", ("goal", "_abl_no_cem"))],
    "arms": [("goal", "goal", ("goal", "")), ("roles", "+ roles", ("roles", "")), ("subgoals", "+ subgoals", ("subgoals", "")),
             ("traj", "+ trajectory", ("traj", "")), ("all", "all", ("all", ""))]}
STAGES_T = ["setup", "search", "allocation", "pool_start", "validation", "cem", "robust", "heldout"]
STAGES_R = ["validation", "cem", "robust", "heldout"]
FIG_T = [("search + allocation", ("setup", "search", "allocation")), ("validation (+ pool start)", ("pool_start", "validation")),
         ("CEM", ("cem",)), ("robust", ("robust",)), ("held-out", ("heldout",))]          # time figure: stages grouped
PERT = ["none", "friction_x0.6", "friction_x1.4", "mass_x0.7", "mass_x1.3", "noise_x2", "contact_+5mm", "contact_-5mm"]
INK, MUTED, GRID = "#1d1c19", "#5a5852", "#e4e2dc"


def jload(p, default=None):
    return json.loads(p.read_text()) if p.exists() else default


def key(ph):
    return tuple(tuple(tuple(x) for x in p) for p in ph)


def entropy(xs):
    c = Counter(xs); n = sum(c.values())
    return max(0.0, float(-sum(v / n * np.log2(v / n) for v in c.values()))) if n else None


def div(ks):
    """Diversity of role-phase sequences ks: n, distinct sequences and H (bits), distinct mode sets and H."""
    S = [frozenset(k) for k in ks]
    return dict(n=len(ks), seq=len(set(ks)), H=entropy(ks), sets=len(set(S)), H_sets=entropy(S))


def run_metrics(run):
    """Every metric of one run directory (None where the run does not record it)."""
    hj = jload(run / "heldout.json"); s = hj["summary"]; H = hj.get("rollouts", [])
    sj = jload(run / "search.json", {}); vj = jload(run / "validation.json", []); cj = jload(run / "cem.json", {}); pj = jload(run / "perturb.json")
    n = s.get("n", 0); v2 = "n_goal_success" in s or any("goal_success" in h for h in H)
    succ = s.get("n_success", sum(bool(h["success"]) for h in H)) if v2 else sum(1 for h in H if h["success"] and h.get("fail") != "unsafe_force")
    gsucc = s.get("n_goal_success", sum(bool(h.get("goal_success", h["success"])) for h in H))
    m = dict(n=n, n_cfg=n or s.get("n_heldout", 12), succ=succ, goal_succ=gsucc, fmt="v2" if v2 or not n else "v1", note=s.get("note", ""),
             status="planned" if n else "no plan", n_cand=len(sj.get("candidates", [])), seq=jload(run / "best.json", {}).get("sequence"),
             wall=hj.get("wall_clock_s"), ablate=s.get("ablate", sj.get("ablate", "none")))
    # time per stage (s)
    if "stage_s" in s:
        m["stage_s"] = {k: s["stage_s"].get(k, 0.0) for k in STAGES_T}; m["wall"] = s["stage_s"].get("total", m["wall"])
    else:
        m["stage_s"] = None; m["search_s"] = sj.get("search_stats", {}).get("time_s")
    # rollouts per stage
    cem_n = sum(len(l["cost"]) for l in cj.get("log", []))
    if "stage_rollouts" in s:
        m["rollouts"] = {k: s["stage_rollouts"].get(k, 0) for k in STAGES_R}
    else:
        val = s.get("validation_rollouts") or hj.get("n_rollouts") or 0
        m["rollouts"] = dict(validation=val, cem=cem_n, robust=max(0, (s.get("rollouts_search") or val) - val - cem_n), heldout=n + 1 if n else 0)
    m["first"] = s.get("rollouts_to_first_success"); m["first_cem"] = s.get("cem_rollouts_to_first_success")
    if m["first"] is None and m["ablate"] == "no_cem":                # no CEM: the robust-selection rollouts are the search
        m["first"] = s.get("rollouts_to_first_success_any")
    # contact-mode diversity
    va = [key(v["phases"]) for v in vj if v.get("validated") and "phases" in v]
    m["div_a"] = div(va) if any("phases" in v for v in vj) else None
    logs = cj.get("log", [])
    if logs and all("phases" in l for l in logs):
        cb = [key(p) for l in logs for p, g in zip(l["phases"], l["goal_success"]) if g]; m["div_b"] = div(cb); m["div_b_src"] = "cem"
    elif not logs and "phases" in cj.get("robust", {}):             # no_cem: the robust-selection rollouts are the search
        rb = cj["robust"]; cb = [key(p) for p, g in zip(rb["phases"], rb["goal_success"]) if g]; m["div_b"] = div(cb); m["div_b_src"] = "robust"
    else:
        m["div_b"] = None
    gs = [b for l in logs for b, g in zip(l["seq"], l["goal_success"]) if g]
    m["cem_goal"] = len(gs) if logs else None; m["cem_seqs"] = len(set(gs)) if logs else None
    hb = [key(h["phases"]) for h in H if h.get("goal_success", h["success"]) and "phases" in h]
    m["div_h"] = div(hb) if hb else None
    # robustness
    if pj and pj.get("perturbations"):
        m["robust"] = pj.get("robustness"); m["robust_goal"] = pj.get("robustness_goal")
        m["pert"] = {k: (P["k"], P["n"]) for k, P in pj["perturbations"].items()}; m["pert_ref"] = pj.get("heldout_ref")
    else:
        m["robust"] = m["pert"] = None
    return m


def collect(cells, only, seeds):
    rows = []
    for c in cells:
        t, st = c.split("/")
        for d in sorted((RUNS / t / st).glob("*_s*")):
            mm = re.match(r"(\w+?)_s(\d+)(_\w+)?$", d.name)
            if not mm or not (d / "heldout.json").exists() or int(mm.group(2)) not in seeds:
                continue
            tag = mm.group(3) or ""
            if (only and not re.search(only, d.name)) or ("smoke" in tag.lower() and not only):
                continue
            sm = re.match(r"_\w*?smoke_?(\w*)$", tag, re.I)             # smoke run: its tag minus the smoke prefix is the flag
            if sm:
                tag = "" if sm.group(1) in ("", "none") else "_abl_" + sm.group(1)
            rows.append(dict(cell=c, arm=mm.group(1), seed=int(mm.group(2)), tag=tag, run=str(d.relative_to(REPO)), **run_metrics(d)))
    return rows


# ---------------------------------------------------------------- formatting
def frac(k, n):
    return "%d/%d" % (k, n) if n else "no plan"


def fmt_div(d):
    return "–" if d is None else ("%d / %d sets (H %.1f / %.1f, n %d)" % (d["seq"], d["sets"], d["H"], d["H_sets"], d["n"]) if d["n"] else "0 (n 0)")


def cond_of(fam, r):
    for c, lab, (arm, tag) in FAMILIES[fam]:
        if r["arm"] == arm and r["tag"] == tag:
            return c
    return None


def matrix(fam, rows, cells, fn, title):
    cols = [(c, lab) for c, lab, _ in FAMILIES[fam] if any(cond_of(fam, r) == c for r in rows)]
    if not cols:
        return ""
    out = ["**%s**" % title, "", "| cell | " + " | ".join(lab for _, lab in cols) + " |", "|---|" + "---|" * len(cols)]; vals = []
    for cell in cells:
        R = {cond_of(fam, r): r for r in rows if r["cell"] == cell and cond_of(fam, r)}
        if R:
            v = [fn(R[c]) if c in R else "" for c, _ in cols]; vals += [x for x in v if x]
            out.append("| %s | " % cell + " | ".join(v) + " |")
    if all(x == "–" for x in vals):                      # nothing recorded yet: one line instead of an empty table
        return "**%s**: not recorded by these runs.\n" % title
    return "\n".join(out) + "\n"


def stage_txt(r):
    if r["stage_s"]:
        S = r["stage_s"]; return " / ".join("%.0f" % S[k] for k in STAGES_T)
    return "total only" + ("" if r.get("search_s") is None else " (search %.1f)" % r["search_s"])


def write_doc(rows, cells, path, cmd):
    L = ["# CRT pipeline evaluation: ablations, cost, diversity, robustness", "",
         "Generated by `%s` (scripts/crt/analysis.py); figures in results/crt/fig/ablation_*.png. Seed 0 runs; one run per "
         "(cell, condition), so differences between conditions are single-run outcomes, not estimates with intervals." % cmd, "",
         "Conditions. *ablation* (goal arm, k_seq 4 unless named): **full** the four-stage pipeline; **k_seq 1** only the top-ranked "
         "sequence (`_k1`); **no search** one action straight from the start to the goal pose (`planner.direct`: no resting-state "
         "transitions); **no LP** robot contacts from geometry only (`planner.allocate_geom`: reach / approach / collision-feasible "
         "contacts ranked by push direction vs the action's motion direction, ties random); **no validation** contact 0 of every "
         "action, ranking-only sequence prior; **no CEM** the parameter means and random draws, 5 in all, straight to robust "
         "selection. *arms*: what the planner gets from the teacher (docs/crt/REPORT.md 3.3).", "",
         "Metrics. Success = held-out starts (±1 cm, ±5°) where the goal is reached at rest without explosion, fall or sustained "
         "unsafe force (v2); goal = reached with any force. Time = wall clock of the whole run (4 workers in the production jobs, "
         "so it depends on machine load); stages: setup / search / allocation / pool start / validation / CEM / robust / held-out (s). "
         "Rollouts = physics rollouts per stage; first success = validation + CEM rollouts until the first CEM success (no CEM: + "
         "robust rollouts). Diversity = distinct coarse role-phase sequences / distinct mode sets (the set of phase signatures "
         "a rollout visits, order and repeats ignored) and their entropies H (bits) among (a) validated validation rollouts, (b) "
         "goal-reaching CEM rollouts; n = rollouts counted. Proxies for runs from before phases were logged: candidate sequences "
         "used by goal-reaching CEM rollouts, and the same counts among the goal-reaching held-out rollouts of the one chosen "
         "plan, which is the noise floor (labels vary with the start alone; compare (b) with it, not with 1). Robustness = mean success over 7 perturbations (scripts/crt/perturb.py: object–table friction ×0.6 / ×1.4, "
         "mass ×0.7 / ×1.3, start noise ×2, push contact ±5 mm; 8 starts each, paired with held-out starts 0–7).", ""]
    for fam, ftitle in (("ablation", "Pipeline ablations (goal arm)"), ("arms", "Information arms (full pipeline)")):
        fr = [r for r in rows if cond_of(fam, r)]
        L += ["## %s" % ftitle, ""]
        if not fr:
            L += ["No runs yet.", ""]; continue
        L += [matrix(fam, fr, cells, lambda r: frac(r["succ"], r["n"]) + (" (v1)" if r["fmt"] == "v1" else ""), "Held-out success (no force flag)"),
              matrix(fam, fr, cells, lambda r: frac(r["goal_succ"], r["n"]), "Goal reached, any force"),
              matrix(fam, fr, cells, lambda r: "–" if r["wall"] is None else "%.1f" % (r["wall"] / 60), "Wall clock (min)"),
              matrix(fam, fr, cells, lambda r: "%d" % sum(r["rollouts"].values()), "Physics rollouts (validation + CEM + robust + held-out)"),
              matrix(fam, fr, cells, lambda r: "none" if r["first"] is None else "%d" % r["first"], "Rollouts to the first success (validation + CEM)"),
              matrix(fam, fr, cells, lambda r: fmt_div(r["div_a"]), "Diversity (a): validated validation rollouts: distinct sequences / mode sets"),
              matrix(fam, fr, cells, lambda r: fmt_div(r["div_b"]) + (" [robust]" if r.get("div_b_src") == "robust" else ""), "Diversity (b): goal-reaching CEM rollouts: distinct sequences / mode sets"),
              matrix(fam, fr, cells, lambda r: "–" if r["cem_goal"] is None else "%d seq / %d" % (r["cem_seqs"], r["cem_goal"]), "Proxy: candidate sequences used by goal-reaching CEM rollouts (sequences / rollouts)"),
              matrix(fam, fr, cells, lambda r: fmt_div(r["div_h"]), "Noise floor: goal-reaching held-out rollouts of the chosen plan: distinct sequences / mode sets"),
              matrix(fam, fr, cells, lambda r: "–" if r["robust"] is None else "%.2f" % r["robust"], "Robustness (mean success over 7 perturbations)")]
        L += ["**Per run: stages**", "", "| cell | condition | candidates | best sequence | wall clock s by stage (%s) | rollouts (%s) |" % (" / ".join(STAGES_T), " / ".join(STAGES_R)), "|---|---|---|---|---|---|"]
        for r in sorted(fr, key=lambda r: (cells.index(r["cell"]), [c for c, _, _ in FAMILIES[fam]].index(cond_of(fam, r)))):
            L.append("| %s | %s | %d | %s | %s | %s |" % (r["cell"], cond_of(fam, r), r["n_cand"], r["seq"] or r["note"] or "–", stage_txt(r),
                                                       " / ".join(str(r["rollouts"][k]) for k in STAGES_R)))
        L.append("")
        pr = [r for r in fr if r["pert"]]
        if pr:
            L += ["**Per run: perturbations (k/n; held-out ref = the same starts unperturbed in the run's held-out set)**", "",
                  "| cell | condition | held-out ref | " + " | ".join(PERT) + " | robustness |", "|---|---|---|" + "---|" * (len(PERT) + 1)]
            for r in pr:
                ref = r["pert_ref"] or {}
                L.append("| %s | %s | %s | " % (r["cell"], cond_of(fam, r), frac(ref.get("k", 0), ref.get("n", 0))) +
                         " | ".join(frac(*r["pert"][p]) if p in r["pert"] else "" for p in PERT) + " | %.2f |" % r["robust"])
            L.append("")
    path.write_text("\n".join(L) + "\n")


# ---------------------------------------------------------------- figures
def tint(c, f):
    c = np.array(to_rgb(c)); return tuple(c + (1 - c) * f)


def figure(fam, rows, cells, metric, out):
    """One panel per condition (fixed order and colour), cells as rows."""
    spec = dict(success=("held-out success, no force flag", (0, 1.0)), goal_success=("goal reached, any force", (0, 1.0)),
                time=("wall clock (min), by stage", None), rollouts=("physics rollouts, by stage", None),
                first_success=("rollouts to the first success (validation + CEM)", None),
                diversity=("distinct mode sets among the goal-reaching CEM rollouts (of n)", None),
                robustness=("mean success over 7 perturbations", (0, 1.0)))[metric]
    conds = [(c, lab, PAL[i]) for i, (c, lab, _) in enumerate(FAMILIES[fam])]
    R = {(r["cell"], cond_of(fam, r)): r for r in rows if cond_of(fam, r)}
    val = {}
    for (cell, c), r in R.items():
        if metric in ("success", "goal_success"):
            k = r["succ"] if metric == "success" else r["goal_succ"]; val[cell, c] = (k / r["n"], frac(k, r["n"])) if r["n"] else (None, "no plan")
        elif metric == "time":
            parts = [(g, sum(r["stage_s"][k] for k in ks) / 60) for g, ks in FIG_T] if r["stage_s"] else [("total", (r["wall"] or 0) / 60)]
            val[cell, c] = (parts, "%.1f" % ((r["wall"] or 0) / 60))
        elif metric == "rollouts":
            val[cell, c] = ([(k, r["rollouts"][k]) for k in STAGES_R], "%d" % sum(r["rollouts"].values()))
        elif metric == "first_success":
            val[cell, c] = (r["first"], "%d" % r["first"] if r["first"] is not None else ("none" if r["n"] else "no plan"))
        elif metric == "diversity":
            d = r["div_b"]; h = r["div_h"]
            val[cell, c] = ((d["sets"], False), "%d of %d" % (d["sets"], d["n"])) if d and d["n"] else (((h["sets"], True), "%d of %d held-out" % (h["sets"], h["n"])) if h else (None, "–"))
        elif metric == "robustness":
            val[cell, c] = (r["robust"], "%.2f" % r["robust"]) if r["robust"] is not None else (None, "–")
    present = [x for x in conds if any((cell, x[0]) in val for cell in cells)]          # failures stay visible as text
    rows_ = [cell for cell in cells if any((cell, x[0]) in val for x in present)]
    if not present or not rows_ or all(v[0] is None for v in val.values()):
        return None
    stacked = metric in ("time", "rollouts")
    vmax = spec[1][1] if spec[1] else max([sum(w for _, w in v[0]) if stacked else (v[0][0] if metric == "diversity" else v[0])
                                           for v in val.values() if v[0] is not None] + [1])
    fh = 1.0 + 0.34 * len(rows_) + (0.6 if stacked else 0.0)            # + room for the stage legend
    fig, axs = plt.subplots(1, len(present), figsize=(1.6 + 2.0 * len(present), fh), sharey=True, squeeze=False)
    for j, (c, lab, col) in enumerate(present):
        ax = axs[0, j]
        for i, cell in enumerate(rows_):
            v = val.get((cell, c))
            if v is None:
                ax.text(0.02 * vmax, i, "not run", va="center", fontsize=7, color="#a9a7a0"); continue
            x, txt = v
            if x is None or (metric == "first_success" and x is None):
                ax.text(0.02 * vmax, i, txt, va="center", fontsize=7.5, color=MUTED); continue
            if stacked:
                left = 0.0; stg = [g for g, _ in FIG_T] if metric == "time" else STAGES_R
                for k, w in x:
                    f = 0.75 if k == "total" else 0.55 * stg.index(k) / max(1, len(stg) - 1)
                    ax.barh(i, w, left=left, height=0.6, color=tint(col, f), edgecolor="white", linewidth=1.0, hatch="///" if k == "total" else None)
                    left += w
                ax.text(left + 0.03 * vmax, i, txt, va="center", fontsize=7.5, color=MUTED)
            else:
                xx, open_ = (x if metric == "diversity" else (x, False))
                ax.scatter([xx], [i], s=40, facecolors="none" if open_ else col, edgecolors=col, linewidths=1.4, zorder=3)
                ax.text(xx + 0.05 * vmax, i, txt, va="center", fontsize=7.5, color=MUTED)
        ax.set_title(lab, fontsize=9.5, color=INK, loc="left")
        ax.set_xlim(-0.04 * vmax, vmax * 1.45); ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
        for sp in ("top", "right", "left"):
            ax.spines[sp].set_visible(False)
        ax.spines["bottom"].set_color(GRID); ax.tick_params(colors=MUTED, labelsize=7.5, length=0)
    axs[0, 0].set_yticks(range(len(rows_))); axs[0, 0].set_yticklabels(rows_, fontsize=8.5, color=INK); axs[0, 0].set_ylim(len(rows_) - 0.5, -0.6)
    fig.supxlabel(spec[0], fontsize=9, color=INK)
    if stacked:
        stg = [g for g, _ in FIG_T] if metric == "time" else STAGES_R
        h = [Patch(facecolor=tint("#5a5852", 0.55 * k / max(1, len(stg) - 1)), edgecolor="white", label=s) for k, s in enumerate(stg)]
        if metric == "time" and any(v[0] and v[0][0][0] == "total" for v in val.values()):
            h.append(Patch(facecolor=tint("#5a5852", 0.75), hatch="///", edgecolor="white", label="total (no stage split)"))
        fig.legend(handles=h, loc="upper center", ncol=len(h), fontsize=7.5, frameon=False, bbox_to_anchor=(0.5, 1.0),
                   title="stage (dark to light, left to right)", title_fontsize=7.5)
        fig.tight_layout(rect=(0, 0, 1, 1 - 0.6 / fh))
    else:
        if metric == "diversity" and any(v[0] and v[0][1] for v in val.values() if v[0] is not None):
            fig.text(0.99, 0.01, "open: held-out proxy (runs before phases were logged)", ha="right", fontsize=7, color=MUTED)
        fig.tight_layout()
    fig.savefig(out, dpi=160); plt.close(fig)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", default=",".join(CELLS), help="comma-separated task/student, or 'all'")
    ap.add_argument("--only", default="", help="regex: only run names matching it (smoke runs included)")
    ap.add_argument("--seeds", default="0"); ap.add_argument("--doc", default=str(REPO / "docs" / "crt" / "results_ablation.md"))
    ap.add_argument("--fig-prefix", default="ablation")
    a = ap.parse_args()
    cells = sorted("/".join(p.parts[-2:]) for p in RUNS.glob("*/*") if p.is_dir()) if a.cells == "all" else a.cells.split(",")
    rows = collect(cells, a.only, {int(s) for s in a.seeds.split(",")})
    FIG.mkdir(parents=True, exist_ok=True)
    cmd = "python scripts/crt/analysis.py" + ("" if a.cells == ",".join(CELLS) else " --cells " + a.cells) + (" --only '%s'" % a.only if a.only else "")
    write_doc(rows, cells, Path(a.doc), cmd)
    figs = []
    for fam, pre in (("ablation", a.fig_prefix), ("arms", a.fig_prefix + "_arms")):
        for metric in ("success", "goal_success", "time", "rollouts", "first_success", "diversity", "robustness"):
            f = figure(fam, rows, cells, metric, FIG / ("%s_%s.png" % (pre, metric)))
            if f:
                figs.append(f.name)
    print("%d runs; wrote %s and %d figures: %s" % (len(rows), a.doc, len(figs), ", ".join(figs)))


if __name__ == "__main__":
    main()
