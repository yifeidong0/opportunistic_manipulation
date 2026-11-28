"""Phase 5.5 figures from verified analysis files (tab55 / wmoff55 JSON, training curves, dataset metadata) -> results/phase_5_5/figures/*.png
and captions.json. Every bar shows k/n; intervals are Wilson 95 % intervals per arm and task (trials within a root are not independent across
tasks, so the paired root bootstrap in the tables is the inferential statement; these intervals are descriptive).
  python scripts/v55/figs55.py"""
import json, os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

R = Path("results/phase_5_5"); F = R / "figures"; F.mkdir(parents=True, exist_ok=True); A = R / "analysis"; CAP = {}
TASKS = ("reorient", "reposition", "repose"); TLAB = dict(reorient="Reorientation", reposition="Reposition", repose="Repose")
NAMES = {"T0": "T0 teacher (privileged)", "T0ext": "T0, 24 decisions (privileged)", "T1a": "T1 teacher (privileged)", "T1": "T1 teacher (privileged)", "Full54": "Full54 MPC (5.4 limits)", "Full54ext": "Full54 MPC (24 decisions)",
         "Bnew_all": "B-newdata MPC (24 dec.)", "Bnew_all_orig": "B-newdata MPC (5.4 limits)", "Bcomb2_all": "B-combined MPC (24 dec.)", "Bcomb2_all_orig": "B-combined MPC (5.4 limits)", "Bfinal": "B-combined + aggregation MPC", "Bfinal_orig": "B-combined + aggregation MPC (5.4 limits)",
         "A_DP_S1": "Diffusion Policy S", "A_DP_SR1": "Diffusion Policy SR", "A_DP_DA1": "Diffusion Policy DA", "A_BC_S1": "BC control (S data)"}
COL = dict(T="#7a7a7a", F="#c2603a", B="#d9a441", A="#2f6f9f")


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (max(0.0, c - h), min(1.0, c + h))


def color(tag):
    return COL["T"] if tag.startswith("T") else (COL["F"] if tag.startswith("Full") else (COL["B"] if tag.startswith("B") else COL["A"]))


def bars(tab_json, tags, out, title, caption, tasks=TASKS + ("all",)):
    S = json.loads(Path(tab_json).read_text())["summary"]; tags = [t for t in tags if t in S]
    if not tags:
        return
    fig, axs = plt.subplots(1, len(tasks), figsize=(3.75 * len(tasks) + 1, 4.2), sharey=True); axs = np.atleast_1d(axs)
    for ax, task in zip(axs, tasks):
        x = np.arange(len(tags)); ks = [S[t].get(task, {}).get("success", 0) for t in tags]; ns = [S[t].get(task, {}).get("n", 0) for t in tags]; p = [k / n if n else 0 for k, n in zip(ks, ns)]; ci = [wilson(k, n) for k, n in zip(ks, ns)]
        ax.bar(x, p, color=[color(t) for t in tags], edgecolor="black", linewidth=0.5); ax.errorbar(x, p, yerr=[[max(0.0, pi - c[0]) for pi, c in zip(p, ci)], [max(0.0, c[1] - pi) for pi, c in zip(p, ci)]], fmt="none", ecolor="black", capsize=3, lw=0.8)
        for xi, k, n, c in zip(x, ks, ns, ci):
            ax.text(xi, c[1] + 0.02, f"{k}/{n}", ha="center", va="bottom", fontsize=7, rotation=90, color="#222222")
        ax.set_xticks(x); ax.set_xticklabels([NAMES.get(t, t) for t in tags], rotation=60, ha="right", fontsize=7); ax.set_title(TLAB.get(task, "All tasks")); ax.set_ylim(0, 1.28); ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0]); ax.grid(axis="y", alpha=0.3)
    axs[0].set_ylabel("Sustained success rate"); fig.suptitle(title, fontsize=11); fig.tight_layout(); fig.savefig(F / out, dpi=150); plt.close(fig); CAP[out] = caption


def curves(models, out, caption):
    fig, axs = plt.subplots(1, 2, figsize=(11, 3.8))
    for m in models:
        f = R / "models" / "dp" / m / "curve.jsonl"
        if not f.exists():
            continue
        rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]; st = [r["step"] for r in rows]
        axs[0].plot(st, [r["val_mse_first2"] for r in rows], marker="o", ms=3, label=NAMES.get(m, m)); axs[1].plot(st, [r["val_loss"] for r in rows], marker="o", ms=3, label=NAMES.get(m, m)); axs[1].plot(st, [r["train_loss"] for r in rows], ls="--", lw=0.8, color=axs[1].lines[-1].get_color())
    axs[0].set_xlabel("optimisation step"); axs[0].set_ylabel("held-out first-two-command MSE ([-1, 1] units)"); axs[1].set_xlabel("optimisation step"); axs[1].set_ylabel("diffusion loss (solid held-out, dashed train)")
    for ax in axs:
        ax.grid(alpha=0.3); ax.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(F / out, dpi=150); plt.close(fig); CAP[out] = caption


