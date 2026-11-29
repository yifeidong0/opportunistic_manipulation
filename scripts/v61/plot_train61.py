"""Training curves of Phase 6.1 default-model runs from their logs (train61 prints one JSON line per 1 000 steps: loss, diff, bce).
  python scripts/v61/plot_train61.py W61_L500 W61_L1200 -> results/phase_6_1/checks/train_curves_<tags>.png"""
import json, re, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COL = ["#257de0", "#f47230"]; TXT, TXT2, GRID = "#191919", "#666666", "#e6e6e6"
tags = sys.argv[1:]; runs = {}
for t in tags:
    rows = [json.loads(l.split(" ", 1)[1]) for l in Path(f"results/logs/p61_train_{t}.log").read_text().splitlines() if l.startswith(t + " {") and '"step"' in l]
    info = next(json.loads(l.split(" ", 1)[1]) for l in Path(f"results/logs/p61_train_{t}.log").read_text().splitlines() if l.startswith(t + " {") and '"n_train"' in l)
    runs[t] = (rows, info)
panels = [("loss", "Total training loss", False), ("diff", "Diffusion (outcome) loss", False), ("bce", "Object-loss head (BCE), log scale", True)]
fig, axs = plt.subplots(1, 3, figsize=(15, 4.4), dpi=150)
for ax, (k, title, logy) in zip(axs, panels):
    for i, (t, (rows, info)) in enumerate(runs.items()):
        x = [r["step"] for r in rows]; y = [r[k] for r in rows]; ep = info["steps"] * 256 / info["n_train"]
        lab = f"{t.replace('W61_L', '')} per cell ({info['n_train']:,} train samples, {info['steps']:,} steps, ~{ep:.0f} epochs)"
        ax.plot(x, y, color=COL[i], lw=2, label=lab, solid_capstyle="round")
        ax.annotate(f"{y[-1]:.3f}" if not logy else f"{y[-1]:.4f}", (x[-1], y[-1]), xytext=(4, 7 if i else -7), textcoords="offset points", color=TXT, fontsize=8, va="center")
    ax.set_title(title, color=TXT, fontsize=11, loc="left"); ax.set_xlabel("training step", color=TXT2, fontsize=9)
    if logy: ax.set_yscale("log")
    ax.grid(True, color=GRID, lw=0.8); ax.tick_params(colors=TXT2, labelsize=8)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color(GRID)
h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=2, frameon=False, fontsize=9, labelcolor=TXT)
fig.suptitle("Default model (outcome DiT + PointNet geometry) trained on the workstation's L500 and L1200 snapshots: training loss every 1 000 steps (no validation loss logged)", color=TXT, fontsize=10, x=0.01, ha="left")
fig.tight_layout(rect=(0, 0.08, 1, 0.95)); out = Path(f"results/phase_6_1/checks/train_curves_{'_'.join(tags)}.png"); fig.savefig(out, facecolor="white"); print(out)
