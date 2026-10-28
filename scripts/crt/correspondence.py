"""How the teacher relates to the students: (1) contact-mode timelines — the teacher and the transfer-grid students of a task,
aligned by the object's motion, one lane per surface (hand / robot / tool, table, fixture), coloured by role, so mode changes
and role reassignments (e.g. the teacher's table pivot -> the student's stop pivot) line up; (2) role similarity to the
teacher against held-out success, every run, by arm.
  python scripts/crt/correspondence.py   ->  results/crt/fig/timeline_<task>.png, results/crt/fig/role_vs_success.png
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

from bdex.crt.modes import signature
from bdex.crt.student import STUDENTS, role_contacts
from bdex.crt.tasks import TASKS
from bdex.crt.teacher import relabel
from bdex.gct.motion import wxyz_to_R
from bdex.gct.objects import REPO, load_object

ROLE_C = dict(drive="#2a78d6", pivot="#eb6834", support="#1baf7a", guide="#6250d6")
LANES = [("manip", "hand / robot / tool"), ("table", "table"), ("fixture", "fixture")]
ARM_C = dict(goal="#8a8780", roles="#2a78d6", subgoals="#eb6834", traj="#1baf7a", all="#6250d6")
ARM_M = dict(goal="o", roles="s", subgoals="^", traj="D", all="v")
ARM_N = dict(goal="goal only", roles="+ roles", subgoals="+ subgoals", traj="+ trajectory", all="all", constraints="+ constraints", wrench="+ wrench", transitions="+ transitions", physics="+ physics")
INK, MUTED, GRID = "#1d1c19", "#5a5852", "#e4e2dc"
FIG = REPO / "results" / "crt" / "fig"; RUNS = REPO / "results" / "crt" / "runs"
NB = 240


def progress(P, Q):
    """Normalised cumulative object motion (1 cm or 0.3 rad = one unit), as the clips align teacher and student."""
    Rq = wxyz_to_R(np.asarray(Q, float))
    d = np.linalg.norm(np.diff(np.asarray(P, float), axis=0), axis=1) / 0.01 + (Rq[1:] * Rq[:-1].inv()).magnitude() / 0.3
    c = np.concatenate([[0], np.cumsum(d)]); return c / max(c[-1], 1e-9)


def lanes(sigs, pr):
    """Role per lane and progress bin (majority of the frames whose progress falls in the bin; '' = no contact)."""
    out = {g: [""] * NB for g, _ in LANES}
    b = np.clip((pr * NB).astype(int), 0, NB - 1)
    for k in range(NB):
        idx = np.nonzero(b == k)[0]
        if not len(idx):
            continue
        for g, _ in LANES:
            vals = [dict(sigs[i]).get(g, "") for i in idx]
            out[g][k] = max(set(vals), key=vals.count)
    for g in out:                                           # bins without a frame (fast motion): carry the previous role
        for k in range(1, NB):
            if out[g][k] == "" and not (b == k).any():
                out[g][k] = out[g][k - 1]
    return out


def draw_row(ax, y, L, h=0.26):
    for j, (g, _) in enumerate(LANES):
        yy = y - j * h
        k = 0
        while k < NB:
            r = L[g][k]; k2 = k
            while k2 + 1 < NB and L[g][k2 + 1] == r:
                k2 += 1
            if r:
                ax.add_patch(plt.Rectangle((k / NB, yy - h * 0.42), (k2 + 1 - k) / NB, h * 0.84, color=ROLE_C[r], lw=0))
            k = k2 + 1
        ax.text(-0.005, yy, LANES[j][1], ha="right", va="center", fontsize=7, color=MUTED)


def timeline(task, cells, rows):
    td = REPO / "results" / "crt" / "teachers" / task; obj = load_object(TASKS[task]["object"])
    z = np.load(td / "demo.npz"); tc = relabel(z, json.loads((td / "contacts.json").read_text()), obj)
    items = [("TEACHER: simulated MANO hand", [signature(c) for c in tc], progress(z["p"], z["q"]), None)]
    for c in cells:
        if c.get("card"):
            continue
        d = RUNS / task / c["student"] / f"{c['arm']}_s{c['seed']}"
        zz = np.load(d / "best_trace.npz"); tr = {k: zz[k] for k in zz.files if zz[k].ndim and zz[k].dtype.kind != "U"}
        r = next((r for r in rows if (r["task"], r["student"], r["arm"], r["seed"]) == (task, c["student"], c["arm"], c["seed"])), None)
        lab = "%s, %s  |  held-out %d/%d  |  role similarity %.2f" % (STUDENTS[c["student"]]["label"], ARM_N[c["arm"]], r["succ"], r["n"], r["role_sim"] or 0) if r else c["student"]
        items.append((lab, [signature(x) for x in role_contacts(tr, obj)], progress(tr["p"], tr["q"]), c["ok"]))
    n = len(items); H = 0.26 * 3 + 0.5
    fig, ax = plt.subplots(figsize=(11, 0.9 + n * H * 0.95))
    for i, (lab, sigs, pr, ok) in enumerate(items):
        y = -i * H
        draw_row(ax, y, lanes(sigs, pr))
        ax.text(0, y + 0.3, lab, fontsize=8.5, color=INK, fontweight="bold" if ok is None else "normal")
        if ok is not None:
            ax.text(1.005, y - 0.26, "success" if ok else "failure", fontsize=8, color="#008300" if ok else "#c62828", va="center")
    ax.set_xlim(-0.16, 1.08); ax.set_ylim(-(n - 1) * H - 0.75, 0.55); ax.axis("off")
    for x in (0, 0.25, 0.5, 0.75, 1.0):
        ax.axvline(x, color=GRID, lw=0.6, zorder=0); ax.text(x, -(n - 1) * H - 0.72, "%d %%" % (100 * x), ha="center", fontsize=7, color=MUTED)
    ax.text(0.5, -(n - 1) * H - 0.9, "share of the object's motion done (teacher and students aligned by it)", ha="center", fontsize=8, color=INK)
    ax.legend(handles=[Patch(color=c, label=r) for r, c in ROLE_C.items()], loc="upper right", bbox_to_anchor=(1.0, 1.06), ncol=4, fontsize=8, frameon=False)
    ax.set_title("%s: contact roles over the motion — teacher vs students" % TASKS[task]["desc"], fontsize=10, color=INK, loc="left")
    fig.tight_layout(); out = FIG / f"timeline_{task}.png"; fig.savefig(out, dpi=120); plt.close(fig); print("wrote", out)


def scatter(rows):
    tasks = [t for t in ("box_tip", "box_flip", "box_turn_air") if any(r["task"] == t and r["n"] for r in rows)]
    from scipy.stats import spearmanr
    fig, axs = plt.subplots(1, len(tasks), figsize=(4.2 * len(tasks), 3.8), sharey=True, squeeze=False)
    for ax, t in zip(axs[0], tasks):
        R = [r for r in rows if r["task"] == t and r["n"] and r["role_sim"] is not None]
        for a in ARM_C:
            A = [r for r in R if r["arm"] == a]
            ax.scatter([r["role_sim"] for r in A], [r["rate"] for r in A], s=34, c=ARM_C[a], marker=ARM_M[a], edgecolors="white", linewidths=0.8, label=ARM_N[a], zorder=3)
        rho, p = spearmanr([r["role_sim"] for r in R], [r["rate"] for r in R]) if len(R) > 3 else (np.nan, np.nan)
        ax.set_title("%s (%d runs): Spearman ρ = %.2f" % (t.replace("_", " "), len(R), rho), fontsize=9.5, color=INK, loc="left")
        ax.set_xlabel("role similarity of the student's run to the teacher", fontsize=8.5, color=INK); ax.grid(color=GRID, lw=0.7); ax.set_axisbelow(True)
        ax.set_xlim(-0.03, 1.03); ax.set_ylim(-0.05, 1.05)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.tick_params(colors=MUTED, labelsize=8)
    axs[0][0].set_ylabel("held-out success (no force flag)", fontsize=8.5, color=INK)
    axs[0][-1].legend(fontsize=7.5, frameon=False, loc="lower right")
    fig.tight_layout(); out = FIG / "role_vs_success.png"; fig.savefig(out, dpi=120); plt.close(fig); print("wrote", out)


def main():
    rows = json.loads((REPO / "results" / "crt" / "summary.json").read_text())
    sel = json.loads((REPO / "results" / "crt" / "gallery.json").read_text())["transfer"]
    for t, cells in sel.items():
        if (REPO / "results" / "crt" / "teachers" / t / "demo.npz").exists() and any(not c.get("card") for c in cells):
            timeline(t, cells[:7], rows)
    scatter(rows)


if __name__ == "__main__":
    main()