def wmoff(js, out, caption):
    D = json.loads(Path(js).read_text())["results"]; names = list(D)
    fig, axs = plt.subplots(1, 4, figsize=(15, 3.8)); x = np.arange(len(names))
    vals = [("refine", "rot_med", "Refinement: median rotation error (°)"), ("refine", "pos_med", "Refinement: median position error (cm)"), (None, "flip_recall", "Face-change recall"), (None, "top1_recall", "Same-root top-1 recall (true goal)")]
    for ax, (c, k, lab) in zip(axs, vals):
        v = [(D[n][c][k] if c else D[n][k]) for n in names]; v = [np.nan if y is None else y for y in v]
        ax.bar(x, v, color=["#9a9a9a" if n == "no-motion" else ("#c2603a" if n.startswith("Full") else "#d9a441") for n in names], edgecolor="black", linewidth=0.5); ax.set_xticks(x); ax.set_xticklabels(names, rotation=50, ha="right", fontsize=7); ax.set_title(lab, fontsize=9); ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); fig.savefig(F / out, dpi=150); plt.close(fig); CAP[out] = caption


def data_cov(out, caption):
    rows = []
    for name in ("D1", "D2", "D3"):
        f = R / "data" / "dp" / f"{name}.json"
        if f.exists():
            m = json.loads(f.read_text()); rows.append((name, m))
    if not rows:
        return
    fig, ax = plt.subplots(figsize=(8, 3.6)); w = 0.25
    for i, (name, m) in enumerate(rows):
        srcs = ("demo", "recovery", "dagger"); v = [m["counts"][s]["episodes"] for s in srcs]; ax.bar(np.arange(3) + i * w, v, w, label=f"{name} ({m['unique_ancestors']} ancestor roots)")
        for j, y in enumerate(v):
            ax.text(j + i * w, y + 1, str(y), ha="center", fontsize=7)
    ax.set_xticks(np.arange(3) + w); ax.set_xticklabels(["successful teacher trials", "recovery continuations", "DAgger teacher labels"]); ax.set_ylabel("episodes"); ax.legend(fontsize=8); ax.grid(axis="y", alpha=0.3); fig.tight_layout(); fig.savefig(F / out, dpi=150); plt.close(fig); CAP[out] = caption


def main():
    if (A / "dev55_teacher.json").exists():
        bars(A / "dev55_teacher.json", ["T0", "T0ext", "T1a"], "teacher_dev55.png", "Teacher success on Dev55 repose (24 roots)", "Simulator teachers on the same 24 Dev55 repose roots (the only task all three teacher variants completed on Dev55): T0 (Phase 5.4 limits), T0 with 24 decisions, and T1 (24 decisions + refinement candidates + tolerance-aware cost). Bars show k/n with Wilson 95 % intervals.", tasks=("repose",))
    if (A / "dev55_all.json").exists():
        S = json.loads((A / "dev55_all.json").read_text())["summary"]; order = [t for t in ["T0", "Full54", "Bnew_all_orig", "Bnew_all", "Bcomb2_all_orig", "Bcomb2_all", "Bfinal", "A_BC_S1", "A_DP_S1", "A_DP_SR1", "A_DP_DA1"] if t in S and S[t]["all"]["n"] == 72]
        bars(A / "dev55_all.json", order, "dev55_all.png", "Dev55: teachers, learned-dynamics MPC and policies (same roots and goals)", "All controllers on the same Dev55 roots and goals. Grey: privileged simulator teachers; orange: Phase 5.4 learned dynamics; gold: Phase 5.5 learned dynamics; blue: goal-conditioned policies. Development panel used for selection, not a sealed result.")
    if (A / "test55.json").exists():
        S = json.loads((A / "test55.json").read_text())["summary"]; order = [t for t in ["T0ext", "T1", "Full54", "Full54ext", "Bfinal", "Bfinal_orig", "Bcomb2_all", "Bcomb2_all_orig", "A_DP_SR1", "A_DP_DA1", "A_BC_S1"] if t in S]
        bars(A / "test55.json", order, "test55.png", "Test55 (sealed): common-prefix comparison", "Sealed Test55 roots, common prefix completed by every arm (DECISIONS D20). Bars show k/n with Wilson 95 % intervals; paired root-bootstrap statements are in the results table.")
    curves(["A_DP_S1", "A_DP_SR1", "A_DP_DA1"], "dp_curves.png", "Diffusion Policy optimisation: held-out first-two-command error (left) and diffusion loss (right; solid held-out, dashed training). Held-out windows come from ancestor roots not used in training. Held-out loss rises after about 2 000 steps while closed-loop success still improved (Smoke55), so checkpoints are selected in closed loop.")
    for js, out in ((A / "wmoff_dev55_final.json", "wmoff_dev55.png"), (A / "wmoff_dev55_bnew.json", "wmoff_dev55_bnew.png")):
        if js.exists():
            wmoff(js, out, "Learned dynamics on held-out Dev55 teacher decisions (settled primitive end): refinement-scale errors (true motion < 2 cm and < 10°), face-change recall, and same-root ranking under the true goal. The no-motion baseline predicts the decision state for every candidate.")
            break
    data_cov("data_coverage.png", "Policy datasets: successful teacher trajectories (T0), recovery continuations after a labeled sub-optimal action (T1) and DAgger teacher labels from states visited by the first policy (T1).")
    (F / "captions.json.tmp").write_text(json.dumps(CAP, indent=1)); os.replace(F / "captions.json.tmp", F / "captions.json"); print(sorted(CAP))


if __name__ == "__main__":
    main()
