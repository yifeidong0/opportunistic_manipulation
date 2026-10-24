"""Wrench-feasibility screen for tumbling a box (exploration, no simulator): for every candidate student contact (face, position)
and push direction, the smallest push force that starts the tip about the far bottom edge, under quasi-static balance with the
pivot edge reaction inside its friction cone. Ranks the push families the way a physics prior would, with no teacher.

Model (tip onset): the box (dims L, W, H, mass m) rests on the table; goal = tip toward +t (unit horizontal direction) about the
bottom edge e at +t. Push F·d at point p (d: unit direction, inside the pad friction cone around the inward face normal). The pivot edge
reaction r (unilateral, friction mu_p) balances F d + m g. Tip starts when the moment of the push about e exceeds the gravity moment:
  F * ((p - e) x d) . axis  >=  m g * (c - e) x (-z) . axis   with axis = z x t ... (sign handled numerically)
and the reaction r = -(F d + m g) must satisfy r_z >= 0 and |r_t| <= mu_p r_z (no sliding at the pivot).
  python scripts/dexcanvas/wrench_screen.py  -> results/dexcanvas/wrench_screen_cube_dc1.png + .json
"""
import json
from pathlib import Path

import numpy as np

from bdex.contact_redistribution.wrench import screen


def main():
    out_dir = Path("results/dexcanvas"); out_dir.mkdir(exist_ok=True)
    res = {}
    for obj, dims, mass in [("cube_dc1", (0.087, 0.087, 0.081), 0.30), ("bar_dc2", (0.151, 0.052, 0.027), 0.15)]:
        for ledge in (True, False):
            rows, meta = screen(dims, mass, ledge=ledge)
            res[f"{obj}_{'ledge' if ledge else 'table'}"] = dict(rows=rows, **meta)
    (out_dir / "wrench_screen.json").write_text(json.dumps(res, indent=1))
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 4, figsize=(15, 3.8), sharey=False)
    for ax, (k, v) in zip(axs, res.items()):
        rows = v["rows"]
        for face, col in [(3, "#eb6834"), (1, "#2a78d6"), (0, "#1baf7a"), (2, "#eda100"), (4, "#6250d6")]:
            rr = [r for r in rows if r["face"] == face]
            x = [r["coord"] for r in rr]; y = [r["F"] if r["feasible"] else np.nan for r in rr]
            lab = {3: "side face −y (push toward +y)", 1: "side face +y (push toward −y)", 0: "side +x", 2: "side −x", 4: "top face (a = offset toward +y edge)"}[face]
            ax.plot(x, y, "o-", ms=3, color=col, label=lab)
        ax.set_yscale("log"); ax.set_title(k.replace("_", " "), fontsize=10); ax.set_xlabel("h (side) or a (top)"); ax.grid(alpha=.3)
        ax.axhline(80, color="r", ls="--", lw=.8); ax.text(0.16, 85, "80 N limit", color="r", fontsize=7)
    axs[0].set_ylabel("smallest push force to start the tip (N)"); axs[0].legend(fontsize=6.5, loc="upper right")
    fig.suptitle("Wrench screen (no simulator, no teacher): which contact family can start a 90° tumble toward +y, and with how much force", fontsize=10)
    fig.tight_layout(); fig.savefig(out_dir / "wrench_screen.png", dpi=110)
    for k, v in res.items():
        feas = [r for r in v["rows"] if r["feasible"]]
        feas.sort(key=lambda r: r["F"])
        print(k, "feasible", len(feas), "/", len(v["rows"]), "best:", [(r["name"], round(r["F"], 1), round(r["elevation_deg"])) for r in feas[:4]])


if __name__ == "__main__":
    main()
