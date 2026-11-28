"""Phase 5.8 report figures from the verified analysis files (results/phase_5_8/analysis) -> results/phase_5_8/figures/*.png.
  fig_gateA_offline.png   held-out validation ranking metrics (regret, top-1 recall, face-change AUROC) of O / L1 / hybrid, MLP vs DiT
  fig_modes.png           per-tick tool-contact mode confusion (row-normalised) of L1-MLP and L1-DiT on held-out validation ticks
  fig_train.png           L1 training-loss curves (each family's own loss terms; absolute values not comparable across families)
  fig_gateB.png           geometry levels G0-G3: held-out combination a offline regret, in-domain closed-loop success (c / d / e)
  fig_gateC.png           Gate C success per arm and task (only when analysis/conf58_*_vs_Ref_Call.json exist)
Colours: MLP family = blue, DiT family = orange, reference = grey (fixed by family, never by rank).
  python scripts/v58/fig58.py"""
import json, os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

A = Path("results/phase_5_8/analysis"); FG = Path("results/phase_5_8/figures"); FG.mkdir(parents=True, exist_ok=True)
MLP, DIT, REF, INK, INK2, GRID = "#257de0", "#f47230", "#8a8a8a", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True, "figure.dpi": 150, "savefig.bbox": "tight", "legend.frameon": False})
J = lambda f: json.loads((A / f).read_text()) if (A / f).exists() else {}


def save(fig, name):
    p = FG / name; t = FG / (name + ".tmp.png"); fig.savefig(t); os.replace(t, p); plt.close(fig); print(p)


def gate_a():
    off = {**J("gateA_offline.json"), **J("gateA_offline_mlpps.json"), **J("gateA_offline_dit22.json"), **J("gateA_offline_odit.json")}; hyb = J("gateA_hybrid.json")
    term = lambda k: (off[k].get("terminal", off[k]) if k in off else None)
    odit = term("GA_O_DIT") or (hyb.get("GA_L1_DIT|GA_O_DIT|s2k2") or {}).get("outcome_only")       # O-DiT on the same candidates from the gate-calibration run (8 samples x 10 steps)
    rows = [("Outcome", "MLP", term("GA_O_MLP")), ("Outcome", "DiT", odit),
            ("Per-tick (L1)", "MLP", term("GA_L1_MLP@cum+clamp+plan")), ("Per-tick (L1)", "DiT", term("GA_L1_DIT@cum+clamp+plan")),
            ("Hybrid (L1 gate + outcome)", "MLP", (hyb.get("GA_L1_MLP|GA_O_MLP|s1k2") or {}).get("hybrid")), ("Hybrid (L1 gate + outcome)", "DiT", (hyb.get("GA_L1_DIT|GA_O_DIT|s2k2") or {}).get("hybrid"))]
    mets = [("regret_mean", "Ranking regret (deg, lower is better)"), ("top1_recall", "Top-1 recall (higher is better)"), ("auroc", "Face-change AUROC (higher is better)")]
    fig, axs = plt.subplots(1, 3, figsize=(12, 3.6)); groups = ["Outcome", "Per-tick (L1)", "Hybrid (L1 gate + outcome)"]
    for ax, (m, title) in zip(axs, mets):
        for gi, g in enumerate(groups):
            for fi, (fam, col) in enumerate((("MLP", MLP), ("DiT", DIT))):
                t = next((r[2] for r in rows if r[0] == g and r[1] == fam), None); x = gi + (fi - 0.5) * 0.36
                if t is None:
                    ax.text(x, 0, "pending", rotation=90, ha="center", va="bottom", fontsize=7, color=INK2); continue
                v = t["detect"]["auroc"] if m == "auroc" else t[m]; ax.bar(x, v, 0.32, color=col, label=fam if gi == 0 else None); ax.text(x, v, f"{v:.2f}" if m != "regret_mean" else f"{v:.1f}", ha="center", va="bottom", fontsize=7, color=INK)
        ax.set_xticks(range(3)); ax.set_xticklabels(["Outcome", "Per-tick\n(L1)", "Hybrid"]); ax.set_title(title, fontsize=10, color=INK); ax.grid(axis="x", visible=False)
    from matplotlib.patches import Patch
    axs[0].legend(handles=[Patch(color=MLP, label="MLP"), Patch(color=DIT, label="DiT")], loc="upper left"); fig.suptitle("Gate A offline: held-out validation candidates (2 059, wood block + Phillips screwdriver), deployable start state", fontsize=10, color=INK, y=1.02)
    save(fig, "fig_gateA_offline.png")


