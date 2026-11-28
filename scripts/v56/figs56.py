"""Phase 5.6 figures from verified trial records only -> results/phase_5_6/figures/*.png (+ captions.json).
  python3 scripts/v56/figs56.py"""
import glob, json, os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

F = Path("results/phase_5_6/figures"); F.mkdir(parents=True, exist_ok=True); CAP = {}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150})
C_BLUE, C_ORANGE, C_GREEN, C_GREY = "#2f6f9f", "#c8691c", "#1b9e5a", "#8a8a8a"
SPL = json.loads(Path("results/phase_5_6/manifests/splits56.json").read_text()); TASKS = ("reorient", "reposition", "repose")


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (max(0.0, c - h), min(1.0, c + h))


def trials(base, tag, tasks=TASKS, keep=None):
    out = {}
    for t in tasks:
        for f in glob.glob(f"{base}/{t}/{tag}/root_*.json"):
            s = Path(f).stem.split("_")[-1]
            if s.isdigit() and (keep is None or int(s) in keep.get(t, set())):
                r = json.loads(Path(f).read_text()); out[(t, int(s))] = (bool(r["success"]), bool(r["lost"]))
    return out


def save(fig, name, cap):
    p = F / name; fig.savefig(str(p) + ".tmp.png", bbox_inches="tight"); os.replace(str(p) + ".tmp.png", p); plt.close(fig); CAP[name] = cap


def dotplot(rows, name, title, cap, full):
    rows = [r for r in rows if r[2]]
    if len(rows) < 2:
        return
    fig, ax = plt.subplots(figsize=(8.6, 0.36 * len(rows) + 1.2)); y = np.arange(len(rows))
    for yy, (lab, col, X) in zip(y, rows):
        k = sum(v[0] for v in X.values()); n = len(X); l = sum(v[1] for v in X.values()); lo, hi = wilson(k, n); p = 100 * k / n
        ax.errorbar([p], [yy], xerr=[[p - 100 * lo], [100 * hi - p]], fmt="o", color=col, ms=6, capsize=3, lw=1.4)
        ax.text(100 * hi + 1.5, yy, f"{k}/{n}" + ("" if n == full else " (partial)") + (f", {l} lost" if l else ""), fontsize=7, va="center", color="#222")
    ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows], fontsize=8); ax.invert_yaxis(); ax.set_xlim(0, 118); ax.set_xticks(range(0, 101, 20))
    ax.set_xlabel("success (%), 95 % Wilson interval"); ax.set_title(title, fontsize=10); ax.grid(axis="x", color="#e5e5e5", lw=0.6)
    save(fig, name, cap)


