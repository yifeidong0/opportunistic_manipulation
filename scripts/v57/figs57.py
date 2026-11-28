"""Phase 5.7 figures from verified trial records only -> results/phase_5_7/figures/*.png (+ captions.json).
  python3 scripts/v57/figs57.py
compare57.png  Phase 5.5 / 5.5b / 5.6 / privileged on the two fresh suites (Conf56 + Conf56b pooled, by task).
data57.png     Dev55 success against training-set size and source (Ours 5.6 controller, 24 decisions + stop), plus the DiT.
planner57.png  Dev55 planner composition (C_all model; one or two components removed).
Partial arms are drawn and labelled "partial"; colours: validated categorical palette (dataviz reference instance)."""
import glob, json, os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

F = Path("results/phase_5_7/figures"); F.mkdir(parents=True, exist_ok=True); CAP = {}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150, "axes.edgecolor": "#666666", "axes.labelcolor": "#191919", "xtick.color": "#666666", "ytick.color": "#666666"})
BLUE, ORANGE, AQUA, YELLOW, GREY, INK, INK2 = "#257de0", "#f47230", "#00b894", "#f2a600", "#9c9c9c", "#191919", "#666666"
TASKS = ("reorient", "reposition", "repose")


def trials(base, tag, tasks=TASKS):
    out = {}
    for t in tasks:
        for f in glob.glob(f"{base}/{t}/{tag}/root_*.json"):
            s = Path(f).stem.split("_")[-1]
            if s.isdigit():
                r = json.loads(Path(f).read_text()); out[(t, int(s))] = (bool(r["success"]), bool(r["lost"]))
    return out


def save(fig, name, cap):
    p = F / name; fig.savefig(str(p) + ".tmp.png", bbox_inches="tight"); os.replace(str(p) + ".tmp.png", p); plt.close(fig); CAP[name] = cap


def fig_compare():
    arms = [("Phase 5.5: learned world-model ensemble + MPC (B-combined)", ORANGE, "B55_comb"),
            ("Phase 5.5b: C_all outcome model + Phase 5.5 controller", YELLOW, "C_all"),
            ("Ours 5.6: C_all + reachability check, refinement candidates,\ntolerance-aware cost, 2x pool, measured stop", BLUE, "L_all_stop"),
            ("Privileged planner: simulated outcomes, Ours 5.6 settings", AQUA, "O_Lall_stop")]
    X = {tag: {**{("A",) + k: v for k, v in trials("results/phase_5_6/eval/conf", tag).items()}, **{("B",) + k: v for k, v in trials("results/phase_5_6/eval/conf56b", tag).items()}} for _, _, tag in arms}
    groups = [("Reorient", ("reorient",)), ("Reposition", ("reposition",)), ("Repose", ("repose",)), ("All tasks", TASKS)]
    fig, ax = plt.subplots(figsize=(8.6, 4.4)); bh = 0.19; yt = []
    for gi, (gl, ts) in enumerate(groups):
        for ai, (lab, col, tag) in enumerate(arms):
            S = [v for k, v in X[tag].items() if k[1] in ts]; n = len(S); full = 48 * len(ts)
            if not n:
                continue
            k = sum(v[0] for v in S); l = sum(v[1] for v in S); y = gi + (ai - 1.5) * (bh + 0.02); p = 100 * k / n
            ax.barh(y, p, height=bh, color=col, edgecolor="white", linewidth=1)
            ax.text(p + 1.0, y, f"{k}/{n}" + (" (partial)" if n < full else "") + (f", {l} lost" if l else ""), va="center", fontsize=7, color=INK)
        yt.append(gi)
    ax.set_yticks(yt); ax.set_yticklabels([g[0] for g in groups], fontsize=9, color=INK); ax.invert_yaxis(); ax.set_xlim(0, 118); ax.set_xticks(range(0, 101, 20))
    ax.set_xlabel("success (%) on the fresh suites Conf56 + Conf56b (48 trials per task, 144 in total)", color=INK2); ax.grid(axis="x", color="#e5e5e5", lw=0.6); ax.set_axisbelow(True)
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for _, c, _ in arms], labels=[a[0] for a in arms], fontsize=7, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False)
    save(fig, "compare57.png", "Fresh confirmation suites Conf56 (roots 600-623) and Conf56b (roots 624-647), 72 trials each, every arm run once on identical starts and goals. "
         "Phase 5.5's best learned controller, the Phase 5.5b all-data outcome model with the Phase 5.5 controller, the Phase 5.6 controller with the same model, and the privileged planner that "
         "ranks the same candidates by simulating them. Success = final rotation error <= 15 deg (reposition <= 45 deg) and COM error <= 3 cm when scored, after a 30-tick hold, object not lost.")


