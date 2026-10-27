"""Held-out success of every student strategy per teacher and execution variant (dot plot, small multiples, shared x axis).
  python scripts/gct/summary_figure.py  ->  results/gct/fig/summary_students.png
Palette: categorical slots 1-3 of the reference palette (validated all-pairs, light), plus marker shape as second encoding.
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from bdex.gct.objects import REPO

TEACHERS = [("cube_tumble", "cube tumble (DexCanvas 9611)"), ("ball_spin", "ball 360° spin (human video)"),
            ("cyl_lift", "cylinder pick-swing-place (DexCanvas 82452)"), ("bowl_tilt", "bowl drag and rim tilt (DexCanvas 94789)")]
VAR = [("", "fixed depth", "#2a78d6", "o"), ("fc", "force-regulated", "#eb6834", "^"), ("rc", "contact recovery", "#1baf7a", "s"), ("fl", "force-regulated, long budget", "#5a5852", "D")]
INK, MUTED, GRID = "#1d1c19", "#5a5852", "#e4e2dc"
PV = ("v*", "best planner variant (v2–v11: probe, hybrids, YCB tools)", INK, "*")


def main():
    rows = json.loads((REPO / "results/gct/summary.json").read_text())
    fig, axs = plt.subplots(2, 2, figsize=(13, 9), sharex=True)
    for ax, (t, name) in zip(axs.ravel(), TEACHERS):
        R = [r for r in rows if r["teacher"] == t and r["arm"] == "VM" and r["seed"] == 0]
        studs = sorted({r["student"] for r in R}, key=lambda s: max(r["succ"] for r in R if r["student"] == s))
        labels = {r["student"]: r["label"] for r in R}
        for y, st in enumerate(studs):
            ax.axhline(y, color=GRID, lw=0.8, zorder=0)
            for k, (tag, vname, col, mk) in enumerate(VAR + [PV]):
                if tag == "v*":                       # best planner variant (non-prehensile probe / hybrid / YCB, tags v2..v11)
                    C = [r for r in R if r["student"] == st and r["tag"].startswith("v")]
                    r = max(C, key=lambda r: (r.get("strict", 0), r["succ"])) if C else None
                else:
                    r = next((r for r in R if r["student"] == st and r["tag"] == tag), None)
                if r is not None:
                    yy = y + (k - 2) * 0.16
                    ax.plot([r.get("strict", r["succ"]), r["succ"]], [yy, yy], color=col, lw=1.2, alpha=0.6, zorder=2)
                    sz = 150 if mk == "*" else 46
                    ax.scatter(r["succ"], yy, s=sz, facecolors="white", edgecolors=col, marker=mk, linewidths=1.2, zorder=3)
                    ax.scatter(r.get("strict", r["succ"]), yy, s=sz, c=col, marker=mk, edgecolors="white", linewidths=0.6, zorder=4)
        ax.set_yticks(range(len(studs))); ax.set_yticklabels([labels[s] for s in studs], fontsize=8.5, color=INK)
        ax.set_xlim(-0.5, 12.5); ax.set_xticks(range(0, 13, 2)); ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
        ax.set_title(name, fontsize=11, color=INK, loc="left")
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(MUTED)
        ax.tick_params(colors=MUTED)
    for ax in axs[1]:
        ax.set_xlabel("held-out starts on which the object follows the teacher (of 12)", fontsize=9, color=INK)
    hs = [plt.Line2D([], [], marker=mk, ls="", color=col, markersize=8, markeredgecolor="white", label=vname) for _, vname, col, mk in VAR] + [plt.Line2D([], [], marker=PV[3], ls="", color=PV[2], markersize=12, markeredgecolor="white", label=PV[1])]
    hs += [plt.Line2D([], [], marker="o", ls="", markerfacecolor="white", markeredgecolor=MUTED, markersize=8, label="hollow: mean-error success"),
           plt.Line2D([], [], marker="o", ls="", color=MUTED, markersize=8, label="filled: strict success")]
    fig.legend(handles=hs, loc="upper center", ncol=4, frameon=False, fontsize=9, bbox_to_anchor=(0.5, 0.998))
    fig.suptitle("Every student strategy per teacher (teacher V + M, one plan per variant, 12 held-out starts each)", y=0.935, fontsize=11, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    out = REPO / "results/gct/fig/summary_students.png"; fig.savefig(out, dpi=120); plt.close(fig); print("wrote", out)


if __name__ == "__main__":
    main()