def main():
    D55 = "results/phase_5_5/eval/dev55"; DV = "results/phase_5_6/eval/dev"; SC = "results/phase_5_6/eval/screen"
    keep = {t: set(SPL["screen56"][t]["roots"]) for t in TASKS}
    dev = [("Baseline — C_all (24 decisions)", C_GREY, trials(D55, "C_all")),
           ("L_all — controller changes, no stop (48 decisions)", C_BLUE, trials(DV, "L_all")),
           ("L_all, original budget (24 decisions)", C_BLUE, trials(DV, "L_allD24")),
           ("Ours 5.6 = L_all + measured stop (48 decisions)", C_BLUE, trials(DV, "L_all_stop")),
           ("Ours 5.6, original budget (24 decisions)", C_BLUE, trials(DV, "L_allD24_stop")),
           ("Ours 5.6, seed-1 model", C_BLUE, trials(DV, "L_all_stop_s1")),
           ("Ours 5.6 + max-member loss risk (exploratory)", C_BLUE, trials(DV, "R_stop")),
           ("Ablation — L_all without reachability check", C_ORANGE, trials(DV, "A_nokin")),
           ("Ablation — L_all without refinement candidates", C_ORANGE, trials(DV, "A_norm")),
           ("Ablation — L_all without tolerance-aware cost", C_ORANGE, trials(DV, "A_nohinge")),
           ("Ablation — L_all without 2x pool", C_ORANGE, trials(DV, "A_nop2")),
           ("Privileged — simulator outcomes, Ours 5.6 settings", C_GREEN, trials(DV, "O_Lall")),
           ("Privileged — T0 simulator ranking, default limits", C_GREEN, trials(D55, "T0"))]
    dotplot(dev, "dev55.png", "Dev55 closed loop (72 trials: 24 reorientation, 24 reposition, 24 repose)",
            "Dev55 closed-loop success of the Phase 5.6 controllers on identical starts and goals. Grey: Phase 5.5b baseline C_all; blue: Phase 5.6 controller variants (same frozen C_all model unless noted; Ours 5.6 = L_all + measured stop); orange: one component removed from L_all; green: privileged planners that rank the same kind of candidates with simulated outcomes. Dev55 was used for tuning, so these are development results; the fresh Conf56 suite is reported separately.", 72)
    PP = "results/phase_5_6/eval/panel"
    pan = [("Baseline — C_all", C_GREY, trials("results/phase_5_5b/eval/panel", "PL_C_all", ("repose",)))] + [(lab, col, trials(PP, "PL_" + tg, ("repose",))) for lab, col, tg in (
        ("L_all — no stop", C_BLUE, "L_all"), ("L_all, original budget", C_BLUE, "L_allD24"), ("Ours 5.6 = L_all + stop", C_BLUE, "L_all_stop"), ("Ours 5.6, original budget", C_BLUE, "L_allD24_stop"), ("Ours 5.6, seed-1 model", C_BLUE, "L_all_stop_s1"), ("Ours 5.6 + max-member loss risk (exploratory)", C_BLUE, "R_stop"),
        ("Ablation — L_all without reachability check", C_ORANGE, "A_nokin"), ("Ablation — L_all without tolerance-aware cost", C_ORANGE, "A_nohinge"), ("Ablation — L_all without 2x pool", C_ORANGE, "A_nop2"), ("Transfer — B-combined model + Ours 5.6 controller", C_ORANGE, "X_Bcomb_stop"), ("Transfer — PC_face_flip model + Ours 5.6 controller", C_ORANGE, "X_pcflip_stop"),
        ("Privileged — simulator outcomes, Ours 5.6 settings", C_GREEN, "O_Lall"))]
    dotplot(pan, "panel.png", "Placement panel (48 same-face position + yaw goals, block on any face)",
            "Placement-panel success and physical losses (block off the table). The panel's starts come from the same sampler as part of C_all's training data, so it is not pristine generalisation evidence. The panel protocol always includes the refinement candidates.", 48)
    scr = [("C_all (existing trials)", C_GREY, trials(D55, "C_all", keep=keep))] + [(lab, col, trials(SC, tg, keep=keep)) for lab, col, tg in (
        ("+ reachability check", C_ORANGE, "L_kin"), ("+ refinement candidates", C_ORANGE, "L_rm"), ("+ tolerance-aware cost", C_ORANGE, "L_hinge"), ("+ 2x pool", C_ORANGE, "L_p2"),
        ("+ 48 decisions", C_ORANGE, "L_d48"), ("+ 48 decisions, 2x ticks", C_ORANGE, "L_d48t2"), ("+ stop tolerance", C_ORANGE, "L_stop"), ("+ reachability + stop", C_BLUE, "L_kin_stop"),
        ("+ reachability + refinement + hinge", C_BLUE, "L_kin_rm_hinge"), ("L_all (all of the above except stop)", C_BLUE, "L_all"), ("L_all, original budget", C_BLUE, "L_allD24"),
        ("Ours 5.6 = L_all + stop", C_BLUE, "L_all_stop"), ("Oracle face + loss, C_all poses (O1)", C_GREEN, "O1"), ("Simulator ranking, 24 decisions (O2)", C_GREEN, "O2"),
        ("O2 + tolerance-aware cost (O3)", C_GREEN, "O3"), ("O3 + refinement candidates (O4)", C_GREEN, "O4"), ("O4 + 48 decisions, 2x ticks (O5)", C_GREEN, "O5"), ("O4 + two-step search (O6)", C_GREEN, "O6"))]
    dotplot(scr, "screen56.png", "Screen56 (24 frozen Dev55 episodes): single factors, combinations, privileged ladder",
            "Screen56: each learned arm keeps the frozen C_all model and changes the controller (orange: one factor; blue: combinations); green: privileged planners with simulated outcomes, adding one change per rung. Development screening results with selection bias; paired tests against C_all are in RESULTS_56.md.", 24)
    p = F / "captions.json"; old = json.loads(p.read_text()) if p.exists() else {}; old.update(CAP); Path(str(p) + ".tmp").write_text(json.dumps(old, indent=1)); os.replace(str(p) + ".tmp", p); print(sorted(CAP))


def fig_budget():
    """Cumulative Dev55 successes against the decision index at which each successful trial stopped (deterministic runs: a trial that succeeded at
    decision n ends identically under any decision budget >= n)."""
    arms = [("Baseline — C_all", C_GREY, "results/phase_5_5/eval/dev55", "C_all"), ("Ours 5.6 without stop (L_all)", C_BLUE, "results/phase_5_6/eval/dev", "L_all"),
            ("Ours 5.6 (L_all_stop)", C_ORANGE, "results/phase_5_6/eval/dev", "L_all_stop"), ("Privileged, Ours 5.6 settings", C_GREEN, "results/phase_5_6/eval/dev", "O_Lall")]
    fig, ax = plt.subplots(figsize=(6.4, 3.6)); ok = 0
    for lab, col, base, tag in arms:
        n_ = []; tot = 0
        for t in TASKS:
            for f in glob.glob(f"{base}/{t}/{tag}/root_*.json"):
                if Path(f).stem.split("_")[-1].isdigit():
                    r = json.loads(Path(f).read_text()); tot += 1
                    if r["success"]:
                        n_.append(r["n_decisions"])
        if tot < 72:
            continue
        ok += 1; d = np.arange(0, 49); c = [sum(1 for x in n_ if x <= k) for k in d]
        ax.step(d, c, where="post", color=col, lw=2, label=f"{lab}: {len(n_)}/72")
    if ok < 2:
        plt.close(fig); return
    ax.axvline(24, color="#999", ls=":", lw=1); ax.text(24.5, 68, "original 24-decision budget", fontsize=7, color="#555", va="top")
    ax.set_xlabel("decisions used by the successful trial"); ax.set_ylabel("Dev55 successes (of 72)"); ax.set_ylim(0, 72); ax.legend(frameon=False, fontsize=7, loc="lower right")
    save(fig, "budget.png", "Dev55 successes by the decision at which each successful trial stopped. Runs are deterministic, so a trial that succeeded at decision n ends identically under any decision budget of at least n; the curve at 24 therefore shows what a 24-decision budget would keep for these controllers (trials that would have been inside tolerance at a cut-off are not counted). Ours 5.6 needs few decisions: most of its successes come well before the original budget.")