def modes():
    off = {**J("gateA_offline.json"), **J("gateA_offline_dit22.json")}; names = ("none", "impact", "sticking", "sliding", "pivoting", "rolling", "release", "unknown")
    ks = [("L1-MLP", "GA_L1_MLP@cum+clamp+plan"), ("L1-DiT (2 x 2)", "GA_L1_DIT@cum+clamp+plan")]; ks = [k for k in ks if k[1] in off]
    if not ks:
        return
    fig, axs = plt.subplots(1, len(ks), figsize=(5.2 * len(ks), 4.6))
    for ax, (lab, k) in zip(np.atleast_1d(axs), ks):
        M = np.asarray(off[k]["modes"]["tool"]["confusion"], float); keep = M.sum(1) > 0; Mn = M[keep] / M[keep].sum(1, keepdims=True)
        ax.imshow(Mn, cmap="Blues", vmin=0, vmax=1); ax.set_yticks(range(keep.sum())); ax.set_yticklabels([n for n, kk in zip(names, keep) if kk]); ax.set_xticks(range(8)); ax.set_xticklabels(names, rotation=45, ha="right")
        for i in range(Mn.shape[0]):
            for j in range(8):
                if Mn[i, j] >= 0.05:
                    ax.text(j, i, f"{Mn[i, j]:.2f}", ha="center", va="center", fontsize=7, color="white" if Mn[i, j] > 0.5 else INK)
        f1 = off[k]["modes"]["tool"]["macro_f1"]; ax.set_title(f"{lab}: tool-contact mode, macro-F1 {f1:.2f}", fontsize=10, color=INK); ax.set_xlabel("predicted"); ax.set_ylabel("simulated"); ax.grid(False)
    fig.suptitle("Per-tick contact-mode prediction (teacher-forced one-step, held-out validation ticks; rows normalised)", fontsize=10, color=INK, y=1.0); save(fig, "fig_modes.png")


def train():
    fig, axs = plt.subplots(1, 2, figsize=(11, 3.4))
    for ax, (lab, t, col) in zip(axs, (("L1-MLP", "GA_L1_MLP", MLP), ("L1-DiT", "GA_L1_DIT", DIT))):
        p = Path(f"results/phase_5_8/models/{t}/train_log.json")
        if not p.exists():
            continue
        L = json.loads(p.read_text())["log"]; st = [r["step"] for r in L]
        for key, ls in (("cont", "-"), ("mode", "--"), ("end", ":"), ("lost", "-.")):
            ax.plot(st, [r[key] for r in L], ls, color=col, lw=2 if key == "cont" else 1.5, label={"cont": "state", "mode": "contact mode", "end": "end of primitive", "lost": "object loss"}[key])
        ax.set_yscale("log"); ax.set_xlabel("training step"); ax.set_title(f"{lab} training loss terms", fontsize=10, color=INK); ax.legend(fontsize=8)
    save(fig, "fig_train.png")


