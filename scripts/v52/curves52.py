"""Plot Phase 5.2 training curves (train52 curves.json) for one or more models: total train / val loss, loss parts, rot40 all / face, pos40, regret and
Spearman ρ, spread-vs-error ρ, composite, lr.  python scripts/v52/curves52.py --models results/phase_5_2/wm/models/* --out results/phase_5_2/wm/curves.png"""
import argparse, json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--models", nargs="+", required=True); ap.add_argument("--out", required=True); ap.add_argument("--title", default=""); a = ap.parse_args()
    fig, axes = plt.subplots(2, 4, figsize=(20, 8)); ax = axes.ravel(); cmap = plt.get_cmap("tab10")
    for i, m in enumerate(a.models):
        f = Path(m) / "curves.json"
        if not f.exists():
            continue
        L = json.loads(f.read_text())["log"]; s = [l["step"] for l in L]; name = Path(m).name; c = cmap(i % 10)
        ax[0].plot(s, [l["train_loss"] for l in L], color=c, ls="--"); ax[0].plot(s, [l["val_loss"] for l in L], color=c, label=name); ax[1].plot(s, [l["val_parts"]["pose"] for l in L], color=c, label=name + " pose"); ax[1].plot(s, [l["val_parts"]["contact"] for l in L], color=c, ls=":")
        ax[2].plot(s, [l["val"]["all"]["rot40"] for l in L], color=c, label=name); ax[2].plot(s, [l["val"].get("face", {}).get("rot40") for l in L], color=c, ls="--"); ax[3].plot(s, [l["val"]["all"]["pos40"] for l in L], color=c, label=name)
        ax[4].plot(s, [(l["rank"] or {}).get("regret") for l in L], color=c, label=name); ax[5].plot(s, [(l["rank"] or {}).get("rho") for l in L], color=c, label=name); ax[6].plot(s, [l["spread_err_rho"] for l in L], color=c, label=name); ax[7].plot(s, [l["composite"] for l in L], color=c, label=name)
    for k, t in enumerate(("loss (dashed = train, solid = val)", "val loss parts (solid pose, dotted contact)", "SO(3) error at 40 ticks (deg; dashed = face-change subset)", "COM error at 40 ticks (cm)", "same-start top-1 regret (deg)", "same-start Spearman ρ", "spread vs error Spearman ρ", "composite (rot40 face + regret)")):
        ax[k].set_title(t, fontsize=9); ax[k].set_xlabel("steps")
    ax[0].legend(fontsize=7, frameon=False); fig.suptitle(a.title, fontsize=10); fig.tight_layout(); fig.savefig(a.out, dpi=120); print("saved", a.out)


if __name__ == "__main__":
    main()
