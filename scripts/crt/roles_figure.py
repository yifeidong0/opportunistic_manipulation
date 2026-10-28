"""Contact-role reassignment figure: for each task, the fraction of the manipulation time in which each surface holds each
role — teacher (MANO hand) next to every student run selected for the clips (results/crt/demo_runs.json, same order), so
the caption "student columns = the clips below" holds. Rows = (surface, role); one sequential hue, darker = more time.
  python scripts/crt/roles_figure.py  ->  results/crt/fig/roles_<task>.png
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from bdex.crt.modes import signature
from bdex.crt.student import role_signatures
from bdex.crt.tasks import TASKS
from bdex.crt.teacher import relabel
from bdex.gct.objects import REPO, load_object

ROWS = [("manip", "drive"), ("manip", "pivot"), ("manip", "support"), ("manip", "guide"), ("table", "support"), ("table", "pivot"),
        ("table", "guide"), ("fixture", "support"), ("fixture", "pivot"), ("fixture", "guide")]
ROW_LAB = {"manip": "hand / robot / tool", "table": "table", "fixture": "fixture"}
INK, MUTED = "#1d1c19", "#5a5852"


def fractions(sigs):
    """Fraction of the frames with any manipulator contact in which each (group, role) is present."""
    act = [dict(s) for s in sigs if any(g == "manip" for g, _ in s)]
    if not act:
        return np.zeros(len(ROWS))
    return np.array([np.mean([s.get(g) == r for s in act]) for g, r in ROWS])


def main():
    sel = json.loads((REPO / "results" / "crt" / "demo_runs.json").read_text())
    from bdex.crt.student import STUDENTS
    for task, runs in sel.items():
        td = REPO / "results" / "crt" / "teachers" / task
        if not (td / "teacher.json").exists() or not json.loads((td / "teacher.json").read_text())["eval"]["success"] or not runs:
            continue
        obj = load_object(TASKS[task]["object"])
        # teacher roles by the students' code path (as plan.teacher_info; v1 contacts.json without body velocities included)
        tcl = relabel(np.load(td / "demo.npz"), json.loads((td / "contacts.json").read_text()), obj)
        cols, labels = [fractions([signature(c) for c in tcl])], ["teacher\n(MANO hand)"]
        for r in runs:                              # every clip run (the caption says the columns are the clips below)
            z = np.load(REPO / "results" / "crt" / "runs" / task / r["student"] / f"{r['arm']}_s{r['seed']}" / "best_trace.npz")
            tr = {k: z[k] for k in z.files if z[k].ndim and z[k].dtype.kind != "U"}     # every trace array (v2 adds per-side contacts, fixture splits)
            cols.append(fractions(role_signatures(tr, obj))); labels.append(STUDENTS[r["student"]]["label"].replace(", ", "\n", 1) + "\n(%s arm)" % r["arm"])
        M = np.stack(cols, 1)
        fig, ax = plt.subplots(figsize=(1.9 * M.shape[1] + 2.6, 4.6))
        ax.imshow(M, cmap="Blues", vmin=0, vmax=1, aspect="auto")
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                if M[i, j] > 0.005:
                    ax.text(j, i, "%.0f %%" % (100 * M[i, j]), ha="center", va="center", fontsize=8, color="white" if M[i, j] > 0.55 else INK)
        ax.set_yticks(range(len(ROWS))); ax.set_yticklabels(["%s: %s" % (ROW_LAB[g], r) for g, r in ROWS], fontsize=8.5, color=INK)
        ax.set_xticks(range(M.shape[1])); ax.set_xticklabels(labels, fontsize=8, color=INK)
        ax.tick_params(length=0)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_title("%s: share of the contact time each surface holds each role" % TASKS[task]["desc"], fontsize=10, color=INK, loc="left")
        fig.tight_layout(); out = REPO / "results" / "crt" / "fig" / f"roles_{task}.png"; fig.savefig(out, dpi=120); plt.close(fig); print("wrote", out)


if __name__ == "__main__":
    main()
