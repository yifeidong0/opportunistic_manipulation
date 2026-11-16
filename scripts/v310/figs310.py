"""Phase 3.10 paper figure from verified records only: results/phase_3_10/analysis/summary310.json (scripts/v310/anal310.py) ->
docs/cross_effector_wm_3_10/paper/figs/results310.pdf. (a) settled success on the face-change development trials per arm (valid trials, Wilson
95 % interval; status printed in the caption source); (b) same-state top-1 regret of the macro models on training vs held-out CF310 groups;
(c) route-pool coverage: share of same-state groups with at least one candidate ending within tolerance, by goal type.
  python3 scripts/v310/figs310.py"""
import json
from math import sqrt
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

S = json.loads(Path("results/phase_3_10/analysis/summary310.json").read_text()); OUT = Path("docs/cross_effector_wm_3_10/paper/figs"); OUT.mkdir(parents=True, exist_ok=True)
ARMS = [("anchor310", "Anchor", "#5a6a86"), ("mpc310", "MPC only", "#8a6f5c"), ("flat310", "Flat", "#a3782a"), ("ours310_ft", "Adapted", "#3f8f6b"), ("ours310", "Ours", "#0d6b72"), ("oracle310", "Oracle*", "#7a4fa0")]
plt.rcParams.update({"font.size": 7.5, "font.family": "serif", "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "pdf.fonttype": 42})


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return c - h, c + h


def main():
    fig, ax = plt.subplots(1, 3, figsize=(7.0, 2.0), gridspec_kw=dict(width_ratios=[1.6, 0.95, 1.0], wspace=0.45))
    P = S["panels"].get("dev_face", {}); H = S["panels"].get("hold_face_s0", {}); xs, lab = [], []
    for i, (c, name, col) in enumerate([a for a in ARMS if a[0] in P]):
        for dx, D_, al in ((-0.2, P, 1.0), (0.2, H, 0.45)):
            if c not in D_:
                continue
            s = D_[c]; k, n = s["success"], s["n_valid"]; lo, hi = wilson(k, n); y = k / n if n else 0
            ax[0].bar(i + dx, 100 * y, color=col, alpha=al, width=0.38, hatch="////" if c == "oracle310" else None, edgecolor="white" if c != "oracle310" else col, fill=c != "oracle310", linewidth=0.6)
            ax[0].errorbar(i + dx, 100 * y, yerr=[[100 * (y - lo)], [100 * (hi - y)]], color="black", lw=0.5, capsize=1.2); ax[0].text(i + dx, 100 * hi + 2, f"{k}/{n}", ha="center", va="bottom", fontsize=4.6, rotation=90)
        xs.append(i); lab.append(name)
    ax[0].set_xticks(xs); ax[0].set_xticklabels(lab, rotation=30, ha="right"); ax[0].set_ylabel("settled success (%)"); ax[0].set_ylim(0, 92); ax[0].set_yticks([0, 20, 40, 60]); ax[0].set_title("(a) face-change trials", fontsize=7.5)
    ax[0].legend(handles=[Patch(color="#5a6a86", label="development (102 trials)"), Patch(color="#5a6a86", alpha=0.45, label="holdout, seed 0 (59 trials)")], frameon=False, fontsize=6, loc="upper left", handlelength=1.0, ncol=1)
    dv, dt = S.get("gateB_diag_val"), S.get("gateB_diag_train")
    if dv and dt:
        M = [("38b_all_s0", "before"), ("310_ft_s0", "fine-\ntuned"), ("310_rank_s0", "+ rank\nloss")]
        for j, (k, name) in enumerate(M):
            ax[1].bar(j - 0.18, dt["models"][k]["regret"], 0.34, color="#b8c4cc"); ax[1].bar(j + 0.18, dv["models"][k]["regret"], 0.34, color="#0d6b72")
        rr = dv["models"]["38b_all_s0"]["random_regret"]; ax[1].axhline(rr, color="#b4472a", lw=0.7, ls="--"); ax[1].text(2.45, rr + 0.6, "random choice", ha="right", fontsize=6, color="#b4472a")
        ax[1].set_xticks(range(len(M))); ax[1].set_xticklabels([m[1] for m in M]); ax[1].set_ylabel("top-1 regret (deg + 6/cm)"); ax[1].set_title("(b) same-state ranking", fontsize=7.5)
        ax[1].legend(handles=[Patch(color="#b8c4cc", label="training scenes"), Patch(color="#0d6b72", label="held-out scenes")], frameon=False, fontsize=6, loc="upper left", handlelength=1.0); ax[1].set_ylim(0, 40); ax[1].set_yticks([0, 10, 20, 30])
    cv = S.get("cover310")
    if cv:
        G = [("face", "face"), ("reorientation", "yaw"), ("repose", "pose"), ("reposition", "posit.")]
        for j, (k, name) in enumerate(G):
            a0 = cv["groups"][k + ":depth0"]; aa = cv["groups"][k + ":all"]; r = cv["roots"][k]
            ax[2].bar(j - 0.26, 100 * a0["any_within_tol"] / a0["n_groups"], 0.26, color="#0d6b72"); ax[2].bar(j, 100 * aa["any_within_tol"] / aa["n_groups"], 0.26, color="#6fa8ad"); ax[2].bar(j + 0.26, 100 * r["tree_reaches_tol"] / r["n_roots"], 0.26, color="#c9dfe0")
        ax[2].set_xticks(range(len(G))); ax[2].set_xticklabels([g[1] for g in G]); ax[2].set_ylabel("finishing candidate exists (%)"); ax[2].set_ylim(0, 128); ax[2].set_yticks([0, 25, 50, 75, 100]); ax[2].legend(handles=[Patch(color="#0d6b72", label="at the start state"), Patch(color="#6fa8ad", label="at any explored state"), Patch(color="#c9dfe0", label="explored tree reaches goal")], frameon=False, fontsize=6, loc="upper left", handlelength=1.0); ax[2].set_title("(c) route-pool coverage", fontsize=7.5)
    fig.savefig(OUT / "results310.pdf", bbox_inches="tight"); fig.savefig(OUT / "results310.png", dpi=200, bbox_inches="tight")
    print("panels:", {c: P[c]["status"] for c in P}, "->", OUT / "results310.pdf")


if __name__ == "__main__":
    main()
