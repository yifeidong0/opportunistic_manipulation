"""Information comparison figure: held-out goal success (all, and without a sustained-force flag) and rollouts to the first success per arm and task, one dot per run
(student x seed, students with at least one feasible candidate), the bar is the mean. Arms are rows, so position (not
colour) encodes the arm.
  python scripts/crt/arms_figure.py  ->  results/crt/fig/arms.png
"""
import json
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from bdex.gct.objects import REPO

TASKS = [("box_tip", "A1 box tip"), ("box_flip", "A2 box flip"), ("box_turn_air", "A3 box, teacher turns it in the air"),
         ("tile_slot", "B tile slot"), ("plate_flip", "C plate flip"), ("bar_insert", "E bar insertion")]
ARMS = [("goal", "goal only"), ("roles", "+ roles"), ("subgoals", "+ subgoals"), ("traj", "+ trajectory"), ("all", "all")]
INK, MUTED, GRID, DOT, MEAN = "#1d1c19", "#5a5852", "#e4e2dc", "#2a78d6", "#1d1c19"
CAP = 200


def main():
    rows = [r for r in json.loads((REPO / "results/crt/summary.json").read_text()) if r["n"]]
    tasks = [(t, n) for t, n in TASKS if any(r["task"] == t for r in rows)]
    if not tasks:
        print("no runs"); return
    fig, axs = plt.subplots(3, len(tasks), figsize=(3.2 * len(tasks) + 1.5, 9.4), sharey=True, squeeze=False)
    rng = np.random.default_rng(0)
    for c, (t, name) in enumerate(tasks):
        for r_, (key, lab, lim) in enumerate([("succ", "held-out goal success (of 12)", (0, 12)),
                                            ("clean", "... without a sustained force > 80 N (of 12)", (0, 12)), ("first", "rollouts to the first success", (0, CAP))]):
            ax = axs[r_, c]
            for y, (arm, aname) in enumerate(ARMS):
                R = [r for r in rows if r["task"] == t and r["arm"] == arm]
                if not R:
                    continue
                x = np.array([(r[key] if r[key] is not None else CAP) for r in R], float)
                ax.scatter(np.minimum(x, CAP), y + rng.uniform(-0.12, 0.12, len(x)), s=24, c=DOT, alpha=0.75, edgecolors="white", linewidths=0.8, zorder=3)
                if key in ("succ", "clean"):
                    ax.plot([x.mean()] * 2, [y - 0.3, y + 0.3], color=MEAN, lw=2.4, zorder=4)
                    ax.text(lim[1] * 1.06, y, "%.1f" % x.mean(), va="center", fontsize=8, color=MUTED)
                else:
                    ok = [v for v, r in zip(x, R) if r[key] is not None]
                    ax.text(lim[1] * 1.06, y, ("%d" % np.median(ok)) if ok else "none", va="center", fontsize=8, color=MUTED)
            ax.set_xlim(lim[0] - 0.02 * lim[1], lim[1] * 1.25); ax.set_yticks(range(len(ARMS))); ax.set_yticklabels([a for _, a in ARMS], fontsize=9, color=INK)
            ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
            for sp in ("top", "right"):
                ax.spines[sp].set_visible(False)
            ax.tick_params(colors=MUTED, labelsize=8)
            if r_ == 0:
                ax.set_title(name, fontsize=10, color=INK, loc="left")
            ax.set_xlabel(lab + (" (none = %d)" % CAP if key == "first" else ""), fontsize=8.5, color=INK)
    fig.suptitle(textwrap.fill("Same planner and budget per arm; dots = runs (student x seed), bar = mean (value at the right; for rollouts the median of runs that succeeded)",
                               int(13 * fig.get_figwidth())), fontsize=10, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    out = REPO / "results/crt/fig/arms.png"; out.parent.mkdir(parents=True, exist_ok=True); fig.savefig(out, dpi=120); plt.close(fig); print("wrote", out)


if __name__ == "__main__":
    main()