def fig_data():
    ref = trials("results/phase_5_6/eval/dev", "L_allD24_stop"); arms = {}
    for tag in ("D_F05", "D_F10", "D_F25", "D_F50", "D_S_teacher", "D_S_old", "D_S_seek", "D_DIT_a", "D_M1", "D_Hs", "D_Hl"):
        X = trials("results/phase_5_7/eval/dev", tag)
        if X:
            arms[tag] = X
    n_tr = {}
    for tag in arms:
        m = Path(f"results/phase_5_7/models/{tag[2:]}/metrics.json")
        if m.exists():
            n_tr[tag] = json.loads(m.read_text())["n"]
    fig, ax = plt.subplots(figsize=(8.6, 3.6)); s = lambda X: (100 * sum(v[0] for v in X.values()) / len(X), len(X), sum(v[1] for v in X.values()))
    curve = [(n_tr[t], *s(arms[t]), t) for t in ("D_F05", "D_F10", "D_F25", "D_F50") if t in arms and t in n_tr] + [(90206, *s(ref), "all")]
    ax.plot([c[0] for c in curve], [c[1] for c in curve], "-o", color=BLUE, lw=2, ms=8, zorder=3)
    for x, p, n, l, t in curve:
        ax.annotate(f"{round(p * n / 100)}/{n}" + (" partial" if n < 72 else "") + f", {l} lost", (x, p), textcoords="offset points", xytext=(0, -14), ha="center", fontsize=7, color=INK)
    for tag, lab, col, mk, off, ha in (("D_S_teacher", "teacher-visited states only", ORANGE, "s", (-8, 9), "right"), ("D_S_old", "Phase 5.5 teacher groups only", ORANGE, "D", (-8, 7), "right"),
                                       ("D_S_seek", "seek data only (edge + refinement)", YELLOW, "v", (8, 4), "left")):
        if tag in arms and tag in n_tr:
            p, n, l = s(arms[tag]); ax.plot([n_tr[tag]], [p], mk, color=col, ms=8, zorder=4, markeredgecolor="white", markeredgewidth=1.5)
            ax.annotate(f"{lab}: {round(p * n / 100)}/{n}" + (" partial" if n < 72 else "") + f", {l} lost", (n_tr[tag], p), textcoords="offset points", xytext=off, ha=ha, fontsize=7, color=INK)
    if "D_DIT_a" in arms:
        p, n, l = s(arms["D_DIT_a"]); ax.plot([90206], [p], "*", color=AQUA, ms=13, zorder=5, markeredgecolor="white", markeredgewidth=1)
        ax.annotate(f"diffusion transformer, all data: {round(p * n / 100)}/{n}" + (" partial" if n < 72 else "") + f", {l} lost", (90206, p), textcoords="offset points", xytext=(-8, 6), ha="right", fontsize=7, color=INK)
    ax.set_xscale("log"); ax.set_xlim(3500, 140000); ax.set_ylim(30, 100); ax.set_xlabel("training candidates (log scale)", color=INK2); ax.set_ylabel("Dev55 success (%)", color=INK2)
    ax.grid(color="#e5e5e5", lw=0.6); ax.set_axisbelow(True); ax.set_title("Blue: MLP ensemble on random 5 / 10 / 25 / 50 / 100 % of the decision groups", fontsize=8, color=INK2)
    save(fig, "data57.png", "Dev55 (72 trials, development set) with the Ours 5.6 controller at the original budget (24 decisions + stop); only the outcome model changes. "
         "Blue: the C_all MLP recipe trained on random fractions of the 90 206-candidate pool. Markers: single collection sources at their own size. Star: diffusion transformer on all data. "
         "Dev55 was used for development; fresh-suite confirmation is in Conf57.")


def fig_planner():
    rows = [("Ours 5.6 at 24 decisions + stop (all components)", BLUE, "results/phase_5_6/eval/dev", "L_allD24_stop"), ("no hinge cost", BLUE, "results/phase_5_7/eval/dev", "P_nohinge"),
            ("no refinement candidates", YELLOW, "results/phase_5_7/eval/dev", "P_norm"), ("no reachability check", YELLOW, "results/phase_5_7/eval/dev", "P_nokin"),
            ("no hinge + no reachability check", YELLOW, "results/phase_5_7/eval/dev", "P_nohinge_nokin"), ("no hinge + no refinement candidates", YELLOW, "results/phase_5_7/eval/dev", "P_nohinge_norm"),
            ("no 2x pool", YELLOW, "results/phase_5_7/eval/dev", "P_nop2"), ("stop only (Phase 5.5 controller + stop)", ORANGE, "results/phase_5_7/eval/dev", "P_stoponly"),
            ("Phase 5.5 controller (no stop)", GREY, "results/phase_5_5/eval/dev55", "C_all")]
    fig, ax = plt.subplots(figsize=(8.6, 0.34 * len(rows) + 1.0)); y = 0; lab = []
    for name, col, base, tag in rows:
        X = trials(base, tag)
        if not X:
            continue
        k = sum(v[0] for v in X.values()); n = len(X); l = sum(v[1] for v in X.values()); p = 100 * k / n
        ax.barh(y, p, height=0.62, color=col, edgecolor="white"); ax.text(p + 1.0, y, f"{k}/{n}" + (" (partial)" if n < 72 else "") + f", {l} lost", va="center", fontsize=7, color=INK); lab.append(name); y += 1
    ax.set_yticks(range(len(lab))); ax.set_yticklabels(lab, fontsize=8, color=INK); ax.invert_yaxis(); ax.set_xlim(0, 112); ax.set_xticks(range(0, 101, 20))
    ax.set_xlabel("Dev55 success (%), C_all model, 24 decisions", color=INK2); ax.grid(axis="x", color="#e5e5e5", lw=0.6); ax.set_axisbelow(True)
    save(fig, "planner57.png", "Planner composition on Dev55 with the frozen C_all model at the original budget: the Phase 5.6 controller with one or two components removed. "
         "Blue: within 3 successes of the full controller with no more losses (PLAN_57 rule). Development evidence; the no-hinge planner is confirmed on Conf57.")


if __name__ == "__main__":
    fig_compare(); fig_data(); fig_planner()
    p = F / "captions.json"; old = json.loads(p.read_text()) if p.exists() else {}; old.update(CAP); Path(str(p) + ".tmp").write_text(json.dumps(old, indent=1)); os.replace(str(p) + ".tmp", p)
    print("FIGS57_DONE", sorted(CAP))
