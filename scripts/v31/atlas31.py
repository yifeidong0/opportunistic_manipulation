"""Grasp atlas (section 5.4): for every grasp of the frozen bank, the tool's surface samples projected in the TCP frame (two views), the finger
pad boxes, the working region highlighted, the realized relative pose after lift vs the requested one, stability / load summary and the split
colour.  python scripts/v31/atlas31.py -> results/phase_3_1/videos/grasp_atlas.png"""
import json, sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, "src")
from opportunistic_play.envs.physical_tool import tool_assets
from opportunistic_play.envs.effectors import EFFECTORS, ensure_registered, FINGER_LO, FINGER_HI
from opportunistic_play.grasps31.proposals import regions

BANK = json.load(open("docs/cross_effector_wm_3_1/GRASP_SPLIT_31.json")); COL = dict(train="#2a7fd4", dev="#e0a000", test="#d43c2a")


def main():
    out = Path("results/phase_3_1/videos/grasp_atlas.png"); tools = list(BANK["tools"]); G = [(gid, g) for gid, g in BANK["grasps"].items()]; n = len(G); cols = 6; rows = (n + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(3.2 * cols, 3.0 * rows)); axes = np.atleast_2d(axes); cache = {}
    for ax in axes.flat:
        ax.axis("off")
    for k, (gid, g) in enumerate(G):
        ax = axes.flat[k]; t = g["tool"]
        if t not in cache:
            ensure_registered(t); A = tool_assets(EFFECTORS[t]["asset"], BANK["tools"][t]["collision"]); V = A["V_mesh"]; reg = regions(V, dict(handle=BANK["tools"][t]["handle"], working=BANK["tools"][t]["working"])); cache[t] = (V[::4], reg["t"][::4], reg)
        V, tt, reg = cache[t]; T = np.asarray(g["T_GT_after_lift"]); P = (T[:3, :3] @ V.T).T + T[:3, 3]; work = (tt >= reg["working"][0]) & (tt <= reg["working"][1])
        ax.scatter(P[~work, 0], P[~work, 2], s=1.5, c="#777777"); ax.scatter(P[work, 0], P[work, 2], s=2.5, c="#2aa84a")
        for lo, hi, c in ((FINGER_LO, FINGER_HI, "#d47f2a"),):
            ax.add_patch(plt.Rectangle((lo[0], lo[2]), hi[0] - lo[0], hi[2] - lo[2], fill=False, ec=c, lw=1.5))
        ax.add_patch(plt.Rectangle((-0.045, -0.20), 0.09, 0.134, fill=False, ec="#aaaaaa", lw=0.8, ls="--"))
        d = np.linalg.inv(np.asarray(g["T_GT_requested"])) @ T; slip = 1000 * np.linalg.norm(d[:3, 3])
        ax.set_title(f"{gid}\n{g['family']} s={g['station']:+.3f} roll={np.degrees(g['roll']):+.0f}°  [{g['split']}]", fontsize=8, color=COL[g["split"]])
        ax.text(0.02, 0.02, f"load ≥ {g['load_cap_N']} N · τ ≥ {g['torque_cap_Nm']} N·m\nexposed {g['exposed_working']:.2f} · realized−requested {slip:.1f} mm", transform=ax.transAxes, fontsize=7, va="bottom")
        ax.set_xlim(-0.16, 0.16); ax.set_ylim(-0.21, 0.16); ax.set_aspect("equal"); ax.axis("on"); ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle("Phase 3.1 grasp atlas — tool surface in the TCP frame (x across the pads, z = approach, out of the fingers); green = working region; orange box = closed finger pads; dashed = gripper body; title colour = split (blue train, yellow dev, red test)", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.97)); out.parent.mkdir(parents=True, exist_ok=True); fig.savefig(out, dpi=110); print("wrote", out, n, "grasps")


if __name__ == "__main__":
    main()