def fig_transfer():
    """Dev55 success of three learned models under their original controller and under the Ours 5.6 controller (with stop tolerance)."""
    D55 = "results/phase_5_5/eval/dev55"; DV = "results/phase_5_6/eval/dev"
    rows = [("C_all (Phase 5.5b, all data)", C_BLUE, (D55, "C_all"), (DV, "L_all_stop")), ("B-combined (Phase 5.5 dynamics)", C_ORANGE, (D55, "Bcomb2_all"), (DV, "X_Bcomb_stop")),
            ("PC_face_flip (Phase 5.5b face head)", C_GREEN, (D55, "PC_face_flip"), (DV, "X_pcflip_stop"))]
    fig, ax = plt.subplots(figsize=(5.6, 3.8)); ok = 0
    for lab, col, a0, a1 in rows:
        X0, X1 = trials(*a0), trials(*a1)
        if len(X0) < 72 or len(X1) < 72:
            continue
        k0 = sum(v[0] for v in X0.values()); k1 = sum(v[0] for v in X1.values()); ok += 1
        ax.plot([0, 1], [k0, k1], "-o", color=col, lw=2, ms=7, label=f"{lab}: {k0} → {k1}")
    if ok < 2:
        plt.close(fig); return
    ax.set_xticks([0, 1]); ax.set_xticklabels(["original controller", "Ours 5.6 controller"]); ax.set_xlim(-0.25, 1.25); ax.set_ylim(0, 72); ax.set_ylabel("Dev55 successes (of 72)"); ax.legend(frameon=False, fontsize=7, loc="lower right")
    save(fig, "transfer.png", "The Phase 5.6 controller changes (reachability check, refinement candidates, tolerance-aware cost, 2x pool, measured stop) applied without change to three learned outcome models: each gains about 20 Dev55 successes. Original controllers: the Phase 5.5 / 5.5b 24-decision MPC with stage cost and the full pool. Development data.")


def fig_fresh():
    """Fresh confirmation suites: C_all vs Ours 5.6 with three model seeds."""
    arms = [("C_all", C_GREY, "C_all"), ("Ours 5.6, seed 0", C_BLUE, "L_all_stop"), ("Ours 5.6, seed 1", C_BLUE, "L_all_stop_s1"), ("Ours 5.6, seed 2", C_BLUE, "L_all_stop_s2")]
    fig, axs = plt.subplots(1, 2, figsize=(8.6, 2.8), sharey=True)
    for ax, suite, title in ((axs[0], "conf", "Conf56 (roots 600–623)"), (axs[1], "conf56b", "Conf56b (roots 624–647)")):
        for yy, (lab, col, tag) in enumerate(arms):
            X = trials(f"results/phase_5_6/eval/{suite}", tag)
            if not X:
                continue
            k = sum(v[0] for v in X.values()); n = len(X); l = sum(v[1] for v in X.values()); lo, hi = wilson(k, n); p = 100 * k / n
            ax.errorbar([p], [yy], xerr=[[p - 100 * lo], [100 * hi - p]], fmt="o" if tag != "C_all" else "D", color=col, ms=6, capsize=3, lw=1.4)
            ax.text(100 * hi + 1.5, yy, f"{k}/{n}" + ("" if n == 72 else " (partial)") + f", {l} lost", fontsize=7, va="center")
        ax.set_title(title, fontsize=9); ax.set_xlim(0, 125); ax.set_xticks(range(0, 101, 20)); ax.grid(axis="x", color="#e5e5e5", lw=0.6); ax.set_xlabel("success (%), 95 % Wilson")
    axs[0].set_yticks(range(len(arms))); axs[0].set_yticklabels([a[0] for a in arms], fontsize=8); axs[0].invert_yaxis()
    save(fig, "fresh.png", "Fresh confirmation suites (72 trials each, frozen before use, each arm run once): frozen C_all vs Ours 5.6 with the C_all recipe trained under three seeds (seed 0 = the selected model; seeds 1 and 2 are replicates run after the selection).")


if __name__ == "__main__":
    main(); fig_budget(); fig_transfer(); fig_fresh()
    p = F / "captions.json"; old = json.loads(p.read_text()) if p.exists() else {}; old.update(CAP); Path(str(p) + ".tmp").write_text(json.dumps(old, indent=1)); os.replace(str(p) + ".tmp", p)
