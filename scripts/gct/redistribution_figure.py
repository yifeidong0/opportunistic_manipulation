"""Contact redistribution figure: per teacher, where the hand touched the object (object frame, from the dataset) next to
where the robot / tool (blue) and fixtures (green) touched it in the best student rollouts (nominal start, measured contacts).
  python scripts/gct/redistribution_figure.py   -> results/gct/fig/redistribution_<teacher>.png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from bdex.gct import reference as rf
from bdex.gct.motion import wxyz_to_R
from bdex.gct.objects import REPO, load_object

TEACHERS = ["cube_tumble", "ball_spin", "cyl_lift", "bowl_tilt"]


def main(k_students=4):
    rows = json.loads((REPO / "results/gct/summary.json").read_text())
    out = REPO / "results/gct/fig"; out.mkdir(parents=True, exist_ok=True)
    for t in TEACHERS:
        ref0, meta = rf.load(t); obj = load_object(meta["object"]); m = obj.surface()
        best = {}
        for r in rows:
            if r["teacher"] == t and r["arm"] == "VM" and r["seed"] == 0 and (REPO / r["run"] / "best_trace.npz").exists():
                if r["student"] not in best or (r["succ"], r["V"]) > (best[r["student"]]["succ"], best[r["student"]]["V"]):
                    best[r["student"]] = r
        S = sorted(best.values(), key=lambda r: (-r["succ"], -r["V"]))[:k_students]
        fig = plt.figure(figsize=(4 * (1 + len(S)), 4.3))
        F = m.faces[:: max(1, len(m.faces) // 1500)]
        co = ref0["contact_obj"].reshape(-1, 3); co = co[~np.isnan(co).any(1)]
        panels = [("teacher's hand (%s)" % ("dataset contacts" if meta["source"] == "dexcanvas" else "video rim contacts"), co, np.zeros((0, 3)), None)]
        for r in S:
            z = np.load(REPO / r["run"] / "best_trace.npz")
            Rm = wxyz_to_R(z["q"]); P = z["p"]
            def local(c):
                ok = np.isfinite(c).all(1)
                return np.stack([Rm[i].inv().apply(c[i] - P[i]) for i in np.nonzero(ok)[0]]) if ok.any() else np.zeros((0, 3))
            if "c_robot_l" in z.files:      # per-finger contact points (a grasp has two pads; the centroid would lie inside the object)
                rob = np.concatenate([local(z[k]) for k in ("c_robot_l", "c_robot_r", "c_robot_o")])
            else:
                rob = local(z["c_robot"])
            panels.append(("%s\n%d/%d held-out" % (r["label"], r["succ"], r["n"]), rob, local(z["c_fixture"]), r))
        for k, (title, A, B, r) in enumerate(panels):
            ax = fig.add_subplot(1, len(panels), k + 1, projection="3d")
            ax.plot_trisurf(m.vertices[:, 0], m.vertices[:, 1], m.vertices[:, 2], triangles=F, color=(0.85, 0.78, 0.7, 0.18), linewidth=0)
            if len(A):
                ax.scatter(*A[:: max(1, len(A) // 400)].T, s=6, c="tab:orange" if k == 0 else "tab:blue", alpha=0.6)
            if len(B):
                ax.scatter(*B[:: max(1, len(B) // 400)].T, s=6, c="tab:green", alpha=0.6)
            V = m.vertices; c = 0.5 * (V.min(0) + V.max(0)); rr = 0.6 * float(np.max(V.max(0) - V.min(0)))
            ax.set_xlim(c[0] - rr, c[0] + rr); ax.set_ylim(c[1] - rr, c[1] + rr); ax.set_zlim(c[2] - rr, c[2] + rr)
            ax.set_axis_off(); ax.set_title(title, fontsize=9); ax.view_init(elev=25, azim=-60)
        fig.suptitle("Same object behaviour, different contacts (%s): orange = teacher's hand, blue = robot or tool, green = fixture; object frame" % t, fontsize=10)
        fig.tight_layout(rect=(0, 0, 1, 0.92)); fig.savefig(out / f"redistribution_{t}.png", dpi=110); plt.close(fig)
        print("wrote", out / f"redistribution_{t}.png")


if __name__ == "__main__":
    main()