def gate_b():
    off = J("gateB_offline.json"); cl = J("gateB_closed.json"); ha = J("gateB_closed_a.json")
    if not off:
        return
    fig, axs = plt.subplots(1, 3 if ha else 2, figsize=(15 if ha else 10.5, 3.6)); L = ["G0\nnone", "G1\nglobal vector", "G2\nPointNet", "G3\nPointNet + patch"]
    for fi, (fam, col) in enumerate((("MLP", MLP), ("DIT", DIT))):
        x = np.arange(4) + (fi - 0.5) * 0.36; v = [off[f"GB_O_{fam}_G{l}"]["a_B2_flat"]["regret_mean"] for l in range(4)]
        axs[0].bar(x, v, 0.32, color=col, label="MLP" if fam == "MLP" else "DiT")
        for xi, vi in zip(x, v):
            axs[0].text(xi, vi, f"{vi:.1f}", ha="center", va="bottom", fontsize=7, color=INK)
        if cl:
            s = [cl[fam][f"G{l}"]["success"] / cl[fam][f"G{l}"]["n"] * 100 for l in range(4)]
            axs[1].bar(x, s, 0.32, color=col, label="MLP" if fam == "MLP" else "DiT")
            for l, (xi, si) in enumerate(zip(x, s)):
                r = cl[fam][f"G{l}"]; axs[1].text(xi, si, f"{r['success']}/{r['n']}", ha="center", va="bottom", fontsize=7, color=INK)
        if ha:
            for l in range(4):
                r = ha.get(fam, {}).get(f"G{l}")
                if r and r["n"]:
                    axs[2].bar(x[l], r["success"] / r["n"] * 100, 0.32, color=col); axs[2].text(x[l], r["success"] / r["n"] * 100, f"{r['success']}/{r['n']}", ha="center", va="bottom", fontsize=7, color=INK)
    axs[0].set_title("Held-out combination a (wood block + flat screwdriver):\noffline ranking regret (deg, lower is better)", fontsize=10, color=INK)
    axs[1].set_title("In-domain closed loop (c, d, e; 108 trials per arm):\nsuccess (%)", fontsize=10, color=INK); axs[1].set_ylim(0, 100)
    if ha:
        axs[2].set_title("Held-out combination a, closed loop (36 trials per arm):\nsuccess (%); only selected levels were run", fontsize=10, color=INK); axs[2].set_ylim(0, 100)
    for ax in axs:
        ax.set_xticks(range(4)); ax.set_xticklabels(L, fontsize=8); ax.grid(axis="x", visible=False)
    axs[0].legend(); save(fig, "fig_gateB.png")


def gate_c():
    fs = sorted(A.glob("conf58_*_vs_Ref_Call.json"))
    if not fs:
        return
    R = [json.loads(f.read_text()) for f in fs]; order = ["Ref_Call", "O_MLP", "O_DIT", "L1_MLP", "L1_DIT", "H_MLP", "H_DIT"]; arms = [a for a in order if a == "Ref_Call" or a in [r["arm"] for r in R]]; tasks = ("reorient", "reposition", "repose")
    NM = {"Ref_Call": "Reference: outcome MLP, all 90 206 candidates", "O_MLP": "Outcome MLP (O-MLP)", "O_DIT": "Outcome DiT (O-DiT)", "L1_MLP": "Per-tick MLP (L1-MLP)", "L1_DIT": "Per-tick DiT (L1-DiT)", "H_MLP": "Hybrid MLP (H-MLP)", "H_DIT": "Hybrid DiT (H-DiT)"}
    val = {r["arm"]: {t: r["by_task"][t]["arm"] for t in tasks} for r in R}; val["Ref_Call"] = {t: R[0]["by_task"][t]["ref"] for t in tasks}
    col = lambda a: REF if a == "Ref_Call" else (DIT if "DIT" in a else MLP); fig, ax = plt.subplots(figsize=(10, 3.6)); w = 0.8 / len(arms)
    for ai, a in enumerate(arms):
        for ti, t in enumerate(tasks):
            s, n = map(int, val[a][t].split("/")); x = ti + (ai - (len(arms) - 1) / 2) * w; ax.bar(x, 100 * s / n, w * 0.9, color=col(a), alpha=1.0 if ("L1" in a or "H_" in a or a == "Ref_Call") else 0.55, label=NM.get(a, a) if ti == 0 else None)
            ax.text(x, 100 * s / n, f"{s}", ha="center", va="bottom", fontsize=7, color=INK)
    ax.set_xticks(range(3)); ax.set_xticklabels(["reorientation", "repositioning", "repose"]); ax.set_ylabel("success (%), 24 trials per task"); ax.set_ylim(0, 100); ax.grid(axis="x", visible=False)
    ax.legend(ncol=3, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, 1.28)); ax.set_title("Gate C: fresh confirmation trials (roots 672-695, run once); O / L1 trained on the same 17 020 candidates", fontsize=10, color=INK, pad=58); save(fig, "fig_gateC.png")


if __name__ == "__main__":
    gate_a(); modes(); train(); gate_b(); gate_c()
