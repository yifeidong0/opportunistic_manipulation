"""Information ablation figure: similarity to the teacher (V score) and held-out success per arm and teacher, one dot per plan
(student x seed), the bar is the mean. Arms are rows, so position (not colour) encodes the arm.
  python scripts/gct/ablation_figure.py  ->  results/gct/fig/ablation.png
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from bdex.gct.objects import REPO

TEACHERS = [("cube_tumble", "cube tumble"), ("ball_spin", "ball 360° turn (video)"), ("cyl_lift", "cylinder pick-swing-place"), ("bowl_tilt", "bowl drag and rim tilt")]
ARMS = [("goal", "goal only"), ("V", "teacher V"), ("VM", "teacher V + M"), ("VMW", "teacher V + M + W")]
ABL = ("jaw_table", "push_table", "push_wall")
INK, MUTED, GRID, DOT, MEAN = "#1d1c19", "#5a5852", "#e4e2dc", "#2a78d6", "#1d1c19"


def main():
    rows = [r for r in json.loads((REPO / "results/gct/summary.json").read_text()) if r["tag"] == "fl" and r["student"] in ABL]
    fig, axs = plt.subplots(2, 4, figsize=(15, 6.2), sharey=True)
    rng = np.random.default_rng(0)
    for c, (t, name) in enumerate(TEACHERS):
        for r_, (key, lab, lim) in enumerate([("V", "V score (similarity to the teacher)", (0, 1)), ("succ", "held-out success (of 12)", (0, 12))]):
            ax = axs[r_, c]
            for y, (arm, aname) in enumerate(ARMS):
                R = [r for r in rows if r["teacher"] == t and r["arm"] == arm]
                if not R:
                    continue
                x = np.array([r[key] for r in R], float)
                ax.scatter(x, y + rng.uniform(-0.12, 0.12, len(x)), s=26, c=DOT, alpha=0.75, edgecolors="white", linewidths=0.8, zorder=3)
                ax.plot([x.mean()] * 2, [y - 0.3, y + 0.3], color=MEAN, lw=2.4, zorder=4)
                ax.text(lim[1] * 1.08, y, "%.2f" % x.mean() if key == "V" else "%.1f" % x.mean(), va="center", fontsize=8, color=MUTED)
            ax.set_xlim(lim[0] - 0.02 * lim[1], lim[1] * 1.22); ax.set_yticks(range(len(ARMS))); ax.set_yticklabels([a for _, a in ARMS], fontsize=9, color=INK)
            ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
            for sp in ("top", "right"):
                ax.spines[sp].set_visible(False)
            ax.tick_params(colors=MUTED, labelsize=8)
            if r_ == 0:
                ax.set_title(name, fontsize=10.5, color=INK, loc="left")
            ax.set_xlabel(lab, fontsize=8.5, color=INK)
    fig.suptitle("What the teacher's information adds: same planner and budget, three students, dots = plans (student x seed), bar = mean (value at the right)", fontsize=10.5, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    out = REPO / "results/gct/fig/ablation.png"; fig.savefig(out, dpi=120); plt.close(fig); print("wrote", out)


if __name__ == "__main__":
    main()
