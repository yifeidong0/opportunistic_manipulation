"""Information comparison figure on the matched set (the headline rule of results_arms.md): per task only the (student, seed)
cells in which every arm has a plan. Rows of panels: held-out success (no sustained force flag), goal reached with any
force, CEM rollouts to the first search success. One dot per run, the bar is the mean (success) or the median among the
runs with a search success (rollouts; runs without one are open circles at the right edge, counted in k/N). Arms are
rows, so position (not colour) encodes the arm; the number of no-plan runs per arm (left out here) is printed at the right.
  python scripts/crt/arms_figure.py  ->  results/crt/fig/arms.png
"""
import json
import sys
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from bdex.gct.objects import REPO

sys.path.insert(0, str(REPO / "scripts" / "crt"))
from summarize import arms_of, matched_cells, matched_rows      # noqa: E402  (one matched-set rule for table and figure)

TASKS = [("box_tip", "A1 box tip"), ("box_flip", "A2 box flip"), ("box_turn_air", "A3 box, teacher turns it in the air"),
         ("tile_slot", "B tile slot"), ("plate_flip", "C plate flip"), ("bar_insert", "E bar insertion"), ("ball_stairs", "F ball stairs")]
ARMS = [("goal", "goal only"), ("roles", "+ roles"), ("subgoals", "+ subgoals"), ("traj", "+ trajectory"), ("all", "all")]
INK, MUTED, GRID, DOT, MEAN = "#1d1c19", "#5a5852", "#e4e2dc", "#2a78d6", "#1d1c19"
CAP = 80                            # CEM budget shown (pop 16 x 5 iterations)


def main():
    rows = json.loads((REPO / "results/crt/summary.json").read_text())
    for r in rows:                                  # summary.json of an older summarize.py (v1 keys only)
        r.setdefault("status", "planned" if r["n"] else ("no_teacher" if r.get("note", "").startswith("no valid teacher") else "no_plan"))
        r.setdefault("goal_succ", r["succ"]); r.setdefault("first_cem", r.get("first"))
    sets = {}
    for t, name in TASKS:
        R = [r for r in rows if r["task"] == t]
        arms = arms_of(R); cells = matched_cells(R, arms)
        if cells:
            sets[t] = (name, R, arms, cells)
    if not sets:
        print("no matched runs"); return
    tasks = [t for t, _ in TASKS if t in sets]
    fig, axs = plt.subplots(3, len(tasks), figsize=(3.3 * len(tasks) + 1.5, 9.6), sharey=True, squeeze=False)
    rng = np.random.default_rng(0)
    panels = [("rate", "held-out success, no force flag", (0, 1)), ("grate", "goal reached, any force", (0, 1)),
              ("first_cem", "CEM rollouts to the first search success", (0, CAP))]
    for c, t in enumerate(tasks):
        name, R, arms, cells = sets[t]
        for r_, (key, lab, lim) in enumerate(panels):
            ax = axs[r_, c]
            for y, (arm, _) in enumerate(ARMS):
                if arm not in arms:
                    if r_ == 0:
                        ax.text(lim[0], y, "not run" if any(r["arm"] == arm for r in R) else "", va="center", fontsize=7.5, color=MUTED)
                    continue
                M = matched_rows(R, cells, arm); jit = y + rng.uniform(-0.12, 0.12, len(M))
                if key == "first_cem":
                    x = np.array([r[key] if r[key] is not None else np.nan for r in M], float); ok = ~np.isnan(x)
                    ax.scatter(np.minimum(x[ok], CAP), jit[ok], s=24, c=DOT, alpha=0.75, edgecolors="white", linewidths=0.8, zorder=3)
                    ax.scatter(np.full((~ok).sum(), CAP), jit[~ok], s=24, facecolors="none", edgecolors=DOT, linewidths=1.0, zorder=3)
                    if ok.any():
                        ax.plot([np.median(x[ok])] * 2, [y - 0.3, y + 0.3], color=MEAN, lw=2.4, zorder=4)
                    ax.text(lim[1] * 1.1, y, "%d/%d" % (ok.sum(), len(M)) + (", %g" % np.median(x[ok]) if ok.any() else ""), va="center", fontsize=7.5, color=MUTED)
                else:
                    x = np.array([r[key] if key in r else r["succ"] / r["n"] for r in M], float)
                    ax.scatter(x, jit, s=24, c=DOT, alpha=0.75, edgecolors="white", linewidths=0.8, zorder=3)
                    ax.plot([x.mean()] * 2, [y - 0.3, y + 0.3], color=MEAN, lw=2.4, zorder=4)
                    npl = sum(r["arm"] == arm and r["status"] == "no_plan" for r in R)
                    ax.text(lim[1] * 1.1, y, "%.2f" % x.mean() + ("  +%d no plan" % npl if npl and r_ == 0 else ""), va="center", fontsize=7.5, color=MUTED)
            ax.set_xlim(lim[0] - 0.02 * lim[1], lim[1] * 1.55); ax.set_yticks(range(len(ARMS))); ax.set_ylim(len(ARMS) - 0.5, -0.5); ax.set_yticklabels([a for _, a in ARMS], fontsize=9, color=INK)
            ax.set_xticks(np.linspace(lim[0], lim[1], 5))
            ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
            for sp in ("top", "right"):
                ax.spines[sp].set_visible(False)
            ax.tick_params(colors=MUTED, labelsize=8)
            if r_ == 0:
                ax.set_title("%s (%d matched cells)" % (name, len(cells)), fontsize=10, color=INK, loc="left")
            ax.set_xlabel(lab + (" (open: none in %d)" % CAP if key == "first_cem" else ""), fontsize=8.5, color=INK)
    fig.suptitle(textwrap.fill("Matched (student, seed) cells: every arm has a plan in each; dots = runs, bar = mean (rollouts: median among runs with a search success, "
                               "k/N at the right). No-plan runs are left out here and counted at the right. The trajectory and all arms also get the teacher's path as one extra candidate.",
                               int(13 * fig.get_figwidth())), fontsize=10, color=INK)
    fig.tight_layout()                               # leaves room for the suptitle itself
    out = REPO / "results/crt/fig/arms.png"; out.parent.mkdir(parents=True, exist_ok=True); fig.savefig(out, dpi=120); plt.close(fig); print("wrote", out)


if __name__ == "__main__":
    main()
